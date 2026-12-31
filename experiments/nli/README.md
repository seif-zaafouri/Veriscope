# Checking paraphrases

**The semantic check recovered three answers that literal matching rejected.** Only four drafts across both runs reached verification.

| Generator | Reached verification | All claims supported, literal | All claims supported, hybrid |
| --- | ---: | ---: | ---: |
| [Qwen2.5 0.5B](../end_to_end/run.jsonl) | 2/8 | 0/8 | 2/8 |
| [Qwen2.5 1.5B](larger.jsonl) | 2/8 | 0/8 | 1/8 |

We replayed the same [eight questions](../end_to_end/questions.psv) on five papers. One supported answer still omitted E(n) from the EGNN definition.

## When to trust the label

1. Check quantities and literal matches first.
2. For unresolved English prose, select up to three sentences or adjacent pairs per page. Filter mismatched acronyms and tensor ranks.
3. Require decisive evidence on every cited page. Withhold the verdict if the signals conflict.

The 0.90 score cutoff is heuristic. All [14 probes](probes.psv) matched their expected labels in the [replay](results.json), but they cover only two development papers.

## Reproduce

The fetcher checks tokenizer, config and AVX2 ONNX weights for `cross-encoder/nli-deberta-v3-small`.

```sh
python -m experiments.fetch_assets ../assets --tables
python -m experiments.nli.fetch ../models/nli
VERISCOPE_NLI=../models/nli python -m experiments.nli.replay ../assets/atoms > replay.json
```

### Generate fresh drafts

Use `llama-cpp-python==0.3.16` with the official `qwen2.5-1.5b-instruct-q4_k_m.gguf`. Review new outputs before replacing the paired drafts.

```sh
VERISCOPE_GGUF=/path/to/model.gguf python -m experiments.nli.generate ../assets/atoms > fresh.jsonl
```
