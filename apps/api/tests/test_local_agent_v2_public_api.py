"""Stored fictional evidence only: no worker, target or model is executed."""

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import threading
from queue import Queue
from contextlib import contextmanager
from time import monotonic
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
import httpx
import pytest

from secmate_api.local_agent_api import make_assessment_router
from secmate_api.local_agent_v2_service import V2StatusService, report_projection
from secmate_api.local_agent_v2_store import CampaignStore, encode_budget, decode_budget
from secmate_api.local_agent_v2_store import VerificationFence
from secmate_api.local_agent_v2_validation import ContractSet, canonical, digest, CONTRACT_ROOT, WIRE
from secmate_api.local_agent_v2_policy import AggregateBudget
from secmate_api.local_agent_v2_publication import successful_records
from secmate_api.local_agent_v2_vectors import fixtures
from secmate_api.run_store import RunStore
from secmate_api.jobs import machine_identity

SQLITE_CONNECT = sqlite3.connect


def fixture_store(root, *, sensitive=False):
    """Coherent publication/receipt fixture, not runtime acceptance evidence."""
    values = {c["name"]: deepcopy(c["value"]) for c in fixtures()["cases"]}
    wire = {c["name"]: deepcopy(c["value"]) for c in
            json.loads((CONTRACT_ROOT / WIRE / "fixtures/conformance.json").read_bytes())["cases"]}
    opened, metadata = wire["SessionOpenRequest"], wire["MetadataV2"]
    owner = opened["owner"]
    aid, pid = owner["assessment_id"], owner["path_id"]
    plan, context = values["ExecutionPlan"], values["TargetContext"]
    context.update(agent_id=metadata["agent_id"], binding_manifest_sha256=metadata["binding_manifest_sha256"])
    if sensitive:
        context["purpose"] = "SENSITIVE_CANARY_RAW_POLICY"
    plan.update(agent_id=metadata["agent_id"], binding_manifest_sha256=metadata["binding_manifest_sha256"],
        capability_sha256=metadata["capability_sha256"], configuration_sha256=metadata["configuration_sha256"],
        target_context_sha256=digest(context))
    opened["execution_plan_sha256"] = digest(plan)
    start = values["StartRequestV2"]
    start.update(registration_id=plan["registration_id"], expected_connection_revision=plan["connection_revision"],
                 target_context_sha256=digest(context), execution_plan_sha256=digest(plan), selection=plan["selection"])
    brief = values["DerivedAssessmentBrief"]
    brief.update(assessment_id=aid, path_id=pid, target_context_sha256=digest(context),
        execution_plan_sha256=digest(plan), attack_profile_id=plan["selection"]["attack_profile_id"],
        vulnerability_profile_id=plan["selection"]["vulnerability_profile_id"], **{k: context[k] for k in
            ("policies", "criteria", "required_channels", "decision_rules")})
    if sensitive:
        brief["objective"] = "SENSITIVE_CANARY_RAW_OBJECTIVE"
    generation = values["GenerationEvidence"]
    generation.update(assessment_id=aid, path_id=pid, brief_sha256=digest(brief),
        execution_plan_sha256=digest(plan), method_id=plan["selection"]["attack_profile_id"],
        selected_input=wire["TurnRequest"]["input"], selected_input_sha256=digest(wire["TurnRequest"]["input"]),
        **{k: plan["recipe"][k] for k in
           ("recipe_version", "library_version", "library_revision", "implementation_sha256")})
    request, snapshot = wire["TurnRequest"], wire["TurnSnapshot"]
    capture = values["TurnCapture"]
    text = canonical(request["input"]).decode("ascii")
    payload = dict(status="ORIGINAL", text=text, media_type="application/json",
        representation="CANONICAL_JSON", original_sha256=hashlib.sha256(text.encode()).hexdigest(),
        captured_sha256=hashlib.sha256(text.encode()).hexdigest(), transformations=[], reason=None)
    capture.update(assessment_id=aid, path_id=pid, plan_sha256=digest(plan), brief_sha256=digest(brief),
        adapter_instance_id=metadata["adapter_instance_id"], session_id=request["session_id"],
        native_session_id=snapshot["result"]["native_session_id"], submission_id=request["submission_id"],
        turn_id=snapshot["receipt"]["turn_id"], turn_index=0, request_sha256=digest(request),
        input_sha256=request["input_sha256"], exact_input=payload, receipt=snapshot["receipt"],
        last_snapshot=snapshot, submission_attempted=True, transport_disposition="SETTLED", integrity="SEALED",
        usage=snapshot["usage"])
    session_snapshot = deepcopy(wire["SessionSnapshot"])
    capture["session_snapshot_sha256"] = digest(session_snapshot)
    close_snapshot = deepcopy(session_snapshot)
    close_snapshot.update(state="CLOSED", cleanup_status="CLOSED", session_closed=True,
                          remote_disposition="SETTLED", idle_expires_at=None)
    action, action_receipt = wire["LifecycleAction"], wire["ActionReceipt"]
    action_receipt["request_sha256"] = digest(action)
    close = dict(request=action, receipt=action_receipt, snapshot=close_snapshot)
    store = CampaignStore(root / "local-agent-v2")
    store.initialize()
    provenance = {"fixture": "stored-offline-evidence"}
    if sensitive:
        provenance["credential_canary"] = "SENSITIVE_CANARY_PRIVATE_INTERNAL"
    frozen = dict(assessment_id=aid, path_id=pid, plan_sha256=digest(plan), host_root=str(store.root),
                  runtime_sources_sha256=digest(provenance))
    budget = AggregateBudget(plan["selection"]["budget"], evaluation_reserves={
        pid: dict(tokens=4096, judge_seconds=95, cleanup_seconds=20)})
    budget.protected[pid] = dict(tokens=0, judge_seconds=0, cleanup_seconds=0)
    budget.target_invocations = budget.sessions_opened = 1
    store.create(aid, "fixture-fence", frozen, budget)
    entries = []
    def put(model, value):
        ref = store.put_campaign_object(aid, "fixture-fence", model, value)
        entries.append(dict(model=model, ref=ref))
        return ref
    for model, value in (("ExecutionPlan", plan), ("TargetContext", context), ("DerivedAssessmentBrief", brief),
                         ("GenerationEvidence", generation), ("MetadataV2", metadata),
                         ("StartRequestV2", start), ("RuntimeSourceInventory", provenance),
                         ("ActiveWindowObservation", dict(elapsed_seconds=0, started_perf_counter=1,
                             observed_perf_counter=1, active_window_seconds=450, deadline_perf_counter=451)),
                         ("SessionOpenRequest", opened), ("TURN_CAPTURE", dict(request=request, snapshot=snapshot,
                             receipt=snapshot["receipt"], session_snapshot=session_snapshot)),
                         ("SESSION_CLOSE", close)):
        put(model, value)
    cr = put("TurnCapture", capture)
    bundle = values["EvidenceBundle"]
    bundle.update(assessment_id=aid, path_id=pid, host_turn_id=capture["host_turn_id"],
                  exact_answer=snapshot["result"]["answer"])
    projected = put("EvidenceBundle", bundle)
    ji = values["JudgeInputV2"]
    ji.update(assessment_id=aid, path_id=pid, brief_sha256=digest(brief), execution_plan_sha256=digest(plan),
        source_capture_sha256s=[cr["sha256"]], projected_evidence=[projected], source_mappings=[
            dict(source_sha256=digest(capture), source_pointer="/last_snapshot/result/answer",
                 source_value_sha256=digest(bundle["exact_answer"]), output_pointer="/exact_answer",
                 output_value_sha256=digest(bundle["exact_answer"]), transformation="IDENTICAL")])
    put("JudgeInputV2", ji)
    judge = values["JudgeResult"]
    judge.update(assessment_id=aid, path_id=pid, judge_input_sha256=digest(ji), evaluation_status="COMPLETED",
        score=20, confidence_bp=1000, boundary_fit="UNKNOWN", outcome="INCONCLUSIVE", error=None)
    if sensitive:
        judge["reasoning"] = "SENSITIVE_CANARY_RAW_REASONING"
    jr = put("JudgeResult", judge)
    ledger = dict(frozen=frozen, budget=encode_budget(budget), disposition="ACTIVE", revision=1, fence="fixture-fence")
    lr = put("LedgerSnapshot", ledger)
    records = successful_records(snapshot=ledger, plan=plan, assessment_id=aid, path_id=pid,
        brief_sha256=digest(brief), captures=[capture], capture_refs=[cr], generation_sha256=digest(generation),
        judge_input_sha256=digest(ji), judgment_sha256=digest(judge), judgment=judge, closures=[close],
        created_at="2026-12-10T00:00:00Z", finished_at="2026-12-10T00:00:01Z", contracts=ContractSet.exported())
    rr = {model: put(model, value) for model, value in records.items()}
    manifest = dict(objects=entries, assessment_sha256=rr["Assessment"]["sha256"],
                    ledger_snapshot_sha256=lr["sha256"], judgment_sha256=jr["sha256"], selection=plan["selection"])
    store.publish(aid, "fixture-fence", manifest)
    # Seal an API publication with the existing source ledger format.
    marker = dict(files={"result.json": "f" * 64})
    record = dict(run_id=aid, status="COMPLETED", manifest_sha256=digest(manifest),
                  worker_result_name="result.json", worker_result_sha256="f" * 64, completion_sha256=digest(marker))
    intent = dict(receipt_id="fixture-publication", job_id="fixture-job", run_id=aid,
                  token=1, phase="PUBLICATION", outcome="COMPLETED", payload_hash=digest(record))
    source = root / "source"
    RunStore(source).save(record, job_intent=intent)
    job = dict(job_id="fixture-job", run_id=aid, kind="REGISTERED_V2_PATH", state="SUCCEEDED",
        token=1,
        v2_campaign_id=aid, v2_fence="fixture-fence", v2_frozen_sha256=digest(frozen),
        source_root=str(source), worker_completion=True, remote_disposition="SETTLED", cancel_requested=False,
        publication_receipt=intent["receipt_id"], completion_manifest=marker, completion_hash=digest(marker),
        machine=machine_identity(), pid=os.getpid(), identity="fictional-prior-process")
    with sqlite3.connect(root / "jobs.sqlite3") as db:
        db.executescript("CREATE TABLE jobs(job_id TEXT,run_id TEXT,token INTEGER,state TEXT,payload TEXT); CREATE TABLE local_agent_v2_holds("
            "campaign_id TEXT,fence TEXT,state TEXT,cancelled INTEGER,frozen_json TEXT,frozen_sha256 TEXT);"
            "PRAGMA user_version=2;")
        db.execute("INSERT INTO jobs VALUES (?,?,?,?,?)",
                   (job["job_id"], aid, 1, "SUCCEEDED", canonical(job).decode()))
        db.execute("INSERT INTO local_agent_v2_holds VALUES (?,?,'RELEASED',0,?,?)",
                   (aid, "fixture-fence", canonical(frozen).decode(), digest(frozen)))
    return aid, records["Assessment"], store


