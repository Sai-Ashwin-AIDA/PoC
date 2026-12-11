"""Explicit local repair packaging/receipts only; never installs or starts services."""

import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import re
import socket
import sys
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HEAD = "c92c8f7f1946530473525ed0d87781be59ff0e8e"
BLUEPRINT = ROOT / "Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md"
PACKAGE = ROOT / "local-agent-adapter"
DIST = PACKAGE / "dist/repairs-20261202"
WHEEL_NAME = "secmate_local_agent_adapter-0.1.0-py3-none-any.whl"
OLD_WHEEL = PACKAGE / "dist" / WHEEL_NAME
OLD_SHA = "6afd792a99b3023eebcb6d5b329c504e69ec001d5c3f3081567aebb40b955e58"
BUILD_MANIFEST = ROOT / "verification/local-agents/shared-adapter-build-repairs-20261202.json"
BUILD_DEPS = {
    "hatchling": "1.27.0", "packaging": "26.3", "pathspec": "1.1.1",
    "pluggy": "1.7.0", "trove-classifiers": "2026.9.21.13",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def relative(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + "\n")


def checkout():
    # Read only Git identity metadata; never invoke Git or inspect the worktree diff.
    git = ROOT / ".git"
    require((git / "HEAD").read_text().strip() == "ref: refs/heads/main",
            "Expected the exact main checkout.")
    ref = git / "refs/heads/main"
    if ref.exists():
        head = ref.read_text().strip()
    else:
        refs = [line.split() for line in (git / "packed-refs").read_text().splitlines()
                if line and not line.startswith(("#", "^"))]
        head = dict((name, commit) for commit, name in refs).get("refs/heads/main")
    require(head == HEAD, "Unexpected HEAD; no repair receipt permitted.")


def design(expected):
    require(re.fullmatch(r"[0-9a-f]{64}", expected) is not None,
            "An explicit reviewed lowercase blueprint SHA256 is required.")
    require(sha(BLUEPRINT) == expected, "Reviewed blueprint changed.")


def preserved():
    require(OLD_WHEEL.stat().st_size == 30004 and sha(OLD_WHEEL) == OLD_SHA,
            "Historical wheel changed.")


def producer_sources():
    paths = [PACKAGE / "pyproject.toml"]
    paths.extend(sorted((PACKAGE / "src/secmate_local_agent_adapter").rglob("*.py")))
    require(len(paths) > 1, "Producer source tree is empty.")
    return {relative(path): sha(path) for path in paths}


def tree_digest(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True,
                                    separators=(",", ":")).encode("ascii")).hexdigest()


def verify_wheel(wheel, sources):
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate wheel member.")
        require(all(not name.startswith("/") and "\\" not in name
                    and ".." not in name.split("/") for name in names), "Unsafe wheel member.")
        require(all(name.startswith(("secmate_local_agent_adapter/",
                                     "secmate_local_agent_adapter-0.1.0.dist-info/"))
                    for name in names), "Unexpected wheel payload namespace.")
        metadata = archive.read("secmate_local_agent_adapter-0.1.0.dist-info/METADATA")
        require(b"\nVersion: 0.1.0\n" in metadata, "Unexpected package version.")
        expected = {}
        for name, digest in sources.items():
            require(sha(ROOT / name) == digest, "Producer source changed: " + name)
            if name.endswith(".py"):
                member = Path(name).relative_to("local-agent-adapter/src").as_posix()
                expected[member] = digest
                require(archive.read(member) == (ROOT / name).read_bytes(),
                        "Wheel/source mismatch: " + member)
        require({name for name in names if name.startswith("secmate_local_agent_adapter/")}
                == set(expected), "Unexpected or missing producer package member.")
        record_name = "secmate_local_agent_adapter-0.1.0.dist-info/RECORD"
        rows = list(csv.reader(io.StringIO(archive.read(record_name).decode("utf-8"))))
        require(len(rows) == len(names) and {r[0] for r in rows} == set(names),
                "Incomplete wheel RECORD.")
        for name, digest, size in rows:
            if name == record_name:
                require(not digest and not size, "Invalid RECORD self entry.")
                continue
            raw = archive.read(name)
            encoded = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode()
            require(digest == "sha256=" + encoded and size == str(len(raw)),
                    "Invalid wheel RECORD digest: " + name)


