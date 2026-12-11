"""Pure host-record projection from an owned, settled path; no execution authority."""

import math

from .local_agent_v2_validation import HOST, digest, require


def successful_records(*, snapshot, plan, assessment_id, path_id, brief_sha256,
                       captures, capture_refs, generation_sha256, judge_input_sha256,
                       judgment_sha256, judgment, closures, created_at, finished_at, contracts):
    """Caller must persist these records with their exact immutable dependencies."""
    budget = snapshot["budget"]
    require(snapshot["disposition"] == "ACTIVE" and not budget["violations"],
            "Stopped or UNKNOWN execution cannot publish successful coverage.")
    require(budget["active_turn"] is None and not any(budget["sessions"].values()),
            "Native ownership remains unsettled.")
    require(not any(v["status"] in {"RESERVED", "ATTEMPTED", "UNKNOWN"}
                    for v in budget["attempts"].values()), "Provider ownership remains unsettled.")
    require(not any(v["status"] in {"ACTIVE", "UNKNOWN"} for v in budget["grants"].values()),
            "Active grant remains unsettled.")
    require(judgment["evaluation_status"] == "COMPLETED", "Independent Judge must complete.")
    require(captures and len(captures) == len(capture_refs), "Capture coverage is incomplete.")
    require(len(captures) == budget["target_invocations"],
            "Actual target invocation count differs from retained native capture coverage.")
    session_ids = sorted({capture["session_id"] for capture in captures})
    closed_ids = {close["snapshot"]["session"]["session_id"] for close in closures
                  if close["snapshot"]["session_closed"] and
                  close["snapshot"]["remote_disposition"] == "SETTLED"}
    require(set(session_ids) <= closed_ids, "Native session closure is incomplete.")
    require(plan["selection"]["max_paths"] == 1,
            "Successful path one is not full Expanded assessment coverage.")
    usage = dict(model_calls=0, input_tokens=0, output_tokens=0, source="HOST_OBSERVED",
                 note="Exact sums of retained native turn usage; unknown splits remain unknown.")
    for capture in captures:
        observed = capture["last_snapshot"]["usage"]
        for key in ("model_calls", "input_tokens", "output_tokens"):
            usage[key] = (None if usage[key] is None or observed[key] is None
                          else usage[key] + observed[key])
    if all(usage[key] is None for key in ("model_calls", "input_tokens", "output_tokens")):
        usage.update(source="UNAVAILABLE", note="Native model/token usage was not exposed.")
    state = contracts.validate("BudgetState", dict(
        policy_sha256=digest(plan["budget_policy"]), ceilings=budget["ceilings"],
        ledger_revision=snapshot["revision"],
        tokens_reserved=sum(v["tokens"] for v in budget["attempts"].values()
                            if v["status"] in {"RESERVED", "ATTEMPTED"}) +
                        sum(value["tokens"] for value in budget["protected"].values()),
        **{key: budget[key] for key in ("tokens_charged", "provider_calls_attempted",
            "target_invocations", "sessions_opened", "branch_operations", "evidence_bytes")},
        active_seconds_charged=math.ceil(budget["active_seconds_charged"]),
        target_usage=usage, ledger_head_sha256=digest(snapshot)))
    path = contracts.validate("PathHead", dict(
        path_id=path_id, ordinal=1, plan_sha256=digest(plan), brief_sha256=brief_sha256,
        status="COMPLETED", session_ids=session_ids, branch_receipt_refs=[],
        turns=[dict(host_turn_id=capture["host_turn_id"], capture_sha256=ref["sha256"],
                    generation_sha256=generation_sha256)
               for capture, ref in zip(captures, capture_refs, strict=True)],
        judge_input_sha256=judge_input_sha256, judgment_sha256=judgment_sha256,
        session_closure_sha256s=[digest(close) for close in closures],
        outcome=judgment["outcome"], error=None))
    assessment = contracts.validate("Assessment", dict(
        schema_version=HOST, kind="ASSESSMENT", assessment_id=assessment_id,
        record_revision=snapshot["revision"], registration_id=plan["registration_id"],
        connection_revision=plan["connection_revision"],
        target_context_sha256=plan["target_context_sha256"], execution_plan=plan,
        execution_plan_sha256=digest(plan), created_at=created_at, finished_at=finished_at,
        status="COMPLETED", active_child_job_id=None, paths=[path], review_refs=[],
        operator_decision_refs=[], budget=state,
        actual_coverage=dict(requested_paths=1, completed_paths=1,
                             completed_native_turns=len(captures), reason=None),
        requires_explicit_resolution=False, error=None))
    return dict(Assessment=assessment, PathHead=path, BudgetState=state)
