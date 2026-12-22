# A bounded comparison workflow

When a paper quotes a lower error, is the evaluation split identical?
Run from the repository root with Python 3.12 and the two pinned PDFs from
the [table audit](../extraction/README.md).

    python -m pip install -r experiments/requirements-agent.txt
    python -m experiments.agent ../assets/atoms audit EGNN DimeNet++ --pause
    python -m experiments.agent ../assets/atoms audit --resume
    python -m experiments.agent ../assets/atoms scores EGNN DimeNet++ --goal reported
    python -m experiments.agent ../assets/atoms limited EGNN DimeNet++ --tables 1

Use a fresh ID per run. SQLite checkpoints live in ~/.papertrace-sessions.sqlite
unless --db selects another trusted local file. Reuse the same database and
model on resume. Pause stops before extraction. Resuming without --pause
continues until completion. Keep checkpoints private because they include
source text. Use one writer per session.

## What changes the decision?

LangGraph runs two BM25 searches concurrently over 22 pages already decoded
serially by PDFium. It fuses the rankings and selects an unvisited page with
a supported reader. Only two pages have readers. The table budget limits
extraction, not ingestion. Each observation retains its row, header, caption,
page and digest. A and B refer to the requested left and right architectures.

On the pinned PDFs the first table is DimeNet++ page 4. It omits EGNN.
With one table the workflow abstains. With two it adds partition terms to
both queries and finds EGNN page 8. Only one supported page remains at
this step, so this example cannot establish a gain from reformulation.

- For reported U0 MAE the lower entry is B (6 versus 11 meV).
- For matched splits the caption contradicts comparability. The lower
  reported value is still displayed. Equality of protocols is never inferred.
- For an absent model or unverified split the workflow abstains.
  Comparisons are confined to a shared table.

## Optional condition review

Append --ollama MODEL --calls 1 to enable one structured review. The limit
is two calls. Use --ollama MODEL again on resume. Failed requests consume
the call allowance. The provider checks quotes, and its proposals are
reported separately. It cannot change the verdict. No model is needed to
run the graph. Routing is rule-based. Live Ollama inference remains untested.
Checkpoints are taken between graph steps. A crash during an external call
can cause it to be repeated on recovery.

## Tests

    python -m unittest discover
    QM9_PDFS=../assets/atoms python -m unittest experiments.extraction.check experiments.agent.check

On PowerShell set $env:QM9_PDFS="../assets/atoms" before the second command.
