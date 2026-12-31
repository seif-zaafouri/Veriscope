# Compare two models with a table budget

**One table misses EGNN. Two tables reveal different splits.** The first result is DimeNet++ page 4. EGNN page 8 contains both models.

| Request | Outcome |
| --- | --- |
| Compare reported U₀ errors | DimeNet++ has the lower value, 6 vs 11 meV. |
| Require matching splits | The caption rules out a direct comparison. |
| Missing model or unknown split | The workflow withholds a verdict. |

## Run the comparison

Use the two [verified PDFs](../extraction/README.md). The workflow ranks 22 pages with two BM25 searches. The budget limits table extraction, not PDF loading.

```sh
python -m pip install -r experiments/requirements-agent.txt
python -m experiments.agent ../assets/atoms audit EGNN DimeNet++ --pause
python -m experiments.agent ../assets/atoms audit --resume
python -m experiments.agent ../assets/atoms scores EGNN DimeNet++ --goal reported
python -m experiments.agent ../assets/atoms limited EGNN DimeNet++ --tables 1
```

- Use a new session ID per run. Pause stops before extraction.
- Resume with the same database and model. Use one writer per session.
- Checkpoints contain source text. Keep `~/.papertrace-sessions.sqlite` private or specify `--db`.

## Optional model review

Append `--ollama MODEL --calls 1`. Use the same model on resume. Up to two calls are allowed. Failures count, and an interrupted call may repeat.

Quotes appear separately and cannot change the verdict. Live Ollama review was not tested here.

## Tests

```sh
python -m unittest discover
QM9_PDFS=../assets/atoms python -m unittest experiments.extraction.check experiments.agent.check
```

In PowerShell set `$env:QM9_PDFS="../assets/atoms"` before the PDF checks.
