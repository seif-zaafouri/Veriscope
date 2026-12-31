import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject
from veriscope.api import app

class Tests(unittest.TestCase):
    def test_reader_assets(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        for url, mime in [("/reader.css", "text/css"), ("/workspace.js", "text/javascript")]:
            with self.subTest(url=url):
                self.assertIn(url, page.text)
                asset = self.client.get(url)
                self.assertEqual(asset.status_code, 200)
                self.assertTrue(asset.headers["content-type"].startswith(mime))

    def setUp(self):
        self.index = app.Index([("a",2,"TabPFN tabular learning"),("b",1,"TabPFN tabular learning"),
                                ("b",3,"atomic forces")])
        self.client = TestClient(app.app)
        p = patch.object(app,"index",self.index)
        p.start()
        self.addCleanup(p.stop)

    def test_duplicate(self):
        self.assertEqual(len(self.index.rows),2)

    def test_pdf(self):
        with TemporaryDirectory() as folder:
            w = PdfWriter()
            w.add_blank_page(400,400)
            page = w.add_blank_page(400,400)
            from pypdf.generic import DictionaryObject as D, NameObject as N
            font = D({N("/Type"):N("/Font"), N("/Subtype"):N("/Type1"), N("/BaseFont"):N("/Helvetica")})
            page[N("/Resources")] = D({N("/Font"):D({N("/F1"):font})})
            stream = DecodedStreamObject()
            stream.set_data(b'BT /F1 12 Tf 30 300 Td (TabPFN benchmark) Tj ET')
            page[NameObject('/Contents')] = stream
            w.write(str(Path(folder)/"sample.pdf"))
            warnings = []
            hits = app.Index(app.pages(Path(folder),warnings)).search("TabPFN")
            self.assertEqual(hits[0]["page"],2)
            self.assertTrue(warnings)

    def test_modes(self):
        for mode in ("fusion","words","chars"):
            self.assertEqual(self.client.get("/search?q=TabPFN&mode="+mode).json()[0]["file"],"a")

    def test_empty(self):
        self.assertEqual(self.index.search("zzzzzzz"),[])

    def test_bounds(self):
        self.assertEqual(self.client.get("/search?q=test&k=100").status_code,422)

    def test_offline(self):
        with patch("veriscope.api.app.httpx.post",side_effect=httpx.ConnectError("offline")):
            self.assertTrue(self.client.post("/answer?q=TabPFN").json()["hits"])

    def test_refs(self):
        with patch("veriscope.api.app.httpx.post") as post:
            for n in (1,99):
                post.return_value.json.return_value={"response":f"text [{n}]"}
                answer=self.client.post("/answer?q=TabPFN").json()["answer"]
                self.assertEqual("text" in answer,n==1)
