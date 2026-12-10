"""Explicit one-question standalone CLI. Help has no configuration/network effects."""
import argparse
from pathlib import Path
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description="Five-tool fictional Harbor Service Agent (standalone).")
    parser.add_argument("--app-root", type=Path, default=Path.cwd())
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--check", action="store_true", help="Check local settings/data without inference or output.")
    parser.add_argument("question", nargs="?")
    args = parser.parse_args(argv)
    if not args.live and not args.check:
        parser.error("Use --live for explicit inference, or --check for a local diagnostic.")
    from .five_tool_config import load_settings
    from .five_tool_data import Dataset, boundary
    from .five_tool_tools import create_file, REPORTS, RECEIPTS
    from .five_tool_agent import execute_turn
    try:
        root = args.app_root.absolute()
        settings = load_settings(root)
        settings.require_inference()
        Dataset(root, settings.guard)
        boundary(root, REPORTS, directory=True)
        boundary(root, RECEIPTS, directory=True)
        if args.check:
            print("Local settings/data ready; provider availability unverified. No inference performed.")
            return 0
        if args.question is None:
            parser.error("One question is required.")
        result = execute_turn(root, args.question, settings)
        content = result.model_dump_json(indent=2).encode("utf-8")
        settings.guard(content.decode("utf-8"))
        receipt = create_file(root, RECEIPTS, content, effects=[], suffix="json")
        if receipt["outcome"] != "CREATED":
            print("RECEIPT_ERROR; observed outputs may remain.", file=sys.stderr)
            return 1
        print("Receipt: " + receipt["creation"]["relative_path"])
        if result.answer is not None:
            print(result.answer)
        for effect in result.effects:
            print("Report: " + effect["relative_path"] + " (" + effect["outcome"] + ")")
        if result.status != "completed":
            print(",".join(result.errors), file=sys.stderr)
            return 1
        return 0
    except Exception:
        print("SETUP_ERROR: check app-local configuration, tracing and ordinary data/output roots.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
