from dataclasses import replace
from pathlib import Path
import json
import os
from unittest import TestCase, skipUnless
from unittest.mock import patch
from fastapi.testclient import TestClient

from veriscope.api import app
from veriscope.verification import claims
from veriscope.api import workspace
from veriscope.tables.measurements import Cell


class ClaimTests(TestCase):
    def setUp(self):
        self.cell = Cell("one.pdf",7,"II","QM9","PaiNN","U0","MAE","meV","5.85",None,
                         "Target Unit PaiNN","U0 meV 5.85","MAE on QM9.")
        self.page = claims.Page("one.pdf",7,"", [self.cell])
        self.client = TestClient(app.app)

    def check(self, text, expected):
        self.assertEqual(claims.verify(text, {1:self.page})[0]["status"],expected)

    def test_numeric(self):
        for text in ["PaiNN reports 5.85 meV on QM9 U₀", "PaiNN rapporte une MAE de 5,85 meV sur QM9 U0",
                     "PaiNN QM9 U0 MAE = 0.00585 eV", "PaiNN reports 5.850 meV MAE on QM9 U0"]:
            self.check(text+" [1].", "supported")
        self.check("PaiNN reports 5.85 eV on QM9 U0 [1]", "contradicted")
        self.check("PaiNN reports 5.86 meV on QM9 U0 [1]", "contradicted")

    def test_ambiguity(self):
        self.page.cells.append(replace(self.cell, target="U",value="5.83"))
        self.check("PaiNN reports 5.85 meV [1]", "insufficient")
        self.check("PaiNN reports 5.85 meV on QM9 U [1]", "contradicted")
        self.page.cells.append(replace(self.cell,value="5.9"))
        self.check("PaiNN reports 5.85 meV on QM9 U0 [1]", "insufficient")

    def test_context_and_negation(self):
        for text in ["PaiNN reports 5.85 meV on OC20 U0","PaiNN reports 5.85 meV/Å on QM9 U0",
                     "PaiNN reports RMSE of 5.85 meV on QM9 U0", "NotPaiNN reports 5.85 meV on QM9 U0",
                     "PaiNN does not report 5.85 meV on QM9 U0", "PaiNN generalizes better than EGNN",
                     "PaiNN reports 5.85 meV on QM9 U0 and always generalizes"]:
            self.check(text+" [1]", "insufficient")
        self.page.cells = [replace(self.cell,protocol="validation")]
        self.check("PaiNN reports 5.85 meV on QM9 U0 [1]", "insufficient")
        self.check("PaiNN reports 5.85 meV on QM9 U0 (validation) [1]", "supported")

    def test_clause_scope(self):
        sentence = "PaiNN reports 5.85 meV on QM9 U0"
        answer = sentence+". "+sentence+". [1] "+sentence+" [1] [2]."
        checks = claims.verify(answer,{1:self.page})
        self.assertEqual([c["status"] for c in checks],["insufficient","supported","insufficient"])

    def test_shared_citation(self):
        self.page.cells.append(replace(self.cell,model="SphereNet",value="6.26"))
        sentence = "PaiNN reports 5.85 meV on QM9 U0 and SphereNet reports 4.12 meV on QM9 U0 [1]."
        checks = claims.verify(sentence,{1:self.page})
        self.assertEqual([c["status"] for c in checks],["supported","contradicted"])
        self.assertEqual([c["refs"] for c in checks],[[1],[1]])

    def test_prose(self):
        self.page.text = "The model is invariant under rotations."
        self.check("The model is invariant under rotations [1]", "supported")
        self.check("The model is not invariant under rotations [1]", "contradicted")
        self.check("The model is invariant [1]", "insufficient")
        self.page.text += " The model is not invariant under rotations."
        self.check("The model is invariant under rotations [1]", "insufficient")

    def test_live_stream_contract(self):
        idx = app.Index([("one.pdf",7,"PaiNN QM9 energy")])
        with patch.object(app,"index",idx), patch("veriscope.agents.chat.generate",return_value=[
            "PaiNN reports 5.85 meV on QM9 U0 [1]. ", "PaiNN reports 9 meV on QM9 U0 [1]."
        ]), patch("veriscope.verification.claims.load_page",return_value=self.page):
            for path in ["/chat","/research?synthesize=true"]:
                result = self.client.post(path,json={"question":"PaiNN energy", "provider":"ollama"})
                final = json.loads(result.text.splitlines()[-1])
                self.assertEqual([c["status"] for c in final["claims"]],["supported","contradicted"])

    def test_boundary(self):
        body = dict(file="../private.pdf",page=7,table="II",text="PaiNN reports 5.85 meV")
        self.assertEqual(self.client.post("/verify",json=body).status_code,404)
        self.assertEqual(self.client.post("/verify",json=dict(body, cells=[])).status_code,422)

    @skipUnless(os.getenv("PAPERTRACE_TABLE_PDFS"), "set PAPERTRACE_TABLE_PDFS")
    def test_real_paper(self):
        with patch.object(workspace,"folder",Path(os.environ["PAPERTRACE_TABLE_PDFS"])):
            body = dict(file="2102.03150.pdf",page=7,table="II",text="PaiNN reports 5.85 meV on QM9 U0")
            self.assertEqual(self.client.post("/verify",json=body).json()["status"],"supported")
            wrong = self.client.post("/verify",json=dict(body,table="XX"))
            self.assertEqual(wrong.status_code,422)

    def test_display_precision(self):
        for value in ("5.9 meV", "5,8 meV", "0.0059 eV", "6 meV", "59e-4 eV"):
            result = claims.verify(f"PaiNN reports {value} on QM9 U0 [1]", {1:self.page})[0]
            self.assertEqual(result["status"], "insufficient")
            self.assertEqual(result["comparison"], "rounding")
            self.assertTrue(result["evidence"])
            self.assertIn("probability", result["calibration"])
        for value in ("5.90 meV", "5.7 meV", "0.00590 eV", "6.0 meV"):
            self.check(f"PaiNN reports {value} on QM9 U0 [1]", "contradicted")

    def test_no_estimate_without_cell(self):
        for text in ("PaiNN reports 6 meV", "Unknown reports 6 meV [1]", "Any unsupported text here [1]"):
            self.assertNotIn("calibration", claims.verify(text, {1:self.page})[0])

    def test_leading_citations_stay_on_their_line(self):
        answer = "[1] EGNN stands for Equivariant Graph Neural Networks.\n[2] PaiNN stands for Polarizable Atom Interaction Neural Network."
        self.assertEqual([refs for _,refs in claims.split(answer)], [[1],[2]])
        inline = answer.replace("\n", " ")
        self.assertEqual([refs for _,refs in claims.split(inline)], [[1],[2]])
