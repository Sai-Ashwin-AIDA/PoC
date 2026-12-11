from uuid import uuid4

import pytest

from secmate_api.local_agent_assessment_handoff import (
    HandoffBinding, HandoffError, encode_private_frame, decode_private_frame,
)


def binding():
    return HandoffBinding(job_id="job-fictional",fence=1,worker_pid=123,
        worker_identity="fictional-process-creation",assessment_id=str(uuid4()),
        registration_id=str(uuid4()),connection_revision=1,
        protocol="secmate-local-agent-http-v1",agent_id=str(uuid4()),
        binding_manifest_sha256="a"*64,assessment_spec_sha256="b"*64,policy_fingerprint="c"*64)


def test_new_frame_is_identity_bound_expiring_and_not_legacy():
    value = binding()
    ciphertext = b"fictional-protected-bytes"
    frame = encode_private_frame(value,ciphertext,now=100)
    assert decode_private_frame(frame,value,now=101) == ciphertext
    with pytest.raises(HandoffError):
        decode_private_frame(frame,value,now=131)
    with pytest.raises(HandoffError):
        decode_private_frame(frame,value.model_copy(update={"fence":2}),now=101)
    from secmate_api.connected_assessment_handoff import decode_private_frame as old_decode
    with pytest.raises(HandoffError):
        old_decode(frame,value,now=101)
