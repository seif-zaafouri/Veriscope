# Contributing to Veriscope

## Report a problem

Check [troubleshooting](docs/README.md#troubleshooting) and [existing issues](https://github.com/seif-zaafouri/Veriscope/issues) first.

[Open a report](https://github.com/seif-zaafouri/Veriscope/issues/new/choose) with a public PDF or the [sample](docs/Reading-QM9.pdf). For a wrong citation, include the question, search mode, expected page and returned page.

Keep private documents, prompts and credentials out of reports.

## Propose a change

1. Follow [local setup](README.md#get-started) and branch from `main`.
2. Keep one change per pull request.
3. Describe the effect on readers and how to reproduce it. List skipped checks.

| Change | Include |
| --- | --- |
| [Interface](veriscope/frontend/) | Desktop and mobile screenshots. |
| [Ranking](veriscope/retrieval/) | Cases gained or lost in `python -m experiments.research_eval`. |
| [Tables](veriscope/tables/) | A near miss, such as matching units but different test sets. |
| Bug fix | A regression test. |

The Docker image ships without `experiments/`. Keep imports pointing from experiments into the package.

## Run checks

```sh
python -m unittest discover
node --check veriscope/frontend/workspace.js
```

Set `QM9_PDFS` to the absolute demo directory for PDF checks. Use a disposable PostgreSQL database with pgvector for `TEST_PG_URL`.

```sh
python -m unittest experiments.agent.check experiments.extraction.check
```

### Browser check

Start the reader with `VERISCOPE_PAPERS` pointing to an empty test directory. With Chrome installed, run in another terminal in the same environment.

```sh
python -m pip install playwright
python tests/reader_browser.py
```

The test leaves the sample PDF in the test directory and screenshots in `preview/`.
