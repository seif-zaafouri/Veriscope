"""How many sources survive candidate selection and reranking?"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
from time import perf_counter

import numpy as np

from experiments.atom_eval import cases, sources
from veriscope.retrieval.semantic import MiniLM, fuse
from experiments.semantic_eval import BM25, dataset


def cap(ranking, source, per_paper=2, budget=10):
    counts = Counter()
    selected = []
    for key in ranking:
        paper = source[key]
        if counts[paper] < per_paper:
            counts[paper] += 1
            selected.append(key)
            if len(selected) == budget:
                break
    return selected


def mmr(ranking, matrix, budget=10, weight=0.7):
    """Blend reciprocal rank with maximum cosine similarity to selected chunks."""
    pool = list(ranking[:50])
    if not pool:
        return []
    similarities = matrix[pool] @ matrix[pool].T
    chosen = [0]
    remaining = list(range(1, len(pool)))
    while remaining and len(chosen) < budget:
        best = max(remaining, key=lambda j: weight / (1+j)
                   - (1-weight) * similarities[j, chosen].max())
        remaining.remove(best)
        chosen.append(best)
    return [pool[i] for i in chosen]


def decompose(question, names):
    """One focused query per distinct explicit model or dataset name."""
    pattern = re.compile(r"(?<![\w+])(?:" + "|".join(
        re.escape(name) for name in sorted(names, key=len, reverse=True)
    ) + r")(?![\w+])", re.I)
    terms = list(dict.fromkeys(m.lower() for m in pattern.findall(question)))
    if len(terms) < 2:
        return []
    return [" ".join(pattern.sub(lambda m: m[0] if m[0].lower() == term else "",
                                 question).split()) for term in terms]


def interleave(lists):
    result = []
    for i in range(max(map(len, lists), default=0)):
        for ranking in lists:
            if i < len(ranking) and ranking[i] not in result:
                result.append(ranking[i])
    return result


class Search:
    def __init__(self, docs, source, matrix, models):
        self.docs, self.source, self.matrix = docs, source, matrix
        self.words = BM25(docs)
        self.encoder = MiniLM(models / "sentence-transformers", 256)
        self.cross = MiniLM(models / "cross-encoder", 512)
        self.names = sorted({name for _, name, _ in sources})

    def hybrid(self, q):
        scores = self.matrix @ self.encoder.embed([q])[0]
        dense = np.argsort(-scores, kind="stable").tolist()
        return fuse(self.words.search(q), dense)

    def adaptive(self, q):
        parts = decompose(q, self.names)
        if not parts:
            return self.words.search(q)
        return interleave([self.hybrid(p) for p in parts])

    def compare(self, q):
        start = perf_counter()
        words = self.words.search(q)
        yield "BM25", words, perf_counter() - start
        start = perf_counter()
        ranking = self.hybrid(q)
        base = perf_counter() - start
        yield "RRF", ranking, base
        yield "top10", ranking[:10], base
        for name, select in [
            ("plain", lambda: ranking[:10]),
            ("cap", lambda: cap(ranking, self.source)),
            ("MMR", lambda: mmr(ranking, self.matrix))
        ]:
            start = perf_counter()
            candidates = select()
            select_time = perf_counter() - start
            if name != "plain":
                yield name, candidates, base + select_time
            start = perf_counter()
            result = self.cross.rerank(q, self.docs, candidates)
            yield name + "+CE", result, base + select_time + perf_counter() - start

        start = perf_counter()
        parts = decompose(q, self.names)
        focused = interleave([self.hybrid(p) for p in parts]) if parts else ranking
        elapsed = perf_counter() - start
        yield "decompose", focused, elapsed if parts else base + elapsed
        start = perf_counter()
        adaptive = self.adaptive(q)
        yield "adaptive", adaptive, perf_counter() - start


def run(search):
    rows = defaultdict(list)
    for i, case in enumerate(cases, 1):
        if case.hidden:
            continue
        required = {sources[key-1][0] for key in case.required}
        for method, ids, elapsed in search.compare(case.question):
            papers = list(dict.fromkeys(search.source[key] for key in ids))
            rows[method].append((i, len(required), required <= set(papers[:3]),
                                 required <= set(papers[:5]), required <= set(papers),
                                 elapsed * 1000))
    print("method single@3 pair@3 total@5 pool p50_ms missed@3 missing_from_pool")
    for name, data in rows.items():
        print(name, *(sum(row[2] for row in data if row[1] == n) for n in (1, 2)),
              sum(row[3] for row in data), sum(row[4] for row in data),
              round(float(np.median([row[5] for row in data])), 2),
              [row[0] for row in data if not row[2]],
              [row[0] for row in data if not row[4]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    args = parser.parse_args()
    docs, source = dataset(args.models / "atoms")
    vectors = MiniLM(args.models / "sentence-transformers", 256).embed(list(docs.values()))
    run(Search(docs, source, vectors, args.models))
