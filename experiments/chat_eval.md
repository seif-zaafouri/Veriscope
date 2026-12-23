# Can a small local model cite the right passage?

A quick diagnostic with Qwen2.5-0.5B-Instruct Q4_K_M, llama-cpp-python
0.3.16, ChatML and greedy decoding. The 12 prompts are the first 12
questions from the existing atomistic notes. No history, BM25 top three,
no paid calls. The model file SHA-256 was
74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db.

- Retrieval included the expected note on 11 of 12 questions.
- Two drafts passed the citation filter (questions 5 and 6). Both cited
  the expected note and echoed a relevant passage.
- Ten drafts were withheld. Nine of these had the right note available.
  The filter groups missing or invalid citations with abstentions. These
  events do not prove the model recognized insufficient evidence.

The IDs in [the run](chat_results.jsonl) are note identifiers. This small
test measures citation behavior, not factual accuracy or PDF comprehension.
In particular, it does not measure the hosted models. The first retrieved
passage remains visible in the UI even when a draft is withheld.

To reproduce, install the optional GGUF dependency from the README, set
PAPERTRACE_GGUF to the local file and run python -m experiments.chat_eval.

A separate live browser check on the two QM9 PDFs exposed a counterexample.
Asked what EGNN stands for, the model cited a bibliography fragment on
page 10 of 2102.09844.pdf. The page existed and the link opened, but the
answer was off-topic. This is why checking citation IDs alone cannot
establish entailment. Include this case when evaluating claim verification.
