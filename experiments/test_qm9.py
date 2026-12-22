import unittest
from dataclasses import replace
from experiments.qm9 import cases, gold, prompt, score


class ComparisonTests(unittest.TestCase):
    def test_mask_only_changes_note(self):
        self.assertEqual(replace(cases["matched"], note=""), cases["masked"])
        self.assertNotEqual(gold["masked"], gold["matched"])

    def test_prompt_omits_answers(self):
        for case in prompt()["cases"].values():
            self.assertEqual(set(case), {"question", "a", "b", "note"})

    def test_ranking_does_not_prove_matched_splits(self):
        self.assertEqual(score(dict(gold, matched="YES")), ["matched"])

    def test_bad_submissions(self):
        for bad in ({}, dict(gold, extra="NO"), dict(gold, target="maybe")):
            with self.assertRaises(ValueError):
                score(bad)
