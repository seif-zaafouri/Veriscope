# Can one more search recover a rejected answer?

We used the eight [Qwen2.5 1.5B research drafts](nli/larger.jsonl).
The first pass replays the original text on the same ranked pages and
reuses [recorded verification results](nli/results.json) for the two
answers that passed citation checks. Rejected drafts still go through
citation checks. The second pass runs Qwen locally with the same greedy
settings and a short instruction about the failure. It only receives
the current passages and the question, never the rejected answer.

The second pass uses the literal and numeric readers. An automatic
safety review stopped the live NLI run over a telemetry request, so this
replay has no live NLI dependency. This asymmetry can penalize valid
paraphrases in the second pass. It measures incremental recovery under
this deployment choice. It cannot establish how a full NLI retry would do.

Search is bounded to five calls shared across both generations. We
target the first uncovered task with an unused query and rerank the
combined pool. A citation can cover more than one task. This heuristic
does not prove the answer is complete. An evidence block, a provider
error or an exhausted budget ends the loop.

## Measurement

[Raw results](repair_results.jsonl) include withheld revisions. Retry
time starts after the additional retrieval and includes generation and
checking. The local tokenizer counts user prompt and response content,
excluding the system instruction, ChatML delimiters and stop tokens.
Times are single CPU observations and exclude model and index loading.

Use the same PDFs and GGUF as in the [semantic evaluation](nli/README.md).

    PAPERTRACE_GGUF=/path/to/model.gguf python -m experiments.repair_eval ../assets/atoms > trial.jsonl

## Results

One of eight answers passed before correction and the same one passed
afterwards. Four retries consumed 4,041 extra content tokens on top of
3,795 first-pass tokens and took 122.93 seconds in total. This excludes
the interrupted trial. The paired run was resumed at question six after
adding truncation accounting. An error row records the token count but
omits truncated text.

- PaiNN's expansion became UNKNOWN.
- The speed comparison gained references but still lacked verified measurements.
- The symmetry revision confused invariance with equivariance.
- The energy revision copied a table and hit the 400-token output limit.

The two initial evidence blocks remained in place. The paired definitions
had already used five searches. Retrying every eligible failure did not
help here. A useful next experiment would isolate attribution repair
for missing references while keeping the original factual text fixed.
