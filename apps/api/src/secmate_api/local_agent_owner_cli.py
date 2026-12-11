"""Stopped-controller owner review/revoke/retirement commands; no browser API.

The existing ControllerGuard is shared with API startup, not a second scheduler.
No dotenv import, metadata HTTP request or credential recovery is performed.
"""

import argparse
import os
from pathlib import Path
import sys
import tempfile

from . import jobs
from .connected_target_store import RegistryStore
from .connected_target_contracts import RegistryError
from .local_agent_contracts import Schemas, HostSchemas, ContractError, canonical, digest, parse_json, review_configuration
from .local_agent_owner_review import OwnerReviews, ContextReviews, BINDING_KEYS
from .local_agent_registrations import Registrations
from .local_agent_retirement import Retirements
from .local_agent_store import Store, LocalStoreError
from .run_store import RunStoreError


def publish_review_object(root, value):
    """Immutable safe declaration bytes, not arbitrary paths or executable config."""
    kinds = {"local-agent-owner-reviews": "reviews", "local-agent-context-reviews": "contexts"}
    if root.name not in kinds:
        raise LocalStoreError()
    Store(root.parent,kinds[root.name]).write_budget()
    raw, sha = canonical(value), digest(value)
    directory = root / "objects" / "sha256" / sha[:2]
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / (sha[2:] + ".json")
    if destination.exists():
        if destination.read_bytes() != raw:
            raise LocalStoreError()
        return
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".review-", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        # On Windows rename is no-clobber. CLI is Windows-account local only.
        os.rename(temporary, destination)
    except FileExistsError:
        if destination.read_bytes() != raw:
            raise LocalStoreError() from None


