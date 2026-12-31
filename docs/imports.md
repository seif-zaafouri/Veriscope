# Batch imports

Index a growing collection in PostgreSQL without rereading older PDFs.
This index is separate from the [browser library](../GUIDE.md). Page previews still need the original files.

## Start the workers

Set `POSTGRES_PASSWORD` in a local `.env` file. Use a fresh Compose project and keep it on localhost.

```sh
docker compose -p veriscope -f compose.yaml -f compose.imports.yaml up --build --scale worker=2
```

## Submit a PDF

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

## Recover an import

| State | Action |
| --- | --- |
| `queued` | Check the worker. If broker delivery failed, resubmit identical bytes. |
| `ready` | Search the extracted text. |
| `invalid` | Check encryption, page count and text extraction. Run OCR on scans. |
| `failed` | Fix the worker or model and resubmit. Failed uploads retain their bytes. |

Redis carries only a digest. PostgreSQL holds the PDF until the worker commits its passages. Duplicate deliveries can commit only once.

The first filename stays attached to identical content. Reusing it for different bytes returns HTTP 409. Transient database errors get up to three retries.

## Enable vector search

1. [Download MiniLM](setup.md#enable-neural-ranking) into `models/sentence-transformers`.
2. Set `IMPORT_MODELS=/models` before importing.
3. Append `&dense=true` to the search URL.

Earlier text-only rows have no vectors. Use a separate database when changing encoders. Batch review still uses PostgreSQL full-text search.

[Worker throughput and recovery tests](../experiments/imports.md)
