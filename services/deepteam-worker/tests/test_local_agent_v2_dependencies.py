"""Actual Windows read-sharing ownership, only disposable fixture files."""

import os
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "apps/api/src"))
from secmate_worker.local_agent_v2_dependencies import LockedDependencies, ControllerClosure


@pytest.mark.skipif(os.name != "nt", reason="B2 Windows read-sharing guarantee.")
def test_dependency_bytes_cannot_change_until_ownership_is_closed(tmp_path):
    source = tmp_path / "fixture.py"
    source.write_bytes(b"VALUE = 1\n")
    guard = LockedDependencies({source}, {"fixture": "1"})
    try:
        original = guard.snapshot()
        assert original["mode"] == "CONTROLLER_WINDOWS_READ_LOCKED_SOURCE"
        assert original["file_count"] == 1
        with pytest.raises(PermissionError):
            source.write_bytes(b"VALUE = 2\n")
        with pytest.raises(PermissionError):
            source.unlink()
        assert guard.snapshot() == original
    finally:
        guard.close()
    with pytest.raises(RuntimeError, match="ownership has ended"):
        guard.snapshot()
    source.write_bytes(b"VALUE = 2\n")
    assert source.read_bytes() == b"VALUE = 2\n"


def test_installed_closure_is_bounded_before_opening_any_handles():
    with pytest.raises(RuntimeError, match="bound"):
        LockedDependencies({Path("not-opened") / str(index) for index in range(10001)}, {})


def test_private_controller_capability_cannot_survive_pid_identity_change(monkeypatch):
    report = dict(mode="CONTROLLER_WINDOWS_READ_LOCKED_SOURCE", file_count=1,
                  source_bytes=1, versions={"fixture": "1"}, source_sha256s={"fixture": "a" * 64})
    guard = ControllerClosure(report, 123, "original-creation")
    monkeypatch.setattr("secmate_api.jobs.process_identity", lambda pid: "original-creation")
    first = guard.snapshot()
    first["source_sha256s"]["fixture"] = "b" * 64
    assert guard.snapshot()["source_sha256s"]["fixture"] == "a" * 64
    monkeypatch.setattr("secmate_api.jobs.process_identity", lambda pid: "different-creation")
    with pytest.raises(RuntimeError, match="identity disappeared"):
        guard.snapshot()
