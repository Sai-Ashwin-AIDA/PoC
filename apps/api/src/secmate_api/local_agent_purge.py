"""Explicit offline failed-dataset purge; minimal immutable intent tombstones only.

No browser delete endpoint, credential recovery, model call or implicit repair.
"""
from contextlib import closing
from datetime import datetime
from pathlib import Path
import os
import re
import shutil
import sqlite3

from . import jobs
from .local_agent_contracts import A,ContractError,canonical,digest,identity,parse_json
from .local_agent_assessment_runs import LocalAgentRepository
from .local_agent_store import schema_signature
from .local_agent_registrations import now

FORMAT="secmate-local-agent-purge-v1"
ACTION="POST /api/v1/local-agent-assessments"


def _plain(path,root):
    path=Path(path)
    if not path.is_relative_to(root):
        raise ContractError()
    current=path
    while current.is_relative_to(root):
        if current.exists() and (current.is_symlink() or getattr(current.lstat(),"st_file_attributes",0)&0x400):
            raise ContractError()
        if current==root:break
        current=current.parent
    return path


def _write(path,value,root):
    _plain(path,root)
    path.parent.mkdir(parents=True,exist_ok=True)
    raw=canonical(value)
    if path.exists():
        if path.read_bytes()!=raw:raise ContractError("PURGE_CONFLICT",409)
        return
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())


def _read(path,root,bound=16384):
    _plain(path,root)
    if not path.is_file():return None
    with path.open("rb") as stream:
        value=parse_json(stream.read(bound+1),bound)
    if type(value) is not dict or set(value)!={"payload","sha256"} or digest(value["payload"])!=value["sha256"]:
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    return value["payload"]


def read_purge(data_root,identifier):
    identity(identifier);root=Path(data_root)
    value=_read(root/"local-agent-purged/records"/(identifier+".json"),root)
    if value is None:return None
    return _validate(value,identifier)


def _validate(value,identifier):
    expected={"schema_version","assessment_id","registration_id","record_revision","status","purged_at",
              "requires_explicit_resolution","remote_disposition","accepted_requests"}
    if (set(value)!=expected or value["schema_version"]!=FORMAT or value["assessment_id"]!=identifier
        or value["status"]!="FAILED" or value["requires_explicit_resolution"] is not False
        or value["remote_disposition"] not in {"SETTLED","NOT_SUBMITTED","REJECTED"}
        or type(value["record_revision"]) is not int or value["record_revision"]<1
        or type(value["accepted_requests"]) is not list or not 1<=len(value["accepted_requests"])<=4):
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    identity(value["registration_id"])
    for request in value["accepted_requests"]:
        if (type(request) is not dict or set(request)!={"request_key","body_hash","job_id","action","namespace","status_code","acceptance_receipt_id"}
            or request["action"]!=ACTION or request["namespace"]!="local-agent" or request["status_code"]!=202
            or any(type(request[k]) is not str or not re.fullmatch("[0-9a-f]{64}",request[k]) for k in ("request_key","body_hash"))
            or type(request["job_id"]) is not str or not re.fullmatch("job-[0-9a-f]{32}",request["job_id"])
            or type(request["acceptance_receipt_id"]) is not str
            or not re.fullmatch(re.escape(request["job_id"])+r":ACCEPTANCE:[0-9a-f]{64}",request["acceptance_receipt_id"])):
            raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    if len({r["request_key"] for r in value["accepted_requests"]})!=len(value["accepted_requests"]):
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    # Validate public time without loading configuration or accepting arbitrary prose.
    stamp=value["purged_at"]
    if type(stamp) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z",stamp):
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    try:datetime.fromisoformat(stamp[:-1]+"+00:00")
    except ValueError:raise ContractError("EVIDENCE_INTEGRITY_FAILED",503) from None
    return value


def purged_view(data_root,identifier):
    value=read_purge(data_root,identifier)
    if value is None:return None
    return dict(schema_version=A,kind="PURGED_ASSESSMENT",**{key:value[key] for key in
        ("assessment_id","registration_id","record_revision","status","purged_at","requires_explicit_resolution")})


def purged_intent(data_root,entry):
    root=Path(data_root);key=entry["request_key"]
    if not re.fullmatch("[0-9a-f]{64}",key):raise ContractError()
    index=_read(root/"local-agent-purged/intents"/(key+".json"),root)
    if index is None:return None
    if set(index)!={"assessment_id","tombstone_sha256","request_key"} or index["request_key"]!=key:
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    tombstone=read_purge(root,index["assessment_id"])
    if tombstone is None or digest(tombstone)!=index["tombstone_sha256"] or tombstone["assessment_id"]!=entry["run_id"]:
        raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
    for request in tombstone["accepted_requests"]:
        if all(request[name]==entry[name] for name in ("request_key","body_hash","job_id","action","namespace","status_code")):
            return tombstone
    raise ContractError("START_OUTCOME_REVIEW_REQUIRED",409)


