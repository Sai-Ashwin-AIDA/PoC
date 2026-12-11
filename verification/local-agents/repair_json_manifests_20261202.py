"""Reapprove the existing repair wheel for the reviewed strict-JSON design; no build/install."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
APPROVED = "acc8015745dd685a975fa28240cd8b4eeb169cad1f35f7b682471418c7c3aa2b"
ORIGINAL_MANIFEST = HERE / "shared-adapter-build-repairs-20261202.json"
ORIGINAL_MANIFEST_SHA = "113486ee1ac93f3f191ea4a92cacad127af88998e2c855299b39c8f4b1d047b2"
ORIGINAL_HELPER = HERE / "repair_manifests_20261202.py"
ORIGINAL_HELPER_SHA = "f97072f21604f7aee8dea3a2d8a6537a7753b53e5da81af2729aab04b1103b4b"
ORIGINAL_PIN = HERE / "repairs-20261202/deployment-pin.json"
ORIGINAL_PIN_SHA = "fa80bdacd97f0b4f1e842d063fc0ae881c32ea0a9dc2459f1a7577cfc0dc170d"
MANIFEST = HERE / "shared-adapter-build-repairs-json-20261202.json"
RECEIPT_ROOT = HERE / "repairs-json-20261202"

spec = importlib.util.spec_from_file_location("original_repair_manifests", ORIGINAL_HELPER)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.BUILD_MANIFEST = MANIFEST
original_source_files = base.source_files


def source_files():
    files = original_source_files()
    files[base.relative(__file__)] = base.sha(__file__)
    return dict(sorted(files.items()))


# Add this wrapper to both record and verification inventories, without
# removing any of the original design/source/wheel/install/static checks.
base.source_files = source_files


def history():
    base.require(base.sha(ORIGINAL_HELPER) == ORIGINAL_HELPER_SHA,
                 "Historical helper changed.")
    base.require(base.sha(ORIGINAL_MANIFEST) == ORIGINAL_MANIFEST_SHA,
                 "Historical build manifest changed.")
    base.require(base.sha(ORIGINAL_PIN) == ORIGINAL_PIN_SHA,
                 "Historical deployment pin changed.")
    base.checkout()
    base.preserved()
    base.design(APPROVED)


def reapprove(expected):
    base.require(expected == APPROVED, "Explicit reviewed strict-JSON design SHA256 required.")
    history()
    old = json.loads(ORIGINAL_MANIFEST.read_bytes())
    base.require(old["producer_source_files"] == base.producer_sources(),
                 "Producer changed; design-only reapproval cannot authorize a rebuild.")
    base.require(old["producer_source_tree_sha256"] == base.tree_digest(base.producer_sources()),
                 "Producer tree digest changed.")
    wheel = base.ROOT / old["wheel_path"]
    base.require(old["wheel_path"] == base.relative(base.DIST / base.WHEEL_NAME)
                 and base.sha(wheel) == old["wheel_sha256"]
                 and wheel.stat().st_size == old["wheel_bytes"],
                 "Existing repaired wheel changed.")
    base.verify_wheel(wheel, old["producer_source_files"])
    schemas = {p.name: base.sha(p) for p in sorted(
        (base.ROOT / "contracts/secmate-local-agent-http-v1").glob("*.schema.json"))}
    base.require(schemas == old["schemas"], "Producer contract schemas changed.")
    value = dict(old)
    value.update(
        status="LOCAL_EXISTING_REPAIR_WHEEL_REAPPROVED_DESIGN_ONLY_NOT_RELEASE_APPROVED",
        approved_blueprint_sha256=APPROVED,
        original_approved_blueprint_sha256=old["approved_blueprint_sha256"],
        original_build_manifest_path=base.relative(ORIGINAL_MANIFEST),
        original_build_manifest_sha256=ORIGINAL_MANIFEST_SHA,
        historical_deployment_pin_path=base.relative(ORIGINAL_PIN),
        historical_deployment_pin_sha256=ORIGINAL_PIN_SHA,
        reapproval_helper_sha256=base.sha(__file__),
        reapproved_utc=datetime.now(timezone.utc).isoformat(),
        rebuild_performed=False, installation_performed=False,
        harbor_lock_at_reapproval_sha256=base.sha(base.ROOT / "local-document-agent/uv.lock"),
        reapproval_scope=[
            "Same verified repaired producer wheel and producer source tree; no producer change.",
            "Reviewed strict derived Judge JSON schema with nvidia-only provider parameters.",
            "Shared all-request-byte sizing; no inference retry or profile fallback.",
            "Historical failed runs remain failed; no live acceptance claim.",
            "Final consumer source/static pin awaits parent native verification.",
        ])
    # Exclusive create: neither original nor new manifests may be overwritten.
    base.save(MANIFEST, value)
    base.reviewed_build(APPROVED)
    history()
    print(str(MANIFEST), base.sha(MANIFEST))


def verified(pin_path):
    history()
    base.require(Path(pin_path).resolve().parent == RECEIPT_ROOT,
                 "Use the new strict-JSON receipt directory.")
    return base.verified(pin_path)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "reapprove":
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("operation", choices=["reapprove"])
        parser.add_argument("--blueprint-sha256", required=True)
        args = parser.parse_args()
        reapprove(args.blueprint_sha256)
        return
    history()
    base.require(len(sys.argv) > 1 and sys.argv[1] in {
        "installed", "record", "verify", "service-receipt"},
        "Only reapprove/installed/record/verify/service-receipt supported; never rebuild/install.")
    if sys.argv[1] == "record":
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument("--receipt-root", required=True)
        args, _ = parser.parse_known_args(sys.argv[2:])
        base.require(Path(args.receipt_root).resolve() == RECEIPT_ROOT,
                     "Use the new strict-JSON receipt directory.")
    if sys.argv[1] in {"verify", "service-receipt"}:
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument("--pin", required=True)
        args, _ = parser.parse_known_args(sys.argv[2:])
        base.require(Path(args.pin).resolve().parent == RECEIPT_ROOT,
                     "Use the new strict-JSON receipt directory.")
    base.main()


if __name__ == "__main__":
    main()
