# How many passages should a reader inspect?

We tested the BM25 implementation on 2,067 paragraphs from 48 articles
in [SQuAD v1.1 dev](https://rajpurkar.github.io/SQuAD-explorer/).
These articles were separate from the atomistic PDFs used to build
PaperTrace. The corpus is public and could have appeared in model training.
This test bypasses PDF parsing and uses the fixed index of all paragraphs.

## Split conformal sets

Choose one question per article, then shuffle the articles with seed 2026.
Use 32 for calibration and 16 for evaluation. Define nonconformity for
paragraph i as 1 minus its BM25 score divided by the largest score.
When no terms match, keep every paragraph. At target miss rate α the
cutoff is the ceil(33 × (1 − α)) order statistic of calibration scores
for gold paragraphs, augmented with the maximum possible score of 1.

At α = 0.10, all 16 reference paragraphs were in the set. The largest
set contained ten paragraphs. Top one found 15/16. The retrieval policy
has no access to the answer strings. See [cutoffs and sizes](coverage.json).

## Conformal risk control by article

We sampled five additional questions per article without replacement.
The original 48 questions were excluded. Each article contributes one
loss, the fraction of its five source paragraphs absent from the top k.
Select the smallest k up to 50 with (sum of 32 calibration losses + 1)/33
at most α. If no k qualifies, the policy returns no cutoff.

| Target miss rate | Selected k | Test misses / 80 |
|---|---:|---:|
| 5% | 19 | 4 |
| 10% | 6 | 5 |
| 20% | 2 | 9 |
| 30% | 1 | 16 |

The [grouped run](grouped.json) preserves question IDs and ranks.
This controls expected retrieval loss under exchangeability of article
groups and a fixed scoring rule. It does not certify answer correctness,
conditional error after abstention, or coverage on new scientific PDFs.
The four targets are separate policies. No test result selects a default.

## Paired generation

Each Qwen2.5-Instruct Q4_K_M model saw exactly the highest-ranked
paragraph for each of the 16 test questions from the first experiment.
We asked for the shortest answer span, allowed UNKNOWN and limited greedy
ChatML generation to 24 tokens. There was no truncation. The prompts
did not contain reference answers. This is a component test, separate
from the PDF chat and its citation filter.

| Model | Exact match | Mean token F1 | UNKNOWN |
|---|---:|---:|---:|
| [1.5B](small.jsonl) | 13/16 | 0.904 | 1 |
| [3B](large.jsonl) | 9/16 | 0.683 | 2 |

The larger model lost four exact matches and gained none. Exact match
ignores punctuation, English articles, case and repeated whitespace.
F1 uses multiset word overlap with the best reference. An unmatched
answer can be a paraphrase. This small sample cannot rank the models
generally. Runs overlapped on CPU with different thread settings
(four for 1.5B, two for 3B), so timings are diagnostic only.

## Reproduction

Use Python 3.12, the repo requirements and llama-cpp-python 0.3.16.
Download [dev-v1.1.json](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json)
and the official Q4_K_M GGUF files for
[1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)
and [3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF).
The runner verifies SHA-256 digests. Run these from the repo root.

    python -m experiments.external.run dev-v1.1.json
    python -m experiments.external.grouped dev-v1.1.json
    python -m experiments.external.run dev-v1.1.json 1.5B small.gguf
    python -m experiments.external.run dev-v1.1.json 3B large.gguf
    python -m experiments.external.summary

The last command scores the committed runs without downloading weights.
