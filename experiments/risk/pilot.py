"""Selective page retrieval for a known paper. No model calls or API keys."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .control import screen
from .data import annotations, load_pages


def candidates(pages, question):
    """Rank pages before joining any annotations."""
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    matrix = vec.fit_transform(pages.values())
    scores = (matrix @ vec.transform([question]).T).toarray().ravel()
    order = np.argsort(-scores, kind="stable")
    keys = list(pages)
    terms = set(re.findall(r"[a-z0-9+]{3,}", question.lower()))
    for j in order[:3]:
        page = keys[j]
        text = pages[page]
        tokens = set(re.findall(r"[a-z0-9+]{3,}", text.lower()))
        other = order[1] if j == order[0] else order[0]
        yield page, [float(scores[j]), float(scores[j]-scores[other]),
                     len(terms & tokens) / max(1, len(terms)),
                     len(re.findall(r"\d+\.\d+", text)) / max(1, len(text.split())),
                     int(bool(re.search(r"\btable\s+(?:\d+|[ivx]+)[.:]", text, re.I)))]


def examples(folder):
    groups = defaultdict(list)
    for row in annotations():
        pages = load_pages(folder, row)
        for variant in ("direct", "paraphrase", "short"):
            hits = list(candidates(pages, row[variant]))
            for page, features in hits:
                groups[row["split"]].append(dict(paper=row["paper"], variant=variant,
                    in_pool=any(i == int(row["page"]) for i, _ in hits),
                    page=page, correct=page == int(row["page"]), features=features))
                if row["split"] != "train":
                    break
    return groups


def curve(y, scores):
    """Tied scores are indivisible. Empty acceptance has undefined risk."""
    points = []
    for t in sorted(set(scores), reverse=True):
        mask = scores >= t
        errors = int((1-y[mask]).sum())
        points.append(dict(threshold=float(t), accepted=int(mask.sum()), errors=errors,
                           coverage=float(mask.mean()), risk=errors/int(mask.sum())))
    return points


def threshold(y, scores, target):
    feasible = [p for p in curve(y, scores) if p["risk"] <= target]
    return feasible[-1]["threshold"] if feasible else None


def evaluate(y, scores, cutoff):
    keep = scores >= cutoff if cutoff is not None else np.zeros(len(y), dtype=bool)
    return dict(threshold=cutoff, accepted=int(keep.sum()), coverage=float(keep.mean()),
                errors=int((1-y[keep]).sum()), risk=float(1-y[keep].mean()) if keep.any() else None)


def experiment(groups, target=0.1):
    def xy(split):
        rows = groups[split]
        return np.array([r["features"] for r in rows]), np.array([int(r["correct"]) for r in rows])

    x, y = xy("train")
    xc, yc = xy("calibration")
    xt, yt = xy("test")
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.5)).fit(x, y)
    # Recalibrate on top-one predictions only. The training pool includes runners-up.
    calibration = LogisticRegression().fit(model.decision_function(xc)[:, None], yc)

    def predict(data):
        return calibration.predict_proba(model.decision_function(data)[:, None])[:, 1]

    report = {"target": target, "always": evaluate(yt, np.ones(len(yt)), 0),
              "brier_raw": float(np.mean((model.predict_proba(xt)[:, 1]-yt)**2)),
              "brier_calibrated": float(np.mean((predict(xt)-yt)**2))}
    for name, dev, test in [("cosine", xc[:, 0], xt[:, 0]),
                            ("calibrated", predict(xc), predict(xt))]:
        cutoff = threshold(yc, dev, target)
        report[name] = dict(calibration=evaluate(yc, dev, cutoff),
                            test=evaluate(yt, test, cutoff), test_curve=curve(yt, test))
    report["retrieval_ceiling_at_3"] = sum(r["in_pool"] for r in groups["test"])
    # This separate policy uses only training data for the score. Reusing the
    # calibration labels to fit the score would invalidate a binomial screen.
    bounds = screen([r["paper"] for r in groups["calibration"]], yc,
                    model.predict_proba(xc)[:, 1], target)
    report["paper_screen"] = bounds
    safe = next((r["threshold"] for r in bounds if r["passes"]), None)
    report["screened_test"] = evaluate(yt, model.predict_proba(xt)[:, 1], safe)
    report["predictions"] = [dict(paper=r["paper"], variant=r["variant"], page=r["page"],
                                  correct=r["correct"], score=float(s))
                             for r, s in zip(groups["test"], predict(xt))]
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(experiment(examples(args.folder)), indent=2))
