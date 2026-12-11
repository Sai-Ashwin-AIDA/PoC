"""Private v2 holds share the existing managed global slot, isolated roots only."""

import pytest

from secmate_api.jobs import JobLedger, diagnostic_slot
from secmate_api.local_agent_v2_execution import DurableBudget, V2ExecutionOwner
from secmate_api.local_agent_v2_validation import V2ContractError
from secmate_api.run_store import RunStoreError
from test_local_agent_v2_store import setup


def owned(tmp_path, *, sources=None):
    store, budget = setup(tmp_path)
    ledger = JobLedger(tmp_path / "managed" / "inference.lock")
    ledger.initialize_v2_ownership()
    owner = V2ExecutionOwner(ledger, "campaign", "private-fence",
                             dict(plan_sha256="b" * 64, runtime_sources=sources), active_seconds=450,
                             source_guard=(lambda: sources) if sources is not None else None)
    return ledger, owner, DurableBudget(store, "campaign", "private-fence", ownership=owner)


def test_global_exclusion_is_bidirectional_and_diagnostics_cannot_overlap(tmp_path):
    ledger, owner, budget = owned(tmp_path)
    with pytest.raises(FileExistsError):
        ledger.prepare("other", "SYNTHETIC", tmp_path / "other")
    with pytest.raises(FileExistsError):
        with diagnostic_slot(ledger.lock_path):
            raise AssertionError("Diagnostic cannot share the v2 owner.")
    owner.release_verified(budget, lambda: {"verified": True})
    legacy = ledger.prepare("other", "SYNTHETIC", tmp_path / "other")
    with pytest.raises(FileExistsError):
        V2ExecutionOwner(ledger, "new", "new-fence", {}, active_seconds=450)
    assert legacy["state"] == "PREPARED"


def test_cancel_and_restart_keep_global_slot_and_charge_missing_usage_once(tmp_path):
    ledger, owner, budget = owned(tmp_path)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
    budget.apply("mark_attempted", "attempt")
    budget.apply("reserve_active", "grant", "path-one", "GENERATION", 30)
    owner.cancel(budget)
    with pytest.raises(V2ContractError):
        budget.apply("open_session", "no-replay")
    owner.recover(budget)
    saved = budget.snapshot()["budget"]
    assert saved["tokens_charged"] == 8000
    assert saved["active_seconds_charged"] == 30
    assert JobLedger(ledger.lock_path).has_v2_ownership()
    with pytest.raises(FileExistsError):
        ledger.prepare("other", "SYNTHETIC", tmp_path / "other")
    with pytest.raises(V2ContractError):
        owner.release_verified(budget, lambda: {"verified": True})


def test_unsettled_native_session_cannot_release_managed_ownership(tmp_path):
    ledger, owner, budget = owned(tmp_path)
    budget.apply("open_session", "native-reservation")
    with pytest.raises(V2ContractError, match="Unsettled"):
        owner.release_verified(budget, lambda: {"verified": True})
    assert ledger.has_v2_ownership()


@pytest.mark.parametrize("pending", ["provider", "grant", "turn"])
def test_each_outstanding_boundary_prevents_release(tmp_path, pending):
    ledger, owner, budget = owned(tmp_path)
    if pending == "provider":
        budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
        budget.apply("mark_attempted", "attempt")
    elif pending == "grant":
        budget.apply("reserve_active", "grant", "path-one", "GENERATION", 30)
    else:
        budget.apply("open_session", "native")
        budget.apply("begin_turn", "submission", "native", 1)
        budget.apply("finish_turn", "submission", settled=False)
    called = []
    with pytest.raises(V2ContractError, match="Unsettled"):
        owner.release_verified(budget, lambda: called.append(True))
    assert called == []
    assert JobLedger(ledger.lock_path).has_v2_ownership()


def test_failed_or_interrupted_publication_verification_retains_slot(tmp_path):
    ledger, owner, budget = owned(tmp_path)
    with pytest.raises(V2ContractError, match="verified publication"):
        owner.release_verified(budget, lambda: {"verified": False})
    assert ledger.has_v2_ownership()

    def interrupted():
        raise OSError("Disposable publication readback unavailable")

    with pytest.raises(OSError, match="readback"):
        owner.release_verified(budget, interrupted)
    assert JobLedger(ledger.lock_path).has_v2_ownership()


def test_unknown_recovery_never_admits_replacement_or_settles_late_usage(tmp_path):
    ledger, owner, budget = owned(tmp_path)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
    budget.apply("mark_attempted", "attempt")
    owner.recover(budget)
    charged = budget.snapshot()["budget"]["tokens_charged"]
    with pytest.raises(V2ContractError):
        budget.apply("settle_provider", "attempt", 1, 1)
    owner.recover(budget)
    assert budget.snapshot()["budget"]["tokens_charged"] == charged == 8000
    with pytest.raises(RunStoreError, match="storage"):
        V2ExecutionOwner(JobLedger(ledger.lock_path), "replacement", "new", {}, active_seconds=450)


def test_source_change_blocks_new_spending_without_losing_observed_settlement(tmp_path):
    sources = {"source_sha256": "a" * 64}
    ledger, owner, budget = owned(tmp_path, sources=sources)
    budget.apply("reserve_provider", "attempt", "path-one", "GENERATOR", 8000, 1000)
    budget.apply("mark_attempted", "attempt")
    sources["source_sha256"] = "b" * 64
    # An observed response must still be charged, but grants/native/provider
    # dispatch cannot proceed under changed executable bytes.
    budget.apply("settle_provider", "attempt", 100, 50)
    with pytest.raises(V2ContractError, match="source closure"):
        budget.apply("reserve_active", "new-grant", "path-one", "GENERATION", 30)
    with pytest.raises(V2ContractError, match="source closure"):
        budget.apply("open_session", "new-native")
    assert budget.snapshot()["budget"]["tokens_charged"] == 150
    assert ledger.has_v2_ownership()


@pytest.mark.parametrize("change", ["unknown", "expiry"])
def test_revocation_during_source_check_cannot_admit_spending(tmp_path, change):
    sources = {"source_sha256": "a" * 64}
    ledger, owner, budget = owned(tmp_path, sources=sources)

    def changed():
        if change == "unknown":
            owner.unknown()
        else:
            with ledger.connection() as db:
                db.execute("UPDATE local_agent_v2_holds SET deadline=0 WHERE campaign_id='campaign'")
        return sources

    owner.source_guard = changed
    with pytest.raises(V2ContractError, match="during source verification"):
        budget.apply("reserve_active", "never-admitted", "path-one", "GENERATION", 30)
    assert budget.snapshot()["budget"]["grants"] == {}
    assert ledger.has_v2_ownership()


def test_whole_owned_window_is_a_floor_not_a_second_charge_or_refund(tmp_path, monkeypatch):
    from secmate_api import local_agent_v2_execution as execution
    ledger, owner, budget = owned(tmp_path)
    started = ledger.v2_ownership("campaign", "private-fence")["frozen"]["started_perf_counter"]
    monkeypatch.setattr(execution, "perf_counter", lambda: started + 5.2)
    budget.reconcile_elapsed()
    assert budget.snapshot()["budget"]["active_seconds_charged"] == 6
    saved = budget.snapshot()
    budget.reconcile_elapsed()
    assert budget.snapshot() == saved
    budget.observe_overhead(2)
    budget.reconcile_elapsed()
    assert budget.snapshot()["budget"]["active_seconds_charged"] == 8
