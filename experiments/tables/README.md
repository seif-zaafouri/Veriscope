# Finding the right table on a crowded page

Use Python 3.12. No embeddings, LLM or API key required.

    python -m pip install -r experiments/requirements-risk.txt httpx
    python -m experiments.fetch_assets ../assets --tables
    python -m experiments.tables ../assets/atoms/2101.03164.pdf "Compare aspirin forces for NequIP and GemNet on revised MD-17."
    python -m experiments.tables.benchmark ../assets/atoms --csv local.csv
    python -m unittest experiments.tables.test_index

The search command accepts a text PDF and prints the first three table blocks
and the baseline page ranking. The benchmark verifies file hashes. Keep the
downloaded PDFs outside the repository.

## Scoring

Start with a known paper. Find numbered captions in PDF text order. Infer
caption position from numeric lines near the first caption on each page.
Group nearby numeric rows, retaining up to three preceding header lines.
Use separate character TF-IDF indexes for captions (45%), rows (35%),
page context (15%) and the nearest detected section heading (5%).
This is soft section weighting, not a hard section filter. The baseline
ranks whole pages with the same character features as the earlier pilot.

| Queries | Baseline page @1 / @3 | Table search page @1 / @3 | Exact table @1 / @3 |
| --- | ---: | ---: | ---: |
| Original 42 | 10 / 24 | 28 / 37 | 23 / 32 |
| Previous test subset of 12 | 1 / 3 | 5 / 7 | 5 / 5 |
| Additional 12 | 4 / 6 | 7 / 10 | 6 / 8 |

[Per-query ranks](results.csv) start at one. A blank means missing. Page
ranking collapses repeated pages after scoring. Exact retrieval requires the
page, caption number and a reference cell sequence in the returned body.
It does not certify every column or prove that the comparison is fair.

The [four additional papers](new.psv) are SphereNet, GemNet-OC, Equiformer
and EquiformerV2. Each contributes three correlated prompts. These are new
papers, not independent research families or a blind final test. The parser
was revised after inspecting the first run to support two-value rows in
GemNet. The additional-set totals were unchanged. On the previous test subset
page @3 fell from 9 to 7 after that revision, despite greater overall recall.

The original NequIP annotation pointed to page 7, table II but quoted table
III cells. The anchor now matches the revised MD-17 table. Replaying the
previous page-only risk pilot reproduced its JSON byte for byte.

On TorchMD-NET two prompts reach the right page in three tries but miss
the table. Captions below the table, mixed layouts, footnotes and long gaps
can also misalign rows. Scans need OCR. No learned gate or changes to the
default app or LangGraph workflow are included.
