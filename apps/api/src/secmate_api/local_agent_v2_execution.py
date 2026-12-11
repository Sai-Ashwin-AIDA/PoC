"""Private fenced budget facade, injected into dormant B2 workers only."""

from uuid import uuid4
from time import perf_counter
from time import monotonic
import math

from .local_agent_v2_validation import require, digest


class DurableBudget:
    def __init__(self, store, campaign_id, fence, *, ownership=None):
        self.store, self.campaign_id, self.fence = store, campaign_id, fence
        self.ownership = ownership

    def apply(self, method, *args, **kwargs):
        owner_state = None
        if self.ownership is not None:
            # Every transition is lease/fence/cancellation checked. Rehash the
            # execution closure at spending boundaries, not for each local
            # evidence append or already-observed usage settlement.
            owner_state = self.ownership.check(sources=method in {"reserve_active", "mark_attempted",
                                                                 "open_session", "begin_turn"})
        saved = self.store.read(self.campaign_id)
        require(saved["fence"] == self.fence, "Wrong private execution fence.")
        if owner_state is not None:
            require(all(saved["frozen"].get(key) == owner_state["frozen"].get(key)
                        for key in ("plan_sha256", "assessment_id", "path_id", "host_root", "runtime_sources_sha256")),
                    "Managed owner and durable campaign bind different frozen plan/owner identities.")
            if saved["frozen"].get("host_root") is not None:
                require(str(self.store.root) == saved["frozen"]["host_root"], "Frozen campaign store root changed.")
        return self.store.transition(self.campaign_id, self.fence, saved["revision"],
                                     str(uuid4()), method, *args, **kwargs)

    def snapshot(self):
        return self.store.read(self.campaign_id)

    def observe_overhead(self, seconds):
        saved = self.snapshot()
        require(saved["fence"] == self.fence, "Wrong observed-time owner.")
        if self.ownership is not None:
            owner = self.ownership.ledger.v2_live_fence(
                self.campaign_id, self.fence, self.ownership._verified_owner["frozen_sha256"])
            require(owner["state"] in {"ACTIVE", "UNKNOWN"}, "Released ownership cannot append late time.")
        return self.store.transition(self.campaign_id, self.fence, saved["revision"],
                                     str(uuid4()), "charge_active_overhead", seconds)

    def reserve_bounded_active(self, grant_id, path_id, phase, ceiling, minimum):
        """Allocate a real remaining window, never shrink native/recipe requirements."""
        require(type(ceiling) is int and type(minimum) is int and 1 <= minimum <= ceiling <= 450,
                "Invalid phase window.")
        began = monotonic()
        owner = self.ownership.check() if self.ownership is not None else None
        self.observe_overhead(monotonic() - began)
        self.reconcile_elapsed()
        saved = self.snapshot()
        require(saved["fence"] == self.fence, "Wrong phase owner.")
        if owner is not None:
            require(all(saved["frozen"].get(key) == owner["frozen"].get(key)
                        for key in ("plan_sha256", "assessment_id", "path_id", "host_root", "runtime_sources_sha256")),
                    "Phase owner/frozen campaign identity changed.")
        current = saved["budget"]
        protected = sum(value["judge_seconds"] + value["cleanup_seconds"] for value in current["protected"].values())
        pool = "judge_seconds" if phase == "JUDGE" else "cleanup_seconds" if phase == "CLEANUP" else None
        if pool:
            protected -= current["protected"][path_id][pool]
        available = current["ceilings"]["max_active_seconds"] - current["active_seconds_charged"] - protected
        if owner is not None:
            available = min(available, math.floor(owner["deadline"] - perf_counter() - protected))
        seconds = min(ceiling, available)
        require(seconds >= minimum, "Insufficient remaining active window for the unchanged native/phase bound.")
        if self.ownership is not None:
            self.ownership.check(sources=False)
        self.store.transition(self.campaign_id, self.fence, saved["revision"], str(uuid4()),
                              "reserve_active", grant_id, path_id, phase, seconds)
        return seconds

    def check_active_window(self, grant_id):
        self.reconcile_elapsed()
        saved = self.snapshot()["budget"]
        grant = saved["grants"][grant_id]
        require(grant["status"] == "ACTIVE" and not saved["violations"], "Active phase is stopped.")
        if self.ownership is not None:
            owner = self.ownership.check(sources=False)
            protected = sum(value["judge_seconds"] + value["cleanup_seconds"]
                            for value in saved["protected"].values())
            require(owner["deadline"] - perf_counter() >= grant["seconds"] + protected,
                    "Remaining owned wall window no longer protects the full phase and evaluation.")

    def reconcile_elapsed(self):
        """Conservative whole-owned-window floor; never refunds phase charges."""
        if self.ownership is None:
            return None
        owner = self.ownership.ledger.v2_live_fence(
            self.campaign_id, self.fence, self.ownership._verified_owner["frozen_sha256"])
        owner["frozen"] = self.ownership._verified_owner["frozen"]
        require(owner["state"] in {"ACTIVE", "UNKNOWN"}, "Released active time cannot be extended.")
        observed = perf_counter()
        elapsed = math.ceil(max(0, observed - owner["frozen"]["started_perf_counter"]))
        current = self.snapshot()["budget"]["active_seconds_charged"]
        if elapsed > current:
            self.observe_overhead(elapsed - current)
        return dict(started_perf_counter=owner["frozen"]["started_perf_counter"],
                    observed_perf_counter=observed, deadline_perf_counter=owner["deadline"],
                    elapsed_seconds=elapsed, active_window_seconds=owner["frozen"]["active_window_seconds"])

    def mark_unknown(self):
        self.store.recover(self.campaign_id, self.fence)
        if self.ownership is not None:
            self.ownership.unknown()


