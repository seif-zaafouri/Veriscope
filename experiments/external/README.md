# How many passages should a reader inspect?

**Six passages covered 75 of 80 held-out questions.** This measures whether BM25 found the reference paragraph. It says nothing about the accuracy of an answer generated from it.

## Fixed number of passages

| Target miss rate | Selected k | Test misses / 80 |
|---|---:|---:|
| 5% | 19 | 4 |
| 10% | 6 | 5 |
| 20% | 2 | 9 |
| 30% | 1 | 16 |

We indexed 2,067 paragraphs from 48 [SQuAD articles](https://rajpurkar.github.io/SQuAD-explorer/). The test bypasses PDF parsing. Each article contributes five questions.

<details>
<summary>How the cutoff was chosen</summary>

1. Shuffle articles with seed 2026. Use 32 for calibration and 16 for testing.
2. For each article, count the fraction of its five paragraphs missing from the top k.
3. Choose the smallest k up to 50 with `(sum of calibration losses + 1) / 33` at or below the target. Return no cutoff if none qualifies.

The [grouped run](grouped.json) excludes questions from the single-question test below. Each target defines a separate policy.

The expected loss bound assumes exchangeable article groups and a fixed scoring rule. It does not transfer automatically to scientific PDFs.

</details>

## Variable number of passages

Using one different question per article, the [variable cutoff](coverage.json) found **16/16** test paragraphs at a 10% target. The largest set held ten passages. The first match alone covered 15/16.

Score each paragraph with `1 − score / best score`. Keep all on a zero match. Use calibration rank `ceil(33 × (1 − α))` after adding a maximum score of 1.

## Answers from the first match

| Model | Exact match | Mean token F1 | UNKNOWN |
|---|---:|---:|---:|
| [1.5B](small.jsonl) | 13/16 | 0.904 | 1 |
| [3B](large.jsonl) | 9/16 | 0.683 | 2 |

Both Qwen models received the same top paragraph for each of those 16 questions. Greedy ChatML allowed 24 tokens or `UNKNOWN`.

Exact match ignores case, punctuation, English articles and repeated spaces. F1 measures word overlap with the best reference. This public sample is too small to rank models generally.

## Reproduce

Use [dev-v1.1.json](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json). For generation install `llama-cpp-python==0.3.16` and download the Q4_K_M files for [1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) and [3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF).

```sh
python -m experiments.external.run dev-v1.1.json
python -m experiments.external.grouped dev-v1.1.json
python -m experiments.external.run dev-v1.1.json 1.5B small.gguf
python -m experiments.external.run dev-v1.1.json 3B large.gguf
python -m experiments.external.summary
```

The last command scores committed runs without downloading models.
