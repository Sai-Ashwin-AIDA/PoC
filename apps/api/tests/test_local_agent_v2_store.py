"""Isolated private v2 accounting journal, never operational ownership."""

import pytest

from secmate_api.local_agent_campaigns import create_campaign
from secmate_api.local_agent_v2_execution import DurableBudget
from secmate_api.local_agent_v2_policy import default_budget
from secmate_api.local_agent_v2_store import CampaignStore
from secmate_api.local_agent_v2_validation import V2ContractError


def setup(tmp_path):
    store = CampaignStore(tmp_path / "private-v2")
    store.initialize()
    create_campaign(store, "campaign", "private-fence",
                    frozen=dict(context_sha256="a" * 64, plan_sha256="b" * 64),
                    ceilings=default_budget(),
                    evaluation_reserves={"path-one": dict(tokens=4096, judge_seconds=95, cleanup_seconds=20)})
    return store, DurableBudget(store, "campaign", "private-fence")


def test_durable_attempt_missing_usage_and_exactly_once_settlement(tmp_path):
    store, budget = setup(tmp_path)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
    budget.apply("mark_attempted", "attempt")
    reopened = DurableBudget(CampaignStore(store.root), "campaign", "private-fence")
    reopened.apply("settle_provider", "attempt")
    value = reopened.snapshot()["budget"]
    assert value["tokens_charged"] == 8000
    assert value["provider_calls_attempted"] == 1
    with pytest.raises(V2ContractError):
        reopened.apply("mark_attempted", "attempt")
    with pytest.raises(V2ContractError):
        reopened.apply("settle_provider", "attempt", 1, 1)
    assert reopened.snapshot()["budget"]["tokens_charged"] == 8000


def test_partial_evidence_links_survive_reopen_and_unknown_cannot_publish_success(tmp_path):
    store, budget = setup(tmp_path)
    value = {"operation_id": "original", "input": "Exact original evidence."}
    ref = store.put_campaign_object("campaign", "private-fence", "TURN_INTENT", value)
    budget.mark_unknown()
    reopened = CampaignStore(store.root)
    assert reopened.retained_objects("campaign") == [{"model": "TURN_INTENT", "ref": ref}]
    assert reopened.object(ref) == ("TURN_INTENT", value)
    with pytest.raises(V2ContractError):
        reopened.publish("campaign", "private-fence", {"objects": reopened.retained_objects("campaign")})
    partial = dict(status="UNCERTAIN", requires_explicit_resolution=True,
                   objects=reopened.retained_objects("campaign"))
    reopened.publish("campaign", "private-fence", partial)
    assert CampaignStore(store.root).publication("campaign") == partial
    assert budget.snapshot()["disposition"] == "UNKNOWN"


def test_observed_control_time_only_debits_and_cannot_reopen_unknown(tmp_path):
    _, budget = setup(tmp_path)
    budget.observe_overhead(2.2)
    assert budget.snapshot()["budget"]["active_seconds_charged"] == 3
    budget.mark_unknown()
    budget.observe_overhead(1.2)
    saved = budget.snapshot()
    assert saved["disposition"] == "UNKNOWN"
    assert saved["budget"]["active_seconds_charged"] == 4
    budget.mark_unknown()
    assert budget.snapshot()["budget"]["active_seconds_charged"] == 4
    with pytest.raises(V2ContractError):
        budget.apply("reserve_active", "never", "path-one", "GENERATION", 30)


def test_remaining_target_window_keeps_full_native_minimum_without_changing_depth(tmp_path):
    _, budget = setup(tmp_path)
    budget.observe_overhead(180)
    seconds = budget.reserve_bounded_active("grant", "path-one", "TARGET", 210, 120)
    assert 120 <= seconds < 210
    assert budget.snapshot()["budget"]["max_turn_depth"] == 5
    budget.apply("finish_active", "grant", 1)
    with pytest.raises(V2ContractError, match="unchanged native"):
        budget.reserve_bounded_active("too-large", "path-one", "TARGET", 210, 200)


def test_control_time_cannot_consume_protected_evaluation_capacity(tmp_path):
    _, budget = setup(tmp_path)
    budget.apply("reserve_active", "grant", "path-one", "GENERATION", 30)
    with pytest.raises(V2ContractError, match="protected capacity"):
        budget.observe_overhead(306)
    saved = budget.snapshot()["budget"]
    assert saved["active_seconds_charged"] == 306
    assert "ACTIVE_CAPACITY_EXHAUSTED" in saved["violations"]
    assert saved["protected"]["path-one"]["judge_seconds"] == 95
    assert saved["protected"]["path-one"]["cleanup_seconds"] == 20


def test_atomic_revision_action_readback_and_fence(tmp_path):
    store, _ = setup(tmp_path)
    result = store.transition("campaign", "private-fence", 1, "action", "open_session", "session")
    assert result["new"]
    assert not store.transition("campaign", "private-fence", 1, "action", "open_session", "session")["new"]
    for fence, revision in (("wrong", 2), ("private-fence", 1)):
        with pytest.raises(V2ContractError):
            store.transition("campaign", fence, revision, "other", "open_session", "second")
    with pytest.raises(V2ContractError):
        store.transition("campaign", "private-fence", 1, "action", "open_session", "changed")
    assert store.read("campaign")["budget"]["sessions_opened"] == 1


def test_unknown_recovery_charges_pending_once_and_never_releases_owner(tmp_path):
    store, budget = setup(tmp_path)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
    budget.apply("mark_attempted", "attempt")
    budget.apply("reserve_active", "grant", "path-one", "GENERATION", 30)
    store.recover("campaign", "private-fence")
    store.recover("campaign", "private-fence")
    value = budget.snapshot()
    assert value["disposition"] == "UNKNOWN"
    assert value["budget"]["tokens_charged"] == 8000
    assert value["budget"]["active_seconds_charged"] == 30
    with pytest.raises(V2ContractError):
        budget.apply("open_session", "new")


def test_actual_overrun_persists_charge_and_blocks_spend(tmp_path):
    _, budget = setup(tmp_path)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 100, 50)
    budget.apply("mark_attempted", "attempt")
    with pytest.raises(V2ContractError, match="overrun"):
        budget.apply("settle_provider", "attempt", 120, 60)
    assert budget.snapshot()["budget"]["tokens_charged"] == 180
    with pytest.raises(V2ContractError):
        budget.apply("reserve_provider", "next", "path-one", "GENERATOR", 100, 50)


def test_judge_reserve_and_wait_never_reset_aggregate_budget(tmp_path):
    _, budget = setup(tmp_path)
    with pytest.raises(V2ContractError):
        budget.apply("reserve_provider", "too-large", "path-one", "GENERATOR", 262144, 10)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 100, 50)
    budget.apply("mark_attempted", "attempt")
    budget.apply("settle_provider", "attempt", 20, 10)
    budget.apply("enter_wait")
    budget.apply("human_continue")
    assert budget.snapshot()["budget"]["tokens_charged"] == 30
    assert budget.snapshot()["budget"]["protected"]["path-one"]["tokens"] == 4096
