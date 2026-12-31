from pathlib import Path
import os
import json
from unittest import TestCase, skipUnless
from unittest.mock import patch, Mock
from uuid import uuid4

from fastapi.testclient import TestClient
import numpy as np
from sqlalchemy import text

from veriscope.api import app
from experiments.external.run import threshold, grade
from veriscope.retrieval.index import PgVectors


class ReleaseTests(TestCase):
    def test_calibration(self):
        self.assertEqual(threshold([0,.1,.2,.7],.2),.7)
        self.assertEqual(threshold([0,.1,.2,.7],.01),1.0)
        with self.assertRaises(ValueError):
            threshold([], .1)
        self.assertEqual(grade("The Moon.",[{"text":"moon"}]),(1,1))
        data = json.loads(Path("experiments/external/coverage.json").read_text())
        cal = [r for r in data["rows"] if r["split"]=="cal"]
        test = [r for r in data["rows"] if r["split"]=="test"]
        self.assertFalse({r["title"] for r in cal} & {r["title"] for r in test})
        for alpha,cutoff in data["cutoffs"].items():
            self.assertEqual(threshold([r["score"] for r in cal],float(alpha)),cutoff)
            self.assertLessEqual((1+sum(r["score"]>cutoff for r in cal))/(len(cal)+1),float(alpha))

    def test_cache_isolation(self):
        index = app.Index([("private.pdf",1,"privatequery")])
        result = index.search("privatequery","bm25")
        result[0]["page"] = 100
        self.assertEqual(index.search("privatequery","bm25")[0]["page"],1)
        with patch.object(app,"index",index):
            client = TestClient(app.app)
            client.get("/search?q=privatequery&mode=bm25")
            stats = client.get("/metrics").json()
            self.assertEqual(stats["search_cache"]["hits"],2)
            self.assertNotIn("private",str(stats))
        self.assertEqual(app.Index([]).search("privatequery","bm25"),[])

    def test_import_backpressure(self):
        with patch.object(app,"import_slots") as slots:
            slots.acquire.return_value=False
            r = TestClient(app.app).post("/library?file=a.pdf",headers={"Content-Type":"application/pdf"},content=b"%PDF-")
            self.assertEqual(r.status_code,429)
            slots.release.assert_not_called()

    @skipUnless(os.getenv("TEST_PG_URL"),"needs a disposable pgvector database")
    def test_persistent_rank(self):
        encoder = Mock()
        encoder.embed.return_value = np.eye(2)
        name = str(uuid4())
        url = os.environ["TEST_PG_URL"]
        first = PgVectors(url,encoder,name,["a","b"])
        try:
            second = PgVectors(url,encoder,name,["a","b"])
            self.assertEqual(second.rank(np.array([0,1])),[1,0])
            encoder.embed.assert_called_once()
        finally:
            with first.db.begin() as conn:
                conn.execute(text("DELETE FROM papertrace_vectors WHERE corpus=:c"),dict(c=first.key))

    def test_group_risk(self):
        from experiments.external.grouped import choose_k
        self.assertIsNone(choose_k([[1],[2]],.1,2))
        self.assertEqual(choose_k([[1,1],[2,2],[1,2]],.25,3),2)
        data = json.loads(Path("experiments/external/grouped.json").read_text())
        cal = [a["ranks"] for a in data["articles"][:32]]
        for row in data["policies"]:
            self.assertEqual(row["k"],choose_k(cal,row["alpha"],50))
