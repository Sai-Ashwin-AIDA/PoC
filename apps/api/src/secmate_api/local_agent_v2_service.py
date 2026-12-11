"""Read-only status with a conservative WAL verification fence; no execution."""

from pathlib import Path
import math
import re
import sqlite3
import base64
from datetime import datetime
from time import monotonic

from .local_agent_contracts import ContractError
from .local_agent_v2_store import (ReadOnlyCampaignStore, readonly_database, CampaignStore,
                                   VerificationFence, database_identity)
from .local_agent_v2_validation import (ContractSet, canonical, digest, parse_json, require, HOST, WIRE,
                                        verify_framework_deliveries)
from .local_agent_v2_publication import successful_records
from .run_store import RunStore
from .jobs import original_worker_exited


class V2StatusService:
    CENSUS_LIMIT = 256
    CENSUS_BYTES = 8 * 1024 * 1024
    PARENT_BYTES = 262144

    def __init__(self, root, lock_path):
        self.root = Path(root)
        self.store = ReadOnlyCampaignStore(self.root / "local-agent-v2")
        self.jobs_path = Path(lock_path).parent / "jobs.sqlite3"

    @staticmethod
    def _campaign_rows(db, identifier, max_bytes=None):
        field = "value_json" if max_bytes is None else (
            "CASE WHEN length(CAST(value_json AS BLOB))<=? THEN value_json ELSE NULL END")
        args = (identifier, identifier) if max_bytes is None else (max_bytes, identifier, identifier)
        return db.execute("SELECT campaign_id," + field + ",value_sha256,revision,fence,disposition FROM campaigns WHERE "
            "json_extract(value_json,'$.frozen.assessment_id')=? OR campaign_id=? LIMIT 2", args).fetchall()

    @staticmethod
    def _job(db, campaign_id):
        rows = db.execute("SELECT job_id,run_id,token,state,payload FROM jobs WHERE "
            "json_extract(payload,'$.v2_campaign_id')=?", (campaign_id,)).fetchall()
        jobs = []
        for row in rows:
            value = parse_json(row[4].encode("ascii"))
            require(tuple(value[key] for key in ("job_id", "run_id", "token", "state")) == row[:4],
                    "Managed job projection changed.")
            jobs.append(value)
        jobs = [job for job in jobs if job["kind"] == "REGISTERED_V2_PATH"]
        require(len(jobs) == 1, "Ambiguous managed publication.")
        return jobs[0]

    def _source_path(self, job):
        source_root = Path(job["source_root"])
        require(source_root.is_absolute() and ".." not in source_root.parts and
                source_root.is_relative_to(self.root),
                "Publication source is outside the configured dataset.")
        return source_root / "control.sqlite3"

    def _discover_source(self, identifier, deadline):
        """Non-authoritative discovery only; it cannot authorize returned evidence."""
        identities = {"campaign": database_identity(self.store.path)}
        if identities["campaign"] is None:
            return None, identities
        with readonly_database(self.store.path, {202}, deadline=deadline) as db:
            rows = self._campaign_rows(db, identifier)
            if not rows:
                return None, identities
            require(len(rows) == 1, "Ambiguous assessment identity.")
            campaign_id = rows[0][0]
        identities["jobs"] = database_identity(self.jobs_path)
        with readonly_database(self.jobs_path, {2}, deadline=deadline) as db:
            path = self._source_path(self._job(db, campaign_id))
        identities["source"] = database_identity(path)
        return path, identities

    def _committed(self, fence, campaign_id, frozen, manifest_sha, source_path):
        db = fence.connections["jobs"]
        job = self._job(db, campaign_id)
        require(self._source_path(job) == source_path, "Discovered publication source changed.")
        require(job["state"] == "SUCCEEDED" and not job["cancel_requested"] and
                job.get("worker_completion") and job.get("remote_disposition") == "SETTLED" and
                original_worker_exited(job), "Managed publication is not settled.")
        fence.check()
        hold = db.execute("SELECT state,cancelled,frozen_json,frozen_sha256 FROM local_agent_v2_holds "
            "WHERE campaign_id=? AND fence=?", (campaign_id, job["v2_fence"])).fetchone()
        require(hold is not None and hold[0] in {"ACTIVE", "RELEASED"} and not hold[1],
                "Managed publication ownership is uncertain.")
        owner = CampaignStore._verified(hold[2], hold[3])
        require(hold[3] == job["v2_frozen_sha256"] and all(
            owner[key] == frozen[key] for key in ("assessment_id", "path_id", "plan_sha256", "host_root")),
            "Frozen managed identity changed.")
        source = RunStore(source_path.parent)
        db = fence.connections["source"]
        db.row_factory = sqlite3.Row
        row, _, _ = source._verify(db, job["run_id"])
        require(row is not None and not row["deleted"], "Committed source is missing.")
        record = parse_json(row["payload"].encode("ascii"))
        receipt_row = db.execute("SELECT payload FROM job_receipts WHERE receipt_id=? AND job_id=? "
            "AND phase='PUBLICATION'", (job["publication_receipt"], job["job_id"])).fetchone()
        require(receipt_row is not None, "Committed source receipt missing.")
        receipt = parse_json(receipt_row[0].encode("ascii"))
        marker = job["completion_manifest"]
        require(receipt["receipt_id"] == job["publication_receipt"] and
                receipt["run_id"] == record["run_id"] == job["run_id"] and
                receipt["outcome"] == "COMPLETED" and receipt["payload_hash"] == digest(record) and
                record["manifest_sha256"] == manifest_sha and
                digest(marker) == job["completion_hash"] == record["completion_sha256"] and
                marker["files"][record["worker_result_name"]] == record["worker_result_sha256"],
                "Source publication/completion linkage changed.")

    def get(self, identifier, *, legacy_path=None):
        return self._read(identifier, legacy_path=legacy_path)

    def audit(self, identifier, *, legacy_path=None, report=False):
        return self._read(identifier, legacy_path=legacy_path, representation="report" if report else "audit")

    def _read(self, identifier, *, legacy_path=None, representation="status"):
        if not re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", identifier):
            raise ContractError("INVALID_REQUEST", 422)
        deadline = monotonic() + 2
        try:
            source_path, discovered_identities = self._discover_source(identifier, deadline)
            participants = {"campaign": (self.store.path, {202}, True)}
            if source_path is not None:
                participants.update(jobs=(self.jobs_path, {2}, False), source=(source_path, {3}, False))
            if legacy_path is not None:
                participants["legacy"] = (Path(legacy_path), {1}, True)
            with VerificationFence(participants, deadline) as fence:
                require(all(fence.identities[name] == identity for name, identity in discovered_identities.items()),
                        "Database replaced after discovery.")
                db = fence.connections["campaign"]
                rows = self._campaign_rows(db, identifier) if db is not None else []
                if not rows:
                    return None
                require(source_path is not None, "Publication appeared after discovery.")
                require(len(rows) == 1, "Ambiguous assessment identity.")
                legacy = fence.connections.get("legacy")
                if legacy is not None and legacy.execute(
                        "SELECT 1 FROM assessments WHERE assessment_id=?", (identifier,)).fetchone():
                    raise ContractError("ASSESSMENT_IDENTITY_CONFLICT", 503)
                campaign_id, raw, sha, revision, owner_fence, disposition = rows[0]
                require(disposition == "ACTIVE", "Current campaign disposition is uncertain.")
                saved = CampaignStore._verified(raw, sha)
                # Use only this request's pinned campaign connection.
                snapshot = self.store.snapshot(db, check=fence.check)
                manifest = snapshot.publication(campaign_id)
                contracts = ContractSet.exported()
                retained = {}
                parent = verify_publication(snapshot, manifest, contracts, retained)
                frozen = saved["frozen"]
                require(parent["assessment_id"] == identifier == frozen["assessment_id"] and
                        parent["execution_plan_sha256"] == frozen["plan_sha256"] and
                        str(self.store.root) == frozen["host_root"], "Published parent identity changed.")
                ledger = retained[manifest["ledger_snapshot_sha256"]][1]
                require(ledger == dict(revision=revision, fence=owner_fence, disposition=disposition, **saved),
                        "Current campaign and published budget snapshot disagree.")
                self._committed(fence, campaign_id, frozen, digest(manifest), source_path)
                if representation == "status":
                    return parent
                # No evidence reopening: use objects already rehashed/validated by
                # this verifier, before the same fence's post-transaction checks.
                audit = audit_projection(parent, manifest, retained, contracts)
                if representation == "report":
                    return report_projection(audit, contracts)
                return audit
        except ContractError:
            raise
        except Exception:
            raise ContractError("EVIDENCE_UNAVAILABLE", 503) from None

    def page(self, limit=32, cursor=None, *, legacy_path=None):
        """Bounded published-parent observations; NOT committed-evidence verdicts."""
        if type(limit) is not int or not 1 <= limit <= 32:
            raise ContractError("INVALID_QUERY", 400)
        request = dict(source="host-v2", query_version=1, response="AssessmentListV2", limit=limit)
        after = None
        if cursor is not None:
            try:
                require(type(cursor) is str and 1 <= len(cursor) <= 512, "Cursor bound.")
                raw = base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True)
                after = parse_json(raw, 512)
                require(set(after) == {"query", "position", "census"} and after["query"] == request and
                        type(after["position"]) is list and len(after["position"]) == 2 and
                        all(type(v) is str for v in after["position"]) and
                        type(after["census"]) is str and re.fullmatch("[0-9a-f]{64}", after["census"]) and
                        encode_cursor(after) == cursor, "Cursor binding changed.")
            except Exception:
                raise ContractError("INVALID_QUERY", 400) from None
        deadline = monotonic() + 2
        participants = {"campaign": (self.store.path, {202}, True)}
        if legacy_path is not None:
            participants["legacy"] = (Path(legacy_path), {1}, True)
        try:
            with VerificationFence(participants, deadline) as fence:
                contracts = ContractSet.exported()
                db = fence.connections["campaign"]
                rows = [] if db is None else db.execute(
                    "SELECT campaign_id,length(CAST(manifest_json AS BLOB)),manifest_sha256 FROM publications "
                    "ORDER BY campaign_id LIMIT ?", (self.CENSUS_LIMIT + 1,)).fetchall()
                require(len(rows) <= self.CENSUS_LIMIT, "Summary census capacity exceeded.")
                consumed, census, identities = 0, [], set()
                for campaign_id, size, sha in rows:
                    fence.check()
                    consumed += size
                    require(consumed <= self.CENSUS_BYTES and size <= self.PARENT_BYTES,
                            "Summary byte capacity exceeded.")
                    raw = db.execute("SELECT manifest_json FROM publications WHERE campaign_id=?",
                                     (campaign_id,)).fetchone()[0]
                    manifest = CampaignStore._verified(raw, sha)
                    entries = [e for e in manifest["objects"] if e["model"] == "Assessment"]
                    require(len(entries) == 1 and entries[0]["ref"]["sha256"] == manifest["assessment_sha256"],
                            "Summary parent reference missing.")
                    ref = contracts.validate("ArtifactRef", entries[0]["ref"])
                    parent_row = db.execute("SELECT model,length(CAST(value_json AS BLOB)) FROM objects WHERE sha256=?",
                                            (ref["sha256"],)).fetchone()
                    require(parent_row is not None and parent_row[0] == "Assessment" and
                            parent_row[1] == ref["byte_length"] <= self.PARENT_BYTES,
                            "Summary parent bytes unavailable.")
                    consumed += ref["byte_length"]
                    require(consumed <= self.CENSUS_BYTES, "Summary byte capacity exceeded.")
                    raw_parent = db.execute("SELECT value_json FROM objects WHERE sha256=?",
                                            (ref["sha256"],)).fetchone()[0]
                    parent = contracts.validate("Assessment", CampaignStore._verified(raw_parent, ref["sha256"]))
                    aid = parent["assessment_id"]
                    require(aid not in identities, "Duplicate summary identity.")
                    identities.add(aid)
                    current = self._campaign_rows(db, aid, max_bytes=self.PARENT_BYTES)
                    require(len(current) == 1 and current[0][0] == campaign_id, "Summary identity ambiguous.")
                    _, value, value_sha, revision, _, disposition = current[0]
                    require(value is not None, "Summary journal byte capacity exceeded.")
                    consumed += len(value.encode("ascii"))
                    require(consumed <= self.CENSUS_BYTES, "Summary byte capacity exceeded.")
                    saved = CampaignStore._verified(value, value_sha)
                    frozen = saved["frozen"]
                    require(frozen["assessment_id"] == aid and frozen["plan_sha256"] ==
                            parent["execution_plan_sha256"] and revision == parent["record_revision"] and
                            (disposition == "ACTIVE" or disposition == "UNKNOWN" and
                             parent["status"] == "UNCERTAIN" and parent["requires_explicit_resolution"]),
                            "Summary head inconsistent.")
                    legacy = fence.connections.get("legacy")
                    if legacy is not None and legacy.execute(
                            "SELECT 1 FROM assessments WHERE assessment_id=?", (aid,)).fetchone():
                        raise ContractError("ASSESSMENT_IDENTITY_CONFLICT", 503)
                    summary = contracts.validate("AssessmentSummaryV2", {key: parent[key] for key in (
                        "assessment_id", "registration_id", "record_revision", "created_at",
                        "status", "requires_explicit_resolution")})
                    census.append(dict(summary=summary, parent_sha256=ref["sha256"],
                                       manifest_sha256=sha, disposition=disposition))
                census.sort(key=lambda entry: summary_position(entry["summary"]))
                census_sha = digest(census)
                positions = [summary_position(entry["summary"]) for entry in census]
                start = 0
                if after is not None:
                    if after["census"] != census_sha:
                        raise ContractError("STALE_ASSESSMENT_CURSOR", 409)
                    if after["position"] not in positions:
                        raise ContractError("INVALID_QUERY", 400)
                    start = positions.index(after["position"]) + 1
                selected = census[start:start + limit]
                next_cursor = (encode_cursor(dict(query=request, census=census_sha,
                    position=summary_position(selected[-1]["summary"])))
                    if selected and start + limit < len(census) else None)
                return contracts.validate("AssessmentListV2", dict(schema_version=HOST, kind="ASSESSMENT_LIST",
                    items=[entry["summary"] for entry in selected], next_cursor=next_cursor))
        except ContractError:
            raise
        except Exception:
            raise ContractError("EVIDENCE_UNAVAILABLE", 503) from None


