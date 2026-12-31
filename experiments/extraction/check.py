"""Run explicitly with the optional extraction dependencies installed."""
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import Mock

from sqlalchemy import create_engine

from veriscope.tables.conditions import propose
from veriscope.tables.qm9 import compare, dimenet, egnn, extract
from veriscope.tables.store import save, load

TABLE = """Task X U U0 ZPVE
Units bohr3 meV meV meV
DimeNet++* 1 6 6 1
EGNN 2 12 11 3
Other 3 - - -
Table 3. Mean Absolute Error for QM9 dataset. *DimeNet++ uses slightly different
train/val/test partitions than the other papers listed here."""
TRANSPOSED = """Table 2: MAE on the QM9 dataset. Model A is faster than DimeNet.
Target Unit A B
U0 eV 0.006 0.011
U meV 7 8"""


class Audit(TestCase):
    def setUp(self):
        self.rows = list(egnn(TABLE, "demo"))
        self.a, self.b = self.rows[1], self.rows[3]

    def test_caption(self):
        self.assertEqual(len(self.rows), 4)
        self.assertEqual(compare(self.a, self.b)["lower"], "A")
        self.assertEqual(compare(self.b, self.a)["verdict"], "incompatible")

    def test_mask(self):
        rows = list(egnn(TABLE.split(" *DimeNet")[0], "demo"))
        self.assertEqual(compare(rows[1], rows[3])["verdict"], "unknown")

    def test_units_and_target(self):
        values = list(dimenet(TRANSPOSED, "other"))
        self.assertEqual(compare(self.a, values[0])["lower"], "tie")
        self.assertIsNone(compare(self.a, values[2])["lower"])

    def test_malformed_table(self):
        with self.assertRaises(ValueError):
            list(dimenet(TRANSPOSED.replace(" 0.011", ""), "other"))

    def test_equal_counts_do_not_prove_same_split(self):
        a = self.a.model_copy(update={"split_counts": (5, 3, 2)})
        b = list(dimenet(TRANSPOSED, "other"))[0].model_copy(update={"split_counts": (5, 3, 2)})
        self.assertEqual(compare(a, b)["verdict"], "unknown")
        self.assertEqual(compare(a, b.model_copy(update={"split_counts": (6, 2, 2)}))["verdict"],
                         "incompatible")

    def test_quote_must_exist(self):
        provider = Mock()
        provider.generate.return_value = '{"claims":[{"kind":"training","quote":"trained twice"}]}'
        self.assertEqual(len(propose(provider, "Model trained twice").claims), 1)
        with self.assertRaises(ValueError):
            propose(provider, "Model trained once")

    def test_storage(self):
        engine = create_engine("sqlite://")
        save(engine, self.rows)
        save(engine, self.rows)
        self.assertCountEqual(load(engine, ["demo"]), self.rows)

    @skipUnless(os.getenv("QM9_PDFS"), "set QM9_PDFS to run the PDF regression")
    def test_pdfs(self):
        rows = list(extract(Path(os.environ["QM9_PDFS"])))
        self.assertEqual(len(rows), 24)
        values = {(m.source.page, m.target, m.architecture): m for m in rows}
        self.assertEqual(str(values[4, "U0", "DimeNet++"].value), "6.32")
        self.assertEqual(str(values[4, "U", "DimeNet++"].value), "6.28")
        self.assertEqual(values[8, "U0", "EGNN"].split_counts, (100000, 18000, 13000))
        self.assertIsNone(values[8, "U0", "DimeNet++"].split_counts)
