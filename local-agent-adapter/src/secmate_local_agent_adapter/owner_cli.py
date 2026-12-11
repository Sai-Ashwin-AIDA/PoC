"""Explicit owner command; help never loads target configuration."""

import argparse
import sys

from .artifacts import StartupConfirmation
from .contracts import V, canonical
from .lifecycle import now
from .owner_channel import exchange
from .startup_state import OwnerState, StateError


def main(argv=None):
    parser = argparse.ArgumentParser(description="Owner-local startup acknowledgment, not proof of stopping.")
    parser.add_argument("--owner-state-dir", required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    ack = sub.add_parser("acknowledge")
    ack.add_argument("--disposition", required=True, choices=["STOPPED", "SAFELY_ISOLATED"])
    ack.add_argument("--owner-ref", required=True)
    ack.add_argument("--isolation-summary")
    sub.add_parser("disable")
    args = parser.parse_args(argv)
    try:
        if args.action == "disable":
            try:
                if exchange(args.owner_state_dir, {"operation":"DISABLE"}) != {"ok":True}:
                    raise StateError()
            except (OSError, ValueError, StateError):
                owner = OwnerState(args.owner_state_dir)
                owner.acquire()
                try:
                    owner.disabled(owner.read())
                finally:
                    owner.close()
            print("Execution disabled; existing ownership/effects remain.")
            return 0
        state = exchange(args.owner_state_dir, {"operation":"CHALLENGE"})
        from .artifacts import OwnerLocalState
        state = OwnerLocalState.model_validate(state)
        print("This records your assertion only; it does not stop execution or clear UNKNOWN ownership.")
        print("Agent:", state.agent_id, "Instance:", state.adapter_instance_id)
        if input("Type ACKNOWLEDGE to confirm prior execution and persistent effects: ") != "ACKNOWLEDGE":
            return 2
        confirmation = StartupConfirmation(contract_version=V, artifact_kind="STARTUP_CONFIRMATION",
            agent_id=state.agent_id, adapter_instance_id=state.adapter_instance_id,
            configuration_generation_id=state.configuration_generation_id,
            configuration_fingerprint=state.configuration_fingerprint,
            binding_manifest_sha256=exchange(args.owner_state_dir, {"operation":"MANIFEST"})["sha256"],
            confirmed_at=now(), owner_ref=args.owner_ref, prior_execution_disposition=args.disposition,
            isolation_summary=args.isolation_summary, persistent_effects_acknowledged=True,
            acknowledgment_not_technical_proof=True, operator_note=None)
        if exchange(args.owner_state_dir, {"operation":"ACKNOWLEDGE",
                    "confirmation":confirmation.model_dump(mode="json")}) != {"ok":True}:
            raise StateError()
        print("Acknowledgment recorded; SecMate owner review is separately required.")
        return 0
    except (OSError, ValueError, StateError, EOFError):
        print("Owner action failed safely; no approval is claimed.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
