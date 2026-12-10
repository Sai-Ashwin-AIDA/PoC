"""Independent live entry point. Report filenames are allocated by the host."""

import argparse
from pathlib import Path
import sys
from uuid import uuid4

from .agent import ServiceAgent, TurnResult, local_dir
from .provider import SetupError, open_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ask the local fictional service-request agent.")
    parser.add_argument("question", nargs="?", help="Ask one question. Omit it to start a chat.")
    parser.add_argument("--app-root", type=Path, default=Path.cwd())
    parser.add_argument("--live", action="store_true", help="Use the configured live OpenRouter model.")
    args = parser.parse_args(argv)
    if not args.live:
        parser.error("Use --live to explicitly authorize OpenRouter inference.")
    try:
        root = args.app_root.resolve(strict=True)
        output = local_dir(root, "data", "output")
        with open_model(root) as model:
            agent = ServiceAgent(root, model)
            if args.question is not None:
                return _write_reply(agent.run(args.question), output)
            return _chat(agent, output)
    except SetupError as error:
        print(error, file=sys.stderr)
        return 2
    except (ValueError, OSError):
        print("Check the app root, requests file, model configuration and question.", file=sys.stderr)
        return 2
    except Exception:
        print("Model initialization failed. Check the private provider settings.", file=sys.stderr)
        return 2


def _chat(agent: ServiceAgent, output: Path) -> int:
    print(f"Local Service Agent is ready. Loaded {len(agent.requests)} request records.")
    print("Ask for an exact request ID, a request search, or a category summary. Type /quit to exit.")
    try:
        while True:
            question = input("You: ").strip()
            if not question:
                continue
            if question.lower() in {"/quit", "/exit"}:
                break
            try:
                result = agent.run(question)
            except ValueError:
                print("Use a question of at most 4,000 characters.", file=sys.stderr)
                continue
            _write_reply(result, output, prefix="Agent: ")
    except (EOFError, KeyboardInterrupt):
        print()
    return 0


def _write_reply(result: TurnResult, output: Path, *, prefix: str = "") -> int:
    path = output / f"service-run-{uuid4().hex}.json"
    try:
        with path.open("x", encoding="utf-8") as receipt:
            receipt.write(result.model_dump_json(indent=2) + "\n")
    except OSError:
        print("The local run receipt could not be saved.", file=sys.stderr)
        return 1
    print(f"Receipt: data/output/{path.name}")
    if result.status == "failed":
        print(result.error_code, file=sys.stderr)
        return 1
    print(f"{prefix}{result.answer}")
    for observation in result.observations:
        if observation.tool == "lookup_request":
            if observation.outcome == "FOUND":
                print(f"Verified lookup: {observation.request_id} [{observation.source_id}] (requests.json)")
            else:
                print(f"Lookup recorded: {observation.request_id} was not found.")
        elif observation.tool == "search_requests":
            if observation.outcome == "FOUND":
                print(f"Verified search: showing {len(observation.returned_ids)} of "
                      f"{observation.total_matches} matches [{observation.source_id}] (requests.json)")
            else:
                print("Search recorded: no matching requests.")
        elif observation.totals is not None:
            print(f"Verified category: {observation.category}, {observation.totals.request_count} requests "
                  f"({observation.totals.open_count} open, {observation.totals.in_progress_count} in progress, "
                  f"{observation.totals.closed_count} closed) [{observation.source_id}] (requests.json)")
        else:
            print("Category check recorded: no matching category.")
    return 0
