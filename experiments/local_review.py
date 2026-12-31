"""Compare citation coverage on the same notes with a locally installed Ollama model."""

import argparse
import json
from math import ceil
import os
from pathlib import Path
from time import monotonic
from unittest.mock import patch

import httpx

from experiments.atom_eval import cases, corpus
from veriscope.agents import chat
from veriscope.agents import research
from veriscope.agents import reviewer
from veriscope.retrieval.library import Index
from veriscope.verification import claims

METHODS = ("bm25", "graph", "tools")
MODELS = ("qwen2.5:3b", "qwen2.5:7b")


def measure(method, case, index, *, retry_protocol=False):
    def page(file, number):
        if number != 1 or int(file) == case.hidden:
            raise ValueError("Citation outside this case")
        return claims.Page(file, 1, corpus[int(file)], [])

    start = monotonic()
    if method == "tools":
        searches = []

        def search(query):
            hits = index.search(query, "bm25", 3)
            searches.append(dict(query=query, notes=[int(h["file"]) for h in hits]))
            return hits

        review = reviewer.Review(search, page)
        before = reviewer.runs.snapshot()
        report = reviewer.run(case.question, review, retry_protocol=retry_protocol)
        after = reviewer.runs.snapshot()

        def delta(key):
            return after.get(key, 0) - before.get(key, 0)

        refs = [int(c["file"]) for c in report["checks"]]
        result = dict(
            status=report["status"],
            answer=[c["statement"] for c in report["checks"]],
            tokens=delta("input_tokens") + delta("output_tokens"),
            steps=report["steps"],
            searches=searches,
            retry_enabled=retry_protocol,
            retry_reason=report["retry_reason"],
            reason=report["reason"],
            verdicts=report["verdicts"],
            source_notes={n: int(key[0]) for key, n in review.sources.items()},
            invalid_calls=delta("invalid_calls"),
        )
    else:
        model = chat.providers()["ollama"]
        request = chat.Request(provider="ollama", question=case.question)
        if method == "graph":
            state = research.run(index, case.question, limit=3)
            stream = research.events(state, request, model)
        else:
            stream = chat.stream(request, model, index.search(case.question, "bm25", 3))
        # The atom fixture consists of abstract notes. Only the page reader changes.
        with patch.object(claims, "load_page", page):
            events = [json.loads(line) for line in stream]
        final = events[-1]
        usage = next((e["tokens"] for e in events if e["type"] == "usage"), {})
        refs = [int(c["file"]) for c in final.get("citations", [])]
        result = dict(
            status={"done": "reported", "error": "error"}.get(
                final["type"], "abstained"
            ),
            reason=final.get("reason", final["type"]),
            source_notes={
                n: int(hit["file"])
                for event in events
                if event["type"] == "sources"
                for n, hit in enumerate(event["hits"], 1)
            },
            answer=final.get("answer", ""),
            tokens=sum(v or 0 for v in usage.values()),
        )
    if result["status"] == "abstained" and result["reason"] not in {
        "unknown",
        "empty_export",
        "no_hits",
        "missing_source",
        "evidence_block",
    }:
        result["status"] = "incomplete"
    return dict(result, ms=round(1000 * (monotonic() - start)), cited=sorted(set(refs)))


def summary(rows):
    ok = [r for r in rows if r["status"] != "error"]
    durations = sorted(r["ms"] for r in ok)
    cited = [i in row["required"] for row in ok for i in row["cited"]]
    answerable = [r for r in rows if r["required"]]
    return dict(
        errors=len(rows) - len(ok),
        incomplete=sum(r["status"] == "incomplete" for r in ok),
        answerable=len(answerable),
        all_sources=sum(set(r["required"]) <= set(r["cited"]) for r in answerable),
        matching_citations=sum(cited),
        citations=len(cited),
        withheld=sum(not r["required"] for r in rows),
        correct_abstentions=sum(
            not r["required"] and r["status"] == "abstained" for r in ok
        ),
        p95_ms=durations[ceil(0.95 * len(ok)) - 1] if ok else None,
        tokens=sum(r["tokens"] for r in ok),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run one single-source, one paired and one withheld case",
    )
    parser.add_argument(
        "--retry-protocol",
        action="store_true",
        help="Allow one correction for zero or multiple tool calls within eight turns",
    )
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--output", type=Path, default=Path("local-review.jsonl"))
    args = parser.parse_args()
    os.environ["VERISCOPE_MODEL"] = args.model
    os.environ["VERISCOPE_REVIEW_URL"] = chat.ENDPOINTS["ollama"]
    for key in (
        "PAPERTRACE_NLI",
        "PAPERTRACE_TRACE",
        "VERISCOPE_TRACE",
        "VERISCOPE_NLI",
        "LANGSMITH_TRACING",
        "LANGCHAIN_TRACING_V2",
    ):
        os.environ.pop(key, None)
    try:
        response = httpx.get(
            "http://127.0.0.1:11434/api/tags", trust_env=False, timeout=5
        )
        response.raise_for_status()
        digest = next(
            m["digest"] for m in response.json()["models"] if m["name"] == args.model
        )
    except (httpx.HTTPError, StopIteration):
        parser.error(f"Start Ollama locally and run ollama pull {args.model}")
    records = []
    ids = [1, 35, 41] if args.smoke else range(1, len(cases) + 1)
    with args.output.open("x", encoding="utf-8") as out:
        for turn, i in enumerate(ids):
            case = cases[i - 1]
            index = Index(
                (str(n), 1, body) for n, body in corpus.items() if n != case.hidden
            )
            offset = turn % len(METHODS)
            for method in METHODS[offset:] + METHODS[:offset]:
                try:
                    row = measure(
                        method, case, index, retry_protocol=args.retry_protocol
                    )
                except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                    row = dict(status="error", cited=[], reason=type(exc).__name__)
                row.update(
                    case=i,
                    method=method,
                    required=case.required,
                    reference=case.answer,
                    model=digest,
                    model_tag=args.model,
                )
                records.append(row)
                print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
                print(i, method, row["status"], flush=True)
    for method in METHODS:
        print(method, summary([r for r in records if r["method"] == method]))
    if any(r["status"] == "error" for r in records):
        raise SystemExit("Some requests failed. Inspect the rows marked error.")


if __name__ == "__main__":
    main()
