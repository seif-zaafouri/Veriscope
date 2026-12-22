"""Compare evidence retrieval on notes and source retrieval on full papers."""
import argparse
from collections import Counter, defaultdict
from math import log1p
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app import Index
from experiments.atom_eval import cases, corpus, sources, tokens
from experiments.semantic import MiniLM, fuse


def dataset(folder):
    if not folder:
        return corpus, dict(zip(corpus, corpus))
    expected = {row[0] + ".pdf" for row in sources}
    if {p.name for p in folder.glob("*.pdf")} != expected:
        raise ValueError("Supply exactly the 15 PDFs named <arxiv-id>.pdf")
    import pypdfium2 as pdfium

    def extract():
        for path in sorted(folder.glob("*.pdf")):
            with pdfium.PdfDocument(path) as pdf:
                for i in range(len(pdf)):
                    page = pdf[i]
                    text = page.get_textpage().get_text_bounded()
                    page.close()
                    if text.strip():
                        yield path.name, i+1, text

    rows = Index(extract()).rows
    if {r["file"] for r in rows} != expected:
        raise ValueError("Missing PDF text")
    print(len(rows), "chunks")
    return ({i: r["text"] for i, r in enumerate(rows)},
            {i: Path(r["file"]).stem for i, r in enumerate(rows)})


class BM25:
    def __init__(self, docs):
        self.postings = defaultdict(list)
        lengths = {}
        for i, text in docs.items():
            freq = Counter(tokens(text))
            lengths[i] = freq.total()
            for term, count in freq.items():
                self.postings[term].append((i, count))
        avg = sum(lengths.values()) / len(docs)
        self.norm = {i: 1.2 * (0.25 + 0.75 * length / avg) for i, length in lengths.items()}

    def search(self, question):
        scores = Counter()
        for term in sorted(set(tokens(question))):
            hits = self.postings.get(term, [])
            weight = log1p((len(self.norm) - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, count in hits:
                scores[i] += weight * count * 2.2 / (count + self.norm[i])
        return sorted(scores, key=lambda i: (-scores[i], i))


def benchmark(folder, models):
    docs, source = dataset(folder)
    encoder = MiniLM(models / "sentence-transformers", 256)
    cross = MiniLM(models / "cross-encoder", 512)
    ids = list(docs)
    lexical = BM25(docs)
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
    sparse = vec.fit_transform(docs.values())
    matrix = encoder.embed(list(docs.values()))

    def rank(scores):
        return [ids[i] for i in np.argsort(-scores, kind="stable")]

    results = defaultdict(list)
    for case in [cases[0], *cases]:  # one warmup
        if case.hidden:
            continue
        required = {sources[i-1][0] if folder else i for i in case.required}
        start = perf_counter()
        chars = rank((sparse @ vec.transform([case.question]).T).toarray().ravel())
        t1 = perf_counter()
        words = lexical.search(case.question)
        t2 = perf_counter()
        dense = rank(matrix @ encoder.embed([case.question])[0])
        t3 = perf_counter()
        hybrid = fuse(words, dense)
        t4 = perf_counter()
        final = cross.rerank(case.question, docs, hybrid[:10])
        t5 = perf_counter()
        for name, ranking, elapsed in [
            ("chars", chars, t1-start), ("bm25", words, t2-t1), ("dense", dense, t3-t2),
            ("rrf", hybrid, t4-t1), ("rerank", final, t5-t1)
        ]:
            unique = list(dict.fromkeys(source[i] for i in ranking))
            results[name].append((required <= set(unique[:3]), required <= set(unique[:5]),
                                  elapsed * 1000))
    print("mode   @3  @5  p50_ms  p95_ms  missed@3")
    for name, runs in results.items():
        a, b, ms = zip(*runs[1:])
        print(name, sum(a), sum(b), *np.percentile(ms, [50, 95]).round(2),
              [i for i, ok in enumerate(a, 1) if not ok])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    parser.add_argument("--pdfs", type=Path)
    args = parser.parse_args()
    benchmark(args.pdfs, args.models)
