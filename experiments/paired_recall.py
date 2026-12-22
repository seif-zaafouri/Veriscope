"""Resample paired papers, keeping all three phrasings together."""
from collections import defaultdict
import csv
import sys

import numpy as np


def compare(path, baseline="fusion", candidate="rerank"):
    hits = defaultdict(dict)
    with open(path, newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["paper"], row["variant"]
            if key in hits[row["method"]]:
                raise ValueError(f"Duplicate annotation {key}")
            hits[row["method"]][key] = int(row["rank_at_5"]) > 0
    a, b = hits[baseline], hits[candidate]
    if not a or a.keys() != b.keys():
        raise ValueError("Methods need identical queries")
    groups = defaultdict(list)
    for key in a:
        groups[key[0]].append(int(b[key])-int(a[key]))
    if any(len(group) != 3 for group in groups.values()):
        raise ValueError("Expected three questions per paper")
    deltas = [np.mean(group) for group in groups.values()]
    samples = np.random.default_rng(42).choice(deltas, size=(10000, len(deltas)))
    low, high = np.quantile(samples.mean(axis=1), [.025, .975])
    return dict(gained=sum(b[k] and not a[k] for k in a),
                lost=sum(a[k] and not b[k] for k in a),
                change=round(float(np.mean(deltas)), 4),
                interval=[round(float(x), 4) for x in (low, high)])


if __name__ == "__main__":
    print(compare(*sys.argv[1:]))
