# Recovering published measurements

The test uses one table from each of 18 papers in the existing PDF manifests.
Two named cells per table were transcribed from the PDF text layer for this
development check. We inspected these layouts while implementing the readers.
The results are descriptive. They do not estimate accuracy on new domains.

| Stage | Result |
|---|---:|
| Annotated table among three results for the direct query | 14/18 |
| Both cells matched when given the annotated table | 12/18 |
| Both cells matched after direct query and top-three retrieval | 10/18 |
| Individual cells matched given the table | 25/36 |
| Individual cells matched after retrieval | 21/36 |

A match requires a unique model, target and protocol, followed by exact
dataset, metric, unit and value strings. Protocol here means the annotated
row condition (e.g. training size, molecule or data split), not the full
experimental setup. The check scores only these selected cells. It does
not detect all false positives elsewhere in a table. Eleven requested cells
were missing with table location supplied. Five tables had neither requested
cell and one returned only one of the pair. Common gaps include merged
model names, parenthesized deviations, multiple training regimes and
multilevel column groups.

For example, the OC20 table contains both validation and test metrics.
SchNet reports 1400 and 1370 meV respectively for the OC-2M training group.
They must remain separate. Across papers, equal metric names and units do
not establish the same evaluation protocol. No automatic winner is inferred.

## Reproduction

Use the project environment and an empty folder outside the checkout.
The downloader verifies the expected PDF revisions.

    python -m experiments.fetch_assets ../assets --tables
    python -m experiments.extraction.evaluate_cells ../assets/atoms
    python -m unittest tests.test_measurements

Set VERISCOPE_TABLE_PDFS to the absolute atoms directory for the OC20
integration test. The reader uses text in PDF order, without page IDs or
paper titles as parsing rules. Some layouts have explicit task-specific
rules, including the QM9 column suffix and OC20 S2EF groups.

[Selected cells](cells.psv) · [Results by article](cell_results.jsonl)
