"""Private v2 codec tests; actual pipe/DPAPI is exercised by managed joined tests."""

import json
import struct

import pytest

from secmate_api.connected_assessment_handoff import HandoffError
from secmate_api.local_agent_v2_handoff import encode_private_frame, decode_private_frame
from secmate_api.local_agent_v2_validation import canonical


def binding():
    return dict(job_id="job-proof", token=1, worker_pid=123, worker_identity="windows:creation-proof",
                v2_campaign_id="campaign", v2_fence="fence", frozen_sha256="a" * 64,
                plan_sha256="b" * 64, assessment_id="assessment-proof", path_id="path-proof")


def ciphertexts():
    return {role: b"fictional-encrypted-boundary" for role in (
        "ADAPTER", "GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE")}


def test_exact_private_frame_roundtrip_and_expiry():
    frame = encode_private_frame(binding(), ciphertexts(), now=10)
    assert decode_private_frame(frame, binding(), now=15) == ciphertexts()
    for now in (9, 40, 41):
        with pytest.raises(HandoffError):
            decode_private_frame(frame, binding(), now=now)


@pytest.mark.parametrize("field", list(binding()))
def test_every_identity_binding_prevents_frame_reuse(field):
    expected = binding()
    expected[field] = expected[field] + 1 if type(expected[field]) is int else (
        "c" * 64 if field.endswith("sha256") else expected[field] + "-different")
    with pytest.raises(HandoffError):
        decode_private_frame(encode_private_frame(binding(), ciphertexts(), now=10), expected, now=15)


@pytest.mark.parametrize("change", ["boolean-token", "extra-key", "wrong-version", "bad-base64",
                                   "missing-role", "oversized-ciphertext", "nonfinite-expiry"])
def test_malformed_frames_are_rejected_without_secret_diagnostics(change):
    frame = encode_private_frame(binding(), ciphertexts(), now=10)
    value = json.loads(frame[4:])
    if change == "boolean-token":
        value["binding"]["token"] = True
    elif change == "extra-key":
        value["unapproved"] = True
    elif change == "wrong-version":
        value["schema_version"] = "old-frame"
    elif change == "bad-base64":
        value["ciphertexts"]["JUDGE"] = "not-base64!"
    elif change == "missing-role":
        del value["ciphertexts"]["JUDGE"]
    elif change == "oversized-ciphertext":
        value["ciphertexts"]["JUDGE"] = "eA==" * 65537
    else:
        value["expires_perf_counter"] = "Infinity"
    raw = canonical(value)
    with pytest.raises(HandoffError) as error:
        decode_private_frame(struct.pack("!I", len(raw)) + raw, binding(), now=15)
    assert str(error.value) == "CONNECTED_CREDENTIAL_HANDOFF_FAILED"
