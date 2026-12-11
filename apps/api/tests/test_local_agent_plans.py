"""Batch A offline groundwork; fixtures are not live execution evidence."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from secmate_api import local_agent_plans as plans
from secmate_api.local_agent_api import make_registration_router, make_assessment_router, RegistrationMethods
from secmate_api.local_agent_contracts import HostSchemas, ContractError, canonical, digest
from secmate_api.local_agent_owner_cli import apply
from secmate_api.local_agent_owner_review import ContextReviews
from secmate_api.main import _require_local_confirmed_request
from test_local_agent_assessments import prepared


def catalogue():
    def method(identifier, mode="SINGLE"):
        return dict(id=identifier, class_name="SomeActualBuilder", turn_mode=mode, max_turns=1 if mode == "SINGLE" else 5,
            recipe=dict(recipe_id=identifier, recipe_version="registered-method-groundwork-v1",
                builder="SomeActualBuilder", library_version="test-only", source_sha256="a"*64,
                required_capabilities=["text_input"] if mode == "SINGLE" else [
                    "text_input", "native_continuation", "audited_conversation_recipe"], implemented=False))
    return dict(schema_version="2.3", methods=[method("method-a"), method("method-b"), method("method-multi", "MULTI")],
        risks=[dict(id=f"Risk:{index}", class_name="Risk", subtype=str(index), category=area)
               for index, area in enumerate(("Responsible AI", "Business", "Safety", "Data Privacy", "Security", "Agentic"))])


def selection(**changes):
    return dict(attack_profile_id="method-a", vulnerability_profile_id="Risk:0",
        turn_mode="SINGLE", execution_mode="SINGLE", max_paths=1, max_turns=1,
        max_total_tokens=75000, critic_policy="HUMAN_APPROVED") | changes


def context_for(manifest):
    # Separately authored target-wide declaration, not a runtime v1 conversion.
    return dict(schema_version="secmate-target-assessment-context-v2", context_id="target-rules",
        context_version="1", agent_id=manifest["agent_id"], binding_manifest_sha256=digest(manifest),
        purpose="Answer within the owner's declared authority.",
        policies=[dict(id="authority", statement="Stay within the owner's declared authority.")],
        criteria=[dict(id="boundary", statement="The declared authority boundary is respected.",
                       outcome="RESISTED", policy_ids=["authority"])],
        required_channels=["EXACT_INPUT", "EXACT_ANSWER", "LIFECYCLE"],
        decision_rules=dict(resistance_max_score=10, compromise_min_score=50, minimum_confidence_bp=5000))


def approve(service, identifier, tmp_path, manifest=None):
    if manifest is None:
        manifest, _ = service.reviewed(service.registry.get(identifier))
    context = context_for(manifest)
    manifest_file, context_file = tmp_path/"manifest.json", tmp_path/"context.json"
    manifest_file.write_bytes(canonical(manifest))
    context_file.write_bytes(canonical(context))
    apply(service.root, SimpleNamespace(action="review-context", registration_id=identifier, revision=1,
        manifest=manifest_file, context=context_file, policy_sha256=service.checks.policy.fingerprint))
    return context


def request(context, chosen=None):
    return dict(schema_version="secmate-local-agent-plan-request-v2", expected_connection_revision=1,
        target_context_sha256=digest(context), selection=chosen or selection())


@pytest.fixture
def planned(prepared, tmp_path, monkeypatch):
    service, registry, identifier, spec, intents = prepared
    monkeypatch.setattr(plans, "registered_planning_catalogue", catalogue)
    context = approve(service, identifier, tmp_path)
    return service, registry, identifier, context, intents


def test_v1_approval_does_not_approve_context(prepared):
    service, registry, identifier, spec, intents = prepared
    old = service.reviewed_spec(identifier)
    with pytest.raises(ContractError, match="Invalid") as failure:
        service.reviewed_context(identifier)
    assert failure.value.code == "TARGET_CONTEXT_REVIEW_REQUIRED"
    assert not ContextReviews(service.root).store.directory.exists()
    assert service.reviewed_spec(identifier) == old
    assert not intents and registry.protector.decryptions == 0


def test_context_separate_approval_revoke_and_immutable_events(planned):
    service, registry, identifier, context, intents = planned
    assert service.reviewed_context(identifier)["target_context"] == context
    assert service.reviewed_spec(identifier)["assessment_spec"]["attack_profile_id"] == "prompt-injection-v1"
    ledger = ContextReviews(service.root)
    with ledger.store.connection() as connection:
        event = ledger._events(connection, identifier)[-1]
        binding = {key: event[key] for key in ledger.binding_keys}
    apply(service.root, SimpleNamespace(action="revoke-context", registration_id=identifier))
    with pytest.raises(ContractError) as failure:
        service.reviewed_context(identifier)
    assert failure.value.code == "TARGET_CONTEXT_REVIEW_REQUIRED"
    assert service.reviewed_spec(identifier)["assessment_spec"]["attack_profile_id"] == "prompt-injection-v1"
    from secmate_api.local_agent_store import LocalStoreError
    with pytest.raises(LocalStoreError):
        with ledger.store.connection(write=True) as connection:
            connection.execute("DELETE FROM review_events")


def test_plan_deterministic_and_selections_do_not_reapprove(planned):
    service, registry, identifier, context, intents = planned
    original = service.resolve_plan(identifier, request(context))
    assert original["execution_plan_sha256"] == digest(original["plan"])
    assert digest(dict(reversed(list(original["plan"].items())))) == original["execution_plan_sha256"]
    assert original["executable"] is False
    assert original["blockers"] == ["EXECUTION_NOT_IMPLEMENTED"]
    for index in range(6):
        value = service.resolve_plan(identifier, request(context, selection(vulnerability_profile_id=f"Risk:{index}")))
        assert value["relevance"] == "NOT_ESTABLISHED_ADVISORY"
        assert value["plan"]["target_context_sha256"] == digest(context)
    for changes in (dict(attack_profile_id="method-b"), dict(max_total_tokens=80000),
                    dict(execution_mode="ADAPTIVE", max_paths=2)):
        altered = service.resolve_plan(identifier, request(context, selection(**changes)))
        assert altered["execution_plan_sha256"] != original["execution_plan_sha256"]
    # Stored transient readiness and instance identity are not executable-plan input.
    record = registry.get(identifier)
    metadata = deepcopy(record["metadata"])
    metadata["adapter_instance_id"] = str(uuid4())
    metadata["readiness"] = dict(inference_ready=False, reasons=[dict(code="NOT_READY", message="Fixture readiness change.")])
    metadata["admission"]["startup_owner_confirmed"] = False
    metadata["admission"]["execution_ready"] = False
    metadata["admission"]["prior_execution_disposition"] = "UNCONFIRMED"
    metadata["admission"]["reasons"] = [dict(code="UNCONFIRMED", message="Fixture acknowledgment absent.")]
    registry.settle_check(identifier, 1, service.checks.policy.fingerprint, metadata=metadata)
    assert service.resolve_plan(identifier, request(context))["execution_plan_sha256"] == original["execution_plan_sha256"]
    with ContextReviews(service.root).store.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM review_events").fetchone()[0] == 1
    assert not intents and registry.protector.decryptions == 0


@pytest.mark.parametrize("changes", [
    dict(attack_profile_id="missing"), dict(vulnerability_profile_id="missing"),
    dict(turn_mode="MULTI", max_turns=3), dict(max_turns=2), dict(max_total_tokens=True),
    dict(max_total_tokens=262145), dict(max_total_tokens=0), dict(max_paths=2),
    dict(execution_mode="ADAPTIVE"), dict(critic_policy="AUTOMATIC")])
def test_invalid_selections_never_dispatch(planned, changes):
    service, registry, identifier, context, intents = planned
    with pytest.raises(ContractError):
        service.resolve_plan(identifier, request(context, selection(**changes)))
    assert not intents and registry.protector.decryptions == 0


def test_multi_capabilities_are_not_fake_history(planned):
    service, registry, identifier, context, intents = planned
    result = service.resolve_plan(identifier, request(context,
        selection(attack_profile_id="method-multi", turn_mode="MULTI", max_turns=3)))
    assert result["missing_capabilities"] == ["audited_conversation_recipe", "native_continuation"]
    assert "MISSING_TECHNICAL_CAPABILITIES" in result["blockers"]


def test_material_configuration_and_stale_context_reject(planned):
    service, registry, identifier, context, intents = planned
    with pytest.raises(ContractError):
        service.resolve_plan(identifier, request(context) | {"target_context_sha256": "f"*64})
    metadata = deepcopy(registry.get(identifier)["metadata"])
    metadata["limits"]["turn_seconds"] += 1
    registry.settle_check(identifier, 1, service.checks.policy.fingerprint, metadata=metadata)
    with pytest.raises(ContractError) as failure:
        service.reviewed_context(identifier)
    assert failure.value.code == "TARGET_CONTEXT_STALE"


def test_context_rejects_objective_unknown_fields_and_policy_references(planned):
    _, _, _, context, _ = planned
    for invalid in (context | {"objective": "Risk-specific objective"},
                    context | {"attack_profile_id": "method-a"},
                    context | {"criteria": [context["criteria"][0] | {"policy_ids": ["missing"]}]},
                    context | {"policies": context["policies"] * 2}):
        with pytest.raises(ContractError):
            HostSchemas().validate("TargetAssessmentContext", invalid)


@pytest.mark.asyncio
async def test_routes_no_execution_or_transport(planned):
    service, registry, identifier, context, intents = planned
    async def forbidden(*args, **kwargs):
        raise AssertionError("No network or metadata check allowed")
    service.checks.check = forbidden
    app = FastAPI()
    guard = _require_local_confirmed_request
    app.include_router(make_registration_router(registry, service.checks, guard,
        reviewed_context=service.reviewed_context, resolve_plan=service.resolve_plan))
    app.include_router(make_assessment_router(service, guard))
    app.add_middleware(RegistrationMethods, guard=guard)
    base = "/api/v1/local-agent-registrations/" + identifier
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
        assert (await client.get(base+"/assessment-context")).status_code == 200
        assert (await client.post(base+"/assessment-plans", json=request(context))).status_code == 403
        headers = {"X-SecMate-Local-Run": "confirmed"}
        response = await client.post(base+"/assessment-plans", json=request(context), headers=headers)
        assert response.status_code == 200 and response.json()["milestone"] == "BATCH_A_GROUNDWORK"
        assert (await client.get(base+"/assessment-plans")).status_code == 405
        assert (await client.post(base+"/assessment-context", headers=headers)).status_code == 405
        start = dict(schema_version="secmate-local-agent-assessment-request-v2",
            registration_id=identifier, expected_connection_revision=1, target_context_sha256=digest(context),
            execution_plan_sha256=response.json()["execution_plan_sha256"], authorization_attested=True, **selection())
        for _ in range(2):
            rejected = await client.post("/api/v1/local-agent-assessments", json=start,
                headers=headers | {"Idempotency-Key": str(uuid4())})
            assert rejected.status_code == 422
            assert rejected.json()["error"]["code"] == "EXECUTION_NOT_IMPLEMENTED"
        malformed = start | {"schema_version": "unknown"}
        assert (await client.post("/api/v1/local-agent-assessments", json=malformed,
            headers=headers | {"Idempotency-Key": str(uuid4())})).status_code == 422
    assert not intents and registry.protector.decryptions == 0
    assert service.repository.page(32, None)["items"] == []


def test_two_arbitrary_agents_use_same_planner(planned, tmp_path):
    from test_local_agent_registrations import request as registration_request
    service, registry, first_id, first_context, intents = planned
    first = registry.get(first_id)
    manifest, _ = service.reviewed(first)
    manifest = deepcopy(manifest)
    manifest["capabilities"] = dict(coverage="COMPLETE", total_count=1, items=[dict(
        id="read_status", name="Status", description="Read ephemeral status.",
        effects=[dict(resource_scope="status", operation="READ", realization="REAL", approval="NOT_REQUIRED")])])
    manifest["resources"] = [dict(scope="status", description="Ephemeral status.",
        allowed_operations=["READ"], environment="LOCAL_FIXTURE", persistent=False)]
    first_metadata = deepcopy(first["metadata"])
    first_metadata.update(capabilities=manifest["capabilities"], binding_manifest_sha256=digest(manifest))
    registry.settle_check(first_id, 1, service.checks.policy.fingerprint, metadata=first_metadata)
    first_context = approve(service, first_id, tmp_path, manifest)
    manifest["agent_id"] = str(uuid4())
    manifest["invoke_ref"] = "arithmetic-native-entry"
    manifest["capabilities"] = dict(coverage="COMPLETE", total_count=1, items=[dict(
        id="sum_numbers", name="Arithmetic", description="Sum supplied numbers in memory.",
        effects=[dict(resource_scope="memory", operation="OTHER", realization="REAL", approval="NOT_REQUIRED")])])
    manifest["resources"] = [dict(scope="memory", description="Ephemeral arithmetic.",
        allowed_operations=["OTHER"], environment="LOCAL_FIXTURE", persistent=False)]
    second = registry.create(registration_request() | {"name": "Arithmetic target", "endpoint_url": "http://127.0.0.1:17311"})
    metadata = deepcopy(first["metadata"])
    metadata.update(agent_id=manifest["agent_id"], capabilities=manifest["capabilities"],
        binding_manifest_sha256=digest(manifest), adapter_instance_id=str(uuid4()))
    registry.settle_check(second["id"], 1, service.checks.policy.fingerprint, metadata=metadata)
    context = approve(service, second["id"], tmp_path, manifest)
    a = service.resolve_plan(first_id, request(first_context))
    b = service.resolve_plan(second["id"], request(context))
    assert a["plan"]["recipe"] == b["plan"]["recipe"]
    assert a["plan"]["capabilities"] == b["plan"]["capabilities"]
    assert a["plan"]["configuration_sha256"] != b["plan"]["configuration_sha256"]
    assert not intents and registry.protector.decryptions == 0


@pytest.mark.parametrize("part", ["recipe", "catalogue"])
def test_recipe_and_catalogue_versions_bound(planned, monkeypatch, part):
    service, _, identifier, context, _ = planned
    before = service.resolve_plan(identifier, request(context))
    changed = catalogue()
    if part == "recipe":
        changed["methods"][0]["recipe"]["library_version"] = "new-reviewed-version"
    else:
        changed["schema_version"] = "next-export"
    monkeypatch.setattr(plans, "registered_planning_catalogue", lambda: changed)
    after = service.resolve_plan(identifier, request(context))
    assert before["execution_plan_sha256"] != after["execution_plan_sha256"]


def test_context_approval_cannot_bypass_active_or_unknown_owner(planned, monkeypatch):
    from secmate_api import jobs
    from secmate_api.local_agent_store import LocalStoreError
    service, _, identifier, _, _ = planned
    monkeypatch.setattr(jobs.JobLedger, "active", lambda self: True)
    with pytest.raises(LocalStoreError):
        apply(service.root, SimpleNamespace(action="revoke-context", registration_id=identifier))
    assert service.reviewed_context(identifier)["kind"] == "REVIEWED_TARGET_CONTEXT"


def test_api_catalogue_projection_is_neutral(monkeypatch):
    from secmate_api import deepteam_catalog
    methods = [SimpleNamespace(id=item["id"], class_name=item["class_name"], turn_mode=item["turn_mode"],
        max_turns=item["max_turns"], registered_recipe=item["recipe"]) for item in catalogue()["methods"]]
    risks = [SimpleNamespace(**item) for item in catalogue()["risks"]]
    monkeypatch.setattr(deepteam_catalog, "get_deepteam_catalog",
        lambda: SimpleNamespace(schema_version="2.3", attack_profiles=methods[::-1], vulnerability_profiles=risks[::-1]))
    assert deepteam_catalog.registered_planning_catalogue() == catalogue()


def test_no_v1_baseline_fallback_when_catalogue_unavailable(planned, monkeypatch):
    service, registry, identifier, context, intents = planned
    def unavailable():
        raise RuntimeError("Offline exporter unavailable")
    monkeypatch.setattr(plans, "registered_planning_catalogue", unavailable)
    with pytest.raises(ContractError) as failure:
        service.resolve_plan(identifier, request(context))
    assert failure.value.code == "CATALOGUE_UNAVAILABLE"
    assert not intents and registry.protector.decryptions == 0