def build(args):
    require(args.source_settled, "Parent source-settled approval is required.")
    checkout()
    design(args.blueprint_sha256)
    preserved()
    require(not BUILD_MANIFEST.exists(), "Preserve the existing repair build manifest.")
    require(sys.version_info[:2] == (3, 12), "Use the approved Python 3.12 build environment.")
    versions = {name: importlib.metadata.version(name) for name in BUILD_DEPS}
    require(versions == BUILD_DEPS, "Build dependencies differ; do not upgrade/download.")
    expected_python = (Path(os.environ["LOCALAPPDATA"]) /
                      "Temp/opencode/secmate-universal-build/build-env/Scripts/python.exe")
    require(Path(sys.executable).resolve() == expected_python.resolve(),
            "Use the approved disposable offline build environment.")
    before = producer_sources()
    DIST.mkdir(exist_ok=False)

    def deny(*unused, **kwargs):
        raise RuntimeError("Network disabled during local repair build.")

    previous = Path.cwd()
    try:
        os.chdir(PACKAGE)
        with patch.object(socket.socket, "connect", deny), \
                patch.object(socket.socket, "sendto", deny), \
                patch.object(socket, "getaddrinfo", deny):
            from hatchling.build import build_wheel
            filename = build_wheel(str(DIST))
        require(filename == WHEEL_NAME, "Unexpected built wheel name.")
        require(producer_sources() == before, "Producer changed during build.")
        design(args.blueprint_sha256)
        verify_wheel(DIST / filename, before)
    finally:
        os.chdir(previous)
        preserved()
    value = dict(
        status="LOCAL_BUILD_VERIFICATION_ONLY_NOT_RELEASE_APPROVED",
        source_commit=HEAD, checkout=str(ROOT), branch="main", dirty=True,
        approved_blueprint_sha256=args.blueprint_sha256,
        wheel_path=relative(DIST / filename), wheel_filename=filename,
        wheel_sha256=sha(DIST / filename), wheel_bytes=(DIST / filename).stat().st_size,
        producer_source_files=before, producer_source_tree_sha256=tree_digest(before),
        schemas={p.name: sha(p) for p in sorted(
            (ROOT / "contracts/secmate-local-agent-http-v1").glob("*.schema.json"))},
        harbor_lock_at_build_sha256=sha(ROOT / "local-document-agent/uv.lock"),
        build_dependencies=versions, build_python=str(Path(sys.executable).resolve()),
        build_helper_sha256=sha(__file__), historical_wheel_sha256=OLD_SHA,
        network_disabled=True, installation_performed=False,
        limitations=["Dirty same-version local repair build; not a release or distribution approval.",
                     "Harbor lock at build is historical; final deployment pins the later lock separately.",
                     "No service start, provider call, assessment, or live acceptance proof."])
    save(BUILD_MANIFEST, value)
    print(str(BUILD_MANIFEST), sha(BUILD_MANIFEST))


def reviewed_build(expected):
    checkout()
    design(expected)
    preserved()
    value = json.loads(BUILD_MANIFEST.read_bytes())
    require(value["approved_blueprint_sha256"] == expected, "Build design mismatch.")
    require(value["wheel_path"] == relative(DIST / WHEEL_NAME), "Unreviewed repair wheel path.")
    wheel = ROOT / value["wheel_path"]
    require(sha(wheel) == value["wheel_sha256"]
            and wheel.stat().st_size == value["wheel_bytes"], "Repair wheel changed.")
    require(value["producer_source_files"] == producer_sources(), "Producer source changed.")
    require(value["producer_source_tree_sha256"] == tree_digest(producer_sources()),
            "Producer tree digest mismatch.")
    verify_wheel(wheel, value["producer_source_files"])
    return value


