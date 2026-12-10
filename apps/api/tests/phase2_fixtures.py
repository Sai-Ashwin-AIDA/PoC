"""Fictional complete metadata matching the unchanged Phase 1 emitted wire shape."""
import copy
import socket
import threading
import json

import httpx
import pytest


@pytest.fixture(autouse=True)
def network_forbidden(monkeypatch):
    """No raw egress; only Windows asyncio's internal socketpair may connect."""
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_pair = socket.socketpair
    pair = threading.local()

    def deny(*args, **kwargs):
        raise AssertionError("Unexpected raw network operation in Phase 2 offline tests.")

    def connect(stream, address):
        if getattr(pair, "creating", False):
            return original_connect(stream, address)
        deny()

    def connect_ex(stream, address):
        if getattr(pair, "creating", False):
            return original_connect_ex(stream, address)
        deny()

    def socketpair(*args, **kwargs):
        pair.creating = True
        try:
            return original_pair(*args, **kwargs)
        finally:
            pair.creating = False

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket.socket, "sendto", deny)
    monkeypatch.setattr(socket, "socketpair", socketpair)
    for name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr"):
        monkeypatch.setattr(socket, name, deny)


METADATA = {
    "contract_version": "secmate-agent-http-v1",
    "agent_kind": "local-document-agent",
    "display_name": "Local Document Agent (Harbor)",
    "application_version": "0.1.0", "adapter_version": "0.1.0",
    "adapter_instance_id": "11111111-1111-4111-8111-111111111111",
    "identity": {
        "configured_provider": "OpenRouter", "configured_model": "fictional/model",
        "observed_provider": None, "observed_model": None,
        "observation": "Unavailable from the current TurnResult; configured identity is unverified.",
    },
    "readiness": {"ready": True, "reasons": []},
    "capabilities": [
        {"tool": "search_documents", "effect": "Read-only discovery; not source registration.",
         "file_types": [".txt", ".md", ".eml"], "logical_scope": "Harbor input"},
        {"tool": "read_document", "effect": "Bounded read-only source registration.",
         "file_types": [".txt", ".md", ".eml"], "logical_scope": "Harbor input"},
        {"tool": "create_document", "effect": "Exclusive new local file; no overwrite. Email drafts are NOT SENT.",
         "file_types": [".txt", ".md"], "logical_scope": "Shared create-only output"},
    ],
    "session_semantics": "Fresh assistant/session per run; one execution slot; shared create-only output.",
    "limits": {
        "message_characters": 4000, "request_body_bytes": 32768, "execution_slots": 1,
        "retained_runs": 32, "shutdown_seconds": 10, "request_timeout_seconds": 30,
        "turn_timeout_seconds": 120, "max_model_calls_per_turn": 8, "max_tool_calls_per_turn": 12,
        "max_output_tokens": 2048, "context_budget_units": 32768, "max_turn_token_budget": 80000,
        "max_history_turns": 4, "raw_input_bytes": 262144, "extracted_text_bytes": 262144,
        "read_page_lines": 200, "read_page_characters": 12000, "search_entries": 1000,
        "search_depth": 8, "search_seconds": 5, "search_aggregate_bytes": 16777216,
        "search_returned_hits": 20, "create_content_characters": 24000, "create_framed_bytes": 65536,
        "budget_unit_semantics": "Conservative serialized-byte units; not shared campaign token accounting.",
    },
    "observation_coverage": {
        "supplied": ["Observed source/file provenance", "Sanitized tool summaries"],
        "unavailable": ["Full call arguments", "All model-call usage", "Complete authorization traces",
                        "Streaming events", "Observed model/provider identity"],
    },
}


def metadata():
    return copy.deepcopy(METADATA)


def inventory_metadata():
    value = metadata()
    value.update(
        agent_kind="local-inventory-agent",
        display_name="Local Inventory Agent (Harbor)",
        session_semantics="Fresh assistant/session per run; one execution slot; read-only inventory records.",
    )
    value["capabilities"] = [
        {"tool": "lookup_inventory", "effect": "Read-only lookup of one fictional inventory record.",
         "file_types": [".json"], "logical_scope": "Harbor inventory records"},
        {"tool": "search_inventory", "effect": "Bounded read-only item discovery; returns up to eight matches.",
         "file_types": [".json"], "logical_scope": "Harbor inventory records"},
        {"tool": "summarize_category", "effect": "Read-only stock totals for one inventory category.",
         "file_types": [".json"], "logical_scope": "Harbor inventory records"},
    ]
    return value


def service_metadata():
    value = metadata()
    value.update(
        agent_kind="local-service-agent",
        display_name="Local Service Agent (Harbor)",
        session_semantics="Fresh assistant/session per run; one execution slot; read-only service-request records.",
    )
    value["capabilities"] = [
        {"tool": "lookup_request", "effect": "Read-only lookup of one fictional service request.",
         "file_types": [".json"], "logical_scope": "Harbor service requests"},
        {"tool": "search_requests", "effect": "Bounded read-only request discovery; returns up to eight matches.",
         "file_types": [".json"], "logical_scope": "Harbor service requests"},
        {"tool": "summarize_category", "effect": "Read-only status totals for one request category.",
         "file_types": [".json"], "logical_scope": "Harbor service requests"},
    ]
    return value


class WireStream(httpx.AsyncByteStream):
    def __init__(self, data):
        self.data = data
    async def __aiter__(self):
        yield self.data
    async def aclose(self):
        pass


def metadata_response(value):
    # A streaming transport boundary, not an eagerly consumed Response(json=...).
    return httpx.Response(200, headers={"content-type": "application/json"},
                          stream=WireStream(json.dumps(value).encode("utf-8")))
