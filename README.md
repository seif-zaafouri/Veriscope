# Veriscope

**Can I compare these two numbers?** DimeNet++ reports 6 meV and EGNN
reports 11 meV on QM9 U₀. Ranking them seems straightforward until you
read the table caption. The two models used different data splits.

Veriscope is a local PDF reader built around that problem. Follow a claim
back to its page, inspect the row it came from and check which conditions
the authors actually reported.

[Watch the 21-second demo](docs/PaperTrace.mp4) · [Setup and API guide](GUIDE.md) · [Evaluation](experiments/external/README.md)

## Decisions worth checking

- **Keep a single search as the baseline.** On 40 [atomistic questions](experiments/research.md),
  splitting the query found all required notes in 36 cases, up from 35.
  It recovered two comparisons and lost one.
- **Leave automatic retries off.** On [eight questions](experiments/repair.md),
  four retries spent 4,041 extra content tokens without recovering another verified answer.
- **Start with two worker processes.** For [1,000 synthetic one-page PDFs](experiments/imports.md),
  median throughput rose from 228 to 448 documents/s. Four processes reached 457.
  This measures extraction and lexical indexing only.

## Try one comparison

With Python 3.12, run the following from the repository root in a virtual
environment. Windows users can also run **Lancer.cmd**.

    python -m pip install -r requirements.txt
    python -m experiments.tables.demo
    python -m uvicorn app:app --host 127.0.0.1 --no-access-log

Open [localhost:8000](http://127.0.0.1:8000), choose **Comparaison** and
keep the defaults. DimeNet++ and EGNN report 6 and 11 meV for QM9 U₀.
The reader highlights the
two cells so you can check the comparison yourself. This layout-specific
overlay works for the two demo PDFs.

In **Recherche**, search your own PDFs, expand a passage, then select
**Ajouter aux notes**. Notes and reading position stay in this browser.
Export to Markdown to keep a copy. Search works without model weights.
Optional synthesis supports Ollama, local GGUF and explicitly enabled
remote providers. Keep the service on localhost. It has no user accounts.

## Two ways to check a claim

For a known question, use **Recherche approfondie**. A LangGraph workflow
searches for each part of the question and flags missing sources. This
works without a model.

For an open question, **Vérifier avec Ollama** lets a local model choose
what to search, which tables to read and which statements to verify.
The model can only export IDs from successful checks. Open the cited
page to see whether a supported statement actually answers your question.

[Run the two paths side by side](GUIDE.md#evidence-review) · [Import a larger collection](GUIDE.md#shared-imports)

## What gets checked

- BM25, TF-IDF and optional embedding retrieval return passages with page links.
- LangGraph splits a question into searches and checks evidence coverage.
- The table reader checks units, targets, metrics and experimental conditions.
- Optional English DeBERTa inference checks paraphrases. The [paired replay](experiments/nli/README.md)
  shows where a supported answer can still be incomplete.


## Evaluation

Run the [local comparison](experiments/research.md#does-letting-the-model-pick-tools-change-the-result)
to compare the citations returned by a single search, the graph and an
Ollama model choosing tools. The numbers above concern retrieval before
generation. The tool loop still needs a model run and human grading.

On a separate set of 48 SQuAD articles we calibrated retrieval on 32 and
held out 16. At a target miss rate of 10%, the grouped policy selected
six passages and retrieved the reference paragraph for **75 of 80** test
questions. This measures source retrieval. [Model answers and limitations](experiments/external/README.md)
are reported separately.

## Operations

Use one web process for the local PDF library. The index and its 128-entry lexical search cache
are process-local. An import swaps in a fresh index. Each research request
keeps the same index through its retry. PDF processing runs in the thread
pool with two concurrent uploads allowed. Excess uploads receive HTTP 429.

GET /status reports library readiness. GET /metrics exposes aggregate
HTTP counts, cache counters and review latency. [Optional Langfuse tracing](GUIDE.md#review-traces) records the tool sequence. Protect both routes
alongside the PDFs. The [container guide](GUIDE.md#storage-and-containers)
covers PostgreSQL and optional pgvector.

    python -m unittest discover
    node --check workspace.js

[GitHub Actions](.github/workflows/checks.yml) runs tests against pgvector,
builds the container and checks /status. A manual run or v-prefixed tag
also packages the image as a private workflow artifact for seven days.
There is no automatic deployment to a public server.
