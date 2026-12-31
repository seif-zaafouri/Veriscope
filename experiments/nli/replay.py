"""Audit only answers that passed the original citation and coverage checks."""
import csv
import json
from pathlib import Path
import sys

from veriscope import documents
from veriscope.config import required
from veriscope.verification import claims
from veriscope.verification import nli

ROOT = Path(__file__).parent


def replay(path):
    for row in map(json.loads, path.read_text(encoding="utf-8").splitlines()):
        if row["method"] != "research" or row["outcome"] != "done":
            continue
        citations = []
        for i, page in enumerate(row["pages"], 1):
            paper, number = page.split(":")
            citations.append(dict(id=i, file=paper+".pdf", page=int(number)))
        checks = claims.audit(row["draft"], citations)
        yield dict(source=path.name, id=row["id"], literal=row["verified"],
                   hybrid=bool(checks) and all(c["status"]=="supported" for c in checks), checks=checks)


def probes():
    with (ROOT/"probes.psv").open(encoding="utf-8") as f:
        for item in csv.DictReader(f, delimiter="|"):
            page = claims.load_page(item["paper"]+".pdf", int(item["page"]))
            check = claims.verify(item["claim"]+" [1]", {1:page})[0]
            yield dict(**item, actual=check["status"], reason=check["reason"])


if __name__ == "__main__":
    documents.folder = Path(sys.argv[1])
    nli.load(required("NLI"))
    print(json.dumps(dict(probes=list(probes()),
        small=list(replay(ROOT.parent/"end_to_end/run.jsonl")),
        larger=list(replay(ROOT/"larger.jsonl"))), ensure_ascii=False, indent=2))
