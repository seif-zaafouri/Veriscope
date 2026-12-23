# Does a second ranking pass help?

Run from the repository root with Python 3.12 and a CPU supporting AVX2.
Choose a directory outside the checkout for assets. Replace ../assets if needed.

    python -m pip install -r experiments/requirements-semantic.txt
    python -m experiments.fetch_assets ../assets --pdfs
    python -m experiments.semantic_eval ../assets
    python -m experiments.semantic_eval ../assets --pdfs ../assets/atoms
    python -m unittest discover

Omit --pdfs when downloading to run only the passage experiment.
The downloader checks SHA-256 against assets.txt. If arXiv replaces a PDF,
retrieve the matching version before comparing runs. No inference API is used.

## What is measured

Both runs use the same 40 answerable development questions. Missing-evidence
controls are excluded because full papers can reveal the withheld answer.

- Notes: all annotated passages must appear among the first k passages.
- PDFs: rank chunks first, then keep the first occurrence of each paper.
  All designated source papers must appear among the first k distinct papers.
  A hit may be a reference or unrelated paragraph. This does not test support
  for an answer. The reranker can return fewer than k papers if its ten
  candidates contain repeated papers.

The PDF run uses PDFium text extraction and the app's 160-word windows with 35 words
of overlap. Encoder inputs truncate at 256 wordpieces and pairs at 512.
The sentence-transformers/all-MiniLM-L6-v2 encoder produces 384-dimensional
unit vectors with masked mean pooling and exact cosine search. RRF adds
1/(60 + rank) from BM25 and dense rankings, taking up to 50 chunks from each.
The cross-encoder/ms-marco-MiniLM-L-6-v2 scores the ten highest RRF candidates.
Both use quantized ONNX weights from the upstream repositories.

Latency in milliseconds covers warm ranking, including query embedding when
applicable. RRF and reranking include previous stages. Indexing, model loading,
source deduplication and generation are excluded. One warmup, 40 queries,
two ONNX threads, OPENBLAS_NUM_THREADS=1. Tail estimates are noisy.

## Annotated passages

| Method | @3 | @5 | p50 | p95 |
| --- | ---: | ---: | ---: | ---: |
| Character TF-IDF | 38 | 40 | 1.11 | 1.98 |
| BM25 | 35 | 38 | 0.05 | 0.09 |
| Dense | 38 | 40 | 4.85 | 7.48 |
| RRF | 40 | 40 | 4.97 | 7.63 |
| RRF + cross-encoder | 38 | 38 | 81.80 | 104.19 |

Reranking loses evidence for questions 35 and 39. Both require two papers.
The development set reuses model names and facts across questions. None of
these results estimate performance on an unseen scientific domain.

## Source papers from 1,877 PDF chunks

| Method | @3 | @5 | p50 | p95 |
| --- | ---: | ---: | ---: | ---: |
| Character TF-IDF | 34 | 38 | 10.27 | 11.34 |
| BM25 | 34 | 39 | 2.50 | 4.51 |
| Dense | 32 | 37 | 4.36 | 7.30 |
| RRF | 34 | 38 | 7.11 | 11.53 |
| RRF + cross-encoder | 31 | 32 | 611.78 | 845.47 |

The PDF run used PDFium after pypdf reported decoding limits on graphics.
Both recorded runs used a network-disabled process. CPU contention and the
small sample limit the precision of timings.

BM25 is a useful default for finding papers here. RRF missed questions
5, 33, 34, 36, 38 and 39 at three papers. Eight of the nine reranker misses
were two-paper questions. The last row combines candidate truncation and
reranking. Test a per-paper candidate cap and a truncation-only control
before attributing the drop to the cross-encoder. Annotate supporting pages
before optimizing for answer quality.
