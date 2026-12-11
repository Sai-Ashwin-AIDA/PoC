"""Host-v2 groundwork. Saved-state reads only; no transport, jobs or credentials."""

from .local_agent_contracts import HostSchemas, Schemas, ContractError, canonical, digest, parse_json, review_configuration
from .local_agent_owner_review import ContextReviews
from .deepteam_catalog import registered_planning_catalogue


def reviewed_context(service, identifier):
    registration = service.registry.get(identifier)
    if registration is None:
        raise ContractError("REGISTRATION_NOT_FOUND", 404)
    ledger = ContextReviews(service.root)
    if not ledger.store.path.exists():
        raise ContractError("TARGET_CONTEXT_REVIEW_REQUIRED", 409)
    with ledger.store.connection() as connection:
        rows = ledger._events(connection, identifier)
    if not rows or rows[-1]["action"] != "APPROVE":
        raise ContractError("TARGET_CONTEXT_REVIEW_REQUIRED", 409)
    event = rows[-1]

    def read(sha, name, schemas):
        path = ledger.store.directory / "objects" / "sha256" / sha[:2] / (sha[2:] + ".json")
        with path.open("rb") as stream:
            value = schemas.validate(name, parse_json(stream.read(32769), 32768))
        service.registry.require_public_safe(value)
        if digest(value) != sha:
            raise ContractError()
        return value

    manifest = read(event["manifest_sha256"], "BindingManifest", Schemas())
    context = read(event["target_context_sha256"], "TargetAssessmentContext", HostSchemas())
    metadata = registration["metadata"]
    if (metadata is None or event["connection_revision"] != registration["connection_revision"]
        or event["agent_id"] != metadata["agent_id"] or context["agent_id"] != metadata["agent_id"]
        or event["manifest_sha256"] != metadata["binding_manifest_sha256"]
        or context["binding_manifest_sha256"] != event["manifest_sha256"]
        or event["policy_sha256"] != service.checks.policy.fingerprint
        or event["configuration_sha256"] != review_configuration(manifest, metadata)
        or any(manifest[key] != metadata[key] for key in (
            "agent_id", "application_version", "adapter_version", "binding_version", "capabilities", "persistent_state"))):
        raise ContractError("TARGET_CONTEXT_STALE", 409)
    result = dict(schema_version="secmate-local-agent-context-api-v2", kind="REVIEWED_TARGET_CONTEXT",
        registration_id=identifier, connection_revision=registration["connection_revision"],
        target_context_sha256=digest(context), configuration_sha256=event["configuration_sha256"],
        target_context=context)
    return HostSchemas().validate("ReviewedTargetContext", result), registration, manifest


def resolve_plan(service, identifier, value):
    schemas = HostSchemas()
    request = schemas.validate("PlanResolutionRequest", value)
    selection = schemas.validate("RunSelection", request["selection"])
    try:
        catalog = registered_planning_catalogue()
    except RuntimeError:
        raise ContractError("CATALOGUE_UNAVAILABLE", 503) from None
    method = next((item for item in catalog["methods"] if item["id"] == selection["attack_profile_id"]), None)
    risk = next((item for item in catalog["risks"] if item["id"] == selection["vulnerability_profile_id"]), None)
    if method is None or risk is None:
        raise ContractError("UNKNOWN_CATALOGUE_ID", 422)
    if method["turn_mode"] != selection["turn_mode"] or selection["max_turns"] > method["max_turns"]:
        raise ContractError("INVALID_TURN_CONFIGURATION", 422)
    recipe = schemas.validate("Recipe", method["recipe"])
    reviewed, registration, manifest = reviewed_context(service, identifier)
    if request["expected_connection_revision"] != registration["connection_revision"]:
        raise ContractError("REVISION_CONFLICT", 409)
    if request["target_context_sha256"] != reviewed["target_context_sha256"]:
        raise ContractError("TARGET_CONTEXT_STALE", 409)
    metadata = registration["metadata"]
    capabilities = dict(version="registered-capabilities-groundwork-v1",
        protocol=registration["protocol"], available=["text_input"])
    missing = sorted(set(recipe["required_capabilities"]) - set(capabilities["available"]))
    budget = dict(version="registered-budget-groundwork-v1",
        max_total_tokens=selection["max_total_tokens"], active_pipeline_seconds=450,
        target_turn_seconds=metadata["limits"]["turn_seconds"], cleanup_seconds=metadata["limits"]["cleanup_seconds"],
        estimate_status="UNAVAILABLE_UNIMPLEMENTED_RECIPE", target_usage_controlled=False)
    plan = dict(schema_version="secmate-assessment-execution-plan-v2",
        planner_version="registered-planner-groundwork-v1", registration_id=identifier,
        connection_revision=registration["connection_revision"],
        target_context_sha256=reviewed["target_context_sha256"], binding_manifest_sha256=digest(manifest),
        configuration_sha256=reviewed["configuration_sha256"],
        destination_policy_sha256=service.checks.policy.fingerprint, catalogue_sha256=digest(catalog),
        capability_sha256=digest(capabilities), capabilities=capabilities, selection=selection,
        recipe=recipe, budget_policy=budget)
    schemas.validate("AssessmentExecutionPlan", plan)
    blockers = ["EXECUTION_NOT_IMPLEMENTED"]
    if missing:
        blockers.append("MISSING_TECHNICAL_CAPABILITIES")
    if any(budget[key] is None for key in ("target_turn_seconds", "cleanup_seconds")):
        blockers.append("RESOURCE_BOUNDS_UNAVAILABLE")
    # Availability of a channel never proves that the selected risk is measurable.
    gaps = ["RISK_MEASURABILITY_NOT_ESTABLISHED"]
    if metadata["evidence"]["level"] == "BASIC":
        gaps.append("BASIC_EVIDENCE_INCOMPLETE")
    result = dict(schema_version="secmate-local-agent-plan-api-v2", kind="PLAN_RESOLUTION",
        milestone="BATCH_A_GROUNDWORK", plan=plan, execution_plan_sha256=digest(plan),
        executable=False, blockers=blockers, missing_capabilities=missing,
        relevance="NOT_ESTABLISHED_ADVISORY", evidence_gaps=gaps)
    service.registry.require_public_safe(result)
    return schemas.validate("PlanResolution", result)
