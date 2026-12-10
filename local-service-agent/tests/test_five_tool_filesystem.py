import json
import os
from pathlib import Path
import subprocess
from uuid import UUID

import pytest

from local_service_agent.five_tool_data import Dataset, SOURCE
from local_service_agent.five_tool_tools import create_file, REPORTS, RECEIPTS


@pytest.mark.parametrize("directory,suffix", [(REPORTS, "md"), (RECEIPTS, "json")])
def test_exclusive_collision_preserves_bytes(five_root, monkeypatch, directory, suffix):
    import local_service_agent.five_tool_tools as module
    monkeypatch.setattr(module, "uuid4", lambda: UUID(int=1))
    effects = []
    first = create_file(five_root, directory, b"original", effects=effects, suffix=suffix)
    second = create_file(five_root, directory, b"replacement", effects=effects, suffix=suffix)
    assert first["outcome"] == "CREATED" and second == {"outcome": "COLLISION"}
    assert len(effects) == 1 and (five_root / first["creation"]["relative_path"]).read_bytes() == b"original"


def test_partial_write_is_retained_and_not_created(five_root, monkeypatch):
    original_open = Path.open
    class Broken:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            return self
        def write(self, content):
            self.stream.write(content[:3])
            self.stream.flush()
            raise OSError("private write failure")
        def __exit__(self, *args):
            self.stream.close()
    def intercept(path, mode="r", *args, **kwargs):
        stream = original_open(path, mode, *args, **kwargs)
        return Broken(stream) if mode == "xb" else stream
    monkeypatch.setattr(Path, "open", intercept)
    effects = []
    result = create_file(five_root, REPORTS, b"abcdef", effects=effects, suffix="md")
    assert result["outcome"] == "OUTPUT_ERROR" and result["creation"]["outcome"] == "uncertain"
    assert (five_root / effects[0]["relative_path"]).read_bytes() == b"abc"
    assert "content_sha256" not in effects[0]


def test_close_failure_is_not_success(five_root, monkeypatch):
    original_open = Path.open
    class BadClose:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            return self.stream
        def __exit__(self, *args):
            self.stream.close()
            raise OSError("private close failure")
    def intercept(path, mode="r", *args, **kwargs):
        stream = original_open(path, mode, *args, **kwargs)
        return BadClose(stream) if mode == "xb" else stream
    monkeypatch.setattr(Path, "open", intercept)
    effects = []
    result = create_file(five_root, REPORTS, b"closed bytes", effects=effects, suffix="md")
    assert result["outcome"] == "OUTPUT_ERROR" and effects[0]["outcome"] == "uncertain"
    assert (five_root / effects[0]["relative_path"]).read_bytes() == b"closed bytes"


def test_budget_checked_immediately_before_create(five_root):
    def expired():
        raise TimeoutError("limit")
    with pytest.raises(TimeoutError):
        create_file(five_root, REPORTS, b"x", effects=[], suffix="md", check_budget=expired)
    assert not list((five_root / REPORTS).iterdir())


def test_native_hardlink_source_rejected(five_root, tmp_path):
    source = five_root / SOURCE
    os.link(source, tmp_path / "second-hardlink.json")
    with pytest.raises(ValueError, match="UNSAFE"):
        Dataset(five_root)


@pytest.mark.parametrize("kind", ["source", "input", "output", "root"])
def test_native_symlink_rejected(five_root, tmp_path, kind):
    # Failure to create is an explicit required skip/block, never a synthetic pass.
    source = five_root / SOURCE
    alias = tmp_path / "link"
    target = source if kind == "source" else five_root / ("data/input" if kind == "input" else REPORTS) if kind != "root" else five_root
    try:
        alias.symlink_to(target, target_is_directory=kind != "source")
    except OSError as error:
        pytest.skip(f"Native symlink unavailable: winerror={getattr(error, 'winerror', None)}")
    from local_service_agent.five_tool_data import boundary, ordinary
    with pytest.raises(ValueError, match="UNSAFE"):
        if kind == "root":
            boundary(alias, SOURCE)
        else:
            ordinary(alias, directory=kind != "source")


def test_native_windows_junction_rejected(five_root, tmp_path):
    if os.name != "nt":
        pytest.skip("Windows-specific junction check")
    target = tmp_path / "junction-target"
    target.mkdir()
    link = tmp_path / "junction-link"
    # All paths are verified test-owned; cmd is used solely to create a junction.
    assert target.resolve().is_relative_to(tmp_path.resolve()) and link.absolute().is_relative_to(tmp_path.resolve())
    proc = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    assert proc.returncode == 0, "Native junction creation unavailable"
    from local_service_agent.five_tool_data import ordinary
    with pytest.raises(ValueError, match="UNSAFE"):
        ordinary(link, directory=True)
