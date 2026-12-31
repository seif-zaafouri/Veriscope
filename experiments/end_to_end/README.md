# From question to cited answer

**One of eight research answers was complete.** Two answers had supporting citations. Requiring a literal match would have withheld both.

| Metric | BM25 chat | LangGraph | Strict replay |
| --- | ---: | ---: | ---: |
| Drafts with unsupported claims | 6/8 | 2/6 | Same drafts |
| Released | 1/8 | 2/8 | 0/8 |
| Fully supported among releases | 0/1 | 2/2 | Undefined |
| Complete answers | 0/8 | 1/8 | 0/8 |
| Abstentions | 7/8 | 6/8 | 8/8 |
| Median time | 5.32 s | 2.77 s | Same run |

The [eight questions](questions.psv) cover two definitions, five comparisons and a fictional model. A release is a final `done` event. The interface may also show a provisional draft.

## Where answers failed

- **Search.** BM25 found every expected page for 1/7 answerable questions. LangGraph found them for 3/7. Other valid pages exist.
- **Interpretation.** The model mistook 10.4 minutes per epoch for time saved. The abstract reports an eightfold speedup.
- **Citations.** The old parser attached a leading reference to the previous sentence. The regression test replays the [original drafts](run.jsonl).

The [review](review.psv) had one AI reviewer and no independent adjudication. A supported definition still omitted E(n).

## Reproduce

Use [Qwen 0.5B](../chat_eval.md) with `llama-cpp-python==0.3.16`. Both methods used greedy ChatML and up to three excerpts of 850 characters.

```sh
python -m experiments.fetch_assets ../assets --tables
VERISCOPE_GGUF=/path/to/qwen.gguf python -m experiments.end_to_end.run ../assets/atoms > fresh.jsonl
python -m experiments.end_to_end.score
VERISCOPE_TABLE_PDFS=../assets/atoms python -m unittest experiments.end_to_end.test_run
```

The scorer reads the committed run. Review new drafts and citations before replacing it. Timing excludes loading and indexing. Early exits affected this CPU run.
