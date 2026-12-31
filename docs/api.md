# Reader API

[Interactive API](http://127.0.0.1:8000/docs) · [Models and storage](setup.md) · [Batch imports](#batch-imports)

Run the reader on localhost. It serves PDFs without authentication.

## Tables and claims

| Request | Input | Result |
| --- | --- | --- |
| `GET /tables` | File and query or page | Up to 3 ranked tables or 12 on a page, with up to 250 measurements each. |
| `POST /measurements/compare` | `left` and `right`, each with `file`, `page`, `table` and `id` | The server reads both values again. Missing conditions limit the verdict. |
| `POST /verify` | `file`, `page`, `table` as a string, and one statement in `text` without citation markers | `status`, `reason`, `refs` and `evidence`. |

Numbers are checked against the selected table. Prose checks use the cited page. Paraphrases can fail [literal verification](../experiments/nli/README.md).

## Chat

`GET /providers` lists model IDs. `POST /chat?mode=bm25` accepts these fields.

| Field | Value |
| --- | --- |
| `question` | Current question |
| `provider` | Configured provider name |
| `history` | Up to three question and answer pairs |
| `allow_external` | Must be true for [remote generation](setup.md#remote-models) |

Each line of the response is a JSON event.

1. Read the sources, then display draft text as provisional.
2. Track usage when available.
3. Handle `done` with citations and claims, `abstain` or `error`.

The browser keeps only fully supported turns for follow-ups. The server stores no conversation history in its database.

## Multi-step search

`POST /research` accepts the chat body. The first event is a search audit. Without generation, the last event is `extracts` or `abstain`.

| Parameter | Default | Effect |
| --- | --- | --- |
| `mode` | `bm25` | Initial ranking |
| `budget` | `5` | One to five searches, up to eight pages each |
| `synthesize` | `false` | Generate an answer |
| `correct` | `false` | With synthesis enabled, allow one local retry |

The planner splits up to three subjects from the current question. It retries missing terms with BM25 and may follow shared acronyms.

Missing subjects or detected conflicts block generation. Each subject needs a citation. A lexical match alone cannot establish support.

### Retry a local answer

Use `POST /research?synthesize=true&correct=true` with GGUF or Ollama. In the reader, select **Multi-step search → Verify and retry once**.

- Both attempts share the search budget.
- A provider error or initial evidence block stops the run.
- A `retry` event gives the reason and query. Usage covers both attempts.

[Retry results](../experiments/repair.md)

## Tool review

Compare search alone with a tool-capable Ollama model using the [demo papers](README.md#optional-comparison-demo).

```sh
curl -s http://127.0.0.1:8000/research -H 'Content-Type: application/json' \
  -d '{"provider":"ollama","question":"Which splits did EGNN and DimeNet++ use on QM9?"}'
curl -s http://127.0.0.1:8000/review -H 'Content-Type: application/json' \
  -d '{"question":"Which splits did EGNN and DimeNet++ use on QM9?"}'
```

The model has eight turns and one tool call per turn. Only verified check IDs can enter an exported report. All IDs expire after the request.

Inspect `steps` before interpreting a missing answer. Free text, parallel calls and exhausted turns can all prevent completion.

```sh
python -m unittest tests.test_reviewer
```

[Recorded failures](../experiments/research.md) · [Checkpointed comparison CLI](../experiments/agent/README.md)

## Review metrics

`GET /metrics` reports per-process counts under `reviews`. The latency p95 covers the last 256 completed attempts, including errors. Token counts depend on Ollama usage data.

### Optional Langfuse tracing

1. Install `python -m pip install -r requirements-tracing.txt` in the web environment.
2. Set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`. Choose a local instance to keep traces on your machine.
3. Set `VERISCOPE_TRACE=langfuse` and restart the web process.

Traces contain timing, tools, token counts and outcomes. They omit questions, page text, arguments and errors.

Run `python -m unittest tests.test_telemetry` to check this behavior.

## Batch imports

Index a growing collection in PostgreSQL without rereading older PDFs.
This index is separate from the [browser library](README.md). Page previews still need the original files.

<details>
<summary>Start workers, upload a PDF and search</summary>

Set `POSTGRES_PASSWORD` in a local `.env` file. Use a fresh Compose project and keep it on localhost.

```sh
docker compose -p veriscope -f compose.yaml -f compose.imports.yaml up --build --scale worker=2
```

**Submit a PDF**

Run the first command in another terminal. Replace `DIGEST` with the ID from the HTTP 202 response. Wait for `ready` before searching.

```sh
curl -s 'http://127.0.0.1:8000/imports?file=paper.pdf' \
  -H 'Content-Type: application/pdf' --data-binary @paper.pdf
curl -s http://127.0.0.1:8000/imports/DIGEST
curl -s 'http://127.0.0.1:8000/imports/search?q=QM9'
curl -s 'http://127.0.0.1:8000/review?corpus=imports' \
  -H 'Content-Type: application/json' -d '{"question":"What does the paper report on QM9?"}'
```

Only the last request needs Ollama. The container uses `host.docker.internal` on port 11434. A loopback-only host service may be unreachable.

Set `VERISCOPE_REVIEW_URL` to a trusted local Ollama chat endpoint if necessary.

</details>

### Recover an import

| State | Action |
| --- | --- |
| `queued` | Check the worker. If broker delivery failed, resubmit identical bytes. |
| `ready` | Search the extracted text. |
| `invalid` | Check encryption, page count and text extraction. Run OCR on scans. |
| `failed` | Fix the worker or model and resubmit. Failed uploads retain their bytes. |

Redis carries only a digest. PostgreSQL holds the PDF until the worker commits its passages. Duplicate deliveries can commit only once.

The first filename stays attached to identical content. Reusing it for different bytes returns HTTP 409. Transient database errors get up to three retries.

<details>
<summary>Enable vector search</summary>

1. [Download MiniLM](setup.md#enable-neural-ranking) into `models/sentence-transformers`.
2. Set `IMPORT_MODELS=/models` before importing.
3. Append `&dense=true` to the search URL.

Earlier text-only rows have no vectors. Use a separate database when changing encoders. Batch review still uses PostgreSQL full-text search.

</details>

[Worker throughput and recovery tests](../experiments/imports.md)
