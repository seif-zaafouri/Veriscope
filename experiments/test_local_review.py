from unittest import TestCase
from unittest.mock import patch

from app import Index
from experiments.atom_eval import cases, corpus
from experiments.local_review import METHODS, measure, summary


def call(name, **args):
    fn = {"name": name, "arguments": args}
    return {
        "message": {"role": "assistant", "tool_calls": [{"function": fn}]},
        "eval_count": 4,
    }


class LocalReviewTests(TestCase):
    def test_three_paths_cite_the_same_note(self):
        index = Index([("1", 1, corpus[1])])
        fact = corpus[1].rstrip(".")
        turns = [
            call("search_documents", query="SchNet"),
            call("verify_claim", source=1, statement=fact),
            call("export_report", checks=[1]),
        ]

        def generate(provider, model, prompt, usage):
            self.assertEqual(provider, "ollama")
            usage.update(input=8, output=4)
            yield fact + " [1]"

        with (
            patch("reviewer.call_model", side_effect=turns),
            patch("chat.generate", generate),
        ):
            for method in METHODS:
                with self.subTest(method=method):
                    row = measure(method, cases[0], index)
                    self.assertEqual(row["cited"], [1])
                    self.assertEqual(row["tokens"], 12)

    def test_errors_never_improve_abstention_or_coverage(self):
        rows = [
            dict(status="error", cited=[], required=[]),
            dict(status="error", cited=[], required=[4]),
            dict(status="reported", cited=[3, 5], required=[3, 4], ms=10, tokens=2),
        ]
        result = summary(rows)
        self.assertEqual(result["correct_abstentions"], 0)
        self.assertEqual(result["all_sources"], 0)
        self.assertEqual(result["matching_citations"], 1)
        self.assertEqual(result["answerable"], 2)
        self.assertEqual(result["errors"], 2)
