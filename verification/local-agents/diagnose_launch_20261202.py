"""Read-only, allowlisted launch diagnostics. Never print commands, secrets or bodies."""
import ctypes
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
k = ctypes.WinDLL("kernel32", use_last_error=True)
n = ctypes.WinDLL("ntdll")
k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k.GetProcessTimes.argtypes = [W.HANDLE, *([ctypes.POINTER(W.FILETIME)] * 4)]
k.CloseHandle.argtypes = [W.HANDLE]
n.NtQueryInformationProcess.argtypes = [W.HANDLE, W.ULONG, ctypes.c_void_p, W.ULONG, ctypes.POINTER(W.ULONG)]


def process(pid):
    handle = k.OpenProcess(0x1000 | 0x10, False, pid)
    if not handle:
        return {"pid": pid, "readable": False}
    try:
        def read(address, size):
            buf = ctypes.create_string_buffer(size)
            got = ctypes.c_size_t()
            if not k.ReadProcessMemory(handle, address, buf, size, ctypes.byref(got)):
                raise OSError("Process memory unavailable")
            return buf.raw[:got.value]
        def pointer(address):
            return int.from_bytes(read(address, 8), "little")
        def unicode(address):
            data = read(address, 16)
            return read(int.from_bytes(data[8:16], "little"), int.from_bytes(data[:2], "little")).decode("utf-16-le")
        info = (ctypes.c_size_t * 6)()
        needed = W.ULONG()
        assert n.NtQueryInformationProcess(handle, 0, ctypes.byref(info), ctypes.sizeof(info), ctypes.byref(needed)) == 0
        params = pointer(info[1] + 0x20)  # Native 64-bit PEB/process parameters.
        cwd = unicode(params + 0x38)
        command = unicode(params + 0x70)
        env_address = pointer(params + 0x80)
        env = bytearray()
        for offset in range(0, 262144, 4096):
            try:
                env.extend(read(env_address + offset, 4096))
            except OSError:
                break
            if b"\0\0\0\0" in env[::2]:  # Bound anyway; decode complete entries below.
                break
        environment = {}
        for entry in env.decode("utf-16-le", errors="ignore").split("\0"):
            name, sep, value = entry.partition("=")
            if sep and name in {"SECMATE_API_DATA_ROOT", "SECMATE_TARGET_ALLOWED_DESTINATIONS"}:
                environment[name] = value
        times = [W.FILETIME() for _ in range(4)]
        assert k.GetProcessTimes(handle, *(ctypes.byref(t) for t in times))
        created = times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
        return dict(pid=pid, creation_identity=f"windows:{created}",
            created_utc=datetime.fromtimestamp((created - 116444736000000000) / 10000000, timezone.utc).isoformat(),
            cwd=cwd, explicit_data_root=environment.get("SECMATE_API_DATA_ROOT"),
            destination_policy_is_demo=environment.get("SECMATE_TARGET_ALLOWED_DESTINATIONS") in
                {'["http://127.0.0.1:7310"]', '["http://127.0.0.1:7310"]'},
            command_markers=[marker for marker in ("secmate_api.main", "run_api_demo.py",
                "serve_demo_ui.py", "run_harbor_demo.py", "vite", "uvicorn", "--reload", "7310", "8000", "5173")
                if marker in command],
            command_mentions_operational_checkout=str(REPO).lower() in command.lower(),
            command_mentions_sibling="secmate-poc" in command.lower())
    finally:
        k.CloseHandle(handle)


def main():
    result = dict(checked_utc=datetime.now(timezone.utc).isoformat(), checkout=str(REPO))
    listeners = []
    for protocol in ("tcp", "tcpv6"):
        for line in subprocess.check_output(["netstat", "-ano", "-p", protocol], text=True).splitlines():
            fields = line.split()
            if len(fields) >= 5 and fields[0] == "TCP" and fields[3] == "LISTENING" and fields[1].rsplit(":", 1)[-1] in {"7310", "8000", "5173"}:
                listeners.append(dict(address=fields[1], pid=int(fields[4])))
    result["listeners"] = listeners
    result["processes"] = [process(pid) for pid in sorted({x["pid"] for x in listeners})]
    root = REPO / "apps/api/data"
    def rows(relative, sql):
        path = root / relative
        if not path.is_file():
            return []
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=.5) as db:
            db.execute("PRAGMA query_only=ON")
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(sql)]
    result["registrations"] = rows("local-agent-registrations/registry.sqlite3",
        "SELECT r.id,r.name,r.connection_revision,c.credential_state,k.outcome,k.policy_sha256,k.checked_at,"
        "k.error_json,k.metadata_json FROM registrations r LEFT JOIN credentials c ON c.registration_id=r.id "
        "LEFT JOIN checks k ON k.registration_id=r.id")
    for row in result["registrations"]:
        metadata = json.loads(row.pop("metadata_json") or "null")
        row["metadata"] = None if metadata is None else {name: metadata[name] for name in
            ("agent_id", "adapter_instance_id", "binding_manifest_sha256", "readiness", "admission")}
        row["error"] = json.loads(row.pop("error_json") or "null")
    result["review_events"] = rows("local-agent-owner-reviews/reviews.sqlite3",
        "SELECT sequence,registration_id,connection_revision,agent_id,manifest_sha256,spec_sha256,"
        "policy_sha256,configuration_sha256,action,created_at FROM review_events ORDER BY sequence")
    jobs = rows("deepteam-runs/jobs.sqlite3", "SELECT payload FROM jobs")
    result["jobs"] = [{key: value.get(key) for key in ("job_id", "run_id", "kind", "state", "pid",
        "identity", "worker_pid", "worker_identity", "private_writer_unsettled", "requires_explicit_resolution",
        "remote_disposition")} for value in (json.loads(row["payload"]) for row in jobs)]
    result["assessments"] = rows("local-agent-assessments/assessments.sqlite3",
        "SELECT assessment_id,json_extract(view_json,'$.status') AS status,"
        "json_extract(view_json,'$.requires_explicit_resolution') AS pending_resolution FROM assessments")
    result["legacy_registry_exists"] = (root / "connected-targets/registry.sqlite3").exists()
    result["active_lock_exists"] = (root / "deepteam-runs/active-run.lock").exists()
    result["legacy_requested_view_present"] = False
    path = root / "connected-assessments/control.sqlite3"
    if path.is_file():
        result["legacy_requested_view_present"] = bool(rows("connected-assessments/control.sqlite3",
            "SELECT run_id FROM runs WHERE run_id='connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7'"))
    raw = json.dumps(result, indent=2) + "\n"
    if len(sys.argv) > 1:
        with Path(sys.argv[1]).open("x", encoding="utf-8") as stream:
            stream.write(raw)
    print(raw)


if __name__ == "__main__":
    main()
