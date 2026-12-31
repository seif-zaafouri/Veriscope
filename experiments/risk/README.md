# When should the reader withhold a page?

**Only 3 of 12 expected pages reached the top three.** Reordering those candidates cannot recover the other nine.

| Policy | Accepted / 12 | Wrong among accepted |
| --- | ---: | ---: |
| Always return top page | 12 | 11 |
| Cosine cutoff | 0 | undefined |
| Sigmoid and empirical threshold | 2 | 1 |
| Paper-level screen | 0 | undefined |

A policy that accepts nothing has no measurable error rate among accepted results.

## Two accepted cases

- **MACE.** The aspirin table was on page 8 as expected.
- **OC22.** The model picked fine-tuning results on page 15 instead of the comparison on page 12.

The Brier score changed from 0.1961 to 0.1974. [Recorded results](run.json)

## Data split

The [annotations](pages.psv) cover 334 pages across 14 papers. Each table has three queries with one expected page. Short queries may also match another table.

| Split | Papers | Observations |
| --- | ---: | --- |
| Training | 6 | 54 top-three candidates |
| Calibration | 4 | 12 first choices |
| Test | 4 | 12 first choices |

<details>
<summary>How the policies were selected</summary>

1. Rank pages by character TF-IDF. Fit logistic regression on similarity, score margin, token overlap, decimal density and caption presence.
2. Fit a sigmoid on calibration scores. Keep the widest set with at most 10% observed error. Include tied scores together.
3. Separately test four fixed cutoffs on the frozen classifier without the sigmoid. One accepted error fails a whole paper.

The last policy uses a one-sided exact binomial upper bound with tail probability `0.05 / 4`. Use the lowest passing cutoff or abstain.

Reusing calibration data and development papers limits interpretation. The labels lack independent review. These results provide no deployment guarantee.

</details>

## Reproduce

Use the [pinned PDFs](../atom/semantic.md#asset-setup). No model download is needed if the PDFs are present.

```sh
python -m pip install -r experiments/requirements-risk.txt
python -m experiments.risk.pilot ../assets/atoms > run.json
python -m unittest experiments.risk.test_pilot
```
