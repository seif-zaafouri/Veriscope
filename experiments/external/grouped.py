"""Control the average within-article miss fraction across unseen articles."""
import json
from pathlib import Path
from random import Random
import sys

from experiments.external.run import corpus, BM25


def choose_k(ranks, alpha, limit):
    """For loss L_i(k) = fraction of questions missed in article i."""
    if not ranks or not all(ranks) or not 0 < alpha < 1:
        raise ValueError("Need nonempty calibration groups and 0 < alpha < 1")
    for k in range(1,limit+1):
        loss = sum(sum(rank>k for rank in group)/len(group) for group in ranks)
        if (loss+1)/(len(ranks)+1) <= alpha:
            return k
    return None


def evaluate(path):
    docs, queries = corpus(path)
    index = BM25(docs)
    articles = json.loads(path.read_text(encoding="utf8"))["data"]
    start = 0
    groups = {}
    for article in articles:
        pairs = [(start+i,q) for i,p in enumerate(article["paragraphs"]) for q in p["qas"]]
        start += len(article["paragraphs"])
        groups[article["title"]] = pairs
    rng = Random(71)
    rows = []
    for title,_,original in queries:
        pool = [(i,q) for i,q in groups[title] if q["id"]!=original["id"]]
        selected = rng.sample(pool,min(len(pool),5))
        ranks = []
        for i,q in selected:
            hits = index.search(q["question"])
            ranks.append(hits.index(i)+1 if i in hits else len(docs)+1)
        rows.append(dict(title=title, ids=[q["id"] for _,q in selected], ranks=ranks))
    cal = [r["ranks"] for r in rows[:32]]
    test = [r["ranks"] for r in rows[32:]]
    policies = []
    for alpha in (.05,.10,.20,.30):
        k = choose_k(cal,alpha,50)
        risk = None if k is None else sum(sum(i>k for i in ranks)/len(ranks)
                                          for ranks in test)/len(test)
        policies.append(dict(alpha=alpha,k=k,observed=risk))
    return dict(policies=policies,articles=rows)


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
