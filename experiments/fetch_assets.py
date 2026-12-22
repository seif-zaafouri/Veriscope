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


def fetch(root, pdfs=False):
    manifest = Path(__file__).with_name("atom") / "assets.txt"
    for line in manifest.read_text().splitlines():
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
    args = parser.parse_args()
    fetch(args.root, args.pdfs)
