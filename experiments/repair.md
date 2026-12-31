# Did a second attempt help?

**One of eight answers passed before and after correction.** Four retries added 4,041 content tokens and 122.93 seconds. Retries remain off by default.

| Question | What happened on retry |
| --- | --- |
| PaiNN definition | The model returned `UNKNOWN`. |
| Speed | More citations, still no verified measurements. |
| Symmetry | The answer confused invariance and equivariance. |
| Energy | A copied table exhausted the 400-token limit. |

Two questions were blocked before generation. Another used all five searches on the first attempt.

## What the timing covers

- The first pass reused [Qwen 1.5B drafts](nli/larger.jsonl) and [recorded checks](nli/results.json).
- The live semantic replay was interrupted. Retries used only literal and numeric checks, which can reject valid paraphrases.
- Both attempts shared five searches. Retry time covered generation and verification after extra retrieval.
- Content counts exclude system instructions, delimiters and stop tokens. The first pass used 3,795 tokens.

The [recorded run](repair_results.jsonl) resumed at question six after a change to truncation accounting. Interrupted trial time is excluded.

## Reproduce

Use the [same PDFs and model](nli/README.md#generate-fresh-drafts).

```sh
VERISCOPE_GGUF=/path/to/model.gguf python -m experiments.repair_eval ../assets/atoms > trial.jsonl
```
