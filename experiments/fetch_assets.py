"""Fetch pinned model assets and optional PDFs outside the repository."""
import argparse
from hashlib import file_digest
from pathlib import Path
import time

import httpx


def check(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected contents for {path}. Check the upstream revision.")


def fetch(root, pdfs=False, tables=False, qm9=False, specter=False):
    manifest = Path(__file__).with_name("atom") / "assets.txt"
    lines = manifest.read_text().splitlines()
    if specter:
        lines.extend(manifest.with_name("specter.txt").read_text().splitlines())
    if qm9:
        lines = [line for line in lines if line.split()[1] in {"atoms/2102.09844.pdf", "atoms/2011.14115.pdf"}]
        pdfs = True
    if tables:
        from experiments.risk.data import annotations
        names = {"atoms/" + row["paper"] + ".pdf" for row in annotations()}
        lines = [line for line in lines if line.split()[1] in names]
        lines.extend((manifest.parent.parent / "tables" / "assets.txt").read_text().splitlines())
        pdfs = True
    for line in lines:
        digest, name, url = line.split()
        if not pdfs and name.endswith(".pdf"):
            continue
        path = root / name
        if path.exists():
            check(path, digest)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        try:
            with httpx.stream("GET", url, follow_redirects=True, timeout=120) as response:
                response.raise_for_status()
                with tmp.open("wb") as stream:
                    for chunk in response.iter_bytes():
                        stream.write(chunk)
            check(tmp, digest)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        if name.endswith(".pdf"):
            time.sleep(3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--pdfs", action="store_true")
    parser.add_argument("--tables", action="store_true", help="Only the 18 table benchmark PDFs")
    parser.add_argument("--specter", action="store_true", help="Also download scientific SPECTER weights")
    args = parser.parse_args()
    fetch(args.root, args.pdfs, args.tables, specter=args.specter)
