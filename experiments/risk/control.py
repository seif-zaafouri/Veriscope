"""Conservative paper-level screen for a frozen score and fixed threshold grid."""
from scipy.stats import beta

GRID = (0.25, 0.5, 0.75, 0.9)


def upper(errors, n, delta):
    if not 0 <= errors <= n or not 0 < delta < 1:
        raise ValueError("Invalid count or tail probability")
    if n == 0:
        return None
    if errors == n:
        return 1.0
    return float(beta.ppf(1-delta, errors+1, n-errors))


def screen(papers, labels, scores, target=0.1, delta=0.05):
    # Any incorrect accepted variant counts as a failed paper.
    rows = []
    for t in GRID:
        failed = {}
        for paper, correct, score in zip(papers, labels, scores, strict=True):
            if score >= t:
                failed[paper] = failed.get(paper, False) or not correct
        bound = upper(sum(failed.values()), len(failed), delta/len(GRID))
        rows.append(dict(threshold=t, papers=len(failed), failures=sum(failed.values()),
                         upper=bound, passes=bound is not None and bound <= target))
    return rows
