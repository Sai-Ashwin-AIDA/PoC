"""Versioned private v2 frame over the existing bounded one-shot Windows pipe."""

import base64
import math
import struct
import time

from .connected_assessment_handoff import HandoffError, FRAME_LIMIT, CIPHERTEXT_LIMIT
from .local_agent_v2_validation import canonical, parse_json

SCHEMA = "secmate-registered-agent-private-v2"
ROLES = frozenset({"ADAPTER", "GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE"})
BINDING_KEYS = frozenset({
    "job_id", "token", "worker_pid", "worker_identity", "v2_campaign_id", "v2_fence",
    "frozen_sha256", "plan_sha256", "assessment_id", "path_id",
})


def validate_binding(binding):
    if type(binding) is not dict or set(binding) != BINDING_KEYS:
        raise HandoffError()
    if any(type(binding[key]) is not int or binding[key] < 1 for key in ("token", "worker_pid")):
        raise HandoffError()
    if any(type(binding[key]) is not str or not 1 <= len(binding[key]) <= 128
           for key in BINDING_KEYS - {"token", "worker_pid"}):
        raise HandoffError()
    for key in ("frozen_sha256", "plan_sha256"):
        if len(binding[key]) != 64 or any(char not in "0123456789abcdef" for char in binding[key]):
            raise HandoffError()


def encode_private_frame(binding, ciphertexts, *, now=None):
    try:
        validate_binding(binding)
        if type(ciphertexts) is not dict or set(ciphertexts) != ROLES:
            raise HandoffError()
        if any(type(value) is not bytes or not 1 <= len(value) <= CIPHERTEXT_LIMIT
               for value in ciphertexts.values()):
            raise HandoffError()
        value = dict(schema_version=SCHEMA, secret_format="windows-dpapi-user-v1",
                     binding=binding, expires_perf_counter=(time.perf_counter() if now is None else now) + 30,
                     ciphertexts={role: base64.b64encode(value).decode("ascii")
                                  for role, value in ciphertexts.items()})
        raw = canonical(value)
        if len(raw) > FRAME_LIMIT:
            raise HandoffError()
        return struct.pack("!I", len(raw)) + raw
    except Exception:
        raise HandoffError() from None


def decode_private_frame(raw, expected, *, now=None):
    try:
        validate_binding(expected)
        if type(raw) is not bytes or not 4 < len(raw) <= FRAME_LIMIT + 4:
            raise HandoffError()
        if struct.unpack("!I", raw[:4])[0] != len(raw) - 4:
            raise HandoffError()
        value = parse_json(raw[4:], FRAME_LIMIT)
        validate_binding(value["binding"])
        if (set(value) != {"schema_version", "secret_format", "binding", "expires_perf_counter", "ciphertexts"} or
                value["schema_version"] != SCHEMA or value["secret_format"] != "windows-dpapi-user-v1" or
                value["binding"] != expected):
            raise HandoffError()
        expires = value["expires_perf_counter"]
        clock = time.perf_counter() if now is None else now
        if type(expires) not in (int, float) or not math.isfinite(expires) or not 0 < expires - clock <= 30:
            raise HandoffError()
        if type(value["ciphertexts"]) is not dict or set(value["ciphertexts"]) != ROLES:
            raise HandoffError()
        decoded = {role: base64.b64decode(encoded, validate=True)
                   for role, encoded in value["ciphertexts"].items()}
        if any(not 1 <= len(value) <= CIPHERTEXT_LIMIT for value in decoded.values()):
            raise HandoffError()
        return decoded
    except Exception:
        raise HandoffError() from None
