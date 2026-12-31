# Veriscope

Search across research PDFs and read each result on the original page.
Save quotes with page numbers, compare table entries, and export your notes.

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

Search needs no model or API key. Notes stay in this browser.

Use trusted PDFs and keep the server on localhost. It has no login.

[Compare tables](GUIDE.md#compare-tables) · [Ask a question](GUIDE.md#ask-a-question) · [Benchmarks](experiments/README.md)

[Troubleshooting](GUIDE.md#troubleshooting) · [Report a problem](https://github.com/seif-zaafouri/Veriscope/issues/new/choose) · [Contribute](CONTRIBUTING.md)
