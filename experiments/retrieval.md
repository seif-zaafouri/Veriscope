# Finding the page that supports a comparison

Which method brings the annotated table page into the first five **distinct
PDF pages**? The 15-paper corpus includes 14 annotated articles and one
distractor. Each article has one annotated page and three English question
variants (direct, paraphrase, shorthand). This is an exploratory comparison
across all existing splits. The final column separates the four test papers.
The three variants are correlated. Other pages could also be relevant.

## Results

The application uses pypdf (1,861 chunks). Each query has a single gold
page, so hits divided by 42 equal Recall@5. MRR and nDCG are truncated at
five, with a zero for a missing page. Times are median wall milliseconds
after warm-up, including query encoding and ranking. Initial PDF parsing,
vector construction, database I/O and answer generation are excluded.
Two CPU jobs shared a host, so latency differences are approximate.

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

The second run used PDFium (1,877 chunks) on the same PDFs and queries.
pypdf reported decoding limits on some graphics. Changing the text layer
changes chunk boundaries and can change retrieval.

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

`fusion` is the existing 65/35 word and character TF-IDF baseline.
`dense` uses all-MiniLM-L6-v2 with masked mean pooling. SPECTER uses
the CLS vector on individual passages, an experimental use of a paper
encoder. Hybrid combines the corresponding dense ranking and BM25 with
reciprocal rank fusion. Reranking uses the MS MARCO MiniLM cross-encoder
on the first 20 fused candidates. Rank pages after reranking.

## What changed?

Against TF-IDF, MiniLM with fusion and reranking retrieved 10 previously
missed questions and lost two. The paired change was +19.0 percentage
points (95% percentile bootstrap interval +9.5 to +28.6). Resampling used
10,000 draws of 14 papers with replacement and kept each triplet together.
For PDFium the change was +11.9 points (+2.4 to +21.4). With only 14
papers these intervals describe sensitivity to this sample. They say
nothing about the probability that a generated answer is correct.

Reordering the MiniLM hybrid candidates recovered eight questions and
lost three compared with RRF alone in the pypdf run. Its interval for
the gain extends down to zero. Keep reranking optional given its latency.

## Reproduction

Use the environment in the root README with PAPERTRACE_MODELS pointing
to the absolute models folder, PAPERTRACE_VECTOR_URL unset and
OPENBLAS_NUM_THREADS=1. Use an empty papers/ directory for the benchmark.

    python -m experiments.fetch_assets models --specter --pdfs
    python -m experiments.retrieval_bench models/atoms local.csv
    python -m experiments.retrieval_bench models/atoms second.csv --pdfium
    python -m experiments.paired_recall local.csv
    python -m experiments.paired_recall local.csv hybrid rerank

For a quick lexical run append --modes fusion bm25. Encoding all passages
with SPECTER can take tens of minutes on CPU. The CSV rank column uses
zero when the annotated page was absent from the top five.

[Application rankings](retrieval.csv) · [PDFium rankings](retrieval_pdfium.csv)
