"""Search one paper and print table blocks with PDF page references."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path


from veriscope.tables.index import Paper, decode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("query")
    args = parser.parse_args()
    pages = decode(args.pdf)
    baseline, hits = Paper(pages).search(args.query)
    print(json.dumps(dict(paper=args.pdf.name, tables=[asdict(t) for t in hits[:3]],
                          text_pages=baseline[:3]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
