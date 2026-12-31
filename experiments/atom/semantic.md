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

[Why the second source disappears](#finding-both-papers)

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

## Finding both papers

Searching each named model separately found both papers in **9/10 comparisons**, up from 5/10 with rank fusion alone.

<details>
<summary>Compare candidate selection methods</summary>

| Ranking | Single @3 /30 | Pair @3 /10 | All @5 /40 | All in pool /40 | Median ms |
|---|---:|---:|---:|---:|---:|
| BM25 |28|6|39|40|1.91|
| RRF |29|5|38|40|7.79|
| top10 |28|2|32|32|7.79|
| plain+CE |29|2|32|32|655.72|
| cap |29|5|38|40|7.82|
| cap+CE |29|6|39|40|669.26|
| MMR |28|5|35|36|9.68|
| MMR+CE |29|4|36|36|648.62|
| decompose |29|9|40|40|8.65|
| adaptive |28|8|40|40|2.55|

**Where a source disappears**

- Cutting the pool to ten chunks removed a required paper in eight cases. A later ranking pass cannot recover it.
- Focused searches recovered cases 33, 34, 36 and 39. Two cover the same comparison.
- Case 40 leaves one model unnamed. Adaptive search needed five results where fusion needed two.

**How the rankings differ**

| Method | Candidate selection |
| --- | --- |
| RRF | Combine keyword and vector ranks. |
| top10 | Keep ten chunks before grouping by paper. |
| cap | Keep ten chunks with at most two per paper. |
| MMR | Pick ten of the first 50 using 0.7 / rank minus 0.3 times maximum similarity to previous picks. |
| +CE | Rescore the selected pool with a cross-encoder. |
| decompose | Match the longest known names, search each separately and interleave. Fall back to RRF. |
| adaptive | Use focused searches for explicit comparisons and BM25 otherwise. |

The vocabulary comes from [passages](passages.psv). Timings cover warm CPU ranking. This development set favors familiar names.

After the asset setup above, run

```sh
python -m experiments.diversity ../assets
```

</details>
