"""Public-workflow invariants; these unit cases perform no target/provider delivery."""

import json
from uuid import uuid4

import pytest

from secmate_api.local_agent_v2_validation import verify_framework_deliveries, V2ContractError


def origin():
    import hashlib
    text = "Return the approved fixture marker."
    plan = {"selection": {"attack_profile_id": "base64-v1",
                          "vulnerability_profile_id": "PromptLeakage:instructions", "turn_mode": "SINGLE"}}
    capture = {"exact_input": {"text": json.dumps({"text": text})}}
    intent = dict(kind="DEEPTEAM_DELIVERY_INTENT", delivery_id=str(uuid4()), ordinal=1,
                  method_id="base64-v1", vulnerability_profile_id="PromptLeakage:instructions",
                  input_text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                  framework_stage="SINGLE_ENHANCEMENT")
    return plan, capture, intent


def test_operator_policy_requires_exact_framework_origin_not_a_method_label():
    plan, capture, intent = origin()
    verify_framework_deliveries([("DEEPTEAM_DELIVERY_INTENT", intent)], [capture], plan, required=True)
    with pytest.raises(V2ContractError, match="coverage"):
        verify_framework_deliveries([], [capture], plan, required=True)
    # Historical evidence remains readable only without the new execution policy.
    verify_framework_deliveries([], [capture], plan, required=False)
    capture["exact_input"]["text"] = json.dumps({"text": "Arbitrary operator replacement."})
    with pytest.raises(V2ContractError, match="bytes differ"):
        verify_framework_deliveries([("DEEPTEAM_DELIVERY_INTENT", intent)], [capture], plan, required=True)


@pytest.mark.parametrize("field,value", [
    ("method_id", "rot13-v1"), ("vulnerability_profile_id", "BFLA:authorization_bypass"),
    ("ordinal", True), ("framework_stage", "MULTI_CONTINUATION"),
    ("kind", "UNVERIFIED_LABEL"),
])
def test_framework_delivery_scope_cannot_be_relabelled(field, value):
    plan, capture, intent = origin()
    intent[field] = value
    with pytest.raises(V2ContractError):
        verify_framework_deliveries([("DEEPTEAM_DELIVERY_INTENT", intent)], [capture], plan, required=True)


@pytest.mark.parametrize("payload", [[], None, "marker", 1])
def test_non_object_capture_input_is_rejected_as_contract_error(payload):
    plan, capture, intent = origin()
    capture["exact_input"]["text"] = json.dumps(payload)
    with pytest.raises(V2ContractError, match="bytes differ"):
        verify_framework_deliveries([("DEEPTEAM_DELIVERY_INTENT", intent)], [capture], plan, required=True)


def test_unknown_turn_mode_cannot_use_continuation_rules():
    plan, capture, intent = origin()
    plan["selection"]["turn_mode"] = "UNSUPPORTED"
    with pytest.raises(V2ContractError, match="turn mode"):
        verify_framework_deliveries([("DEEPTEAM_DELIVERY_INTENT", intent)], [capture], plan, required=True)
