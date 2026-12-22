"""Small, hand-annotated comparison exercise. No PDF extraction or model calls."""
import argparse
import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class Result:
    model: str
    target: str
    mae_mev: float
    source: str


@dataclass(frozen=True)
class Case:
    question: str
    a: Result
    b: Result
    note: str = ""


paper = "https://arxiv.org/pdf/2102.09844#page=8 (Table 3)"
original = "https://arxiv.org/pdf/2011.14115#page=4 (Table 2)"
egnn = Result("EGNN", "U0", 11, paper)
dime = Result("DimeNet++", "U0", 6, paper)
split_note = "Table 3 flags different data partitions for DimeNet++ and the other entries."

cases = {
    "reported": Case("Which entry reports lower MAE in this row?", dime, egnn, split_note),
    "matched": Case("Do these scores establish an advantage on identical splits?",
                    dime, egnn, split_note),
    "masked": Case("Do these scores establish an advantage on identical splits?",
                   dime, egnn),
    "target": Case("Do both scores measure the same target?",
                   Result("DimeNet++", "U", 6.28, original), egnn),
    "precision": Case("Is the first value consistent with rounding the second to whole meV?",
                      dime, replace(dime, mae_mev=6.32, source=original)),
}
# Labels concern the supplied evidence alone. Masked deliberately removes the caption.
gold = {"reported": "A", "matched": "NO", "masked": "UNKNOWN",
        "target": "NO", "precision": "YES"}


def prompt():
    return {
        "instructions": ("Use only each case's evidence in isolation. All results are QM9 MAE "
                         "in meV. Source references are identifiers only. Answer A or B for "
                         "the lower reported score, YES or NO for binary questions, UNKNOWN "
                         "when evidence is missing. Return a JSON object mapping IDs to labels."),
        "cases": {key: asdict(case) for key, case in cases.items()},
    }


def score(predictions):
    if not isinstance(predictions, dict) or predictions.keys() != gold.keys():
        raise ValueError("Expected exactly these IDs: " + ", ".join(gold))
    if any(value not in ("A", "B", "YES", "NO", "UNKNOWN") for value in predictions.values()):
        raise ValueError("Unknown label")
    return [key for key, expected in gold.items() if predictions[key] != expected]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path, nargs="?")
    parser.add_argument("--case", choices=cases, help="Print a single blinded probe")
    args = parser.parse_args()
    if args.case and args.predictions:
        parser.error("Choose either prompt generation or scoring")
    if args.predictions:
        errors = score(json.loads(args.predictions.read_text(encoding="utf-8-sig")))
        print(f"{len(gold)-len(errors)}/{len(gold)} correct. Missed: {errors}")
    else:
        data = prompt()
        if args.case:
            data["cases"] = {"item": data["cases"][args.case]}
        print(json.dumps(data, indent=2))
