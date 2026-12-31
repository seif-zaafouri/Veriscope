from unittest import TestCase
from unittest.mock import Mock

import numpy as np

from experiments.atom_eval import bm25, cases, corpus
from experiments.semantic_eval import BM25
from veriscope.retrieval.semantic import MiniLM, fuse


class RankingTests(TestCase):
    def test_precomputed_bm25_matches_original(self):
        index = BM25(corpus)
        for case in cases[:40]:
            self.assertEqual(index.search(case.question), bm25(corpus, case.question))

    def test_fusion_rewards_agreement_and_limits_depth(self):
        self.assertEqual(fuse([1, 2, 4], [3, 2], depth=2), [2, 1, 3])
        self.assertEqual(fuse([], []), [])

    def test_pooling_ignores_padding(self):
        encoder = MiniLM.__new__(MiniLM)
        encoder.forward = Mock(return_value=(np.array([[[3., 4.], [10., 0.]]]),
                                             np.array([[1, 0]])))
        np.testing.assert_allclose(encoder.embed(["test"]), [[0.6, 0.8]])

    def test_cross_encoder_reorders_only_candidates(self):
        model = MiniLM.__new__(MiniLM)
        model.forward = Mock(return_value=(np.array([[0.], [2.]]), None))
        self.assertEqual(model.rerank("question", corpus, [3, 7]), [7, 3])
        self.assertEqual(model.rerank("question", corpus, []), [])
