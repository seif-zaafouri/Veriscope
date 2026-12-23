"""Conservative readers for text tables. Never interpolate an absent cell."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import re

NUMBER = re.compile(r"[+−-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?")
MISSING = {"-", "–", "—", "N/A", "NA"}
UNITS = {"eV", "meV", "eV/Å", "meV/Å", "D", "kcal/mol", "kcal/mol/Å",
         "kJ/mol", "ms", "s", "%", "K", "Å", "nm", "cm", "mm", "m", "kg"}
METRICS = {"MAE", "RMSE", "MSE", "F1", "Accuracy", "Precision", "Recall", "AUROC", "AUC"}


@dataclass(frozen=True)
class Cell:
    file: str
    page: int
    table: str
    dataset: str | None
    model: str
    target: str
    metric: str
    unit: str
    value: str
    protocol: str | None
    header: str
    row: str
    caption: str

    def record(self):
        data = asdict(self)
        key = sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
        return dict(id=key, **data)


def context(caption):
    datasets = re.findall(r"\b(?:QM9|r?MD17|COLL|OC20|OC22|3BPA|CIFAR-?\d+|ImageNet|MNIST)\b", caption)
    explicit = re.search(r"\b(?:on (?:the )?|dataset[: ]+)([A-Z][\w.-]+) (?:dataset|test set|benchmark)", caption)
    dataset = datasets[0] if len(set(datasets)) == 1 else None
    if not datasets and explicit:
        dataset = explicit[1]
    metric = re.search(r"\b(MAE|RMSE|MSE|mean absolute errors?|root[- ]mean[- ]square errors?)\b", caption, re.I)
    label = metric[0].upper() if metric else None
    if label and label.startswith("MEAN"):
        label = "MAE"
    if label and label.startswith("ROOT"):
        label = "RMSE"
    return dataset, label


def aligned(fields, width):
    return len(fields) == width and all(NUMBER.fullmatch(x) or x in MISSING for x in fields)


def read_cells(file, table, lines):
    dataset, metric = context(table.caption)

    def make(model, target, unit, value, header, row, protocol=None, label=metric):
        return Cell(file, table.page, table.number, dataset, model, target, label,
                    unit, value, protocol, header, row, table.caption)

    for i, header in enumerate(lines):
        fields = header.split()
        rows = lines[i+1:]
        if not rows:
            continue
        if metric and re.match(r"^(Target|Property|Task) Units? ", header, re.I):
            models = fields[2:]
            if len(set(models)) != len(models):
                return
            for line in rows:
                parts = line.split()
                if len(parts) < 3 or parts[1] not in UNITS or not aligned(parts[2:],len(models)):
                    continue
                target, unit = parts[:2]
                if not target.isprintable() or target in {"mol","cal","kcal"}:
                    continue
                for model, value in zip(models, parts[2:]):
                    if value not in MISSING:
                        yield make(model, target, unit, value, header, line)
            return

        if metric and header.startswith("N ") and "training set size" in table.caption.lower():
            unit = re.search(r"\bin (kcal/mol|meV|eV)\b", table.caption)
            if not unit or "energy" not in table.caption.lower():
                return
            models = re.sub(r" \[\d+\]", "", header).split()[1:]
            for line in rows:
                n, *values = line.split()
                if not re.fullmatch(r"\d[\d,]*", n) or not aligned(values, len(models)):
                    break
                for model, value in zip(models,values):
                    if value not in MISSING:
                        yield make(model, "Energy", unit[1], value, header, line, "N="+n)
            return

        # QM9 tables often split superscripted units over several lines.
        # Only interpret the unambiguous suffix, preserving all earlier slots.
        if metric and fields[0] == "Task" and fields[-3:] == ["U", "U0", "ZPVE"]:
            units = []
            while rows:
                units.append(rows.pop(0))
                if units[-1].endswith("meV meV meV"):
                    break
            if not units[-1].endswith("meV meV meV") or "Units" not in units[0]:
                return
            head = "\n".join([header, *units])
            prefix = []
            for line in rows:
                parts = line.split()
                if NUMBER.fullmatch(parts[0]) or parts[0] in MISSING:
                    if not prefix or not aligned(parts,len(fields)-1):
                        prefix = []
                        continue
                    model = prefix[0].split()[0]
                elif (len(parts) >= len(fields) and aligned(parts[-len(fields)+1:],len(fields)-1)
                      and (len(parts) == len(fields) or
                           re.fullmatch(r"\([^)]+\)|\[\d+\]", " ".join(parts[1:1-len(fields)])))):
                    prefix = []
                    model = parts[0]
                else:
                    prefix = [line] if line not in {"†",":","*"} else prefix + [line]
                    continue
                if re.match(r"[A-Za-z]",model):
                    for target,value in zip(fields[-3:],parts[-3:]):
                        if value not in MISSING:
                            yield make(model.rstrip("*†"),target,"meV",value,head,"\n".join(prefix+[line]))
                prefix = []
            return

        if header == "Forces Energy" and metric and "meV/Å and meV" in table.caption:
            for line in rows:
                model, *values = line.split()
                if not aligned(values,2):
                    break
                for target,unit,value in zip(fields,["meV/Å","meV"],values):
                    if value not in MISSING:
                        yield make(model,target,unit,value,header,line)
            return

        if dataset == "OC20" and header == "Throughput S2EF validation S2EF test IS2RS IS2RE":
            if len(rows)<3 or rows[0].count("Energy MAE Force MAE Force cos EFwT") != 2:
                return
            if rows[1].count("meV ↓ meV/Å ↓") != 2:
                return
            head = "\n".join([header,*rows[:2]])
            training = rows[1].split()[-1]
            if training not in {"OC20", "OC-2M"}:
                return
            for line in rows[2:]:
                if line in ("OC20","OC-2M"):
                    training = line
                    continue
                model, *values = line.split()
                if not aligned(values,12) or model.startswith("OC20+"):
                    break
                for split, start in [("validation",1), ("test",5)]:
                    for offset,(target,unit) in enumerate([("Energy","meV"),("Force","meV/Å")]):
                        value = values[start+offset]
                        if value not in MISSING:
                            yield make(model,target,unit,value,head,training+"\n"+line,
                                       f"S2EF {split} · train {training}", "MAE")
            return

        if fields[:3] == ["Model","Target","Unit"] and len(fields)>3:
            labels = fields[3:]
            if not set(labels) <= METRICS or len(set(labels)) != len(labels):
                return
            for line in rows:
                parts = line.split()
                if len(parts)<4 or parts[2] not in UNITS or not aligned(parts[3:],len(labels)):
                    continue
                for key,value in zip(labels,parts[3:]):
                    if value not in MISSING:
                        yield make(parts[0],parts[1],parts[2],value,header,line,label=key)
            return

        if metric and fields[0] == "Molecule" and "MD-17" in table.caption:
            if "[meV]" not in table.caption or "[meV/˚A]" not in table.caption:
                return
            dataset = "rMD17" if "revised" in table.caption else "MD17" if "original" in table.caption else None
            models = re.findall(r"[^ ]+(?: \(l=\d+\))?",header[9:])
            molecule = None
            for line in rows:
                parts = line.split()
                if len(parts)>2 and parts[1]=="Energy":
                    molecule = parts[0]
                    parts = parts[1:]
                elif parts[0] != "Forces":
                    molecule = None
                if not molecule or not aligned(parts[1:],len(models)):
                    continue
                for model,value in zip(models,parts[1:]):
                    if value not in MISSING:
                        yield make(model,parts[0],"meV" if parts[0]=="Energy" else "meV/Å",
                                   value,header,line,molecule)
            return

        # General flat tables, e.g. Model MAE (meV) RMSE (meV).
        if fields[0] in {"Model","Method","Architecture"}:
            columns = re.sub(r"\s+([\[(])",r"\1",header).split()[1:]
            specs = [re.fullmatch(r"([\w-]+)(?:\(([^)]+)\)|\[([^]]+)\])?", c) for c in columns]
            if not specs or not all(specs):
                continue
            unit_hint = re.search(r"in units of \[([^]]+)\]",table.caption)
            for line in rows:
                parts = re.sub(r" \[\d+\]", "", line).split()
                if len(parts)<2 or not aligned(parts[1:],len(specs)):
                    continue
                for spec,value in zip(specs,parts[1:]):
                    unit = spec[2] or spec[3] or (unit_hint[1] if unit_hint else None)
                    label = spec[1] if spec[1] in METRICS else metric
                    if label and unit in UNITS and value not in MISSING:
                        target = spec[1] if spec[1] not in METRICS else "—"
                        yield make(parts[0],target,unit,value,header,line,label=label)
            return


def compare(a, b):
    if re.search(r"different.{0,30}(?:splits|partitions)", a.caption+" "+b.caption, re.I):
        return "incompatible", "Partitions différentes signalées dans la légende."
    if a.dataset is None or b.dataset is None or "—" in (a.target, b.target):
        return "unknown", "Jeu de données ou cible non identifié."
    for key, label in [("dataset","jeu de données"),("target","cible"),("metric","métrique"),
                       ("unit","unité"),("protocol","protocole")]:
        if getattr(a,key) != getattr(b,key):
            return "incompatible", "Écart de "+label+" entre les deux mesures."
    if (a.file,a.page,a.table)!=(b.file,b.page,b.table):
        return "unknown", "Même métrique et même cible. Identité des partitions non vérifiée entre tableaux."
    return "reported", "Même tableau et même mesure. Vérifie les conditions avant de conclure."
