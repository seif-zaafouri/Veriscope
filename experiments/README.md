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

## Explore by task

- **Find sources** — [Notes](atom/README.md) · [Full papers](atom/semantic.md) · [Source diversity](atom/diversity.md) · [Page ranking](retrieval.md)
- **Compare numbers** — [Table audit](extraction/README.md) · [Caption boundaries](evidence.md) · [Workflow](agent/README.md)
- **Check answers** — [Citations](chat_eval.md) · [Claims](claims.md) · [Paraphrases](nli/README.md) · [Full run](end_to_end/README.md)
- **Decide when to abstain** — [Page selection](risk/README.md) · [Rounding](risk/claims.md)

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
