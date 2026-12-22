# Can a lower reported MAE establish a win on identical splits?

Run from the repository root with Python 3.12 and the PDF folder from the
[retrieval experiment](../atom/semantic.md). Only the two pinned files
2102.09844.pdf and 2011.14115.pdf are required. The SHA-256 manifest
prevents accidentally applying a table reader to a different revision.

    python -m pip install -r experiments/requirements-extraction.txt
    python -m experiments.extraction ../assets/atoms
    QM9_PDFS=../assets/atoms python -m unittest experiments.extraction.check

On PowerShell set $env:QM9_PDFS="../assets/atoms" before running the tests.
The CLI creates a transient SQLite database by default. To persist results,
set PAPERTRACE_DATABASE_URL to a SQLAlchemy URL for a dedicated database
(sqlite:///measurements.db or postgresql+psycopg://user@localhost/papertrace).
The importer creates papertrace_measurements, then upserts each observation
by PDF digest, location, architecture and target. Keep credentials outside Git.

## What the audit found

| Paper | PDF page | Table | Architecture | U MAE (meV) | U0 MAE (meV) |
| --- | ---: | ---: | --- | ---: | ---: |
| [EGNN](https://arxiv.org/pdf/2102.09844#page=8) | 8 | 3 | EGNN | 12 | 11 |
| EGNN | 8 | 3 | DimeNet++ | 6 | 6 |
| [DimeNet++](https://arxiv.org/pdf/2011.14115#page=4) | 4 | 2 | DimeNet++ | 6.28 | 6.32 |

The row-oriented reader finds 14 measurements and skips missing cells.
The transposed reader finds 10. The CLI prints the two U0 records from
EGNN and their verdict. DimeNet++ has lower reported error. The caption
rules out identical partitions. Removing that note in a fixture changes
the verdict to unknown. Equal split sizes alone cannot prove membership.
A different target blocks numerical ranking altogether. These rules can
reject or abstain. They cannot certify a matched experiment.

## Optional review

Append --ollama MODEL to request structured condition candidates for pages
8 and 14 of EGNN and page 4 of DimeNet++. A running local Ollama service
with a model supporting JSON schemas is required. No remote provider is
configured. Other adapters implement Provider.generate(text, schema).
Quotes must occur literally in the whitespace-normalized input. This checks
provenance only. Review their meaning and model attribution before use.
Missing pretraining information remains unknown. Proposals are printed
separately and never alter measurements or verdicts. The structured path
was tested using a mock provider only.

These two readers are specific to the supplied layouts. The 24 cells are
an extraction count, not an accuracy estimate. The PDF regression checks
selected values and split attribution. The database was tested by importing
twice and comparing all 24 deserialized records with the extracted records.
