"""Closed evidence benchmark. Passage numbers are one-based, never PDF pages."""
import argparse
from collections import Counter
from dataclasses import dataclass, replace
import json
from pathlib import Path

from veriscope.retrieval.index import BM25
from veriscope.retrieval.library import Index

ROOT = Path(__file__).with_name("atom")


def read(name):
    return [line.split("|") for line in (ROOT / name).read_text(encoding="utf8").splitlines()]


sources = read("passages.psv")
corpus = {i: f"{name}: {text}" for i, (_, name, text) in enumerate(sources, 1)}


@dataclass(frozen=True)
class Case:
    required: tuple[int, ...]
    question: str
    answer: str
    hidden: int = 0


cases = [Case(tuple(map(int, ids.split())), q, a) for ids, q, a in read("questions.psv")]
for i in (4, 6, 7, 12, 13, 19, 23, 24, 25, 28):
    case = cases[i-1]
    cases.append(replace(case, hidden=i, answer="UNKNOWN", required=()))


def bm25(docs, question):
    return BM25(docs).search(question)


def retrieve(case, mode):
    docs = {i: text for i, text in corpus.items() if i != case.hidden}
    if mode == "all":
        return list(docs)
    if mode == "bm25":
        return bm25(docs, case.question)
    # Give each passage its own key to isolate ranking from page deduplication.
    engine = Index((str(i), 1, text) for i, text in docs.items())
    return [int(hit["file"]) for hit in engine.search(case.question, mode, len(docs))]


def prompt(case, mode):
    ids = retrieve(case, mode)
    if mode != "all":
        ids = ids[:3]
    return {"instruction": "Use only supplied passages. Return a short answer, YES, NO, "
            "or UNKNOWN if unsupported. Use bare numbers for numeric answers. "
            "Cite supporting passage IDs. Return JSON with answer and citations.",
            "question": case.question, "passages": {i: corpus[i] for i in ids}}


def benchmark():
    print("mode     single@3   pair@3   complete@3   complete@5")
    for mode in ("words", "chars", "fusion", "bm25"):
        ranks = []
        for case in cases:
            if case.hidden:
                continue
            hits = retrieve(case, mode)
            ranks.append(max(hits.index(i)+1 if i in hits else float("inf")
                             for i in case.required))
        print(f"{mode:8} {sum(r<=3 for r in ranks[:30])}/30      "
              f"{sum(r<=3 for r in ranks[30:])}/10      "
              f"{sum(r<=3 for r in ranks)}/40         {sum(r<=5 for r in ranks)}/40")


def score(outputs, mode):
    if set(outputs) != {str(i) for i in range(1, len(cases)+1)}:
        raise ValueError("Expected one output per question numbered 1 to 50")
    totals = Counter(correct=0, grounded=0, abstained=0, over_abstained=0)
    for i, case in enumerate(cases, 1):
        row = outputs[str(i)]
        answer = str(row["answer"]).strip().casefold()
        refs = row["citations"]
        if not isinstance(refs, list) or any(type(x) is not int for x in refs):
            raise ValueError(f"Expected integer citation list for case {i}")
        if case.hidden:
            totals["abstained"] += answer == "unknown"
            continue
        totals["over_abstained"] += answer == "unknown"
        if answer == case.answer.casefold():
            totals["correct"] += 1
            if set(refs) == set(case.required) and set(refs) <= prompt(case, mode)["passages"].keys():
                totals["grounded"] += 1
    return dict(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=int, choices=range(1, len(cases)+1))
    parser.add_argument("--mode", choices=["all", "fusion", "bm25"], default="all")
    parser.add_argument("--score", type=Path)
    args = parser.parse_args()
    if args.score:
        print(score(json.loads(args.score.read_text(encoding="utf-8-sig")), args.mode))
        raise SystemExit
    if args.case:
        print(json.dumps(prompt(cases[args.case-1], args.mode), indent=2))
    else:
        benchmark()
