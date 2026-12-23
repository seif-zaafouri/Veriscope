"""Audit two named measurements per table, with and without table retrieval."""
import csv
import json
from pathlib import Path
import sys

from experiments.extraction.measurements import read_cells
from experiments.fetch_assets import check
from experiments.tables.index import Paper, decode

ROOT = Path(__file__).parent


def read(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream, delimiter="|"))


def evaluate(folder):
    queries = read(ROOT.parent/"risk/pages.psv") + read(ROOT.parent/"tables/new.psv")
    gold = {r["paper"]: r for r in read(ROOT/"cells.psv")}
    manifest = {}
    for group in ("atom","tables"):
        for line in (ROOT.parent/group/"assets.txt").read_text().splitlines():
            digest, name, _ = line.split()
            manifest[Path(name).name] = digest
    for q in queries:
        g = gold[q["paper"]]
        path = folder/(q["paper"]+".pdf")
        check(path, manifest[path.name])
        index = Paper(decode(path))
        _, top = index.search(q["direct"])
        table = next((t for t in index.tables if t.number==q["table"] and t.page==int(q["page"])), None)
        cells = list(read_cells(path.name,table,index.blocks[table])) if table else []
        statuses = []
        for model, value in [(g["first"],g["a"]), (g["second"],g["b"])]:
            candidates = [c for c in cells if c.model==model and c.target==g["target"]
                          and (c.protocol or "")==g["protocol"]]
            if not candidates:
                statuses.append("missing")
            elif len(candidates)!=1:
                statuses.append("ambiguous")
            else:
                c = candidates[0]
                expected = (g["dataset"],g["metric"],g["unit"],value)
                statuses.append("match" if (c.dataset,c.metric,c.unit,c.value)==expected else "mismatch")
        yield dict(paper=q["paper"], page=q["page"], table=q["table"],
                   top3=table in top[:3], cells=statuses)


if __name__ == "__main__":
    for result in evaluate(Path(sys.argv[1])):
        print(json.dumps(result),flush=True)
