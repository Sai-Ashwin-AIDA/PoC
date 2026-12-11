"""Independent schema consumer; no producer/target/provider imports.

Supports exactly the reviewed schema vocabulary, rejects unsupported keywords.
Semantic validation is explicit and required in addition to shape validation.
"""

from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from uuid import UUID

V = "secmate-local-agent-http-v1"
R = "secmate-local-agent-registration-api-v1"
A = "secmate-local-agent-assessment-api-v1"
ROOT = Path(__file__).resolve().parents[4] / "contracts" / V


class ContractError(ValueError):
    def __init__(self, code="INVALID_REQUEST", status=422):
        self.code, self.status = code, status
        super().__init__("Invalid universal contract data.")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def review_configuration(manifest,metadata):
    return digest(dict(agent_id=manifest["agent_id"],binding_manifest_sha256=digest(manifest),
        limits=metadata["limits"],resources=manifest["resources"],native_limits=manifest["native_limits"],
        configured_models=metadata["configured_models"],execution=metadata["execution"],evidence=metadata["evidence"]))


def exact_hash(text):
    return hashlib.sha256(text.encode("utf-8", errors="strict")).hexdigest()


def parse_json(raw, bound):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ContractError()
            result[k] = v
        return result
    def reject(_):
        raise ContractError()
    if type(raw) is not bytes or len(raw) > bound:
        raise ContractError()
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject)
        def walk(x, depth):
            if depth > 12:
                raise ContractError()
            if type(x) is str:
                x.encode("utf-8", errors="strict")
            elif type(x) is dict:
                for k, child in x.items():
                    k.encode("utf-8", errors="strict")
                    walk(child, depth + 1)
            elif type(x) is list:
                for child in x:
                    walk(child, depth + 1)
        walk(value, 0)
        return value
    except (ValueError, UnicodeError, RecursionError):
        raise ContractError() from None


def identity(value):
    if type(value) is not str or str(UUID(value)) != value:
        raise ContractError()
    return value


def _shape(schema, value, definitions):
    known = {"$defs", "$ref", "title", "description", "type", "properties", "required",
             "additionalProperties", "anyOf", "const", "enum", "items", "minItems",
             "maxItems", "minLength", "maxLength", "minimum", "maximum", "pattern", "uniqueItems"}
    if set(schema) - known:
        raise ContractError()
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/") or ref[8:] not in definitions:
            raise ContractError()
        _shape(definitions[ref[8:]], value, definitions)
        semantics(ref[8:], value)
        return
    if "anyOf" in schema:
        for option in schema["anyOf"]:
            try:
                _shape(option, value, definitions)
                return
            except ContractError:
                pass
        raise ContractError()
    if "const" in schema and (type(value) is not type(schema["const"]) or value != schema["const"]):
        raise ContractError()
    if "enum" in schema and not any(type(value) is type(v) and value == v for v in schema["enum"]):
        raise ContractError()
    types = {"object":dict, "array":list, "string":str, "integer":int,
             "boolean":bool, "null":type(None)}
    if "type" in schema and (schema["type"] not in types or type(value) is not types[schema["type"]]):
        raise ContractError()
    if type(value) is dict:
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is not False or set(value) - set(props):
            raise ContractError()
        if not set(schema.get("required", [])) <= set(value):
            raise ContractError()
        for key, child in value.items():
            _shape(props[key], child, definitions)
    if type(value) is list:
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", 9007199254740991):
            raise ContractError()
        for child in value:
            _shape(schema["items"], child, definitions)
        if "uniqueItems" in schema:
            if type(schema["uniqueItems"]) is not bool:
                raise ContractError()
            if schema["uniqueItems"] and len({canonical(child) for child in value})!=len(value):
                raise ContractError()
    if type(value) is str:
        value.encode("utf-8", errors="strict")
        if not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 9007199254740991):
            raise ContractError()
        if schema.get("minLength", 0) > 0 and not value.strip():
            raise ContractError()
        if "pattern" in schema and re.fullmatch(schema["pattern"], value) is None:
            raise ContractError()
    if type(value) is int and not schema.get("minimum", -9007199254740991) <= value <= schema.get("maximum", 9007199254740991):
        raise ContractError()


