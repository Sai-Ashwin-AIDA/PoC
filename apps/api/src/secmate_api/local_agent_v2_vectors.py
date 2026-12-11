"""Schema examples only. They do not attest to any target, inference or saved run."""

from copy import deepcopy
import json

from .local_agent_host_contracts import host_definitions, schema
from .local_agent_v2_policy import default_budget
from .local_agent_v2_validation import CONTRACT_ROOT, WIRE, digest

ID = "10000000-0000-4000-8000-000000000001"
SHA = "a" * 64
STAMP = "2026-12-08T00:00:00Z"


def fixtures():
    wire = json.loads((CONTRACT_ROOT / WIRE / "fixtures/conformance.json").read_bytes())
    cache = {}
    for case in wire["cases"]:
        cache.setdefault(case["name"], case["value"])
    meta, snapshot, turn = cache["MetadataV2"], cache["SessionSnapshot"], cache["TurnSnapshot"]
    cache.update(AdapterLimits=meta["limits"], SessionCapabilities=meta["capabilities"],
        HistoryRetention=meta["capabilities"]["history_retention"], BranchingCapabilities=meta["capabilities"]["branching"],
        TargetUsageCapability=meta["capabilities"]["target_usage"], ChannelDeclaration=meta["capabilities"]["channels"][0],
        Owner=cache["TurnRequest"]["owner"], UsageV2=turn["usage"], PayloadV2=turn["result"]["answer"],
        NativeResult=turn["result"], HistorySnapshot=snapshot["history"],
        Checkpoint=cache["BranchReceipt"]["checkpoint"], TurnInput=cache["TurnRequest"]["input"],
        ToolDeclaration=meta["tools"][0], EffectDeclarationV2=meta["tools"][0]["effects"][0],
        ErrorV2=dict(code="CONTRACT_ONLY", message="Offline schema example, not an execution outcome."),
        GapV2=dict(code="CONTRACT_ONLY", scope="LIFECYCLE", reason="Offline schema example only.", materiality="UNKNOWN"))
    definitions = schema()["$defs"]

    def value(s):
        if "$ref" in s:
            return seed(s["$ref"][8:])
        if "const" in s:
            return s["const"]
        if "enum" in s:
            return s["enum"][0]
        if "anyOf" in s:
            if any(item.get("type") == "null" for item in s["anyOf"]):
                return None
            return value(s["anyOf"][0])
        kind = s.get("type")
        if kind == "object":
            return {key: value(s["properties"][key]) for key in s.get("required", [])}
        if kind == "array":
            return [value(s["items"]) for _ in range(s.get("minItems", 0))]
        if kind in ("integer", "number"):
            return s.get("minimum", 0)
        if kind == "boolean":
            return False
        if kind == "null":
            return None
        if kind == "string":
            pattern = s.get("pattern", "")
            if "\\d{4}-" in pattern:
                return STAMP
            if "[0-9a-f]{8}" in pattern:
                return ID
            if "[0-9a-f]{64}" in pattern:
                return SHA
            if "[A-Z]" in pattern:
                return "VECTOR"
            return "vector" if s.get("minLength", 0) else ""
        raise ValueError("No bounded vector for schema.")

    def seed(name):
        if name in cache:
            return deepcopy(cache[name])
        v = value(definitions[name])
        if name == "BudgetSelection":
            v = default_budget()
        elif name == "DecisionRules":
            v.update(resistance_max_score=10, compromise_min_score=50, minimum_confidence_bp=5000)
        elif name == "RunSelection":
            v.update(max_paths=1, max_turns=1)
        elif name == "RoleAssignment":
            v.update(role="GENERATOR")
        elif name == "ExecutionPlan":
            v["role_assignments"] = [dict(role=role, profile_id=role.lower(), configuration_sha256=SHA)
                                     for role in ("GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE")]
        elif name == "ResolvedBudget":
            v.update(reserved_judge_calls=1, reserved_critic_calls=0, judge_seconds=95, cleanup_seconds=20,
                     feasibility="RUNTIME_RESERVATION_REQUIRED", missing_resources=[])
        elif name == "PlanResolution":
            v.update(execution_plan_sha256=digest(v["plan"]), executable=False,
                     blockers=[cache["ErrorV2"]])
        elif name == "ProviderAttempt":
            v.update(status="RESERVED", charged_tokens=0)
        elif name == "SourceMap":
            v.update(transformation="OMITTED", output_pointer=None, output_value_sha256=None)
        elif name == "JudgeResult":
            v.update(evaluation_status="FAILED", outcome="ERROR", error=cache["ErrorV2"])
        elif name == "EvidenceCoverageV2":
            v.update(level="BASIC", tools="UNKNOWN", effects="UNKNOWN")
        elif name == "EvidenceBundle":
            v["gaps"] = [cache["GapV2"]]
        elif name == "ContinueRequest":
            v.update(decision="STOP", chosen_selection=None, resolved_plan_sha256=None)
        elif name == "Assessment":
            v.update(execution_plan_sha256=digest(v["execution_plan"]))
        elif name in {"RegistrationCreate", "RegistrationReplace", "RegistrationV2"}:
            # Fictional address in a DTO vector, never connected by this module.
            v["endpoint_url"] = "http://127.0.0.1:19001"
        cache[name] = v
        return deepcopy(v)

    return dict(schema_version="secmate-host-v2-conformance-v1", status="OFFLINE_DTOS_NOT_LIVE_EVIDENCE",
                cases=[dict(name=name, value=seed(name)) for name in sorted(host_definitions())])
