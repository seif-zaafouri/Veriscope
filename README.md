# Veriscope

Veriscope is a local PDF reader for literature reviews. Search across papers, open a result on the original page, and save quotes with the filename and page number attached.

When two papers report the same metric, you can put the values side by side and check the table headings, units, and captions before citing them.

![A search result on the left and its source page on the right](docs/reader.jpg)

## Get started

[Download the ZIP](https://github.com/seif-zaafouri/Veriscope/archive/refs/heads/main.zip) and extract it, or clone the repository. Use Python 3.12.

**Windows** — Double-click `Start.cmd`. Skip the optional paper download to use your own PDFs.

**macOS and Linux** — Open a terminal in the project folder and run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn veriscope.api.app:app --host 127.0.0.1 --no-access-log
```

Open [Veriscope](http://127.0.0.1:8000) in your browser.

1. Choose **Import PDFs** and select a paper with selectable text or the included [sample PDF](docs/Reading-QM9.pdf).
2. In **Search**, enter a few keywords. Select a result to open its page.
3. Choose **Add to notes**, then **Export** to save your notes as Markdown.

Search works without an AI model or API key. Your notes stay in this browser. Use trusted PDFs and keep the server on localhost. It has no login.

## Go further

- [Compare measurements from two tables](GUIDE.md#inspect-a-pair-of-published-measurements)
- [Ask questions with a local model](GUIDE.md#optional-generation)
- [See how search quality was measured](experiments/README.md)

[Troubleshooting](GUIDE.md#troubleshooting) · [Report a problem](https://github.com/seif-zaafouri/Veriscope/issues/new/choose) · [Contribute](CONTRIBUTING.md)
