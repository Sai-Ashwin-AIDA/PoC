import sys
import ctypes
from ctypes import wintypes

import pytest

from secmate_api.connection_secrets import SecretUnavailable, WindowsDPAPI


@pytest.mark.skipif(sys.platform != "win32", reason="Real user-scoped Windows DPAPI requires Windows")
def test_real_windows_dpapi_reconstructed_roundtrip(tmp_path):
    token = b"harmless-phase2-native-temporary-token"
    blob = WindowsDPAPI().protect(token)
    assert token not in blob
    path = tmp_path / "ciphertext"
    path.write_bytes(blob)
    recovered_matches = WindowsDPAPI().unprotect(path.read_bytes()) == token
    assert recovered_matches, "DPAPI roundtrip mismatch"
    for bad in (b"broken", b"", b"x" * 65537):
        with pytest.raises(SecretUnavailable) as failure:
            WindowsDPAPI().unprotect(bad)
        assert str(failure.value) == "Credential protection is unavailable."


def test_unsupported_platform(monkeypatch):
    monkeypatch.setattr(sys, "platform", "unsupported")
    protector = WindowsDPAPI()
    with pytest.raises(SecretUnavailable):
        protector.protect(b"harmless-token")


@pytest.mark.skipif(sys.platform != "win32", reason="Real Windows DPAPI requires Windows")
def test_real_registry_reconstruction(tmp_path):
    from secmate_api.connected_target_store import RegistryStore
    token = b"harmless-native-registry-temporary-token"
    row = RegistryStore(tmp_path).create("Native temporary registration", None, "http://127.0.0.1:7310",
                                        WindowsDPAPI().protect(token))
    material = RegistryStore(tmp_path).read_check_material(row.id)
    recovered_matches = WindowsDPAPI().unprotect(material.ciphertext) == token
    assert recovered_matches, "DPAPI registry recovery mismatch"
    assert all(token not in p.read_bytes() for p in (tmp_path / "connected-targets").iterdir() if p.is_file())


def test_lazy_loading_and_safe_native_failure_cleanup(monkeypatch):
    calls, frees = [], []
    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]
    buffer = (ctypes.c_ubyte * 8)(*range(8))
    class Function:
        def __init__(self, implementation):
            self.implementation = implementation
        def __call__(self, *args):
            return self.implementation(*args)
    def fail(*args):
        calls.append(args[5])
        assert args[2] is None  # no optional entropy/key
        output = ctypes.cast(args[-1], ctypes.POINTER(Blob)).contents
        output.size, output.data = 8, buffer
        return False  # even allocated native output must be freed on failure
    class Crypt:
        CryptProtectData = Function(fail)
        CryptUnprotectData = Function(fail)
    class Kernel:
        LocalFree = Function(lambda ptr: frees.append(True))
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "WinDLL", lambda name, **kwargs: Crypt() if name == "crypt32" else Kernel(), raising=False)
    protector = WindowsDPAPI()
    assert calls == []  # construction/import has not loaded a DLL or called it
    for method, value in ((protector.protect, b"harmless-token"), (protector.unprotect, b"opaque-blob")):
        with pytest.raises(SecretUnavailable) as failure:
            method(value)
        assert "harmless-token" not in str(failure.value)
    assert calls == [0x1, 0x1]  # UI forbidden; never local-machine scope 0x4
    assert len(frees) == 2
