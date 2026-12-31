# Keeping both papers in the results

**Searching each named model separately found both papers in 9/10 comparisons.** Combining rankings alone found both in 5/10.

The same 15 PDFs supplied 1,877 chunks. A hit requires all source papers among the first three or five distinct results. The matching page can still be wrong.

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

## Where a source disappears

- Cutting the pool to ten chunks removed a required paper in eight cases. A later ranking pass cannot recover it.
- Focused searches recovered cases 33, 34, 36 and 39. Two cover the same comparison.
- Case 40 leaves one model unnamed. Adaptive search needed five results where fusion needed two.

<details>
<summary>How the rankings differ</summary>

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

</details>

## Reproduce

Follow [asset setup](semantic.md), then run

```sh
python -m experiments.diversity ../assets
```
