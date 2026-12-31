# Can we recover both values?

**10 of 18 papers yielded both requested cells after search.** Supplying the correct table directly raised this to 12.

| Stage | Result |
|---|---:|
| Annotated table among three results for the direct query | 14/18 |
| Both cells matched when given the annotated table | 12/18 |
| Both cells matched after direct query and top-three retrieval | 10/18 |
| Individual cells matched given the table | 25/36 |
| Individual cells matched after retrieval | 21/36 |

## What counts as a match?

Each [annotated pair](cells.psv) comes from one table. The model, target and row condition must identify a unique cell. Dataset, metric, unit and printed value must match exactly.

For example, SchNet reports **1400 meV** for validation and **1370 meV** for testing on OC-2M. Merging those rows changes the claim.

## What went missing?

- Five supplied tables yielded neither value. One yielded only one.
- Merged names, multiple training regimes and grouped headers caused alignment problems.
- These layouts informed development. The check covers only the selected cells.

[Results by paper](cell_results.jsonl)

## Reproduce

```sh
python -m experiments.fetch_assets ../assets --tables
python -m experiments.extraction.evaluate_cells ../assets/atoms
python -m unittest tests.test_measurements
```

## Checking claims

The same 11 missing cells explain all 22 unresolved numerical claims. The verifier decided the other 50 correctly on these templates.

<details>
<summary>See verdicts for the 36 cells</summary>

We supplied the annotated page and table for each claim. These templates cover known layouts. Free-form answers can fail in other ways.

| Expected outcome | Supported | Contradicted | Insufficient |
|---|---:|---:|---:|
| Published value | 25 | 0 | 11 |
| Value increased by one | 0 | 25 | 11 |
| Unsupported extrapolation | 0 | 0 | 36 |

[All 108 verdicts](../claim_results.jsonl)

After downloading the PDFs above, run

```sh
python -m experiments.claim_eval ../assets/atoms
python -m unittest tests.test_claims
```

Set `VERISCOPE_TABLE_PDFS` to the PDF folder for the optional source test.

</details>
