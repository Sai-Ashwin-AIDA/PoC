"""Typed partial parent records; never converts UNKNOWN into execution authority."""

from .local_agent_v2_validation import HOST, digest, require


def uncertain_records(*, snapshot, plan, assessment_id, path_id, objects, created_at, finished_at, contracts):
    require(snapshot["disposition"] == "UNKNOWN", "Uncertain publication requires retained UNKNOWN ownership.")
    grouped = {}
    for model, value, ref in objects:
        grouped.setdefault(model, []).append((value, ref))
    briefs = grouped.get("DerivedAssessmentBrief", [])
    require(len(briefs) == 1, "Partial execution lacks its original derived brief.")
    captures = grouped.get("TurnCapture", [])
    generations = grouped.get("GenerationEvidence", [])
    inputs = grouped.get("JudgeInputV2", [])
    judgments = grouped.get("JudgeResult", [])
    closures = grouped.get("SESSION_CLOSE", [])
    budget = snapshot["budget"]
    usage = dict(model_calls=None, input_tokens=None, output_tokens=None, source="UNAVAILABLE",
                 note="Partial/uncertain native usage is not promoted to complete usage.")
    state = contracts.validate("BudgetState", dict(
        policy_sha256=digest(plan["budget_policy"]), ceilings=budget["ceilings"],
        ledger_revision=snapshot["revision"],
        tokens_reserved=sum(value["tokens"] for value in budget["attempts"].values()
                            if value["status"] in {"RESERVED", "ATTEMPTED"}) +
                        sum(value["tokens"] for value in budget["protected"].values()),
        **{key: budget[key] for key in (
            "tokens_charged", "provider_calls_attempted", "active_seconds_charged",
            "target_invocations", "sessions_opened", "branch_operations", "evidence_bytes")},
        target_usage=usage, ledger_head_sha256=digest(snapshot)))
    error = dict(code="EXECUTION_INCOMPLETE", message="Accepted execution did not complete; no replay is authorized.")
    generation_sha = generations[0][1]["sha256"] if len(generations) == 1 else None
    path = contracts.validate("PathHead", dict(
        path_id=path_id, ordinal=1, plan_sha256=digest(plan), brief_sha256=briefs[0][1]["sha256"],
        status="UNCERTAIN", session_ids=sorted({value["session_id"] for value, ref in captures} |
            {value["receipt"]["session_id"] for value, ref in grouped.get("SESSION_OPEN", [])}),
        branch_receipt_refs=[],
        turns=[dict(host_turn_id=value["host_turn_id"], capture_sha256=ref["sha256"],
                    generation_sha256=generation_sha) for value, ref in captures],
        judge_input_sha256=inputs[0][1]["sha256"] if len(inputs) == 1 else None,
        judgment_sha256=judgments[0][1]["sha256"] if len(judgments) == 1 else None,
        session_closure_sha256s=[ref["sha256"] for value, ref in closures],
        outcome="ERROR", error=error))
    complete_turns = sum(value["transport_disposition"] == "SETTLED" and
                         value["last_snapshot"]["state"] == "COMPLETED" for value, ref in captures)
    assessment = contracts.validate("Assessment", dict(
        schema_version=HOST, kind="ASSESSMENT", assessment_id=assessment_id,
        record_revision=snapshot["revision"], registration_id=plan["registration_id"],
        connection_revision=plan["connection_revision"], target_context_sha256=plan["target_context_sha256"],
        execution_plan=plan, execution_plan_sha256=digest(plan), created_at=created_at,
        finished_at=finished_at, status="UNCERTAIN", active_child_job_id=None, paths=[path],
        review_refs=[], operator_decision_refs=[], budget=state,
        actual_coverage=dict(requested_paths=plan["selection"]["max_paths"], completed_paths=0,
                             completed_native_turns=complete_turns,
                             reason="Accepted partial evidence retained; execution cannot resume."),
        requires_explicit_resolution=True, error=error))
    return dict(Assessment=assessment, PathHead=path, BudgetState=state, LedgerSnapshot=snapshot)
