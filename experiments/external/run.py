"""One randomly selected question per article, a fixed BM25 index, disjoint splits."""
from collections import Counter
import json
from math import ceil
from pathlib import Path
from random import Random
import re
import string
import sys
from time import perf_counter

from experiments.fetch_assets import check
from experiments.retrieval import BM25, tokens

DATA = "95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9"
MODELS = {
    "1.5B":"6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    "3B":"626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d",
}


def corpus(path):
    check(path, DATA)
    articles = json.loads(path.read_text(encoding="utf8"))["data"]
    rng = Random(2026)
    docs, queries = {}, []
    for article in articles:
        start = len(docs)
        for p in article["paragraphs"]:
            docs[len(docs)] = p["context"]
        gold = rng.randrange(start,len(docs))
        q = rng.choice(article["paragraphs"][gold-start]["qas"])
        queries.append((article["title"], gold, q))
    rng.shuffle(queries)
    return docs, queries


def threshold(scores, alpha):
    if not scores or not 0 < alpha < 1:
        raise ValueError("Need calibration examples and 0 < alpha < 1")
    # Split conformal with a bounded miss loss. Include ties at the cutoff.
    k = ceil((len(scores)+1)*(1-alpha))
    return sorted([*scores,1.0])[k-1]


def evaluate(docs, queries):
    index = BM25(docs)
    rows = []
    for title, gold, q in queries:
        scores = index.scores(q["question"])
        peak = max(scores.values(), default=0)
        losses = {i:1-scores[i]/peak if peak else 0 for i in docs}
        top = min(losses,key=losses.get)
        rows.append(dict(title=title, id=q["id"], gold=gold, top=top, score=losses[gold],
                         split="cal" if len(rows)<32 else "test", losses=losses))
    cal = [r["score"] for r in rows if r["split"]=="cal"]
    cutoffs = {str(a):threshold(cal,a) for a in (.05,.10,.20,.30)}
    for r in rows:
        losses = r.pop("losses")
        r["sizes"] = {a:sum(s<=t for s in losses.values()) for a,t in cutoffs.items()}
    return dict(cutoffs=cutoffs,rows=rows)


def normalize(s):
    s = s.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\b(a|an|the)\b"," ",s).split()


def grade(prediction, answers):
    pred = normalize(prediction)
    scores = []
    for answer in answers:
        gold = normalize(answer["text"])
        common = sum((Counter(pred)&Counter(gold)).values())
        scores.append((int(pred==gold),2*common/max(1,len(pred)+len(gold))))
    return max(scores)


def generate(docs, queries, report, name, path):
    from llama_cpp import Llama
    check(path, MODELS[name])
    model = Llama(model_path=str(path), n_ctx=4096, n_threads=4 if name=="1.5B" else 2, n_threads_batch=4 if name=="1.5B" else 2, verbose=False, chat_format="chatml")
    try:
        for r, (_,_,q) in zip(report["rows"],queries,strict=True):
            if r["split"]!="test":
                continue
            prompt = docs[r["top"]]+"\nQuestion: "+q["question"]
            started = perf_counter()
            result = model.create_chat_completion(messages=[
                dict(role="system", content="Copy only the shortest answer span from the passage. If absent, output UNKNOWN."),
                dict(role="user",content=prompt)],temperature=0,max_tokens=24)
            choice = result["choices"][0]
            answer = choice["message"]["content"].strip()
            em, f1 = grade(answer,q["answers"])
            yield dict(id=q["id"],model=name, answer=answer, em=em, f1=f1,
                       finish=choice["finish_reason"], usage=result["usage"],
                       ms=round(1000*(perf_counter()-started)))
    finally:
        model.close()


if __name__=="__main__":
    docs, queries = corpus(Path(sys.argv[1]))
    report = evaluate(docs,queries)
    if len(sys.argv)==2:
        print(json.dumps(report, indent=2))
    else:
        for row in generate(docs,queries,report,sys.argv[2],Path(sys.argv[3])):
            print(json.dumps(row), flush=True)
