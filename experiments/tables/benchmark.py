import argparse
import csv
from hashlib import sha256
from pathlib import Path


from experiments.risk.data import annotations
from veriscope.tables.index import Paper, decode

ROOT = Path(__file__).parent


def papers():
    with (ROOT / "new.psv").open(encoding="utf8") as stream:
        return annotations() + list(csv.DictReader(stream, delimiter="|"))


def read(folder, paper):
    path = folder / (paper + ".pdf")
    manifest = [ROOT / "assets.txt", ROOT.parent / "atom" / "assets.txt"]
    hashes = {line.split()[1]: line.split()[0] for f in manifest for line in f.read_text().splitlines()}
    if sha256(path.read_bytes()).hexdigest() != hashes["atoms/" + path.name]:
        raise ValueError(f"Wrong PDF revision for {paper}")
    return decode(path)

def position(items, test):
    return next((i for i, item in enumerate(items, 1) if test(item)), None)


def evaluate(folder):
    for row in papers():
        pages = read(folder, row["paper"])
        index = Paper(pages)
        page = int(row["page"])
        if row["anchor"] not in " ".join(pages[page].split()):
            raise ValueError(row["paper"])
        for kind in ("direct", "paraphrase", "short"):
            base, tables = index.search(row[kind])
            distinct = list(dict.fromkeys(t.page for t in tables))
            yield dict(split=row["split"], paper=row["paper"], query=kind,
                       baseline=position(base, page.__eq__),
                       page=position(distinct, page.__eq__),
                       table=position(tables, lambda t: t.page == page and t.number == row["table"]
                                      and row["anchor"] in t.body))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    rows = list(evaluate(args.folder))
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("split n baseline@1/3 page@1/3 table@1/3")
    for split in ("train", "calibration", "test", "original", "new"):
        group = [r for r in rows if r["split"] == split or split == "original" and r["split"] != "new"]
        print(split, len(group), *(sum(r[key] is not None and r[key] <= k for r in group)
                                 for key in ("baseline", "page", "table") for k in (1, 3)))