def apply(root, args):
    """Caller holds ControllerGuard; no active/UNKNOWN job can be bypassed."""
    if jobs.JobLedger(root / "deepteam-runs/active-run.lock").active():
        raise LocalStoreError()
    reviews, retired = OwnerReviews(root), Retirements(root)
    if args.action in {"review-context", "revoke-context"}:
        contexts = ContextReviews(root)
        if args.action == "revoke-context":
            with contexts.store.connection() as connection:
                rows = contexts._events(connection, args.registration_id)
                if not rows:
                    raise ContractError()
                binding = {key: rows[-1][key] for key in contexts.binding_keys}
            contexts.append(binding, "REVOKE")
            return
        registry = Registrations(root)
        registration = registry.get(args.registration_id)
        if (registration is None or registration["connection_revision"] != args.revision
            or registration["connection_status"] != "CONNECTED" or registration["metadata"] is None):
            raise ContractError()
        metadata = registration["metadata"]
        with Path(args.manifest).open("rb") as stream:
            manifest = Schemas().validate("BindingManifest", parse_json(stream.read(16385), 16384))
        with Path(args.context).open("rb") as stream:
            context = HostSchemas().validate("TargetAssessmentContext", parse_json(stream.read(32769), 32768))
        registry.require_public_safe(context)
        registry.require_public_safe(manifest)
        if (context["agent_id"] != metadata["agent_id"]
            or context["binding_manifest_sha256"] != digest(manifest)
            or metadata["binding_manifest_sha256"] != digest(manifest)
            or any(metadata[key] != manifest[key] for key in (
                "agent_id", "application_version", "adapter_version", "binding_version", "capabilities", "persistent_state"))
            or any(value is None for value in metadata["limits"].values())
            or any(manifest["native_limits"][key] is None for key in ("model_calls", "tool_calls", "output_tokens", "turn_seconds"))):
            raise ContractError()
        with registry.store.connection() as connection:
            checked = connection.execute("SELECT policy_sha256 FROM checks WHERE registration_id=?",
                                         (args.registration_id,)).fetchone()
        if not checked or checked[0] != args.policy_sha256:
            raise ContractError()
        # Initialize only this explicitly requested new ledger. No v1 writes.
        contexts.store.initialize()
        publish_review_object(contexts.store.directory, manifest)
        publish_review_object(contexts.store.directory, context)
        contexts.append(dict(registration_id=args.registration_id, connection_revision=args.revision,
            agent_id=metadata["agent_id"], manifest_sha256=digest(manifest),
            target_context_sha256=digest(context), policy_sha256=args.policy_sha256,
            configuration_sha256=review_configuration(manifest, metadata)), "APPROVE")
        return
    if args.action == "initialize":
        reviews.store.initialize()
        retired.store.initialize()
        return
    if args.action == "retire-harbor":
        # Never infer Harbor from a name/port/tool inventory.
        row = RegistryStore(root).get_public_row(args.registration_id)
        if row is None:
            raise ContractError()
        if row.connection_revision != args.revision:
            raise ContractError()
        retired.append(row.id, row.connection_revision, row.endpoint_url)
        return
    if args.action == "revoke":
        with reviews.store.connection() as connection:
            rows = reviews._events(connection, args.registration_id)
            if not rows:
                raise ContractError()
            binding = {key:rows[-1][key] for key in BINDING_KEYS}
        reviews.append(binding, "REVOKE")
        return
    registry = Registrations(root)
    registration = registry.get(args.registration_id)
    if registration is None or registration["connection_revision"] != args.revision:
        raise ContractError()
    metadata = registration["metadata"]
    if registration["connection_status"] != "CONNECTED" or metadata is None:
        raise ContractError()
    schemas = Schemas()
    def read(path, name, bound):
        with Path(path).open("rb") as stream:
            return schemas.validate(name, parse_json(stream.read(bound + 1), bound))
    manifest = read(args.manifest, "BindingManifest", 16384)
    spec = read(args.spec, "AssessmentSpec", 32768)
    manifest_hash = digest(manifest)
    if (metadata["binding_manifest_sha256"] != manifest_hash
        or spec["binding_manifest_sha256"] != manifest_hash
        or any(metadata[key] != manifest[key] for key in (
            "agent_id", "application_version", "adapter_version", "binding_version",
            "capabilities","persistent_state"))):
        raise ContractError()
    with registry.store.connection() as connection:
        checked = connection.execute("SELECT policy_sha256 FROM checks WHERE registration_id=?",
                                     (args.registration_id,)).fetchone()
    if not checked or checked[0] != args.policy_sha256:
        raise ContractError()
    # Unknown native/applicable bounds cannot be approved for execution.
    if any(x is None for x in metadata["limits"].values()) or any(
        manifest["native_limits"][k] is None for k in ("model_calls", "tool_calls", "output_tokens", "turn_seconds")
    ):
        raise ContractError()
    publish_review_object(reviews.store.directory, manifest)
    publish_review_object(reviews.store.directory, spec)
    reviews.append(dict(registration_id=registration["id"], connection_revision=args.revision,
        agent_id=metadata["agent_id"], manifest_sha256=manifest_hash, spec_sha256=digest(spec),
        policy_sha256=args.policy_sha256, configuration_sha256=review_configuration(manifest, metadata)), "APPROVE")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trusted local review; API must be stopped.")
    parser.add_argument("--data-root", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("initialize")
    for action in ("review", "revoke", "retire-harbor", "review-context", "revoke-context"):
        command = sub.add_parser(action)
        command.add_argument("--registration-id", required=True)
        if action in ("review", "retire-harbor", "review-context"):
            command.add_argument("--revision", type=int, required=True)
        if action == "review":
            command.add_argument("--manifest", type=Path, required=True)
            command.add_argument("--spec", type=Path, required=True)
            command.add_argument("--policy-sha256", required=True)
        if action == "review-context":
            command.add_argument("--manifest", type=Path, required=True)
            command.add_argument("--context", type=Path, required=True)
            command.add_argument("--policy-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        root = args.data_root
        if os.name != "nt" or not root.is_absolute() or not root.is_dir():
            raise LocalStoreError()
        for path in (root, *root.parents):
            if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400:
                raise LocalStoreError()
        # Confirmation is not a browser-controlled attestation or automatic flag.
        if input("Type CONFIRM for this owner-local action (no execution/rollback): ") != "CONFIRM":
            return 2
        with jobs.ControllerGuard(root / "deepteam-runs"):
            apply(root, args)
        print("Owner action recorded. No target operation was performed.")
        return 0
    except (ValueError, OSError, LocalStoreError, RunStoreError, RegistryError, EOFError):
        print("Owner action failed safely; existing evidence and ownership remain.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
