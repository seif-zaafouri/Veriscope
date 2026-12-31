import os
from unittest import TestCase, skipUnless
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, text

from veriscope.ingestion import catalog


@skipUnless(os.getenv("TEST_PG_URL"), "requires a disposable pgvector database")
class CatalogTests(TestCase):
    def setUp(self):
        self.db = create_engine(os.environ["TEST_PG_URL"])
        self.addCleanup(self.db.dispose)
        self.enterContext(patch.object(catalog, "database", return_value=self.db))
        catalog.initialize()
        self.name = uuid4().hex + ".pdf"
        self.addCleanup(self.remove)

    def remove(self):
        with self.db.begin() as conn:
            conn.execute(
                text("DELETE FROM imports WHERE filename=:f"), dict(f=self.name)
            )

    def test_redelivery_does_not_recompute_embeddings(self):
        payload = self.name.encode()
        job = catalog.stage(self.name, payload)
        digest = job["digest"]
        self.assertEqual(catalog.stage("copy.pdf", payload), job)
        row = dict(page=2, part=0, body="The split was " + self.name[:-4])
        with (
            patch.object(catalog, "chunks", return_value=[row]),
            patch.object(catalog, "encode", return_value=["[1,0]"]) as embed,
        ):
            catalog.index_document(digest)
            catalog.index_document(digest)
            embed.assert_called_once()
            self.assertEqual(catalog.search("split", dense=True)[0]["page"], 2)
        self.assertEqual(catalog.search(self.name[:-4])[0]["file"], self.name)
        self.assertEqual(catalog.load_page(self.name, 2).text, row["body"])

    def test_failure_rolls_back_and_retry_preserves_bytes(self):
        payload = self.name.encode()
        digest = catalog.stage(self.name, payload)["digest"]
        with (
            patch.object(catalog, "chunks", return_value=[{"body": "test"}]),
            patch.object(catalog, "encode", side_effect=RuntimeError),
        ):
            with self.assertRaises(RuntimeError):
                catalog.index_document(digest)
        catalog.mark_failed(digest)
        self.assertEqual(catalog.stage(self.name, payload)["state"], "queued")
        catalog.index_document(digest)
        with self.db.connect() as conn:
            self.assertEqual(catalog.status(digest, conn)["state"], "invalid")
            self.assertIsNone(
                conn.scalar(
                    text("SELECT payload FROM imports WHERE digest=:d"), dict(d=digest)
                )
            )


class ImportQueueTests(TestCase):
    @patch.dict(os.environ, VERISCOPE_BROKER="memory://")
    def test_worker_recognizes_pending_imports(self):
        from veriscope.ingestion.jobs import ingest, queue

        self.assertEqual(ingest.name, "jobs.ingest")
        with patch.object(catalog, "index_document") as index:
            queue.tasks["jobs.ingest"].apply(args=["digest"], throw=True)
            index.assert_called_once_with("digest")
