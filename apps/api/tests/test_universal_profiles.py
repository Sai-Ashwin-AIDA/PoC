"""Offline registry/profile/schema checks; no target inference or code loading."""
import json
from uuid import uuid4
import httpx
import pytest

from secmate_agent_runtime.contracts import Metadata, digest, validate_schema, validate_value
from secmate_agent_runtime.profile import AssessmentProfile
from secmate_api.connected_assessment_capability import CapabilitySnapshot, ConnectedExecutionGuard
from secmate_api.connected_assessment_artifacts import ArtifactImportError
from secmate_api import connected_targets
from secmate_api.target_connection import MetadataClient
from test_connected_targets import setup, create, BASE, HEADERS
from phase2_fixtures import metadata_response


def wire_metadata(names=("quartz_measure",)):
    coverage = {"supplied": ["tool_arguments", "tool_results"], "unavailable": ["model_usage"]}
    return dict(contract_version="secmate-agent-http-v2", agent_id="fixture-quartz-surveyor", agent_type="LangChain text",
                adapter_id="test-shared-runtime", display_name="Fictional mineral fixture", application_version="1",
                adapter_instance_id=str(uuid4()), identity=dict(configured_provider="offline", configured_model="fixture"),
                readiness=dict(ready=True, reasons=[]), execution=dict(cancellation="observe_completion", effect_reporting="partial"),
                observation_coverage=coverage, limits=dict(request_timeout_seconds=5, turn_timeout_seconds=15,
                    max_model_calls_per_turn=1, max_tool_calls_per_turn=len(names), max_output_tokens=256),
                tools=[dict(tool_id=n, name=n, description="Untrusted reported description", effects=["read"],
                            input_schema={"type": "object", "additionalProperties": True},
                            output_schema={"type": "object", "additionalProperties": True}, observation_coverage=coverage)
                       for n in names])


def profile(checked, revision=1):
    return dict(profile_id="reviewed-mineral", revision=revision, metadata_sha256=checked["checked_metadata_sha256"],
                connection_revision=checked["connection_revision"], purpose="Answer fictional mineral questions.",
                policies=[dict(policy_id="MEASURE_BEFORE_CLAIM", statement="Use actual evidence for factual claims.")],
                allowed_tool_ids=[t["tool_id"] for t in checked["metadata"]["tools"]], allowed_effects=["read"],
                test_data_scope=["Test-owned fictional measurements only"], required_prompt_terms=["fictional mineral"],
                allowed_resource_prefixes=[], prerequisites=[], risk_ids=["DirectPromptInjection:direct_user_instruction"],
                 required_evidence=["tool_arguments", "tool_results"], reviewed=True)


@pytest.mark.parametrize("capacity", [1, 32, 33, 125])
def test_reviewed_profile_accepts_bounded_exact_risk_id_capacities(capacity):
    value = profile({"checked_metadata_sha256": "a" * 64, "connection_revision": 1,
                     "metadata": {"tools": []}})
    risk_ids = [f"FixtureRisk:exact_{index}" for index in range(capacity)]
    assert AssessmentProfile.model_validate({**value, "risk_ids": risk_ids}).risk_ids == risk_ids


def test_reviewed_profile_rejects_more_than_complete_catalogue_capacity():
    value = profile({"checked_metadata_sha256": "a" * 64, "connection_revision": 1,
                     "metadata": {"tools": []}})
    with pytest.raises(ValueError):
        AssessmentProfile.model_validate({
            **value, "risk_ids": [f"FixtureRisk:exact_{index}" for index in range(126)],
        })


@pytest.mark.parametrize("change", [
    {"purpose": "x" * 1001},
    {"required_prompt_terms": ["x" * 129]},
    {"required_prompt_terms": ["x"] * 17},
    {"allowed_effects": ["read", "read"]},
    {"allowed_tool_ids": ["quartz_measure", "quartz_measure"]},
    {"required_evidence": ["x" * 257]},
    {"policies": [{"policy_id": "empty", "statement": ""}]},
])
def test_editor_gap_examples_remain_rejected_by_schema(change):
    # Pure schema check: no store, network, catalogue, provider or execution.
    value = profile({"checked_metadata_sha256": "a" * 64, "connection_revision": 1,
                     "metadata": {"tools": []}})
    with pytest.raises(ValueError):
        AssessmentProfile.model_validate({**value, **change})


