"""Build a read-only reader from an explicit list of public documents."""
import json
from pathlib import Path
from shutil import copyfile

import pypdfium2 as pdfium
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from veriscope.retrieval.library import Index, pages

SITE = Path("build/site")
FRONTEND = Path("veriscope/frontend")


def benchmark_notes(path):
    doc = Canvas(str(path), pagesize=(612, 792), invariant=True)
    doc.setTitle("Veriscope evaluation notes")
    doc.setAuthor("Veriscope")
    for number, (title, result, explanation, source) in enumerate([
        ("Finding the right passage",
         "75 of 80 questions",
         "We indexed 2,067 paragraphs from 48 SQuAD articles. For each held-out question, "
         "BM25 returned six passages. Five questions had no reference passage in those results. "
         "Even a perfect reader could miss the answer when the relevant text is absent.",
         "experiments/external"),
        ("Reading a table",
         "10 of 18 questions",
         "Finding a table and extracting the requested values are separate steps. "
         "After retrieval, the reader recovered both values for ten comparisons. "
         "Check the column labels, units and target on the original page before citing a difference.",
         "experiments/extraction/cells.md"),
    ], 1):
        doc.setFillColor("#234bcd")
        doc.setFont("Helvetica-Bold", 10)
        doc.drawString(52, 743, "VERISCOPE    /    EVALUATION NOTES")
        doc.drawRightString(560, 743, f"0{number} / 02")
        doc.setStrokeColor("#bec9dc")
        doc.line(52, 729, 560, 729)
        doc.setFillColor("#192949")
        doc.setFont("Times-Bold", 32)
        doc.drawString(52, 670, title)
        doc.setFont("Helvetica-Bold", 20)
        doc.drawString(52, 604, result)
        doc.setFont("Times-Roman", 16)
        for i, line in enumerate(simpleSplit(explanation, "Times-Roman", 16, 495)):
            doc.drawString(52, 554 - i * 24, line)
        doc.setFont("Helvetica", 11)
        doc.drawString(52, 332, "Method and data    /    " + source)
        doc.linkURL("https://github.com/seif-zaafouri/Veriscope/tree/main/" + source,
                    (52, 325, 550, 350))
        doc.showPage()
    doc.save()


def build():
    SITE.mkdir(parents=True, exist_ok=False)
    copyfile("docs/Reading-QM9.pdf", SITE / "Reading-QM9.pdf")
    benchmark_notes(SITE / "Evaluation.pdf")
    warnings = []
    index = Index(pages(SITE, warnings))
    if warnings or len(index.rows) != 3:
        raise ValueError(f"Expected three searchable pages, got {len(index.rows)}. {warnings}")

    # BM25 is additive over distinct terms. Only the final sum depends on the query.
    bm25 = index.retriever.bm25
    weights = {term: list(bm25.scores(term).items()) for term in bm25.postings}
    counts = {}
    for file in SITE.glob("*.pdf"):
        with pdfium.PdfDocument(file) as pdf:
            counts[file.name] = len(pdf)
            for number, page in enumerate(pdf, 1):
                page.render(scale=2).to_pil().save(SITE / f"{file.name}-{number}.png")
    data = dict(rows=index.rows, weights=weights, counts=counts)
    (SITE / "index.json").write_text(json.dumps(data), encoding="utf-8")
    for name in ("reader.css", "workspace.js"):
        copyfile(FRONTEND / name, SITE / name)
    copyfile("demo/search.js", SITE / "search.js")
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    html = html.replace('href="/reader.css"', 'href="reader.css"')
    html = html.replace('<script src="/workspace.js">',
                        '<script src="search.js"></script><script src="workspace.js">')
    (SITE / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
