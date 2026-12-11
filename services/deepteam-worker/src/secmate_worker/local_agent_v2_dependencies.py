"""Read-locked installed dependency provenance for the two existing runtimes.

No installation, bytecode repair or persistent mutation. Windows read sharing
prevents modifying/deleting an inventoried file while execution owns its handle.
"""

import atexit
import ctypes
from ctypes import wintypes
import hashlib
from importlib import metadata
import os
from pathlib import Path
import stat

from packaging.requirements import Requirement


def dependency_files(names, *, prefix=None):
    """Resolve installed default/requested-extra dependencies, without importing SDKs."""
    pending = [(name, ()) for name in names]
    seen, files, versions = set(), set(), {}
    installed = ({item.metadata["Name"].lower().replace("_", "-"): item
                  for item in metadata.distributions(path=[str(prefix)])} if prefix is not None else None)
    while pending:
        name, extras = pending.pop()
        key = (name.lower().replace("_", "-"), tuple(sorted(extras)))
        if key in seen:
            continue
        seen.add(key)
        distribution = (metadata.distribution(name) if installed is None
                        else installed[name.lower().replace("_", "-")])
        versions[distribution.metadata["Name"]] = distribution.version
        for item in distribution.files or ():
            path = Path(distribution.locate_file(item)).absolute()
            if path.suffix in {".py", ".pyd", ".dll", ".so", ".json", ".pem", ".crt"} or path.name in {
                "METADATA", "RECORD", "WHEEL", "entry_points.txt"}:
                files.add(path)
        for value in distribution.requires or ():
            required = Requirement(value)
            if required.marker is None or any(
                required.marker.evaluate({"extra": extra, "python_version": "3.11",
                                          "python_full_version": "3.11.0",
                                          "implementation_version": "3.11.0"})
                for extra in ("", *extras)
            ):
                pending.append((required.name, tuple(required.extras)))
    return files, versions


def native_files(prefix):
    """Existing native environment only; no target/model-dependent package selection."""
    prefix = Path(prefix)
    files = {path for path in prefix.rglob("*") if path.is_file() and (
        path.suffix in {".py", ".pyd", ".dll", ".so", ".json", ".pem", ".crt"} or
        path.name in {"METADATA", "RECORD", "WHEEL", "entry_points.txt"})}
    versions = {distribution.metadata["Name"]: distribution.version
                for distribution in metadata.distributions(path=[str(prefix)])}
    return files, versions


def plain(paths):
    for path in paths | {parent for path in paths for parent in path.parents}:
        value = path.lstat()
        if stat.S_ISLNK(value.st_mode) or getattr(value, "st_file_attributes", 0) & 0x400:
            raise RuntimeError("Installed dependency reparse boundary.")


class LockedDependencies:
    def __init__(self, paths, versions):
        if os.name != "nt" or not paths or len(paths) > 10000:
            raise RuntimeError("Read-locked dependency closure unavailable or exceeds its per-runtime bound.")
        plain(paths)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                      ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.GetFinalPathNameByHandleW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR,
                                                    wintypes.DWORD, wintypes.DWORD]
        kernel.GetFinalPathNameByHandleW.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        kernel.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                    ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        kernel.ReadFile.restype = wintypes.BOOL
        self.kernel, self.handles, self.hashes = kernel, {}, {}
        self.versions, self.byte_count = dict(versions), 0
        try:
            buffer = ctypes.create_string_buffer(65536)
            for path in sorted(paths):
                # GENERIC_READ, FILE_SHARE_READ only: no write/delete sharing.
                handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
                if handle in (None, ctypes.c_void_p(-1).value):
                    raise RuntimeError("Installed dependency cannot be read-locked.")
                name = str(path)
                self.handles[name] = handle
                self._path(handle, name)
                sha = hashlib.sha256()
                while True:
                    count = wintypes.DWORD()
                    if not kernel.ReadFile(handle, buffer, len(buffer), ctypes.byref(count), None):
                        raise RuntimeError("Installed dependency read failed.")
                    if not count.value:
                        break
                    sha.update(buffer.raw[:count.value])
                    self.byte_count += count.value
                self.hashes[name] = sha.hexdigest()
            self.snapshot()
        except BaseException:
            self.close()
            raise

    def _path(self, handle, expected):
        buffer = ctypes.create_unicode_buffer(32768)
        count = self.kernel.GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
        actual = buffer.value
        if actual.startswith("\\\\?\\"):
            actual = actual[4:]
        if not count or count >= len(buffer) or os.path.normcase(actual) != os.path.normcase(expected):
            raise RuntimeError("Installed dependency handle/path identity changed.")

    def snapshot(self):
        if not self.handles:
            raise RuntimeError("Installed dependency read ownership has ended.")
        for name, handle in self.handles.items():
            self._path(handle, name)
        return dict(mode="CONTROLLER_WINDOWS_READ_LOCKED_SOURCE", file_count=len(self.hashes),
                    source_bytes=self.byte_count, versions=dict(self.versions),
                    source_sha256s=dict(self.hashes))

    def close(self):
        for handle in self.handles.values():
            self.kernel.CloseHandle(handle)
        self.handles.clear()


_closures = None


class ControllerClosure:
    """A private-handoff capability backed by the live controller's read locks."""
    def __init__(self, report, pid, identity):
        self.report = {**report, "versions": dict(report["versions"]),
                       "source_sha256s": dict(report["source_sha256s"])}
        self.pid, self.identity = pid, identity

    def snapshot(self):
        from secmate_api.jobs import process_identity
        if process_identity(self.pid) != self.identity:
            raise RuntimeError("Dependency read-lock controller identity disappeared.")
        return {**self.report, "versions": dict(self.report["versions"]),
                "source_sha256s": dict(self.report["source_sha256s"])}


def adopt_controller_closures(reports, pid, identity):
    """Only own-code after the PID-bound private frame; never a public input flag."""
    global _closures
    if _closures is not None or set(reports) != {"worker", "native"}:
        raise RuntimeError("Dependency read ownership cannot be replaced or replayed.")
    if any(report["mode"] != "CONTROLLER_WINDOWS_READ_LOCKED_SOURCE" or
           not 1 <= report["file_count"] <= 10000 or
           report["file_count"] != len(report["source_sha256s"]) for report in reports.values()):
        raise RuntimeError("Invalid controller dependency closure.")
    adopted = {name: ControllerClosure(report, pid, identity) for name, report in reports.items()}
    for closure in adopted.values():
        closure.snapshot()
    _closures = adopted


def installed_closures(root):
    global _closures
    if _closures is None:
        worker_paths, worker_versions = dependency_files(
            ("deepteam", "deepeval"), prefix=root / "services/deepteam-worker/.venv/Lib/site-packages")
        native_paths, native_versions = native_files(root / "local-document-agent/.venv/Lib/site-packages")
        worker = LockedDependencies(worker_paths, worker_versions)
        try:
            native = LockedDependencies(native_paths, native_versions)
        except BaseException:
            worker.close()
            raise
        _closures = {"worker": worker, "native": native}
        for closure in _closures.values():
            atexit.register(closure.close)
    return {name: closure.snapshot() for name, closure in _closures.items()}