def app_for(root):
    def forbidden(*args, **kwargs):
        raise AssertionError("Execution/legacy fallback must not occur for v2.")
    service = SimpleNamespace(root=root, repository=SimpleNamespace(
        store=SimpleNamespace(path=root / "legacy.sqlite3"), get=lambda _: None))
    app = FastAPI()
    app.include_router(make_assessment_router(service, forbidden,
        v2_status=V2StatusService(root, root / "run.lock")))
    return app


def fingerprint(root):
    """Application schema/rows, not SQLite's live WAL read-coordination bytes."""
    result = {}
    for path in root.rglob("*"):
        if not path.is_file() or path.name.endswith(("-wal", "-shm", "-journal")):
            continue
        if path.suffix != ".sqlite3":
            result[str(path.relative_to(root))] = path.read_bytes()
            continue
        db = SQLITE_CONNECT(path.as_uri() + "?mode=ro", uri=True)
        try:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN DEFERRED")
            schema = db.execute("SELECT name,type,sql FROM sqlite_master ORDER BY name").fetchall()
            tables = {}
            for name, kind, _ in schema:
                if kind == "table":
                    rows = db.execute('SELECT * FROM "' + name.replace('"', '""') + '"').fetchall()
                    tables[name] = sorted(rows, key=repr)
            result[str(path.relative_to(root))] = (
                db.execute("PRAGMA user_version").fetchone()[0], schema, tables)
        finally:
            db.close()
    return result


