import unittest
from experiments.atom_eval import cases, corpus, prompt, score, sources, bm25


class AtomTests(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(set(row[0] for row in sources)), 15)
        self.assertEqual(len(cases), 50)
        self.assertEqual([len(c.required) for c in cases], [1]*30 + [2]*10 + [0]*10)
        self.assertEqual({i for c in cases for i in c.required}, set(corpus))

    def test_mask_before_search(self):
        for c in cases[40:]:
            self.assertEqual(c.question, cases[c.hidden-1].question)
            for mode in ("all", "fusion", "bm25"):
                data = prompt(c, mode)
                self.assertNotIn(c.hidden, data["passages"])
                self.assertNotIn("answer", data)

    def test_bm25_handles_model_suffix(self):
        self.assertEqual(bm25({1: "DimeNet", 2: "DimeNet++"}, "DimeNet++"), [2])

    def test_grading(self):
        rows = {str(i): dict(answer=c.answer, citations=list(c.required))
                for i, c in enumerate(cases, 1)}
        rows["31"]["citations"].pop()
        rows["41"]["answer"] = "YES"
        self.assertEqual(score(rows, "all"),
                         dict(correct=40, grounded=39, abstained=9, over_abstained=0))
        with self.assertRaises(ValueError):
            score({}, "all")
