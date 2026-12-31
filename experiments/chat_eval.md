# Citation checks on 12 questions

**The right note was available in 11 cases. Only two drafts passed the citation filter.**

| Outcome | Count |
| --- | ---: |
| Passed with the expected citation | 2 |
| Withheld despite retrieving the expected note | 9 |
| Withheld after missing the note | 1 |

A withheld draft may have a malformed citation. The [recorded IDs](chat_results.jsonl) refer to notes, not PDF pages.

## A valid citation can be irrelevant

Asked what EGNN stands for, the model linked to a bibliography on page 10. The link opened correctly but the passage did not answer the question.

[How the research workflow handled it](research.md)

## Reproduce

Set up [local GGUF generation](../docs/setup.md#models) and set `VERISCOPE_GGUF`. Run `python -m experiments.chat_eval`.

- Qwen2.5-0.5B-Instruct Q4_K_M, greedy ChatML, no history.
- First 12 atomistic questions, three BM25 results each.
- SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
