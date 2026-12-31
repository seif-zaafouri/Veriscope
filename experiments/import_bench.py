"""Time a batch from staging to the last committed page in a disposable stack."""

import argparse
from io import BytesIO
import json
from time import monotonic, sleep
from uuid import uuid4

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import text

from veriscope.api.imports_api import submit
from veriscope.config import setting
from veriscope.ingestion import catalog


def paper(label):
    pdf = PdfWriter()
    page = pdf.add_blank_page(400, 400)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 30 300 Td (Sample {label}) Tj ET".encode("ascii"))
    page[NameObject("/Contents")] = stream
    buf = BytesIO()
    pdf.write(buf)
    return buf.getvalue()


def batch(size, timeout=300):
    prefix = uuid4().hex
    files = [(f"{prefix}-{i}.pdf", paper(f"{prefix}-{i}")) for i in range(size)]
    start = monotonic()
    for name, data in files:
        submit(name, data)
    while True:
        with catalog.database().connect() as conn:
            counts = dict(
                conn.execute(
                    text("""SELECT state,count(*) FROM imports
                WHERE filename LIKE :prefix GROUP BY state"""),
                    {"prefix": prefix + "-%"},
                ).all()
            )
        elapsed = monotonic() - start
        if counts == {"ready": size}:
            break
        if elapsed > timeout or counts.keys() - {"ready", "queued"}:
            raise RuntimeError(f"Unfinished batch {prefix}: {counts}")
        sleep(0.02)
    with catalog.database().begin() as conn:
        rows = conn.scalar(
            text("""SELECT count(*) FROM passages JOIN imports USING(digest)
            WHERE filename LIKE :prefix AND body LIKE :body"""),
            {"prefix": prefix + "-%", "body": "Sample " + prefix + "-%"},
        )
        if rows != size:
            raise RuntimeError(f"Expected {size} passages, got {rows}")
        conn.execute(
            text("DELETE FROM imports WHERE filename LIKE :prefix"),
            {"prefix": prefix + "-%"},
        )
    return {
        "documents": size,
        "seconds": round(elapsed, 3),
        "docs_per_second": round(size / elapsed, 1),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--disposable",
        action="store_true",
        required=True,
        help="Confirm this database and broker are dedicated to benchmarking",
    )
    parser.add_argument("--sizes", nargs="+", type=int, default=[10, 100, 1000])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if setting("MODELS"):
        parser.error("Use a lexical-only stack for this benchmark")
    catalog.initialize()
    batch(4)
    for size in args.sizes:
        for trial in range(args.repeats):
            print(json.dumps({"trial": trial + 1, **batch(size)}), flush=True)