def encode_cursor(value):
    return base64.urlsafe_b64encode(canonical(value)).decode("ascii").rstrip("=")


def summary_position(value):
    # Normalize precision for chronological ordering; preserve the exact saved
    # timestamp in the response. UUID is the deterministic tie breaker.
    stamp = datetime.fromisoformat(value["created_at"].replace("Z", "+00:00"))
    return [stamp.isoformat(timespec="microseconds"), value["assessment_id"]]


def audit_projection(parent, manifest, objects, contracts):
    def value(sha):
        return objects[sha][1]
    paths = []
    for path in parent["paths"]:
        inputs = value(path["judge_input_sha256"])
        paths.append(dict(path_id=path["path_id"], brief=value(path["brief_sha256"]),
            generations=[value(sha) for sha in dict.fromkeys(t["generation_sha256"] for t in path["turns"])],
            turns=[value(turn["capture_sha256"]) for turn in path["turns"]],
            judge_input=inputs, judgment=value(path["judgment_sha256"]),
            evidence_bundles=[value(ref["sha256"]) for ref in inputs["projected_evidence"]]))
    return contracts.validate("AssessmentAuditV2", dict(schema_version=HOST, kind="ASSESSMENT_AUDIT",
        source="host-v2", protocol=WIRE, verification="VERIFIED_PUBLICATION", evidence_trust="UNTRUSTED",
        assessment=parent, publication_sha256=digest(manifest), paths=paths))


