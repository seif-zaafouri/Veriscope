# Experiments

The reader shows the source page so you can check the evidence yourself.
These experiments measure different parts of that process.

| Question | What we found |
| --- | --- |
| [How many passages should a reader inspect?](external/README.md) | After calibration on 32 SQuAD articles, BM25 retrieved the reference paragraph in the top six for 75 of 80 held-out questions. This measures retrieval coverage. |
| [Does splitting a question help?](research.md) | BM25 found all required notes for 35 of 40 development questions. Splitting recovered two and lost one. |
| [Does a second attempt help?](repair.md) | Across eight questions, four retries used 4,041 extra content tokens without recovering a verified answer. |
| [How many workers should index PDFs?](imports.md) | On batches of 1,000 synthetic one-page PDFs, median throughput rose from 228 documents/s with one process to 448 with two. |

See also [claim verification](claims.md) and the [comparison walkthrough](../GUIDE.md#optional-comparison-demo).

## When is 6 better than 11?

Table 3 of [EGNN](https://arxiv.org/pdf/2102.09844#page=8) lists U0 errors of 6 and 11 meV for DimeNet++ and EGNN. The caption flags a difference in data partitions. A reader can rank the two reported numbers. The same evidence cannot establish a win on identical splits.

[The original DimeNet++ paper](https://arxiv.org/pdf/2011.14115#page=4) provides two useful controls in Table 2. Its U0 error of 6.32 is consistent with rounding to 6. Its U error of 6.28 concerns another target.

## Run the pilot from the repository root

    python -m experiments.qm9 --case matched
    python -m experiments.qm9 predictions.json
    python -m unittest discover

The first command prints the model input. Repeat for reported, masked, target and precision. For a valid masking test, send the instructions and **one case at a time** in fresh sessions without browsing or prior answers. The command replaces each descriptive ID with the same neutral ID. Combine the labels under their original keys in predictions.json and run the second command. Keep model, date, prompt and raw outputs with each run. Avoid including this README or Python source in model context.

The five probes share evidence. They are a debugging aid, not independent samples. The masked variant deliberately omits the split note. A missing note cannot establish whether partitions matched. All inputs were manually transcribed. No retrieval, PDF parsing, calibration or model performance is measured here.

## Next experiment

Compare direct prompting and a structured protocol check with the same model, evidence and budget. Add a confirmed shared-split example, then annotate independent paper families before tuning thresholds. Record errors separately for extraction, comparison and abstention. Keep the final evaluation families out of development.

## Can we find the right page and still lose the evidence?

    python -m experiments.evidence

This separate retrieval test uses the two tables above. Four manually reconstructed
blocks simulate a chunk boundary between the EGNN scores and caption, and another
between the U0 and U rows of DimeNet++. Four synthetic notes compete for rank.
The search engine sees text and page metadata only. No PDFs or model calls are needed.

At k=2, a page hit requires every cited page. Complete evidence also requires
every annotated block on its own page. Exact text matching is appropriate here
because the index returns the original blocks. It would be brittle on raw PDFs.

| Layout | Word search | Character search | Fusion | Mean words for fusion |
| --- | ---: | ---: | ---: | ---: |
| Separate blocks | 2/4 | 2/4 | 2/4 | 16.75 |
| Group before indexing | 3/4 | 4/4 | 4/4 | 31.50 |
| Expand after ranking | 4/4 | 4/4 | 4/4 | 31.50 |

Complete evidence counts on Python 3.12 and scikit-learn 1.8.0.
Separate blocks gave 4/4 page hits in every mode. The one-hit-per-page
filter lost one piece of the partition comparison and one of the two energy
rows. Raising k cannot undo that filter. Grouping before indexing changes
TF-IDF weights and cost word search a source on the rounding question.
Expanding the selected pages afterward leaves the ranking intact.

This is a controlled failure reproduction. Full-page expansion almost doubles
the returned text here and could be expensive on real papers. Before changing
the app, compare adjacent captions against full pages on unseen PDFs with
a fixed context budget. These counts say nothing about answer correctness.

## Atomistic retrieval pilot

Run `python -m experiments.atom_eval` from the root. The [protocol and results](atom/README.md)
cover 15 papers, 40 answerable questions and 10 missing-evidence controls.

## Semantic search

See [MiniLM retrieval experiments](atom/semantic.md) for the full PDF run,
model downloads and timings. The app still uses lexical search by default.

[Candidate diversity and query decomposition](atom/diversity.md) isolates truncation from cross-encoder ranking.

[QM9 table audit](extraction/README.md) extracts U and U0 measurements with page, row and caption provenance.

[LangGraph comparison workflow](agent/README.md) adds bounded evidence search, checkpointing and abstention.

[Selective page retrieval](risk/README.md) measures abstention and calibration against annotated table locations.

[Table-aware PDF search](tables/README.md) ranks caption and numeric blocks separately from page text.
