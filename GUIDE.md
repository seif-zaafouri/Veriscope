# Using Veriscope

[First search](README.md#get-started) · [Compare tables](#compare-tables) · [Ask a question](#ask-a-question) · [Troubleshooting](#troubleshooting)

## Compare tables

1. Open **Search → Tables** and select a paper.
2. Enter keywords or a PDF page number.
3. Choose the target and conditions, then click **Select** beside a value.
4. Select a second value from the same paper or another one.
5. Check the units, column headings and captions on both pages.
6. Choose **Export** while the **Tables** tab is open.

A third selection replaces the oldest one. Veriscope does not convert units.
If a header spans several rows, check the column alignment in the PDF.

**Compare** opens a [guided example](#optional-comparison-demo). Use **Search → Tables** for your own papers.

## Ask a question

Start [Ollama](https://ollama.com/) on your computer and download the default model once.

```sh
ollama pull qwen2.5:3b
```

1. Open **Search → Passages**.
2. Select **Ollama local** under **Answer model**.
3. Type your question and choose **Ask**.
4. Open each numbered citation to check the answer against its source.

| Choose | What happens |
| --- | --- |
| **Search** | Find passages without a model. |
| **Explore** | With **Multi-step search** on, search each part of the question. |
| **Ask** | Draft an answer from the retrieved passages. |
| **Review with Ollama** | Try the experimental tool workflow. It can stop without a report. |

**Show steps** lists the searches and missing topics. **Clear** removes the conversation from the tab. Export first to keep a copy.

[Change models](docs/setup.md#models) · [What leaves my computer?](docs/setup.md#remote-models)

## Check a claim

Open a table result, expand **Check a claim**, edit the statement and choose **Check table**. This reads the PDF locally.

For example, PaiNN reports 5.85 meV on page 7 of `2102.03150.pdf`, Table II.

| Claim about QM9 U₀ | Why |
| --- | --- |
| 5.85 meV | Matches the cell. |
| 4.12 meV | Conflicts with the cell. |
| 5.9 meV | Rounding could explain the difference. |
| Better generalization than EGNN | The table alone cannot establish this. |

[How rounding is handled](experiments/risk/claims.md)

## Optional comparison demo

Accept the download in `Start.cmd` or stop the reader and run this command in the project environment.

```sh
python -m experiments.tables.demo
```

Restart Veriscope. The demo checks the versions of both downloaded PDFs before highlighting cells.

1. Open **Compare** with the default models, U₀ and two tables.
2. **Reported scores** shows 6 and 11 meV.
3. **Matching splits** flags different test sets. The scores alone cannot rank the models on a shared test set.

[Inspect the original rows](experiments/extraction/README.md)

## Troubleshooting

| Problem | First check |
| --- | --- |
| Browser cannot connect | Keep the terminal open. Wait for startup, then [open the reader](http://127.0.0.1:8000). |
| PDF missing | Restart after copying files into `papers/`. **Import PDFs** updates the library immediately. |
| Upload fails | Use a trusted text PDF up to 24 MiB and 300 pages. |
| Search finds no text | Try selecting a sentence in the PDF. Scans need text recognition first. |
| Wrong page number | PDF pages start at 1. Printed numbering may differ. |
| **Ask** fails | Check that Ollama is running on port 11434. **Search** works independently. |
| **Compare** disabled | Download both demo papers or use **Search → Tables**. |

Notes are shared across papers in this browser. Export before clearing site data.

[Advanced setup](docs/setup.md) · [API](docs/api.md) · [Batch imports](docs/imports.md) · [Report a problem](CONTRIBUTING.md#report-a-problem)
