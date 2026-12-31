"""Smoke test on the first 12 single-source questions. IDs identify notes, not PDF pages."""
import json
import os
from pathlib import Path

from veriscope.api.app import Index
from veriscope.agents.chat import Request, stream
from experiments.atom_eval import corpus, cases


def run():
    if not Path(os.environ["PAPERTRACE_GGUF"]).is_file():
        raise ValueError("Set PAPERTRACE_GGUF to a ChatML model")
    index = Index((str(i), 1, text) for i, text in corpus.items())
    for case in cases[:12]:
        hits = index.search(case.question, "bm25", 3)
        request = Request(provider="gguf", question=case.question)
        result = json.loads(list(stream(request, "GGUF", hits))[-1])
        cited = [int(c["file"]) for c in result.get("citations", [])]
        print(json.dumps(dict(question=case.question, expected=case.required,
                              retrieved=[int(h["file"]) for h in hits], cited=cited,
                              status=result["type"], answer=result.get("answer"))), flush=True)


if __name__ == "__main__":
    run()
