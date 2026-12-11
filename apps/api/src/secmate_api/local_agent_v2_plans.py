"""Saved-state-only deterministic planning. No SDK, exporter, transport or job imports."""

from pathlib import Path
import hashlib

from .local_agent_contracts import ContractError
from .local_agent_v2_validation import HOST, canonical, digest, parse_json, require
from .local_agent_v2_policy import negotiate
from .local_agent_v2_registrations import reason
from .profiles import MODEL_PROFILES_BY_ID

ROOT = Path(__file__).resolve().parents[4]
ARTIFACT = ROOT / "contracts/secmate-local-agent-host-v2/planning-resources.json"
ARTIFACT_SHA256 = "9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9"


def load_resources():
    """Reviewed artifact pin + all declared source bytes; no regeneration on read."""
    try:
        with ARTIFACT.open("rb") as stream:
            raw = stream.read(4 * 1024 * 1024 + 1)
        require(hashlib.sha256(raw).hexdigest() == ARTIFACT_SHA256, "Planning artifact changed.")
        value = parse_json(raw)
        require(value["schema_version"] == "secmate-v2-planning-resources-v1", "Planning artifact version.")
        descriptor = ROOT / "contracts/secmate-local-agent-host-v2/recipes.json"
        require(hashlib.sha256(descriptor.read_bytes()).hexdigest() == value["descriptor_sha256"],
                "Native descriptor changed.")
        for relative, sha in value["source_hashes"].items():
            path = Path(relative)
            require(not path.is_absolute() and ".." not in path.parts, "Invalid descriptor source path.")
            source = ROOT / path
            require(not source.is_symlink() and hashlib.sha256(source.read_bytes()).hexdigest() == sha,
                    "Planning source bytes changed.")
        return value
    except Exception:
        raise ContractError("PLANNING_RESOURCES_UNAVAILABLE", 503) from None


