# PaperTrace

Local PDF search for research papers. The interface shows page numbers, excerpts and retrieval scores. No account or API key required.

## Windows PowerShell · Python 3.12

Put trusted PDFs in papers/ then run from this directory.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1

Open http://127.0.0.1:8000 and search in the language of your papers. Restart after changing PDFs. Use only on localhost. API schema at /openapi.json.

## Retrieval

The server builds an in-memory index at startup. Each page is split into 160-word windows with 35 words of overlap. Identical excerpts are collapsed to their first occurrence. Each result is the highest-scoring passage for a PDF page. PDF page numbers start at 1 and may differ from printed numbers. Scans require separate OCR. Check source layout for tables and multi-column text.

Compare word unigrams/bigrams and within-word character 3–5 grams. Fusion combines TF-IDF cosine similarities with heuristic weights 0.65 and 0.35. Scores below 0.035 are discarded. This is lexical search, with no cross-language or semantic matching guarantee.

## Optional generation

Run a local Ollama instance on port 11434 with qwen2.5:3b installed, or set PAPERTRACE_MODEL to another installed local model before startup. Synthesis uses fusion and sends the query and up to five excerpts to that local endpoint. The app checks citation numbers for validity. Check factual support yourself. Model output may be incorrect. No Ollama is needed for search.

## Evaluation

With the virtual environment activated, run python -m unittest and python benchmark.py. The six toy examples test behavior only. For real evaluation create gold.json containing rows like [["Which estimator controls image risk?", "paper.pdf", 7]] and run python benchmark.py gold.json. Each row names one relevant PDF page. Hit@1 counts first-place matches as a fraction of queries. MRR@3 averages reciprocal rank with zero beyond three. Tune on separate queries.
