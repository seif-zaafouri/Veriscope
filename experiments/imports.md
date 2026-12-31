# When does another Celery process help?

The local reader reopens older PDFs on import. The batch path instead
stores one document at a time. Its workers must still compete with
the producer for CPU and database time. I wanted to know whether
increasing concurrency beyond two was worth the memory.

## Throughput

One Celery worker, varying the number of prefork child processes.
Each cell is the median of three batches in documents per second.

| PDF count | 1 process | 2 processes | 4 processes |
|---:|---:|---:|---:|
| 10 | 144.1 | 221.2 | 154.7 |
| 100 | 132.0 | 475.2 | 306.9 |
| 1,000 | 227.5 | 447.6 | 457.4 |

At 1,000 files, two processes nearly doubled throughput. Moving from
two to four added 2.2%. The [individual runs](import_runs.csv) overlap
at those settings. Two remains the default. This experiment cannot
establish an optimal concurrency for longer papers.

The producer generates one-page PDFs with a single line of unique text
before starting the timer. It calls the same submission function as the
API, waits for all rows to become ready, then verifies one passage per
file. Time includes staging, Redis delivery, extraction, PostgreSQL writes
and polling every 20 ms. It excludes network uploads, OCR, embedding and
model inference. Short batches are sensitive to the polling interval.

Linux, AMD EPYC 9V74, 9 logical CPUs visible, Python 3.12.16,
Celery 5.7.0, Redis 6.2.14, PostgreSQL 16.2 and pgvector 0.6.2 on one
host. Concurrency increased in order. Four warm-up documents preceded
each set. The Compose setup below uses Redis 7, so expect different times.

## Reproduce on an isolated stack

From the project root, set POSTGRES_PASSWORD locally and use a fresh
Compose project. The test deletes its own rows after checking them.
Keep other traffic off this broker. For each concurrency, stop the
previous worker before starting the next one.

    docker compose -p vsbench -f compose.yaml -f compose.imports.yaml up --build -d db broker init
    docker compose -p vsbench -f compose.yaml -f compose.imports.yaml run --rm worker celery -A veriscope.ingestion.jobs:queue worker --concurrency=1 --loglevel=WARNING

In a second terminal, run the producer. Repeat with concurrency 2 and 4.

    docker compose -p vsbench -f compose.yaml -f compose.imports.yaml run --rm -v ./experiments:/app/experiments:ro worker python -m experiments.import_bench --disposable

## What happens if the worker is offline?

With the broker running and no consumer, a submitted document stayed
queued. Starting the worker brought it to ready. Submitting identical
bytes again returned the original digest and left one passage.
A broker outage between staging and publication is a different failure.
[Resubmit the original bytes](../GUIDE.md#shared-imports) to recover.
