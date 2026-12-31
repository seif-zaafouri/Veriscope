"""Rank passage IDs before collapsing duplicate pages in the API."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from math import log1p
import os
from pathlib import Path
import re
from threading import Lock

import numpy as np
from sqlalchemy import create_engine, text

from veriscope.retrieval.semantic import MiniLM, fuse


def tokens(text):
    return re.findall(r"\w+\+*", text.lower())


class BM25:
    def __init__(self, docs):
        self.postings = defaultdict(list)
        lengths = {}
        for i, text in docs.items():
            freq = Counter(tokens(text))
            lengths[i] = freq.total()
            for term, count in freq.items():
                self.postings[term].append((i, count))
        avg = sum(lengths.values()) / max(1, len(docs)) or 1
        self.norm = {i: 1.2 * (0.25 + 0.75 * length / avg) for i, length in lengths.items()}

    def scores(self, question):
        scores = Counter()
        for term in sorted(set(tokens(question))):
            hits = self.postings.get(term, [])
            weight = log1p((len(self.norm) - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, count in hits:
                scores[i] += weight * count * 2.2 / (count + self.norm[i])
        return scores

    def search(self, question):
        scores = self.scores(question)
        return sorted(scores, key=lambda i: (-scores[i], i))


class Unavailable(Exception):
    pass


def configured():
    root = os.getenv("PAPERTRACE_MODELS")
    if not root:
        return []
    return [key for key in ("sentence-transformers", "cross-encoder", "specter")
            if all((Path(root)/key/f).is_file() for f in ("tokenizer.json", "model_quint8_avx2.onnx"))]


@lru_cache(maxsize=3)
def model(root, name):
    if name not in configured():
        raise Unavailable("Modèle absent. Vérifie PAPERTRACE_MODELS.")
    try:
        return MiniLM(Path(root)/name, 256 if name == "sentence-transformers" else 512,
                      cls=name == "specter")
    except Exception as exc:
        raise Unavailable("Modèle illisible. Vérifie ONNX Runtime et les poids.") from exc


@lru_cache(maxsize=1)
def engine(url):
    return create_engine(url, pool_pre_ping=True)


class PgVectors:
    """Exact cosine search restricted to a single ordered corpus and encoder."""
    def __init__(self, url, encoder, name, docs):
        self.db = engine(url)
        self.key = sha256((name + '\0' + '\0'.join(docs)).encode()).hexdigest()
        with self.db.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.execute(text("""CREATE TABLE IF NOT EXISTS papertrace_vectors (
                corpus text, passage int, embedding vector NOT NULL,
                PRIMARY KEY(corpus, passage))"""))
            count = conn.scalar(text("SELECT count(*) FROM papertrace_vectors WHERE corpus=:c"),
                                {"c": self.key})
        if count != len(docs):
            vectors = encoder.embed(docs)
            with self.db.begin() as conn:
                conn.execute(text("""INSERT INTO papertrace_vectors VALUES (:c,:i,CAST(:v AS vector))
                                   ON CONFLICT DO NOTHING"""),
                             [dict(c=self.key, i=i, v=str(v.tolist())) for i, v in enumerate(vectors)])

    def rank(self, vector):
        with self.db.connect() as conn:
            return conn.scalars(text("""SELECT passage FROM papertrace_vectors WHERE corpus=:c
                ORDER BY embedding <=> CAST(:v AS vector), passage LIMIT 50"""),
                                dict(c=self.key, v=str(vector.tolist()))).all()


class Retrieval:
    def __init__(self, docs):
        self.docs = docs
        self.bm25 = BM25(dict(enumerate(docs)))
        self.vectors = {}
        self.lock = Lock()

    def dense(self, query, name):
        encoder = model(os.getenv("PAPERTRACE_MODELS"), name)
        url = os.getenv("PAPERTRACE_VECTOR_URL")
        with self.lock:
            if name not in self.vectors:
                self.vectors[name] = (PgVectors(url, encoder, name, self.docs) if url
                                      else encoder.embed(self.docs))
        matrix = self.vectors[name]
        vector = encoder.embed([query])[0]
        if isinstance(matrix, PgVectors):
            return matrix.rank(vector)
        return np.argsort(-(matrix @ vector), kind="stable")[:50].tolist()

    def rank(self, query, mode):
        if not self.docs or not tokens(query):
            return []
        if mode == "bm25":
            return self.bm25.search(query)
        ids = self.dense(query, "specter" if mode.startswith("specter") else "sentence-transformers")
        if mode in ("dense", "specter"):
            return ids
        ranked = fuse(self.bm25.search(query), ids)
        if mode.endswith("rerank"):
            cross = model(os.getenv("PAPERTRACE_MODELS"), "cross-encoder")
            return cross.rerank(query, self.docs, ranked[:20]) + ranked[20:]
        return ranked
