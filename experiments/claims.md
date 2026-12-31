# Checking numbers against cited tables

The verifier resolved **50 of 72 numerical claims**. The same 11 missing cells explain all 22 withheld numerical decisions.

| Expected outcome | Supported | Contradicted | Insufficient |
|---|---:|---:|---:|
| Published value | 25 | 0 | 11 |
| Value increased by one | 0 | 25 | 11 |
| Unsupported extrapolation | 0 | 0 | 36 |

## What the test covers

Each of [36 cells](extraction/cells.psv) produced three claims. The verifier received the correct page and table.

- Repeat the published value.
- Add one in the printed unit.
- Claim better generalization without evidence.

These templates test known layouts. Generated answers can fail in other ways.

[All verdicts](claim_results.jsonl) · [Extraction errors](extraction/cells.md)

## Reproduce

```sh
python -m experiments.fetch_assets ../assets --tables
python -m experiments.claim_eval ../assets/atoms
python -m unittest tests.test_claims
```

Set `VERISCOPE_TABLE_PDFS` to the PDF folder for the optional source test.
