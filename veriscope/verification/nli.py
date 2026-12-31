"""Optional English text inference, scoped to the pages actually cited."""
from functools import lru_cache
import json
import logging
import os
from pathlib import Path
import re
import unicodedata

import numpy as np
from veriscope.retrieval.semantic import MiniLM

LABELS = ("contradiction", "entailment", "neutral")
LIMIT = 0.90
STOP = set("the and with this that for are was from does have not can uses its".split())
BIB = re.compile(r"arXiv:|doi:|Proceedings|\bpp\.|References\b", re.I)


@lru_cache(maxsize=1)
def load(folder):
    root = Path(folder)
    labels = json.loads((root/"config.json").read_text())["id2label"]
    if labels != {str(i):label for i,label in enumerate(LABELS)}:
        raise ValueError("Unexpected NLI labels")
    model = MiniLM(root, 512)
    model.tokenizer.no_truncation()
    return model


def words(text):
    return set(re.findall(r"[\w+]{3,}", text.casefold())) - STOP


def candidates(text, page):
    body = unicodedata.normalize("NFKC", page).replace("\x02", "")
    body = re.sub(r"(?<=[a-z])-\s*\n\s*(?=[a-z])", "", body)
    body = re.split(r"(?im)^\s*references\s*$", body)[0]
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(body.split()))
    terms = words(text)
    anchors = {w.casefold().rstrip("s") for w in re.findall(r"\b[A-Za-z]*[A-Z][A-Za-z]*[A-Z][A-Za-z0-9+]*", text)}
    expansion = re.search(r"\bstands for (.+)$", text, re.I)
    ranked = {}
    for i, sentence in enumerate(sentences):
        for passage in (sentence, " ".join(sentences[max(0,i-1):i+1])):
            if not 15 <= len(passage) <= 1100 or BIB.search(passage):
                continue
            tokens = words(passage)
            if not anchors <= {w.rstrip("s") for w in tokens}:
                continue
            if expansion and not words(expansion[1]) <= tokens:
                continue
            overlap = len(terms & tokens)
            if overlap >= 2:
                ranked[passage] = (overlap, -len(passage))
    return sorted(ranked, key=ranked.get, reverse=True)[:3]


def predict(model, pairs):
    logits, _ = model.forward(pairs)
    if logits.shape != (len(pairs), 3) or not np.isfinite(logits).all():
        raise ValueError("Invalid NLI output")
    weights = np.exp(logits - logits.max(axis=1, keepdims=True))
    return weights / weights.sum(axis=1, keepdims=True)


def assess(text, pages):
    folder = os.getenv("PAPERTRACE_NLI")
    # Leave quantities to the structured reader. A tensor rank is a text descriptor.
    if (not folder or len(text)>400 or len(text.split())<4 or len(pages)>3 or BIB.search(text)
            or re.search(r"\d", re.sub(r"\brank-\d+\b", "", text))):
        return None
    try:
        model = load(folder)
        pairs = []
        for ref, page in pages.items():
            for passage in candidates(text, page.text):
                if not set(re.findall(r"\brank-\d+\b", text)) <= set(re.findall(r"\brank-\d+\b", passage)):
                    continue
                if len(model.tokenizer.encode(passage, text).ids) <= 512:
                    pairs.append((ref, passage))
        if not pairs:
            return None
        scores = predict(model, [(p, text) for _, p in pairs])
    except Exception:
        logging.getLogger(__name__).warning("Local NLI unavailable. Keeping literal verdict.", exc_info=True)
        return None
    evidence = []
    for (ref, passage), probs in zip(pairs, scores, strict=True):
        label = LABELS[int(probs.argmax())]
        if label != "neutral" and max(probs) >= LIMIT:
            evidence.append(dict(ref=ref, row=passage, relation=label, score=round(float(max(probs)), 4)))
    # Keep one witness per relation and page, including opposing evidence.
    evidence = list({(e["ref"], e["relation"]): e
                     for e in sorted(evidence, key=lambda e: e["score"])}.values())
    relations = {e["relation"] for e in evidence}
    if len(relations)>1:
        return "insufficient", "Les passages donnent des indications contradictoires.", evidence
    if {e["ref"] for e in evidence} != set(pages):
        return "insufficient", "Le modèle ne peut pas conclure à partir des citations.", evidence
    if relations == {"entailment"}:
        return "supported", "Reformulation appuyée par la source selon le modèle.", evidence
    return "contradicted", "Contradiction détectée par le modèle.", evidence
