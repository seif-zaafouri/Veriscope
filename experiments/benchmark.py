"""One gold page per query. Run with no arguments for a synthetic smoke test."""
import json
import sys

from veriscope.api.app import index
from veriscope.retrieval.library import Index

demo = [
    ("TabPFN uses in-context learning for tabular prediction.", "TabPFN"),
    ("Equivariant graph networks model molecular forces.", "equivariance"),
    ("Bootstrap calibration estimates reconstruction uncertainty.", "bootstrap uncertainty"),
    ("The baseline predicts motion at constant velocity.", "velocity baseline"),
    ("Steering vectors perturb hidden activations.", "activation steering"),
    ("Retrieval combines word and character features.", "retrieval features"),
]

def evaluate(engine, cases):
    for mode in ("words", "chars", "fusion"):
        rr = []
        for q, file, page in cases:
            hits = engine.search(q, mode, 3)
            rr.append(next((1/i for i,h in enumerate(hits,1)
                            if (h["file"], h["page"]) == (file,page)),0))
        print(mode, "n",len(rr),"Hit@1",round(rr.count(1)/len(rr),3),
              "MRR@3",round(sum(rr)/len(rr),3))

if __name__ == "__main__":
    if len(sys.argv)>1:
        with open(sys.argv[1],encoding="utf8") as f:
            evaluate(index,json.load(f))
    else:
        print("Synthetic sanity check only")
        evaluate(Index(("demo",i,t) for i,(t,_) in enumerate(demo,1)),
                 [(q,"demo",i) for i,(_,q) in enumerate(demo,1)])
