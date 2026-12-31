from dataclasses import replace
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fastapi.testclient import TestClient

from veriscope.api import app
from veriscope import documents
from veriscope.api import workspace
from veriscope.tables.index import Paper, Table
from veriscope.tables.measurements import compare, read_cells


class MeasurementTests(TestCase):
    def setUp(self):
        self.table = Table(3, "II", "", "Table II: MAE on QM9.", "")
        self.lines = ["Target Unit Alpha Beta Gamma", "U0 meV 1.30 - .52"]
        self.cells = list(read_cells("a.pdf",self.table,self.lines))

    def test_missing_cell_does_not_shift_values(self):
        self.assertEqual([(c.model,c.value) for c in self.cells], [("Alpha","1.30"),("Gamma",".52")])
        self.assertEqual(self.cells[0].row, self.lines[1])
        self.assertEqual(compare(*self.cells)[0],"reported")

    def test_ambiguous(self):
        for row in ("U0 meV 1 2", "U0 meV 1 2 3 4", "mol K 1 2 3", "U0 meV 1 ± 2 3"):
            self.assertFalse(list(read_cells("a",self.table,[self.lines[0],row])))

    def test_other_fields(self):
        lines = ["Model Target Unit MAE RMSE","Atlas Depth mm 1.2 1.4"]
        t = replace(self.table,caption="Table 2: Results on the AtlasDepth dataset.")
        rows = list(read_cells("depth.pdf",t,lines))
        self.assertEqual(rows[1].dataset,"AtlasDepth")
        self.assertEqual(rows[1].metric,"RMSE")
        self.assertEqual(rows[1].unit,"mm")
        self.assertEqual(compare(*rows)[0],"incompatible")

    def test_incompatible_or_unverified(self):
        a,b = self.cells
        for change in [dict(dataset="COLL"),dict(unit="eV"),dict(protocol="test"),dict(target="U"),
                       dict(caption="using different train/val/test partitions")]:
            self.assertEqual(compare(a,replace(b,**change))[0],"incompatible")
        self.assertEqual(compare(a,replace(b,file="x.pdf"))[0],"unknown")
        self.assertEqual(compare(a,replace(b,dataset=None))[0],"unknown")

    def test_server_checks_source(self):
        index = Paper({3:"\n".join([self.table.caption,*self.lines])})
        with TemporaryDirectory() as tmp, patch.object(documents,"folder",Path(tmp)), \
                patch.object(workspace,"table_index",return_value=index):
            (Path(tmp)/"a.pdf").touch()
            client = TestClient(app.app)
            data = client.get("/tables?file=a.pdf&page=3").json()
            first,second = data["tables"][0]["measurements"]
            def ref(m):
                return {k:m[k] for k in ("file","page","table","id")}
            payload = dict(left=ref(first),right=ref(second))
            post = lambda: client.post("/measurements/compare",json=payload)
            self.assertEqual(post().json()["status"],"reported")
            payload["left"]["id"]="f"*64
            self.assertEqual(post().status_code,409)
            payload["left"]["value"]="42"
            self.assertEqual(post().status_code,422)
            self.assertEqual(client.get("/tables?file=a.pdf&page=0").status_code,422)

    @skipUnless(os.getenv("VERISCOPE_TABLE_PDFS"), "set VERISCOPE_TABLE_PDFS")
    def test_oc20_validation_and_test(self):
        with patch.object(documents,"folder",Path(os.environ["VERISCOPE_TABLE_PDFS"])):
            data = TestClient(app.app).get("/tables?file=2204.02782.pdf&page=8").json()
            sets = [c for t in data["tables"] for c in t["measurements"]
                    if c["model"]=="SchNet" and c["target"]=="Energy"]
            self.assertIn(("S2EF validation · train OC-2M","1400"),[(c["protocol"],c["value"]) for c in sets])
            self.assertIn(("S2EF test · train OC-2M","1370"),[(c["protocol"],c["value"]) for c in sets])
