import json
from pathlib import Path
from unittest import TestCase

from experiments.risk.claim_calibration import fit, evaluate, curve
from veriscope.verification.claims import CALIBRATION


class CalibrationTests(TestCase):
    def setUp(self):
        self.record = json.loads(Path(__file__).with_name("claim_run.json").read_text(encoding="utf-8"))

    def test_reproduce(self):
        self.assertEqual(self.record, evaluate(self.record["examples"]))
        self.assertEqual(self.record["model"], CALIBRATION)

    def test_leakage(self):
        rows = self.record["examples"]
        with self.assertRaises(ValueError):
            evaluate(rows + [dict(rows[0], split="test")])

    def test_test_labels_cannot_select_cutoff(self):
        rows = self.record["examples"]
        changed = evaluate([dict(r, correct=not r["correct"]) if r["split"]=="test" else r for r in rows])
        self.assertEqual(changed["model"], CALIBRATION)
        self.assertEqual(changed["selected_test"]["threshold"], self.record["selected_test"]["threshold"])

    def test_abstentions(self):
        rows = [dict(group="unresolved", correct=True)] * 10 + [dict(group="unknown", correct=True)]
        for point in curve(rows, fit(rows[:10])):
            self.assertIsNone(point["risk"])
            self.assertEqual(point["coverage"], 0)
