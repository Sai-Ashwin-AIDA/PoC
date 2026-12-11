"""Windows owner-SID-only, local-only bounded named-pipe messages.

No pickle, authentication secret, network socket or request-selected executable.
One connection/one JSON message; over-bound/slow clients are disconnected.
"""

import ctypes
from ctypes import wintypes
import hashlib
import os
import threading

from .contracts import canonical, parse_json
from .startup_state import StateError, validate_directory

BOUND = 8192


def pipe_name(directory):
    path = os.path.normcase(str(validate_directory(directory)))
    suffix = hashlib.sha256(path.encode("utf-8")).hexdigest()
    return r"\\.\pipe\secmate-owner-" + suffix


def _security():
    if os.name != "nt":
        raise StateError()
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    token = wintypes.HANDLE()
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                         wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.DWORD)]
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
        raise StateError()
    sid_text = wintypes.LPWSTR()
    descriptor = ctypes.c_void_p()
    try:
        needed = wintypes.DWORD()
        advapi.GetTokenInformation(token, 1, None, 0, ctypes.byref(needed))
        if not 1 <= needed.value <= 65536:
            raise StateError()
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi.GetTokenInformation(token, 1, buffer, needed, ctypes.byref(needed)):
            raise StateError()
        sid = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]
        if not advapi.ConvertSidToStringSidW(sid, ctypes.byref(sid_text)):
            raise StateError()
        # Protected DACL, exactly the current owner SID; no Everyone/Admin ACE.
        sddl = "D:P(A;;GA;;;" + sid_text.value + ")"
        if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, ctypes.byref(descriptor), None):
            raise StateError()
        return descriptor
    finally:
        if sid_text:
            kernel.LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))
        kernel.CloseHandle(token)


def _create(name):
    import _winapi
    class SecurityAttributes(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("descriptor", ctypes.c_void_p),
                    ("inherit", wintypes.BOOL)]
    descriptor = _security()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateNamedPipeW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                       wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                       ctypes.POINTER(SecurityAttributes)]
    create.restype = wintypes.HANDLE
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    attributes = SecurityAttributes(ctypes.sizeof(SecurityAttributes), descriptor, False)
    try:
        handle = create(name, 3 | 0x40000000 | 0x00080000,
                        4 | 2 | 8, 1, BOUND + 1, BOUND + 1, 1000,
                        ctypes.byref(attributes))
        if handle == ctypes.c_void_p(-1).value:
            raise StateError()
        return handle
    finally:
        kernel.LocalFree(descriptor)


def _finish(ov, timeout_ms=1000):
    import _winapi
    if _winapi.WaitForSingleObject(ov.event, timeout_ms) != 0:
        ov.cancel()
        ov.GetOverlappedResult(True)
        raise StateError()
    count, error = ov.GetOverlappedResult(False)
    if error:
        raise StateError()
    return count


def _read(handle):
    import _winapi
    ov, error = _winapi.ReadFile(handle, BOUND + 1, overlapped=True)
    if error not in (0, 997):
        raise StateError()
    count = _finish(ov)
    if not 1 <= count <= BOUND:
        raise StateError()
    return parse_json(bytes(ov.getbuffer()), BOUND)


def _write(handle, value):
    import _winapi
    raw = canonical(value)
    if len(raw) > BOUND:
        raise StateError()
    ov, error = _winapi.WriteFile(handle, raw, overlapped=True)
    if error not in (0, 997) or _finish(ov) != len(raw):
        raise StateError()


class OwnerChannel:
    def __init__(self, directory, handler):
        self.name, self.handler = pipe_name(directory), handler
        self.stop_event = threading.Event()
        self.handle = _create(self.name)  # Fail before admission if name is occupied.
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self._serve, name="secmate-owner", daemon=True)
        self.thread.start()

    def _serve(self):
        import _winapi
        try:
            while not self.stop_event.is_set():
                ov = _winapi.ConnectNamedPipe(self.handle, overlapped=True)
                while _winapi.WaitForSingleObject(ov.event, 100) != 0:
                    if self.stop_event.is_set():
                        ov.cancel()
                        ov.GetOverlappedResult(True)
                        return
                _, error = ov.GetOverlappedResult(False)
                if error not in (0, 535):  # ERROR_PIPE_CONNECTED race
                    raise StateError()
                try:
                    request = _read(self.handle)
                    response = self.handler(request)
                    _write(self.handle, response)
                except (OSError, ValueError, StateError, TimeoutError):
                    pass  # Static failure by disconnect; no input/exception logging.
                finally:
                    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                    kernel.DisconnectNamedPipe.argtypes = [wintypes.HANDLE]
                    if not kernel.DisconnectNamedPipe(self.handle):
                        if ctypes.get_last_error() not in (233,):  # Already disconnected
                            raise StateError()
        finally:
            _winapi.CloseHandle(self.handle)
            self.handle = None

    def close(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(3)
            if self.thread.is_alive():
                raise StateError()  # Never start a replacement channel.
        elif self.handle is not None:
            import _winapi
            _winapi.CloseHandle(self.handle)
            self.handle = None


def exchange(directory, request):
    if os.name != "nt":
        raise StateError()
    import _winapi
    name = pipe_name(directory)
    _winapi.WaitNamedPipe(name, 1000)
    # Identification-only prevents a forged pipe server impersonating the owner.
    handle = _winapi.CreateFile(name, 0x80000000 | 0x40000000, 0, 0, 3,
                               0x40000000 | 0x00100000 | 0x00010000, 0)
    try:
        _winapi.SetNamedPipeHandleState(handle, 2, None, None)
        _write(handle, request)
        return _read(handle)
    finally:
        _winapi.CloseHandle(handle)
