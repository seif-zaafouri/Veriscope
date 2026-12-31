"""Bounded, deterministic query planning for the user's local index."""
from functools import lru_cache
import json
from itertools import chain
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from veriscope.agents import chat

STOP = set("""what which where when that with from does have how many much
between compare compared versus both their this these than same models model
report reported there used into about stand for and are the any can
quelle quelles quel quels sont dans pour avec entre compare comparer les des
que est signifie deux mêmes leur aux plus sur une par""".split())
NAME = re.compile(r"(?<![\w+])(?:[A-Za-z][\w-]*[A-Z0-9][\w-]*\+*|[A-Z][a-z]{3,}\+*)(?![\w+])")
DEFINITION = re.compile(r"stands? for|acronym (?:for|mean)|signifie|que veut dire|sigle (?:de|pour)", re.I)
COMPARISON = re.compile(r"\b(compare\w*|vs|versus|and|or|et|ou|entre|both|than|exceed\w*)\b", re.I)
BIB = re.compile(r"(?:\b(?:19|20)\d{2}[a-z]?\b|arXiv:|\bpp\.|\bdoi:)", re.I)


def terms(text):
    return {t.rstrip("s") for t in re.findall(r"[\w+]+", text.casefold())
            if len(t) > 2 and t not in STOP}


def mentions(name, text):
    return bool(re.search(r"(?<![\w+])"+re.escape(name)+r"s?(?![\w+])", text, re.I))


def plan(question):
    names = list(dict.fromkeys(m[0] for m in NAME.finditer(question)
                               if m[0].lower() not in STOP and
                               (m.start() or not m[0].istitle())))
    parts = [p.strip() for p in re.split(r"[?;]+", question) if p.strip()]
    if len(parts) > 1:
        return list(chain.from_iterable(plan(p) for p in parts[:3]))[:3]
    if DEFINITION.search(question) and names:
        return [(names[0], question, True)]
    adjacent = [(a, b) for a, b in zip(names, names[1:])
                if re.search(re.escape(a)+r"\s+(?:and|et|versus|vs\.?|or|ou|exceeds?)\s+"+re.escape(b), question, re.I)]
    if adjacent:
        names = list(dict.fromkeys(chain.from_iterable(adjacent)))
    if COMPARISON.search(question) and len(names) >= 2:
        # Keep shared metrics and datasets in each query.
        candidates = [n for n in names if any(c.islower() for c in n) or
                      not any(c.isdigit() for c in n)]
        names = (candidates if len(candidates) >= 2 else names)[:3]
        return [(name, " ".join(w for w in question.split()
                 if not any(mentions(other, w) for other in names if other != name)), False)
                for name in names]
    if len(names) > 1:
        # A term in a "study/benchmark of X" question can be a dataset, not the subject.
        if not any(c.islower() for c in names[0]) and any(c.isdigit() for c in names[0]):
            names = sorted(names, key=lambda n: any(c.isdigit() for c in n))
        specific = [n for n in names if not n.isupper() or any(c.isdigit() for c in n)]
        names = specific or names
    return [(names[0] if names else "", question, False)]


def overlap(topic, words):
    return sum(any(t == w or (len(t) >= 6 and t[:6] == w[:6]) for w in words) for t in topic)


def check(task, hit, bridges=()):
    name, query, definition = task
    text = hit["text"][:850]
    if len(BIB.findall(text)) >= 4 and re.search(r"arXiv:|\bpp\.|doi:|Proceedings", text, re.I):
        return "references"
    if name and not mentions(name, text):
        return "entity"
    if definition:
        if not re.search(r"[A-Za-zÀ-ÿ]+\s+[A-Za-zÀ-ÿ-]+\s*\("+re.escape(name)+r"s?\)", text, re.I):
            return "definition"
    else:
        topic = terms(query) - terms(name)
        if topic and not overlap(topic, terms(text)) and not any(mentions(b, text) for b in bridges):
            return "topic"
        if not topic and not name:
            return "topic"
    return None


def reformulate(task):
    name, query, definition = task
    if definition:
        return f"{name} {name}s"
    return " ".join([name, *sorted(terms(query)-terms(name))]).strip() or query


class State(TypedDict, total=False):
    question: str
    mode: str
    budget: int
    limit: int
    tasks: list
    queue: list
    log: list
    pool: list
    hits: list
    missing: list
    groups: list
    bridges: list
    warning: str
    decision: str


def page(h):
    return h["file"], h["page"]


def assess(state):
    # Reserve one passage per subquestion before filling spare slots.
    groups, counts = [], {}
    for task in state["tasks"]:
        matches = []
        for h in state["pool"]:
            reason = check(task, h, state["bridges"])
            if reason:
                counts[reason] = counts.get(reason, 0) + 1
            else:
                matches.append(h)
        topic = terms(task[1]) - terms(task[0])
        matches.sort(key=lambda h: -overlap(topic, terms(h["text"][:850])))
        groups.append(matches)
    selected = {}
    for rank in range(8):
        for group in groups:
            if len(selected) < state["limit"] and rank < len(group):
                h = group[rank]
                selected.setdefault(page(h), h)
    hits = list(selected.values())
    refs = [[i for i, h in enumerate(hits, 1) if not check(task, h, state["bridges"])] for task in state["tasks"]]
    missing = [t for t, ids in zip(state["tasks"], refs) if not ids]
    log = state["log"]
    last = dict(log[-1], rejected=counts, missing=[t[0] or t[1] for t in missing])
    return dict(hits=hits, groups=refs, missing=missing, log=log[:-1]+[last])


