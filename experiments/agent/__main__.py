import argparse
import json
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from veriscope.agents.workflow import Request, build, read_pages
from veriscope.tables.conditions import Ollama


def main():
    parser = argparse.ArgumentParser(description="Compare two architectures in pinned QM9 tables.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("session")
    parser.add_argument("models", nargs="*")
    parser.add_argument("--db", default=str(Path.home() / ".papertrace-sessions.sqlite"))
    parser.add_argument("--target", choices=["U", "U0"], default="U0")
    parser.add_argument("--goal", choices=["matched", "reported"], default="matched")
    parser.add_argument("--tables", type=int, choices=[0, 1, 2], default=2)
    parser.add_argument("--ollama")
    parser.add_argument("--calls", type=int, choices=[0, 1, 2], default=0)
    parser.add_argument("--pause", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    config = {"configurable": {"thread_id": args.session}, "max_concurrency": 2}
    with SqliteSaver.from_conn_string(args.db) as saver:
        graph = build(*read_pages(args.folder), saver,
                      provider=Ollama(args.ollama) if args.ollama else None, pause=args.pause)
        prior = graph.get_state(config)
        if args.resume:
            if not prior.next or args.models:
                parser.error("Resume requires a pending session and no model pair")
            if prior.values["request"].get("review_model") != args.ollama:
                parser.error("Use the original --ollama model")
            initial = None
        else:
            if prior.values:
                parser.error("Session already exists. Resume or choose a new ID")
            if len(args.models) != 2 or bool(args.calls) != bool(args.ollama):
                parser.error("Supply two architectures. Optional review requires --ollama and --calls")
            req = Request(left=args.models[0], right=args.models[1], target=args.target,
                          goal=args.goal, tables=args.tables, calls=args.calls, review_model=args.ollama)
            initial = {"request": req.model_dump()}
        graph.invoke(initial, config)
        snapshot = graph.get_state(config)
        state = snapshot.values
        report = {k: state[k] for k in ("request", "visited", "observations", "errors", "reviews", "spent")}
        if snapshot.next:
            report.update(status="paused", pending_table=state["selected"])
        else:
            report["result"] = state["result"]
            if (state["result"]["status"] == "abstain"
                    and len(state["visited"]) >= state["request"]["tables"]):
                report["budget_exhausted"] = True
        print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
