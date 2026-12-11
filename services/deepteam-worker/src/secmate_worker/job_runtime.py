"""Attempt-specific provider start gate and independent worker lease watchdog.

Uses stdlib only. Invoked by the API as the outer runner for existing worker CLIs.
It never retries a provider call. Its only control-database mutation is sealing
its own authorized completion; it cannot publish runs or release ownership.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
import runpy
import sqlite3
import sys
import threading
import time
from pathlib import Path
from uuid import UUID

_inputs = {}
_connected_intent = None
_connected_target_run = None
_registered_v2_private = None
_registered_v2_frozen = None


def read_frozen(path):
    path = Path(path)
    if "SECMATE_JOB_ID" not in os.environ:
        return path.read_bytes()
    value = _inputs.get(path.resolve())
    if value is None:
        raise RuntimeError("Input was not sealed by the durable worker gate")
    return value


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def identity():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, *([ctypes.POINTER(wintypes.FILETIME)] * 4)]
        values = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(ctypes.byref(value) for value in values)):
            raise RuntimeError("Worker identity unavailable")
        return f"windows:{values[0].dwHighDateTime << 32 | values[0].dwLowDateTime}"
    stat = Path("/proc/self/stat").read_text()
    started = stat[stat.rindex(")") + 2:].split()[19]
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return f"linux:{boot}:{started}"


def job():
    path = Path(os.environ["SECMATE_JOB_DB"])
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        row = connection.execute("SELECT payload FROM jobs WHERE job_id=?", (os.environ["SECMATE_JOB_ID"],)).fetchone()
        if row is None:
            raise RuntimeError("Job disappeared")
        value = json.loads(row[0])
        if value["token"] != int(os.environ["SECMATE_JOB_FENCE"]):
            raise RuntimeError("Stale worker token")
        return value
    finally:
        connection.close()


def require_permission(operation="PROVIDER", remote_run_id=None):
    global _registered_v2_frozen
    if "SECMATE_JOB_ID" not in os.environ:
        return
    value = job()
    # The API and worker can run different Python versions. On Windows their
    # monotonic() epochs differ; perf_counter() shares QueryPerformanceCounter.
    remaining = value.get("lease_monotonic_until", 0) - time.perf_counter()
    base_invalid = (
        value.get("lease_clock") != "perf_counter" or value["state"] != "RUNNING"
        or not value["authorized"] or not 0 <= remaining <= 60
        or value.get("worker_pid") != os.getpid() or value.get("worker_identity") != identity()
    )
    if base_invalid:
        raise RuntimeError("Durable worker authorization expired or was revoked")
    if value.get("kind") == "REGISTERED_V2_PATH":
        if operation not in {"PROVIDER", "WATCHDOG", "CAPTURE", "CAPTURE_SEAL",
                             "TARGET_METADATA", "TARGET_SUBMIT", "TARGET_CANCEL", "TARGET_POLL"}:
            raise RuntimeError("Registered v2 operation is not authorized")
        connection = sqlite3.connect(Path(os.environ["SECMATE_JOB_DB"]).as_uri() + "?mode=ro",
                                     uri=True, timeout=5)
        try:
            verified_key = (value["job_id"], value["token"], value.get("v2_frozen_sha256"))
            payload_column = "frozen_json" if _registered_v2_frozen is None else "NULL"
            row = connection.execute(
                "SELECT state,deadline,cancelled," + payload_column + ",frozen_sha256 FROM local_agent_v2_holds "
                "WHERE campaign_id=? AND fence=?",
                (value.get("v2_campaign_id"), value.get("v2_fence"))).fetchone()
        finally:
            connection.close()
        if (row is None or row[0] != "ACTIVE" or row[2] or value["cancel_requested"] or
                not 0 < row[1] - time.perf_counter() <= 450 or
                row[1] != value.get("pipeline_deadline_perf_counter") or
                row[4] != value.get("v2_frozen_sha256")):
            raise RuntimeError("Registered v2 global owner is revoked, changed or UNKNOWN")
        if _registered_v2_frozen is None:
            if hashlib.sha256(row[3].encode("ascii")).hexdigest() != row[4]:
                raise RuntimeError("Registered v2 frozen owner payload changed")
            original = json.loads(row[3])
            _registered_v2_frozen = (verified_key, original["started_perf_counter"] + original["active_window_seconds"])
        if _registered_v2_frozen[0] != verified_key or time.perf_counter() >= _registered_v2_frozen[1]:
            raise RuntimeError("Registered v2 original active window expired or changed")
        if operation not in {"WATCHDOG", "CAPTURE"} and _registered_v2_private is None:
            raise RuntimeError("Registered v2 private handoff is not authorized")
        return
    if value.get("kind") not in {"CONNECTED_TARGET", "CONNECTED_JUDGE", "LOCAL_AGENT_TARGET", "LOCAL_AGENT_JUDGE"}:
        if value["cancel_requested"]:
            raise RuntimeError("Durable worker authorization expired or was revoked")
        return
    pipeline = value.get("pipeline_deadline_perf_counter", 0) - time.perf_counter()
    ceiling = 450 if value["kind"].startswith("LOCAL_AGENT_") else 480
    if not math.isfinite(pipeline) or not 0 < pipeline <= ceiling:
        raise RuntimeError("Connected pipeline authorization expired")
    allowed = {"PROVIDER", "WATCHDOG", "CAPTURE", "CAPTURE_SEAL"}
    if value["kind"] in {"CONNECTED_TARGET", "LOCAL_AGENT_TARGET"}:
        allowed |= {"TARGET_METADATA", "TARGET_SUBMIT", "TARGET_CANCEL", "TARGET_POLL"}
    if operation not in allowed:
        raise RuntimeError("Connected operation is not authorized")
    if value["cancel_requested"]:
        cleanup = value.get("cleanup_deadline_perf_counter", 0) - time.perf_counter()
        if (
            value["kind"] not in {"CONNECTED_TARGET", "LOCAL_AGENT_TARGET"} or not math.isfinite(cleanup) or not 0 < cleanup <= 20
            or operation not in {"WATCHDOG", "CAPTURE", "CAPTURE_SEAL", "TARGET_CANCEL", "TARGET_POLL"}
        ):
            raise RuntimeError("Connected cleanup authorization expired or operation denied")
    owned = _local_target_run if value["kind"].startswith("LOCAL_AGENT_") else _connected_target_run
    if operation in {"TARGET_CANCEL", "TARGET_POLL"} and (owned is None or remote_run_id != owned):
        raise RuntimeError("Connected cleanup requires the exact owned target run")


def bind_registered_v2_private(binding):
    """One-shot own-code binding, after bounded frame validation/DPAPI recovery."""
    global _registered_v2_private
    require_permission("WATCHDOG")
    value = job()
    expected = {key: value[key] for key in (
        "job_id", "token", "worker_pid", "worker_identity", "v2_campaign_id", "v2_fence")}
    expected["frozen_sha256"] = value["v2_frozen_sha256"]
    if (value["kind"] != "REGISTERED_V2_PATH" or _registered_v2_private is not None or
            any(binding.get(key) != item for key, item in expected.items())):
        raise RuntimeError("Registered v2 private handoff binding changed or was replayed")
    _registered_v2_private = dict(binding)


def bind_connected_submission(adapter_instance_id, submission_id, request_sha256):
    """Freeze one nonsecret intent before transmission, within the actual gate."""
    global _connected_intent
    require_permission("TARGET_SUBMIT")
    value = job()
    public = [
        json.loads(data) for data in _inputs.values()
        if json.loads(data).get("schema_version") == "connected-assessment-input-v1"
    ]
    if value.get("kind") != "CONNECTED_TARGET" or len(public) != 1 or _connected_intent is not None:
        raise RuntimeError("Connected submission binding is unavailable")
    frozen = public[0]
    if (
        frozen.get("run_id") != value["run_id"] or frozen.get("submission_id") != submission_id
        or str(UUID(adapter_instance_id)) != adapter_instance_id or str(UUID(submission_id)) != submission_id
        or type(request_sha256) is not str or len(request_sha256) != 64
        or any(char not in "0123456789abcdef" for char in request_sha256)
    ):
        raise RuntimeError("Connected submission binding mismatch")
    _connected_intent = {
        "adapter_instance_id": adapter_instance_id, "submission_id": submission_id,
        "request_sha256": request_sha256,
    }


def bind_connected_target_receipt(receipt):
    """A received, validated ack may be retained while cancellation races it."""
    global _connected_target_run
    require_permission("CAPTURE")
    if (
        job().get("kind") != "CONNECTED_TARGET" or _connected_intent is None
        or _connected_target_run is not None or type(receipt) is not dict
        or any(receipt.get(key) != value for key, value in _connected_intent.items())
        or type(receipt.get("run_id")) is not str or str(UUID(receipt["run_id"])) != receipt["run_id"]
    ):
        raise RuntimeError("Connected target receipt binding mismatch")
    _connected_target_run = receipt["run_id"]


_local_intent = None
_local_target_run = None


def bind_local_submission(agent_id, adapter_instance_id, submission_id, input_sha256):
    global _local_intent
    require_permission("TARGET_SUBMIT")
    value = job()
    public = [json.loads(data) for data in _inputs.values()
              if json.loads(data).get("schema_version") == "secmate-local-agent-stage-input-v1"]
    if value["kind"] != "LOCAL_AGENT_TARGET" or _local_intent is not None or len(public) != 1:
        raise RuntimeError("Universal submission binding unavailable")
    frozen = public[0]
    if (frozen["assessment_id"] != value["run_id"] or frozen["submission_id"] != submission_id
        or frozen["manifest"]["agent_id"] != agent_id):
        raise RuntimeError("Universal submission identity mismatch")
    for identifier in (agent_id, adapter_instance_id, submission_id):
        if str(UUID(identifier)) != identifier:
            raise RuntimeError("Invalid universal identity")
    if type(input_sha256) is not str or len(input_sha256)!=64 or any(c not in "0123456789abcdef" for c in input_sha256):
        raise RuntimeError("Invalid universal input hash")
    _local_intent = dict(agent_id=agent_id,adapter_instance_id=adapter_instance_id,
                         submission_id=submission_id,input_sha256=input_sha256)


def bind_local_target_receipt(receipt):
    global _local_target_run
    require_permission("CAPTURE")
    if (job()["kind"] != "LOCAL_AGENT_TARGET" or _local_intent is None or _local_target_run is not None
        or type(receipt) is not dict or any(receipt.get(k)!=v for k,v in _local_intent.items())
        or str(UUID(receipt["run_id"])) != receipt["run_id"]):
        raise RuntimeError("Universal receipt binding mismatch")
    _local_target_run = receipt["run_id"]


def progress_identity():
    """Bind advisory progress to the authorized ledger attempt, not a path name."""
    require_permission("CAPTURE")
    value = job()
    return {"run_id": value["run_id"], "job_id": os.environ["SECMATE_JOB_ID"], "token": value["token"]}


def atomic(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(canonical(value), encoding="ascii")
    deadline = time.monotonic() + 1
    while True:
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(.02)


def seal_completion(marker):
    """Trusted worker may seal its own completion, never release the slot or
    update a run. The digest is durable before the optional marker projection.
    """
    require_permission("CAPTURE_SEAL")
    connection = sqlite3.connect(os.environ["SECMATE_JOB_DB"], timeout=5)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT payload FROM jobs WHERE job_id=? AND token=? AND state='RUNNING'",
                                 (marker["job_id"], marker["token"])).fetchone()
        if row is None:
            raise RuntimeError("Stale completion cannot be sealed")
        value = json.loads(row[0])
        connected_cleanup = value.get("kind") in {"CONNECTED_TARGET", "LOCAL_AGENT_TARGET"} and value["cancel_requested"]
        ceiling = 450 if value.get("kind", "").startswith("LOCAL_AGENT_") else 480
        now = time.perf_counter()
        cleanup_valid = (
            connected_cleanup
            and 0 < value.get("cleanup_deadline_perf_counter", 0) - now <= 20
            and 0 < value.get("pipeline_deadline_perf_counter", 0) - now <= ceiling
            and value.get("worker_pid") == os.getpid() and value.get("worker_identity") == identity()
        )
        if value.get("kind") in {"CONNECTED_TARGET", "CONNECTED_JUDGE", "LOCAL_AGENT_TARGET", "LOCAL_AGENT_JUDGE"} and (
            not 0 < value.get("pipeline_deadline_perf_counter", 0) - now <= ceiling
            or not 0 <= value.get("lease_monotonic_until", 0) - now <= 60
            or value.get("worker_pid") != os.getpid() or value.get("worker_identity") != identity()
        ):
            raise RuntimeError("Connected completion authorization was revoked")
        if value.get("lease_clock") != "perf_counter" or not value["authorized"] or (value["cancel_requested"] and not cleanup_valid) or value.get("lease_monotonic_until", 0) < now:
            raise RuntimeError("Completion authorization was revoked")
        if connected_cleanup:
            marker["connected_cleanup_only"] = True
        value["completion_hash"] = hashlib.sha256(canonical(marker).encode("ascii")).hexdigest()
        value["completion_manifest"] = marker
        value["worker_completion"] = True
        connection.execute("UPDATE jobs SET payload=? WHERE job_id=? AND token=? AND state='RUNNING'",
                           (canonical(value), marker["job_id"], marker["token"]))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main():
    directory = Path(os.environ["SECMATE_JOB_DIR"])
    sys.modules["secmate_worker.job_runtime"] = sys.modules[__name__]
    job_id, token = os.environ["SECMATE_JOB_ID"], int(os.environ["SECMATE_JOB_FENCE"])
    command = sys.argv[1:]
    if hashlib.sha256(canonical(command).encode("ascii")).hexdigest() != os.environ["SECMATE_JOB_COMMAND_HASH"]:
        raise SystemExit("Job command integrity failed")
    if os.name != "nt":
        import ctypes
        import signal
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
        if os.getpgrp() != os.getpid() or libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0:
            raise SystemExit("Worker parent-death containment unavailable")
        def parent_died(*args):
            os.killpg(os.getpgrp(), signal.SIGKILL)
        signal.signal(signal.SIGTERM, parent_died)
        if os.getppid() != job()["controller_pid"]:
            raise SystemExit("Worker controller disappeared before launch")
    atomic(directory / "ready.json", {"job_id": job_id, "token": token, "pid": os.getpid(), "identity": identity()})
    deadline = time.monotonic() + 30
    while True:
        value = job()
        if value["cancel_requested"] or value["state"] in {"RECONCILING", "UNCERTAIN", "ABORTED", "CANCELLED"}:
            raise SystemExit("Worker authorization cancelled")
        if value["state"] == "RUNNING" and value["authorized"]:
            require_permission("WATCHDOG")
            break
        if time.monotonic() >= deadline:
            raise SystemExit("Worker gate timed out")
        time.sleep(.05)
    atomic(directory / "started.json", {"job_id": job_id, "token": token, "timestamp": time.time()})
    for name, expected in value.get("frozen_inputs", {}).items():
        path = directory / name
        if path.resolve().parent != directory.resolve() or path.is_symlink():
            raise SystemExit("Unsafe frozen input path")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit("Frozen input changed before execution")
        _inputs[path.resolve()] = data
    stopped = threading.Event()

    def watch():
        while not stopped.is_set():
            try:
                require_permission("WATCHDOG")
                atomic(directory / "heartbeat.json", {"job_id": job_id, "token": token, "timestamp": time.time(), "monotonic": time.perf_counter(), "clock": "perf_counter"})
            except Exception:
                os._exit(75)
            stopped.wait(2)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    # The unique outer gate replaces legacy per-run gates; keep CLI contracts.
    had_gate = "--start-gate" in command
    if had_gate:
        index = command.index("--start-gate")
        del command[index:index + 2]
    code = 0
    try:
        if had_gate:
            gate = directory / "authorized-inner.gate"
            gate.write_text("go", encoding="ascii")
            command.extend(["--start-gate", str(gate)])
        if command[:1] == ["-c"]:
            sys.argv = ["-c", *command[2:]]
            exec(compile(command[1], "<trusted-worker-probe>", "exec"), {"__name__": "__main__"})
        elif command and command[0].endswith(".py"):
            script = Path(command[0]).resolve()
            if not script.is_relative_to(Path(__file__).resolve().parents[2]):
                raise RuntimeError("Worker script outside trusted worker installation")
            sys.argv = [str(script), *command[1:]]
            runpy.run_path(str(script), run_name="__main__")
        elif len(command) >= 2 and command[0] == "-m" and command[1] in {
             "secmate_worker.single_attack", "secmate_worker.chatmate_candidates",
              "secmate_worker.manual_chatmate", "secmate_worker.manual_chatmate_critic", "secmate_worker.standard_review",
              "secmate_worker.synthetic_chatmate.model_phase5",
              "secmate_worker.connected_assessment", "secmate_worker.connected_assessment_judge",
              "secmate_worker.local_agent_assessment", "secmate_worker.local_agent_judge"}:
            sys.argv = [command[1], *command[2:]]
            # Keep the CLI in its registered module namespace. Running a fresh
            # __main__ dict without registering it breaks postponed annotations
            # (e.g. Pydantic Literal fields) and can duplicate contract identities.
            # Importing the allowlisted module also avoids swapping __main__ while
            # the lease watchdog runs. Gates, argv and completion sealing stay here.
            module_name = command[1] + ".__main__" if command[1] == "secmate_worker.synthetic_chatmate.model_phase5" else command[1]
            importlib.import_module(module_name).main()
        else:
            raise RuntimeError("Unsupported worker command")
    except SystemExit as error:
        code = error.code if isinstance(error.code, int) else 1 if error.code else 0
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr)
    except Exception:
        code = 1
        print("Worker execution failed.", file=sys.stderr)
    finally:
        stopped.set()
        watcher.join(timeout=3)
    files = {}
    root = directory / "results"
    total = 0
    for path in root.rglob("*") if root.exists() else []:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise SystemExit("Unsafe completion output")
        if path.is_file():
            total += path.stat().st_size
            if total > 64_000_000 or len(files) >= 256:
                raise SystemExit("Worker completion output limit exceeded")
            files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    marker = {"job_id": job_id, "token": token,
        "command_hash": os.environ["SECMATE_JOB_COMMAND_HASH"], "returncode": code, "files": files}
    seal_completion(marker)
    atomic(directory / "completion.json", marker)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