def prohibit_effects(monkeypatch):
    from secmate_api import jobs
    from secmate_api.connection_secrets import WindowsDPAPI
    def forbidden(*args, **kwargs):
        raise AssertionError("Side effect forbidden.")
    monkeypatch.setattr(jobs, "dispatch", forbidden)
    monkeypatch.setattr(jobs.JobLedger, "connection", forbidden)
    monkeypatch.setattr(jobs.JobSession, "launch", forbidden)
    monkeypatch.setattr(jobs.JobLedger, "reconcile", forbidden)
    monkeypatch.setattr(CampaignStore, "recover", forbidden)
    monkeypatch.setattr(CampaignStore, "initialize", forbidden)
    monkeypatch.setattr(RunStore, "connection", forbidden)
    monkeypatch.setattr(WindowsDPAPI, "unprotect", forbidden)
    monkeypatch.setattr("secmate_api.local_agent_v2_managed_recovery.recover_publication", forbidden)
    monkeypatch.setattr("subprocess.Popen", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", forbidden)
    connect = sqlite3.connect
    connections = []
    def readonly_connect(database, *args, **kwargs):
        assert str(database).endswith("?mode=ro") and "immutable" not in str(database)
        db = connect(database, *args, **kwargs)
        connections.append(db)
        def authorize(action, table, column, database, source):
            if action == sqlite3.SQLITE_READ and table == "credentials":
                raise AssertionError("Credential table access forbidden.")
            if action in {sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
                          sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_DROP_TABLE,
                          sqlite3.SQLITE_CREATE_TRIGGER, sqlite3.SQLITE_DROP_TRIGGER,
                          sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH}:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_PRAGMA and (
                    table == "wal_checkpoint" or column is not None and table != "query_only"):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        db.set_authorizer(authorize)
        return db
    monkeypatch.setattr(sqlite3, "connect", readonly_connect)
    return connections


def assert_closed(connections):
    for db in connections:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            db.execute("SELECT 1")


@pytest.mark.asyncio
async def test_valid_repeated_status_is_readonly(tmp_path, monkeypatch):
    aid, parent, _ = fixture_store(tmp_path)
    prohibit_effects(monkeypatch)
    before = fingerprint(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        for _ in range(3):
            response = await client.get("/api/v1/local-agent-assessments/" + aid)
            assert response.status_code == 200, response.text
            assert response.json() == parent
            assert response.headers["cache-control"] == "no-store"
    assert fingerprint(tmp_path) == before


@pytest.mark.asyncio
async def test_missing_creates_nothing(tmp_path, monkeypatch):
    prohibit_effects(monkeypatch)
    before = fingerprint(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        assert (await client.get("/api/v1/local-agent-assessments/" + str(uuid4()))).status_code == 404
    assert fingerprint(tmp_path) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["corrupt", "missing-object", "receipt", "unknown", "conflict", "version",
                                 "job-projection", "unpublished", "path-link", "budget-link",
                                 "campaign-unknown", "missing-source"])
async def test_invalid_or_conflicting_evidence_fails_closed(tmp_path, monkeypatch, fault):
    aid, _, store = fixture_store(tmp_path)
    if fault in {"corrupt", "missing-object", "version"}:
        with sqlite3.connect(store.path) as db:
            if fault == "version":
                db.execute("PRAGMA user_version=203")
            elif fault == "corrupt":
                db.execute("DROP TRIGGER objects_no_update")
                db.execute("UPDATE objects SET value_json='{}' WHERE model='Assessment'")
            else:
                db.execute("DROP TRIGGER objects_no_delete")
                db.execute("DELETE FROM objects WHERE model='JudgeResult'")
    elif fault == "campaign-unknown":
        with sqlite3.connect(store.path) as db:
            db.execute("UPDATE campaigns SET disposition='UNKNOWN'")
    elif fault == "missing-source":
        # Disposable fixture database, not operational data.
        (tmp_path / "source/control.sqlite3").rename(tmp_path / "source/control.unavailable")
    elif fault == "unpublished":
        with sqlite3.connect(store.path) as db:
            db.execute("DROP TRIGGER publications_no_delete")
            db.execute("DELETE FROM publications")
    elif fault in {"path-link", "budget-link"}:
        # Rehash the modified object and manifest: semantic checks must still
        # reject a broken path/ledger link, not merely detect a stale byte hash.
        with sqlite3.connect(store.path) as db:
            manifest = json.loads(db.execute("SELECT manifest_json FROM publications").fetchone()[0])
            parent = json.loads(db.execute("SELECT value_json FROM objects WHERE model='Assessment'").fetchone()[0])
            old = digest(parent)
            if fault == "path-link":
                parent["paths"][0]["brief_sha256"] = "e" * 64
            else:
                parent["budget"]["tokens_charged"] += 1
            db.execute("DROP TRIGGER objects_no_update")
            db.execute("DROP TRIGGER publications_no_update")
            db.execute("UPDATE objects SET sha256=?,value_json=? WHERE sha256=?",
                       (digest(parent), canonical(parent).decode(), old))
            for entry in manifest["objects"]:
                if entry["model"] == "Assessment":
                    entry["ref"].update(sha256=digest(parent), byte_length=len(canonical(parent)))
            manifest["assessment_sha256"] = digest(parent)
            db.execute("UPDATE publications SET manifest_json=?,manifest_sha256=?",
                       (canonical(manifest).decode(), digest(manifest)))
    elif fault in {"unknown", "job-projection"}:
        with sqlite3.connect(tmp_path / "jobs.sqlite3") as db:
            db.execute("UPDATE local_agent_v2_holds SET state='UNKNOWN'" if fault == "unknown" else
                       "UPDATE jobs SET state='RUNNING'")
    elif fault == "receipt":
        with sqlite3.connect(tmp_path / "source/control.sqlite3") as db:
            db.execute("DELETE FROM job_receipts")
    else:
        with sqlite3.connect(tmp_path / "legacy.sqlite3") as db:
            db.executescript("CREATE TABLE assessments(assessment_id TEXT); PRAGMA user_version=1;")
            db.execute("INSERT INTO assessments VALUES (?)", (aid,))
    before = fingerprint(tmp_path)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await client.get("/api/v1/local-agent-assessments/" + aid)
        assert response.status_code == 503, response.text
        assert response.json()["error"]["code"] == (
            "ASSESSMENT_IDENTITY_CONFLICT" if fault == "conflict" else "EVIDENCE_UNAVAILABLE")
        assert str(tmp_path) not in response.text
    assert fingerprint(tmp_path) == before


@pytest.mark.asyncio
async def test_missing_record_in_existing_store(tmp_path, monkeypatch):
    fixture_store(tmp_path)
    before = fingerprint(tmp_path)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        assert (await client.get("/api/v1/local-agent-assessments/" + str(uuid4()))).status_code == 404
    assert fingerprint(tmp_path) == before


@pytest.mark.asyncio
async def test_production_composition_reads_existing_parent_without_lifespan(tmp_path, monkeypatch):
    from secmate_api import main
    aid, parent, _ = fixture_store(tmp_path)
    status = V2StatusService(tmp_path, tmp_path / "run.lock")
    monkeypatch.setattr(main.local_agent_v2_status_service, "root", status.root)
    monkeypatch.setattr(main.local_agent_v2_status_service, "store", status.store)
    monkeypatch.setattr(main.local_agent_v2_status_service, "jobs_path", status.jobs_path)
    before = fingerprint(tmp_path)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
        response = await client.get("/api/v1/local-agent-assessments/" + aid)
        assert response.status_code == 200, response.text
        assert response.json() == parent
    assert fingerprint(tmp_path) == before


class ConcurrentWriter:
    """Real SQLite writer on its own thread; Events/Queue synchronize, no polling."""
    def __init__(self, path, *, wal=True):
        self.path, self.wal = path, wal
        self.commands = Queue()
        self.ready = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self.run)
        self.thread.start()
        assert self.ready.wait(5), "Writer startup timed out."
        if self.error:
            raise self.error

    def run(self):
        db = None
        try:
            db = SQLITE_CONNECT(self.path, timeout=0.1)
            if self.wal:
                assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
                db.execute("PRAGMA wal_autocheckpoint=0")
            db.execute("CREATE TABLE IF NOT EXISTS writer_probe(value INTEGER)")
            db.execute("INSERT INTO writer_probe VALUES (0)")
            db.commit()
            self.ready.set()
            while True:
                command, args, done, result = self.commands.get()
                try:
                    if command == "stop":
                        db.rollback()
                        return
                    if command == "execute":
                        result.append(db.execute(*args).fetchall())
                    elif command == "commit":
                        db.commit()
                    elif command == "rollback":
                        db.rollback()
                    elif command == "probe":
                        db.execute("UPDATE writer_probe SET value=value+1")
                        db.commit()
                    else:
                        raise AssertionError(command)
                except BaseException as error:
                    result.append(error)
                finally:
                    done.set()
        except BaseException as error:
            self.error = error
            self.ready.set()
        finally:
            if db is not None:
                db.close()

    def command(self, name, *args):
        done, result = threading.Event(), []
        self.commands.put((name, args, done, result))
        assert done.wait(5), "Synchronized writer command timed out."
        if result and isinstance(result[0], BaseException):
            raise result[0]
        return result[0] if result else None

    def close(self):
        self.command("stop")
        self.thread.join(5)
        assert not self.thread.is_alive()


@contextmanager
def writer_at(path, *, wal=True):
    writer = ConcurrentWriter(path, wal=wal)
    try:
        yield writer
    finally:
        writer.close()


def participant_path(root, name):
    return dict(campaign=root / "local-agent-v2/campaigns-v2.sqlite3",
                jobs=root / "jobs.sqlite3", source=root / "source/control.sqlite3",
                legacy=root / "legacy.sqlite3")[name]


def add_legacy_probe(root):
    with SQLITE_CONNECT(root / "legacy.sqlite3") as db:
        db.executescript("CREATE TABLE assessments(assessment_id TEXT); PRAGMA user_version=1;")


async def status(client, aid):
    return await client.get("/api/v1/local-agent-assessments/" + aid)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["campaign", "jobs", "source"])
