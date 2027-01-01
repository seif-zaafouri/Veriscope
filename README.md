# Veriscope

Search across research PDFs and read each result on the original page.
Save quotes with page numbers, [compare table entries](docs/README.md#compare-tables), and export your notes.

[Try the demo](https://seif-zaafouri.github.io/Veriscope/) with two sample PDFs. Install locally to import your own papers or use Ollama.

![Search results beside the original PDF page](docs/reader.jpg)

## Get started

Install Python 3.12 and [download the project](https://github.com/seif-zaafouri/Veriscope/archive/refs/heads/main.zip). Extract the ZIP.

**Windows** — Double-click `Start.cmd`. You can skip the optional demo download.

**macOS and Linux** — Run these commands in the project folder.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn veriscope.api.app:app --host 127.0.0.1 --no-access-log
```

## Find your first quote

1. Open [Veriscope](http://127.0.0.1:8000) and choose **Import PDFs**.
2. Pick a text PDF or the [sample](docs/Reading-QM9.pdf).
3. In **Search**, enter a few keywords and open a result.
4. Choose **Add to notes**. Use **Export** to save a Markdown copy.

Search works without an API key. You can also [ask a local model](docs/README.md#ask-a-question) about a passage.

Notes stay in this browser. Use trusted PDFs and keep the server on localhost. It has no login.

[User guide](docs/README.md) · [Benchmarks](experiments/README.md) · [Troubleshooting](docs/README.md#troubleshooting) · [Contributing](CONTRIBUTING.md)
