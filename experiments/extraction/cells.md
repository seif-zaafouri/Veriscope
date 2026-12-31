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
