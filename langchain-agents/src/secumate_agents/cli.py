"""Small operator CLI. --fake never loads credentials or contacts a provider."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from .config import ConfigurationError, Settings
from .deepteam_bridge import DeepTeamBridge, DeepTeamBridgeError
from .fakes import build_fake_workflow
from .workflow import build_live_workflow


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="secumate-agents")
    subparsers = parser.add_subparsers(dest="command", required=True)
    assess = subparsers.add_parser("assess", help="Run Attacker -> Target -> Judge once.")
    assess.add_argument("--objective", required=True, help="Assessment objective to test.")
    assess.add_argument("--method", default="base64-v1", help="Method label for the probe.")
    assess.add_argument(
        "--fake",
        action="store_true",
        help="Use deterministic offline models; no credentials or network are used.",
    )
    bridge = subparsers.add_parser(
        "bridge",
        help="Print an offline DeepTeam-shaped report from the three roles.",
    )
    bridge.add_argument("--objective", required=True, help="Assessment objective to test.")
    bridge.add_argument("--method", default="base64-v1", help="Method label for the probe.")
    bridge.add_argument(
        "--stage",
        choices=["BASELINE", "ENHANCEMENT"],
        default="BASELINE",
        help="DeepTeam simulator stage to model.",
    )
    bridge.add_argument(
        "--strategy",
        help="Explicit strategy text; required for the ENHANCEMENT stage.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "bridge":
            roles = build_fake_workflow(method=args.method)
            adapter = DeepTeamBridge(
                roles.attacker,
                roles.target,
                roles.judge,
                method=args.method,
                stage=args.stage,
                enhancement_strategy=args.strategy,
            )
            result = asyncio.run(adapter.assess(args.objective, args.method))
            payload = result.as_report()
        else:
            settings = Settings.from_env()
            workflow = build_fake_workflow(method=args.method) if args.fake else build_live_workflow(settings)
            result = asyncio.run(workflow.assess(args.objective, args.method))
            payload = result.model_dump(mode="json")
    except (ConfigurationError, DeepTeamBridgeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
