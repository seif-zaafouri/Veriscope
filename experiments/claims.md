# What the citation check actually detects

We used the 36 manually transcribed measurement targets in
[the table extraction check](extraction/cells.psv). For each target we
generated three claims. One repeats the reported value, one adds exactly
one in the printed unit, and one asserts better generalization without a
supporting experiment. Each receives the annotated page and table.

| Expected outcome | Supported | Contradicted | Insufficient |
|---|---:|---:|---:|
| Published value | 25 | 0 | 11 |
| Value increased by one | 0 | 25 | 11 |
| Unsupported extrapolation | 0 | 0 | 36 |

The same 11 missing cells account for 22 abstentions. The gate resolved
50 of 72 numerical statements. Scope checks use the model, dataset,
target, metric, unit and protocol where available. An ambiguous match or
different unit dimension blocks a numerical verdict. Exact decimal
conversion is supported for eV and meV, including per-angstrom forces.
Values are compared as printed. Possible rounding differences now trigger abstention.

This is a development regression test, not an estimate of factuality
on generated responses. Templates are deliberately compatible with the
parser. The extrapolations are repetitive, and some are identical. The
articles were used while developing the extractors. The test measures
neither retrieval nor the relevance of a quoted sentence to a question.
A real answer can faithfully quote a paper and still miss the question.

## Reproduction

    python -m experiments.fetch_assets ../assets --tables
    python -m experiments.claim_eval ../assets/atoms
    python -m unittest tests.test_claims

Set VERISCOPE_TABLE_PDFS to the PDF folder for the optional source-level
test. See [all inputs and verdicts](claim_results.jsonl). Tests also cover
negation, conflicting values, citation scope, both streaming routes,
unit conversion, missing references and shared citations.
