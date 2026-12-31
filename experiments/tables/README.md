# Finding the right table

**Table search found the right page in 37/42 queries.** Only 32 found the exact table among the first three results.

| Queries | Baseline page @1 / @3 | Table search page @1 / @3 | Exact table @1 / @3 |
| --- | ---: | ---: | ---: |
| Original 42 | 10 / 24 | 28 / 37 | 23 / 32 |
| Previous test subset of 12 | 1 / 3 | 5 / 7 | 5 / 5 |
| Additional 12 | 4 / 6 | 7 / 10 | 6 / 8 |

The two numbers in each cell count hits at ranks one and three. [Query rankings](results.csv) start at one. Blank ranks mean misses.

## Why the page can be right and the table wrong

Two TorchMD-NET queries reached the right page but missed the table. Footnotes, long gaps and captions below a table can separate rows from their headers.

The parser groups numeric rows near numbered captions and keeps up to three header lines.

| Ranking signal | Weight |
| --- | ---: |
| Caption | 45% |
| Rows | 35% |
| Page context | 15% |
| Section heading | 5% |

## Limits

- The [four additional papers](new.psv) each contribute three related prompts.
- Supporting two-value rows left the additional set unchanged but reduced page hits on the earlier subset from 9 to 7.
- The NequIP annotation now points to the matching revised MD-17 table. Replaying the earlier page experiment returned identical results.

## Reproduce

Use text PDFs. The example prints three table matches and the page ranking. It requires no model or key.

```sh
python -m pip install -r experiments/requirements-risk.txt httpx
python -m experiments.fetch_assets ../assets --tables
python -m experiments.tables ../assets/atoms/2101.03164.pdf "Compare aspirin forces for NequIP and GemNet on revised MD-17."
python -m experiments.tables.benchmark ../assets/atoms --csv local.csv
python -m unittest experiments.tables.test_index
```
