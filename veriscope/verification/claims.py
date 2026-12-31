"""Local, source-scoped checks. No similarity threshold is a truth label."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
import json
from pathlib import Path
import re

from fastapi import HTTPException
import pypdfium2 as pdfium

from veriscope.api import workspace
from veriscope.verification import nli
from veriscope.tables.index import extract
from veriscope.tables.measurements import read_cells

MODEL_PATH = Path(__file__).resolve().parents[1] / "data" / "claim_model.json"
CALIBRATION = json.loads(MODEL_PATH.read_text())

REF = re.compile(r"\[([1-9]\d{0,2})\]")
NUMBER = r"[+−-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][+-]?\d{1,3})?"
VALUE = rf"(?P<value>{NUMBER})\s*(?P<unit>meV/Å|eV/Å|meV|eV|kcal/mol/Å|kcal/mol|kJ/mol|D|ms|s|%|K|Å|nm|cm|mm|m|kg)"
METRIC = r"(?P<metric>MAE|RMSE|MSE|F1|Accuracy|Precision|Recall|AUROC|AUC)"
SCOPE = r"(?P<dataset>[\w.-]+)\s+(?P<target>[^\s;]+)"
VERB = r"(?i:reports?|reported|achieves?|achieved|records?|obtient|affiche|rapporte|a obtenu)"
MODEL = r"(?P<model>[^;\n]{1,65}?)"
PROTOCOL = r"(?:\s+\((?P<protocol>[^\n]{1,90})\))?"
PATTERNS = [re.compile(p+PROTOCOL) for p in [
    rf"{MODEL} {VERB} (?:(?:a |an |une )?{METRIC} (?:of |de )?)?{VALUE} (?:on|sur|for|pour) {SCOPE}",
    rf"{MODEL} {VERB} {VALUE} {METRIC} (?:on|sur|for|pour) {SCOPE}",
    rf"{MODEL} {SCOPE} {METRIC}\s*[:=]\s*{VALUE}",
    rf"{MODEL} {VERB} {VALUE}",
]]
BIB = re.compile(r"arXiv:|\bpp\.|doi:|Proceedings|\bReferences\b", re.I)


@dataclass
class Page:
    file: str
    page: int
    text: str
    cells: list


def load_page(file, page, table=None):
    path = workspace.resolve(file)
    with workspace.pdf_lock, pdfium.PdfDocument(path) as pdf:
        if page < 1 or page > len(pdf):
            raise HTTPException(404, "Page introuvable.")
        obj = pdf[page-1]
        text = obj.get_textpage().get_text_bounded()
    cells = [c for t, lines in extract({page:text}, with_lines=True)
             if table is None or t.number == table for c in read_cells(file, t, lines)]
    return Page(file, page, text, cells)


def parse_measurement(text):
    text = normalize(text)
    return next((m for p in PATTERNS if (m:=p.fullmatch(text))),None)


def split(answer):
    # Attach detached trailing references to the preceding sentence, never to both.
    def attach(line):
        if REF.match(line.lstrip()):
            return line
        return re.sub(r"([.!?])[ \t]+((?:\[\d+\][ \t]*)+)(?=\s|$|[.!?])",
                      lambda m: " "+m[2].strip()+m[1], line)
    answer = "\n".join(attach(line) for line in answer.splitlines())
    for line in re.split(r"(?<=[.!?])\s+|[;\n]+|(?<=\])\s+(?:and|et|but|mais)\s+",answer):
        text = REF.sub("",line).strip().strip("•* ").rstrip(".!?").strip()
        if text:
            text = " ".join(text.split())
            refs = list(dict.fromkeys(map(int,REF.findall(line))))
            # Share trailing citations only across two complete measurement clauses.
            clauses = re.split(r"\s+(?:and|et|while|tandis que)\s+", text, maxsplit=1)
            if (len(clauses)==2 and all(parse_measurement(part) for part in clauses)
                    and re.fullmatch(r"[^\[]+?(?:\s*\[\d+\])+[.!?]?",line.strip())):
                yield from ((part, refs) for part in clauses)
            else:
                yield text, refs


def normalize(text):
    return " ".join(text.replace("₀","0").replace("μ","µ").replace("−","-").split())


def quantity(value, unit):
    # Convert only exact energy scales. Preserve dimensions and unit case.
    num = Decimal(normalize(value).replace(",","."))
    if unit in ("eV","eV/Å"):
        return Decimal((num.as_tuple().sign, num.as_tuple().digits, num.as_tuple().exponent + 3)), "m"+unit
    return num, unit


def compatible_rounding(reported, published):
    # A midpoint can round in either direction depending on the convention.
    with localcontext() as ctx:
        ctx.prec = max(len(v.as_tuple().digits) for v in (reported, published)) + 3
        step = Decimal(1).scaleb(reported.as_tuple().exponent)
        return abs(published - reported) <= step / 2


def numeric(match, pages):
    fields = match.groupdict()
    pool = [(i,c) for i,p in pages.items() for c in p.cells
            if normalize(c.model).casefold()==fields["model"].casefold()]
    for key in ("dataset","target","metric","protocol"):
        if fields.get(key):
            pool = [(i,c) for i,c in pool if normalize(getattr(c,key) or "") == fields[key]]
    if not pool:
        return "insufficient","Aucune cellule ne correspond au contexte indiqué.", []
    scopes = {(c.dataset,c.target,c.metric,c.protocol) for _,c in pool}
    if len(scopes)!=1 or any(not c.dataset or c.target=="—" for _,c in pool):
        return "insufficient","Plusieurs mesures possibles ou contexte incomplet.", []
    if not fields.get("protocol") and any(c.protocol for _,c in pool):
        return "insufficient","Précise le protocole ou le sous-ensemble.", []
    try:
        value, unit = quantity(fields["value"],fields["unit"])
        values = {quantity(c.value,c.unit) for _,c in pool}
    except (InvalidOperation, ValueError):
        return "insufficient","Valeur illisible.", []
    evidence = [dict(ref=i, table=c.table, row=c.row, header=c.header,
                     context=" · ".join(filter(None,[c.model,c.dataset,c.target,c.metric,
                                                    c.value+" "+c.unit,c.protocol])))
                for i,c in pool[:6]]
    if len(values)!=1 or next(iter(values))[1]!=unit:
        return "insufficient","Valeurs divergentes ou unités non comparables.", evidence
    if (value,unit) in values:
        return "supported","Valeur retrouvée dans le tableau cité.", evidence
    published = next(iter(values))[0]
    if compatible_rounding(value, published):
        return "rounding","Un arrondi peut expliquer cet écart. Vérifie la précision publiée.", evidence
    return "contradicted","La valeur publiée diffère pour cette même mesure.", evidence


def prose(text, pages):
    if len(text.split())<4 or BIB.search(text):
        return "insufficient","Aucune phrase probante identifiée.", []
    opposite = re.sub(r"\b(is|are|can|will|does|do) (not )?",
                      lambda m: m[1]+(" " if m[2] else " not "),text,count=1)
    found = set()
    evidence = []
    for i,p in pages.items():
        for sentence in re.split(r"(?<=[.!?])\s+",normalize(p.text)):
            quote = sentence.rstrip(".!?")
            if quote in (text,opposite) and not BIB.search(quote):
                found.add(quote==text)
                evidence.append(dict(ref=i,row=sentence))
    if found=={True}:
        return "supported","Phrase identique dans la source.", evidence[:4]
    if found=={False}:
        return "contradicted","Négation explicite dans la source.", evidence[:4]
    return "insufficient","Sources divergentes ou aucune correspondance littérale.", evidence[:4]


def verify(answer, pages):
    checks = []
    for text, refs in split(answer):
        cited = {i:pages[i] for i in refs if i in pages}
        match = None
        if not refs or len(cited)!=len(refs):
            result = "insufficient","Référence absente ou inaccessible.", []
        else:
            normalized = normalize(text)
            match = parse_measurement(normalized)
            if match:
                result = numeric(match,cited)
            else:
                result = prose(normalized,cited)
                if result[0] == "insufficient" and not result[2]:
                    result = nli.assess(normalized, cited) or result
        status,reason,evidence = result
        verdict = "insufficient" if status == "rounding" else status
        check = dict(text=text, refs=refs, status=verdict, reason=reason, evidence=evidence)
        if match:
            check["comparison"] = {
                "supported": "exact", "contradicted": "different"
            }.get(status, "rounding" if status == "rounding" else "unresolved")
            if check["comparison"] != "unresolved":
                check["calibration"] = CALIBRATION.get(check["comparison"])
        checks.append(check)
    return checks


def audit(answer, citations):
    pages = {}
    for c in citations:
        try:
            pages[c["id"]] = load_page(c["file"],c["page"])
        except (HTTPException, ValueError, RuntimeError, OSError, pdfium.PdfiumError):
            continue
    return verify(answer,pages)
