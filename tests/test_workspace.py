import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import text

from veriscope.api import app
from veriscope import documents
from veriscope.api import workspace


class WorkspaceTests(TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(patch.object(documents, "folder", self.folder))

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
        documents.folder = Path(os.environ["QM9_PDFS"])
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


class LibraryImportTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(patch.object(documents, "folder", self.folder))
        self.enterContext(patch.object(app, "index", app.Index([])))
        self.enterContext(patch.object(app, "warnings", []))
        self.client = TestClient(app.app)

    def put_pdf(self, name, body):
        return self.client.post("/library", params={"file": name}, content=body,
                                headers={"Content-Type": "application/pdf"})

    def test_reject_invalid_uploads(self):
        for name in ("../a.pdf", "a.txt", "a.pdf"):
            self.assertEqual(self.put_pdf(name, b"invalid").status_code, 422)
        with patch.object(app, "MAX_BYTES", 2):
            self.assertEqual(self.put_pdf("a.pdf", b"abc").status_code, 413)
        self.assertFalse(list(self.folder.iterdir()))
        self.assertEqual(self.client.get("/page?file=../x.pdf&page=1").status_code, 404)

    @skipUnless(os.getenv("QM9_PDFS"), "set QM9_PDFS")
    def test_import_search_render_and_deduplicate(self):
        content = (Path(os.environ["QM9_PDFS"]) / "2102.09844.pdf").read_bytes()
        self.assertEqual(self.put_pdf("test.pdf", content).status_code, 201)
        self.assertEqual(self.put_pdf("copy.pdf", content).status_code, 409)
        self.assertEqual(self.client.get("/search?q=EGNN").json()[0]["file"], "test.pdf")
        page = self.client.get("/page?file=test.pdf&page=8")
        self.assertEqual(page.headers["content-type"], "image/png")
        self.assertGreaterEqual(int(page.headers["X-Pages"]), 8)
        self.assertEqual(self.client.get("/page?file=test.pdf&page=999").status_code, 404)