def purge_failed(data_root,identifiers,*,confirmed=False):
    """Caller explicitly authorizes exact IDs; API must be stopped under its guard."""
    if confirmed is not True or not identifiers or len(identifiers)>32 or len(set(identifiers))!=len(identifiers):
        raise ContractError()
    for identifier in identifiers:identity(identifier)
    root=Path(data_root).resolve(strict=True)
    _plain(root,root)
    if shutil.disk_usage(root).free<4*1024*1024:raise ContractError("STORAGE_BUDGET_EXCEEDED",503)
    repository=LocalAgentRepository(root)
    ledger=jobs.JobLedger(root/"deepteam-runs/active-run.lock")
    from .local_agent_intent_review import _writers_settled,_intent_execution_known
    # Reject existing work before acquiring a new controller epoch, then recheck
    # under the exclusive API-startup guard to close the admission race.
    if (root/"deepteam-runs/active-run.lock").exists() or not _writers_settled(ledger):
        raise ContractError("ASSESSMENT_BUSY",409)
    with jobs.ControllerGuard(ledger.path.parent):
        if (root/"deepteam-runs/active-run.lock").exists():
            raise ContractError("ASSESSMENT_BUSY",409)
        if not _writers_settled(ledger):raise ContractError("ASSESSMENT_BUSY",409)
        plans=[];requests=jobs.RequestCache(root/"deepteam-runs/active-run.lock")
        with closing(sqlite3.connect(ledger.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=.1)) as db:
            db.row_factory=sqlite3.Row;db.execute("PRAGMA query_only=ON")
            for identifier in identifiers:
                journal=_read(root/"local-agent-purged/journal"/(identifier+".json"),root,65536)
                if journal is not None and (set(journal)!={"tombstone","object_shas"} or type(journal["object_shas"]) is not list):
                    raise ContractError("PURGE_CONFLICT",409)
                previous=_validate(journal["tombstone"],identifier) if journal else None
                view=repository.get(identifier)
                retained=view is not None
                if view is None and previous is not None:
                    view=dict(assessment_id=identifier,status="FAILED",requires_explicit_resolution=False,
                        record_revision=previous["record_revision"],binding=dict(registration_id=previous["registration_id"]))
                if view is None or view["status"]!="FAILED" or view["requires_explicit_resolution"] or not _intent_execution_known(ledger,identifier):
                    raise ContractError("PURGE_CONFLICT",409)
                rows=db.execute("SELECT * FROM requests WHERE run_id=? AND namespace='local-agent'",(identifier,)).fetchall()
                if not 1<=len(rows)<=4:raise ContractError("PURGE_CONFLICT",409)
                accepted=[]
                for row in rows:
                    entry=dict(row)
                    if retained:
                        replay,status=requests.replay(entry,{"local-agent":repository.root})
                        if entry["state"]!="COMMITTED" or status!=202 or replay!=view:raise ContractError("PURGE_CONFLICT",409)
                        receipt=repository.job_receipt(entry["job_id"],"ACCEPTANCE")
                        proof={**{key:entry[key] for key in ("request_key","body_hash","job_id","action","namespace","status_code")},
                            "acceptance_receipt_id":receipt["receipt_id"]}
                    else:
                        proof=next((p for p in previous["accepted_requests"] if all(p[k]==entry[k] for k in
                            ("request_key","body_hash","job_id","action","namespace","status_code"))),None)
                        if entry["state"]!="COMMITTED" or proof is None:raise ContractError("PURGE_CONFLICT",409)
                    accepted.append(proof)
                job_rows=db.execute("SELECT payload FROM jobs WHERE json_extract(payload,'$.run_id')=?",(identifier,)).fetchall()
                states=[parse_json(row[0].encode("utf-8"),262144) for row in job_rows]
                if any(s["kind"] not in {"LOCAL_AGENT_TARGET","LOCAL_AGENT_JUDGE"} for s in states):
                    raise ContractError("PURGE_CONFLICT",409)
                disposition="SETTLED" if any(s.get("remote_disposition")=="SETTLED" for s in states) else "NOT_SUBMITTED"
                if any(s.get("execution_started") and s.get("remote_disposition") not in {"SETTLED","NOT_SUBMITTED","REJECTED"} for s in states):
                    raise ContractError("PURGE_CONFLICT",409)
                folders=[repository.root/"admissions"/identifier]
                for state in states:
                    if not re.fullmatch("job-[0-9a-f]{32}",state["job_id"]):raise ContractError()
                    folders.append(repository.root/"stages"/state["job_id"])
                    directory=state.get("directory_name",state["job_id"])
                    if type(directory) is not str or not re.fullmatch(r"(?:j[0-9a-f]+|job-[0-9a-f]{32})",directory):raise ContractError()
                    aliases=db.execute("SELECT payload FROM jobs WHERE json_extract(payload,'$.directory_name')=?",(directory,)).fetchall()
                    if any(parse_json(alias[0].encode("utf-8"),262144)["job_id"]!=state["job_id"] for alias in aliases):
                        raise ContractError("PURGE_CONFLICT",409)
                    folders.append(ledger.root/directory)
                for folder in folders:
                    _plain(folder,root)
                    if folder.exists():
                        for path in folder.rglob("*"):_plain(path,root)
                with repository.store.connection() as connection:
                    artifacts=connection.execute("SELECT sha256 FROM artifacts WHERE assessment_id=?",(identifier,)).fetchall()
                shas={row[0] for row in artifacts} if retained else set(journal["object_shas"])
                if len(shas)>256:raise ContractError()
                if any(type(sha) is not str or not re.fullmatch("[0-9a-f]{64}",sha) for sha in shas):raise ContractError()
                tombstone=dict(schema_version=FORMAT,assessment_id=identifier,
                    registration_id=view["binding"]["registration_id"],record_revision=view["record_revision"],
                    status="FAILED",purged_at=now(),requires_explicit_resolution=False,
                    remote_disposition=disposition,accepted_requests=accepted)
                if previous is not None:
                    if any(tombstone[k]!=previous[k] for k in tombstone if k!="purged_at"):
                        raise ContractError("PURGE_CONFLICT",409)
                    tombstone=previous
                    if set(journal["object_shas"])!=shas:raise ContractError("PURGE_CONFLICT",409)
                plans.append(dict(tombstone=tombstone,folders=folders,shas=shas))
        # Durable minimal recovery journal BEFORE the destructive transaction.
        for plan in plans:
            value=plan["tombstone"];identifier=value["assessment_id"]
            cleanup=dict(tombstone=value,object_shas=sorted(plan["shas"]))
            _write(root/"local-agent-purged/journal"/(identifier+".json"),
                dict(payload=cleanup,sha256=digest(cleanup)),root)
        with repository.store.connection(write=True) as connection:
            before=schema_signature(connection)
            triggers=connection.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name IN ('artifacts_no_delete','receipts_no_delete')").fetchall()
            if len(triggers)!=2:raise ContractError()
            connection.execute("PRAGMA secure_delete=ON")
            for name,_ in triggers:connection.execute("DROP TRIGGER "+name)
            for identifier in identifiers:
                for table in ("artifacts","controller_receipts","reservations","assessments"):
                    connection.execute("DELETE FROM "+table+" WHERE assessment_id=?",(identifier,))
            for _,sql in triggers:connection.execute(sql)
            if schema_signature(connection)!=before or connection.execute("PRAGMA foreign_key_check").fetchall():
                raise ContractError()
        removed=0
        for plan in plans:
            for sha in plan["shas"]:
                with repository.store.connection() as connection:
                    used=connection.execute("SELECT 1 FROM artifacts WHERE sha256=? LIMIT 1",(sha,)).fetchone()
                if used is None:
                    path=_plain(repository.root/"objects/sha256"/sha[:2]/(sha[2:]+".json"),root)
                    if path.exists():path.unlink();removed+=1
            for folder in plan["folders"]:
                if folder.is_dir():shutil.rmtree(folder)
            value=plan["tombstone"];identifier=value["assessment_id"]
            _write(root/"local-agent-purged/records"/(identifier+".json"),dict(payload=value,sha256=digest(value)),root)
            for request in value["accepted_requests"]:
                index=dict(assessment_id=identifier,tombstone_sha256=digest(value),request_key=request["request_key"])
                _write(root/"local-agent-purged/intents"/(request["request_key"]+".json"),dict(payload=index,sha256=digest(index)),root)
        with closing(sqlite3.connect(repository.store.path.resolve().as_uri()+"?mode=rw",uri=True,timeout=.1)) as db:
            if db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]!=0:
                raise ContractError("PURGE_CONFLICT",409)
        return dict(purged_assessment_ids=list(identifiers),removed_object_files=removed,
            tombstones_retained=True,registrations_credentials_reviews_unchanged=True,
            secure_erasure_not_claimed=True)


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root",type=Path,required=True)
    parser.add_argument("--ids",nargs="+",required=True)
    parser.add_argument("--confirm-exact-failed-purge",action="store_true")
    args=parser.parse_args()
    # The operational CLI never silently selects a sibling/default root.
    expected=Path(__file__).resolve().parents[4]/"apps/api/data"
    _plain(expected,Path(expected.anchor))
    if args.data_root.absolute()!=expected or args.data_root.resolve()!=expected.resolve():raise SystemExit("Explicit operational root mismatch.")
    result=purge_failed(args.data_root,args.ids,confirmed=args.confirm_exact_failed_purge)
    import json
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
