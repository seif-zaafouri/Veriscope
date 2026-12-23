# Does splitting a question recover missing evidence?

This development check uses short, manually written atomistic notes.
The planner was refined on these examples. They are unsuitable as an
independent estimate of performance on unfamiliar papers.

Both methods retain at most three notes. A hit requires **all** gold note
IDs. The baseline calls BM25 once. The graph can inspect eight results
per search and call retrieval up to five times. It spent 61 searches on
the 40 answerable questions. This comparison does not isolate the effect
of extra computation from planning or filtering.

| Questions | BM25 | Research |
|---|---:|---:|
| One required note | 28/30 | 28/30 |
| Two required notes | 7/10 | 8/10 |
| All answerable | 35/40 | 36/40 |

The graph recovered cases 35 and 37 but lost 40. In 35, following the
identifier COLL linked two notes. In 40, the OC20 entity filter discarded
the SchNet passage necessary to identify the continuous filters.
The single additional hit is weak evidence for changing the default.

On ten separate controls with the required note removed, the graph
blocked synthesis eight times. It still allowed cases 42 and 44 through.
An entity and a topic word can match even when a required number is absent.
These are gating decisions before calling a generator. No factual accuracy
or calibrated confidence follows from this experiment.

## PDF regression

With the two pinned QM9 PDFs, BM25 initially ranked a bibliography on
page 10 first for "What does EGNN stand for?". The graph looked for a
parenthesized definition, retried with "EGNN EGNNs" and returned page 1
of 2102.09844.pdf. Both BM25 and TF-IDF fusion passed this browser check.
The UI linked the cited page. This check does not evaluate generated text.

## Reproduce

    python -m experiments.research_eval
    python -m unittest test_research

Set QM9_PDFS to the folder containing the two pinned PDFs for the regression
test. The [raw trace summary](research_results.jsonl) uses one-based note
IDs, not actual page numbers. Each hidden ID was excluded from indexing.
