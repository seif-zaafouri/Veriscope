"""Two table readers for the specific QM9 layouts in the pilot corpus."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import re
from typing import Literal

import pypdfium2 as pdfium
from pydantic import BaseModel, ConfigDict, Field


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    paper: str
    digest: str
    page: int = Field(gt=0)
    table: int = Field(gt=0)
    header: str
    row: str
    caption: str


class Measurement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    architecture: str = Field(min_length=1)
    dataset: Literal["QM9"] = "QM9"
    target: Literal["U", "U0"]
    metric: Literal["MAE"] = "MAE"
    value: Decimal = Field(ge=0, allow_inf_nan=False)
    unit: Literal["meV", "eV"]
    source: Source
    split_counts: tuple[int, int, int] | None = None
    split_quote: str | None = None

    @property
    def mev(self):
        return self.value * (1000 if self.unit == "eV" else 1)


def page_text(path, number):
    with pdfium.PdfDocument(path) as document:
        page = document[number-1]
        return page.get_textpage().get_text_bounded().replace("\r", "")


def egnn(text, digest):
    lines = text.splitlines()
    header = next((line for line in lines if line.startswith("Task ")), "")
    if not header:
        raise ValueError("Missing EGNN header")
    columns = header.split()[1:]
    units = lines[lines.index(header)+1]
    if not units.endswith("bohr3 meV meV meV") or columns[-3:] != ["U", "U0", "ZPVE"]:
        raise ValueError("Unexpected EGNN energy columns")
    caption = re.search(r"Table 3\. Mean Absolute Error .*?QM9 dataset\.(?: \*DimeNet\+\+ .*?listed here\.)?",
                        " ".join(text.split()))
    if not caption:
        raise ValueError("Missing QM9 caption")
    split = re.search(r"(\d+)K molecules for training, (\d+)K for validation and (\d+)K for testing\.",
                      " ".join(text.split()))
    for line in lines[lines.index(units)+1:]:
        if line.startswith("Table 3."):
            break
        if not line.strip():
            continue
        name, *values = line.split()
        if len(values) != len(columns):
            raise ValueError("Unexpected EGNN row width")
        source = Source(paper="2102.09844", digest=digest, page=8, table=3,
                        header=header+"\n"+units, row=line, caption=caption[0])
        for target in ("U", "U0"):
            value = values[columns.index(target)]
            if value == "-":
                continue
            own = name == "EGNN" and split
            yield Measurement(architecture=name.rstrip("*"), target=target, value=value,
                              unit="meV", source=source,
                              split_counts=tuple(int(n)*1000 for n in split.groups()) if own else None,
                              split_quote=split[0] if own else None)


def dimenet(text, digest):
    caption = re.search(r"Table 2: MAE on the QM9 dataset\..*?faster than DimeNet\.",
                        " ".join(text.split()))
    if not caption:
        raise ValueError("Missing DimeNet++ caption")
    lines = text.splitlines()
    header = next((line for line in lines if line.startswith("Target Unit ")), "")
    if not header:
        raise ValueError("Missing DimeNet++ header")
    models = header.split()[2:]
    for line in lines[lines.index(header)+1:]:
        if line.startswith("std. MAE"):
            break
        if not re.match(r"^U0? ", line):
            continue
        target, unit, *values = line.split()
        source = Source(paper="2011.14115", digest=digest, page=4, table=2,
                        header=header, row=line, caption=caption[0])
        for name, value in zip(models, values, strict=True):
            yield Measurement(architecture=name, target=target, unit=unit, value=value, source=source)


def extract(folder):
    manifest = Path(__file__).resolve().parents[1] / "atom" / "assets.txt"
    hashes = {name: digest for digest, name, url in
              (line.split() for line in manifest.read_text().splitlines())}
    for paper, page, reader in [("2102.09844", 8, egnn), ("2011.14115", 4, dimenet)]:
        path = Path(folder) / (paper + ".pdf")
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != hashes["atoms/" + path.name]:
            raise ValueError(f"Unrecognized PDF revision: {path.name}")
        yield from reader(page_text(path, page), digest)


def compare(a, b):
    """Only assess a direct ranking under identical data partitions."""
    if a.target != b.target:
        return dict(lower=None, verdict="incompatible", reason="different targets")
    lower = "tie" if a.mev == b.mev else ("A" if a.mev < b.mev else "B")
    same_table = (
        a.source.digest == b.source.digest and a.source.table == b.source.table
        and a.source.page == b.source.page)
    if (same_table and a.source.paper == b.source.paper == "2102.09844"
            and (a.architecture == "DimeNet++") != (b.architecture == "DimeNet++")
            and a.source.caption == b.source.caption
            and "different train/val/test partitions" in a.source.caption):
        return dict(lower=lower, verdict="incompatible", reason="caption reports different splits")
    if a.split_counts and b.split_counts and a.split_counts != b.split_counts:
        return dict(lower=lower, verdict="incompatible", reason="different split sizes")
    return dict(lower=lower, verdict="unknown", reason="identical split membership unverified")
