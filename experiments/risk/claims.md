# How much does a decimal place matter?

PaiNN reports 5.85 meV. If an answer says 5.8, rounding ties to even
agrees with it. Rounding half up gives 5.9. Saying 5.80 rules out both
explanations. The reader now keeps trailing zeros and accounts for the
unit conversion when computing half a step. It shows the row and withholds
a verdict whenever rounding could explain a nonzero difference.

## Experiment

Can we estimate how often a number agrees with the table at its stated
precision, assuming round-half-up? We started with two transcribed cells
per paper. For each we tried the published value, the other model's value
and, where dropping a decimal changed the number, the rounded value and
its neighbor on the opposite side. Each example is labeled by rounding the
transcribed target to the displayed precision. A swapped number can agree.

The [run](claim_run.json) contains 128 synthetic claims. We reused the
paper groups from the page study. Its train and calibration papers fit
the frequencies (10 papers, 72 examples), its test papers select the
threshold (4, 32), and the four extra table papers evaluate it (4, 24).
No paper crosses splits in this experiment. The extractor was developed
on these papers. Some repeat the same measurement. This is a stress test,
with neither independent external validation nor natural model responses.

For each comparison type, estimate support as (positives + 1)/(total + 2).
The experimental policy predicts the more frequent label and accepts if
its estimated probability meets the cutoff. Missing evidence, unseen groups
and equal probabilities always abstain. Select maximum coverage with at
most 10% observed error on selection, preferring higher thresholds on ties.
Only 8 of 32 selection cases were resolved. No statistical guarantee follows.

| Test policy | Decided | Errors | Error among decided |
| --- | ---: | ---: | ---: |
| Selected cutoff 0.70 | 24/24 | 2 | 8.3% |
| Cutoff 0.80 | 18/24 | 0 | 0% |
| Cutoff 0.95 | 10/24 | 0 | 0% |
| Cutoff 1.00 | 0/24 | 0 | undefined |

Both errors are ties (0.0245 D and 5.85 meV). The app keeps the conservative
rounding rule above. Its decisions coincide with the 0.80 row on this sample.
The optional UI detail reports the fitting counts and smoothed frequency.
It does not infer a personal confidence score for an arbitrary paper.

Mean squared probability error (Brier) over all 24 test claims was 0.1667
for exact matching, 0.0625 for giving rounding cases a neutral 0.5, and
0.0578 for fitted frequencies. All baselines assign 0.5 to missing evidence.
Most of the improvement came from recognizing rounding. The remaining gap
is small enough to warrant a fresh corpus before relying on calibration.

## Reproduce

Run from the repository root with the 18 pinned PDFs in one folder.

    python -m experiments.risk.claim_calibration ../assets/atoms > run.json
    python -m unittest experiments.risk.test_claim_calibration test_claims

The app loads the model section frozen in [claim_model.json](../../veriscope/data/claim_model.json). The tests
recompute the fit from saved examples and check the deployed copy.