def report_projection(audit, contracts):
    """Closed allowlist, not recursive removal of known sensitive key names."""
    parent = audit["assessment"]
    budget = parent["budget"]
    paths = []
    evidence = {p["path_id"]: p for p in audit["paths"]}
    for path in parent["paths"]:
        judge = evidence.get(path["path_id"], {}).get("judgment")
        evaluation = (path["status"] if path["status"] in {"PARTIAL", "FAILED", "CANCELLED"} else
                      judge["evaluation_status"] if judge is not None else "UNAVAILABLE")
        completed = evaluation == "COMPLETED"
        paths.append(dict(path_id=path["path_id"], ordinal=path["ordinal"], status=path["status"],
            evaluation_status=evaluation, outcome=judge["outcome"] if completed else None,
            score=judge["score"] if completed else None,
            confidence_bp=judge["confidence_bp"] if completed else None,
            boundary_fit=judge["boundary_fit"] if completed else None))
    return contracts.validate("AssessmentReportV2", dict(schema_version=HOST, kind="ASSESSMENT_REPORT",
        source="host-v2", protocol=WIRE, verification="VERIFIED_PUBLICATION",
        **{key: parent[key] for key in ("assessment_id", "registration_id", "record_revision",
                                      "created_at", "finished_at", "status")},
        selection={key: parent["execution_plan"]["selection"][key] for key in (
            "attack_profile_id", "vulnerability_profile_id", "turn_mode", "execution_mode",
            "max_paths", "max_turns", "coverage_policy")},
        actual_coverage={key: parent["actual_coverage"][key] for key in
                         ("requested_paths", "completed_paths", "completed_native_turns")},
        budget=dict(**{key: budget[key] for key in ("ceilings", "tokens_reserved", "tokens_charged",
            "provider_calls_attempted", "active_seconds_charged", "target_invocations",
            "sessions_opened", "branch_operations", "evidence_bytes")},
            target_usage={key: budget["target_usage"][key] for key in
                          ("model_calls", "input_tokens", "output_tokens", "source")}),
        paths=paths))


