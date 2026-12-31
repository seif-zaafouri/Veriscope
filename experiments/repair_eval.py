"""Hold the original Qwen answers fixed. Generate only the retry."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

from experiments.end_to_end.run import prepare, questions
from experiments.fetch_assets import check
from veriscope.agents import chat
from veriscope.agents import inference
from veriscope.agents import repair
from veriscope.agents import research
from veriscope.config import required
from veriscope.verification import claims


def evaluate(index, model, start_at=0):
    path = Path(__file__).parent/"nli/larger.jsonl"
    original = {row["id"]:row for row in map(json.loads,path.read_text().splitlines())}
    recorded = {r["id"]:r["checks"] for r in json.loads(path.with_name("results.json").read_text())["larger"]}
    generate = chat.generate
    audit = claims.audit
    for case in questions()[start_at:]:
        row = original[case["id"]]
        req = chat.Request(question=case["question"], provider="gguf")
        state = research.run(index, req.question, limit=3)
        assert row["pages"] == [f'{Path(h["file"]).stem}:{h["page"]}' for h in state["hits"]]
        drafts = []
        inputs = []
        def replay(name, label, prompt, usage):
            inputs.append(len(model.tokenize(prompt.encode(),add_bos=False)))
            parts = []
            try:
                if drafts:
                    parts.extend(generate(name,label,prompt,usage))
                else:
                    parts.append(row["draft"])
            except chat.ChatError:
                drafts.append("".join(parts))
                raise
            draft = "".join(parts)
            drafts.append(draft)
            usage.update(input=len(model.tokenize(prompt.encode(),add_bos=False)),
                         output=len(model.tokenize(draft.encode(),add_bos=False)))
            yield draft
        def verify(answer, citations):
            if len(drafts)==1 and case["id"] in recorded:
                assert answer == row["draft"]
                return recorded[case["id"]]
            return audit(answer, citations)
        start = None
        searches = 0
        retry_query = None
        with patch.object(chat, "generate", replay), patch.object(claims, "audit", verify):
            attempts = []
            for line in repair.events(index, state, req, "GGUF"):
                event = json.loads(line)
                if event["type"]=="retry":
                    start = perf_counter()
                    retry_query = event["query"]
                if event["type"]=="audit":
                    searches = len(event["steps"])
                if event["type"]=="usage":
                    attempts = event["attempts"]
        if event["type"]=="error":
            if event["message"] != "Réponse tronquée.":
                raise RuntimeError(event)
            attempts[-1]["tokens"] = {"input":inputs[-1], "output":len(model.tokenize(drafts[-1].encode(),add_bos=False))}

        yield dict(id=case["id"], searches=searches, query=retry_query, retry_ms=round((perf_counter()-start)*1000) if start else 0,
                   tokens=[a["tokens"] for a in attempts], revised=None if event["type"]=="error" else drafts[1:] or None,
                   outcome=event["type"], answer=event.get("answer"), citations=event.get("citations"))


if __name__=="__main__":
    path = required("GGUF")
    check(Path(path), "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e")
    os.environ.pop("VERISCOPE_NLI", None)
    os.environ.pop("PAPERTRACE_NLI", None)
    offset = int(sys.argv[2]) if len(sys.argv)>2 else 0
    for result in evaluate(prepare(Path(sys.argv[1])), inference.load(path),offset):
        print(json.dumps(result, ensure_ascii=False),flush=True)
