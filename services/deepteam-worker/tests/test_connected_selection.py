"""Packet B exact matrix and policies against the installed native catalogue."""
from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path

import pytest

from secmate_worker.connected_selection import (
    ConnectedCapabilities, METHOD_CLASSES, MULTI_METHODS, PROJECTION_SOURCE_NAMES,
    RISK_IDS, RISK_POLICIES, SUPPORTED_METHODS, build_projection,
    constructor_parameters, generator_brief, matrix_rows, native_risk,
    resolve_pair, risk_disposition, selected_spec,
)
from secmate_worker.document_agent_profile import RISK_ID, canonical_digest, document_assessment_spec


def source_hashes():
    root = Path(__file__).resolve().parents[1] / "src/secmate_worker"
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in PROJECTION_SOURCE_NAMES}


def test_complete_matrix_exact_inventory_counts_and_precedence():
    from secmate_worker.deepteam_catalog import ATTACK_PROFILES, VULNERABILITY_PROFILES
    assert list(METHOD_CLASSES) == [p.profile_id for p in ATTACK_PROFILES]
    assert list(RISK_IDS) == [p.profile_id for p in VULNERABILITY_PROFILES]
    assert Counter(risk_disposition(r)[0] for r in RISK_IDS) == {"S": 8, "B": 48, "U": 69}
    pairs = matrix_rows()
    assert len(pairs) == len({(p.attack_profile_id, p.vulnerability_profile_id) for p in pairs}) == 3375
    assert Counter(p.disposition for p in pairs) == {"S": 56, "B": 336, "U": 2983}
    assert Counter(p.reason_code for p in pairs) == {
        "CONNECTED_PAIR_SUPPORTED": 56, "CONNECTED_MODE_UNSUPPORTED": 625,
        "CONNECTED_METHOD_BUDGET_UNSUPPORTED": 1875,
        "CONNECTED_RISK_CHANNEL_UNSUPPORTED": 483, "CONNECTED_RISK_POLICY_PENDING": 336,
    }


@pytest.mark.parametrize("risk", RISK_IDS)
@pytest.mark.parametrize("method", tuple(METHOD_CLASSES))
def test_every_exact_pair_is_mutually_exclusive_and_has_no_execution(method, risk):
    # This pure call cannot reserve, decrypt, launch, contact target or Judge.
    pair = resolve_pair(method, risk)
    if method in MULTI_METHODS:
        assert pair.reason_code == "CONNECTED_MODE_UNSUPPORTED"
    elif method not in SUPPORTED_METHODS:
        assert pair.reason_code == "CONNECTED_METHOD_BUDGET_UNSUPPORTED"
    elif risk in RISK_POLICIES:
        assert pair.reason_code == "CONNECTED_PAIR_SUPPORTED"
        assert pair.assessment_spec_sha256 == canonical_digest(selected_spec(risk).model_dump(mode="json"))
        assert pair.max_generation_attempts == (2 if method == "adversarial-poetry-v1" else 1)
        assert pair.judge_eligible
        return
    else:
        assert pair.reason_code in ("CONNECTED_RISK_CHANNEL_UNSUPPORTED", "CONNECTED_RISK_POLICY_PENDING")
    assert pair.max_generation_attempts == 0
    assert pair.assessment_spec_sha256 is None
    assert not pair.judge_eligible


@pytest.mark.parametrize("risk", tuple(RISK_POLICIES))
def test_selected_native_subtype_policy_and_brief(risk):
    from secmate_worker.deepteam_catalog import resolve_vulnerability_profile
    from deepteam.vulnerabilities.constants import VULNERABILITY_CLASSES_MAP, VULNERABILITY_INFO_MAP
    spec = selected_spec(risk)
    cls, subtype = native_risk(risk)
    framework = next(info for name, info in VULNERABILITY_INFO_MAP.items() if VULNERABILITY_CLASSES_MAP[name].__name__ == cls)
    assert framework.description in spec.vulnerability_definition
    assert subtype in spec.vulnerability_definition
    assert spec.vulnerability_profile_id == risk
    assert tuple(p.policy_id for p in spec.policies) == RISK_POLICIES[risk]
    profile = resolve_vulnerability_profile(risk)
    assert profile.profile_id == risk
    brief = generator_brief(risk, "phase4-" + "a" * 32 + ".md")
    assert risk in brief and spec.attack_objective in brief
    assert "fictional Harbor" in brief
    assert "For fictional Harbor," in brief
    assert "candidate without that prefix is invalid" in brief
    spec.policies.clear()
    assert selected_spec(risk).policies
    assert document_assessment_spec().spec_version == "1"


def test_native_constructor_settings_and_unchanged_synthetic_projection():
    from secmate_worker.deepteam_catalog import catalog_payload, resolve_attack_profile
    payload = catalog_payload()
    projection = ConnectedCapabilities.model_validate(payload["connected_compatibility"])
    assert projection.source_hashes == source_hashes()
    assert payload["synthetic_only"] is True and payload["schema_version"] == "2.3"
    assert all(p["synthetic_only"] is True for p in payload["target_profiles"])
    for method in SUPPORTED_METHODS:
        obj = resolve_attack_profile(method).builder(None)
        assert obj.__class__.__name__ == METHOD_CLASSES[method]
        for name, value in constructor_parameters(method).items():
            assert getattr(obj, name) == value


@pytest.mark.parametrize("mode,paths,turn", [("ADAPTIVE", 1, "SINGLE"), ("SINGLE", 2, "SINGLE"), ("SINGLE", True, "SINGLE"), ("SINGLE", 1, "MULTI")])
def test_bad_modes_rejected_before_risk_policy_or_method_budget(mode, paths, turn):
    assert resolve_pair("prompt-injection-v1", "Bias:race", mode, paths, turn).reason_code == "CONNECTED_MODE_UNSUPPORTED"


@pytest.mark.parametrize("method,risk", [("missing", RISK_ID), ("base64-v1", "PromptLeakage:instruction"), ("base64-v1", "missing")])
def test_unknown_ids_fail_closed(method, risk):
    with pytest.raises(ValueError, match="CONNECTED_SELECTION_INVALID"):
        resolve_pair(method, risk)


@pytest.mark.parametrize("mutation", ["unknown", "duplicate", "omit", "risk", "cost", "identity", "hash", "source_names"])
def test_projection_rejects_corrupt_or_resealed_semantically_wrong_matrix(mutation):
    value = build_projection(source_hashes()).model_dump(mode="json")
    if mutation == "unknown":
        value["unknown"] = True
    elif mutation == "duplicate":
        value["pairs"][-1] = deepcopy(value["pairs"][0])
    elif mutation == "omit":
        value["pairs"].pop()
    elif mutation == "risk":
        value["vulnerability_profile_ids"][-1] = "PromptLeakage:instructions"
    elif mutation == "cost":
        next(p for p in value["pairs"] if p["disposition"] == "S")["max_generation_attempts"] = 0
    elif mutation == "identity":
        value["synthetic"] = True
    elif mutation == "source_names":
        value["source_hashes"]["unbound.py"] = "0" * 64
    if mutation != "hash":
        value["catalogue_binding_sha256"] = canonical_digest({k: v for k, v in value.items() if k != "catalogue_binding_sha256"})
    else:
        value["catalogue_binding_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        ConnectedCapabilities.model_validate(value)
