from unittest import TestCase

from .benchmark import papers

from veriscope.tables.index import Paper, extract


class TableTests(TestCase):
    def test_narrow_columns(self):
        t, = extract({4: "Table 1: Collision MAE.\nMethod Energy Force\nA 172 198\nB 26.4 53"})
        self.assertIn("B 26.4 53", t.body)

    def test_caption_below(self):
        text = ("A 1.1 2.2 3.3\nTable I: Original.\nB 4.4 5.5 6.6\nTable II: Revised.")
        original, revised = extract({7: text})
        self.assertNotIn("4.4", original.body)
        self.assertNotIn("1.1", revised.body)
        self.assertEqual(revised.number, "II")
        self.assertIn("4.4", revised.body)

    def test_distinct_tables_on_same_page(self):
        text = "Table 1: Throughput.\nA 22 33\nTable 2: Aspirin forces.\nB 44 55"
        _, hits = Paper({5: text}).search("Aspirin forces")
        self.assertEqual(hits[0].number, "2")
        self.assertNotIn("22", hits[0].body)

    def test_no_caption(self):
        self.assertEqual(Paper({1: "Methods and observations"}).search("Methods"), ([1], []))

    def test_fresh_papers(self):
        rows = papers()
        self.assertEqual(len({r["paper"] for r in rows}), 18)
        self.assertEqual(sum(r["split"] == "new" for r in rows), 4)
