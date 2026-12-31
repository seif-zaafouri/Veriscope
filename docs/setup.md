# Local setup

[Quick start](../README.md#get-started) · [Models](#models) · [Search](#search-options) · [Docker](#docker)

## Windows PowerShell

Use `Start.cmd` or run these commands from the project folder.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn veriscope.api.app:app --host 127.0.0.1
```

## Storage

| Data | Default | Override |
| --- | --- | --- |
| PDFs | `papers/` | `VERISCOPE_PAPERS` |
| Measurements | `~/.papertrace-evidence.sqlite` | `VERISCOPE_DATABASE_URL` for PostgreSQL |
| Notes | Browser storage | Export to Markdown before clearing site data. |

Set variables before startup. Legacy `PAPERTRACE_` names still work when the corresponding `VERISCOPE_` setting is absent.

## Models

| Option | Setup |
| --- | --- |
| Ollama | [Install the default model](README.md#ask-a-question) or set `VERISCOPE_MODEL` to an installed name. |
| GGUF | Install `llama-cpp-python==0.3.16` and point `VERISCOPE_GGUF` to a ChatML-compatible file. You may need a C++ compiler. |

GGUF takes precedence when configured. Search needs neither option.

### Optional paraphrase checks

The default verifier checks numbers and literal matches first. For inconclusive English text, enable the local DeBERTa model.

```sh
python -m experiments.nli.fetch ../models/nli
VERISCOPE_NLI=../models/nli python -m uvicorn veriscope.api.app:app
```

[Verification results and limits](../experiments/nli/README.md)

## Remote models

Remote generation is off by default. Only use it with documents you can share.

The browser asks before each request. Up to three previous exchanges and five excerpts can leave your computer, including text from earlier local turns.

Set both variables on the Python server. Keep keys out of browser code and Git. The default Docker setup does not forward these secrets.

| Provider | Secret | Streaming model ID |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `VERISCOPE_OPENAI_MODEL` |
| Mistral | `MISTRAL_API_KEY` | `VERISCOPE_MISTRAL_MODEL` |
| Claude | `ANTHROPIC_API_KEY` | `VERISCOPE_ANTHROPIC_MODEL` |

<details>
<summary>Cost estimates and retries</summary>

Set rates in USD per million tokens. Replace `OPENAI` with `MISTRAL` or `ANTHROPIC` as needed.

```text
VERISCOPE_OPENAI_INPUT_USD_PER_M
VERISCOPE_OPENAI_OUTPUT_USD_PER_M
```

- Estimates require usage and both rates. They exclude discounts, cache pricing and fees.
- Canceling a stream may not stop billing.
- A 429 or 503 before the first token allows one retry after at most five seconds. Partial responses are never retried.

</details>

## Search options

Select **Search → Passages → Ranking**. This also sets the search method for local answers.

| Method | How it ranks passages |
| --- | --- |
| BM25 | Matches query terms. Works immediately. |
| Fusion | Combines word and character scores with weights of 65% and 35%. Drops scores below 0.035. |
| Hybrid | Combines the top 50 lexical and vector matches using reciprocal ranks with offset 60. |
| Reranking | Rescores the first 20 candidates before grouping by page. |

Each window contains up to 160 words with 35 words of overlap. Duplicate excerpts keep their first location. Search returns one match per PDF page.

### Enable neural ranking

Use Python 3.12 and an AVX2 CPU. Run in PowerShell with your virtual environment active. Omit `--specter` for the smaller model bundle.

```powershell
python -m pip install -r requirements.txt
python -m experiments.fetch_assets models --specter
$env:VERISCOPE_MODELS = (Resolve-Path models).Path
python -m uvicorn veriscope.api.app:app --host 127.0.0.1
```

The first query builds vectors. Imports and restarts invalidate the in-memory cache. Even an unrelated query can return a top match.

[Page retrieval results](../experiments/retrieval.md)

## Docker

1. Put PDFs in `papers/` and set `POSTGRES_PASSWORD` in your shell.
2. Run `docker compose up --build`.
3. Open [the reader](http://127.0.0.1:8000). The PDF mount is read-only. Add files on the host and restart the web service.

Compose uses PostgreSQL 16 with a named volume. The default image has no model server.

### Persist vectors

With weights in `models/` and the database password set, run

```sh
docker compose -f compose.yaml -f compose.vector.yaml up --build
```

For existing PostgreSQL, install pgvector and set `VERISCOPE_VECTOR_URL` to a `postgresql+psycopg` URL.

The table stores normalized vectors and indices by encoder and corpus. Old snapshots persist until deleted. Keep the database private.

[Batch imports](api.md#batch-imports) · [API reference](api.md)
