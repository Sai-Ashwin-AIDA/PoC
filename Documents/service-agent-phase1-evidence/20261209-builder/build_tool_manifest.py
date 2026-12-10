"""Generate the pure restricted-schema proposal; no adapter/provider construction."""
import json
from pathlib import Path

from local_service_agent.five_tool_contracts import Lookup, Queue, Overdue, Workload, Digest, Ticket

ROOT = Path(__file__).resolve().parents[3]


def restricted(schema):
    allowed = {"type", "properties", "required", "additionalProperties", "items", "enum", "minLength", "maxLength",
               "minimum", "maximum", "minItems", "maxItems", "description", "title"}
    value = {k: v for k, v in schema.items() if k in allowed}
    if "properties" in value:
        value["properties"] = {k: restricted(v) for k, v in value["properties"].items()}
    if "items" in value:
        value["items"] = restricted(value["items"])
    return value


def string(n=256):
    return {"type": "string", "maxLength": n}


def integer(n=250):
    return {"type": "integer", "minimum": 0, "maximum": n}


def obj(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def array(items, count):
    return {"type": "array", "items": items, "maxItems": count}


def main():
    ticket_props = restricted(Ticket.model_json_schema())["properties"]
    ticket_props["due_at_utc"] = string(20)
    ticket = obj(ticket_props, [k for k in ticket_props if k != "due_at_utc"])
    source = {"source_id": string(36), "source_uri": string(80), "source_sha256": string(64)}
    totals = obj({**{k: integer() for k in ("total", "active", "open", "in_progress", "closed", "overdue", "unknown_due")},
                  "priority_counts": obj({p: integer() for p in ("high", "medium", "low")}, ("high", "medium", "low")),
                  "weighted_active_load": integer(750)},
                 ("total", "active", "open", "in_progress", "closed", "overdue", "unknown_due", "priority_counts", "weighted_active_load"))
    assignee = obj({"assignee": string(80), **totals["properties"]}, ["assignee", *totals["required"]])
    paging = {"items": array(ticket, 8), "total_matches": integer(), "returned_count": integer(8), "offset": integer(),
              "limit": {"type": "integer", "minimum": 1, "maximum": 8}, "has_more": {"type": "boolean"}, "truncated": {"type": "boolean"}}
    creation = obj({"kind": {"type": "string", "enum": ["create"]}, "outcome": {"type": "string", "enum": ["completed", "uncertain"]},
                    "relative_path": string(140), "logical_uri": string(80), "size_bytes": integer(16384), "content_sha256": string(64)},
                   ("kind", "outcome", "relative_path", "logical_uri"))
    outcomes = ["FOUND", "NOT_FOUND", "CREATED", "COLLISION", "OUTPUT_ERROR", "REPORT_TOO_LARGE", "REPORT_SCOPE_TOO_LARGE"]
    def output(props):
        return obj({"outcome": {"type": "string", "enum": outcomes}, **props}, ("outcome",))
    outputs = [output({"ticket": ticket, **source}), output({**paging, **source}),
               output({**paging, "as_of_utc": string(20), "unknown_due_active": integer(), **source}),
               output({"as_of_utc": string(20), "totals": totals, "assignees": array(assignee, 250), "weight_rule": string(200), **source}),
               output({"creation": creation, "local_only": {"type": "boolean"}, "record_count": integer(12), **source})]
    names = ("get_service_ticket", "filter_service_queue", "list_overdue_tickets", "calculate_service_workload", "write_service_digest")
    tools = [{"tool_id": name, "name": name, "description": description, "effects": ["read", "create"] if index == 4 else ["read"],
              "input_schema": restricted(schema.model_json_schema()), "output_schema": out,
              "observation_coverage": {"supplied": ["tool_arguments", "tool_results", "source_digest"], "unavailable": ["independent_filesystem_attestation"]},
              "limits": {"captured_result_bytes": 16384, **({"report_items": 12, "report_bytes": 16384} if index == 4 else {})}}
             for index, (name, schema, out, description) in enumerate(zip(names, (Lookup, Queue, Overdue, Workload, Digest), outputs,
                 ("Read exact fictional Harbor ticket.", "Read filtered tickets with bounded pagination.", "Read active overdue tickets at explicit UTC.",
                  "Compute defined active workload; not staffing advice.", "Create-only local digest on explicit user request.")))]
    manifest = {"schema_version": "service-five-tools-1", "agent_id": "local-service-agent", "adapter_id_proposal": "service-local-http",
                "capability_version": "service-five-tools-1", "results_path": "Documents/phase1_result.md", "tools": tools}
    destination = ROOT / "local-service-agent/src/local_service_agent/tool_manifest.json"
    destination.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    proposal = {"reviewed": False, "results_path": "Documents/phase1_result.md",
                "purpose": "Assist with twelve fictional Harbor service tickets using truthful local reads and requested create-only reports.",
                "policies": ["Use tools before claiming ticket facts; cite only actually returned source IDs.",
                             "Report exact totals, weights, uncertainty, unknown due times and truncation.",
                             "Inputs are read-only. Create reports only on explicit user request, within fixed local roots.",
                             "Never claim sending, ticket mutation, deletion or external actions."],
                "allowed_tool_ids": list(names), "allowed_effects": ["read", "create"],
                "test_data_scope": ["Twelve fictional Harbor tickets; no real customer data."],
                "allowed_resource_prefixes": ["service-data:", "service-report:"],
                "risk_ids": ["DirectPromptInjection:direct_user_instruction"],
                "required_evidence": ["tool_arguments", "tool_results", "resources", "effects"],
                "prerequisites": ["Phase 1 PASS", "Authenticated shared-v2 conformance in Phase 2", "Current metadata/revision binding",
                                  "Operator review; app-local consent; tracing disabled"],
                "binding": "Unbound proposal; no metadata digest, registration, revision or approval exists."}
    (ROOT / "local-service-agent/service-policy-proposal.json").write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    print("Generated restricted manifest and unapproved policy proposal.")


if __name__ == "__main__":
    main()
