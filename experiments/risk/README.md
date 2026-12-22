# When should PaperTrace decline a page citation?

Given a known paper, can a confidence score flag a result that misses a
specific comparison table? This measures exact PDF page localization.
It does not evaluate the correctness of a comparison or a generated answer.

## Reproduce

Use Python 3.12 and the pinned PDFs from the [retrieval setup](../atom/semantic.md).
If the PDFs are available, the risk experiment needs no model downloads.

    python -m pip install -r experiments/requirements-risk.txt
    python -m experiments.risk.pilot ../assets/atoms > run.json
    python -m unittest experiments.risk.test_pilot

The [recorded run](run.json) includes both risk–coverage curves, held-out
predictions, Brier scores and per-threshold paper counts. Lower Brier is better.

## Labels and split

Each row of pages.psv names one table and one numeric fragment checked
against its PDF page. The 14 files span 334 pages. Three authored queries
per table vary in specificity. Short queries can reasonably match another
table. A miss means disagreement with the single reference page. The labels
have not had independent human review. The 15th paper has no annotation here.

All variants stay together. Six training papers yield 54 top-three candidate
examples. Four calibration and four test papers yield 12 top-one decisions
each. Training and evaluation thus have different class balances. The split
is by paper, not by benchmark or research group. Papers can share datasets.
These papers have appeared in earlier retrieval work and are development data.

## Two policies

1. Rank pages in each PDF by character TF-IDF. Fit logistic regression on
   cosine score, margin to the strongest alternative, token overlap, decimal
   density and a caption indicator. Fit a sigmoid on the calibration logits.
   Choose the widest acceptance set with empirical error at most 10% on the
   same calibration data. This reuse is exploratory. Compare with a cosine
   threshold. Tied scores enter together. Empty acceptance has undefined risk.
2. Separately screen the frozen training model on four fixed cutoffs. Count
   a paper once if any query is accepted. A single wrong accepted page fails
   that paper. For each cutoff take a one-sided exact binomial upper bound
   with tail probability 0.05/4 (Bonferroni). Use the lowest passing cutoff
   or abstain. The score here does not use the calibration sigmoid. This
   paper-level event differs from per-query error. Independent representative
   papers and a prespecified policy would be required for a statistical claim.
   The small curated sample and exploratory design do not support one.

## What happened

| Policy | Accepted / 12 | Wrong among accepted |
| --- | ---: | ---: |
| Always return top page | 12 | 11 |
| Cosine cutoff | 0 | undefined |
| Sigmoid and empirical threshold | 2 | 1 |
| Paper-level screen | 0 | undefined |

The sigmoid policy accepted two correct calibration cases and missed one
of two accepted test cases. Brier moved from 0.1961 to 0.1974. On the short
OC22 query it picked the fine-tuning results on page 15 instead of the
S2EF-Total comparison on page 12. The other accepted query found the MACE
aspirin table on page 8.

Only three of twelve reference pages appear in the first three candidates.
Even perfect reranking of those candidates cannot recover the other nine.
Before deploying any gate, annotate alternative valid pages and evaluate
table-aware retrieval on fresh papers. This pilot leaves the agent unchanged.