def installed_payload(site_packages, expected):
    value = reviewed_build(expected)
    site = Path(site_packages).resolve()
    require(site.is_dir(), "Explicit installed site-packages directory required.")
    members = {}
    with zipfile.ZipFile(ROOT / value["wheel_path"]) as archive:
        for name in archive.namelist():
            # Installers rewrite RECORD and add direct_url/INSTALLER/entry points.
            # All original package, metadata, WHEEL, and license bytes must agree.
            if name.endswith("/RECORD"):
                continue
            path = site / name
            require(path.is_file() and not path.is_symlink()
                    and path.read_bytes() == archive.read(name),
                    "Installed wheel payload differs: " + name)
            members[name] = sha(path)
    expected_py = {name for name in members if name.startswith("secmate_local_agent_adapter/")}
    actual_py = {(p.relative_to(site).as_posix()) for p in
                 (site / "secmate_local_agent_adapter").rglob("*.py")}
    require(actual_py == expected_py, "Extra or missing installed producer Python sources.")
    return dict(site_packages=str(site), wheel_path=value["wheel_path"],
                wheel_sha256=value["wheel_sha256"], installed_payload_members=members,
                verification="Original wheel payload byte equality; installer-generated RECORD excluded.")


def hashed_tree(directory):
    directory = Path(directory).resolve()
    require(directory.is_dir(), "Missing tree: " + str(directory))
    result = {}
    for path in sorted(directory.rglob("*")):
        require(not path.is_symlink() and not (
            getattr(path.lstat(), "st_file_attributes", 0) & 0x400), "Linked/reparse build tree.")
        if path.is_file():
            result[path.relative_to(directory).as_posix()] = sha(path)
    require(result, "Empty tree.")
    return result


def source_files():
    paths = {BLUEPRINT, Path(__file__).resolve(),
             Path(__file__).with_name("test_repair_manifests_20261202.py"),
             PACKAGE / "build_manifest.py",
             ROOT / "apps/api/LOCAL_AGENTS.md",
             ROOT / "services/deepteam-worker/tests/universal_harbor_fixture.py"}
    for directory, patterns in (
        ("apps/api/src", ("*.py",)), ("apps/api/tests", ("*.py",)),
        ("services/deepteam-worker/src", ("*.py",)),
        ("services/deepteam-worker/tests", ("*.py",)),
        ("local-agent-adapter/src", ("*.py",)), ("local-agent-adapter/tests", ("*.py",)),
        ("local-document-agent/src", ("*.py",)), ("local-document-agent/tests", ("*.py",)),
        ("apps/web/src", ("*.ts", "*.tsx", "*.css")),
        ("contracts/secmate-local-agent-http-v1", ("*.json",)),
    ):
        for pattern in patterns:
            paths.update((ROOT / directory).rglob(pattern))
    for directory in ("apps/api", "services/deepteam-worker", "local-agent-adapter",
                      "local-document-agent", "apps/web"):
        for name in ("pyproject.toml", "uv.lock", "package.json", "package-lock.json",
                     "tsconfig.json", "vite.config.ts"):
            path = ROOT / directory / name
            if path.is_file():
                paths.add(path)
    return {relative(path): sha(path) for path in sorted(paths)}


