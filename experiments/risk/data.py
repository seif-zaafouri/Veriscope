import csv
from hashlib import sha256
from pathlib import Path

import pypdfium2 as pdfium

ROOT = Path(__file__).parent


def annotations():
    with (ROOT / "pages.psv").open(encoding="utf8") as stream:
        return list(csv.DictReader(stream, delimiter="|"))


def load_pages(folder, row):
    path = folder / (row["paper"] + ".pdf")
    manifest = (ROOT.parent / "atom" / "assets.txt").read_text().splitlines()
    hashes = {name: digest for digest, name, _ in map(str.split, manifest)}
    if sha256(path.read_bytes()).hexdigest() != hashes["atoms/" + path.name]:
        raise ValueError(f"Wrong revision: {path}")
    pages = {}
    with pdfium.PdfDocument(path) as pdf:
        for i in range(len(pdf)):
            page = pdf[i]
            pages[i+1] = " ".join(page.get_textpage().get_text_bounded().split())
            page.close()
    if row["anchor"] not in pages[int(row["page"])]:
        raise ValueError(f"Missing annotated cells in {path}")
    return pages
