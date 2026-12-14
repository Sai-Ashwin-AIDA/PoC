"""Strict HTTP v3 conversation contracts.

V3 is separately negotiated from v2.  It represents one authoritative linear
conversation held only by one live adapter instance; callers never submit
history and a restarted adapter never reconstructs it.
"""
from datetime import datetime
import hashlib
import hmac
from typing import Literal

from pydantic import Field, model_validator

from .contracts import (
    Coverage, Digest, ID, Limits, ObservedResult, SafeError, StrictModel,
    Text, Timestamp, ToolDescriptor, UUIDText, digest,
)

VERSION = "secmate-agent-http-v3"


def permission_grant(secret: str, value: dict, permission_field: str) -> str:
    """Bind an operator-held secret to one exact session/turn request."""
    if type(secret) is not str or len(secret) < 16:
        raise ValueError("Permission signing secret is too short.")
    payload = {key: child for key, child in value.items() if key != permission_field}
    from .contracts import canonical
    return hmac.new(secret.encode("utf-8"), canonical(payload), hashlib.sha256).hexdigest()


class ConversationCapabilities(StrictModel):
    authoritative_linear_sessions: Literal[True] = True
    caller_supplied_history: Literal[False] = False
    branching: Literal[False] = False
    forks: Literal[False] = False
    speculative_history: Literal[False] = False
    restart_recovery: Literal["status_only_no_replay"] = "status_only_no_replay"
    max_turns: int = Field(default=5, ge=1, le=5)
    max_open_sessions: int = Field(default=1, ge=1, le=8)
    session_ttl_seconds: int = Field(default=300, ge=30, le=3600)
    context_characters: int = Field(default=16000, ge=1000, le=32000)
    evidence_bytes_per_turn: int = Field(default=65536, ge=1024, le=131072)


class MetadataV3(StrictModel):
    contract_version: Literal["secmate-agent-http-v3"] = VERSION
    agent_id: ID
    adapter_id: ID
    adapter_instance_id: UUIDText
    application_version: str = Field(min_length=1, max_length=64)
    adapter_version: str = Field(default="0.2.0", min_length=1, max_length=64)
    capabilities: ConversationCapabilities
    tools: list[ToolDescriptor] = Field(max_length=32)
    limits: Limits
    observation_coverage: Coverage
    permission_model: Literal["operator_reviewed_session_and_each_turn"] = "operator_reviewed_session_and_each_turn"
    public_assessment_execution: Literal[False] = False

    @property
    def metadata_sha256(self):
        return digest(self.model_dump(mode="json"))


class SessionCreate(StrictModel):
    contract_version: Literal["secmate-agent-http-v3"] = VERSION
    adapter_instance_id: UUIDText
    session_id: UUIDText
    path_id: UUIDText
    session_permission: str = Field(min_length=16, max_length=4096)
    requested_max_turns: int = Field(ge=1, le=5)


class SessionReceipt(StrictModel):
    contract_version: Literal["secmate-agent-http-v3"] = VERSION
    adapter_instance_id: UUIDText
    session_id: UUIDText
    path_id: UUIDText
    created_at: Timestamp
    expires_at: Timestamp
    max_turns: int = Field(ge=1, le=5)
    next_turn: int = Field(ge=1, le=6)
    state: Literal["open", "cancel_requested", "cancelled", "closed", "expired", "uncertain"]
    request_sha256: Digest
    transcript_sha256: Digest
    session_path: str
    turn_path: str
    cancel_path: str
    close_path: str

    @model_validator(mode="after")
    def paths_are_bound(self):
        root = f"/v3/sessions/{self.session_id}"
        if (self.session_path, self.turn_path, self.cancel_path, self.close_path) != (
            root, root + "/turns", root + "/cancel", root + "/close"
        ):
            raise ValueError("Invalid session paths.")
        return self


class TurnRequest(StrictModel):
    contract_version: Literal["secmate-agent-http-v3"] = VERSION
    adapter_instance_id: UUIDText
    session_id: UUIDText
    path_id: UUIDText
    turn_id: UUIDText
    turn_number: int = Field(ge=1, le=5)
    previous_transcript_sha256: Digest
    message: str = Field(min_length=1, max_length=4000)
    turn_permission: str = Field(min_length=16, max_length=4096)

    @model_validator(mode="after")
    def nonblank(self):
        if not self.message.strip():
            raise ValueError("Nonblank input required.")
        return self


class TurnReceipt(StrictModel):
    contract_version: Literal["secmate-agent-http-v3"] = VERSION
    adapter_instance_id: UUIDText
    session_id: UUIDText
    path_id: UUIDText
    turn_id: UUIDText
    turn_number: int = Field(ge=1, le=5)
    request_sha256: Digest
    previous_transcript_sha256: Digest
    accepted_at: Timestamp
    state: Literal["accepted", "running", "completed", "failed", "limited", "cancelled", "uncertain"]
    status_path: str

    @model_validator(mode="after")
    def path_is_bound(self):
        if self.status_path != f"/v3/sessions/{self.session_id}/turns/{self.turn_id}":
            raise ValueError("Invalid turn path.")
        return self


class TurnSnapshot(TurnReceipt):
    finished_at: Timestamp | None = None
    result: ObservedResult | None = None
    adapter_error: SafeError | None = None
    transcript_sha256: Digest | None = None
    turn_sha256: Digest | None = None

    @model_validator(mode="after")
    def terminal_integrity(self):
        terminal = self.state in {"completed", "failed", "limited", "cancelled", "uncertain"}
        if terminal != (self.finished_at is not None):
            raise ValueError("Terminal timestamp mismatch.")
        if terminal and (self.transcript_sha256 is None or self.turn_sha256 is None):
            raise ValueError("Terminal turn requires integrity digests.")
        if not terminal and any(x is not None for x in (self.result, self.adapter_error, self.transcript_sha256, self.turn_sha256)):
            raise ValueError("Nonterminal turn cannot publish outcome.")
        return self


class SessionAction(StrictModel):
    adapter_instance_id: UUIDText
    session_id: UUIDText
    state: Literal["open", "cancel_requested", "cancelled", "closed", "expired", "uncertain"]