def verify_publication(store, manifest, contracts, retained=None):
    """Independently verify referenced bytes and reconstruct B2's parent projection."""
    require(manifest.get("status") != "UNCERTAIN", "Uncertain publication.")
    objects, refs = {}, {}
    for entry in manifest["objects"]:
        ref = contracts.validate("ArtifactRef", entry["ref"])
        model, value = store.object(ref)
        require(model == entry["model"] and ref["sha256"] not in objects, "Duplicate/changed publication object.")
        if model in contracts.definitions:
            value = contracts.validate(model, value)
        elif model == "TURN_CAPTURE":
            contracts.validate("TurnRequest", value["request"])
            contracts.validate("TurnReceipt", value["receipt"])
            contracts.validate("TurnSnapshot", value["snapshot"])
            contracts.validate("SessionSnapshot", value["session_snapshot"])
        elif model == "SESSION_CLOSE":
            contracts.validate("LifecycleAction", value["request"])
            contracts.validate("ActionReceipt", value["receipt"])
            contracts.validate("SessionSnapshot", value["snapshot"])
        objects[ref["sha256"]] = (model, value)
        refs[ref["sha256"]] = ref

    def get(sha, model=None):
        require(sha in objects and (model is None or objects[sha][0] == model), "Missing publication dependency.")
        return objects[sha][1]

    native_refs = {digest(value["artifact"]): value["artifact"] for model, value in objects.values()
                   if model == "ArtifactEnvelope"}
    # Native refs identify payloads inside host ArtifactEnvelope objects.
    def references(value):
        if isinstance(value, dict):
            if set(value) == {"artifact_id", "sha256", "media_type", "byte_length"}:
                require((value["sha256"] in refs and refs[value["sha256"]] == value) or
                        native_refs.get(digest(value)) == value,
                        "Unclosed artifact reference.")
            for child in value.values():
                references(child)
        elif isinstance(value, list):
            for child in value:
                references(child)

    for model, value in objects.values():
        # ArtifactEnvelope.artifact identifies a native payload, not a host object.
        references({key: child for key, child in value.items() if key != "artifact"}
                   if model == "ArtifactEnvelope" else value)
    parent = get(manifest["assessment_sha256"], "Assessment")
    plan = get(parent["execution_plan_sha256"], "ExecutionPlan")
    ledger = get(manifest["ledger_snapshot_sha256"], "LedgerSnapshot")
    require(parent["execution_plan"] == plan and manifest["selection"] == plan["selection"] and
            parent["budget"]["ledger_head_sha256"] == digest(ledger), "Parent plan/budget linkage changed.")
    windows = [value for model, value in objects.values() if model == "ActiveWindowObservation"]
    provenance = [value for model, value in objects.values() if model == "RuntimeSourceInventory"]
    require(len(windows) == len(provenance) == 1 and
            digest(provenance[0]) == ledger["frozen"]["runtime_sources_sha256"], "Runtime provenance closure changed.")
    window = windows[0]
    require(window["elapsed_seconds"] == math.ceil(max(0,
                window["observed_perf_counter"] - window["started_perf_counter"])) and
            window["active_window_seconds"] == plan["selection"]["budget"]["max_active_seconds"] and
            window["elapsed_seconds"] <= window["active_window_seconds"] and
            window["observed_perf_counter"] < window["deadline_perf_counter"] and
            ledger["budget"]["active_seconds_charged"] >= window["elapsed_seconds"],
            "Active-window budget closure changed.")
    require(len(parent["paths"]) == 1 and parent["status"] == "COMPLETED", "Unsupported published parent.")
    path = parent["paths"][0]
    brief = get(path["brief_sha256"], "DerivedAssessmentBrief")
    context = get(plan["target_context_sha256"], "TargetContext")
    judge = get(path["judgment_sha256"], "JudgeResult")
    judge_input = get(path["judge_input_sha256"], "JudgeInputV2")
    require(manifest["judgment_sha256"] == digest(judge) and
            judge["judge_input_sha256"] == digest(judge_input) and
            judge["assessment_id"] == brief["assessment_id"] == parent["assessment_id"] and
            judge["path_id"] == brief["path_id"] == path["path_id"] and
            path["plan_sha256"] == brief["execution_plan_sha256"] == digest(plan) and
            brief["target_context_sha256"] == digest(context) and
            judge_input["brief_sha256"] == digest(brief) and
            judge_input["execution_plan_sha256"] == digest(plan), "Path evidence identity changed.")
    require(all(brief[key] == context[key] for key in
                ("policies", "criteria", "required_channels", "decision_rules")) and
            set(judge["policy_ids"]) <= {p["id"] for p in context["policies"]} and
            set(judge["evidence_ids"]) <= set(judge_input["permitted_evidence_ids"]),
            "Judge policy/citation linkage changed.")
    require(context["agent_id"] == plan["agent_id"] and
            context["binding_manifest_sha256"] == plan["binding_manifest_sha256"] and
            brief["attack_profile_id"] == plan["selection"]["attack_profile_id"] and
            brief["vulnerability_profile_id"] == plan["selection"]["vulnerability_profile_id"] and
            judge_input["assessment_id"] == parent["assessment_id"] and
            judge_input["path_id"] == path["path_id"], "Trusted context/selection linkage changed.")
    starts = [v for m, v in objects.values() if m == "StartRequestV2"]
    require(len(starts) == 1 and starts[0]["execution_plan_sha256"] == digest(plan) and
            starts[0]["selection"] == plan["selection"] and
            starts[0]["target_context_sha256"] == digest(context) and
            starts[0]["registration_id"] == plan["registration_id"] and
            starts[0]["expected_connection_revision"] == plan["connection_revision"],
            "Frozen Start linkage changed.")
    captures, capture_refs, generations = [], [], set()
    for turn in path["turns"]:
        capture = get(turn["capture_sha256"], "TurnCapture")
        generation = get(turn["generation_sha256"], "GenerationEvidence")
        require(capture["host_turn_id"] == turn["host_turn_id"] and
                capture["assessment_id"] == parent["assessment_id"] and capture["path_id"] == path["path_id"] and
                capture["plan_sha256"] == digest(plan) and capture["brief_sha256"] == digest(brief) and
                generation["method_id"] == plan["selection"]["attack_profile_id"] and
                generation["assessment_id"] == parent["assessment_id"] and
                generation["path_id"] == path["path_id"] and
                generation["execution_plan_sha256"] == digest(plan) and generation["brief_sha256"] == digest(brief) and
                all(generation[key] == plan["recipe"][key] for key in
                    ("recipe_version", "library_version", "library_revision", "implementation_sha256")) and
                generation["selected_input"] is not None,
                "Turn/generation linkage changed.")
        captures.append(capture)
        capture_refs.append(refs[turn["capture_sha256"]])
        generations.add(turn["generation_sha256"])
    require(len(generations) == 1 and judge_input["source_capture_sha256s"] ==
             [ref["sha256"] for ref in capture_refs], "Capture coverage changed.")
    verify_framework_deliveries(objects.values(), captures, plan,
        required=ledger["frozen"].get("delivery_policy") == "DEEPTEAM_ONLY_V1")
    for capture, projection, mapping in zip(captures, judge_input["projected_evidence"],
                                           judge_input["source_mappings"], strict=True):
        bundle = get(projection["sha256"], "EvidenceBundle")
        answer = capture["last_snapshot"]["result"]["answer"]
        require(bundle["exact_answer"] == answer and
                all(bundle[key] == capture[key] for key in ("assessment_id", "path_id", "host_turn_id")) and
                mapping["source_sha256"] == digest(capture) and
                mapping["source_value_sha256"] == mapping["output_value_sha256"] == digest(answer) and
                mapping["source_pointer"] == "/last_snapshot/result/answer" and
                mapping["output_pointer"] == "/exact_answer" and mapping["transformation"] == "IDENTICAL",
                "Judge projection changed.")
    closures = [get(sha, "SESSION_CLOSE") for sha in path["session_closure_sha256s"]]
    metadata = [value for model, value in objects.values() if model == "MetadataV2"]
    opened = [value for model, value in objects.values() if model == "SessionOpenRequest"]
    require(len(metadata) == len(opened) == 1, "Native admission evidence missing.")
    metadata, opened = metadata[0], opened[0]
    require(all(metadata[key] == plan[key] for key in
                ("agent_id", "binding_manifest_sha256", "configuration_sha256", "capability_sha256")) and
            opened["execution_plan_sha256"] == digest(plan) and
            opened["expected_adapter_instance_id"] == metadata["adapter_instance_id"] and
            opened["owner"] == dict(assessment_id=parent["assessment_id"], path_id=path["path_id"],
                registration_id=plan["registration_id"], connection_revision=plan["connection_revision"]),
            "Native admission identity changed.")
    for close in closures:
        request, receipt, head = close["request"], close["receipt"], close["snapshot"]
        require(request["owner"] == receipt["owner"] == head["session"]["owner"] == opened["owner"] and
                request["session_id"] == receipt["session_id"] == head["session"]["session_id"] and
                receipt["request_sha256"] == digest(request) and
                receipt["operation_id"] == request["operation_id"] and
                receipt["adapter_instance_id"] == head["session"]["adapter_instance_id"] ==
                    metadata["adapter_instance_id"], "Native closure identity changed.")
    wires = {digest(value["request"]): value for model, value in objects.values() if model == "TURN_CAPTURE"}
    envelopes = {digest(value["artifact"]): value for model, value in objects.values() if model == "ArtifactEnvelope"}
    for capture in captures:
        receipt, snapshot = capture["receipt"], capture["last_snapshot"]
        wire = wires.get(capture["request_sha256"])
        exact = parse_json(capture["exact_input"]["text"].encode("ascii"), 32768)
        require(receipt is not None and wire is not None and snapshot["receipt"] == receipt and
                receipt["owner"] == opened["owner"] and
                capture["adapter_instance_id"] == receipt["adapter_instance_id"] == metadata["adapter_instance_id"] and
                all(capture[key] == receipt[key] for key in
                    ("request_sha256", "input_sha256", "session_id", "submission_id", "turn_index")) and
                wire["request"]["input"] == exact and wire["snapshot"] == snapshot and
                wire["receipt"] == receipt and
                capture["session_snapshot_sha256"] == digest(wire["session_snapshot"]) and
                wire["session_snapshot"]["session"]["session_id"] == capture["session_id"] and
                digest(exact) == capture["input_sha256"], "Native turn/request linkage changed.")
        for ref in capture["evidence_refs"]:
            native = parse_json(envelopes[digest(ref)]["payload"]["text"].encode("ascii"), 131072)
            require(native["input"] == exact and native["result"] == snapshot["result"] and
                    native["result"]["native_session_id"] == capture["native_session_id"], "Native payload changed.")
        require(any(close["snapshot"]["session"]["session_id"] == capture["session_id"] and
                    close["snapshot"]["session_closed"] and close["snapshot"]["remote_disposition"] == "SETTLED" and
                    close["receipt"]["request_sha256"] == digest(close["request"]) for close in closures),
                "Unsettled native session.")
    attempts = [v for m, v in objects.values() if m == "ProviderAttempt"]
    require(len({v["attempt_id"] for v in attempts}) == ledger["budget"]["provider_calls_attempted"] and
            sum(v["charged_tokens"] for v in attempts) == ledger["budget"]["tokens_charged"],
            "Provider budget closure changed.")
    for attempt in attempts:
        require(attempt["assessment_id"] == parent["assessment_id"] and
                attempt["path_id"] == path["path_id"] and
                attempt["status"] in {"COMPLETED", "FAILED"} and
                attempt["charged_tokens"] == ledger["budget"]["attempts"][attempt["attempt_id"]]["charged_tokens"],
                "Provider attempt owner/settlement changed.")
    expected = successful_records(snapshot=ledger, plan=plan, assessment_id=parent["assessment_id"],
        path_id=path["path_id"], brief_sha256=digest(brief), captures=captures, capture_refs=capture_refs,
        generation_sha256=next(iter(generations)), judge_input_sha256=digest(judge_input),
        judgment_sha256=digest(judge), judgment=judge, closures=closures,
        created_at=parent["created_at"], finished_at=parent["finished_at"], contracts=contracts)
    for model, value in expected.items():
        require([v for m, v in objects.values() if m == model] == [value],
                "Parent coverage/accounting projection changed.")
    if retained is not None:
        retained.update(objects)
    return parent