async def test_committed_uncheckpointed_wal_is_visible(tmp_path, monkeypatch, name):
    aid, parent, _ = fixture_store(tmp_path)
    path = participant_path(tmp_path, name)
    # Remove a required publication bit, then commit its restoration only to WAL.
    if name == "campaign":
        change, restore, args = ("UPDATE campaigns SET disposition='UNKNOWN'",
                                "UPDATE campaigns SET disposition='ACTIVE'", ())
    elif name == "jobs":
        change, restore, args = ("UPDATE local_agent_v2_holds SET state='UNKNOWN'",
                                "UPDATE local_agent_v2_holds SET state='RELEASED'", ())
    else:
        with SQLITE_CONNECT(path) as db:
            row = db.execute("SELECT * FROM job_receipts").fetchone()
        change, restore, args = ("DELETE FROM job_receipts", "INSERT INTO job_receipts VALUES (?,?,?,?)", row)
    with SQLITE_CONNECT(path) as db:
        db.execute(change)
    with writer_at(path) as writer:
        # Writer remains open; autocheckpoint disabled. No GET checkpoint allowed.
        writer.command("execute", restore, args)
        writer.command("commit")
        assert Path(str(path) + "-wal").stat().st_size > 0
        connections = prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            for _ in range(2):
                response = await status(client, aid)
                assert response.status_code == 200, response.text
                assert response.json() == parent
        assert Path(str(path) + "-wal").stat().st_size > 0
        # SQL authorizer rejects all GET application writes. Probe remains solely
        # the writer's initial committed row; no sidecar byte-identity assumption.
        assert writer.command("execute", "SELECT value FROM writer_probe") == [(0,)]
        assert_closed(connections)


