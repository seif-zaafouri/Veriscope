import os
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from veriscope.verification import claims
from veriscope.verification import nli


@patch.dict(os.environ, PAPERTRACE_NLI="model")
class SemanticChecks(TestCase):
    def setUp(self):
        self.page = claims.Page("test.pdf", 1, "The network can predict tensorial properties.", [])
        self.text = "This network predicts tensorial properties"

    def test_no_override(self):
        with patch.object(nli, "load") as load:
            for text in ["PaiNN reports 5.85 meV on QM9 U0 [1]",
                         "The network predicts properties with 87% accuracy [1]",
                         "The network can predict tensorial properties [1]",
                         self.text+" [2]", self.text]:
                claims.verify(text, {1:self.page})
            load.assert_not_called()

    @patch.object(nli, "load")
    def test_decision(self, load):
        for scores, status in [([.01,.96,.03],"supported"), ([.97,.02,.01],"contradicted"),
                               ([.1,.1,.8],"insufficient"), ([.15,.84,.01],"insufficient")]:
            with patch.object(nli, "predict", return_value=[np.array(scores)]):
                self.assertEqual(nli.assess(self.text, {1:self.page})[0],status)

    @patch.object(nli, "load")
    def test_disagreement(self, load):
        with patch.object(nli, "predict", return_value=np.array([[.99,.01,0],[0,.99,.01]])):
            result = nli.assess(self.text, {1:self.page,2:self.page})
            self.assertEqual(result[0],"insufficient")
            self.assertEqual(len(result[2]),2)

    def test_missing_model(self):
        with self.assertLogs(nli.__name__, level="WARNING"):
            result = claims.verify(self.text+" [1]", {1:self.page})
        self.assertEqual(result[0]["status"],"insufficient")

    def test_changed_expansion(self):
        self.assertFalse(nli.candidates("PaiNN stands for Polarizable Atom Inference Neural Network",
                                      "The polarizable atom interaction neural network (PaiNN)."))
