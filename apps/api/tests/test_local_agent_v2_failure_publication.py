"""Pure typed partial projection; joined tests prove actual accepted execution."""

from secmate_api.local_agent_campaigns import create_campaign
from secmate_api.local_agent_v2_execution import DurableBudget
from secmate_api.local_agent_v2_failure_publication import uncertain_records
from secmate_api.local_agent_v2_store import CampaignStore
from secmate_api.local_agent_v2_validation import ContractSet, digest
from secmate_api.local_agent_v2_vectors import fixtures


def test_uncertain_parent_keeps_original_identity_coverage_and_protected_budget(tmp_path):
    values = {case["name"]: case["value"] for case in fixtures()["cases"]}
    plan, brief = values["ExecutionPlan"], values["DerivedAssessmentBrief"]
    store = CampaignStore(tmp_path / "host")
    store.initialize()
    create_campaign(store, "campaign", "fence", frozen=dict(plan_sha256=digest(plan)),
                    ceilings=plan["selection"]["budget"],
                    evaluation_reserves={brief["path_id"]: dict(
                        tokens=4096, judge_seconds=95, cleanup_seconds=20)})
    budget = DurableBudget(store, "campaign", "fence")
    budget.apply("open_session", "original-reservation")
    ref = store.put_campaign_object("campaign", "fence", "DerivedAssessmentBrief", brief)
    budget.mark_unknown()
    records = uncertain_records(
        snapshot=budget.snapshot(), plan=plan, assessment_id=brief["assessment_id"], path_id=brief["path_id"],
        objects=[("DerivedAssessmentBrief", brief, ref)], created_at="2026-12-09T00:00:00Z",
        finished_at="2026-12-09T00:00:01Z", contracts=ContractSet.exported())
    parent = records["Assessment"]
    assert parent["status"] == "UNCERTAIN" and parent["requires_explicit_resolution"]
    assert parent["execution_plan"] == plan
    assert parent["actual_coverage"]["completed_paths"] == parent["actual_coverage"]["completed_native_turns"] == 0
    assert parent["budget"]["sessions_opened"] == 1
    assert parent["budget"]["tokens_reserved"] == 4096
    assert records["LedgerSnapshot"]["disposition"] == "UNKNOWN"
