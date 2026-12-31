# Veriscope user guide

[First search](README.md#get-started) · [Tables](#inspect-a-pair-of-published-measurements) · [Questions](#cited-conversations) · [Troubleshooting](#troubleshooting) · [Experiments](experiments/README.md)

## Windows setup

Use `Start.cmd` or run these commands from the project folder in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn veriscope.api.app:app --host 127.0.0.1
```

## Your library

Open http://127.0.0.1:8000. Use trusted PDFs in papers/ or set
`VERISCOPE_PAPERS` before startup. Import trusted text PDFs in Library (24 MiB, 300 pages per file).
Imports refresh the index automatically in the single-worker Python server.
Restart after changing files outside the app. The Compose mount is read-only,
so add files from the host and restart the web service in that setup.
Notes are shared across papers in browser local storage. Export to Markdown
before clearing site data. Blue overlays apply to the verified DimeNet++ vs
EGNN comparison only.
Keep the server on localhost. It serves the PDFs without authentication.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| The browser cannot connect | Keep the terminal running. Wait for the server to start, then open [the reader](http://127.0.0.1:8000). |
| A paper is missing | Import it in **Library**. If you copied it into `papers/` by hand, restart the server. |
| Search finds no text | Try selecting a sentence in the PDF. Image-only scans need text recognition before import. |
| **Ask** fails | Check that [your local model](#optional-generation) is running. **Search** works independently. |
| **Compare** is disabled | This tab is a guided example. To inspect your own papers, use [Search → Tables](#inspect-a-pair-of-published-measurements). |

## Optional comparison demo

Stop the server. From the project folder with your virtual environment active,
run `python -m experiments.tables.demo`, then restart the reader. This downloads
two public papers and checks their file hashes. On Windows you can also accept
the download offered by `Start.cmd`.

1. In Search → Tables select 2102.09844.pdf and search for "QM9 DimeNet++ EGNN MAE".
   Open the page link to inspect table 3. The parser uses text order and
   numeric blocks. Check column alignment in the original.
2. In **Compare**, keep DimeNet++ and EGNN, U₀ and two tables. The reader
   finds 11 and 6 meV and flags different splits. Try a one-table budget
   to see when evidence is missing. Switch from **Matching splits** to **Reported scores** to rank the numbers alone.
3. Passages searches across files. Optional synthesis is separate from
   the comparison verdict. Search and comparison work with no model.

## Storage and containers

Use the `VERISCOPE_` prefix for new settings. The reader accepts older
`PAPERTRACE_` names when the corresponding setting is absent. Database
table names and browser storage keys are unchanged to preserve notes
and saved measurements.

Measurements are upserted by SQLAlchemy into ~/.papertrace-evidence.sqlite
by default. Set VERISCOPE_DATABASE_URL to a PostgreSQL SQLAlchemy URL to
switch databases. The web graph is per-request. For checkpointed sessions
use the [agent CLI](experiments/agent/README.md).

Alternatively, prepare papers/ on the host, set POSTGRES_PASSWORD in your
shell, then run docker compose up --build. Compose runs a CPU web service
on localhost:8000 with a read-only papers mount and a PostgreSQL 16 named
volume. The default image has no model server. Use the Python setup above
for local generation.

## Hybrid retrieval

BM25 works immediately. Neural ranking is opt-in. In an activated Python 3.12
environment on an AVX2 CPU, run these PowerShell commands from the project root.

    python -m pip install -r requirements.txt
    python -m experiments.fetch_assets models --specter
    $env:VERISCOPE_MODELS = (Resolve-Path models).Path
    python -m uvicorn veriscope.api.app:app --host 127.0.0.1

Alternatively, launch Start.cmd after downloading the weights. The model
files are pinned by SHA-256 and excluded from Git. Omit --specter for the
smaller MiniLM bundle. No keys or hosted inference are involved. Use
Search → Passages → Ranking to switch methods. The choice also
applies to local generation. The QM9 graph has its own table routing.

The first neural query builds the selected index and can be slow on CPU.
Later queries reuse vectors until a PDF import or restart. RRF combines
the top 50 BM25 and dense chunks with offset 60. Optional MS MARCO
cross-encoding reorders the first 20 before collapsing repeated pages.
Ranks are relative. Neural search can return weak matches for an unrelated
query. A high rank is not a calibrated confidence score.

### Optional pgvector

With the weights in ./models and POSTGRES_PASSWORD configured, run

    docker compose -f compose.yaml -f compose.vector.yaml up --build

For an existing PostgreSQL installation, install the vector extension
and set VERISCOPE_VECTOR_URL to a postgresql+psycopg SQLAlchemy URL.
The first query creates the extension if needed and stores normalized
embeddings by encoder and ordered corpus digest. SQL performs exact cosine
search. The table contains vectors and indices, no raw text. Older corpus
snapshots persist until explicitly deleted. Keep this database private.
The benchmark below uses in-memory NumPy search.

See [page retrieval results](experiments/retrieval.md) for the protocol,
raw rankings and limitations.

## Retrieval

The server builds an in-memory index at startup. Each page is split into 160-word windows with 35 words of overlap. Identical excerpts are collapsed to their first occurrence. Each result is the highest-scoring passage for a PDF page. PDF page numbers start at 1 and may differ from printed numbers. Scans require separate OCR. Check source layout for tables and multi-column text.

Compare word unigrams/bigrams and within-word character 3–5 grams. Fusion combines TF-IDF cosine similarities with heuristic weights 0.65 and 0.35. Scores below 0.035 are discarded. This is lexical search, with no cross-language or semantic matching guarantee.

## Optional generation

With [Ollama](https://ollama.com/) running locally on port 11434, download the default model once.

```sh
ollama pull qwen2.5:3b
```

Open **Search → Passages**, select **Ollama local** under **Answer model**,
enter a question and choose **Ask**. To use a different installed model,
set `VERISCOPE_MODEL` before starting the reader.

Veriscope sends the question and up to five excerpts to Ollama on your
computer. Open the numbered citations to check whether each passage
supports the answer. The reader checks that the reference numbers exist.
[Remote models](#optional-remote-generation) require separate configuration.

## Evaluation

With the virtual environment activated, run python -m unittest and python -m experiments.benchmark. The six toy examples test behavior only. For real evaluation create gold.json containing rows like [["Which estimator controls image risk?", "paper.pdf", 7]] and run python -m experiments.benchmark gold.json. Each row names one relevant PDF page. Hit@1 counts first-place matches as a fraction of queries. MRR@3 averages reciprocal rank with zero beyond three. Tune on separate queries.

## Optional GGUF backend

Install llama-cpp-python==0.3.16 separately (a C++ toolchain may be
needed). Set VERISCOPE_GGUF to a local ChatML-compatible GGUF file before
launching. The workspace selects GGUF when configured. Otherwise it offers
Ollama. The older /answer route still supports constrained excerpt selection.

## Inspect a pair of published measurements

In **Search → Tables**, select a paper. Enter a few search terms
or a PDF page number to bypass ranking. In a supported table, choose
the target and conditions. Click **Select** on a model, then choose
a second value in that table or another paper. Selecting a third replaces
the oldest selection. Open each page or inspect the extracted header,
row and caption. Export from the Tables tab to include the selection.

For example, with SphereNet (2102.05013.pdf, page 8) and PaiNN
(2102.03150.pdf, page 7), select QM9 U0 MAE. The reported values are
6.26 and 5.85 meV. The app flags the unverified cross-paper protocol.

GET /tables returns up to three ranked tables or up to twelve on a
specified page. Each has a measurements array (up to 250 entries).
POST /measurements/compare accepts left and right references containing
file, page, table and id. The server looks up both cells again instead
of accepting numeric values from the browser. Same-table values are
labelled as reported. Missing metadata or different papers prevent a
claim of equivalent conditions. Differing units are not auto-converted.

These readers support selected text layouts, including Model Target Unit
MAE RMSE and Target Unit followed by model names. Scans, equations,
multirow headers and grouped uncertainty estimates often require manual
review. The original QM9 LangGraph audit is still separate.

[Cell extraction evaluation](experiments/extraction/cells.md)

## Multi-step research

Choose **Search → Passages → Multi-step search**. Enter a complete
question, for instance "What does EGNN stand for?" with the QM9 demo PDFs.
**Explore** runs locally without a model or key. **Ask**
adds at most one synthesis step after the evidence checks. Open
**Show steps** to inspect the actual query strings, retrieval methods,
missing subjects and links between subjects and returned passages.

The LangGraph planner uses deterministic English and French patterns.
It splits up to three named subjects or clauses. Write longer investigations
as separate questions. The graph searches the original question, focuses on
each subject, then retries missing evidence with BM25 and sometimes a shared
acronym. It inspects up to eight pages per query and uses at most five queries.
The selected method applies to initial searches. The planner uses the current
question only. Prior accepted turns can still inform the final synthesis.

Common bibliography patterns are filtered. Narrow rules flag explicit
different data partitions and nearly identical English sentences with
opposite polarity. A missing subject or detected conflict blocks generation.
A draft must cite a selected passage for each subject. A single passage can
cover multiple subjects. These checks only establish lexical coverage.
They can miss contradictions or accept irrelevant evidence. Review the PDF.

POST /research accepts the /chat JSON body. Set provider to ollama for
keyless exploration. Query parameters are mode (default bm25), budget
(1–5), and synthesize (default false). The NDJSON response starts with
an audit event after retrieval finishes. Without generation it ends with
extracts or abstain. API calls to remote models still require allow_external.
The original search, chat and QM9 comparison remain available.

[Development benchmark and failure cases](experiments/research.md)

## Verify a claim

Go to Search → Tables, choose a PDF and open a result. Expand
**Check a claim** under the extracted values. Edit the example
and press **Check table**. The server reopens the selected
page. This works without a model, API key or remote inference.

With PaiNN (2102.03150.pdf, PDF page 7, Table II), try these statements.

- PaiNN reports 5.85 meV on QM9 U0
- PaiNN rapporte une MAE de 4,12 meV sur QM9 U₀
- PaiNN generalizes better than EGNN

The first matches a cell. The second conflicts with that cell. The last
does not follow from an error metric. A verdict is relative to the cited
source, not a guarantee of scientific validity.

Try **PaiNN reports 5.9 meV on QM9 U0**. The published 5.85 could round to
5.9. Veriscope keeps the evidence visible and abstains. Expand the result
for experimental frequencies from [the calibration study](experiments/risk/claims.md).

Both streaming endpoints now return a claims array in the final done event.
The verifier inspects the cited PDF pages locally. It splits sentences and
some coordinated measurement clauses, then checks explicit values against
the parsed rows. For prose it checks literal reproduction and a narrow
English negation pattern. A paraphrase often yields insufficient evidence.
Only fully supported turns enter subsequent prompts through the UI.
Disputed and unverified drafts remain visible with labels for inspection.

POST /verify takes a JSON object with file, page, table (string) and
text (one statement without citation markers). The response contains
status, reason, refs and evidence. The selected table scopes quantitative
checks. Literal prose is checked against the page. Server-side file and
page validation also apply here. See [the contrastive test](experiments/claims.md).

## Cited conversations

In Search → Passages, choose a ranking method and model. Search
only retrieves passages. Ask streams a draft and opens the
first source in the reader. Select a numbered citation to inspect its page.
An answer needs at least one valid reference and no malformed brackets.
This check cannot establish factual support. Rejected text is replaced by
an explanation and a separately labelled retrieval result.

The tab keeps prior turns in memory. Effacer clears the conversation.
Export includes visible conversation text when searching. Each request
uses the latest question and the previous accepted question for retrieval.
The model receives up to three shortened exchanges, with old citation
numbers stripped, and up to five passages (three for GGUF, 850 characters
per passage). Document names are not added to the prompt. Content itself
can contain sensitive information. Keep the server on localhost.

### Optional remote generation

Set a matching pair of server environment variables before starting the
Python server. You supply the model ID. No paid provider is selected by
default. The UI asks before each external generation, including follow-ups
that may include text from previous local turns. Only use documents you
can share. Never commit API keys or put them in frontend code.

| Provider | Secret | Model |
|---|---|---|
| OpenAI | OPENAI_API_KEY | VERISCOPE_OPENAI_MODEL |
| Mistral | MISTRAL_API_KEY | VERISCOPE_MISTRAL_MODEL |
| Claude | ANTHROPIC_API_KEY | VERISCOPE_ANTHROPIC_MODEL |

Choose a text model supporting streaming chat, or Messages for Claude.
Only the server reads the API key. GET /providers
exposes available names and model IDs only. The standalone Docker setup
does not forward these secrets. The optional rates below are USD per
million input and output tokens for the selected model.

    VERISCOPE_OPENAI_INPUT_USD_PER_M
    VERISCOPE_OPENAI_OUTPUT_USD_PER_M

Replace OPENAI with MISTRAL or ANTHROPIC for the other adapters. Each
completed request with usage and rates displays a simple estimate. It
excludes cache pricing, volume discounts and fees. If either is missing,
the price is unavailable. Canceling a stream does not guarantee a billing
stop. A 429 or 503 may be retried once before the first token, with up to
five seconds of backoff. Partial answers are never retried.

POST /chat?mode=bm25 accepts JSON with question, provider, history (up to
three question/answer objects) and allow_external (required true for cloud).
The response is newline-delimited JSON. Expect sources, draft deltas, usage
when available, then done with citations, abstain or error. Treat draft text
as provisional. The app does not store conversations in a server database.

Run python -m experiments.chat_eval with VERISCOPE_GGUF configured to
check citation behavior on the first 12 atomistic questions. This uses
short annotated notes, not PDF page numbers. See [results](experiments/chat_eval.md).

## Reproduce checks

    python -m unittest discover
    python -m unittest experiments.agent.check experiments.extraction.check

Set QM9_PDFS to the absolute papers directory for PDF integration tests.
See [experiments](experiments/README.md) for offline retrieval, calibration
and ranking tests. Neural search is still experimental. The web application
uses lexical and structural retrieval.

### End-to-end check

[Eight questions on five PDFs](experiments/end_to_end/README.md) compare
the chat and LangGraph paths with the same Qwen model. Replaying the
strict verifier exposed two false rejections. The run includes discarded
drafts, page IDs, latency and a review of every answer.

### Optional English paraphrase verification

    python -m experiments.nli.fetch ../models/nli
    VERISCOPE_NLI=../models/nli python -m uvicorn veriscope.api.app:app

The server checks cited text locally with a quantized DeBERTa model when
literal matching is inconclusive. The default installation keeps the
literal reader. The numeric reader retains priority in either mode.
See [the paired replay and its limits](experiments/nli/README.md).

### Retry a local research answer

Choose a local model, enable **Multi-step search** and check
**Verify and retry once** before asking a question. The server
holds the draft until every claim passes verification and citations cover
the search tasks. The optional English NLI reader improves paraphrase
handling. Without it, many paraphrases will be withheld.

The API equivalent is POST /research?synthesize=true&correct=true.
The default path is unchanged. Correction accepts GGUF and Ollama only.
It permits two generations in total and uses the original search budget
(default five searches, including the retry). An initial evidence block
or a provider error stops the run. A retry event gives the reason and
query. The final sources and citations share one numbering scheme.
The usage event includes both attempts and totals where available.

See [the paired Qwen run](experiments/repair.md) for costs and failures.

## Evidence review

Start the local reader, install a tool-capable Ollama model and set
VERISCOPE_MODEL to its installed name before launching Uvicorn.
The default is qwen2.5:3b. Try the two demo PDFs with the same question
on both routes. Run these examples in a POSIX shell.

    curl -s http://127.0.0.1:8000/research -H 'Content-Type: application/json' \
      -d '{"provider":"ollama","question":"Which splits did EGNN and DimeNet++ use on QM9?"}'
    curl -s http://127.0.0.1:8000/review -H 'Content-Type: application/json' \
      -d '{"question":"Which splits did EGNN and DimeNet++ use on QM9?"}'

The first request returns a search audit without generating text. The
second asks the model to choose one tool per turn. A search assigns
source IDs. Reading a table assigns cell IDs. A successful verification
assigns a check ID. Only the last kind can appear in an exported report.
These IDs expire at the end of the request.

Read the returned steps before interpreting an abstention. The model may
have found insufficient evidence, produced a free-text answer, attempted
parallel calls or exhausted its eight turns. The reader discards free text.
A supported claim can still be irrelevant or incomplete.
Run the scripted examples with `python -m unittest tests.test_reviewer`.
They exercise the protocol with fixed model responses.

## Shared imports

The reader needs original PDF files for page previews. The separate batch
API keeps extracted text in PostgreSQL so workers can add documents
without rereading older PDFs. Use this API for a growing collection.
It does not add files to the browser library.

Set POSTGRES_PASSWORD in a local .env file. Use a new Compose project
so the experiment starts with an empty pgvector database.

    docker compose -p veriscope -f compose.yaml -f compose.imports.yaml up --build --scale worker=2

Submit a PDF from another terminal. Replace DIGEST with the digest in
the HTTP 202 response.

    curl -s 'http://127.0.0.1:8000/imports?file=paper.pdf' \
      -H 'Content-Type: application/pdf' --data-binary @paper.pdf
    curl -s http://127.0.0.1:8000/imports/DIGEST
    curl -s 'http://127.0.0.1:8000/imports/search?q=QM9'
    curl -s 'http://127.0.0.1:8000/review?corpus=imports' \
      -H 'Content-Type: application/json' -d '{"question":"What does the paper report on QM9?"}'

The last command needs Ollama reachable from the web container at
host.docker.internal on port 11434. A host service listening only on
loopback may be unreachable from Docker. For a native web process use
the default loopback address. The operator can set VERISCOPE_REVIEW_URL
to a trusted local Ollama chat endpoint.

PostgreSQL temporarily holds the upload. Redis carries only its digest.
The worker locks one document and writes its passages in one transaction.
Two deliveries can reach two workers, but only one can commit the import.
A completed import drops the uploaded bytes. The same content retains its
first filename. Reusing that name for different content returns HTTP 409.

| State | What to do |
| --- | --- |
| queued | Waiting or processing. If a broker outage interrupted delivery, submit the same bytes again. |
| ready | Search the extracted text. |
| invalid | Check encryption, page count and text extraction. OCR scanned pages before resubmitting. |
| failed | Fix the worker or model configuration and resubmit. Failed uploads retain their bytes. |

Transient database errors get up to three retries with exponential backoff.
The database write and queue publish are separate, so resubmission is also
the recovery path after a crash between them. Keep the stack on localhost.

Default search uses a PostgreSQL full-text index. To test exact cosine
search, put the MiniLM weights under models/sentence-transformers as
described above and set IMPORT_MODELS=/models **before** importing.
Add &dense=true to the search URL. Earlier text-only rows have no vectors.
Use a separate database when changing encoders. The batch review tool
uses lexical retrieval. Its scores are not covered by the BM25 experiment.

## Review traces

Check `GET /metrics` under `reviews`. Counts are per web process. The
nearest-rank p95 covers the last 256 completed attempts including errors.
Token totals use Ollama's prompt and generation counts when available.
Reported and abstained count outcomes, not answer accuracy.

For optional tracing, install `python -m pip install -r requirements-tracing.txt`
in the native web environment. Configure LANGFUSE_BASE_URL,
LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY, then set VERISCOPE_TRACE=langfuse
and restart the web process. Choose a local Langfuse instance to keep
telemetry on your machine. Each review creates one trace with model and
tool spans. The application records timing, tool names, token counts and
outcomes. It omits the question, page contents, arguments and error text.

Run `python -m unittest tests.test_telemetry` to inspect this contract with an
in-memory exporter. Tests in test_catalog require TEST_PG_URL pointing
to a disposable PostgreSQL database with pgvector.