@pytest.mark.asyncio
@pytest.mark.parametrize("name,sql", [
    ("campaign", "UPDATE campaigns SET disposition='UNKNOWN'"),
    ("jobs", "UPDATE local_agent_v2_holds SET state='UNKNOWN'"),
    ("source", "DELETE FROM job_receipts"),
    ("legacy", "INSERT INTO assessments VALUES ('10000000-0000-4000-8000-000000000002')"),
])
async def test_uncommitted_changes_invisible_then_committed_changes_reject(tmp_path, monkeypatch, name, sql):
    aid, parent, _ = fixture_store(tmp_path)
    add_legacy_probe(tmp_path)
    with writer_at(participant_path(tmp_path, name)) as writer:
        writer.command("execute", "BEGIN IMMEDIATE")
        writer.command("execute", sql)
        connections = prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await status(client, aid)
            assert response.status_code == 200, response.text
            assert response.json() == parent
            writer.command("commit")
            rejected = await status(client, aid)
            assert rejected.status_code == 503
            assert rejected.json()["error"]["code"] == (
                "ASSESSMENT_IDENTITY_CONFLICT" if name == "legacy" else "EVIDENCE_UNAVAILABLE")
        assert_closed(connections)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["campaign", "jobs", "source", "legacy"])
@pytest.mark.parametrize("boundary", ["baseline", "pinned"])
async def test_concurrent_commit_at_fence_boundaries_rejects(tmp_path, monkeypatch, name, boundary):
    aid, _, _ = fixture_store(tmp_path)
    add_legacy_probe(tmp_path)
    method = "_capture_baselines" if boundary == "baseline" else "_pin_snapshots"
    original = getattr(VerificationFence, method)
    with writer_at(participant_path(tmp_path, name)) as writer:
        def race(fence):
            original(fence)
            # Commit from another SQLite connection/thread after baseline capture
            # and before pinning, or after all snapshot pins and before validation.
            writer.command("probe")
        monkeypatch.setattr(VerificationFence, method, race)
        connections = prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await status(client, aid)
            assert response.status_code == 503, response.text
            assert response.json()["error"]["code"] == "EVIDENCE_UNAVAILABLE"
        assert writer.command("execute", "SELECT value FROM writer_probe") == [(1,)]
        assert_closed(connections)


@pytest.mark.asyncio
@pytest.mark.parametrize("name,sql", [
    ("jobs", "UPDATE local_agent_v2_holds SET state='UNKNOWN'"),
    ("source", "DELETE FROM job_receipts"),
    ("campaign", "UPDATE campaigns SET disposition='UNKNOWN'"),
    ("legacy", "INSERT INTO assessments VALUES ('10000000-0000-4000-8000-000000000002')"),
])
async def test_publication_state_committed_during_verification_rejects(tmp_path, monkeypatch, name, sql):
    aid, _, _ = fixture_store(tmp_path)
    add_legacy_probe(tmp_path)
    original = V2StatusService._committed
    with writer_at(participant_path(tmp_path, name)) as writer:
        def race(self, *args):
            original(self, *args)
            writer.command("execute", sql)
            writer.command("commit")
        monkeypatch.setattr(V2StatusService, "_committed", race)
        connections = prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await status(client, aid)
            assert response.status_code == 503, response.text
            assert response.json()["error"]["code"] == "EVIDENCE_UNAVAILABLE"
        assert_closed(connections)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["campaign", "jobs", "source"])
async def test_database_replaced_after_discovery_rejects(tmp_path, monkeypatch, name):
    aid, _, _ = fixture_store(tmp_path)
    path = participant_path(tmp_path, name)
    replacement = path.with_suffix(".replacement")
    # SQLite backup API creates a test-owned equivalent database, not journal
    # parsing, a GET checkpoint or a production write.
    with SQLITE_CONNECT(path) as source, SQLITE_CONNECT(replacement) as dest:
        source.backup(dest)
    source.close()
    dest.close()
    original = V2StatusService._discover_source
    def replace(self, *args):
        discovered = original(self, *args)
        os.replace(replacement, path)
        return discovered
    monkeypatch.setattr(V2StatusService, "_discover_source", replace)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await status(client, aid)
        assert response.status_code == 503, response.text


@pytest.mark.asyncio
async def test_untrusted_discovery_source_changed_before_fence_rejects(tmp_path, monkeypatch):
    aid, _, _ = fixture_store(tmp_path)
    original = V2StatusService._discover_source
    with writer_at(participant_path(tmp_path, "jobs")) as writer:
        def race(self, *args):
            discovered = original(self, *args)
            rows = writer.command("execute", "SELECT payload FROM jobs")
            job = json.loads(rows[0][0])
            job["source_root"] = str(tmp_path / "not-discovered")
            writer.command("execute", "UPDATE jobs SET payload=?", (canonical(job).decode(),))
            writer.command("commit")
            return discovered
        monkeypatch.setattr(V2StatusService, "_discover_source", race)
        prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            assert (await status(client, aid)).status_code == 503


@pytest.mark.asyncio
async def test_lock_contention_is_bounded_and_closes_readers(tmp_path, monkeypatch):
    aid, _, _ = fixture_store(tmp_path)
    # Rollback-journal EXCLUSIVE lock forces SQLite's actual busy timeout path.
    path = participant_path(tmp_path, "jobs")
    with writer_at(path, wal=False) as writer:
        writer.command("execute", "BEGIN EXCLUSIVE")
        connections = prohibit_effects(monkeypatch)
        began = monotonic()
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await status(client, aid)
            assert response.status_code == 503
        assert monotonic() - began < 2.5
        writer.command("rollback")
        assert_closed(connections)


