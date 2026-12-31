"""Index text passages and return at most one hit per PDF page."""
from functools import lru_cache
import re

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.exc import SQLAlchemyError

from veriscope.retrieval.index import Retrieval, Unavailable


def pages(folder, warnings):
    for path in sorted(folder.glob("*.pdf")):
        if path.is_symlink():
            continue
        try:
            reader = PdfReader(path)
            for number, page in enumerate(reader.pages, 1):
                text = " ".join((page.extract_text() or "").split())
                if not text:
                    warnings.append(f"{path.name} p.{number} — no text found, OCR required")
                else:
                    yield path.name, number, text
        except Exception as exc:
            warnings.append(f"{path.name} — {type(exc).__name__}")


class Index:
    def __init__(self, documents):
        self.rows, self.models = [], {}
        seen = set()
        for name, page, text in documents:
            words = text.split()
            for start in range(0, len(words), 125):
                chunk = " ".join(words[start:start+160])
                if chunk not in seen and re.search(r"\w\w", chunk):
                    seen.add(chunk)
                    self.rows.append(dict(file=name, page=page, text=chunk))
                if start + 160 >= len(words):
                    break
        self.cached_search = lru_cache(maxsize=128)(self._search)
        self.retriever = Retrieval([r["text"] for r in self.rows])
        if self.rows:
            for key, analyzer, span in [("words", "word", (1, 2)), ("chars", "char_wb", (3, 5))]:
                vec = TfidfVectorizer(analyzer=analyzer, ngram_range=span, sublinear_tf=True)
                self.models[key] = vec, vec.fit_transform(r["text"] for r in self.rows)

    def search(self, query, mode="fusion", k=5):
        if mode in ("fusion","bm25","words","chars") and len(query) <= 500 and k <= 10:
            return [dict(r) for r in self.cached_search(query, mode, k)]
        return self._search(query, mode, k)

    def _search(self, query, mode, k):
        if not self.rows:
            return []
        if mode not in ("fusion", "words", "chars"):
            try:
                order = self.retriever.rank(query, mode)
            except SQLAlchemyError as exc:
                raise Unavailable("pgvector storage unavailable.") from exc
            hits, seen = [], set()
            for i in order:
                row = self.rows[i]
                key = row["file"], row["page"]
                if key not in seen:
                    seen.add(key)
                    hits.append(dict(row, rank=len(hits)+1))
                if len(hits) == k:
                    break
            return hits
        scores = {}
        for key, (vec, matrix) in self.models.items():
            scores[key] = (matrix @ vec.transform([query]).T).toarray().ravel()
        rank = (0.65*scores["words"] + 0.35*scores["chars"]
                if mode == "fusion" else scores[mode])
        hits, seen = [], set()
        for i in (-rank).argsort():
            if rank[i] < 0.035:
                break
            row = self.rows[i]
            pair = row["file"], row["page"]
            if pair not in seen:
                seen.add(pair)
                hits.append(dict(row, score=round(float(rank[i]), 4)))
            if len(hits) == k:
                break
        return hits
