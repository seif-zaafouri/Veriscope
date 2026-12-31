# How rounding changes a verdict

PaiNN reports **5.85 meV**. Both 5.8 and 5.9 can follow from rounding to one decimal. Writing 5.80 changes the precision and rules out either explanation.

The reader preserves trailing zeros, accounts for units and withholds a verdict when rounding could explain the difference.

## Experimental thresholds

| Test policy | Decided | Errors | Error among decided |
| --- | ---: | ---: | ---: |
| Selected cutoff 0.70 | 24/24 | 2 | 8.3% |
| Cutoff 0.80 | 18/24 | 0 | 0% |
| Cutoff 0.95 | 10/24 | 0 | 0% |
| Cutoff 1.00 | 0/24 | 0 | undefined |

Both errors at the selected cutoff were ties, 0.0245 D and 5.85 meV. The reader keeps its conservative rule.

| Brier score on 24 claims | Lower is better |
| --- | ---: |
| Exact matching | 0.1667 |
| Neutral probability for rounding cases | 0.0625 |
| Fitted frequencies | 0.0578 |

<details>
<summary>How the 128 synthetic claims were scored</summary>

The [run](claim_run.json) uses two cells per paper. Variants include original, swapped and rounded values. Labels use round-half-up at the stated precision.

- **Fit.** 72 examples from ten papers. Estimate support as `(positives + 1) / (total + 2)`.
- **Select.** 32 examples from four papers. Maximize coverage below or at 10% observed error, preferring higher thresholds on ties. Only eight received decisions.
- **Test.** 24 examples from four other papers. Assign 0.5 to missing evidence for Brier scoring.

The policy abstains on unseen groups, missing evidence and ties. These layouts informed extractor development. The score is not a guarantee for new claims.

</details>

## Reproduce

Put the [18 PDFs](../tables/README.md#reproduce) in one folder. The reader uses the [frozen model](../../veriscope/data/claim_model.json).

```sh
python -m experiments.risk.claim_calibration ../assets/atoms > run.json
python -m unittest experiments.risk.test_claim_calibration tests.test_claims
```