class V2ExecutionOwner:
    """Private hold in the actual managed global ledger; no route or job launcher."""
    def __init__(self, ledger, campaign_id, fence, frozen, *, active_seconds, source_guard=None):
        self.ledger, self.campaign_id, self.fence = ledger, campaign_id, fence
        self.source_guard = source_guard
        self.managed_guard = None
        ledger.acquire_v2_ownership(campaign_id, fence,
            dict(frozen, started_perf_counter=perf_counter(), active_window_seconds=active_seconds),
            active_seconds=active_seconds)
        self._verified_owner = ledger.v2_ownership(campaign_id, fence)

    @classmethod
    def attach_managed(cls, ledger, campaign_id, fence, *, source_guard, managed_guard):
        """Attach only inside a PID/fence-authorized worker; never reacquire a hold."""
        managed_guard()
        owner = cls.__new__(cls)
        owner.ledger, owner.campaign_id, owner.fence = ledger, campaign_id, fence
        owner.source_guard, owner.managed_guard = source_guard, managed_guard
        owner._verified_owner = ledger.v2_ownership(campaign_id, fence)
        owner.check()
        return owner

    def check(self, *, sources=True):
        if self.managed_guard is not None:
            self.managed_guard()
        if sources:
            state = self.ledger.v2_ownership(self.campaign_id, self.fence)
            require(state["frozen_sha256"] == self._verified_owner["frozen_sha256"],
                    "Frozen v2 owner identity changed.")
        else:
            state = self.ledger.v2_live_fence(
                self.campaign_id, self.fence, self._verified_owner["frozen_sha256"])
            state["frozen"] = self._verified_owner["frozen"]
        state["deadline"] = min(state["deadline"],
                                state["frozen"]["started_perf_counter"] + state["frozen"]["active_window_seconds"])
        require(state["state"] == "ACTIVE" and not state["cancelled"] and
                perf_counter() < state["deadline"], "V2 owner is cancelled, expired or uncertain; no further calls.")
        if sources and self.source_guard is not None:
            require(self.source_guard() == state["frozen"]["runtime_sources"], "Frozen v2 runtime source closure changed.")
            latest = self.ledger.v2_live_fence(self.campaign_id, self.fence, state["frozen_sha256"])
            latest["frozen"] = state["frozen"]
            latest["deadline"] = min(latest["deadline"],
                                     state["frozen"]["started_perf_counter"] + state["frozen"]["active_window_seconds"])
            require(latest["state"] == "ACTIVE" and not latest["cancelled"] and
                    perf_counter() < latest["deadline"] and
                    latest["frozen_sha256"] == state["frozen_sha256"],
                    "V2 ownership changed or expired during source verification.")
            if self.managed_guard is not None:
                self.managed_guard()
            state = latest
        return state

    def unknown(self):
        self.ledger.v2_ownership(self.campaign_id, self.fence, disposition="UNKNOWN")

    def cancel(self, budget):
        self.ledger.v2_ownership(self.campaign_id, self.fence, disposition="UNKNOWN", cancelled=True)
        budget.mark_unknown()

    def recover(self, budget):
        budget.mark_unknown()

    def release_verified(self, budget, verify):
        self.check()
        require(not self.ledger.active(), "Managed worker completion/publication remains unsettled.")
        saved = budget.snapshot()["budget"]
        require(saved["active_turn"] is None and not any(saved["sessions"].values()) and
                not any(item["status"] in {"RESERVED", "ATTEMPTED"} for item in saved["attempts"].values()) and
                not any(item["status"] == "ACTIVE" for item in saved["grants"].values()),
                "Unsettled native/provider ownership cannot release the global slot.")
        require(verify()["verified"] is True, "Only verified publication may release ownership.")
        self.ledger.v2_ownership(self.campaign_id, self.fence, disposition="RELEASED")

    def release_completed_publication(self, budget, job_id, verify):
        """Read-only recovery may release a proved settled stage after its call window.

        This does not grant cleanup, provider, target, follow-up or replacement
        authority. UNKNOWN remains subject to separate explicit resolution.
        """
        from pathlib import Path
        from .jobs import original_worker_exited
        from .run_store import RunStore
        state = self.ledger.v2_ownership(self.campaign_id, self.fence)
        require(state["state"] == "ACTIVE" and not state["cancelled"] and not self.ledger.active(),
                "UNKNOWN/cancelled/active managed ownership cannot be released by readback.")
        job = self.ledger.get(job_id)
        require(job["kind"] == "REGISTERED_V2_PATH" and job["state"] == "SUCCEEDED" and
                job.get("v2_campaign_id") == self.campaign_id and job.get("v2_fence") == self.fence and
                job.get("worker_completion") and not job["cancel_requested"] and original_worker_exited(job),
                "Only the original sealed, published, exited managed stage may release.")
        saved = budget.snapshot()
        require(saved["fence"] == self.fence and saved["disposition"] == "ACTIVE" and
                all(saved["frozen"].get(key) == state["frozen"].get(key)
                    for key in ("plan_sha256", "assessment_id", "path_id", "host_root", "runtime_sources_sha256")),
                "Recovered budget identity/disposition changed.")
        current = saved["budget"]
        require(not current["violations"] and current["active_turn"] is None and
                not any(current["sessions"].values()) and
                not any(item["status"] in {"RESERVED", "ATTEMPTED", "UNKNOWN"}
                        for item in current["attempts"].values()) and
                not any(item["status"] in {"ACTIVE", "UNKNOWN"} for item in current["grants"].values()),
                "Recovered execution remains uncertain.")
        source = RunStore(Path(job["source_root"]))
        receipt = source.job_receipt(job_id, "PUBLICATION")
        record = source.records().get(job["run_id"])
        verified = verify()
        require(receipt is not None and receipt["receipt_id"] == job.get("publication_receipt") and
                receipt.get("outcome") == "COMPLETED" and record is not None and
                digest(record) == receipt["payload_hash"] and
                verified.get("verified") is True and
                record.get("manifest_sha256") == verified["manifest_sha256"],
                "Recovered source publication/manifest verification is incomplete.")
        self.ledger.v2_ownership(self.campaign_id, self.fence, disposition="RELEASED")
