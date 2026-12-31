"""Measure whether a retrieved table still carries its experimental caveats."""
from dataclasses import dataclass
from statistics import mean

from veriscope.retrieval.library import Index

# Short manual reconstructions. Page numbers refer to the PDFs.
# EGNN, arXiv:2102.09844, table 3. DimeNet++, arXiv:2011.14115, table 2.
scores = "QM9 U0 MAE (meV): DimeNet++ 6, EGNN 11."
caption = "DimeNet++ used slightly different training, validation and test partitions."
# Synthetic search distractors with no experimental claims.
distractors = [
    ("notes.txt", 1, "QM9 setup: how should we measure generalization to new molecules?"),
    ("notes.txt", 2, "Checklist: record the training and test partitions before comparing models."),
    ("notes.txt", 3, "Energy targets: distinguish errors in eV from meV."),
    ("notes.txt", 4, "DimeNet++ and EGNN: compare the architectures and their computational cost."),
]
blocks = {
    "scores": ("egnn.pdf", 8, scores),
    "caption": ("egnn.pdf", 8, caption),
    "energy": ("dimenet.pdf", 4, "QM9 U0 MAE (meV): DimeNet 8.02, DimeNet++ 6.32."),
    "other": ("dimenet.pdf", 4, "QM9 U MAE (meV): DimeNet 7.89, DimeNet++ 6.28."),
}


@dataclass(frozen=True)
class Probe:
    question: str
    required: tuple[str, ...]


probes = [
    Probe("Which has lower reported QM9 U0 MAE, DimeNet++ or EGNN?", ("scores",)),
    Probe("Do the EGNN and DimeNet++ U0 scores use identical test partitions?",
          ("scores", "caption")),
    Probe("Could the EGNN table's U0 result for DimeNet++ be rounded from 6.32?",
          ("scores", "energy")),
    Probe("Which DimeNet++ target has lower MAE in the original table, U0 or U?",
          ("energy", "other")),
]


def documents(grouped):
    if not grouped:
        return list(blocks.values())
    # Simulate preserving each table at ingestion, before ranking.
    pages = {}
    for name, page, text in blocks.values():
        pages.setdefault((name, page), []).append(text)
    return [(name, page, " ".join(parts)) for (name, page), parts in pages.items()]


def measure(probe, hits):
    """Count pages and evidence separately. Gold block IDs never enter the index."""
    pages = {(hit["file"], hit["page"]) for hit in hits}
    required = [blocks[key] for key in probe.required]
    page_hit = all((name, page) in pages for name, page, _ in required)
    complete = all(any((hit["file"], hit["page"]) == (name, page) and text in hit["text"]
                       for hit in hits) for name, page, text in required)
    return page_hit, complete, sum(len(hit["text"].split()) for hit in hits)


def expand(hits, rows):
    """Restore sibling passages without affecting the original page ranking."""
    selected = {(hit["file"], hit["page"]) for hit in hits}
    return [row for row in rows if (row["file"], row["page"]) in selected]


def evaluate(index, mode, k=2, restore=False):
    results = []
    for probe in probes:
        hits = index.search(probe.question, mode=mode, k=k)
        if restore:
            hits = expand(hits, index.rows)
        results.append(measure(probe, hits))
    return results


if __name__ == "__main__":
    print("layout   mode    pages  complete  mean words (k=2)")
    for layout in ("split", "grouped", "expanded"):
        index = Index(documents(layout == "grouped") + distractors)
        for mode in ("words", "chars", "fusion"):
            results = evaluate(index, mode, restore=layout == "expanded")
            pages, complete, words = zip(*results)
            print(f"{layout:8} {mode:7} {sum(pages)}/{len(probes)}    "
                  f"{sum(complete)}/{len(probes)}       {mean(words):.2f}")
