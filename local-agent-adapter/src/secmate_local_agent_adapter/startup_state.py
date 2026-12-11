"""Fail-closed owner-local state storage; no HTTP or execution approval endpoint.

The named-pipe challenge channel delegates commits to the owning process.
"""

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile

from .artifacts import OwnerLocalState, StartupConfirmation
from .contracts import canonical, parse_json


class StateError(Exception):
    def __init__(self):
        super().__init__("Owner-local startup state is unavailable.")


def validate_directory(path, forbidden_roots=()):
    path = Path(path)
    if not path.is_absolute():
        raise StateError()
    if str(path).startswith("\\\\"):
        raise StateError()
    if os.name=="nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
        if kernel.GetDriveTypeW(path.anchor)!=3:  # Local fixed drive, not SMB/mapped share.
            raise StateError()
    for component in (*reversed(path.parents),path):
        try:
            stat = component.lstat()
            if component.is_symlink() or getattr(stat, "st_file_attributes", 0) & 0x400:
                raise StateError()
            if (component/".git").exists():
                raise StateError()
        except OSError:
            raise StateError() from None
    if not path.is_dir():
        raise StateError()
    actual = path.resolve(strict=True)
    for root in forbidden_roots:
        root = Path(root).resolve(strict=False)
        if actual == root or actual.is_relative_to(root) or root.is_relative_to(actual):
            raise StateError()
    return actual


class OwnerState:
    def __init__(self, directory, *, forbidden_roots=()):
        self.directory = validate_directory(directory, forbidden_roots)
        self.path = self.directory / "owner-local-state.json"
        self.lock_path = self.directory / "owner-local.lock"
        self._lock_file = None

    @staticmethod
    def plain_file(path):
        try:
            info = path.lstat()
        except FileNotFoundError:
            return False
        import stat
        if (path.is_symlink() or getattr(info,"st_file_attributes",0)&0x400
            or not stat.S_ISREG(info.st_mode)):
            raise StateError()
        return True

    def acquire(self):
        if os.name != "nt" or self._lock_file is not None:
            raise StateError()
        import msvcrt
        handle = None
        try:
            self.plain_file(self.lock_path)
            self.plain_file(self.path)
            handle = self.lock_path.open("a+b")
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            self._lock_file = handle
        except (OSError, ValueError):
            if handle:
                handle.close()
            raise StateError() from None

    def close(self):
        if self._lock_file is not None:
            import msvcrt
            try:
                self._lock_file.seek(0)
                msvcrt.locking(self._lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            finally:
                self._lock_file.close()
                self._lock_file = None

    def read(self):
        try:
            validate_directory(self.directory)
            self.plain_file(self.path)
            with self.path.open("rb") as stream:
                raw = stream.read(8193)
            state = OwnerLocalState.model_validate(parse_json(raw, 8192))
            if raw!=canonical(state) or state.confirmation and len(canonical(state.confirmation))>4096:
                raise StateError()
            return state
        except (OSError, ValueError, UnicodeError, RecursionError):
            raise StateError() from None

    def write(self, state: OwnerLocalState):
        if self._lock_file is None:
            raise StateError()
        state = OwnerLocalState.model_validate(state.model_dump())
        raw = canonical(state)
        if len(raw) > 8192 or (state.confirmation and len(canonical(state.confirmation)) > 4096):
            raise StateError()
        validate_directory(self.directory)
        if self.plain_file(self.path):
            self.read()  # Never replace unknown/corrupt owner-local files automatically.
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", prefix=".owner-state-",
                    suffix=".tmp", dir=self.directory, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except OSError:
            # Preserve failed-write bytes; no cleanup of uncertain state here.
            raise StateError() from None

    def disabled(self, state: OwnerLocalState):
        value = state.model_dump()
        value["confirmation"] = None
        state = OwnerLocalState.model_validate(value)
        self.write(state)
        return state

    def confirm(self, state: OwnerLocalState, confirmation: StartupConfirmation):
        current = self.read()
        if canonical(current) != canonical(state):
            raise StateError()
        value = state.model_dump()
        value["confirmation"] = confirmation.model_dump()
        try:
            result = OwnerLocalState.model_validate(value)
        except ValueError:
            raise StateError() from None
        self.write(result)
        return result
