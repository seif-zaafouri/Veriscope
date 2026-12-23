from unittest import TestCase
import numpy as np
from experiments.diversity import cap, decompose, interleave, mmr


class DiversityTests(TestCase):
    def test_cap_refills_from_later_ranks(self):
        self.assertEqual(cap(range(6), "aaabbc", budget=4), [0, 1, 3, 4])

    def test_cap_can_return_less_than_budget(self):
        self.assertEqual(cap(range(4), "aaaa"), [0, 1])

    def test_mmr_can_skip_duplicate(self):
        vectors = np.array([[1., 0.], [1., 0.], [0., 1.]])
        self.assertEqual(mmr([0, 1, 2], vectors, budget=2), [0, 2])
        self.assertEqual(mmr([], vectors), [])

    def test_overlapping_names_do_not_trigger_spurious_subqueries(self):
        names = ["MACE", "MACE-MP-0", "DimeNet", "DimeNet++"]
        self.assertEqual(decompose("MACE-MP-0 vs mace-mp-0", names), [])
        self.assertEqual(decompose("DimeNet vs DimeNet++", names),
                         ["DimeNet vs", "vs DimeNet++"])

    def test_round_robin_deduplicates_and_preserves_tails(self):
        self.assertEqual(interleave([[1, 2, 4], [3, 2]]), [1, 3, 2, 4])

    def test_adaptive_routes_without_gold(self):
        from unittest.mock import Mock
        from experiments.diversity import Search

        search = Search.__new__(Search)
        search.names = ["OC20", "OC22"]
        search.words = Mock()
        search.words.search.return_value = [2]
        search.hybrid = Mock(side_effect=[[1, 2], [3, 2]])
        self.assertEqual(search.adaptive("How many OC20 tasks?"), [2])
        search.hybrid.assert_not_called()
        self.assertEqual(search.adaptive("Compare OC20 and OC22"), [1, 3, 2])
        self.assertEqual(search.hybrid.call_count, 2)
        search.words.search.assert_called_once()
