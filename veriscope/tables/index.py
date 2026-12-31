"""Recover adjacent numeric rows using PDF text order. No annotations at query time."""
from dataclasses import dataclass
import re

import pypdfium2 as pdfium
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

CAPTION = re.compile(r"^table\s+(\d+|[IVXLCDM]+)[.:]\s+", re.I)
SECTION = re.compile(r"^\d+(?:\.\d+)*\.?\s+[A-Z][^.!?]{2,65}$")


@dataclass(frozen=True)
class Table:
    page: int
    number: str
    section: str
    caption: str
    body: str


def numeric(line):
    numbers = re.findall(r"(?<!\w)\d*\.\d+|\b\d+\b", line)
    return len(numbers) >= 3 or (len(numbers) == 2 and len(line.split()) <= 5)


def extract(pages, *, with_lines=False):
    section = ""
    for page, text in pages.items():
        lines = [s.strip() for s in text.splitlines() if s.strip()]
        heads = [s for s in lines if SECTION.match(s) and not numeric(s)]
        starts = [i for i, line in enumerate(lines) if CAPTION.match(line)]
        for pos, start in enumerate(starts):
            previous = starts[pos-1]+1 if pos else 0
            end = starts[pos+1] if pos+1 < len(starts) else len(lines)
            # Infer direction from the first caption on this page.
            below = any(numeric(s) for s in lines[max(0, starts[0]-3):starts[0]])
            stop = start+1
            while stop < min(end, start+7) and not numeric(lines[stop]):
                if lines[stop-1].endswith((".", "!", "?")):
                    break
                stop += 1
            block = lines[previous:start] if below else lines[stop:end]
            hits = [i for i, s in enumerate(block) if numeric(s)]
            if not hits:
                continue
            # Stop at a sustained return to prose, preserving multi-line cells.
            chunks = [[hits[0]]]
            for hit in hits[1:]:
                if hit - chunks[-1][-1] > 5:
                    chunks.append([])
                chunks[-1].append(hit)
            group = chunks[-1] if below else chunks[0]
            body = block[max(0, group[0]-3):group[-1]+1]
            local = [s for s in lines[:start] if s in heads]
            table = Table(page, CAPTION.match(lines[start])[1].upper(),
                        local[-1] if local else section, " ".join(lines[start:stop]), " ".join(body))
            if with_lines:
                # Keep wrapped headers, which may start above the searchable snippet.
                yield table, block[max(0, group[0]-12):group[-1]+1]
            else:
                yield table
        if heads:
            section = heads[-1]


def decode(path):
    pages = {}
    with pdfium.PdfDocument(path) as pdf:
        for i in range(len(pdf)):
            page = pdf[i]
            pages[i+1] = page.get_textpage().get_text_bounded()
            page.close()
    return pages


class Channel:
    def __init__(self, texts):
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.matrix = self.vec.fit_transform(texts)

    def score(self, query):
        return (self.matrix @ self.vec.transform([query]).T).toarray().ravel()


class Paper:
    def __init__(self, pages):
        self.pages = [i for i, text in pages.items() if text.strip()]
        if not self.pages:
            raise ValueError("No extractable text. Run OCR first.")
        self.prose = Channel([" ".join(pages[i].split()) for i in self.pages])
        self.blocks = dict(extract(pages, with_lines=True))
        self.tables = list(self.blocks)
        if self.tables:
            self.captions = Channel([t.caption for t in self.tables])
            self.rows = Channel([t.body for t in self.tables])
            self.sections = Channel([t.section or "unknown" for t in self.tables])

    def search(self, query):
        scores = self.prose.score(query)
        page_order = [self.pages[i] for i in np.argsort(-scores, kind="stable")]
        if not self.tables:
            return page_order, []
        context = dict(zip(self.pages, scores))
        rank = (0.45*self.captions.score(query) + 0.35*self.rows.score(query)
                + 0.05*self.sections.score(query)
                + 0.15*np.array([context[t.page] for t in self.tables]))
        return page_order, [self.tables[i] for i in np.argsort(-rank, kind="stable") if rank[i] > 0]
