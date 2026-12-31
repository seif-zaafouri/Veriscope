# Search on notes and full PDFs

Combining keyword and vector search found all required notes for **40/40 questions**. With full PDFs it found the required papers in **34/40** at the same depth.

## Notes

All required passage IDs must appear in the first three or five results.

| Method | @3 | @5 | p50 | p95 |
| --- | ---: | ---: | ---: | ---: |
| Character TF-IDF | 38 | 40 | 1.11 | 1.98 |
| BM25 | 35 | 38 | 0.05 | 0.09 |
| Dense | 38 | 40 | 4.85 | 7.48 |
| RRF | 40 | 40 | 4.97 | 7.63 |
| RRF + cross-encoder | 38 | 38 | 81.80 | 104.19 |

## Full papers

Rank 1,877 chunks, then keep each paper once. A matching paper can contain many unrelated pages.

| Method | @3 | @5 | p50 | p95 |
| --- | ---: | ---: | ---: | ---: |
| Character TF-IDF | 34 | 38 | 10.27 | 11.34 |
| BM25 | 34 | 39 | 2.50 | 4.51 |
| Dense | 32 | 37 | 4.36 | 7.30 |
| RRF | 34 | 38 | 7.11 | 11.53 |
| RRF + cross-encoder | 31 | 32 | 611.78 | 845.47 |

The cross-encoder reduced top-three coverage to 31/40 on PDFs. Questions 35 and 39 also lost evidence on notes. Both require two sources.

[Why the second source disappears](diversity.md)

## Asset setup

Use an AVX2 CPU. Keep downloads outside the checkout. Omit `--pdfs` from the download for a notes-only run and skip the PDF command.

```sh
python -m pip install -r experiments/requirements-semantic.txt
python -m experiments.fetch_assets ../assets --pdfs
python -m experiments.semantic_eval ../assets
python -m experiments.semantic_eval ../assets --pdfs ../assets/atoms
python -m unittest discover
```

The downloader verifies [file hashes](assets.txt). Use the pinned revisions when comparing runs.

<details>
<summary>Model and timing settings</summary>

- PDFium extraction with 160-word windows and 35 words of overlap.
- MiniLM-L6-v2 uses 384-dimensional unit vectors and exact cosine similarity. Inputs stop at 256 wordpieces, pairs at 512.
- RRF sums `1 / (60 + rank)` over up to 50 matches per method. The MS MARCO MiniLM cross-encoder scores the first ten.
- p50 and p95 are warm CPU milliseconds over 40 questions. One warmup, two ONNX threads, `OPENBLAS_NUM_THREADS=1`.
- Timings include query embedding and earlier ranking stages. They exclude loading, indexing, grouping sources and generation.

</details>
