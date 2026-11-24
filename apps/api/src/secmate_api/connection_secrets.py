"""Lazy current-user Windows DPAPI. No plaintext fallback or custom key."""
import ctypes
import sys
from ctypes import wintypes
from typing import Protocol

from .connected_target_contracts import token_bytes

SECRET_FORMAT = "windows-dpapi-user-v1"
MAX_CIPHERTEXT = 65536


class SecretUnavailable(Exception):
    def __init__(self):
        super().__init__("Credential protection is unavailable.")


class SecretProtector(Protocol):
    def protect(self, secret_bytes: bytes) -> bytes: ...
    def unprotect(self, ciphertext: bytes) -> bytes: ...


class WindowsDPAPI:
    def _call(self, data: bytes, *, decrypt: bool) -> bytes:
        if sys.platform != "win32" or not isinstance(data, bytes) or not 1 <= len(data) <= MAX_CIPHERTEXT:
            raise SecretUnavailable()

        class Blob(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]

        output = Blob()
        free = None
        try:
            crypt = ctypes.WinDLL("crypt32", use_last_error=True)
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            free = kernel.LocalFree
            free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
            protect = crypt.CryptProtectData
            protect.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.POINTER(Blob),
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
            protect.restype = wintypes.BOOL
            unprotect = crypt.CryptUnprotectData
            unprotect.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.POINTER(Blob),
                                  ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
            unprotect.restype = wintypes.BOOL
            buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
            source = Blob(len(data), buffer)
            function = unprotect if decrypt else protect
            if not function(ctypes.byref(source), None, None, None, None, 0x1, ctypes.byref(output)):
                raise SecretUnavailable()
            ceiling = 4096 if decrypt else MAX_CIPHERTEXT
            if not output.data or not 1 <= output.size <= ceiling:
                raise SecretUnavailable()
            result = ctypes.string_at(output.data, output.size)
            if decrypt:
                token_bytes(result.decode("ascii"))
            return result
        except Exception:
            raise SecretUnavailable() from None
        finally:
            if output.data and free is not None:
                free(output.data)

    def protect(self, secret_bytes: bytes) -> bytes:
        try:
            token_bytes(secret_bytes.decode("ascii"))
        except Exception:
            raise SecretUnavailable() from None
        return self._call(secret_bytes, decrypt=False)

    def unprotect(self, ciphertext: bytes) -> bytes:
        return self._call(ciphertext, decrypt=True)
