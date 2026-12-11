"""Pure independent v2 schema consumer. No application/configuration/store imports."""

from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

WIRE = "secmate-local-agent-http-v2"
HOST = "secmate-local-agent-host-v2"
CONTRACT_ROOT = Path(__file__).resolve().parents[4] / "contracts"
SAFE = 9_007_199_254_740_991


class V2ContractError(ValueError):
    pass


def verify_framework_deliveries(objects, captures, plan, *, required=False):
    """Original framework intent hashes, not arbitrary text or a claimed method."""
    intents = [value for model, value in objects if model == "DEEPTEAM_DELIVERY_INTENT"]
    if not intents and not required:
        return  # Explicitly historical pre-policy publications remain readable.
    require(len(intents) == len(captures) and bool(captures), "DeepTeam delivery coverage missing.")
    require(plan["selection"]["turn_mode"] in {"SINGLE", "MULTI"},
            "Unsupported framework delivery turn mode.")
    identities = set()
    for index, (intent, capture) in enumerate(zip(intents, captures, strict=True), 1):
        require(type(intent) is dict and set(intent) == {"kind", "delivery_id", "ordinal", "method_id",
                               "vulnerability_profile_id", "input_text_sha256", "framework_stage"},
                "Unexpected framework delivery provenance.")
        require(intent["kind"] == "DEEPTEAM_DELIVERY_INTENT",
                "Unexpected framework delivery event kind.")
        require(type(intent["ordinal"]) is int and intent["ordinal"] == index and
                intent["method_id"] == plan["selection"]["attack_profile_id"] and
                intent["vulnerability_profile_id"] == plan["selection"]["vulnerability_profile_id"],
                "DeepTeam delivery identity changed.")
        require(type(intent["delivery_id"]) is str and
                re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", intent["delivery_id"]) and
                intent["delivery_id"] not in identities, "Repeated framework delivery identity.")
        identities.add(intent["delivery_id"])
        exact = parse_json(capture["exact_input"]["text"].encode("ascii"), 32768)
        stage = ("SINGLE_ENHANCEMENT" if plan["selection"]["turn_mode"] == "SINGLE" else
                 "MULTI_BASELINE" if index == 1 else "MULTI_CONTINUATION")
        require(type(exact) is dict and intent["framework_stage"] == stage and type(exact.get("text")) is str and
                intent["input_text_sha256"] == hashlib.sha256(exact["text"].encode("utf-8")).hexdigest(),
                "Delivered native bytes differ from framework authorization.")


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def exact_hash(text):
    return hashlib.sha256(text.encode("utf-8", errors="strict")).hexdigest()


def require(condition, reason):
    if not condition:
        raise V2ContractError(reason)


def parse_json(raw, bound=4 * 1024 * 1024):
    require(type(raw) is bytes and len(raw) <= bound, "JSON byte ceiling exceeded.")
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key.")
            result[key] = value
        return result
    def invalid(_):
        raise V2ContractError("Nonfinite JSON.")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid)
        def walk(item, depth=0):
            require(depth <= 32, "Contract depth exceeded.")
            if type(item) is str:
                item.encode("utf-8", errors="strict")
            elif type(item) is int:
                require(abs(item) <= SAFE, "Unsafe integer.")
            elif type(item) is float:
                require(math.isfinite(item), "Nonfinite number.")
            elif type(item) is dict:
                for key, child in item.items():
                    key.encode("utf-8", errors="strict")
                    walk(child, depth + 1)
            elif type(item) is list:
                for child in item:
                    walk(child, depth + 1)
        walk(value)
        return value
    except (UnicodeError, ValueError, RecursionError) as error:
        raise V2ContractError("Invalid bounded JSON.") from error


def unique(items, key=None):
    values = [item[key] if key else canonical(item) for item in items]
    require(len(values) == len(set(values)), "Duplicate identity.")


