"""Publication-only managed recovery. No client, provider, launcher or resume hook."""

from pathlib import Path
import hashlib

from .jobs import original_worker_exited
from .run_store import RunStore
from .local_agent_v2_validation import require, parse_json, digest


def recover_publication(session, budget, verify, *, result_name="managed-result.json"):
    """Commit only bytes already sealed by this original worker and verified again."""
    job = session.ledger.get(session.job_id)
    require(job["kind"] == "REGISTERED_V2_PATH" and
            job.get("v2_campaign_id") == budget.campaign_id and job.get("v2_fence") == budget.fence,
            "Wrong registered v2 publication recovery owner.")
    require(not job["cancel_requested"] and original_worker_exited(job),
            "Recovery requires the original worker's proved exit, not a replacement.")
    hold = session.ledger.v2_ownership(budget.campaign_id, budget.fence)
    require(hold["state"] == "ACTIVE" and not hold["cancelled"],
            "UNKNOWN/cancelled ownership cannot publish successful recovery.")
    session.completion(job)
    require(result_name in session.verified_files, "Original sealed publication result is unavailable.")
    sealed = parse_json(session.verified_files[result_name], 1048576)
    verified = verify()
    require(verified.get("verified") is True and sealed == verified,
            "Original completion and independently retained publication disagree.")
    require(budget.snapshot()["disposition"] == "ACTIVE",
            "UNKNOWN budget cannot be resumed or published as successful recovery.")
    payload = dict(run_id=session.run_id, status="COMPLETED",
                   manifest_sha256=verified["manifest_sha256"], worker_result_name=result_name,
                   worker_result_sha256=hashlib.sha256(session.verified_files[result_name]).hexdigest(),
                   completion_sha256=job["completion_hash"])
    receipt = session.intent(payload)
    RunStore(Path(job["source_root"])).save(payload, job_intent=receipt)
    session.acknowledge(receipt)
    session.ledger.update(session.job_id, session.token, remote_disposition="SETTLED", needs_publication=False)
    require(session.finish(), "Publication committed but managed ownership is not settled.")
    return verified


def read_committed_assessment(ledger, store, campaign_id, job_id, verify, contracts):
    """Normal parent readback requires API publication, not just a worker candidate."""
    job = ledger.get(job_id)
    require(job["kind"] == "REGISTERED_V2_PATH" and job["state"] == "SUCCEEDED" and
            job.get("v2_campaign_id") == campaign_id and original_worker_exited(job),
            "Parent Assessment publication is not committed.")
    source = RunStore(Path(job["source_root"]))
    receipt = source.job_receipt(job_id, "PUBLICATION")
    record = source.records().get(job["run_id"])
    marker = job.get("completion_manifest")
    require(receipt is not None and record is not None and marker is not None and
            receipt["receipt_id"] == job.get("publication_receipt") and
            receipt.get("outcome") == "COMPLETED" and digest(record) == receipt["payload_hash"] and
            digest(marker) == job.get("completion_hash") == record.get("completion_sha256") and
            marker["files"].get(record.get("worker_result_name")) == record.get("worker_result_sha256"),
            "Parent source receipt/completion linkage changed.")
    hold = ledger.v2_ownership(campaign_id, job["v2_fence"])
    require(hold["state"] in {"ACTIVE", "RELEASED"} and not hold["cancelled"] and
            hold["frozen_sha256"] == job["v2_frozen_sha256"],
            "UNKNOWN parent ownership cannot appear as completed publication.")
    verified = verify()
    require(verified.get("verified") is True and verified["manifest_sha256"] == record["manifest_sha256"],
            "Committed parent/immutable publication disagrees.")
    manifest = store.publication(campaign_id)
    entries = [entry for entry in manifest["objects"] if entry["model"] == "Assessment"]
    require(len(entries) == 1 and entries[0]["ref"]["sha256"] == manifest["assessment_sha256"],
            "Committed parent Assessment closure missing.")
    assessment = contracts.validate("Assessment", store.object(entries[0]["ref"])[1])
    require(assessment["execution_plan_sha256"] == hold["frozen"]["plan_sha256"] and
            assessment["assessment_id"] == hold["frozen"]["assessment_id"],
            "Committed parent/frozen owner identity changed.")
    return assessment
