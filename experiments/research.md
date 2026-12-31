# Does splitting a question recover missing evidence?

This development check uses short, manually written atomistic notes.
The planner was refined on these examples. They are unsuitable as an
independent estimate of performance on unfamiliar papers.

Both methods retain at most three notes. A hit requires **all** gold note
IDs. The baseline calls BM25 once. The graph can inspect eight results
per search and call retrieval up to five times. It spent 61 searches on
the 40 answerable questions. This comparison does not isolate the effect
of extra computation from planning or filtering.

| Questions | BM25 | Research |
|---|---:|---:|
| One required note | 28/30 | 28/30 |
| Two required notes | 7/10 | 8/10 |
| All answerable | 35/40 | 36/40 |

The graph recovered cases 35 and 37 but lost 40. In 35, following the
identifier COLL linked two notes. In 40, the OC20 entity filter discarded
the SchNet passage necessary to identify the continuous filters.
The single additional hit is weak evidence for changing the default.

On ten separate controls with the required note removed, the graph
blocked synthesis eight times. It still allowed cases 42 and 44 through.
An entity and a topic word can match even when a required number is absent.
These are gating decisions before calling a generator. No factual accuracy
or calibrated confidence follows from this experiment.

## PDF regression

With the two pinned QM9 PDFs, BM25 initially ranked a bibliography on
page 10 first for "What does EGNN stand for?". The graph looked for a
parenthesized definition, retried with "EGNN EGNNs" and returned page 1
of 2102.09844.pdf. Both BM25 and TF-IDF fusion passed this browser check.
The UI linked the cited page. This check does not evaluate generated text.

## Reproduce

    python -m experiments.research_eval
    python -m unittest tests.test_research

Set QM9_PDFS to the folder containing the two pinned PDFs for the regression
test. The [raw trace summary](research_results.jsonl) uses one-based note
IDs, not actual page numbers. Each hidden ID was excluded from indexing.

## Does letting the model pick tools change the result?

Use a local Ollama installation with Python 3.12 and the repository
requirements. No OpenAI account or key is used. Check three questions
before running all 50. Use a different output path to keep prior runs.

    ollama pull qwen2.5:3b
    python -m experiments.local_review --smoke --output local-review-smoke.jsonl
    python -m experiments.local_review

Each question runs through BM25 plus generation, LangGraph plus generation,
and the tool loop. The starting method rotates. The first two retain three
notes. The tool loop can read three per search within eight actions.
It must return checked statements, which can leave an arithmetic question
unanswered. The same public notes and withheld IDs are used throughout.
This isolates neither retrieval budget nor verification policy.

Read the printed counts alongside the JSONL. Divide all_sources by
answerable for complete citation coverage. Divide matching_citations
by citations for precision against annotated note IDs. An error does
not count as an abstention. The p95 excludes errors and includes any
cold start. Tokens are those reported by Ollama on non-error cases.
For tool calls, inspect steps and invalid_calls. A valid call can still
select the wrong source.

For answer quality, read each answer against its reference and cited
notes. Mark an answer correct only if it addresses the whole question
and the cited evidence supports it. Inspect case 35 for the bridge
between papers and case 40 for a dropped source. Report missed answers
and unsupported conclusions separately. A matching note ID alone cannot
establish correctness.

### Reading a missing answer

The local comparison distinguishes a decision to withhold an answer
(`abstained`) from a run that failed to complete the protocol
(`incomplete`). Only the first counts toward correct abstentions.
For example, an explicit empty export and a response without a tool call
both produce zero citations. Their reasons are `empty_export` and
`no_tool_call`, respectively. A missing export does not tell us whether
the evidence was sufficient. Earlier runs without a reason field cannot
reliably distinguish these outcomes.

In each row, `source_notes` maps the model's local source numbers to
fixture IDs. Check it against `required` to separate retrieval misses
from later failures. The tool path also records verification verdicts by
source. For case 35 the graph retrieves notes 8 and 14, so a missing
answer on that path warrants looking at generation and citation coverage.

### Can the model finish a check it already passed?

A local Qwen2.5 3B smoke run reached a supported check on the SchNet
question but stopped without calling the export tool. In case 35 the
agent missed both required notes. Fixing the export alone cannot repair
that retrieval miss.

    python -m experiments.local_review --smoke --retry-protocol --output local-review-retry.jsonl

This option gives the tool loop one reminder after a missing or multiple
call, within the same eight turns. The model still has to choose which
verified IDs to export. A second invalid turn remains incomplete.
Inspect retry_reason, searches and verdicts alongside the final citations
and token count. The other two methods and the default run stay unchanged.

### Model size and tool use

In a local three-case check with Qwen2.5 3B, the tool path finished
zero cases both with and without the reminder. Total reported tokens
rose from 6,767 to 12,127. On case 1 the model verified evidence twice
without exporting it. On case 35 it issued the same search three times.
These are debugging observations from a single pair of runs.

To change only the model, leave the reminder off in both runs. Load
each model before timing it and keep the same Ollama context settings.

    ollama pull qwen2.5:7b
    ollama run qwen2.5:3b "Hello"
    python -m experiments.local_review --smoke --model qwen2.5:3b --output local-review-3b.jsonl
    ollama stop qwen2.5:3b
    ollama run qwen2.5:7b "Hello"
    python -m experiments.local_review --smoke --model qwen2.5:7b --output local-review-7b.jsonl

Check the model tag and digest in each output. Compare completed
reports, cited IDs and withheld cases before comparing speed. With
three observations per method the nearest-rank p95 is just the maximum.
