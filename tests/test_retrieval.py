import os
from unittest import TestCase, skipUnless
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from veriscope.api import app
from veriscope.retrieval.index import Retrieval


class HybridTests(TestCase):
    def setUp(self):
        self.index = app.Index([("a",1,"molecule "*190), ("b",2,"protein energy")])
        self.client = TestClient(app.app)
        self.enterContext(patch.object(app, "index", self.index))

    def test_bm25_deduplicates_pages(self):
        hits = self.client.get("/search?q=molecule&mode=bm25").json()
        self.assertEqual([h["file"] for h in hits], ["a"])
        self.assertEqual(self.index.search("unknown", "bm25"), [])
        self.assertEqual(Retrieval([]).rank("missing", "hybrid"), [])

    def test_missing_encoder_does_not_fall_back_silently(self):
        with patch.dict(os.environ, PAPERTRACE_MODELS=""):
            self.assertEqual(self.client.get("/search?q=test&mode=hybrid").status_code, 503)

    def test_synthesis_uses_ranking(self):
        with patch("veriscope.api.app.inference.answer",return_value="ok") as answer:
            self.client.post("/answer?q=energy&mode=bm25")
            self.assertEqual(answer.call_args.args[1][0]["file"], "b")

    def test_cache_and_rerank(self):
        with patch.dict(os.environ, PAPERTRACE_VECTOR_URL=""), patch("veriscope.retrieval.index.model") as load:
            encoder = load.return_value
            encoder.embed.side_effect = [np.array([[1,0],[0,1]]), np.array([[0,1]]), np.array([[0,1]])]
            encoder.rerank.return_value = [1,0]
            r = Retrieval(["a","b"])
            self.assertEqual(r.rank("a", "hybrid"), [0,1])
            self.assertEqual(r.rank("a", "rerank"), [1,0])
            self.assertEqual(encoder.embed.call_count, 3)

    @skipUnless(os.getenv("PAPERTRACE_MODELS"), "requires both model bundles")
    def test_real_models(self):
        for mode in ("hybrid", "rerank", "specter_hybrid", "specter_rerank"):
            hits = self.index.search("protein energy", mode)
            self.assertEqual(hits[0]["file"], "b")
            self.assertEqual(len(hits), 2)
