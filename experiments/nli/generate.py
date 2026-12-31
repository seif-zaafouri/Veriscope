"""Run the same research questions with a larger GGUF model, before NLI."""
from pathlib import Path
import os
import sys
import json

from veriscope.agents import inference
from experiments.fetch_assets import check
from experiments.end_to_end.run import prepare, questions, trial


if __name__ == "__main__":
    path = os.environ["PAPERTRACE_GGUF"]
    check(Path(path), "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e")
    os.environ.pop("PAPERTRACE_NLI", None)
    index = prepare(Path(sys.argv[1]))
    inference.load(path)
    for question in questions():
        row = trial(index, question, "research")
        print(json.dumps(row, ensure_ascii=False), flush=True)
