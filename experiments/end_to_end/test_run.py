import json
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from veriscope.verification import claims
from veriscope.api import workspace
from .run import ROOT, collect
from .score import saved


class BenchmarkTests(TestCase):
    def test_rejected_draft(self):
        result = collect(['{"type":"delta","text":"Bad answer"}','{"type":"abstain"}'])
        self.assertEqual(result["draft"], "Bad answer")
        self.assertFalse(result["verified"])

    def test_no_silent_failures(self):
        for events in ([], ['{"type":"error"}'], ['{"type":"delta","text":"Incomplete"}']):
            with self.assertRaises(RuntimeError):
                collect(events)

    def test_partial_support(self):
        result = collect([json.dumps(dict(type="done", claims=[
            {"status":"supported"}, {"status":"insufficient"}]))])
        self.assertFalse(result["verified"])

    def test_saved(self):
        methods = saved()
        self.assertEqual([m["released"] for m in methods], [1,2,0])
        self.assertEqual([m["cited_support"] for m in methods], [0,2,0])
        self.assertEqual([m["unsupported_drafts"] for m in methods], [6,2,2])

    @skipUnless(os.getenv("PAPERTRACE_TABLE_PDFS"), "set PAPERTRACE_TABLE_PDFS")
    @patch.dict(os.environ, PAPERTRACE_NLI="")
    def test_replay(self):
        rows = (ROOT/"run.jsonl").read_text(encoding="utf-8").splitlines()
        with patch.object(workspace, "folder", Path(os.environ["PAPERTRACE_TABLE_PDFS"])):
            for row in map(json.loads, rows):
                if row["outcome"]!="done":
                    continue
                citations = []
                for i, page in enumerate(row["pages"], 1):
                    paper, n = page.split(":")
                    citations.append(dict(id=i, file=paper+".pdf", page=int(n)))
                checks = claims.audit(row["draft"], citations)
                if row["method"]=="research":
                    self.assertEqual([c["refs"] for c in checks], [[1],[2]])
                self.assertTrue(checks)
                self.assertEqual(all(c["status"]=="supported" for c in checks), row["verified"])
