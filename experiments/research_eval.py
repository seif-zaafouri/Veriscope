"""Equal final passage budget for one BM25 search and bounded research."""
import json

from experiments.atom_eval import cases, corpus
from veriscope.agents.research import run
from veriscope.retrieval.library import Index


def evaluate():
    indexes = {}
    for n, case in enumerate(cases, 1):
        if case.hidden not in indexes:
            indexes[case.hidden] = Index((str(i), 1, text) for i, text in corpus.items() if i != case.hidden)
        index = indexes[case.hidden]
        state = run(index, case.question, limit=3)
        yield dict(case=n, expected=case.required, hidden=case.hidden,
                   baseline=[int(h["file"]) for h in index.search(case.question, "bm25", 3)],
                   research=[int(h["file"]) for h in state["hits"]],
                   tasks=[t[0] or t[1] for t in state["tasks"]],
                   searches=len(state["log"]), decision=state["decision"])


if __name__ == "__main__":
    for row in evaluate():
        print(json.dumps(row))