def opposing_claims(hits):
    # Conservative English pattern: identical wording except for a negated auxiliary.
    seen = {}
    for i, hit in enumerate(hits):
        for sentence in re.split(r"[.!?]\s+", hit["text"][:850].lower()):
            if not re.search(r"\b(is|are|can|does|do|will)\b", sentence):
                continue
            statement = re.sub(r"\b(is|are|can|does|do|will) not ", r"\1 ", sentence)
            if len(statement.split()) < 5:
                continue
            negative = statement != sentence
            key = statement.strip(" .!?")
            if (key, not negative) in seen and seen[key, not negative] != i:
                return True
            seen[key, negative] = i
    return False


def reconcile(state):
    text = " ".join(h["text"][:850] for h in state["hits"])
    warning = ""
    if opposing_claims(state["hits"]):
        warning = "Formulations opposées détectées. Consulte les deux passages."
    elif re.search(r"different (?:train/val/test |data )?(?:splits|partitions)|partitions différentes", text, re.I):
        warning = "Partitions différentes signalées. Comparaison directe suspendue."
    elif len(state["tasks"]) > 1 and len({h["file"] for h in state["hits"]}) < 2:
        warning = "Un seul document couvre les sous-questions."
    blocked = bool(state["missing"]) or warning.startswith(("Partitions", "Formulations"))
    return dict(warning=warning, decision="abstain" if blocked else "ready")


@lru_cache(maxsize=2)
def build(index):
    def prepare(state):
        tasks = plan(state["question"])
        queue = [(state["question"], state["mode"])]
        if len(tasks) > 1:
            queue += [(t[1], state["mode"]) for t in tasks]
        return dict(tasks=tasks, queue=list(dict.fromkeys(queue)), log=[], pool=[], bridges=[])

    def retrieve(state):
        (query, mode), *rest = state["queue"]
        found = index.search(query, mode, 8)
        pool = {(page(h), h["text"]): h for h in state["pool"]+found}
        entry = dict(query=query, mode=mode, found=len(found))
        return dict(pool=list(pool.values()), log=state["log"]+[entry], queue=rest)

    def refine(state):
        seen = {(e["query"], e["mode"]) for e in state["log"]}
        bridges = state["bridges"]
        if not bridges and state["hits"] and len(state["tasks"]) > 1:
            # A short, explicit identifier can join papers using different terminology.
            candidates = re.findall(r"\b[A-Z][A-Z0-9]{2,9}\b", state["hits"][0]["text"][:400])
            bridges = list(dict.fromkeys(c for c in candidates if not mentions(c, state["question"])))[:1]
        queue = [(reformulate(t), "bm25") for t in state["missing"]]
        if bridges:
            queue = [(t[0]+" "+bridges[0], "bm25") for t in state["missing"] if t[0]] + queue
        return dict(bridges=bridges, queue=[q for q in dict.fromkeys(queue) if q not in seen])

    def route(state):
        if len(state["log"]) >= state["budget"]:
            return "reconcile"
        if state["queue"]:
            return "retrieve"
        return "refine" if state["missing"] else "reconcile"

    graph = StateGraph(State)
    for name, node in [("plan", prepare), ("retrieve", retrieve), ("assess", assess),
                       ("refine", refine), ("reconcile", reconcile)]:
        graph.add_node(name, node)
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "retrieve")
    graph.add_edge("retrieve", "assess")
    graph.add_conditional_edges("assess", route, ["retrieve","refine","reconcile"])
    graph.add_conditional_edges("refine", lambda s: "retrieve" if s["queue"] else "reconcile",
                                ["retrieve","reconcile"])
    graph.add_edge("reconcile", END)
    return graph.compile()


def run(index, question, mode="bm25", budget=5, limit=5):
    return build(index).invoke(dict(question=question, mode=mode, budget=budget, limit=limit))


def events(state, request, model):
    hits = state["hits"]
    yield chat.event("audit", bridges=state["bridges"], steps=state["log"], warning=state["warning"],
                     tasks=[dict(label=t[0] or t[1], refs=refs)
                            for t, refs in zip(state["tasks"], state["groups"])])
    if state["decision"] == "abstain" or model is None:
        yield chat.event("sources", hits=hits, model="Recherche locale")
        if state["missing"]:
            yield chat.event("abstain", reason="missing_source", message="Passage manquant pour "+", ".join(state["log"][-1]["missing"])+".")
        elif state["decision"] == "abstain":
            yield chat.event("abstain", reason="evidence_block", message=state["warning"])
        else:
            yield chat.event("extracts", message="Passages à examiner")
        return
    for line in chat.stream(request, model, hits):
        msg = json.loads(line)
        if msg["type"] == "done":
            cited = {c["id"] for c in msg["citations"]}
            if any(not cited.intersection(group) for group in state["groups"]):
                yield chat.event("abstain", reason="incomplete_citations", message="La réponse ne cite pas toutes les sous-questions.")
                return
        yield line
