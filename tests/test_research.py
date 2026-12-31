import json
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fastapi.testclient import TestClient

from veriscope.api import app
from veriscope.agents import research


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
        with patch("veriscope.agents.chat.generate", return_value=["Atlas [1] and Boreal [2]"]) as llm:
            events = self.ask()
        self.assertEqual(len(events[0]["steps"]), 3)
        self.assertEqual(events[-1]["type"], "done")
        self.assertEqual(llm.call_count, 1)

    def test_citation_coverage(self):
        with patch("veriscope.agents.chat.generate", return_value=["Only Atlas [1]"]):
            self.assertEqual(self.ask()[-1]["type"], "abstain")

    def test_missing_subject_blocks_generation(self):
        self.body["question"] = "Compare Atlas and Absent on energy prediction"
        with patch("veriscope.agents.chat.generate") as llm:
            result = self.ask(budget=2)
            self.assertEqual(len(result[0]["steps"]), 2)
            self.assertEqual(result[-1]["type"], "abstain")
            llm.assert_not_called()

    def test_local_route_and_consent(self):
        self.body["provider"] = "openai"
        with patch("veriscope.agents.chat.generate") as llm:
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

    def test_single_document_warning_is_advisory(self):
        state = dict(hits=[dict(file="a", text="Both topics appear here.")],
                     tasks=["first", "second"], missing=[])
        result = research.reconcile(state)
        self.assertTrue(result["warning"])
        self.assertEqual(result["decision"], "ready")
        self.assertEqual(research.reconcile(dict(state, missing=["second"]))["decision"], "abstain")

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

    def test_repair(self):
        from veriscope.verification import claims
        def page(file, number):
            return claims.Page(file,number,next(r["text"] for r in self.index.rows if r["file"]==file),[])
        def generate(name, model, prompt, usage):
            usage.update(input=12,output=4)
            if "previous draft failed" not in prompt:
                return ["Unsupported draft [1]"]
            return ["[1] Atlas energy prediction improves with training.\n[2] Boreal energy prediction uses pretraining."]
        with patch("veriscope.verification.claims.load_page",side_effect=page), patch("veriscope.agents.chat.generate",side_effect=generate) as llm:
            events = self.ask(correct=True)
        self.assertEqual(llm.call_count,2)
        self.assertEqual(events[-1]["type"],"done")
        self.assertEqual(events[-2]["tokens"],dict(input=24,output=8))
        self.assertNotIn("Unsupported draft",str(events))
        self.assertEqual(len(events[1]["steps"]),4)

    def test_budget_and_failure(self):
        for budget, calls in [(3,1),(5,2)]:
            with patch("veriscope.agents.chat.generate",return_value=["No citation"]) as model:
                events = self.ask(correct=True,budget=budget)
                self.assertEqual(events[-1]["type"],"abstain")
                self.assertEqual(model.call_count,calls)
                self.assertFalse(any(e["type"]=="delta" for e in events))

    def test_no_external_retries(self):
        with patch("veriscope.agents.chat.generate") as model:
            body=dict(self.body,provider="openai",allow_external=True)
            self.assertEqual(self.client.post("/research?synthesize=true&correct=true",json=body).status_code,422)
            model.assert_not_called()

    def test_no_retry_when_verified(self):
        from veriscope.verification import claims
        self.body["question"] = "Atlas energy prediction"
        page = claims.Page("a.pdf",1,"Atlas energy prediction improves with training.",[])
        with patch("veriscope.verification.claims.load_page",return_value=page), patch("veriscope.agents.chat.generate",return_value=[
                "Atlas energy prediction improves with training [1]."]) as llm:
            events = self.ask(correct=True)
            self.assertEqual(events[-1]["type"],"done")
            self.assertEqual(llm.call_count,1)

    def test_no_retry_on_provider_error(self):
        from veriscope.agents import chat
        with patch("veriscope.agents.chat.generate",side_effect=chat.ChatError("offline")) as llm:
            self.assertEqual(self.ask(correct=True)[-1]["type"],"error")
            self.assertEqual(llm.call_count,1)

    def test_missing_subject_stays_blocked(self):
        self.body["question"]="Compare Atlas and Absent on energy prediction"
        with patch("veriscope.agents.chat.generate") as llm:
            self.assertEqual(self.ask(correct=True)[-1]["type"],"abstain")
            llm.assert_not_called()

    def test_repair_truncation_never_releases_draft(self):
        from veriscope.agents import chat
        with patch("veriscope.agents.chat.generate",side_effect=[["Missing refs"],chat.ChatError("Réponse tronquée.")]) as llm:
            events = self.ask(correct=True)
            self.assertEqual(events[-1]["type"],"error")
            self.assertEqual(llm.call_count,2)
            self.assertNotIn("Missing refs",str(events))
