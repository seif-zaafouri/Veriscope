import argparse
import json
from pathlib import Path

from sqlalchemy import create_engine

from veriscope.config import setting
from veriscope.tables.conditions import Ollama, propose
from veriscope.tables.qm9 import compare, extract, page_text
from veriscope.tables.store import load, save


def main():
    parser = argparse.ArgumentParser(description="Audit the QM9 energy comparison.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ollama", metavar="MODEL")
    args = parser.parse_args()
    rows = list(extract(args.folder))
    if len(rows) != 24:
        raise ValueError("Expected 24 energy measurements from the pinned tables")
    engine = create_engine(setting("DATABASE_URL", "sqlite://"))
    save(engine, rows)
    stored = load(engine, {m.source.digest for m in rows})
    engine.dispose()
    pair = {m.architecture: m for m in stored if m.target == "U0"
            and m.source.paper == "2102.09844"}
    a, b = pair["DimeNet++"], pair["EGNN"]
    report = dict(count=len(stored), A=a.model_dump(mode="json"),
                  B=b.model_dump(mode="json"), comparison=compare(a, b))
    if args.ollama:
        provider = Ollama(args.ollama)
        report["review"] = {}
        for paper, page in [("2102.09844", 8), ("2102.09844", 14), ("2011.14115", 4)]:
            text = " ".join(page_text(args.folder / (paper+".pdf"), page).split())
            report["review"][f"{paper}/{page}"] = propose(provider, text).model_dump()
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
