from unittest import TestCase
from unittest.mock import patch

from experiments.atom_eval import cases, corpus
from experiments.local_review import METHODS, measure, summary
from veriscope.retrieval.library import Index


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
            patch("veriscope.agents.reviewer.call_model", side_effect=turns),
            patch("veriscope.agents.chat.generate", generate),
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

    def test_missing_export_is_not_a_correct_abstention(self):
        turns = [
            call("search_documents", query="SchNet"),
            call("verify_claim", source=1, statement="SchNet uses continuous filters"),
            {"message": {"content": "UNKNOWN"}},
        ]
        index = Index([("1", 1, corpus[1])])
        with patch("veriscope.agents.reviewer.call_model", side_effect=turns):
            row = measure("tools", cases[40], index)
        self.assertEqual(row["reason"], "no_tool_call")
        self.assertEqual(row["verdicts"], [{"source": 1, "status": "insufficient"}])
        self.assertEqual(row["source_notes"], {1: 1})
        self.assertEqual(summary([dict(row, required=[])])["correct_abstentions"], 0)

    def test_explicit_empty_export_is_an_abstention(self):
        with patch(
            "veriscope.agents.reviewer.call_model", return_value=call("export_report", checks=[])
        ):
            row = measure("tools", cases[40], Index([]))
        self.assertEqual(row["reason"], "empty_export")
        self.assertEqual(summary([dict(row, required=[])])["correct_abstentions"], 1)

    def test_uncited_answer_is_not_unknown(self):
        index = Index([("1", 1, corpus[1])])
        for answer, expected in [
            ("UNKNOWN", "abstained"),
            ("SchNet uses continuous filters.", "incomplete"),
        ]:
            with (
                self.subTest(answer=answer),
                patch("veriscope.agents.chat.generate", return_value=[answer]),
            ):
                self.assertEqual(measure("bm25", cases[0], index)["status"], expected)

    def test_retry_requires_explicit_export_of_a_verified_id(self):
        index = Index([("1", 1, corpus[1])])
        turns = [
            call("search_documents", query="SchNet"),
            call("verify_claim", source=1, statement=corpus[1].rstrip(".")),
            {"message": {"content": "unverified extra claim"}},
            call("export_report", checks=[1]),
        ]
        with patch("veriscope.agents.reviewer.call_model", side_effect=turns) as model:
            row = measure("tools", cases[0], index, retry_protocol=True)
        self.assertEqual(row["retry_reason"], "no_tool_call")
        self.assertEqual(row["reason"], "exported")
        self.assertEqual(row["cited"], [1])
        self.assertNotIn("unverified extra claim", str(model.call_args))
        self.assertEqual(row["searches"], [{"query": "SchNet", "notes": [1]}])

    def test_repeated_bad_turns_remain_incomplete(self):
        repeated = call("search_documents", query="SchNet")
        repeated["message"]["tool_calls"] *= 2
        with patch("veriscope.agents.reviewer.call_model", return_value=repeated) as model:
            row = measure("tools", cases[40], Index([]), retry_protocol=True)
        self.assertEqual(model.call_count, 2)
        self.assertEqual(row["status"], "incomplete")
        self.assertEqual(row["retry_reason"], "multiple_calls")
        self.assertEqual(row["searches"], [])

    def test_last_turn_cannot_extend_budget(self):
        turns = [call("search_documents", query="SchNet")] * 7 + [{"message": {}}]
        with patch("veriscope.agents.reviewer.call_model", side_effect=turns) as model:
            row = measure("tools", cases[0], Index([]), retry_protocol=True)
        self.assertEqual(model.call_count, 8)
        self.assertIsNone(row["retry_reason"])
        self.assertEqual(row["status"], "incomplete")

    def test_model_selection_is_shared_by_all_three_paths(self):
        index = Index([("1", 1, corpus[1])])
        with (
            patch.dict("os.environ", VERISCOPE_MODEL="qwen2.5:7b"),
            patch("veriscope.agents.chat.generate", return_value=["UNKNOWN"]) as generate,
            patch("veriscope.agents.reviewer.httpx.post") as post,
        ):
            post.return_value.json.return_value = call("export_report", checks=[])
            for method in METHODS:
                measure(method, cases[0], index)
            self.assertEqual(
                [c.args[1] for c in generate.call_args_list], ["qwen2.5:7b"] * 2
            )
            self.assertEqual(post.call_args.kwargs["json"]["model"], "qwen2.5:7b")
