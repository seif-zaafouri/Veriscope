# What we measured

| Question | Result | Details |
| --- | --- | --- |
| Did search find the reference passage? | 75/80 in the first six results | [SQuAD](external/README.md) |
| Did splitting questions help? | 36/40 vs 35/40 with one search | [Research](research.md) |
| Did search find the exact table? | 32/42 in the first three results | [Tables](tables/README.md) |
| Could the reader extract both values? | 10/18 after search | [Cells](extraction/cells.md) |
| Did retrying recover an answer? | No gain in four retries | [Retries](repair.md) |
| How fast were batch imports? | 448 synthetic one-page PDFs/s with two processes | [Imports](imports.md) |

Each row uses its own task and dataset. A retrieved passage can still lead to an incorrect answer.

## Related checks

| Task | Experiments |
| --- | --- |
| Find sources | [Notes](atom/README.md) · [Full papers](atom/semantic.md) · [Page ranking](retrieval.md) |
| Compare values | [Table audit](extraction/README.md) · [Workflow](agent/README.md) · [Rounding](risk/claims.md) |
| Evaluate answers | [Cited answers](end_to_end/README.md) · [Numbers](extraction/cells.md#checking-claims) · [Paraphrases](nli/README.md) |
| Withhold weak results | [Page selection](risk/README.md) |

Run commands from the repository root with the [project environment](../README.md#get-started) active.

<details>
<summary>Test search on your own papers</summary>

```sh
python -m experiments.benchmark
```

This checks six toy cases. To score your library, create `gold.json` with one expected PDF page per question.

```json
[["Which estimator controls image risk?", "paper.pdf", 7]]
```

Run `python -m experiments.benchmark gold.json`.

- **Hit@1** counts first-place matches.
- **MRR@3** averages reciprocal rank, scoring zero beyond third place.

Use separate questions for tuning.

</details>
