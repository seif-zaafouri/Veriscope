import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

import httpx
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from pydantic import ValidationError

from experiments.extraction.check import TABLE, TRANSPOSED
from veriscope.agents.workflow import Request, build, read_pages

PAGES = {"2102.09844/8": TABLE, "2011.14115/4": TRANSPOSED}
HASHES = {"2102.09844": "one", "2011.14115": "two"}
CONFIG = {"configurable": {"thread_id": "audit"}, "max_concurrency": 2}


def request(**updates):
    return {"request": {"left": "EGNN", "right": "DimeNet++", **updates}}


class GraphTests(TestCase):
    def invoke(self, provider=None, pages=PAGES, **updates):
        graph = build(pages, HASHES, InMemorySaver(), provider)
        return graph.invoke(request(**updates), CONFIG)

    def test_goals(self):
        self.assertEqual(self.invoke()["result"]["status"], "incompatible")
        result = self.invoke(goal="reported")["result"]
        self.assertEqual(result["lower"], "B")
        self.assertEqual(result["status"], "reported")

    def test_zero_budget(self):
        state = self.invoke(tables=0)
        self.assertEqual(state["visited"], [])
        self.assertEqual(state["result"]["status"], "abstain")

    def test_missing_model_stops(self):
        state = self.invoke(right="MACE")
        self.assertEqual(set(state["visited"]), set(PAGES))
        self.assertEqual(len(state["visited"]), 2)
        self.assertIn("partitions", state["query"])
        self.assertEqual(state["result"]["status"], "abstain")

    def test_unknown_partitions(self):
        state = self.invoke(pages={"2102.09844/8": TABLE.split(" *DimeNet")[0]})
        self.assertEqual(state["result"]["status"], "abstain")

    def test_provider_failure_consumes_call(self):
        provider = Mock()
        provider.generate.side_effect = httpx.ReadTimeout("timeout")
        state = self.invoke(provider, right="MACE", calls=1)
        self.assertEqual(provider.generate.call_count, 1)
        self.assertEqual(state["spent"], 1)
        self.assertEqual(len(state["errors"]), 1)

    def test_no_implicit_model_calls(self):
        provider = Mock()
        self.invoke(provider)
        provider.generate.assert_not_called()

    def test_invalid_citation_blocks_decision(self):
        from veriscope.tables.qm9 import egnn
        def corrupt(text, digest):
            for row in egnn(text, digest):
                yield row.model_copy(update={"source": row.source.model_copy(update={"row": "fake"})})
        with patch.dict("veriscope.agents.workflow.READERS", {"2102.09844/8": corrupt}):
            state = self.invoke()
        self.assertEqual(state["result"]["reason"], "invalid citation")
        self.assertNotIn("lower", state["result"])

    def test_reader_failure(self):
        state = self.invoke(pages={"2102.09844/8": "EGNN QM9"})
        self.assertEqual(len(state["errors"]), 1)
        self.assertEqual(state["result"]["status"], "abstain")

    def test_validate(self):
        for args in (dict(calls=3), dict(tables=-1), dict(left="dimenet++")):
            with self.assertRaises(ValidationError):
                Request.model_validate(request(**args)["request"])

    def test_resume_after_reopening_database(self):
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "state.db")
            with SqliteSaver.from_conn_string(path) as saver:
                graph = build(PAGES, HASHES, saver, pause=True)
                graph.invoke(request(), CONFIG)
                self.assertTrue(graph.get_state(CONFIG).next)
            with SqliteSaver.from_conn_string(path) as saver:
                result = build(PAGES, HASHES, saver).invoke(None, CONFIG)
                self.assertEqual(result["result"]["status"], "incompatible")

    @skipUnless(os.getenv("QM9_PDFS"), "set QM9_PDFS for integration")
    def test_real_pdfs(self):
        pages, hashes = read_pages(Path(os.environ["QM9_PDFS"]))
        self.assertEqual(len(pages), 22)
        state = build(pages, hashes, InMemorySaver()).invoke(request(), CONFIG)
        self.assertEqual(state["result"]["status"], "incompatible")
        self.assertEqual(state["result"]["lower"], "B")
