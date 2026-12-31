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