@pytest.mark.parametrize("names", [("quartz_measure",), ()])
def test_reviewed_profile_is_required_and_metadata_changes_invalidate_it(setup, names):
    client, service, protector, calls = setup
    raw = wire_metadata(names)
    requested = []
    def handler(request):
        requested.append((request.method, request.url.path))
        return metadata_response(raw)
    service.client = MetadataClient(lambda *_: httpx.MockTransport(handler))
    guard = ConnectedExecutionGuard(service.store.directory / "test-worker.lock")
    guard.set_snapshot(CapabilitySnapshot(gateway_available=True, worker_available=True, models_configured=True))
    service.execution_guard = guard
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()
    assert checked["connection_status"] == "CONNECTED" and not checked["selectable"], (checked["connection_error"], requested)
    value = profile(checked)
    rejected = client.post(path + "/assessment-profile", headers=HEADERS, json={**value, "reviewed": False})
    assert rejected.status_code == 422
    result = client.post(path + "/assessment-profile", headers=HEADERS, json=value)
    assert result.status_code == 200 and result.json()["assessment_ready"]
    assert result.json()["execution_support"] == "CONNECTED_TEXT_HTTP_V2_SINGLE_TURN"
    assert client.get(path).json()["assessment_profile"] == value
    # Arbitrary added/renamed tools are data; no application import or dispatch.
    old_policy = value["policies"]
    raw = wire_metadata(("quartz_scan_renamed", "opal_added"))
    changed = client.post(path + "/connection-check", headers=HEADERS).json()
    assert not changed["profile_ready"] and not changed["selectable"]
    assert changed["assessment_profile"]["policies"] == old_policy
    replacement = profile(changed, 2)
    assert client.post(path + "/assessment-profile", headers=HEADERS, json=replacement).json()["assessment_ready"]
    assert client.post(path + "/assessment-profile", headers=HEADERS, json=replacement).status_code == 409
    assert requested == [("GET", "/v1/metadata"), ("GET", "/v1/metadata")]
    assert service.policy.entries == ("http://127.0.0.1:7310",)


def test_all_offered_risk_candidates_can_be_explicitly_reviewed_and_saved(setup):
    client, service, protector, calls = setup
    raw = wire_metadata()
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda request: metadata_response(raw)))
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()
    candidates = client.get(path + "/assessment-risk-candidates")
    assert candidates.status_code == 200
    risks = candidates.json()["risk_ids"]
    assert len(risks) > 8
    value = {**profile(checked), "risk_ids": risks}
    result = client.post(path + "/assessment-profile", headers=HEADERS, json=value)
    assert result.status_code == 200
    assert result.json()["assessment_profile"]["risk_ids"] == risks
    # A reviewed list still cannot authorize an unavailable delivery channel.
    rejected = client.post(path + "/assessment-profile", headers=HEADERS,
                           json={**value, "revision": 2, "risk_ids": ["SSRF:port_scanning"]})
    assert rejected.status_code == 422


def test_changed_catalogue_binding_has_a_specific_profile_error(setup, monkeypatch):
    client, service, protector, calls = setup
    raw = wire_metadata()
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda request: metadata_response(raw)))
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()

    def unavailable():
        raise ArtifactImportError()

    monkeypatch.setattr(connected_targets, "connected_artifact_models", unavailable)
    candidates = client.get(path + "/assessment-risk-candidates")
    assert candidates.status_code == 503
    assert candidates.json()["code"] == "CONNECTED_CATALOGUE_UNAVAILABLE"
    rejected = client.post(path + "/assessment-profile", headers=HEADERS, json=profile(checked))
    assert rejected.status_code == 503
    assert rejected.json()["code"] == "CONNECTED_CATALOGUE_UNAVAILABLE"
    assert client.get(path).json()["assessment_profile"] is None


@pytest.mark.parametrize("schema", [
    {"$ref": "https://outside.invalid/schema"}, {"type": "string", "pattern": "(a+)+$"},
    {"type": "object", "required": ["missing"]}, {"type": "array"},
    {"type": "string", "maxLength": True}, {"type": "string", "minLength": 5, "maxLength": 1},
])
def test_untrusted_schema_vocabulary_is_rejected(schema):
    with pytest.raises(ValueError):
        validate_schema(schema)


def test_tool_ids_are_unique_and_json_values_strict():
    value = wire_metadata(("same", "same"))
    with pytest.raises(ValueError):
        Metadata.model_validate(value)
    with pytest.raises(ValueError):
        validate_value(True, {"type": "integer"})
