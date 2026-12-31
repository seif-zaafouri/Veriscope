# Veriscope

Search research PDFs, open a result on the original page and check whether two reported numbers belong in the same comparison. The reader runs locally without an API key.

![Veriscope showing a search for QM9 prediction error alongside the original PDF](docs/reader.jpg)

## Why I built it

While reading papers on molecular property prediction, I found two errors in [the same table](https://arxiv.org/pdf/2102.09844#page=8). DimeNet++ scored 6 meV and EGNN scored 11 meV on QM9 U₀. The caption explains why the smaller error alone cannot settle the comparison. The authors used different data splits.

I wanted to keep that caveat attached to the numbers when I took notes. Veriscope lets me return to the page, inspect the rows and export the evidence with my notes.

## Try it locally

From a checkout with a Python 3.12 virtual environment activated, run

```sh
python -m pip install -r requirements.txt
python -m uvicorn veriscope.api.app:app --host 127.0.0.1 --no-access-log
```

Open [localhost:8000](http://127.0.0.1:8000), import [the sample PDF](docs/Reading-QM9.pdf) and search for **QM9 prediction error**. Select **Add to notes**, then **Export** to save a Markdown file. On Windows, [Start.cmd](Start.cmd) handles setup.

Use trusted text PDFs. The reader has no authentication. Notes stay in the browser, and remote generation requires explicit configuration.

### Reproduce the comparison

Stop the server, run `python -m experiments.tables.demo` to download the two original papers and restart it. Open **Compare** and keep the defaults. Switch from **Matching splits** to **Reported scores** to see how the conclusion changes.

The highlighted comparison uses two specific PDF revisions. For other papers, use **Search → Tables** to inspect the source rows and select measurements yourself.

## Design and results

The [FastAPI reader](veriscope/api/app.py) builds an in-memory passage index. [BM25 and TF-IDF](veriscope/retrieval/) work offline. A [LangGraph workflow](veriscope/agents/research.py) can split a question into searches and check which parts have evidence. The [Ollama tool loop](veriscope/agents/reviewer.py) is experimental and can stop before exporting a report.

| Question | Observation |
| --- | --- |
| [How many passages should I read?](experiments/external/README.md) | With a cutoff calibrated on 32 SQuAD articles, BM25 found the reference paragraph in the top six for 75 of 80 held-out questions. This measures retrieval coverage. |
| [Does splitting questions help?](experiments/research.md) | BM25 retrieved every required note on 35 of 40 development questions. Splitting recovered two cases and lost one. |
| [Should the model retry?](experiments/repair.md) | Four retries across eight questions used 4,041 additional content tokens without recovering a verified answer. Retries default to off. |

For larger imports, an optional [Celery worker](veriscope/ingestion/) reads jobs from Redis and writes passages to PostgreSQL. Its index is separate from the reader. On [1,000 synthetic one-page PDFs](experiments/imports.md), two processes indexed 448 documents/s versus 228 with one. Longer papers were outside this benchmark.

[Setup and API guide](GUIDE.md) · [Experiments](experiments/README.md) · [Contributing](CONTRIBUTING.md)
