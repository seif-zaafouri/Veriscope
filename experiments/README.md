# When is 6 better than 11?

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
