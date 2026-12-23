# Which answers did the literal check miss?

We replayed the final research answers from two runs on the same eight
[questions](../end_to_end/questions.psv). Each had five indexed papers,
three passages at most and greedy ChatML decoding. Only answers that
passed citation and subquestion checks reached this stage.

| Generator | Reached verification | All claims supported, literal | All claims supported, hybrid |
| --- | ---: | ---: | ---: |
| [Qwen2.5 0.5B](../end_to_end/run.jsonl) | 2/8 | 0/8 | 2/8 |
| [Qwen2.5 1.5B](larger.jsonl) | 2/8 | 0/8 | 1/8 |

The hybrid reader recovered both smaller-model answers. One leaves out
E(n) in the EGNN expansion. Support does not establish completeness.
The larger model got the acronym right. Its other answer gave 1.7 and
14.36 meV instead of 5.85 and 6.59. The wording fell outside the
measurement parser. Both claims remained unresolved. The other six
questions per run were withheld upstream. Changing the verifier cannot
recover answers missing citations. This sample cannot rank generators.

## How it works

The optional English cross-encoder scores a cited passage as premise and
a claim as hypothesis. We rank single sentences and adjacent pairs by
word overlap, keep up to three per page and require matching acronym
anchors. Changed acronym expansions and unmatched tensor ranks are
filtered before inference. The model only sees unresolved prose. Digits
outside rank descriptors disable this fallback. Parsed quantities,
literal matches, missing citations and conflicting literal evidence keep
their original verdicts.

Each cited page needs a decisive witness. Competing entailment and
contradiction signals cause abstention. The 0.90 softmax cutoff is a
heuristic. Scores are uncalibrated and unrelated to the numeric calibration
study. Passage selection can miss conflicting evidence elsewhere. No
remote inference or API key is needed.

[All 14 development probes](probes.psv) matched their expected labels
in the [recorded replay](results.json). They cover two papers already
used during development. A blind test with new papers and independent
annotation is still needed. The UI displays source evidence and can show
unverified drafts. The all-claims rule controls reuse in chat history.

## Reproduce

Install the project requirements, then run from the repository root.

    python -m experiments.fetch_assets ../assets --tables
    python -m experiments.nli.fetch ../models/nli
    PAPERTRACE_NLI=../models/nli python -m experiments.nli.replay ../assets/atoms > replay.json

The fetcher checks the hashes of the tokenizer, config and AVX2 ONNX
weights from cross-encoder/nli-deberta-v3-small. To generate new drafts
install llama-cpp-python==0.3.16 and use the official Qwen/Qwen2.5-1.5B-Instruct-GGUF
file qwen2.5-1.5b-instruct-q4_k_m.gguf. The runner checks its SHA-256.

    PAPERTRACE_GGUF=/path/to/model.gguf python -m experiments.nli.generate ../assets/atoms > fresh.jsonl

The replay uses committed drafts for paired comparisons. Review the new
outputs before replacing larger.jsonl. The server loads weights on first
use. An unset or unavailable model leaves the literal reader in place.
