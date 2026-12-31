# Finding the right PDF page

**Reranking found the target page on 28/42 queries**, up from 23 for hybrid search. Median CPU time rose from 8.5 ms to about 1.9 seconds.

## Application results

Each question has one reference page. A hit means that page appeared among the first five distinct results.

| Ranking | Hits / 42 | MRR@5 | nDCG@5 | ms | Test hits / 12 |
|---|---:|---:|---:|---:|---:|
| fusion | 20 | 0.261 | 0.314 | 13.4 | 4 |
| bm25 | 22 | 0.315 | 0.366 | 2.9 | 4 |
| dense | 17 | 0.197 | 0.248 | 4.7 | 1 |
| hybrid | 23 | 0.402 | 0.438 | 8.5 | 5 |
| rerank | 28 | 0.433 | 0.491 | 1886.1 | 7 |
| specter | 10 | 0.144 | 0.168 | 23.2 | 3 |
| specter_hybrid | 21 | 0.297 | 0.346 | 28.1 | 7 |
| specter_rerank | 28 | 0.44 | 0.496 | 1815.3 | 8 |

[Raw rankings](retrieval.csv) · pypdf · 1,861 chunks

<details>
<summary>Repeat with PDFium on the same papers</summary>

| Ranking | Hits / 42 | MRR@5 | nDCG@5 | ms | Test hits / 12 |
|---|---:|---:|---:|---:|---:|
| fusion | 20 | 0.253 | 0.309 | 14.6 | 3 |
| bm25 | 21 | 0.308 | 0.356 | 2.7 | 4 |
| dense | 15 | 0.181 | 0.225 | 4.7 | 1 |
| hybrid | 24 | 0.363 | 0.415 | 8.7 | 4 |
| rerank | 25 | 0.426 | 0.468 | 1955.5 | 5 |
| specter | 11 | 0.167 | 0.191 | 23.7 | 4 |
| specter_hybrid | 22 | 0.315 | 0.365 | 27.9 | 6 |
| specter_rerank | 25 | 0.42 | 0.464 | 1817.5 | 5 |

[Raw rankings](retrieval_pdfium.csv) · PDFium · 1,877 chunks

Changing text extraction reduced reranked hits from 28 to 25.

</details>

## How to read the scores

- **Sample.** Fourteen annotated papers, three related prompts per paper and one distractor. The test column covers four papers.
- **Ranking.** MRR and nDCG stop at five. Missing pages score zero. The CSV also marks misses with rank zero.
- **Timing.** Warm median milliseconds include query encoding and ranking. Two CPU jobs shared the host.

<details>
<summary>Methods and uncertainty</summary>

Fusion combines word and character TF-IDF. Dense search uses MiniLM. SPECTER uses the CLS vector of each passage.

Hybrid search combines dense and BM25 ranks. The cross-encoder rescores the first 20 candidates before grouping by page.

Compared with TF-IDF, reranked MiniLM gained ten queries and lost two. A paired bootstrap resampled 14 papers 10,000 times, keeping each triplet together.

| Parser | Gain in percentage points | 95% bootstrap interval |
| --- | ---: | ---: |
| pypdf | 19.0 | 9.5 to 28.6 |
| PDFium | 11.9 | 2.4 to 21.4 |

Against hybrid search alone, the interval includes zero. These estimates describe this sample only.

</details>

## Reproduce

Set `VERISCOPE_MODELS` to the absolute models directory and `OPENBLAS_NUM_THREADS=1`. Unset `VERISCOPE_VECTOR_URL`. Use an empty `papers/` directory.

```sh
python -m experiments.fetch_assets models --specter --pdfs
python -m experiments.retrieval_bench models/atoms local.csv
python -m experiments.retrieval_bench models/atoms second.csv --pdfium
python -m experiments.paired_recall local.csv
python -m experiments.paired_recall local.csv hybrid rerank
```

Append `--modes fusion bm25` to the benchmark commands for a quick lexical run.
