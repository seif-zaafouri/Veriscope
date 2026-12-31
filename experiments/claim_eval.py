"""Contrastive checks on manually transcribed measurement targets."""
from decimal import Decimal
import json
from pathlib import Path
import sys

from veriscope.verification.claims import load_page, verify
from experiments.extraction.evaluate_cells import read, ROOT
from experiments.fetch_assets import check
from veriscope.api import workspace


def evaluate():
    pages = read(ROOT.parent/"risk/pages.psv")+read(ROOT.parent/"tables/new.psv")
    gold = {r["paper"]:r for r in read(ROOT/"cells.psv")}
    manifest = {}
    for group in ("atom","tables"):
        for line in (ROOT.parent/group/"assets.txt").read_text().splitlines():
            digest, name, _ = line.split()
            manifest[Path(name).name] = digest
    for p in pages:
        file = p["paper"]+".pdf"
        check(workspace.folder/file, manifest[file])
        source = load_page(file, int(p["page"]), p["table"])
        row = gold[p["paper"]]
        for name,key in (("first","a"),("second","b")):
            model = row[name]
            context = f'{row["dataset"]} {row["target"]}'
            suffix = " ("+row["protocol"]+")" if row["protocol"] else ""
            def statement(number):
                return f'{model} reports {row["metric"]} of {number} {row["unit"]} on {context}{suffix} [1].'
            for label,text in (
                    ("supported",statement(row[key])),
                    ("contradicted",statement(Decimal(row[key])+1)),
                    ("insufficient",f"{model} generalizes better on unseen datasets [1].")):
                result = verify(text,{1:source})[0]
                yield dict(paper=p["paper"],page=source.page,table=p["table"],
                           text=text,expected=label,actual=result["status"])


if __name__ == "__main__":
    workspace.folder = Path(sys.argv[1])
    for result in evaluate():
        print(json.dumps(result,ensure_ascii=False))
