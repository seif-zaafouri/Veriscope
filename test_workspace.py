import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import text

import app
import workspace


class WorkspaceTests(TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(patch.object(workspace, "folder", self.folder))

    def test_file_allowlist(self):
        (self.folder / "a.pdf").write_bytes(b"%PDF")
        (self.folder / "secret.txt").write_text("private")
        self.assertEqual(self.client.get("/library").json()["files"], ["a.pdf"])
        for name in ("../a.pdf", "secret.txt", "absent.pdf"):
            self.assertEqual(self.client.get("/paper", params={"file":name}).status_code, 404)
        self.assertEqual(self.client.get("/paper?file=a.pdf").content, b"%PDF")

    def test_comparison_inputs(self):
        body = dict(left="EGNN", right="DimeNet++")
        self.assertEqual(self.client.post("/compare", json=body).status_code, 404)
        for change in [dict(tables=4), dict(right="EGNN"), dict(review_model="anything")]:
            self.assertEqual(self.client.post("/compare", json=body | change).status_code, 422)

    def test_wrong_revision(self):
        for name in workspace.demo:
            (self.folder / name).write_bytes(b"wrong")
        self.assertEqual(self.client.post("/compare", json=dict(left="A", right="B")).status_code, 422)

    @skipUnless(os.getenv("QM9_PDFS"), "set QM9_PDFS")
    def test_full_audit(self):
        from sqlalchemy import create_engine
        engine = create_engine("sqlite:///" + str(self.folder / "audit.sqlite"))
        self.addCleanup(engine.dispose)
        self.enterContext(patch.object(workspace, "database", return_value=engine))
        workspace.folder = Path(os.environ["QM9_PDFS"])
        data = self.client.get("/tables", params=dict(file="2102.09844.pdf",q="QM9 EGNN DimeNet++ MAE")).json()
        self.assertEqual(data["tables"][0]["number"], "3")
        body = dict(left="EGNN", right="DimeNet++")
        short = self.client.post("/compare", json=dict(body, tables=1)).json()
        self.assertEqual(short["result"]["status"], "abstain")
        for _ in range(2):
            data = self.client.post("/compare", json=body).json()
            self.assertTrue(data["saved"])
            self.assertEqual(data["result"]["status"], "incompatible")
        with engine.connect() as conn:
            self.assertEqual(conn.scalar(text("select count(*) from papertrace_measurements")), 3)
