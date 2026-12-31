"""Estimate support at the stated precision. Keep variants grouped by paper."""
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import sys

from veriscope.verification import claims
from veriscope.api import workspace
from experiments.extraction.evaluate_cells import ROOT, read
from experiments.fetch_assets import check


def examples():
    pages = read(ROOT.parent/"risk/pages.psv") + read(ROOT.parent/"tables/new.psv")
    gold = {r["paper"]: r for r in read(ROOT/"cells.psv")}
    hashes = {}
    for group in ("atom", "tables"):
        for line in (ROOT.parent/group/"assets.txt").read_text().splitlines():
            digest, name, _ = line.split()
            hashes[Path(name).name] = digest
    for p in pages:
        paper = p["paper"]
        file = paper + ".pdf"
        check(workspace.folder/file, hashes[file])
        source = claims.load_page(file, int(p["page"]), p["table"])
        row = gold[paper]
        split = {"train":"fit", "calibration":"fit", "test":"select", "new":"test"}[p["split"]]
        for name, key, other in (("first","a","b"), ("second","b","a")):
            value = Decimal(row[key])
            variants = [("published", value), ("other_model", Decimal(row[other]))]
            if value.as_tuple().exponent < 0:
                step = Decimal(1).scaleb(value.as_tuple().exponent + 1)
                rounded = value.quantize(step, rounding=ROUND_HALF_UP)
                if rounded != value:
                    variants.extend([("rounded", rounded),
                                     ("neighbor", rounded + (step if rounded < value else -step))])
            for kind, number in variants:
                suffix = f' ({row["protocol"]})' if row["protocol"] else ""
                text = (f'{row[name]} reports {row["metric"]} of {number} {row["unit"]} '
                        f'on {row["dataset"]} {row["target"]}{suffix} [1].')
                result = claims.verify(text, {1:source})[0]
                # Score the displayed number using the transcribed target, even for swaps.
                correct = value.quantize(number, rounding=ROUND_HALF_UP) == number
                yield dict(paper=paper, split=split, kind=kind, text=text,
                           group=result.get("comparison", "unresolved"), correct=correct)


def fit(rows):
    counts = {}
    for r in rows:
        positives, total = counts.get(r["group"], (0, 0))
        counts[r["group"]] = (positives + int(r["correct"]), total + 1)
    return {k: dict(positive=a, total=n, probability=(a+1)/(n+2))
            for k, (a,n) in counts.items()}


def curve(rows, model):
    predictions = []
    for r in rows:
        p = model.get(r["group"], {}).get("probability", 0.5)
        predictions.append((r, p))
    for threshold in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0):
        kept = [(r,p) for r,p in predictions if r["group"] != "unresolved"
                and p != 0.5 and max(p, 1-p) >= threshold]
        errors = sum((p > 0.5) != r["correct"] for r,p in kept)
        yield dict(threshold=threshold, accepted=len(kept), errors=errors,
                   coverage=len(kept)/len(rows), risk=errors/len(kept) if kept else None)


def evaluate(rows):
    splits = {s:[r for r in rows if r["split"] == s] for s in ("fit","select","test")}
    if not all(splits.values()) or len({r["paper"] for r in rows}) != sum(
            len({r["paper"] for r in part}) for part in splits.values()):
        raise ValueError("Expected three nonempty, paper-disjoint splits")
    model = fit(splits["fit"])
    selection = list(curve(splits["select"], model))
    eligible = [r for r in selection if r["accepted"] and r["risk"] <= 0.1]
    best = max(eligible, key=lambda r:(r["accepted"],r["threshold"]), default=None)
    test = splits["test"]
    scores = list(curve(test, model))
    chosen = next((r for r in scores if best and r["threshold"] == best["threshold"]), scores[-1])
    def brier(predict):
        return sum((predict(r["group"]) - r["correct"])**2 for r in test)/len(test)
    return dict(model=model, sizes={s:len(rs) for s,rs in splits.items()},
                selection=selection, test_curve=scores, selected_test=chosen,
                brier=brier(lambda g:model.get(g,{}).get("probability",0.5)),
                baseline_brier=brier(lambda g:{"exact":1,"different":0,"rounding":0}.get(g,0.5)),
                midpoint_brier=brier(lambda g:{"exact":1,"different":0}.get(g,0.5)),
                examples=rows)


if __name__ == "__main__":
    workspace.folder = Path(sys.argv[1])
    print(json.dumps(evaluate(list(examples())), ensure_ascii=False, indent=2))
