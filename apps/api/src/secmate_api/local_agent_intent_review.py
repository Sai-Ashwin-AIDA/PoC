"""Read-only accepted-intent proof for an explicit distinct-assessment review.

This is never an ownership resolution, owner approval, metadata check or retry.
"""
from contextlib import closing
import sqlite3

from . import jobs
from .local_agent_contracts import R, ContractError, digest, identity, parse_json

ACTION = "POST /api/v1/local-agent-assessments"

def _intent_execution_known(ledger,identifier):
    with closing(sqlite3.connect(ledger.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.1)) as db:
        db.execute("PRAGMA query_only=ON")
        rows=db.execute("SELECT payload FROM jobs WHERE json_extract(payload,'$.run_id')=? LIMIT 33",(identifier,)).fetchall()
    if not rows or len(rows)>32:
        return False
    return all(parse_json(raw.encode("utf-8"),262144).get("remote_disposition")!="UNKNOWN" for (raw,) in rows)


def _writers_settled(ledger):
    if not ledger.path.is_file():
        return False
    with closing(sqlite3.connect(ledger.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.1)) as db:
        db.execute("PRAGMA query_only=ON")
        rows=db.execute("SELECT payload FROM jobs LIMIT 4097").fetchall()
    if len(rows)>4096:
        return False
    for (raw,) in rows:
        state=parse_json(raw.encode("utf-8"),262144)
        if state.get("state") not in jobs.TERMINAL or state.get("private_writer_unsettled") or state.get("requires_explicit_resolution"):
            return False
        for pid_key,identity_key in (("pid","identity"),("worker_pid","worker_identity")):
            pid,expected=state.get(pid_key),state.get(identity_key)
            if pid is None:
                continue
            if type(pid) is not int or pid<1 or not expected:
                return False
            if not jobs.process_absent(pid):
                actual=jobs.process_identity(pid)
                if actual is None or actual==expected:
                    return False
    return True


def inspect_start_intent(service,registration_id,key):
    identity(registration_id);identity(key)
    operation=digest(["POST",ACTION,key])
    with jobs._registry_lock:
        saved=service.registry.get(registration_id)
        if saved is None:
            raise ContractError("REGISTRATION_NOT_FOUND",404)
        cache=jobs.RequestCache(service.lock_path)
        if not cache.ledger.path.is_file():
            raise ContractError("START_INTENT_NOT_FOUND",404)
        with closing(sqlite3.connect(cache.ledger.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.1)) as db:
            db.row_factory=sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            row=db.execute("SELECT * FROM requests WHERE request_key=?",(operation,)).fetchone()
        if row is None:
            raise ContractError("START_INTENT_NOT_FOUND",404)
        entry=dict(row)
        if (entry["action"]!=ACTION or entry["state"]!="COMMITTED" or entry["status_code"]!=202
            or entry["namespace"]!="local-agent"):
            raise ContractError("START_OUTCOME_REVIEW_REQUIRED",409)
        # replay() here reads the immutable acceptance receipt and current view.
        # It never dispatches work and uses the universal read-only repository.
        record,status=cache.replay(entry,{"local-agent":service.repository.root})
        if record is None:
            from .local_agent_purge import purged_intent
            proof=purged_intent(service.root,entry)
            if proof is not None:
                record=dict(assessment_id=proof["assessment_id"],record_revision=proof["record_revision"],
                    status=proof["status"],requires_explicit_resolution=False,
                    binding=dict(registration_id=proof["registration_id"]))
                status=202
        if record is None or status!=202 or record["binding"]["registration_id"]!=registration_id:
            raise ContractError("START_OUTCOME_REVIEW_REQUIRED",409)
        reason=None
        if record["requires_explicit_resolution"]:
            reason=dict(code="RESOLUTION_REQUIRED",message="Original ownership remains unresolved; no new intent is available.")
        elif record["status"] not in {"COMPLETED","FAILED","CANCELLED"}:
            reason=dict(code="ASSESSMENT_ACTIVE",message="The accepted assessment is still active.")
        elif not _intent_execution_known(cache.ledger,record["assessment_id"]):
            reason=dict(code="START_OUTCOME_REVIEW_REQUIRED",message="Original remote disposition is uncertain; this flow cannot release it.")
        elif service.checks.active or service.ownership_busy() or service.pending_resolution() or not _writers_settled(cache.ledger):
            reason=dict(code="OWNERSHIP_BUSY",message="Controller or private-writer ownership is not settled.")
        elif not saved["assessment_ready"]:
            reason=dict(code="ASSESSMENT_NOT_READY",message="Current registration is not ready for a distinct assessment.")
        return dict(schema_version=R,kind="START_INTENT_REVIEW",registration_id=registration_id,
            idempotency_key=key,assessment_id=record["assessment_id"],record_revision=record["record_revision"],
            status=record["status"],requires_explicit_resolution=record["requires_explicit_resolution"],
            may_configure_distinct=reason is None,reason=reason)