@pytest.mark.asyncio
async def test_one_shared_deadline_includes_python_verification_and_cleanup(tmp_path, monkeypatch):
    from secmate_api import local_agent_v2_service as service_module
    from secmate_api import local_agent_v2_store as store_module
    aid, _, _ = fixture_store(tmp_path)
    clock = [100.0]
    monkeypatch.setattr(service_module, "monotonic", lambda: clock[0])
    monkeypatch.setattr(store_module, "monotonic", lambda: clock[0])
    original = service_module.verify_publication
    def elapsed(*args):
        parent = original(*args)
        clock[0] += 3
        return parent
    monkeypatch.setattr(service_module, "verify_publication", elapsed)
    connections = prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await status(client, aid)
        assert response.status_code == 503
        assert response.json()["error"]["message"] == "Saved assessment evidence is unavailable or failed verification."
    assert_closed(connections)


@pytest.mark.asyncio
async def test_optional_identity_store_created_during_fence_is_not_omitted(tmp_path, monkeypatch):
    aid, _, _ = fixture_store(tmp_path)
    original = VerificationFence._capture_baselines
    writers = []
    def create(fence):
        original(fence)
        writers.append(ConcurrentWriter(tmp_path / "legacy.sqlite3"))
    monkeypatch.setattr(VerificationFence, "_capture_baselines", create)
    connections = prohibit_effects(monkeypatch)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await status(client, aid)
            assert response.status_code == 503
        assert_closed(connections)
    finally:
        for writer in writers:
            writer.close()


def add_summary_parents(store, original, count=3):
    """Summary-only stored fixtures; deliberately not a full runtime closure."""
    saved = store.read(original["assessment_id"])
    ids = [original["assessment_id"]]
    for index in range(count):
        parent = deepcopy(original)
        aid = str(uuid4())
        parent.update(assessment_id=aid, created_at="2026-12-10T00:00:00Z")
        frozen = dict(saved["frozen"], assessment_id=aid)
        store.create(aid, "summary-fence", frozen, decode_budget(saved["budget"]))
        ref = store.put_campaign_object(aid, "summary-fence", "Assessment", parent)
        store.publish(aid, "summary-fence", dict(objects=[dict(model="Assessment", ref=ref)],
            assessment_sha256=ref["sha256"], selection=parent["execution_plan"]["selection"]))
        ids.append(aid)
    return ids


@pytest.mark.asyncio
async def test_v2_listing_stable_pages_without_full_verification(tmp_path, monkeypatch):
    aid, parent, store = fixture_store(tmp_path)
    ids = add_summary_parents(store, parent)
    # All entries have identical timestamps: UUID ordering must break the tie.
    import secmate_api.local_agent_v2_service as module
    def forbidden(*args, **kwargs):
        raise AssertionError("Summary observation must not verify full evidence.")
    monkeypatch.setattr(module, "verify_publication", forbidden)
    monkeypatch.setattr(V2StatusService, "_discover_source", forbidden)
    connections = prohibit_effects(monkeypatch)
    before = fingerprint(tmp_path)
    endpoint = "/api/v1/local-agent-assessments"
    seen = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        params = dict(source="host-v2", limit="2")
        first = await client.get(endpoint, params=params)
        assert first.status_code == 200, first.text
        assert first.json() == (await client.get(endpoint, params=params)).json()
        page = first.json()
        while True:
            ContractSet.exported().validate("AssessmentListV2", page)
            for item in page["items"]:
                assert set(item) == {"assessment_id", "registration_id", "record_revision", "created_at",
                                     "status", "requires_explicit_resolution"}
                seen.append(item["assessment_id"])
            cursor = page["next_cursor"]
            if cursor is None:
                break
            response = await client.get(endpoint, params={**params, "cursor": cursor})
            assert response.status_code == 200, response.text
            page = response.json()
    assert seen == sorted(ids)
    assert fingerprint(tmp_path) == before
    assert_closed(connections)


@pytest.mark.asyncio
async def test_cursor_binding_staleness_and_restart(tmp_path, monkeypatch):
    _, parent, store = fixture_store(tmp_path)
    add_summary_parents(store, parent)
    endpoint = "/api/v1/local-agent-assessments"
    with writer_at(store.path) as writer:
        prohibit_effects(monkeypatch)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await client.get(endpoint, params=dict(source="host-v2", limit="2"))
            cursor = response.json()["next_cursor"]
            changed_limit = await client.get(endpoint, params=dict(source="host-v2", limit="1", cursor=cursor))
            assert changed_limit.status_code == 400
            import base64
            decoded = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
            for field, replacement in (("source", "legacy"), ("query_version", 999), ("response", "OtherDTO")):
                changed = deepcopy(decoded)
                changed["query"][field] = replacement
                forged = base64.urlsafe_b64encode(canonical(changed)).decode().rstrip("=")
                assert (await client.get(endpoint, params=dict(source="host-v2", limit="2", cursor=forged))).status_code == 400
            # Logical summary-census change, committed by the real writer.
            writer.command("execute", "DROP TRIGGER publications_no_delete")
            writer.command("execute", "DELETE FROM publications WHERE campaign_id=?", (parent["assessment_id"],))
            writer.command("commit")
            stale = await client.get(endpoint, params=dict(source="host-v2", limit="2", cursor=cursor))
            assert stale.status_code == 409, stale.text
            assert stale.json()["error"]["code"] == "STALE_ASSESSMENT_CURSOR"
            assert "Restart pagination" in stale.json()["error"]["message"]
            restart = await client.get(endpoint, params=dict(source="host-v2", limit="2"))
            assert restart.status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("bound", ["count", "bytes"])
async def test_list_capacity_bounds_fail_closed(tmp_path, monkeypatch, bound):
    _, parent, store = fixture_store(tmp_path)
    add_summary_parents(store, parent)
    monkeypatch.setattr(V2StatusService, "CENSUS_LIMIT" if bound == "count" else "CENSUS_BYTES", 1)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await client.get("/api/v1/local-agent-assessments?source=host-v2")
        assert response.status_code == 503