def record(args):
    require(args.source_settled, "Parent source-settled approval is required.")
    producer = reviewed_build(args.blueprint_sha256)
    static = Path(args.static_build).resolve()
    static.relative_to(Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode")
    assets = hashed_tree(static)
    require("index.html" in assets, "Missing static index.html.")
    receipt_root = Path(args.receipt_root).resolve()
    receipt_root.relative_to(ROOT / "verification/local-agents")
    installation = installed_payload(args.installed_site_packages, args.blueprint_sha256)
    value = dict(status="LOCAL_REPAIR_SOURCE_DESIGN_STATIC_PIN_NOT_LIVE_ACCEPTANCE",
                 checkout=str(ROOT), branch="main", head=HEAD, dirty=True,
                 blueprint_sha256=args.blueprint_sha256, source_files=source_files(),
                 producer_manifest=producer, producer_manifest_path=relative(BUILD_MANIFEST),
                 producer_manifest_sha256=sha(BUILD_MANIFEST),
                 static_build_directory=str(static), static_assets=assets,
                 installed_artifact=installation, service_receipt_root=str(receipt_root),
                 inference_authorized=False, services_started=False,
                 created_utc=datetime.now(timezone.utc).isoformat())
    save(receipt_root / "deployment-pin.json", value)
    print(str(receipt_root / "deployment-pin.json"), sha(receipt_root / "deployment-pin.json"))


def verified(pin_path):
    pin_path = Path(pin_path).resolve()
    value = json.loads(pin_path.read_bytes())
    reviewed_build(value["blueprint_sha256"])
    require(value["checkout"] == str(ROOT) and value["head"] == HEAD
            and value["branch"] == "main", "Deployment checkout identity changed.")
    require(value["service_receipt_root"] == str(pin_path.parent), "Receipt root mismatch.")
    require(value["source_files"] == source_files(), "Source pin changed.")
    require(value["producer_manifest_sha256"] == sha(BUILD_MANIFEST)
            and value["producer_manifest"] == json.loads(BUILD_MANIFEST.read_bytes()),
            "Build manifest changed.")
    require(value["static_assets"] == hashed_tree(value["static_build_directory"]),
            "Static assets changed.")
    require(value["installed_artifact"] == installed_payload(
        value["installed_artifact"]["site_packages"], value["blueprint_sha256"]),
        "Installed payload changed.")
    return value


def service_receipt(args):
    pin = verified(args.pin)
    # Supplied by the parent after its independent process/start/readiness checks.
    # This helper cannot infer readiness or prove a process identity is still live.
    require(args.pid > 0 and args.creation_identity and args.listen.startswith("127.0.0.1:"),
            "Explicit local service process identity/listener required.")
    value = dict(kind=args.service, pid=args.pid, creation_identity=args.creation_identity,
                 listen=args.listen, checkout=str(ROOT), deployment_pin_sha256=sha(args.pin),
                 service_receipt_root=pin["service_receipt_root"],
                 wheel_path=pin["producer_manifest"]["wheel_path"],
                 wheel_sha256=pin["producer_manifest"]["wheel_sha256"],
                 static_build_directory=pin["static_build_directory"],
                 ready=False, evidence="Parent-supplied identity; no independent liveness/readiness claim.",
                 recorded_utc=datetime.now(timezone.utc).isoformat())
    save(Path(pin["service_receipt_root"]) / (args.service + "-process.json"), value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    for name in ("build", "record", "installed"):
        command = commands.add_parser(name)
        command.add_argument("--blueprint-sha256", required=True)
        if name in ("build", "record"):
            command.add_argument("--source-settled", action="store_true")
        if name in ("record", "installed"):
            command.add_argument("--installed-site-packages", required=True)
        if name == "record":
            command.add_argument("--static-build", required=True)
            command.add_argument("--receipt-root", required=True)
    command = commands.add_parser("verify")
    command.add_argument("--pin", required=True)
    command = commands.add_parser("service-receipt")
    command.add_argument("--pin", required=True)
    command.add_argument("--service", choices=("api", "harbor", "static"), required=True)
    command.add_argument("--pid", type=int, required=True)
    command.add_argument("--creation-identity", required=True)
    command.add_argument("--listen", required=True)
    args = parser.parse_args()
    if args.operation == "build":
        build(args)
    elif args.operation == "record":
        record(args)
    elif args.operation == "verify":
        verified(args.pin)
        print("Source/design/wheel/installed/static pin verified; no liveness claim.")
    elif args.operation == "installed":
        print(json.dumps(installed_payload(args.installed_site_packages,
                                          args.blueprint_sha256), sort_keys=True, indent=2))
    else:
        service_receipt(args)


if __name__ == "__main__":
    main()
