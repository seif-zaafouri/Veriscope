# Comparing reported errors

**DimeNet++ reports the smaller U₀ error.** The EGNN caption says the data splits differ. We cannot tell which model would win on the same test set.

| Paper | PDF page | Table | Architecture | U MAE (meV) | U0 MAE (meV) |
| --- | ---: | ---: | --- | ---: | ---: |
| [EGNN](https://arxiv.org/pdf/2102.09844#page=8) | 8 | 3 | EGNN | 12 | 11 |
| EGNN | 8 | 3 | DimeNet++ | 6 | 6 |
| [DimeNet++](https://arxiv.org/pdf/2011.14115#page=4) | 4 | 2 | DimeNet++ | 6.28 | 6.32 |

## What changes the verdict?

- Removing the caption leaves the split unknown. Equal split sizes do not identify the same molecules.
- Changing the target from U₀ to U blocks the comparison.
- Rounding 6.32 to 6 explains the difference between the reported DimeNet++ U₀ values.

## Reproduce

Use [these assets](../atom/semantic.md). Only `2102.09844.pdf` and `2011.14115.pdf` are required. File hashes pin the layouts.

```sh
python -m pip install -r experiments/requirements-extraction.txt
python -m experiments.extraction ../assets/atoms
QM9_PDFS=../assets/atoms python -m unittest experiments.extraction.check
```

In PowerShell set `$env:QM9_PDFS="../assets/atoms"` before the test.

The two readers extracted 14 and 10 values. Importing twice preserved the same 24 records. [Broader extraction test](cells.md)

<details>
<summary>Persistence and optional model review</summary>

- The CLI defaults to temporary SQLite. Set `VERISCOPE_DATABASE_URL` for a dedicated database. Keep credentials out of Git.
- Add `--ollama MODEL` with a local model that supports structured JSON. Only a mock provider was tested.
- Proposed quotes must appear on the source page. Check attribution manually. Proposals cannot change measurements or verdicts.

</details>

## Caption boundaries

All four searches found the right pages, but only two returned the complete evidence. Expanding to the full page recovered both missing pieces and nearly doubled the text.

<details>
<summary>Reproduce the caption and prompt checks</summary>

Four reconstructed blocks separate the EGNN caption from the scores and the DimeNet++ energy rows from each other. Four synthetic notes compete for rank.

**Complete matches in the top two**

| Layout | Word search | Character search | Fusion | Mean words for fusion |
| --- | ---: | ---: | ---: | ---: |
| Separate blocks | 2/4 | 2/4 | 2/4 | 16.75 |
| Group before indexing | 3/4 | 4/4 | 4/4 | 31.50 |
| Expand after ranking | 4/4 | 4/4 | 4/4 | 31.50 |

```sh
python -m experiments.evidence
python -m experiments.qm9 --case matched
```

1. Repeat the prompt command for `reported`, `masked`, `target` and `precision`.
2. Send each case separately to the same model in a fresh session without browsing. Hide the references.
3. Save responses under the original case IDs. Run `python -m experiments.qm9 predictions.json`.

The five probes reuse evidence. They help debug the comparison rules.

</details>
