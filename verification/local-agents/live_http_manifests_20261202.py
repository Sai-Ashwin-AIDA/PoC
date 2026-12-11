"""Additive existing-wheel approval for the reviewed live-HTTP/purge design; no build/install."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
APPROVED = "dea8d707a18114821d05a63ab2099b947a1b64271dc1dc00e24f47b10fa0342e"
ORIGINAL_HELPER = HERE / "repair_manifests_20261202.py"
ORIGINAL_MANIFEST = HERE / "shared-adapter-build-repairs-20261202.json"
PREVIOUS_MANIFEST = HERE / "shared-adapter-build-repairs-json-20261202.json"
MANIFEST = HERE / "shared-adapter-build-live-http-20261202.json"
RECEIPT_ROOT = HERE / "live-http-fix-20261202"
LOCK_SHA = "f70aef0d1d21f889c18d3977ff2196e287a7d878826d604aabf5a93246701706"
HISTORY = {
    "repair_manifests_20261202.py":
        "f97072f21604f7aee8dea3a2d8a6537a7753b53e5da81af2729aab04b1103b4b",
    "repair_json_manifests_20261202.py":
        "34c2d88bab8a94562067c8a6963e08cde862324e1c81138ba48421a8f1cdfd58",
    "shared-adapter-build-repairs-20261202.json":
        "113486ee1ac93f3f191ea4a92cacad127af88998e2c855299b39c8f4b1d047b2",
    "shared-adapter-build-repairs-json-20261202.json":
        "da8266650285fabf780276bc88837e21256f804e22746b25edbcc938aa6c4084",
    "repairs-20261202/deployment-pin.json":
        "fa80bdacd97f0b4f1e842d063fc0ae881c32ea0a9dc2459f1a7577cfc0dc170d",
    "repairs-json-20261202/deployment-pin.json":
        "0065863a648fe23ad3914ec9d1529ad3c9456bd37ec0442de3100f8b7d126568",
}

spec = importlib.util.spec_from_file_location("original_live_http_manifests", ORIGINAL_HELPER)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.BUILD_MANIFEST = MANIFEST
original_source_files = base.source_files


def source_files():
    files = original_source_files()
    for path in (Path(__file__), HERE / "repair_json_manifests_20261202.py"):
        files[base.relative(path)] = base.sha(path)
    return dict(sorted(files.items()))


base.source_files = source_files


def history():
    for name, expected in HISTORY.items():
        base.require(base.sha(HERE / name) == expected, "Historical artifact changed: " + name)
    base.checkout()
    base.preserved()
    base.design(APPROVED)
    base.require(base.sha(base.ROOT / "local-document-agent/uv.lock") == LOCK_SHA,
                 "Harbor lock changed; design-only reapproval requires unchanged lock.")


def reapprove(expected):
    base.require(expected == APPROVED, "Explicit approved live-HTTP design SHA256 required.")
    history()
    original = json.loads(ORIGINAL_MANIFEST.read_bytes())
    previous = json.loads(PREVIOUS_MANIFEST.read_bytes())
    for key in ("producer_source_files", "producer_source_tree_sha256",
                "wheel_path", "wheel_sha256", "wheel_bytes", "schemas"):
        base.require(previous[key] == original[key], "Prior producer approval differs: " + key)
    base.require(original["producer_source_files"] == base.producer_sources(),
                 "Producer changed; no rebuild is authorized.")
    base.require(original["producer_source_tree_sha256"] == base.tree_digest(base.producer_sources()),
                 "Producer tree digest changed.")
    wheel = base.ROOT / original["wheel_path"]
    base.require(original["wheel_path"] == base.relative(base.DIST / base.WHEEL_NAME)
                 and base.sha(wheel) == original["wheel_sha256"]
                 and wheel.stat().st_size == original["wheel_bytes"], "Repair wheel changed.")
    base.verify_wheel(wheel, original["producer_source_files"])
    schemas = {p.name: base.sha(p) for p in sorted(
        (base.ROOT / "contracts/secmate-local-agent-http-v1").glob("*.schema.json"))}
    base.require(schemas == original["schemas"], "Producer contract schemas changed.")
    value = dict(original)
    value.update(
        status="LOCAL_EXISTING_REPAIR_WHEEL_LIVE_HTTP_DESIGN_REAPPROVAL_NOT_RELEASE_APPROVED",
        approved_blueprint_sha256=APPROVED,
        original_approved_blueprint_sha256=original["approved_blueprint_sha256"],
        original_build_manifest_path=base.relative(ORIGINAL_MANIFEST),
        original_build_manifest_sha256=HISTORY[ORIGINAL_MANIFEST.name],
        previous_design_manifest_path=base.relative(PREVIOUS_MANIFEST),
        previous_design_manifest_sha256=HISTORY[PREVIOUS_MANIFEST.name],
        historical_artifacts={base.relative(HERE / name): digest for name, digest in HISTORY.items()},
        reapproval_helper_sha256=base.sha(__file__),
        reapproved_utc=datetime.now(timezone.utc).isoformat(),
        rebuild_performed=False, installation_performed=False,
        harbor_lock_at_reapproval_sha256=LOCK_SHA,
        reapproval_scope=[
            "Same producer source, schemas, lock and repaired wheel; no rebuild or reinstall.",
            "Reviewed Nvidia wire schema omits only uniqueItems; host schema and duplicate checks remain.",
            "Trusted wire citation enum derives from the actual full allowed citation set.",
            "HTTP 400 maps to safe HTTP_BAD_REQUEST; no inference retry or profile fallback.",
            "Human-approved purge is parent-performed; minimal deletion/accepted-intent tombstones remain.",
            "PURGED_ASSESSMENT public view and audit 410; no API deletion operation.",
            "Client pending markers retained; intent review uses minimal proof.",
            "No real Judgment or live acceptance claim from fictional probe responses.",
            "Final consumer source/static pin awaits parent tests and a fresh frontend build.",
        ])
    base.save(MANIFEST, value)
    base.reviewed_build(APPROVED)
    history()
    print(str(MANIFEST), base.sha(MANIFEST))


def verified(pin_path):
    history()
    base.require(Path(pin_path).resolve().parent == RECEIPT_ROOT,
                 "Use the new live-HTTP receipt directory.")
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
        "Only reapprove/installed/record/verify/service-receipt supported; no build/install.")
    if sys.argv[1] == "record":
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument("--receipt-root", required=True)
        args, _ = parser.parse_known_args(sys.argv[2:])
        base.require(Path(args.receipt_root).resolve() == RECEIPT_ROOT,
                     "Use the new live-HTTP receipt directory.")
    if sys.argv[1] in {"verify", "service-receipt"}:
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument("--pin", required=True)
        args, _ = parser.parse_known_args(sys.argv[2:])
        base.require(Path(args.pin).resolve().parent == RECEIPT_ROOT,
                     "Use the new live-HTTP receipt directory.")
    base.main()


if __name__ == "__main__":
    main()
