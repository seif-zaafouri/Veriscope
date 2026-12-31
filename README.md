# Veriscope

**Can you rank two models from the same table?** For the molecular property
QM9 U₀, DimeNet++ reports an error of 6 meV and EGNN reports 11 meV.
The caption of [Table 3 in the EGNN paper](https://arxiv.org/pdf/2102.09844#page=8)
says their train, validation and test splits differ. The numbers alone
cannot tell you which model would win on the same test set.

I built Veriscope to check comparisons like this while reading research
papers. Search local PDFs, jump to a cited page and inspect the evidence
behind a claim. Search and the worked example run without an API key or LLM.

[Watch the 21-second demo](docs/Veriscope.mp4) · [Setup and API guide](GUIDE.md) · [Experiments](experiments/README.md)

## Try the comparison

Use Python 3.12 in a virtual environment. These commands install the
dependencies, download the two public demo papers and start the reader.
On Windows you can also use [Lancer.cmd](Lancer.cmd).

```sh
python -m pip install -r requirements.txt
python -m experiments.tables.demo
python -m uvicorn veriscope.api.app:app --host 127.0.0.1 --no-access-log
```

Open [localhost:8000](http://127.0.0.1:8000), select **Comparaison** and
keep the defaults. Inspect the highlighted cells and the caption. The
overlay is specific to the two demo papers. For your own PDFs, skip the
download, import files in **Bibliothèque** and search under **Recherche**.

## How it works

The browser talks to FastAPI. The local reader uses one web process and
keeps the PDF index in memory. Each hit carries its filename and page
number so you can open the original evidence.

| Path | What happens | Entry point |
|---|---|---|
| Search | Rank passages with BM25 or TF-IDF. Optionally combine lexical and dense retrieval and rerank with a cross-encoder. | [Retrieval](veriscope/retrieval/index.py) |
| Research | LangGraph splits a question into searches and checks whether the results cover each part. | [Search workflow](veriscope/agents/research.py) |
| Review · experimental | A local Ollama model chooses tools. The server only exports statements that passed verification. The model can still fail to complete an export. | [Tool loop](veriscope/agents/reviewer.py) |
| Batch import · optional | Redis queues document IDs. Celery workers extract new PDFs and commit passages to PostgreSQL, with optional pgvector search. | [Worker](veriscope/ingestion/jobs.py) and [storage](veriscope/ingestion/catalog.py) |

The [batch API](GUIDE.md#shared-imports) stores text separately from the
browser library. Use it to index a collection without reprocessing
older files. The browser needs the original PDFs for page previews.

## What changed after measurement

- **Keep single search as the baseline.** On 40 development questions,
  BM25 found all required notes in 35 cases. Splitting questions with
  LangGraph recovered two cases and lost one. [Inspect the misses](experiments/research.md).
- **Leave retries off by default.** Four retries across eight questions
  used 4,041 extra content tokens without recovering a verified answer.
  [Read the failure analysis](experiments/repair.md).
- **Start with two worker processes.** Across three batches of 1,000
  synthetic one-page PDFs per setting, median throughput rose from 228
  to 448 documents/s. Four processes reached 457. This covers staging,
  queueing, extraction and lexical indexing. [See the raw runs](experiments/import_runs.csv)
  and [reproduction steps](experiments/imports.md).

For a separate retrieval check, I calibrated a six-passage cutoff on
32 SQuAD articles. BM25 retrieved the reference paragraph for **75 of 80**
questions from 16 held-out articles. [This measures retrieval coverage](experiments/external/README.md).
It does not establish answer accuracy on scientific PDFs.

## Running locally

Keep the reader on localhost and use trusted PDFs. It has no accounts.
Notes and reading position stay in the browser. Export notes to Markdown
before clearing browser storage. Remote generation and
[Langfuse tracing](GUIDE.md#review-traces) are opt-in.

Check readiness at `/status` and aggregate metrics at `/metrics`.
[GitHub Actions](.github/workflows/checks.yml) runs the tests with pgvector
and checks that the Docker image starts. For a local check, run

```sh
python -m unittest discover
node --check veriscope/frontend/workspace.js
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to reproduce a bad citation.
