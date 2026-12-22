from unittest import TestCase

import numpy as np

from .control import screen, upper
from .data import annotations
from .pilot import curve, evaluate, threshold


class SelectionTests(TestCase):
    def test_split_by_paper(self):
        rows = annotations()
        self.assertEqual(len(rows), 14)
        self.assertEqual(len({r["paper"] for r in rows}), len(rows))
        self.assertEqual([sum(r["split"] == group for r in rows)
                          for group in ("train", "calibration", "test")], [6, 4, 4])

    def test_tied_predictions_are_inseparable(self):
        y, p = np.array([0, 1]), np.array([0.9, 0.9])
        self.assertEqual(len(curve(y, p)), 1)
        self.assertIsNone(threshold(y, p, 0.1))
        self.assertIsNone(evaluate(y, p, None)["risk"])

    def test_maximum_feasible_coverage(self):
        y, p = np.array([1, 0, 1]), np.array([0.9, 0.8, 0.7])
        self.assertEqual(threshold(y, p, 0.35), 0.7)

    def test_variants_collapse_to_one_failure(self):
        row = screen(["a", "a", "b"], [True, False, True], [.95, .96, .1])[0]
        self.assertEqual((row["papers"], row["failures"]), (1, 1))
        self.assertFalse(row["passes"])

    def test_no_support_is_not_a_pass(self):
        self.assertFalse(any(x["passes"] for x in screen(["a"], [True], [.1])))

    def test_zero_error_bound(self):
        self.assertAlmostEqual(upper(0, 4, .05), 1-.05**.25)
        self.assertEqual(upper(3, 3, .05), 1)
        self.assertIsNone(upper(0, 0, .05))