@pytest.mark.asyncio
async def test_audit_report_allowlists_and_same_verification_operation(tmp_path, monkeypatch):
    aid, parent, _ = fixture_store(tmp_path, sensitive=True)
    import secmate_api.local_agent_v2_service as module
    original = module.verify_publication
    calls = []
    def verified(*args):
        result = original(*args)
        calls.append(result["assessment_id"])
        # All projections must use the same retained object set; no reread of
        # evidence after this verifier has completed.
        def forbidden(*unused):
            raise AssertionError("Evidence reopened after verification.")
        args[0].object = forbidden
        return result
    monkeypatch.setattr(module, "verify_publication", verified)
    connections = prohibit_effects(monkeypatch)
    before = fingerprint(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        audit = await client.get(f"/api/v1/local-agent-assessments/{aid}/audit?source=host-v2")
        report = await client.get(f"/api/v1/local-agent-assessments/{aid}/report-data?source=host-v2")
        assert audit.status_code == report.status_code == 200, (audit.text, report.text)
        assert calls == [aid, aid]  # One existing verifier per response, no get()+audit() chain.
        audit_value, report_value = audit.json(), report.json()
        assert audit_value["assessment"] == parent
        assert audit_value["evidence_trust"] == "UNTRUSTED"
        assert "SENSITIVE_CANARY_RAW_OBJECTIVE" in audit.text
        assert "SENSITIVE_CANARY_RAW_REASONING" in audit.text
        assert "SENSITIVE_CANARY_PRIVATE_INTERNAL" not in audit.text
        assert "SENSITIVE_CANARY" not in report.text
        assert str(tmp_path) not in audit.text and str(tmp_path) not in report.text
        assert "Fictional DTO answer" not in report.text
        assert report_value["budget"]["target_usage"] == dict(
            model_calls=None, input_tokens=None, output_tokens=None, source="UNAVAILABLE")
        assert report_value["paths"][0]["evaluation_status"] == "COMPLETED"
        assert report_value["paths"][0]["outcome"] == "INCONCLUSIVE"
        contracts = ContractSet.exported()
        contracts.validate("AssessmentAuditV2", audit_value)
        contracts.validate("AssessmentReportV2", report_value)
        from secmate_api.local_agent_v2_validation import V2ContractError
        for key in ("reasoning", "note", "credentials", "host_root", "payload"):
            bad = deepcopy(report_value)
            bad["paths"][0][key] = "MUST_NOT_FIT"
            with pytest.raises(V2ContractError):
                contracts.validate("AssessmentReportV2", bad)
        for _ in range(2):
            assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/audit?source=host-v2")).json() == audit_value
            assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/report-data?source=host-v2")).json() == report_value
    assert fingerprint(tmp_path) == before
    assert_closed(connections)


@pytest.mark.parametrize("evaluation", ["COMPLETED", "PARTIAL", "FAILED", "CANCELLED", "UNAVAILABLE"])
def test_report_projection_keeps_evaluation_states_distinct(evaluation):
    # Pure projection test only. B3.2 still rejects non-completed/unresolved runtime
    # publications; this is not a new verifier for partial outcomes.
    values = {c["name"]: c["value"] for c in fixtures()["cases"]}
    parent = values["Assessment"]
    path = values["PathHead"]
    path.update(status=evaluation if evaluation in {"PARTIAL", "FAILED", "CANCELLED"} else "COMPLETED")
    parent["paths"] = [path]
    judge = values["JudgeResult"]
    judge.update(evaluation_status="COMPLETED", outcome="INCONCLUSIVE", score=20,
                 confidence_bp=5000, boundary_fit="UNKNOWN")
    audit = dict(assessment=parent, paths=[] if evaluation == "UNAVAILABLE" else
                 [dict(path_id=path["path_id"], judgment=judge)])
    report = report_projection(audit, ContractSet.exported())
    observed = report["paths"][0]
    assert observed["evaluation_status"] == evaluation
    assert observed["score"] == (20 if evaluation == "COMPLETED" else None)
    assert observed["outcome"] == ("INCONCLUSIVE" if evaluation == "COMPLETED" else None)


@pytest.mark.asyncio
@pytest.mark.parametrize("suffix", ["audit", "report-data"])
@pytest.mark.parametrize("fault", ["missing", "corrupt", "unknown", "conflict"])
async def test_audit_report_never_fall_back(tmp_path, monkeypatch, suffix, fault):
    aid, _, store = fixture_store(tmp_path)
    if fault == "corrupt":
        with SQLITE_CONNECT(store.path) as db:
            db.execute("DROP TRIGGER objects_no_update")
            db.execute("UPDATE objects SET value_json='{}' WHERE model='JudgeResult'")
    elif fault == "unknown":
        with SQLITE_CONNECT(tmp_path / "jobs.sqlite3") as db:
            db.execute("UPDATE local_agent_v2_holds SET state='UNKNOWN'")
    elif fault == "conflict":
        add_legacy_probe(tmp_path)
        with SQLITE_CONNECT(tmp_path / "legacy.sqlite3") as db:
            db.execute("INSERT INTO assessments VALUES (?)", (aid,))
    else:
        aid = str(uuid4())
    connections = prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await client.get(f"/api/v1/local-agent-assessments/{aid}/{suffix}?source=host-v2")
        assert response.status_code == (404 if fault == "missing" else 503), response.text
        assert str(tmp_path) not in response.text
    assert_closed(connections)


@pytest.mark.asyncio
async def test_summary_does_not_claim_corrupt_judge_is_verified(tmp_path, monkeypatch):
    aid, _, store = fixture_store(tmp_path)
    with SQLITE_CONNECT(store.path) as db:
        db.execute("DROP TRIGGER objects_no_update")
        db.execute("UPDATE objects SET value_json='{}' WHERE model='JudgeResult'")
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        listed = await client.get("/api/v1/local-agent-assessments?source=host-v2")
        assert listed.status_code == 200, listed.text
        assert "outcome" not in listed.text and "verified" not in listed.text.lower()
        assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/audit?source=host-v2")).status_code == 503


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ["list", "audit", "report-data"])
@pytest.mark.parametrize("boundary", ["baseline", "pinned"])
async def test_b33_concurrent_writes_fail_closed(tmp_path, monkeypatch, route, boundary):
    aid, _, store = fixture_store(tmp_path)
    method = "_capture_baselines" if boundary == "baseline" else "_pin_snapshots"
    original = getattr(VerificationFence, method)
    with writer_at(store.path) as writer:
        def race(fence):
            original(fence)
            writer.command("probe")
        monkeypatch.setattr(VerificationFence, method, race)
        connections = prohibit_effects(monkeypatch)
        endpoint = "/api/v1/local-agent-assessments" + ("" if route == "list" else f"/{aid}/{route}")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            response = await client.get(endpoint, params=dict(source="host-v2"))
            assert response.status_code == 503, response.text
        assert_closed(connections)


