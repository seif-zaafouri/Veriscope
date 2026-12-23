"""Score reviewed outputs. Withheld answers never count as correct answers."""
import csv
import json
from statistics import median

from .run import ROOT, questions


def summarize(rows, reviews, cases):
    required = {q["id"]:set(q["pages"].split()) for q in cases}
    labels = {(r["id"],r["method"]):r for r in reviews}
    keys = {(r["id"],r["method"]) for r in rows}
    expected = {(q,m) for q in required for m in ("bm25","research")}
    if keys != expected or len(rows)!=len(keys) or set(labels)!=keys or len(labels)!=len(reviews):
        raise ValueError("Expected one review per question and method")
    for policy in ("bm25", "research", "verified"):
        method = "research" if policy=="verified" else policy
        runs = [r for r in rows if r["method"]==method]
        kept = [r for r in runs if r["outcome"]=="done" and (policy!="verified" or r["verified"])]
        grades = [labels[r["id"],method] for r in kept]
        drafts = [labels[r["id"],method] for r in runs if r["draft"].strip()]
        answerable = [r for r in runs if required[r["id"]]]
        yield dict(policy=policy, questions=len(runs),
                   drafts=len(drafts), unsupported_drafts=sum(g["grade"]=="unsupported" for g in drafts),
                   complete_drafts=sum(g["grade"]=="correct" for g in drafts),
                   all_pages=sum(required[r["id"]] <= set(r["pages"]) for r in answerable),
                   answerable=len(answerable), released=len(kept), abstained=len(runs)-len(kept),
                   complete=sum(g["grade"]=="correct" for g in grades),
                   unsupported=sum(g["grade"]=="unsupported" for g in grades),
                   cited_support=sum(g["grounded"]=="yes" for g in grades),
                   median_ms=median(r["total_ms"] for r in runs))


def saved():
    rows = [json.loads(line) for line in (ROOT/"run.jsonl").read_text(encoding="utf-8").splitlines()]
    with (ROOT/"review.psv").open(encoding="utf-8") as f:
        return list(summarize(rows, list(csv.DictReader(f, delimiter="|")), questions()))


if __name__=="__main__":
    print(json.dumps(saved(), indent=2))
