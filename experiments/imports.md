# PDF import throughput

**Two processes indexed 448 one-page PDFs per second.** Four added just 2.2%, with overlapping [individual runs](import_runs.csv). Two remains the default.

| PDF count | 1 process | 2 processes | 4 processes |
|---:|---:|---:|---:|
| 10 | 144.1 | 221.2 | 154.7 |
| 100 | 132.0 | 475.2 | 306.9 |
| 1,000 | 227.5 | 447.6 | 457.4 |

Each entry is the median documents per second across three batches. One Celery worker varied its process count. Longer PDFs may behave differently.

<details>
<summary>Timing and hardware</summary>

- Each synthetic PDF had one unique line. Four warm-up documents preceded each setting.
- The timer included staging, Redis delivery, extraction, PostgreSQL writes and polling every 20 ms.
- PDF generation, upload, OCR, embeddings and inference were excluded.
- Linux, AMD EPYC 9V74, 9 visible CPUs, Python 3.12.16, Celery 5.7.0, Redis 6.2.14, PostgreSQL 16.2 and pgvector 0.6.2. Compose now uses Redis 7.

</details>

## Reproduce on an isolated stack

Set `POSTGRES_PASSWORD`. Use a fresh Compose project and a dedicated broker. The benchmark deletes its own rows.

**Terminal 1** — Start one worker.

```sh
docker compose -p vsbench -f compose.yaml -f compose.imports.yaml up --build -d db broker init
docker compose -p vsbench -f compose.yaml -f compose.imports.yaml \
  run --rm worker celery -A veriscope.ingestion.jobs:queue worker --concurrency=1 --loglevel=WARNING
```

**Terminal 2** — Submit the batches.

```sh
docker compose -p vsbench -f compose.yaml -f compose.imports.yaml \
  run --rm -v ./experiments:/app/experiments:ro worker \
  python -m experiments.import_bench --disposable
```

Stop the worker before repeating with concurrency 2 and 4.

## Recovery

With the worker offline, the document stayed queued. Starting the worker completed it. Resubmitting the same bytes left one passage.

[Recover from a broker outage](../docs/imports.md#recover-an-import)