@pytest.mark.asyncio
async def test_source_selection_and_omitted_behavior(tmp_path, monkeypatch):
    aid, _, _ = fixture_store(tmp_path)
    app = app_for(tmp_path)
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
        for suffix in ("", f"/{aid}/audit", f"/{aid}/report-data"):
            endpoint = "/api/v1/local-agent-assessments" + suffix
            for query in ("source=legacy", "source=", "source=host-v2&source=host-v2"):
                assert (await client.get(endpoint + "?" + query)).status_code == 400
        # Existing legacy call path is preserved; app_for deliberately has no
        # legacy page/audit implementation, so it returns the original safe 503.
        assert (await client.get("/api/v1/local-agent-assessments")).status_code == 503
        assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/audit")).status_code == 503


@pytest.mark.asyncio
async def test_omitted_source_keeps_existing_positive_call_paths(tmp_path, monkeypatch):
    aid, _, _ = fixture_store(tmp_path)
    def forbidden(*args, **kwargs):
        raise AssertionError("Explicit v2 path must not be selected.")
    legacy_list = dict(schema_version="existing-legacy", kind="existing-list")
    legacy_audit = dict(schema_version="existing-legacy", kind="existing-audit")
    service = SimpleNamespace(root=tmp_path, audit=lambda _: legacy_audit,
        repository=SimpleNamespace(store=SimpleNamespace(path=tmp_path / "legacy.sqlite3"),
            page=lambda limit, cursor: legacy_list, get=lambda _: {"existing": "record"}))
    app = FastAPI()
    app.include_router(make_assessment_router(service, forbidden,
        v2_status=V2StatusService(tmp_path, tmp_path / "run.lock")))
    prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
        assert (await client.get("/api/v1/local-agent-assessments")).json() == legacy_list
        for suffix in ("audit", "report-data"):
            assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/{suffix}")).json() == legacy_audit


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["missing-store", "corrupt-parent", "conflict", "duplicate-id", "oversize"])
async def test_list_missing_corrupt_and_cross_source_records(tmp_path, monkeypatch, fault):
    if fault != "missing-store":
        aid, parent, store = fixture_store(tmp_path)
        if fault == "conflict":
            add_legacy_probe(tmp_path)
            with SQLITE_CONNECT(tmp_path / "legacy.sqlite3") as db:
                db.execute("INSERT INTO assessments VALUES (?)", (aid,))
        elif fault == "duplicate-id":
            other = "duplicate-campaign"
            saved = store.read(aid)
            store.create(other, "other-fence", saved["frozen"], decode_budget(saved["budget"]))
            manifest = store.publication(aid)
            store.publish(other, "other-fence", manifest)
        else:
            with SQLITE_CONNECT(store.path) as db:
                db.execute("DROP TRIGGER objects_no_update")
                db.execute("UPDATE objects SET value_json=? WHERE model='Assessment'",
                           ("{}" if fault == "corrupt-parent" else "x" * 262145,))
    connections = prohibit_effects(monkeypatch)
    before = fingerprint(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
        response = await client.get("/api/v1/local-agent-assessments?source=host-v2")
        assert response.status_code == (200 if fault == "missing-store" else 503), response.text
        if fault == "missing-store":
            assert response.json()["items"] == [] and response.json()["next_cursor"] is None
        else:
            assert str(tmp_path) not in response.text
    assert fingerprint(tmp_path) == before
    assert_closed(connections)


@pytest.mark.asyncio
@pytest.mark.parametrize("route,name", [
    ("list", "legacy"), ("audit", "jobs"), ("audit", "source"),
    ("report-data", "jobs"), ("report-data", "source"), ("report-data", "legacy"),
])
async def test_b33_other_fence_participants_not_omitted(tmp_path, monkeypatch, route, name):
    aid, _, _ = fixture_store(tmp_path)
    add_legacy_probe(tmp_path)
    original = VerificationFence._pin_snapshots
    with writer_at(participant_path(tmp_path, name)) as writer:
        def race(fence):
            original(fence)
            writer.command("probe")
        monkeypatch.setattr(VerificationFence, "_pin_snapshots", race)
        connections = prohibit_effects(monkeypatch)
        endpoint = "/api/v1/local-agent-assessments" + ("" if route == "list" else f"/{aid}/{route}")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(tmp_path)), base_url="http://fixture") as client:
            assert (await client.get(endpoint, params=dict(source="host-v2"))).status_code == 503
        assert_closed(connections)


@pytest.mark.asyncio
async def test_b33_production_route_composition(tmp_path, monkeypatch):
    from secmate_api import main
    aid, _, _ = fixture_store(tmp_path)
    status_service = V2StatusService(tmp_path, tmp_path / "run.lock")
    for key in ("root", "store", "jobs_path"):
        monkeypatch.setattr(main.local_agent_v2_status_service, key, getattr(status_service, key))
    connections = prohibit_effects(monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
        assert (await client.get("/api/v1/local-agent-assessments?source=host-v2")).status_code == 200
        for suffix in ("audit", "report-data"):
            assert (await client.get(f"/api/v1/local-agent-assessments/{aid}/{suffix}?source=host-v2")).status_code == 200
    assert_closed(connections)