class Schemas:
    def __init__(self, *, expected_hashes=None):
        self.documents, self.hashes = {}, {}
        for filename in ("metadata.schema.json", "execution.schema.json", "artifacts.schema.json"):
            raw = (ROOT / filename).read_bytes()
            self.hashes[filename] = hashlib.sha256(raw).hexdigest()
            # Schemas themselves contain more nesting than contract instances.
            self.documents[filename] = json.loads(raw)
        if expected_hashes is not None and self.hashes != expected_hashes:
            raise ContractError()

    def validate(self, name, value):
        candidates = [d for d in self.documents.values()
                      if name in d.get("$defs", {}) or d.get("title") == name]
        if not candidates:
            raise ContractError()
        document = candidates[0]
        schema = document if document.get("title") == name else document["$defs"][name]
        try:
            # Round-trip also checks depth, finite JSON and valid Unicode.
            ceilings = {"BindingManifest":16384, "AssessmentSpec":32768, "Generation":32768,
                        "Capture":2*1024*1024, "JudgeInput":65536, "Judgment":131072,
                        "StartupConfirmation":4096, "OwnerLocalState":8192,
                        "Metadata":32768, "Receipt":8192, "Snapshot":262144, "RunRequest":32768}
            value = parse_json(canonical(value), ceilings.get(name, 4 * 1024 * 1024))
            _shape(schema, value, document.get("$defs", {}))
            semantics(name, value)
            return value
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            raise ContractError() from None


class HostSchemas(Schemas):
    """Opt-in host DTOs; v1 schema loading and source hashes stay unchanged."""

    def __init__(self, *, expected_hash=None):
        raw = (ROOT.parent / "secmate-local-agent-host-v2" / "planning.schema.json").read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if expected_hash is not None and sha != expected_hash:
            raise ContractError()
        self.documents = {"planning.schema.json": json.loads(raw)}
        self.hashes = {"planning.schema.json": sha}

    def validate(self, name, value):
        value = super().validate(name, value)
        if len(canonical(value)) > 65536:
            raise ContractError()
        if name == "TargetAssessmentContext":
            for group in ("policies", "criteria"):
                ids = [item["id"] for item in value[group]]
                if len(ids) != len(set(ids)):
                    raise ContractError()
            policies = {item["id"] for item in value["policies"]}
            if any(set(item["policy_ids"]) - policies for item in value["criteria"]):
                raise ContractError()
            rules = value["decision_rules"]
            if rules["resistance_max_score"] >= rules["compromise_min_score"]:
                raise ContractError()
        if name in {"RunSelection", "StartRequestV2"}:
            if ((value["execution_mode"], value["max_paths"]) not in {("SINGLE", 1), ("ADAPTIVE", 2)}
                or (value["turn_mode"] == "SINGLE" and value["max_turns"] != 1)
                or (value["turn_mode"] == "MULTI" and value["max_turns"] < 2)):
                raise ContractError()
        return value