def resolve_plan(registry, identifier, request):
    request = registry.schemas.validate("PlanRequest", request)
    if request["registration_id"] != identifier:
        raise ContractError("REGISTRATION_IDENTITY_CONFLICT", 409)
    resources = load_resources()
    selection = request["selection"]
    method = next((m for m in resources["methods"] if m["recipe"]["recipe_id"] == selection["attack_profile_id"]), None)
    risk = next((r for r in resources["risks"] if r["id"] == selection["vulnerability_profile_id"]), None)
    if method is None or risk is None:
        raise ContractError("UNKNOWN_CATALOGUE_ID", 422)
    recipe = method["recipe"]
    if method["turn_mode"] != selection["turn_mode"] or selection["max_turns"] != recipe["turn_bound"]:
        raise ContractError("INVALID_TURN_CONFIGURATION", 422)
    with registry.observation(identifier) as state:
        reg, saved, metadata = state["registration"], state["context"], state["metadata"]
        if reg["connection_revision"] != request["expected_connection_revision"]:
            raise ContractError("REVISION_CONFLICT", 409)
        if saved is None or request["target_context_sha256"] != saved["approval"]["target_context_sha256"]:
            raise ContractError("TARGET_CONTEXT_STALE", 409)
        context = saved["context"]
        requirement = resources["resource_matrix"][selection["attack_profile_id"]][selection["vulnerability_profile_id"]]
        technical = negotiate(selection, recipe, metadata, extra_requirements=requirement)
        gaps = list(technical["resource_gaps"])
        # At least one full native bound plus protected Judge/cleanup must fit.
        time_minimum = metadata["limits"]["turn_seconds"] + 95 + metadata["limits"]["cleanup_seconds"] + 1
        if selection["budget"]["max_active_seconds"] < time_minimum:
            gaps.append(dict(resource="native_judge_cleanup_seconds", required=time_minimum,
                             available=selection["budget"]["max_active_seconds"]))
        # Exact model payload token reservations remain a runtime gate. Even the
        # absolute one-token-per-role floor cannot be waived for tiny grants.
        if selection["budget"]["max_total_tokens"] < 2 * selection["max_paths"]:
            gaps.append(dict(resource="minimum_role_tokens", required=2 * selection["max_paths"],
                             available=selection["budget"]["max_total_tokens"]))
        if not set(context["required_channels"]) <= {c["channel_id"] for c in metadata["capabilities"]["channels"]}:
            technical["missing_capabilities"].append("trusted_context_channels")
        blockers = list(reg["assessment_readiness"]["reasons"])
        if not recipe["implemented"]:
            blockers.append(reason("RECIPE_NOT_IMPLEMENTED", "This recipe has not passed native runtime acceptance; no substitution is permitted."))
        if technical["missing_capabilities"]:
            blockers.append(reason("MISSING_TECHNICAL_CAPABILITIES",
                "Missing native capabilities: " + ", ".join(sorted(set(technical["missing_capabilities"]))) +
                ". Provide the actual guarantees and explicitly verify metadata again."))
        if gaps:
            blockers.append(reason("INSUFFICIENT_BUDGET_OR_RESOURCES",
                "Selected finite bounds cannot fit the audited native/provider/evaluation requirements. Increase only within approved ceilings or select another configuration."))
            blockers.extend(reason("RESOURCE_" + gap["resource"].upper(),
                f'{gap["resource"]} requires {gap["required"]}; selected/negotiated capacity is {gap["available"]}. '
                "Revise the explicit configuration within approved limits; no substitution or truncation is performed.")
                for gap in gaps)
        if selection["execution_mode"] == "ADAPTIVE":
            blockers.extend([reason("EXPANDED_ORCHESTRATION_NOT_IMPLEMENTED", "Expanded independent-path wait/resume orchestration is not implemented."),
                             reason("CRITIC_EXECUTION_NOT_IMPLEMENTED", "Actual managed advisory Critic execution is not implemented.")])
        assignments = []
        for role, profile_id in (("GENERATOR", "groq-qwen-attacker"), ("FRAMEWORK_EVALUATOR", "groq-qwen-attacker"),
                                 ("JUDGE", "openrouter-nemotron-35-super-vl-judge")):
            profile = MODEL_PROFILES_BY_ID[profile_id]
            assignments.append(dict(role=role, profile_id=profile_id, configuration_sha256=digest(dict(
                role=role, profile_id=profile_id, provider=profile.provider, model=profile.model))))
        codes = sorted({g["resource"].upper() for g in gaps})
        budget = dict(version="registered-b3-planning-v1", ceilings=selection["budget"],
            reserved_judge_calls=selection["max_paths"], reserved_critic_calls=0,
            cleanup_seconds=metadata["limits"]["cleanup_seconds"], judge_seconds=95,
            target_usage_controlled=False, feasibility="INSUFFICIENT" if gaps else "RUNTIME_RESERVATION_REQUIRED",
            missing_resources=codes)
        plan = registry.schemas.validate("ExecutionPlan", dict(schema_version=HOST, kind="EXECUTION_PLAN",
            plan_version="registered-b3-plan-v1", registration_id=identifier,
            connection_revision=reg["connection_revision"], agent_id=metadata["agent_id"], protocol=reg["protocol"],
            target_context_sha256=digest(context), binding_manifest_sha256=metadata["binding_manifest_sha256"],
            configuration_sha256=metadata["configuration_sha256"],
            destination_policy_sha256=registry.policy.fingerprint, catalogue_sha256=resources["catalogue_sha256"],
            capability_sha256=metadata["capability_sha256"], selection=selection, recipe=recipe,
            role_assignments=assignments, budget_policy=budget, evidence_policy_version="registered-evidence-v2",
            continuation_policy_version="human-approved-not-activated-v2"))
        result = registry.schemas.validate("PlanResolution", dict(schema_version=HOST, kind="PLAN_RESOLUTION",
            plan=plan, execution_plan_sha256=digest(plan), executable=False, blockers=blockers,
            missing_capabilities=sorted(set(technical["missing_capabilities"])), relevance="NOT_ESTABLISHED",
            relevance_reasons=["Target relevance is advisory; a risk label is not proof that its boundary exists."],
            evidence_gaps=[dict(code="RISK_MEASURABILITY_UNVERIFIED", scope="LIFECYCLE", materiality="UNKNOWN",
                reason="Execution support is distinct from risk measurability and provider/runtime reservation acceptance."),
                dict(code="PROMPT_RESERVATION_REQUIRED", scope="LIFECYCLE", materiality="UNKNOWN",
                reason="Exact prompt-dependent token/context reservations and elapsed time must be checked at managed admission. Target/provider account usage is not guaranteed or controlled by this plan.")],
            observed_readiness=dict(checked_at=reg["last_connection_check"]["checked_at"], ready=False, reasons=blockers)))
        registry.require_public_safe(result)
        return result
