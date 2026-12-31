# When the caption falls outside the match

**All four searches found the right pages. Only two returned all the evidence** when the index kept the blocks separate.

Four reconstructed blocks split the [EGNN caption](https://arxiv.org/pdf/2102.09844#page=8) from the scores and separated the [DimeNet++ energy rows](https://arxiv.org/pdf/2011.14115#page=4). Four synthetic notes competed for rank.

## Complete evidence in the top two

| Layout | Word search | Character search | Fusion | Mean words for fusion |
| --- | ---: | ---: | ---: | ---: |
| Separate blocks | 2/4 | 2/4 | 2/4 | 16.75 |
| Group before indexing | 3/4 | 4/4 | 4/4 | 31.50 |
| Expand after ranking | 4/4 | 4/4 | 4/4 | 31.50 |

Expanding a match to its page recovered the missing context and nearly doubled the text. Exact block matching works here because the fixture preserves the original text.

```sh
python -m experiments.evidence
```

## Check the comparison prompt

```sh
python -m experiments.qm9 --case matched
python -m experiments.qm9 predictions.json
python -m unittest discover
```

1. Repeat the first command for `reported`, `masked`, `target` and `precision`.
2. Send each case separately to the same model in a fresh session without browsing. Keep the references hidden.
3. Save responses under their original case IDs. Score with the second command.

These five probes reuse evidence. Removing the split note makes comparability unknown.

[Inspect the original tables](extraction/README.md)
