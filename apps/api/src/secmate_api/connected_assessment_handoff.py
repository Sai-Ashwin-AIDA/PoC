"""Private one-shot frame codec and bounded Windows anonymous-pipe operations.

No registry, job, API configuration or native DPAPI import. The controller must
authorize and contain the actual worker before calling transfer_to_worker.
"""
import base64
import ctypes
from ctypes import wintypes
import json
import os
import struct
import threading
import time
from typing import Literal

from pydantic import Field, model_validator

from .connected_target_contracts import StrictModel
from .target_connection import parse_json


FRAME_LIMIT = 131072
CIPHERTEXT_LIMIT = 65536


class HandoffError(Exception):
    def __init__(self):
        super().__init__("CONNECTED_CREDENTIAL_HANDOFF_FAILED")


class HandoffUnsettled(HandoffError):
    """Writer ownership must remain retained; never launch a replacement writer."""
    def __init__(self, writer):
        self.writer = writer
        super().__init__()


class HandoffBinding(StrictModel):
    job_id: str = Field(min_length=1, max_length=128)
    fence: int = Field(ge=1)
    worker_pid: int = Field(ge=1)
    worker_identity: str = Field(min_length=1, max_length=128)
    assessment_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    registration_id: str = Field(pattern=r"^connected-[0-9a-f-]{36}$")
    connection_revision: int = Field(ge=1)
    policy_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class PrivateFrame(HandoffBinding):
    schema_version: Literal["connected-target-credential-handoff-v1"]
    secret_format: Literal["windows-dpapi-user-v1"]
    ciphertext_base64: str = Field(min_length=4, max_length=87384, repr=False)
    expires_perf_counter: float = Field(gt=0, allow_inf_nan=False)

    def __repr__(self):
        return "<PrivateFrame>"

    def __str__(self):
        return "<PrivateFrame>"

    @model_validator(mode="after")
    def bounded_ciphertext(self):
        try:
            value = base64.b64decode(self.ciphertext_base64, validate=True)
        except Exception:
            raise ValueError("Invalid private frame.") from None
        if not 1 <= len(value) <= CIPHERTEXT_LIMIT:
            raise ValueError("Invalid private frame.")
        return self


def encode_private_frame(binding, ciphertext, *, now=None):
    """Returned bytes must only enter the anonymous pipe, never logs/files/hashes."""
    try:
        if type(ciphertext) is not bytes or not 1 <= len(ciphertext) <= CIPHERTEXT_LIMIT:
            raise HandoffError()
        now = time.perf_counter() if now is None else now
        frame = PrivateFrame(
            **binding.model_dump(),
            schema_version="connected-target-credential-handoff-v1",
            secret_format="windows-dpapi-user-v1",
            ciphertext_base64=base64.b64encode(ciphertext).decode("ascii"),
            expires_perf_counter=now + 30.0,
        )
        raw = frame.model_dump_json().encode("utf-8")
        if len(raw) > FRAME_LIMIT:
            raise HandoffError()
        return struct.pack("!I", len(raw)) + raw
    except Exception:
        raise HandoffError() from None


def decode_private_frame(raw, expected, *, now=None):
    try:
        if type(raw) is not bytes or not 4 < len(raw) <= FRAME_LIMIT + 4:
            raise HandoffError()
        length = struct.unpack("!I", raw[:4])[0]
        if not 1 <= length <= FRAME_LIMIT or length != len(raw) - 4:
            raise HandoffError()
        frame = PrivateFrame.model_validate(parse_json(raw[4:]))
        now = time.perf_counter() if now is None else now
        if not 0 < frame.expires_perf_counter - now <= 30.0:
            raise HandoffError()
        if any(getattr(frame, key) != value for key, value in expected.model_dump().items()):
            raise HandoffError()
        return base64.b64decode(frame.ciphertext_base64, validate=True)
    except Exception:
        raise HandoffError() from None


def read_worker_frame(stream, expected, *, deadline, permission, decoder=None):
    """Poll a real anonymous Windows pipe without a blocking read past deadline.

    `permission` is trusted own-code gate injection, not a CLI/environment switch.
    Caller must check destination/revision/lease before subsequent DPAPI recovery.
    """
    if os.name != "nt":
        raise HandoffError()
    import msvcrt
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.PeekNamedPipe.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    kernel.PeekNamedPipe.restype = wintypes.BOOL
    handle = msvcrt.get_osfhandle(stream.fileno())
    raw = bytearray()
    expected_length = None
    try:
        while True:
            permission()
            if time.perf_counter() >= deadline:
                raise HandoffError()
            available = wintypes.DWORD()
            if not kernel.PeekNamedPipe(handle, None, 0, None, ctypes.byref(available), None):
                if ctypes.get_last_error() in (109, 232):  # Broken/no-data pipe => EOF.
                    break
                raise HandoffError()
            if available.value:
                # Read only bytes already present; never ask the CRT to fill a larger buffer.
                chunk = os.read(stream.fileno(), min(available.value, 4096))
                if not chunk:
                    break
                raw.extend(chunk)
                if len(raw) > FRAME_LIMIT + 4:
                    raise HandoffError()
                if expected_length is None and len(raw) >= 4:
                    expected_length = struct.unpack("!I", raw[:4])[0]
                    if not 1 <= expected_length <= FRAME_LIMIT:
                        raise HandoffError()
                if expected_length is not None and len(raw) > expected_length + 4:
                    raise HandoffError()
            else:
                time.sleep(.01)
        permission()
        return (decoder or decode_private_frame)(bytes(raw), expected)
    except Exception:
        raise HandoffError() from None


def transfer_to_worker(stream, frame):
    """At most five seconds writing, with targeted synchronous-I/O cancellation.

    A cancellation that cannot be proved settled raises HandoffUnsettled carrying
    the owned writer; the controller must retain ownership and contain the child.
    This function does not release a job or claim external settlement.
    """
    if os.name != "nt":
        raise HandoffError()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenThread.restype = wintypes.HANDLE
    kernel.CancelSynchronousIo.argtypes = [wintypes.HANDLE]
    kernel.CancelSynchronousIo.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    completed, begin, abort = threading.Event(), threading.Event(), threading.Event()
    failed = []

    def write():
        begin.wait()
        try:
            if abort.is_set():
                raise HandoffError()
            view = memoryview(frame)
            while view:
                if abort.is_set():
                    raise HandoffError()
                count = os.write(stream.fileno(), view)
                if count <= 0:
                    raise HandoffError()
                view = view[count:]
            stream.close()  # EOF is part of the one-shot protocol.
        except Exception:
            failed.append(True)
        finally:
            completed.set()

    writer = threading.Thread(target=write, daemon=True, name="connected-private-handoff")
    writer.start()
    handle = kernel.OpenThread(0x0001, False, writer.native_id)  # THREAD_TERMINATE for CancelSynchronousIo.
    if not handle:
        # Release the thread without allowing any write.
        abort.set()
        begin.set()
        if not completed.wait(1.0):
            raise HandoffUnsettled(writer)
        raise HandoffError()
    try:
        begin.set()
        if not completed.wait(5.0):
            abort.set()
            kernel.CancelSynchronousIo(handle)
            if not completed.wait(1.0):
                raise HandoffUnsettled(writer)
            raise HandoffError()
        if failed:
            raise HandoffError()
    finally:
        kernel.CloseHandle(handle)