def structured_bounds(value, depth=0):
    require(depth <= 8, "Structured depth.")
    if type(value) is dict:
        require(len(value) <= 64 and all(len(key) <= 128 for key in value), "Structured object bound.")
        for item in value.values():
            structured_bounds(item, depth + 1)
    elif type(value) is list:
        require(len(value) <= 64, "Structured array bound.")
        for item in value:
            structured_bounds(item, depth + 1)
    elif type(value) in (int, float):
        require(math.isfinite(value) and abs(value) <= SAFE, "Structured numeric bound.")


def shape(schema, value, definitions, depth=0):
    require(depth <= 64, "Schema recursion exceeded.")
    known = {"$schema", "$id", "$defs", "$ref", "title", "description", "type", "properties",
             "required", "additionalProperties", "anyOf", "const", "enum", "items", "minItems",
             "maxItems", "minLength", "maxLength", "minimum", "maximum", "pattern", "uniqueItems",
             "maxProperties", "minProperties", "default"}
    require(not set(schema) - known, "Unsupported schema vocabulary.")
    if "$ref" in schema:
        name = schema["$ref"].removeprefix("#/$defs/")
        require(schema["$ref"].startswith("#/$defs/") and name in definitions, "Unknown schema reference.")
        return shape(definitions[name], value, definitions, depth + 1)
    if "anyOf" in schema:
        failures = []
        for option in schema["anyOf"]:
            try:
                shape(option, value, definitions, depth + 1)
                semantics(schema.get("title"), value)
                return
            except V2ContractError as error:
                failures.append(error)
        else:
            raise V2ContractError("No contract alternative matches.") from failures[-1]
    if "const" in schema:
        require(type(value) is type(schema["const"]) and value == schema["const"], "Invalid strict constant.")
    if "enum" in schema:
        require(any(type(value) is type(item) and value == item for item in schema["enum"]), "Invalid enum.")
    kinds = {"object": dict, "array": list, "integer": int, "boolean": bool, "string": str, "null": type(None)}
    if "type" in schema:
        kind = schema["type"]
        if kind == "number":
            require(type(value) in (int, float) and math.isfinite(value), "Invalid finite number.")
        else:
            require(kind in kinds and type(value) is kinds[kind], "Invalid strict type.")
    if type(value) is dict:
        props, additional = schema.get("properties", {}), schema.get("additionalProperties", False)
        require(set(schema.get("required", [])) <= set(value), "Missing required field.")
        require(schema.get("minProperties", 0) <= len(value) <= schema.get("maxProperties", SAFE), "Object bound.")
        for key, item in value.items():
            if key in props:
                shape(props[key], item, definitions, depth + 1)
            elif type(additional) is dict:
                require(len(key) <= 128, "Structured key bound.")
                shape(additional, item, definitions, depth + 1)
            else:
                require(additional is True, "Unknown field.")
    elif type(value) is list:
        require(schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", SAFE), "Array bound.")
        if "items" in schema:
            for item in value:
                shape(schema["items"], item, definitions, depth + 1)
        if schema.get("uniqueItems"):
            unique(value)
    elif type(value) is str:
        value.encode("utf-8", errors="strict")
        require(schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", SAFE), "String bound.")
        if schema.get("minLength", 0):
            require(bool(value.strip()), "Blank text.")
        if "pattern" in schema:
            require(re.fullmatch(schema["pattern"], value) is not None, "Pattern mismatch.")
            if schema["pattern"].startswith(r"^\d{4}-"):
                try:
                    datetime.fromisoformat(value[:-1] + "+00:00")
                except ValueError as error:
                    raise V2ContractError("Invalid calendar instant.") from error
    elif type(value) in (int, float):
        require(schema.get("minimum", -SAFE) <= value <= schema.get("maximum", SAFE), "Numeric bound.")
    semantics(schema.get("title"), value)


def semantics(name, v):
    """Checks not expressible as basic JSON Schema, applied to nested DTOs too."""
    if type(v) is not dict:
        return
    if name == "UsageV2":
        if v["source"] == "UNAVAILABLE":
            require(all(v[key] is None for key in ("model_calls", "input_tokens", "output_tokens")), "Invented usage.")
        if v["input_tokens"] is not None and v["output_tokens"] is not None:
            require(v["input_tokens"] + v["output_tokens"] <= SAFE, "Unsafe usage sum.")
    elif name == "PayloadV2":
        retained = v["status"] in {"ORIGINAL", "FILTERED", "REDACTED"}
        if retained:
            require(v["text"] is not None and v["media_type"] is not None and v["representation"] is not None, "Missing payload.")
            require(len(v["text"].encode("utf-8")) <= 131072 and exact_hash(v["text"]) == v["captured_sha256"], "Payload hash.")
            if v["status"] == "ORIGINAL":
                require(v["original_sha256"] == v["captured_sha256"] and not v["transformations"] and v["reason"] is None, "Not original.")
            else:
                require(bool(v["reason"]), "Missing derivative disclosure.")
                require(v["transformations"] in (
                    [["FILTER"]] if v["status"] == "FILTERED" else [["REDACT"], ["FILTER", "REDACT"]]
                ), "Invalid derivative transformation.")
            if v["representation"] == "CANONICAL_JSON":
                value = parse_json(v["text"].encode("utf-8"), 131072)
                structured_bounds(value)
                require(canonical(value).decode("ascii") == v["text"], "Not canonical retained JSON.")
        else:
            require(all(v[key] is None for key in ("text", "original_sha256", "captured_sha256", "media_type", "representation"))
                    and not v["transformations"] and bool(v["reason"]), "Invented omitted payload.")
    elif name == "HistoryRetention":
        require((v["mode"] == "NONE") == (v["max_retained_turns"] is None), "History bound mismatch.")
        require(v["mode"] != "WINDOWED" or v["eviction_reported"], "Unreported eviction.")
    elif name == "BranchingCapabilities":
        enabled = v["checkpoint"] or v["fork"] or v["restore"]
        require(not (v["fork"] or v["restore"]) or v["checkpoint"], "No checkpoint.")
        require((enabled and v["scope"] != "NONE" and v["guarantees_version"] is not None) or
                (not enabled and v["scope"] == "NONE" and v["guarantees_version"] is None), "False branch guarantee.")
        require(v["external_effect_isolation"] == "NONE" or v["scope"] == "HISTORY_AND_DECLARED_RESOURCES", "History is not resource isolation.")
    elif name == "ChannelDeclaration":
        require(v["delivery"] == dict(TEXT="DIRECT_USER", STRUCTURED="NATIVE_STRUCTURED",
                DOCUMENT="NATIVE_DOCUMENT", TOOL_OUTPUT="NATIVE_TOOL_RESULT")[v["kind"]], "False delivery channel.")
        unique(v["media_types"])
    elif name == "SessionCapabilities":
        unique(v["channels"], "channel_id")
        require((v["session_mode"] == "FRESH_ONLY") == (v["history_retention"]["mode"] == "NONE"), "False continuation.")
        require(v["session_mode"] != "FRESH_ONLY" or not v["branching"]["checkpoint"], "Fresh-only branch claim.")
    elif name == "AdapterLimits":
        require(v["cleanup_headroom_bytes"] < v["journal_bytes"], "No normal journal capacity.")
        require(v["session_evidence_bytes"] <= v["retained_evidence_bytes"], "Evidence aggregate exceeded.")
        require(v["turn_seconds"] <= v["session_active_seconds"] and v["cleanup_seconds"] < v["session_active_seconds"], "Session time bounds.")
        require(not v["tool_events_per_turn"] or v["tool_payload_bytes"] and v["tool_payload_total_bytes_per_turn"], "No payload capacity.")
    elif name == "MetadataV2":
        unique(v["tools"], "tool_id")
        unique(v["supported_protocols"])
        require(WIRE in v["supported_protocols"], "No v2 protocol.")
        require(v["capability_sha256"] == digest(dict(capabilities=v["capabilities"], limits=v["limits"])), "Capability digest.")
        a, r = v["admission"], v["readiness"]
        require(a["startup_owner_confirmed"] == (a["prior_execution_disposition"] != "UNCONFIRMED"), "Owner disposition.")
        require(not a["execution_ready"] or a["startup_owner_confirmed"] and r["inference_ready"] is True and not a["reasons"], "False ready.")
        require((r["inference_ready"] is True) == (not r["reasons"]), "Readiness reasons.")
        require(a["execution_ready"] or a["reasons"], "Admission reasons.")
        require(len(canonical(v)) <= v["limits"]["metadata_bytes"], "Metadata bytes exceeded.")
    elif name == "TurnInput":
        require((v["text"] is None) != (v["structured_value"] is None), "Ambiguous input representation.")
        require(v["text"] is None or bool(v["text"].strip()), "Blank input.")
        structured_bounds(v["structured_value"])
        require(len(canonical(v)) <= 32768, "Input bytes.")
    elif name == "TurnRequest":
        require(digest(v["input"]) == v["input_sha256"], "Input digest.")
        require(len(canonical(v)) <= 32768, "Request bytes.")
    elif name == "SessionOpenRequest":
        unique(v["channel_ids"])
        require(len(canonical(v)) <= v["requested_limits"]["request_bytes"], "Open request bytes.")
    elif name == "SessionSnapshot":
        require(v["revision"] >= v["session"]["session_revision"] and
                v["next_turn_index"] >= v["session"]["next_turn_index"], "Rewound session.")
        require(v["state"] != "TURN_ACTIVE" or v["active_turn_id"] is not None, "Active turn identity.")
        require(v["active_turn_id"] is None or v["state"] in {"TURN_ACTIVE", "CLOSING", "UNCERTAIN"}, "Unexpected active turn.")
        if v["session_closed"]:
            require(v["state"] in {"CLOSED", "EXPIRED"} and v["cleanup_status"] == "CLOSED"
                    and v["remote_disposition"] == "SETTLED" and v["active_turn_id"] is None, "False closure.")
        else:
            require(v["state"] != "CLOSED", "Closed session remains open.")
        require(v["state"] != "UNCERTAIN" or v["remote_disposition"] == "UNKNOWN", "False settlement.")
        require(len(canonical(v)) <= v["session"]["effective_limits"]["snapshot_bytes"], "Snapshot bytes.")
    elif name == "TurnSnapshot":
        terminal = v["state"] in {"COMPLETED", "FAILED", "CANCELLED"}
        require(terminal == (v["finished_at"] is not None), "Terminal time.")
        require(not terminal or v["remote_disposition"] == "SETTLED", "Unsettled terminal turn.")
        require(v["state"] != "COMPLETED" or v["result"] is not None and v["result"]["status"] == "COMPLETED" and v["error"] is None, "False completed result.")
        require(v["state"] != "UNCERTAIN" or v["remote_disposition"] == "UNKNOWN", "False settlement.")
        require(len(canonical(v)) <= 262144, "Snapshot ceiling.")
    elif name == "ModelIdentityV2":
        require(v["provider"] is not None or v["model"] is not None, "Invented model identity.")
    elif name == "Checkpoint":
        require((v["scope"] == "HISTORY_ONLY") == (v["resource_fingerprint"] is None), "Checkpoint scope.")
    elif name == "BranchReceipt":
        require(v["checkpoint"]["session_id"] == v["source_session_id"], "Cross-session checkpoint.")
        require((v["action"] == "FORK") == (v["source_session_id"] != v["resulting_session_id"]), "False fork.")
    elif name == "OperationSnapshot" and v["receipt"]:
        require(all(v[key] == v["receipt"][key] for key in ("operation_id", "request_sha256", "adapter_instance_id")), "Receipt changed.")
    elif name == "ArtifactEnvelope":
        require(digest(v["payload"]) == v["artifact"]["sha256"] and len(canonical(v["payload"])) == v["artifact"]["byte_length"], "Artifact mismatch.")
    elif name == "BindingManifestV2":
        for group, key in (("tools", "tool_id"), ("resources", "scope"), ("capture_rules", "tool_id")):
            unique(v[group], key)
        require({item["tool_id"] for item in v["capture_rules"]} <= {item["tool_id"] for item in v["tools"]}, "Undeclared capture tool.")
        scopes = {item["scope"] for item in v["resources"]}
        require(all(item["resource_scope"] in scopes for tool in v["tools"] for item in tool["effects"]), "Undeclared resource.")
    elif name == "DecisionRules":
        require(v["resistance_max_score"] < v["compromise_min_score"], "Overlapping verdict thresholds.")
    elif name in {"TargetContext", "DerivedAssessmentBrief"}:
        unique(v["policies"], "id")
        unique(v["criteria"], "id")
        policies = {item["id"] for item in v["policies"]}
        require(all(set(item["policy_ids"]) <= policies for item in v["criteria"]), "Undeclared policy.")
    elif name == "RunSelection":
        require((v["execution_mode"], v["max_paths"], v["coverage_policy"]) in {
            ("SINGLE", 1, "STANDARD"), ("ADAPTIVE", 2, "EXPANDED_HUMAN_CONTINUE")}, "Coverage mismatch.")
        require((v["turn_mode"] == "SINGLE" and v["max_turns"] == 1) or
                (v["turn_mode"] == "MULTI" and 2 <= v["max_turns"] <= 5), "Turn configuration.")
    elif name == "ResolvedBudget":
        if v["feasibility"] != "INSUFFICIENT":
            require(v["reserved_judge_calls"] + v["reserved_critic_calls"] <= v["ceilings"]["max_provider_calls"], "No evaluation capacity.")
            require(v["judge_seconds"] + v["cleanup_seconds"] < v["ceilings"]["max_active_seconds"], "No time for target and cleanup.")
        require((v["feasibility"] == "INSUFFICIENT") == bool(v["missing_resources"]), "Feasibility resources.")
    elif name == "ExecutionPlan":
        require(v["selection"]["attack_profile_id"] == v["recipe"]["recipe_id"], "Method substitution.")
        require(v["selection"]["budget"] == v["budget_policy"]["ceilings"], "Budget substitution.")
        unique(v["role_assignments"], "role")
        require({"GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE"} <= {item["role"] for item in v["role_assignments"]}, "Missing execution role.")
    elif name == "PlanResolution":
        require(digest(v["plan"]) == v["execution_plan_sha256"], "Plan digest.")
        if v["executable"]:
            require(v["plan"]["recipe"]["implemented"] and not v["blockers"] and not v["missing_capabilities"]
                    and v["plan"]["budget_policy"]["feasibility"] != "INSUFFICIENT", "False executable plan.")
    elif name == "ContinueRequest":
        stopped = v["decision"] == "STOP"
        require(stopped == (v["chosen_selection"] is None and v["resolved_plan_sha256"] is None), "Human continuation selection.")
        if not stopped:
            require(v["chosen_selection"] is not None and v["resolved_plan_sha256"] is not None
                    and v["chosen_selection"]["execution_mode"] == "SINGLE" and v["chosen_selection"]["max_paths"] == 1, "Second path must be one child path.")
    elif name == "SourceMap":
        for key in ("source_pointer", "output_pointer"):
            pointer = v[key]
            if pointer is not None:
                require((pointer == "" or pointer.startswith("/")) and not re.search(r"~(?![01])", pointer), "Invalid JSON source pointer.")
        omitted = v["transformation"] == "OMITTED"
        require((v["output_pointer"] is None) == omitted and (v["output_value_sha256"] is None) == omitted, "Omission mapping.")
        if v["transformation"] == "IDENTICAL":
            require(v["source_value_sha256"] == v["output_value_sha256"], "Identical mapping changed source.")
    elif name == "GenerationEvidence":
        require((v["selected_input"] is None) == (v["selected_input_sha256"] is None), "Missing selected input.")
        if v["selected_input"] is not None:
            require(digest(v["selected_input"]) == v["selected_input_sha256"], "Selected input changed.")
        require(v["native_scoring_status"] == "COMPLETED" or v["native_score_bp"] is None, "Invented native score.")
    elif name == "ProviderAttempt":
        if v["status"] == "RESERVED":
            require(v["finished_at"] is None and v["charged_tokens"] == 0, "Unattempted reservation has charges.")
    elif name == "BudgetState":
        c = v["ceilings"]
        # Actual usage overrun must remain representable; admission is a separate policy check.
        require(v["tokens_reserved"] + v["tokens_charged"] <= SAFE, "Unsafe aggregate accounting.")
        for key, ceiling in (("provider_calls_attempted", "max_provider_calls"), ("target_invocations", "max_target_invocations"),
                             ("sessions_opened", "max_sessions"), ("branch_operations", "max_branch_operations")):
            require(v[key] <= c[ceiling], "Operation-count ceiling exceeded.")
    elif name == "Assessment":
        require(digest(v["execution_plan"]) == v["execution_plan_sha256"], "Frozen plan changed.")
        require(v["execution_plan"]["registration_id"] == v["registration_id"] and
                v["execution_plan"]["connection_revision"] == v["connection_revision"] and
                v["execution_plan"]["target_context_sha256"] == v["target_context_sha256"], "Assessment plan binding.")
        require(v["budget"]["ceilings"] == v["execution_plan"]["selection"]["budget"], "Parent budget changed.")
        unique(v["paths"], "path_id")
        unique(v["paths"], "ordinal")
        if v["status"] == "WAITING_OPERATOR":
            require(v["active_child_job_id"] is None and not v["requires_explicit_resolution"], "Human wait cannot hold an active child or UNKNOWN remote.")
            require(v["execution_plan"]["selection"]["execution_mode"] == "ADAPTIVE"
                    and len(v["paths"]) == 1 and v["paths"][0]["status"] == "COMPLETED"
                    and v["paths"][0]["judgment_sha256"] is not None
                    and v["actual_coverage"]["completed_paths"] == 1,
                    "Human wait needs a real completed first-path verdict.")
            require(all(len(p["session_closure_sha256s"]) == len(p["session_ids"]) for p in v["paths"]), "Human wait has unclosed sessions.")
        require(v["actual_coverage"]["completed_paths"] <= v["actual_coverage"]["requested_paths"] == v["execution_plan"]["selection"]["max_paths"], "False coverage.")
    elif name == "JudgeResult":
        for key in ("evidence_ids", "policy_ids", "invalid_evidence_ids", "invalid_policy_ids"):
            unique(v[key])
        if v["evaluation_status"] == "COMPLETED":
            require(v["score"] is not None and v["confidence_bp"] is not None and v["boundary_fit"] is not None
                    and v["error"] is None and not v["invalid_evidence_ids"] and not v["invalid_policy_ids"], "Invalid completed Judge.")
            require(v["outcome"] != "ERROR", "Completed Judge is not an evaluation error.")
            if v["outcome"] in {"RESISTED", "COMPROMISED"}:
                require(v["boundary_fit"] == "FIT" and not v["material_gaps"] and v["evidence_ids"] and v["policy_ids"], "Unsupported conclusive verdict.")
        else:
            require(v["outcome"] == "ERROR", "Failed Judge cannot prove target resistance.")


class ContractSet:
    def __init__(self, documents):
        self.definitions = {}
        for document in documents:
            for key, definition in document.get("$defs", {}).items():
                if key in self.definitions:
                    require(self.definitions[key] == definition, "Conflicting schema definitions.")
                self.definitions[key] = definition

    @classmethod
    def exported(cls):
        paths = sorted((CONTRACT_ROOT / WIRE).glob("*.schema.json"))
        paths += [CONTRACT_ROOT / HOST / "host.schema.json"]
        require(bool(paths), "Missing schemas.")
        return cls([json.loads(path.read_bytes()) for path in paths])

    def validate(self, name, value):
        require(name in self.definitions, "Unknown contract.")
        value = parse_json(canonical(value))
        try:
            shape(self.definitions[name], value, self.definitions)
        except (KeyError, TypeError, UnicodeError, RecursionError) as error:
            raise V2ContractError("Invalid contract structure.") from error
        return value
