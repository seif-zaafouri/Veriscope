# Where did the second paper go?

Follow the [asset setup](semantic.md), then run from the repository root:

    python -m experiments.diversity ../assets

Use the same 15 PDFs and 40 answerable development questions. For each ranking,
keep the first occurrence of each paper. Count a success only if all required
papers appear in the first three (or five) distinct sources. A reference to a
model can retrieve its paper without retrieving the relevant table.

## Controls

- **top10** cuts RRF to ten chunks before collapsing duplicate sources.
  **plain+CE** scores those exact ten chunks with the cross-encoder.
  If a source disappears before scoring, no reranker can recover it.
- **cap** scans RRF until ten chunks are collected, allowing two per paper.
  **MMR** selects ten chunks from the first 50, starting at rank one, then
  maximizing 0.7 / rank minus 0.3 times maximum cosine similarity to the
  selected chunks. Evaluate each pool before and after cross-encoding.
- **decompose** matches names from the public model/dataset vocabulary
  in passages.psv. It drops the other names in turn, runs one hybrid query
  per named entity and interleaves results. Ambiguous names such as MACE
  and MACE-MP-0 use longest match. Shortened queries can be ungrammatical.
  With fewer than two explicit names it keeps the original RRF ranking.
- **adaptive** uses the same focused searches for explicit comparisons,
  falling back to BM25 otherwise. It cannot infer an unnamed architecture.

No case IDs, source IDs for named models, required passages or answers enter
the router. This vocabulary still favors the development corpus. Two question
pairs ask about the same underlying facts (31/32 and 33/34). Validate on new
papers and implicit comparisons before choosing a production policy.

Median CPU times cover query ranking and exclude index construction, offline
document embedding and source deduplication. Shared stages are timed once and
added to each dependent method. The ten-chunk budget applies to cross-encoder
inputs. Decomposition increases first-stage search work.

## Results on 1,877 chunks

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

Truncation removes at least one required paper on questions 24, 31–36 and
39. The cross-encoder recovers question 5 at three sources and loses none
relative to the truncated control. Limiting each paper to two candidates
restores all required papers to the pool. Reranking that pool still costs
over half a second per question at the median.

Focused queries recover questions 33, 34, 36 and 39 relative to RRF.
Questions 33 and 34 concern the same comparison. Question 38 still needs a
fourth source. For question 40 the architecture is implicit, so the adaptive
route uses BM25 and needs five sources where RRF needs two. Use decomposition
with RRF as the next experimental reference. Review supporting passages and
test unseen, unnamed comparisons before changing the application.
