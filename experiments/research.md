# Does splitting the question help?

**One extra question had all its sources.** The planner used 61 searches for 40 questions, compared with 40 for BM25. Both kept up to three notes.

| Questions | BM25 | Research |
|---|---:|---:|
| One required note | 28/30 | 28/30 |
| Two required notes | 7/10 | 8/10 |
| All answerable | 35/40 | 36/40 |

## What changed?

- **Cases 35 and 37 recovered.** In 35, the term COLL linked two notes.
- **Case 40 lost.** Filtering on OC20 removed the SchNet passage.
- **Missing evidence.** With the required note hidden, the planner blocked 8/10 answers. Cases 42 and 44 still matched words without the required number.

These [development traces](research_results.jsonl) use note IDs, not page numbers. Extra searches and filtering both changed. The planner was tuned on these examples.

## Reproduce

```sh
python -m experiments.research_eval
python -m unittest tests.test_research
```

Set `QM9_PDFS` to the [demo directory](../docs/README.md#optional-comparison-demo) for the PDF regression.

For “What does EGNN stand for?”, BM25 ranked a bibliography on page 10 first. A search for `EGNN EGNNs` found the definition on page 1.

## Can the model finish a report?

Qwen2.5 3B completed **0/3 tool runs** with or without a reminder. Reported tokens rose from 6,767 to 12,127.

- Case 1 verified the evidence twice without exporting.
- Case 35 repeated the same search three times and missed both required notes.
- Three timings make the reported p95 the maximum. This is a diagnostic run.

<details>
<summary>Interpret the local review logs</summary>

| Field | Interpretation |
| --- | --- |
| `abstained` | Explicitly withheld, for example `empty_export`. |
| `incomplete` | Protocol stopped, for example `no_tool_call`. |
| `source_notes` | Map local citations to fixture IDs and compare with `required`. |
| `all_sources / answerable` | Complete source coverage. |
| `matching_citations / citations` | Precision against annotated IDs. |
| `steps` and `invalid_calls` | Inspect tool choice and protocol errors. |

The tool loop can read three notes per search across eight actions. Other paths keep three notes overall. Each question rotates the starting method.

Errors count separately. Latency includes cold starts and excludes errors. Check the answer against the cited text before scoring it.

</details>

<details>
<summary>Optional Ollama runs</summary>

Start with three cases. The last command runs all 50. Use fresh output paths.

```sh
ollama pull qwen2.5:3b
python -m experiments.local_review --smoke --output local-review-smoke.jsonl
python -m experiments.local_review
```

Allow one reminder within the same eight actions.

```sh
python -m experiments.local_review --smoke --retry-protocol --output local-review-retry.jsonl
```

For a model-size comparison, keep context settings fixed, warm both models and check the recorded digests.

```sh
ollama pull qwen2.5:7b
ollama run qwen2.5:3b "Hello"
python -m experiments.local_review --smoke --model qwen2.5:3b --output local-review-3b.jsonl
ollama stop qwen2.5:3b
ollama run qwen2.5:7b "Hello"
python -m experiments.local_review --smoke --model qwen2.5:7b --output local-review-7b.jsonl
```

</details>
