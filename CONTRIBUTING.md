# Reproducing a bad citation

A useful bug report starts with a question, the page you expected and
the page Veriscope cited. Include the search mode and model tag if you
used one. A small public example or a synthetic table is enough. Keep
private PDFs, prompts and credentials out of issues and pull requests.

For a ranking change, run `python -m experiments.research_eval` and list
the cases that gained or lost a required note. Leave the original case
numbers intact. For a table reader change, include one near miss, such as
two columns with matching units but different test partitions.

Run `python -m unittest discover` and `node --check veriscope/frontend/workspace.js` before
opening a pull request. Mention any skipped model or database tests.
The [setup guide](GUIDE.md) covers the optional services.

## Working on the reader

The [browser files](veriscope/frontend/) are served directly by FastAPI.
Keep page ranking in [retrieval](veriscope/retrieval/) and route handlers
in [api](veriscope/api/). The Docker image ships without the experiment
runners. Keep imports pointing from experiments into the package.

To reproduce the browser check, start a fresh reader with an empty
`VERISCOPE_PAPERS` directory. In another terminal with the same Python
environment and Google Chrome installed, run

```sh
python -m pip install playwright
python tests/reader_browser.py
```

The check imports the example from `docs/`, searches it at desktop and
mobile widths and saves screenshots in `preview/`. It leaves the sample in
the test library.
