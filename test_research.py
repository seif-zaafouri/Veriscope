import json
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fastapi.testclient import TestClient

import app
import research


class ResearchTests(TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.index = app.Index([("a.pdf", 1, "Atlas energy prediction improves with training."),
                                ("b.pdf", 6, "Boreal energy prediction uses pretraining.")])
        self.enterContext(patch.object(app, "index", self.index))
        self.question = "Compare Atlas and Boreal on energy prediction"
        self.body = dict(question=self.question, provider="ollama")

    def ask(self, synthesize=True, **params):
        response = self.client.post("/research", params=dict(synthesize=synthesize, **params),
                                    json=self.body)
        self.assertEqual(response.status_code, 200)
        return [json.loads(line) for line in response.iter_lines()]

    def test_two_subjects(self):
        with patch("chat.generate", return_value=["Atlas [1] and Boreal [2]"]) as llm:
            events = self.ask()
        self.assertEqual(len(events[0]["steps"]), 3)
        self.assertEqual(events[-1]["type"], "done")
        self.assertEqual(llm.call_count, 1)

    def test_citation_coverage(self):
        with patch("chat.generate", return_value=["Only Atlas [1]"]):
            self.assertEqual(self.ask()[-1]["type"], "abstain")

    def test_missing_subject_blocks_generation(self):
        self.body["question"] = "Compare Atlas and Absent on energy prediction"
        with patch("chat.generate") as llm:
            result = self.ask(budget=2)
            self.assertEqual(len(result[0]["steps"]), 2)
            self.assertEqual(result[-1]["type"], "abstain")
            llm.assert_not_called()

    def test_local_route_and_consent(self):
        self.body["provider"] = "openai"
        with patch("chat.generate") as llm:
            self.assertEqual(self.ask(False)[-1]["type"], "extracts")
            r = self.client.post("/research?synthesize=true", json=self.body)
            self.assertEqual(r.status_code, 403)
            llm.assert_not_called()
        self.assertEqual(self.client.post("/research?budget=6", json=self.body).status_code,422)

    def test_empty_library(self):
        self.assertEqual(research.run(app.Index([]),self.question)["decision"], "abstain")

    def test_bridge(self):
        index = app.Index([("a",1,"Atlas evaluated on a collision dataset called VISTA."),
                           ("b",2,"Boreal reports results on VISTA.")])
        state = research.run(index,"Compare Atlas and Boreal on collision data")
        self.assertEqual(state["bridges"], ["VISTA"])
        self.assertEqual(state["decision"], "ready")
        self.assertLessEqual(len(state["log"]),5)

    def test_opposition_and_partitions(self):
        for docs in [[("a",1,"Atlas is invariant to all rotations."),
                      ("b",1,"Atlas is not invariant to all rotations.")],
                     [("a",1,"Atlas uses different partitions to test rotations.")]]:
            self.assertEqual(research.run(app.Index(docs),"Is Atlas invariant to rotations?")["decision"],"abstain")

    def test_reference_noise(self):
        hit = dict(text="Smith, 2019. Atlas, 2020. IEEE pp. 54. arXiv:10")
        self.assertEqual(research.check(("Atlas","Atlas",False),hit),"references")

    @skipUnless(os.getenv("QM9_PDFS"), "set QM9_PDFS")
    def test_egnn_definition(self):
        index = app.Index(app.pages(Path(os.environ["QM9_PDFS"]),[]))
        state = research.run(index,"What does EGNN stand for?")
        self.assertEqual(state["decision"],"ready")
        self.assertEqual(state["hits"][0]["page"],1)
        self.assertIn("Graph Neural Networks (EGNNs)", state["hits"][0]["text"])
