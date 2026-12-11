"""Distinct universal frame over the existing protected bounded anonymous pipe."""

import base64
import struct
import time
from typing import Literal

from pydantic import Field

from .connected_target_contracts import StrictModel
from .connected_assessment_handoff import (
    HandoffError, HandoffUnsettled, FRAME_LIMIT, CIPHERTEXT_LIMIT,
    transfer_to_worker, read_worker_frame as read_bounded_pipe,
)
from .local_agent_contracts import V, identity, parse_json


class HandoffBinding(StrictModel):
    job_id: str = Field(min_length=1,max_length=128)
    fence: int = Field(ge=1)
    worker_pid: int = Field(ge=1)
    worker_identity: str = Field(min_length=1,max_length=128)
    assessment_id: str
    registration_id: str
    connection_revision: int = Field(ge=1)
    protocol: Literal["secmate-local-agent-http-v1"]
    agent_id: str
    binding_manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    assessment_spec_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    policy_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class PrivateFrame(HandoffBinding):
    schema_version: Literal["secmate-local-agent-credential-handoff-v1"]
    secret_format: Literal["windows-dpapi-user-v1"]
    ciphertext_base64: str = Field(min_length=4,max_length=87384,repr=False)
    expires_perf_counter: float = Field(gt=0,allow_inf_nan=False)

    def __repr__(self):
        return "<UniversalPrivateFrame>"

    def __str__(self):
        return "<UniversalPrivateFrame>"


def validate_binding(binding):
    for key in ("assessment_id","registration_id","agent_id"):
        identity(getattr(binding,key))


def encode_private_frame(binding, ciphertext, *, now=None):
    try:
        validate_binding(binding)
        if type(ciphertext) is not bytes or not 1 <= len(ciphertext) <= CIPHERTEXT_LIMIT:
            raise HandoffError()
        frame = PrivateFrame(**binding.model_dump(),
            schema_version="secmate-local-agent-credential-handoff-v1",
            secret_format="windows-dpapi-user-v1",
            ciphertext_base64=base64.b64encode(ciphertext).decode("ascii"),
            expires_perf_counter=(time.perf_counter() if now is None else now)+30.0)
        raw = frame.model_dump_json().encode("ascii")
        if len(raw)>FRAME_LIMIT:
            raise HandoffError()
        return struct.pack("!I",len(raw))+raw
    except Exception:
        raise HandoffError() from None


def decode_private_frame(raw, expected, *, now=None):
    try:
        validate_binding(expected)
        if type(raw) is not bytes or not 4 < len(raw) <= FRAME_LIMIT+4:
            raise HandoffError()
        if struct.unpack("!I",raw[:4])[0] != len(raw)-4:
            raise HandoffError()
        frame = PrivateFrame.model_validate(parse_json(raw[4:],FRAME_LIMIT))
        clock = time.perf_counter() if now is None else now
        if not 0 < frame.expires_perf_counter-clock <= 30:
            raise HandoffError()
        if any(getattr(frame,k)!=v for k,v in expected.model_dump().items()):
            raise HandoffError()
        ciphertext = base64.b64decode(frame.ciphertext_base64,validate=True)
        if not 1 <= len(ciphertext) <= CIPHERTEXT_LIMIT:
            raise HandoffError()
        return ciphertext
    except Exception:
        raise HandoffError() from None


def read_worker_frame(stream, expected, *, deadline, permission):
    return read_bounded_pipe(stream,expected,deadline=deadline,permission=permission,
                             decoder=decode_private_frame)