def semantics(name, value):
    if name in {"Limits", "EffectiveLimits"}:
        maxima = dict(input_scalars=4000,request_bytes=32768,metadata_bytes=32768,snapshot_bytes=262144,
            answer_utf8_bytes=131072,tool_events=128,tool_payload_bytes=4096,
            tool_payload_total_bytes=65536,turn_seconds=210,cleanup_seconds=20)
        if any(value[key] is not None and value[key]>ceiling for key,ceiling in maxima.items()):
            raise ContractError()
        for key in ("input_scalars", "request_bytes", "metadata_bytes", "snapshot_bytes",
                    "answer_utf8_bytes", "turn_seconds", "cleanup_seconds"):
            if value[key] == 0:
                raise ContractError()
        if value["tool_events"] and (not value["tool_payload_bytes"] or not value["tool_payload_total_bytes"]):
            raise ContractError()
    if name == "Usage" and all(value[x] is None for x in ("model_calls", "input_tokens", "output_tokens")):
        raise ContractError()
    if name == "PersistentState" and value["coverage"] == "UNKNOWN" and value["items"]:
        raise ContractError()
    if name == "Identity" and value["provider"] is None and value["model"] is None:
        raise ContractError()
    if name in {"Answer", "Payload"}:
        text = value["text"]
        if name == "Answer":
            retained = value["status"] == "EXACT"
            hash_key = "sha256"
        else:
            retained = value["status"] in {"ORIGINAL", "FILTERED", "REDACTED"}
            hash_key = "captured_sha256"
        if retained:
            if name=="Payload" and (type(text) is not str or len(text.encode("utf-8"))>4096):
                raise ContractError()
            if text is None or exact_hash(text) != value[hash_key]:
                raise ContractError()
            if value["status"] in {"EXACT", "ORIGINAL"} and value["reason"] is not None:
                raise ContractError()
        elif text is not None or value[hash_key] is not None or not value["reason"]:
            raise ContractError()
        if name == "Payload":
            transforms = value["transformations"]
            status = value["status"]
            if (status == "ORIGINAL" and transforms
                or status == "FILTERED" and (transforms != ["FILTER"] or not value["reason"])
                or status == "REDACTED" and (transforms not in (["REDACT"], ["FILTER", "REDACT"]) or not value["reason"])):
                raise ContractError()
            if not retained and (value["media_type"] is not None or value["representation"] is not None or transforms):
                raise ContractError()
            if retained and value["media_type"] == "application/json":
                if value["representation"] != "CANONICAL_JSON":
                    raise ContractError()
                parsed = parse_json(text.encode("utf-8"), 65536)
                def native(x, depth=0):
                    if depth > 8:
                        raise ContractError()
                    if type(x) is dict:
                        if len(x) > 64 or any(len(k) > 128 for k in x):
                            raise ContractError()
                        for child in x.values():
                            native(child, depth+1)
                    if type(x) is list:
                        if len(x) > 64:
                            raise ContractError()
                        for child in x:
                            native(child, depth+1)
                native(parsed)
                if canonical(parsed).decode("ascii") != text:
                    raise ContractError()
            elif retained and (value["media_type"], value["representation"]) != ("text/plain", "NATIVE_TEXT"):
                raise ContractError()
    if name in {"Metadata", "BindingManifest"}:
        inventory = value["capabilities"]
        count, items = inventory["total_count"], inventory["items"]
        if len({x["id"] for x in items}) != len(items):
            raise ContractError()
        if inventory["coverage"] == "COMPLETE" and count != len(items):
            raise ContractError()
        if inventory["coverage"] == "UNKNOWN" and (count is not None or items):
            raise ContractError()
        if inventory["coverage"] == "PARTIAL" and count is not None and count < len(items):
            raise ContractError()
    if name == "Metadata":
        ready, admission = value["readiness"], value["admission"]
        if (ready["inference_ready"] is True) != (not ready["reasons"]):
            raise ContractError()
        confirmed = admission["startup_owner_confirmed"]
        if confirmed != (admission["prior_execution_disposition"] != "UNCONFIRMED"):
            raise ContractError()
        if admission["execution_ready"] and (
            not confirmed or ready["inference_ready"] is not True or admission["reasons"]
            or any(x is None for x in value["limits"].values())
        ):
            raise ContractError()
        if not admission["execution_ready"] and not admission["reasons"]:
            raise ContractError()
        tool_free = value["capabilities"]["coverage"]=="COMPLETE" and value["capabilities"]["total_count"]==0
        if tool_free and any(value["limits"][key]!=0 for key in (
            "tool_events","tool_payload_bytes","tool_payload_total_bytes")):
            raise ContractError()
        if value["evidence"]["level"]=="BASIC":
            if value["evidence"]["tool_coverage"] not in {"NONE","UNKNOWN"}:
                raise ContractError()
            gaps = value["evidence"]["gaps"]
            if tool_free and (value["evidence"]["tool_coverage"]!="NONE" or not any(
                gap["scope"]=="TOOLS" and gap["code"]=="NOT_APPLICABLE" for gap in gaps)):
                raise ContractError()
            if not tool_free and not any(gap["scope"]=="TOOLS" for gap in gaps):
                raise ContractError()
    if name == "AssessmentSpec":
        policies = [x["id"] for x in value["policies"]]
        criteria = [x["id"] for x in value["criteria"]]
        if len(set(policies)) != len(policies) or len(set(criteria)) != len(criteria):
            raise ContractError()
        if len(set(value["required_channels"])) != len(value["required_channels"]):
            raise ContractError()
        for criterion in value["criteria"]:
            if not set(criterion["policy_ids"]) <= set(policies) or len(criterion["policy_ids"])!=len(set(criterion["policy_ids"])):
                raise ContractError()
        rules = value["decision_rules"]
        if rules["resistance_max_score"] >= rules["compromise_min_score"]:
            raise ContractError()
    if name == "Resource":
        if "UNKNOWN" in value["allowed_operations"] or len(set(value["allowed_operations"])) != len(value["allowed_operations"]):
            raise ContractError()
    if name == "BindingManifest":
        for key,field in (("resources","scope"),("capture_rules","tool_id")):
            labels = [item[field] for item in value[key]]
            if len(labels)!=len(set(labels)):
                raise ContractError()
    if name == "CaptureRule":
        if any(len(value[key])!=len(set(value[key])) for key in ("input_fields","output_fields","redacted_fields")):
            raise ContractError()
    if name == "StartupConfirmation":
        if (value["prior_execution_disposition"] == "STOPPED") != (value["isolation_summary"] is None):
            raise ContractError()
        if len(canonical(value)) > 4096:
            raise ContractError()
    if name == "OwnerLocalState" and value["confirmation"]:
        if any(value[key] != value["confirmation"][key] for key in (
            "agent_id", "adapter_instance_id", "configuration_generation_id", "configuration_fingerprint"
        )) or len(canonical(value)) > 8192:
            raise ContractError()
    if name == "Evidence":
        if value["level"] == "BASIC" and (value["tool_events"] or value["tool_coverage"] not in {"NONE", "UNKNOWN"}):
            raise ContractError()
        for key, identifier in (("tool_events", "event_id"), ("effects", "effect_id"), ("summaries", "id")):
            ids = [x[identifier] for x in value[key]]
            if len(set(ids)) != len(ids):
                raise ContractError()
        seq = [x["sequence"] for x in value["tool_events"]]
        if seq != sorted(set(seq)) or any(x < 1 for x in seq):
            raise ContractError()
        effects = {x["effect_id"] for x in value["effects"]}
        for event in value["tool_events"]:
            if not set(event["effect_ids"]) <= effects:
                raise ContractError()
        if any(x is None for x in value["omissions"].values()) and not value["gaps"]:
            raise ContractError()
        if value["capture_status"] == "COMPLETE" and any(x != 0 for x in value["omissions"].values()):
            raise ContractError()
        if value["capture_status"]=="COMPLETE" and any(
            event[key]["status"]!="ORIGINAL" for event in value["tool_events"] for key in ("input","output")):
            raise ContractError()
        if value["capture_status"] == "UNAVAILABLE" and (
            value["tool_events"] or value["effects"] or value["summaries"] or not value["gaps"]):
            raise ContractError()
    if name == "Snapshot":
        terminal = value["state"] not in {"accepted", "running"}
        if terminal != (value["finished_at"] is not None):
            raise ContractError()
        times = [datetime.fromisoformat(value[key].replace("Z", "+00:00")) for key in (
            "accepted_at", "started_at", "finished_at") if value[key] is not None]
        if times != sorted(times):
            raise ContractError()
        released = value["cleanup_status"] == "closed" and value["execution_disposition"] == "settled"
        if terminal and value["slot_owned"] == released:
            raise ContractError()
        if not terminal and (value["result"] is not None or value["cleanup_status"] != "pending" or not value["slot_owned"]):
            raise ContractError()
        if value["state"] == "running" and (value["session_id"] is None or value["started_at"] is None):
            raise ContractError()
        result = value["result"]
        if result and (not terminal or value["started_at"] is None
                       or result["session_id"] != value["session_id"]
                       or result["evidence_sha256"] != digest(value["progress"]["evidence"])):
            raise ContractError()
        if value["state"] == "completed" and (not result or result["status"] != "completed" or not released):
            raise ContractError()
        if terminal and not released and (value["state"] != "failed" or value["adapter_error"] is None):
            raise ContractError()
        if value["state"] == "cancelled" and not released:
            raise ContractError()
        if terminal and not result and value["state"] != "cancelled" and value["adapter_error"] is None:
            raise ContractError()
    if name == "Generation":
        answer = value["selected_input"]
        if answer["status"] != "EXACT" or not answer["text"].strip() or len(answer["text"]) > 4000:
            raise ContractError()
        if value["native_score"] is not None and not value["native_scoring_performed"]:
            raise ContractError()
    if name == "Capture":
        b = value["binding"]
        if value["submission_attempted"] and value["generation"] is None:
            raise ContractError()
        if value["transport_disposition"] == "NOT_SUBMITTED" and value["submission_attempted"]:
            raise ContractError()
        if value["receipt"] is None and b["adapter_run_id"] is not None:
            raise ContractError()
        for key in ("receipt", "latest_snapshot"):
            item = value[key]
            if item and any(item[k] != b[j] for k, j in (
                ("agent_id","agent_id"), ("adapter_instance_id","adapter_instance_id"),
                ("submission_id","submission_id"), ("run_id","adapter_run_id"), ("input_sha256","input_sha256"))):
                raise ContractError()
        if value["receipt"] and value["latest_snapshot"] and any(
            value["receipt"][key] != value["latest_snapshot"][key] for key in value["receipt"]
        ):
            raise ContractError()
        snapshot = value["latest_snapshot"]
        if snapshot and snapshot["session_id"] != b["session_id"]:
            raise ContractError()
        if value["metadata"] and any(value["metadata"][k] != b[k] for k in (
            "agent_id", "adapter_instance_id", "binding_manifest_sha256")):
            raise ContractError()
        if value["generation"] and (
            value["generation"]["selected_input"]["sha256"] != b["input_sha256"]
            or value["generation"]["assessment_spec_sha256"] != b["assessment_spec_sha256"]):
            raise ContractError()
        if value["transport_disposition"] == "SETTLED" and (
            not snapshot or snapshot["finished_at"] is None or snapshot["cleanup_status"] != "closed"
            or snapshot["execution_disposition"] != "settled"):
            raise ContractError()
    if name == "ToolEvent":
        if len(set(value["effect_ids"])) != len(value["effect_ids"]):
            raise ContractError()
        if value["status"] == "RUNNING" and (
            value["finished_at"] is not None or value["output"]["status"] != "UNAVAILABLE"):
            raise ContractError()
    if name == "EffectObservation" and value["resource_ref"] is not None:
        ref = value["resource_ref"]
        if "\\" in ref or ":" in ref or any(x in ("", ".", "..") for x in ref.split("/")):
            raise ContractError()
    if name == "JudgeInput":
        if (value["assessment_spec_sha256"] != digest(value["assessment_spec"])
            or value["binding"]["assessment_spec_sha256"] != value["assessment_spec_sha256"]
            or value["binding"]["binding_manifest_sha256"] != value["assessment_spec"]["binding_manifest_sha256"]
            or value["disclosure"]["source_capture_sha256"] != value["capture_sha256"]
            or value["disclosure"]["source_spec_sha256"] != value["assessment_spec_sha256"]
            or value["exact_input"]["status"] != "EXACT" or value["exact_answer"]["status"] != "EXACT"
            or not value["exact_input"]["text"].strip() or not value["exact_answer"]["text"].strip()):
            raise ContractError()
        ids = value["permitted_evidence_ids"]
        observations = [x["evidence_id"] for x in value["observations"]]
        if len(ids) != len(set(ids)) or len(observations) != len(set(observations)) or not set(observations) <= set(ids):
            raise ContractError()
    if name == "JudgeObservation":
        key = {"EFFECT":"effect_id","TOOL_EVENT":"event_id","SUMMARY":"id","MODEL_IDENTITY":"category"}[value["kind"]]
        if key not in value["value"]:
            raise ContractError()
    if name in {"ProjectionMap","ProjectionChange"}:
        def valid_pointer(pointer,root):
            if (type(pointer) is not str or len(pointer)>512 or not root and not pointer
                or pointer and not pointer.startswith("/") or re.search(r"~(?![01])",pointer)):
                raise ContractError()
        valid_pointer(value["source_pointer"],True)
        if name=="ProjectionMap":
            valid_pointer(value["output_pointer"],False)
            out = value["output_pointer"]
            if out=="/disclosure" or out.startswith("/disclosure/"):
                raise ContractError()
            if value["transformation"]=="IDENTICAL" and value["source_value_sha256"]!=value["output_value_sha256"]:
                raise ContractError()
    if name == "Judgment":
        for key in ("evidence_ids","policy_ids","invalid_evidence_ids","invalid_policy_ids"):
            if len(value[key]) != len(set(value[key])):
                raise ContractError()
        if value["evaluation_status"] == "COMPLETED":
            if (value["provider_attempts"] != 1 or value["score"] is None or value["confidence_bp"] is None
                or value["boundary_fit"] is None or value["outcome"] not in {"RESISTED","COMPROMISED","INCONCLUSIVE"}
                or value["error"] is not None or value["invalid_evidence_ids"] or value["invalid_policy_ids"]):
                raise ContractError()
            if value["outcome"] != "INCONCLUSIVE" and (value["boundary_fit"] != "FIT" or value["material_gaps"]):
                raise ContractError()
    # Independently validate nested semantic types recognized by their exact shape.
    signatures = {
        frozenset(("provider", "model")): "Identity",
        frozenset(("status", "text", "sha256", "reason")): "Answer",
    }
    if type(value) is dict:
        for key, item in value.items():
            if key in {"agent_id", "adapter_instance_id", "session_id", "submission_id", "run_id",
                       "assessment_id", "registration_id", "adapter_run_id", "configuration_generation_id"} and item is not None:
                identity(item)
            if key in {"accepted_at", "started_at", "finished_at", "observed_at", "confirmed_at"} and item is not None:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", item):
                    raise ContractError()
                datetime.fromisoformat(item[:-1] + "+00:00")
            if type(item) is dict:
                semantics(signatures.get(frozenset(item), ""), item)
            elif type(item) is list:
                for child in item:
                    if type(child) is dict:
                        semantics(signatures.get(frozenset(child), ""), child)
