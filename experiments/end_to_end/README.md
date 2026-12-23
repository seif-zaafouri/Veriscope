# What reaches the reader?

One Qwen2.5-0.5B-Instruct Q4_K_M run on five papers. The eight
[questions](questions.psv) include two definitions, five two-paper tasks
and one invented model. The model never sees the reference answers.

| Policy | Drafts with an unsupported assertion | Released | Fully supported by citations | Complete answers | Abstentions | Median time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 chat | 6/8 | 1/8 | 0/1 | 0/8 | 7/8 | 5.32 s |
| LangGraph | 2/6 | 2/8 | 2/2 | 1/8 | 6/8 | 2.77 s |
| LangGraph + strict check | same drafts | 0/8 | undefined | 0/8 | 8/8 | same run |

The research workflow skipped generation twice. It caught the fictional
model and blocked two separate lookups because one source mentioned
different splits. Shorter prompts and early exits affect latency. This
single CPU run cannot establish a speed advantage.

BM25 retrieved all prespecified reference pages on 1/7 answerable questions,
LangGraph on 3/7. Other pages can work. The PaiNN expansion is also on
page 4, and page 5 gives the rank-one construction in equation 11.

## Two failures worth reproducing

- For the speed question, Qwen read 10.4 minutes per epoch as the time
  saved by DimeNet++. The abstract reports an eightfold speedup. The
  citation filter withheld the draft because it lacked a reference.
- On symmetry, Qwen correctly listed EGNN transformations and PaiNN's
  tensor construction. The original parser moved a leading citation onto
  the preceding sentence. The regression test replays the [original
  outputs](run.jsonl) after fixing both inline and multiline prefixes.
  The reference assignments are now correct. The literal verifier still
  rejects both research answers because they paraphrase the sources.

## Scoring

The [review](review.psv) is a single assistant review against the papers,
without independent adjudication. Unsupported means at least one factual
error or unsupported assertion. An incomplete answer can still be grounded.
For example, the two definitions omit E(n) but the cited pages support
the supplied words. Bare reference numbers count as an empty draft.
A release is a final done event, regardless of any tentative streamed text.
The strict policy reuses the research answer and requires every claim to
be supported, as for chat history. The UI can still show the annotated draft.
No numerical calibration score decides acceptance here.

## Repeat

Install the main requirements and llama-cpp-python==0.3.16. Use the
[previous Qwen model and digest](../chat_eval.md). The runner checks
the five PDF hashes, indexes full papers, uses up to three excerpts
(850 characters each) and alternates method order. Both use the default
ChatML prompt and greedy decoding. Timing excludes indexing and loading.

    python -m experiments.fetch_assets ../assets --tables
    PAPERTRACE_GGUF=/path/to/qwen.gguf python -m experiments.end_to_end.run ../assets/atoms > fresh.jsonl
    python -m experiments.end_to_end.score
    PAPERTRACE_TABLE_PDFS=../assets/atoms python -m unittest experiments.end_to_end.test_run

The scorer reads the committed run. Review new drafts and their cited
pages before replacing the paired run and review files. The sample is
small, includes overlapping questions, and says little about larger models.
