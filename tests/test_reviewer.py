from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from veriscope.api import app
from veriscope.verification.claims import Page
from veriscope.agents import reviewer
from veriscope.agents.telemetry import Runs


def call(name, **args):
    fn = dict(name=name, arguments=args)
    return dict(
        message=dict(role="assistant", tool_calls=[dict(function=fn)]), eval_count=7
    )


class ReviewTests(TestCase):
    def setUp(self):
        self.fact = "The baseline uses a random split"
        self.client = TestClient(app.app)
        self.page = Page("draft.pdf", 3, self.fact + ".", [])
        self.enterContext(
            patch.object(app, "index", app.Index([("draft.pdf", 3, self.fact)]))
        )
        self.enterContext(patch("veriscope.verification.claims.load_page", return_value=self.page))
        self.stats = self.enterContext(patch.object(reviewer, "runs", Runs()))

    def ask(self, *turns):
        with patch("veriscope.agents.reviewer.call_model", side_effect=turns):
            return self.client.post("/review", json={"question": "Which split?"}).json()

    def test_supported_statement_keeps_page(self):
        report = self.ask(
            call("search_documents", query="split"),
            call("verify_claim", source=1, statement=self.fact),
            call("export_report", checks=[1]),
        )
        self.assertEqual(report["checks"][0]["page"], 3)
        stats = self.stats.snapshot()
        self.assertEqual(stats["output_tokens"], 21)
        self.assertNotIn("draft", str(stats))

    def test_rejected_statement_cannot_be_exported(self):
        result = self.ask(
            call("search_documents", query="split"),
            call(
                "verify_claim", source=1, statement="The baseline uses a temporal split"
            ),
            call("export_report", checks=[1]),
            call("export_report", checks=[]),
        )
        self.assertEqual(result["status"], "abstained")
        self.assertEqual(self.stats.snapshot()["rejected"], 1)

    def test_no_arbitrary_file_access(self):
        result = self.ask(
            call("extract_table", file="other.pdf", source=1),
            call("extract_table", source=1),
            call("export_report", checks=[]),
        )
        self.assertFalse(result["checks"])
        self.assertEqual(self.stats.snapshot()["invalid_calls"], 2)

    def test_budget_and_unverified_prose(self):
        result = self.ask(*[call("search_documents", query="split")] * 8)
        self.assertEqual(len(result["steps"]), 8)
        self.assertFalse(self.ask(dict(message=dict(content="trust me")))["checks"])
