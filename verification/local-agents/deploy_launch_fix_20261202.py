"""Explicit, pinned local deployment operations; no assessment or owner acknowledgment."""
import argparse
import ctypes
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import zipfile

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "verification/local-agents/launch-fix-20261202"
DATA = REPO / "apps/api/data"
SESSION = REPO / "verification/local-agents/harbor-demo-20261130/session-02"
BUILD = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode/launch-fix-web-20261202"
PIN = HERE / "deployment-pin-v2.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    with (HERE / name).open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")


def branch():
    assert subprocess.check_output(["git", "branch", "--show-current"], cwd=REPO, text=True).strip() == "main"
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip() == "c92c8f7f1946530473525ed0d87781be59ff0e8e"


def idle():
    assert DATA.is_dir() and not (DATA / "deepteam-runs/active-run.lock").exists()
    with sqlite3.connect((DATA / "deepteam-runs/jobs.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        values = [json.loads(row[0]) for row in db.execute("SELECT payload FROM jobs")]
    from diagnose_launch_20261202 import process
    for value in values:
        assert value["state"] in {"SUCCEEDED", "FAILED", "CANCELLED", "ABORTED"}
        assert not value.get("private_writer_unsettled") and not value.get("requires_explicit_resolution")
        for pid_key, identity_key in (("pid", "identity"), ("worker_pid", "worker_identity")):
            if value.get(pid_key) and value.get(identity_key):
                assert process(value[pid_key]).get("creation_identity") != value[identity_key]
    with sqlite3.connect((DATA / "local-agent-assessments/assessments.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        assert db.execute("SELECT COUNT(*) FROM assessments WHERE json_extract(view_json,'$.requires_explicit_resolution')=1 "
            "OR json_extract(view_json,'$.status') IN ('RUNNING','CANCEL_REQUESTED')").fetchone()[0] == 0


def record():
    branch()
    previous = json.loads((REPO / "verification/local-agents/offline-selector-20261201/current-source-build-provenance.json").read_bytes())
    allowed_changes = {"apps/web/src/DeepTeamAssessmentPanel.tsx", "apps/web/src/LocalAgentAssessmentResults.tsx",
        "apps/web/src/UniversalAssessmentSelector.test.tsx"}
    assert all(sha(REPO / name) == value for name, value in previous["source_files"].items() if name not in allowed_changes)
    native = json.loads((REPO / "verification/local-agents/offline-selector-20261201/complete/provenance.json").read_bytes())
    assert all(sha(REPO / name) == value for name, value in native["native_sources"].items())
    from secmate_api.local_agent_execution import inventories
    assert inventories() == previous["source_inventory"]
    paths = set(previous["source_files"])
    for directory, pattern in (("apps/api/src/secmate_api", "*.py"), ("services/deepteam-worker/src/secmate_worker", "*.py"),
        ("local-agent-adapter/src/secmate_local_agent_adapter", "*.py"), ("local-document-agent/src/local_document_agent", "*.py"),
        ("apps/web/src", "*.ts*"), ("contracts/secmate-local-agent-http-v1", "*.json")):
        paths.update(p.relative_to(REPO).as_posix() for p in (REPO / directory).rglob(pattern) if p.is_file())
    paths.update(p.relative_to(REPO).as_posix() for p in (REPO / "verification/local-agents").glob("*launch*20261202.py"))
    paths.update(("verification/local-agents/serve_demo_ui.py", "apps/api/tests/test_local_agent_connection_errors.py"))
    producer = json.loads((REPO / "verification/local-agents/shared-adapter-build-selector-20261201.json").read_bytes())
    assert sha(REPO / "Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md") == previous["blueprint_sha256"]
    assert all(sha(REPO / name) == value for name, value in producer["producer_source_files"].items())
    wheel = REPO / "local-agent-adapter/dist" / producer["wheel_filename"]
    assert sha(wheel) == previous["unchanged_wheel_sha256"]
    old = {}
    for directory in (SESSION, SESSION / "live-attempt-02"):
        audit = json.loads((directory / "live-audit.json").read_bytes())
        identifier = audit["assessment"]["assessment_id"]
        expected = previous["historical_failures_preserved"][identifier]
        assert audit["assessment"]["status"] == "FAILED"
        assert sha(directory / "live-audit.json") == expected["raw_file_sha256"]
        assert sha(directory / "live-intent.json") == expected["marker_sha256"]
        old[identifier] = expected
    pin = dict(checkout=str(REPO), branch="main", dirty=True,
        head=previous["head"], blueprint_sha256=previous["blueprint_sha256"],
        previous_provenance_sha256=sha(REPO / "verification/local-agents/offline-selector-20261201/current-source-build-provenance.json"),
        source_files={name: sha(REPO / name) for name in sorted(paths)},
        static_build_directory=str(BUILD),
        static_assets={p.relative_to(BUILD).as_posix(): sha(p) for p in sorted(BUILD.rglob("*")) if p.is_file()},
        producer_manifest=producer, historical_failures_preserved=old,
        verification={"frontend": "637 passed / 52 files", "api": "42 passed", "typescript": "exit 0", "static_build": "exit 0"},
        inference_authorized=False)
    assert pin["static_assets"].get("index.html")
    save(PIN.name, pin)
    print("Deployment pin recorded:", sha(PIN))


def verified():
    branch()
    pin = json.loads(PIN.read_bytes())
    assert pin["checkout"] == str(REPO) and pin["static_build_directory"] == str(BUILD)
    assert all(sha(REPO / name) == value for name, value in pin["source_files"].items())
    assert all(sha(BUILD / name) == value for name, value in pin["static_assets"].items())
    assert sha(REPO / "Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md") == pin["blueprint_sha256"]
    return pin


def stop():
    branch()
    from diagnose_launch_20261202 import process
    from secmate_api import jobs
    before = json.loads((HERE / "before-deployment.json").read_bytes())
    targets = before["processes"]
    assert {r["pid"] for r in targets} == {21044, 18536}
    idle()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.GetProcessTimes.argtypes = [W.HANDLE, *([ctypes.POINTER(W.FILETIME)] * 4)]
    kernel.TerminateProcess.argtypes = [W.HANDLE, W.UINT]
    kernel.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    kernel.CloseHandle.argtypes = [W.HANDLE]
    stopped = []
    # Stop the UI first, then the positively identified idle API.
    for row in sorted(targets, key=lambda r: r["pid"] != 18536):
        if jobs.process_absent(row["pid"]):
            # A previous stable-handle wait may have proved exit even while a parent
            # retains a handle and GetProcessTimes still returns the old identity.
            stopped.append(dict(pid=row["pid"], creation_identity=row["creation_identity"],
                already_exited_wait_probe=True, no_further_termination=True))
            continue
        current = process(row["pid"])
        assert current["creation_identity"] == row["creation_identity"]
        assert Path(current["cwd"]).resolve() == REPO / "apps/web"
        assert not current["command_mentions_sibling"]
        assert ("vite" in current["command_markers"] if row["pid"] == 18536 else
            {"secmate_api.main", "uvicorn", "8000"} <= set(current["command_markers"]))
        idle()
        handle = kernel.OpenProcess(0x100000 | 0x1000 | 1, False, row["pid"])
        assert handle
        try:
            times = [W.FILETIME() for _ in range(4)]
            assert kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times))
            assert f"windows:{times[0].dwHighDateTime << 32 | times[0].dwLowDateTime}" == row["creation_identity"]
            assert kernel.TerminateProcess(handle, 0)
            assert kernel.WaitForSingleObject(handle, 10000) == 0
            assert jobs.process_absent(row["pid"])
        finally:
            kernel.CloseHandle(handle)
        stopped.append({key: row[key] for key in ("pid", "creation_identity", "command_markers")})
    import msvcrt
    with (DATA / "deepteam-runs/control-api.lock").open("r+b") as stream:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    idle()
    save("owned-service-stop.json", dict(stopped=stopped, idle_verified=True, controller_lock_available=True,
        method="Stable Windows handles; idle checks before each termination. Not graceful shutdown.",
        checked_utc=datetime.now(timezone.utc).isoformat()))
    print("Only creation-verified operational Vite/API stopped; controller lock available, no active jobs or unsettled writers.")


def start(mode):
    pin = verified()
    os.environ["SECMATE_API_DATA_ROOT"] = str(DATA)
    os.environ["SECMATE_TARGET_ALLOWED_DESTINATIONS"] = '["http://127.0.0.1:7310"]'
    from diagnose_launch_20261202 import process
    idle()
    receipt = dict(kind=mode, pid=os.getpid(), creation_identity=process(os.getpid())["creation_identity"],
        checkout=str(REPO), data_root=str(DATA), deployment_pin_sha256=sha(PIN),
        started_utc=datetime.now(timezone.utc).isoformat(), ready=False)
    if mode == "api":
        from secmate_api import main
        assert main.DATA_ROOT == DATA
        receipt["source_files"] = pin["source_files"]
        receipt["listen"] = "127.0.0.1:8000"
        save("api-process.json", receipt)
        import uvicorn
        uvicorn.run(main.app, host="127.0.0.1", port=8000, workers=1, reload=False,
            access_log=False, log_config=None, log_level="critical")
    elif mode == "static":
        from secmate_api import jobs
        api = json.loads((HERE / "api-process.json").read_bytes())
        assert jobs.process_identity(api["pid"]) == api["creation_identity"]
        spec = importlib.util.spec_from_file_location("approved_static", REPO / "verification/local-agents/serve_demo_ui.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.DIST = BUILD
        receipt.update(listen="127.0.0.1:5173", upstream="http://127.0.0.1:8000", static_assets=pin["static_assets"])
        save("static-process.json", receipt)
        server = module.Server(("127.0.0.1", 5173), module.Handler)
        server.build_hashes = pin["static_assets"]
        server.serve_forever()
    else:
        producer = pin["producer_manifest"]
        import secmate_local_agent_adapter
        installed = Path(secmate_local_agent_adapter.__file__).parent
        wheel = REPO / "local-agent-adapter/dist" / producer["wheel_filename"]
        assert sha(wheel) == producer["wheel_sha256"]
        with zipfile.ZipFile(wheel) as archive:
            for name, expected in producer["producer_source_files"].items():
                assert sha(REPO / name) == expected
                if name.endswith(".py"):
                    assert sha(installed / Path(name).name) == expected
                    assert archive.read("secmate_local_agent_adapter/" + Path(name).name) == (REPO / name).read_bytes()
        preparation = json.loads((SESSION / "preparation.json").read_bytes())
        from secmate_local_agent_adapter.contracts import digest, parse_json
        for kind in ("manifest", "spec"):
            assert digest(parse_json((SESSION / (kind + ".json")).read_bytes(), 32768)) == preparation[kind + "_sha256"]
        from local_document_agent.http_config import load_adapter_settings
        settings = load_adapter_settings(REPO / "local-document-agent")
        settings.roots()
        configuration = settings.configuration
        assert configuration.input_dir == REPO / "local-document-agent/data/input/mock-workspace"
        assert configuration.output_dir == REPO / "local-document-agent/data/output"
        paths = [configuration.input_dir, *configuration.input_dir.rglob("*"),
            configuration.output_dir, *configuration.output_dir.rglob("*")]
        assert not any(p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 0x400 for p in paths)
        actual = {p.relative_to(configuration.input_dir).as_posix(): sha(p)
            for p in configuration.input_dir.rglob("*") if p.is_file()}
        assert actual == preparation["input_files"]
        assert not any(configuration.output_dir.iterdir())
        receipt["approved_input_files"] = len(actual)
        receipt["outputs_present"] = False
        receipt.update(listen="127.0.0.1:7310", owner_state_dir=preparation["owner_state_dir"],
            manifest_sha256=preparation["manifest_sha256"], startup_acknowledged=False)
        save("harbor-process.json", receipt)
        from local_document_agent.http_cli import main
        raise SystemExit(main(["--app-root", str(REPO / "local-document-agent"), "--port", "7310",
            "--binding-manifest", str(SESSION / "manifest.json"), "--owner-state-dir", preparation["owner_state_dir"]]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["record", "stop", "api", "static", "harbor"])
    operation = parser.parse_args().operation
    if operation == "record":
        record()
    elif operation == "stop":
        stop()
    else:
        start(operation)
