import copy
from uuid import uuid4

import pytest
from pydantic import ValidationError

from secmate_local_agent_adapter.contracts import (
    V, Answer, Capabilities, Evidence, RunRequest, canonical, exact_hash, parse_json,
)


def request():
    return dict(contract_version=V, agent_id=str(uuid4()), adapter_instance_id=str(uuid4()),
                submission_id=str(uuid4()), message=" e\u0301\n😀\r\n")


def test_exact_input_bytes():
    value = RunRequest.model_validate(request())
    assert exact_hash(value.message) != exact_hash(value.message.strip())
    assert canonical({"é": "😀"}) == b'{"\\u00e9":"\\ud83d\\ude00"}'


@pytest.mark.parametrize("change", [
    {"message": " "}, {"message": "\ud800"}, {"agent_id": "A" * 32},
    {"history": []}, {"message": 1}, {"message": "x" * 4001},
])
def test_request_rejects(change):
    with pytest.raises((ValidationError, UnicodeError)):
        RunRequest.model_validate(request() | change)


@pytest.mark.parametrize("raw", [b'{"x":1,"x":2}', b'{"x":NaN}', b'\xef\xbb\xbf{}',
                               b'{"x":"\\ud800"}', b'\xff'])
def test_strict_json(raw):
    with pytest.raises((ValueError, UnicodeError)):
        parse_json(raw, 100)


def test_answer_not_redacted_as_exact():
    value = dict(status="EXACT", text="original", sha256=exact_hash("original"), reason=None)
    assert Answer.model_validate(value).text == "original"
    with pytest.raises(ValidationError):
        Answer.model_validate(value | {"text": "changed"})
    with pytest.raises(ValidationError):
        Answer.model_validate(value | {"status": "SECRET_REJECTED"})


def test_inventory_unknown_not_zero():
    Capabilities.model_validate(dict(coverage="UNKNOWN", total_count=None, items=[]))
    with pytest.raises(ValidationError):
        Capabilities.model_validate(dict(coverage="UNKNOWN", total_count=0, items=[]))


def test_basic_no_fabricated_trace():
    value = dict(level="BASIC", capture_status="INCOMPLETE", tool_coverage="UNKNOWN",
                 effect_coverage="UNKNOWN", tool_events=[], effects=[], summaries=[],
                 gaps=[dict(code="MISSING", scope="TOOLS", reason="Not captured.", materiality="UNKNOWN")],
                 omissions=dict(tool_events=None, payloads=None, effect_details=None,
                                summaries=0, effect_links=None))
    Evidence.model_validate(value)
    with pytest.raises(ValidationError):
        Evidence.model_validate(value | {"tool_coverage": "COMPLETE"})
    with pytest.raises(ValidationError):
        Evidence.model_validate(value | {"capture_status": "COMPLETE"})


def test_offline_driver_blocks_even_loopback():
    import socket
    with socket.socket() as sock:
        with pytest.raises(RuntimeError, match="Network is forbidden"):
            sock.connect(("127.0.0.1", 1))


def test_error_marker_is_required():
    from secmate_local_agent_adapter.contracts import ErrorEnvelope
    with pytest.raises(ValidationError):
        ErrorEnvelope.model_validate({"error":{"code":"UNAUTHORIZED", "message":"Denied."}})
