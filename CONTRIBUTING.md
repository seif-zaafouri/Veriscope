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
