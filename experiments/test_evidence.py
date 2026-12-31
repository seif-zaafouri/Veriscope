import unittest

from experiments.evidence import documents, expand, measure, probes
from veriscope.retrieval.library import Index


class EvidenceTests(unittest.TestCase):
    def test_correct_page_without_caption_is_incomplete(self):
        rows = Index(documents(False)).rows
        self.assertEqual(measure(probes[1], rows[:1])[:2], (True, False))
        self.assertEqual(measure(probes[1], rows[:2])[:2], (True, True))

    def test_expansion_respects_source_and_page(self):
        rows = Index(documents(False)).rows
        unrelated = [dict(rows[0], file="other.pdf"), dict(rows[0], page=9)]
        self.assertEqual(expand(rows[:1], rows + unrelated), rows[:2])
        self.assertEqual(expand([], rows), [])

    def test_two_papers_required_for_rounding(self):
        rows = Index(documents(True)).rows
        self.assertEqual(measure(probes[2], rows[:1])[:2], (False, False))
        self.assertEqual(measure(probes[2], rows)[:2], (True, True))

    def test_search_drops_sibling_even_with_large_k(self):
        index = Index(documents(False))
        hits = index.search(probes[1].question, k=20)
        self.assertEqual(measure(probes[1], hits)[:2], (True, False))
        self.assertTrue(measure(probes[1], expand(hits, index.rows))[1])
