"""Search in parallel, then audit one table at a time."""
from hashlib import sha256
from pathlib import Path
from typing import Literal, TypedDict

import httpx
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field, model_validator
import pypdfium2 as pdfium

from veriscope.retrieval.index import BM25
from veriscope.tables.conditions import propose
from veriscope.tables.qm9 import Measurement, compare, dimenet, egnn

READERS = {"2102.09844/8": egnn, "2011.14115/4": dimenet}


class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    left: str = Field(min_length=1, max_length=60)
    right: str = Field(min_length=1, max_length=60)
    target: Literal["U", "U0"] = "U0"
    goal: Literal["reported", "matched"] = "matched"
    tables: int = Field(default=2, ge=0, le=2)
    calls: int = Field(default=0, ge=0, le=2)
    review_model: str | None = None

    @model_validator(mode="after")
    def distinct(self):
        if self.left.strip().casefold() == self.right.strip().casefold():
            raise ValueError("Choose two different architectures")
        return self


class State(TypedDict, total=False):
    request: dict
    query: str
    left_hits: list[str]
    right_hits: list[str]
    selected: str
    visited: list[str]
    observations: list[dict]
    errors: list[str]
    reviews: list[dict]
    spent: int
    result: dict


def read_pages(folder):
    # PDFium is not thread-safe. Complete ingestion before parallel search.
    manifest = Path(__file__).resolve().parents[1] / "data" / "demo.txt"
    pages, digests = {}, {}
    for line in manifest.read_text().splitlines():
        digest, name, _ = line.split()
        paper = Path(name).stem
        if paper not in {key.split("/")[0] for key in READERS}:
            continue
        path = folder / Path(name).name
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected revision for {path.name}")
        digests[paper] = digest
        with pdfium.PdfDocument(path) as pdf:
            for i in range(len(pdf)):
                page = pdf[i]
                pages[f"{paper}/{i+1}"] = page.get_textpage().get_text_bounded().replace("\r", "")
                page.close()
    return pages, digests


def compare_experiments(state):
    req = Request.model_validate(state["request"])
    verdicts = []
    for obs in state["observations"]:
        rows = [Measurement.model_validate(row) for row in obs["rows"]]
        match = {m.architecture.casefold(): m for m in rows if m.target == req.target}
        a, b = (match.get(name.strip().casefold()) for name in (req.left, req.right))
        if a and b:
            verdicts.append(dict(table=obs["key"], **compare(a, b)))
    if not verdicts:
        return {"result": {"status": "abstain", "reason": "no shared table"}}
    decision = verdicts[-1]
    if req.goal == "reported":
        status = "reported"
    elif decision["verdict"] == "incompatible":
        status = "incompatible"
    else:
        status = "abstain"
    return {"result": {**decision, "status": status}}


def build(pages, digests, saver, provider=None, pause=False):
    ranker = BM25(pages)

    def initialize(state):
        req = Request.model_validate(state["request"])
        return dict(request=req.model_dump(), visited=[], observations=[], spent=0,
                    reviews=[], errors=[], query=f"QM9 {req.target} MAE meV")

    def search_papers(side):
        def search(state):
            q = state["request"][side] + " " + state["query"]
            return {side+"_hits": ranker.search(q)}
        return search

    def retrieve_evidence(state):
        scores = {}
        for hits in (state["left_hits"], state["right_hits"]):
            for rank, key in enumerate(hits, 1):
                if key in READERS and key not in state["visited"]:
                    scores[key] = scores.get(key, 0) + 1 / (60 + rank)
        if not scores or len(state["visited"]) >= state["request"]["tables"]:
            return {"selected": "", "result": dict(status="abstain", reason="no remaining table")}
        return {"selected": max(scores, key=scores.get)}

    def extract_measurements(state):
        key = state["selected"]
        update = {"visited": state["visited"] + [key]}
        try:
            rows = list(READERS[key](pages[key], digests[key.split("/")[0]]))
            names = {state["request"][k].strip().casefold() for k in ("left", "right")}
            data = [m.model_dump(mode="json") for m in rows
                    if m.architecture.casefold() in names and m.target == state["request"]["target"]]
            update["observations"] = state["observations"] + [dict(key=key, rows=data)]
        except (ValueError, StopIteration, IndexError) as exc:
            update["errors"] = state["errors"] + [f"{key}: {type(exc).__name__}"]
        return update

    def verify_claims(state):
        key = state["selected"]
        for obs in state["observations"]:
            for row in obs["rows"]:
                s = row["source"]
                ref = f"{s['paper']}/{s['page']}"
                text = " ".join(pages[obs["key"]].split())
                if (ref != obs["key"] or s["digest"] != digests[s["paper"]] or
                        any(" ".join(s[field].split()) not in text
                            for field in ("row", "header", "caption"))):
                    return {"result": dict(status="abstain", reason="invalid citation")}
        if provider is None or state["spent"] >= state["request"]["calls"]:
            return {}
        update = {"spent": state["spent"] + 1}
        try:
            claims = propose(provider, " ".join(pages[key].split()))
            update["reviews"] = state["reviews"] + [dict(key=key, **claims.model_dump())]
        except (ValueError, httpx.HTTPError, KeyError, TypeError) as exc:
            update["errors"] = state["errors"] + [f"review {key}: {type(exc).__name__}"]
        return update

    def route(state):
        if state["result"]["status"] != "abstain":
            return END
        if state["result"]["reason"] == "invalid citation":
            return END
        if len(state["visited"]) >= state["request"]["tables"]:
            return END
        if not set(READERS).intersection(pages).difference(state["visited"]):
            return END
        return "request_additional_evidence"

    def request_additional_evidence(state):
        return {"query": f"{state['query']} train validation test partitions dataset splits"}

    graph = StateGraph(State)
    graph.add_node("initialize", initialize)
    graph.add_node("search_left", search_papers("left"))
    graph.add_node("search_right", search_papers("right"))
    for node in (retrieve_evidence, extract_measurements, compare_experiments,
                 verify_claims, request_additional_evidence):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "initialize")
    for start in ("initialize", "request_additional_evidence"):
        for side in ("search_left", "search_right"):
            graph.add_edge(start, side)
    graph.add_edge(["search_left", "search_right"], "retrieve_evidence")
    graph.add_conditional_edges("retrieve_evidence",
                                lambda s: "extract_measurements" if s["selected"] else END)
    graph.add_edge("extract_measurements", "compare_experiments")
    graph.add_edge("compare_experiments", "verify_claims")
    graph.add_conditional_edges("verify_claims", route)
    return graph.compile(checkpointer=saver, interrupt_before=["extract_measurements"] if pause else [])
