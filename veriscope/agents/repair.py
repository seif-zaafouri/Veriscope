"""A bounded second pass for local research. Never stream rejected drafts."""
import json
from time import perf_counter
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from veriscope.agents import chat
from veriscope.agents import research


class Cycle(TypedDict):
    search: dict
    attempts: list
    final: dict
    feedback: str
    targets: list


def gaps(search, result):
    checks = result.get("claims", [])
    valid = {ref for c in checks if c["status"] == "supported" for ref in c["refs"]}
    return [task for task, group in zip(search["tasks"], search["groups"])
            if not valid.intersection(group)]


def workflow(index, request, model):
    def draft(state):
        search = state["search"]
        start = perf_counter()
        usage = {}
        for line in chat.stream(request, model, search["hits"], feedback=state["feedback"]):
            msg = json.loads(line)
            if msg["type"] == "usage":
                usage = msg["tokens"]
        return dict(final=msg, attempts=state["attempts"] + [
            dict(tokens=usage, elapsed_ms=round(1000*(perf_counter()-start)))])

    def verify(state):
        result, search = state["final"], state["search"]
        if result["type"] == "error":
            return {}
        missing = gaps(search, result)
        failed = [c for c in result.get("claims", []) if c["status"] != "supported"]
        if result["type"]=="done" and result["claims"] and not missing and not failed:
            return {}
        reason = ("unsupported" if failed else "coverage" if result["type"]=="done" else "references")
        return dict(final=dict(type="abstain", reason=reason,
                               message="Les sources ne suffisent pas à vérifier toute la réponse."),
                    feedback=reason, targets=missing or search["tasks"])

    def route(state):
        search = state["search"]
        if (state["final"]["type"]=="abstain" and len(state["attempts"])<2
                and len(search["log"])<search["budget"]):
            return "search_again"
        return END

    def search_again(state):
        search = state["search"]
        tasks = state["targets"]
        seen = {e["query"] for e in search["log"]}
        queries = [research.reformulate(t) for t in tasks]
        query = next((q for q in queries if q not in seen), None)
        if query is None:
            query = " ".join(sorted(research.terms(request.question)))+" results"
        hits = index.search(query, "bm25", 8)
        pool = {(research.page(h), h["text"]): h for h in hits+search["pool"]}
        entry = dict(query=query, mode="bm25", found=len(hits))
        updated = dict(search, pool=list(pool.values()), log=search["log"]+[entry])
        updated.update(research.assess(updated))
        updated.update(research.reconcile(updated))
        feedback = ("The previous draft failed verification ("+state["feedback"]+"). "
                    "Answer each part from the current passages only. Write one short sentence per line. "
                    "Start each line with its source number in brackets, for example [1]. "
                    "Copy names and values exactly. If unsupported reply UNKNOWN.")
        return dict(search=updated, feedback=feedback)

    graph = StateGraph(Cycle)
    graph.add_node("draft", draft)
    graph.add_node("verify", verify)
    graph.add_node("search_again", search_again)
    graph.add_edge(START,"draft")
    graph.add_edge("draft","verify")
    graph.add_conditional_edges("verify",route,["search_again", END])
    graph.add_conditional_edges("search_again",
        lambda s: "draft" if s["search"]["decision"]=="ready" else END, ["draft", END])
    return graph.compile()


def events(index, state, request, model):
    if state["decision"]!="ready" or model is None:
        yield from research.events(state, request, model)
        return
    initial = dict(search=state, attempts=[], feedback="", final={})
    for change in workflow(index, request, model).stream(initial, stream_mode="updates"):
        if "search_again" in change:
            state = change["search_again"]["search"]
            yield chat.event("retry", query=state["log"][-1]["query"], reason=initial["feedback"])
        for update in change.values():
            initial.update(update or {})
    audit = research.events(state, request, None)
    yield next(audit)
    yield chat.event("sources", hits=state["hits"], model=model)
    attempts = initial["attempts"]
    totals = {}
    for key in ("input","output"):
        counts = [a["tokens"].get(key) for a in attempts]
        if all(n is not None for n in counts):
            totals[key] = sum(counts)
    yield chat.event("usage", tokens=totals, attempts=attempts, usd=0)
    yield json.dumps(initial["final"], ensure_ascii=False)+"\n"
