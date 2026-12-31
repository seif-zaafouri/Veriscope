"""Page retrieval on 15 PDFs. One annotated relevant page per question."""
import argparse
import csv
from math import log2
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import pypdfium2 as pdfium

from experiments.fetch_assets import check
from experiments.risk.data import annotations
from veriscope.retrieval.library import Index, pages


def extract(folder):
    # Use the same PDFium text layer as the annotation tool.
    for path in sorted(folder.glob("*.pdf")):
        with pdfium.PdfDocument(path) as pdf:
            for i in range(len(pdf)):
                page = pdf[i]
                text = page.get_textpage().get_text_bounded()
                page.close()
                if text.strip():
                    yield path.name, i+1, text


def run(folder, output, modes, pdfium_text=False):
    manifest = Path(__file__).parent / "atom" / "assets.txt"
    pdfs = {Path(name).name: digest for digest, name, _ in map(str.split, manifest.read_text().splitlines())
            if name.endswith(".pdf")}
    if set(pdfs) != {p.name for p in folder.glob("*.pdf")}:
        raise ValueError("Supply the 15 original PDFs only")
    for name, digest in pdfs.items():
        check(folder/name, digest)
    warnings = []
    index = Index(extract(folder) if pdfium_text else pages(folder, warnings))
    indexed = {(r["file"], r["page"]) for r in index.rows}
    for row in annotations():
        if (row["paper"]+".pdf", int(row["page"])) not in indexed:
            raise ValueError("Missing annotated page in " + row["paper"])
    print(len(index.rows), "chunks", flush=True)
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["method", "split", "paper", "page", "variant", "rank_at_5", "ms"])
        for mode in modes:
            index.search("warmup", mode)
            ranks, times = [], []
            for row in annotations():
                for variant in ("direct", "paraphrase", "short"):
                    start = perf_counter()
                    hits = index.search(row[variant], mode)
                    ms = (perf_counter()-start)*1000
                    rank = next((i for i, h in enumerate(hits, 1) if
                                 (h["file"], h["page"]) == (row["paper"]+".pdf", int(row["page"]))), 0)
                    ranks.append(rank)
                    times.append(ms)
                    writer.writerow([mode, row["split"], row["paper"], row["page"], variant, rank, round(ms,2)])
            stream.flush()
            print(mode, *[round(v, 4) for v in (mean(bool(r) for r in ranks),
                  mean(1/r if r else 0 for r in ranks), mean(1/log2(r+1) if r else 0 for r in ranks),
                  median(times))], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pdfium", action="store_true")
    parser.add_argument("--modes", nargs="+", default=[
        "fusion", "bm25", "dense", "hybrid", "rerank", "specter", "specter_hybrid", "specter_rerank"])
    args = parser.parse_args()
    run(args.folder, args.output, args.modes, args.pdfium)
