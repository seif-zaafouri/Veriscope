"""Summarize a paired run, refusing partial or mismatched samples."""
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).parent


def results():
    report = json.loads((ROOT/"coverage.json").read_text())
    test = [r for r in report["rows"] if r["split"]=="test"]
    print("Top 1",sum(r["top"]==r["gold"] for r in test),len(test))
    for a,t in report["cutoffs"].items():
        print(a, "covered",sum(r["score"]<=t for r in test),"mean size",
              mean(r["sizes"][a] for r in test))
    runs = []
    for file in ("small.jsonl","large.jsonl"):
        rows = list(map(json.loads,(ROOT/file).read_text().splitlines()))
        if [r["id"] for r in rows] != [r["id"] for r in test]:
            raise ValueError("Mismatched test IDs")
        print(rows[0]["model"],"exact",sum(r["em"] for r in rows),
              "F1",round(mean(r["f1"] for r in rows),4),
              "unknown",sum(r["answer"]=="UNKNOWN" for r in rows),
              "truncated",sum(r["finish"]=="length" for r in rows))
        runs.append(rows)
    print("Exact matches gained / lost",sum(a["em"]<b["em"] for a,b in zip(*runs)),
          sum(a["em"]>b["em"] for a,b in zip(*runs)))


if __name__=="__main__":
    results()
