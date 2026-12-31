"""Compare actual chat and research streams. Keep discarded drafts for review."""
import csv
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from experiments.fetch_assets import check
from veriscope.agents import chat
from veriscope.agents import inference
from veriscope.agents import research
from veriscope import documents
from veriscope.config import required
from veriscope.retrieval.library import Index, pages

ROOT = Path(__file__).parent


def questions():
    with (ROOT/"questions.psv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="|"))


def prepare(folder):
    names = {page.split(":")[0]+".pdf" for q in questions() for page in q["pages"].split()}
    manifest = {}
    for group in ("atom", "tables"):
        for line in (ROOT.parent/group/"assets.txt").read_text().splitlines():
            digest, name, _ = line.split()
            manifest[Path(name).name] = digest
    for name in names:
        check(folder/name, manifest[name])
    documents.folder = folder
    warnings = []
    with TemporaryDirectory() as tmp:
        for name in names:
            copyfile(folder/name, Path(tmp)/name)
        index = Index(pages(Path(tmp), warnings))
    if {r["file"] for r in index.rows} != names:
        raise ValueError("Incomplete index")
    return index


def collect(events):
    draft = ""
    result = {}
    for line in events:
        event = json.loads(line)
        kind = event["type"]
        if kind == "delta":
            draft += event["text"]
        if kind in ("done", "abstain", "error"):
            result = event
    if not result or result["type"] == "error":
        raise RuntimeError(result.get("message", "No terminal event"))
    checks = result.get("claims", [])
    return dict(draft=draft, outcome=result["type"], reason=result.get("message"),
                checks=checks, verified=bool(checks) and all(c["status"]=="supported" for c in checks))


def trial(index, q, method):
    req = chat.Request(provider="gguf", question=q["question"])
    start = perf_counter()
    if method == "bm25":
        hits = index.search(req.question, "bm25", 3)
        events = chat.stream(req, "GGUF", hits)
    else:
        state = research.run(index, req.question, mode="bm25", limit=3)
        hits = state["hits"]
        events = research.events(state, req, "GGUF")
    retrieved = perf_counter()
    result = collect(events)
    return dict(id=q["id"], method=method, pages=[f'{Path(h["file"]).stem}:{h["page"]}' for h in hits],
                retrieval_ms=round(1000*(retrieved-start)), total_ms=round(1000*(perf_counter()-start)), **result)


if __name__ == "__main__":
    index = prepare(Path(sys.argv[1]))
    inference.load(required("GGUF"))
    for n, q in enumerate(questions()):
        for method in (("bm25","research") if n%2==0 else ("research","bm25")):
            print(json.dumps(trial(index, q, method), ensure_ascii=False), flush=True)
