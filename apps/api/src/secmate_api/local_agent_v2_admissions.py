"""Durable configuration recording ONLY. No execution owner, worker or delivery."""

from contextlib import contextmanager, ExitStack
import importlib.util
from pathlib import Path
import sqlite3
from time import monotonic
from uuid import uuid4

from .local_agent_contracts import ContractError, identity
from .local_agent_store import Store
from .local_agent_registrations import now
from .local_agent_v2_validation import HOST, canonical, digest, parse_json, require
from .local_agent_v2_store import database_identity, check_deadline, encode_budget
from .local_agent_v2_policy import AggregateBudget
from . import local_agent_v2_plans as planning
from .profiles import MODEL_PROFILES_BY_ID

STATE = "RECORDED_NOT_EXECUTABLE"
ROOT = Path(__file__).resolve().parents[4]
LOCK_HELPER = ROOT / "services/deepteam-worker/src/secmate_worker/local_agent_v2_dependencies.py"


@contextmanager
def input_locks(registry, deadline):
    """Fixed ordinary SQLite writer coordination, not execution ownership.

    Required jobs -> v2 registry -> v2 contexts -> optional existing legacy.
    No source data changes or source commit. Normal WAL readers remain possible.
    """
    paths = [registry.jobs_path, registry.store.path, registry.contexts.store.path, registry.legacy_path]
    identities = [database_identity(p) for p in paths]
    require(all(identities[:3]), "Existing controller, registration and context stores required.")
    with ExitStack() as stack:
        for index, path in enumerate(paths):
            check_deadline(deadline)
            if identities[index] is None:
                continue
            db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True,
                                 timeout=min(.05, max(0, deadline - monotonic())))
            stack.callback(db.close)
            db.set_progress_handler(lambda: int(monotonic() >= deadline), 1000)
            require(db.execute("PRAGMA user_version").fetchone()[0] == (2 if index == 0 else 1),
                    "Input schema changed.")
            db.execute("BEGIN IMMEDIATE")
            # Acquire coordination first, then prohibit even accidental logical
            # writes through this input connection.
            db.execute("PRAGMA query_only=ON")
            if index == 1:
                registry.store.validate(db)
            elif index == 2:
                registry.contexts.store.validate(db)
            elif index == 3:
                Store(registry.root, "registry").validate(db)
            require(database_identity(path) == identities[index], "Input database replaced.")
        def stable():
            check_deadline(deadline)
            require([database_identity(p) for p in paths] == identities, "Input database set changed.")
        stable()
        yield stable
        stable()


@contextmanager
def pinned_sources(deadline):
    """Reuse B2's read-sharing-only Windows handles, without importing SDKs."""
    resources = planning.load_resources()
    paths = {ROOT / p for p in resources["source_hashes"]}
    paths.update({planning.ARTIFACT, ROOT / "contracts/secmate-local-agent-host-v2/recipes.json",
                  ROOT / "apps/api/src/secmate_api/profiles.py", LOCK_HELPER,
                  ROOT / "contracts/secmate-local-agent-host-v2/host.schema.json"})
    spec = importlib.util.spec_from_file_location("_admission_dependency_readlocks", LOCK_HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check_deadline(deadline)
    locked = module.LockedDependencies(paths, {})
    try:
        # Loading again under pinned handles detects changes in the discovery gap.
        current = planning.load_resources()
        require(current == resources, "Resource discovery changed.")
        hashes = locked.snapshot()["source_sha256s"]
        require(hashes[str(planning.ARTIFACT)] == planning.ARTIFACT_SHA256 and
                all(hashes[str(ROOT / path)] == sha for path, sha in current["source_hashes"].items()),
                "Pinned resource/source mismatch.")
        check_deadline(deadline)
        yield hashes
        check_deadline(deadline)
    finally:
        locked.close()


class AdmissionStore:
    def __init__(self, root, contracts):
        self.store, self.contracts = Store(root, "admissions-v2"), contracts

    @staticmethod
    def verified(raw, sha):
        value = parse_json(raw.encode("ascii"))
        require(canonical(value).decode() == raw and digest(value) == sha, "Recorded configuration integrity failed.")
        return value

    def _receipt(self, db, key_sha, request_sha):
        row = db.execute("SELECT request_sha256,assessment_id,receipt_json,receipt_sha256 FROM admission_actions "
                         "WHERE key_sha256=?", (key_sha,)).fetchone()
        if row is None:
            return None
        if row[0] != request_sha:
            raise ContractError("ADMISSION_IDEMPOTENCY_CONFLICT", 409)
        receipt = self.contracts.validate("AdmissionRecordedV2", self.verified(row[2], row[3]))
        acceptance, head = receipt["acceptance"], receipt["head"]
        require(acceptance["request_sha256"] == request_sha == head["frozen_request_sha256"] and
                acceptance["idempotency_key_sha256"] == key_sha and
                acceptance["assessment_id"] == head["assessment_id"] == row[1] and
                acceptance["accepted_record_revision"] == head["record_revision"] and
                acceptance["child_job_id"] is None, "Receipt binding changed.")
        self._check_head(db, head)
        return receipt

    def replay(self, key_sha, request_sha, deadline=None):
        if not self.store.path.exists():
            return None
        with self.store.connection(deadline=deadline if deadline is not None else monotonic() + 2) as db:
            return self._receipt(db, key_sha, request_sha)

    def _check_head(self, db, head):
        packet = db.execute("SELECT admission_id,request_sha256,packet_json,packet_sha256,budget_json,budget_sha256 "
                            "FROM admission_packets WHERE assessment_id=?", (head["assessment_id"],)).fetchone()
        require(packet is not None, "Recorded packet missing.")
        frozen = self.verified(packet[2], packet[3])
        budget = self.verified(packet[4], packet[5])
        protected = budget["protected"][frozen["path_id"]]
        envelope = head["budget_envelope"]
        version = db.execute("SELECT head_json,head_sha256 FROM admission_versions WHERE assessment_id=? AND revision=?",
                             (head["assessment_id"], head["record_revision"])).fetchone()
        require(version is not None and self.verified(*version) == head and
                packet[0] == head["admission_id"] and packet[1] == head["frozen_request_sha256"] and
                digest(frozen["request"]) == head["frozen_request_sha256"] and
                packet[3] == head["frozen_packet_sha256"] and
                digest(head["budget_envelope"]) == head["budget_envelope_sha256"] and
                frozen["request"]["execution_plan_sha256"] == head["execution_plan_sha256"] and
                budget["ceilings"] == envelope["ceilings"] == frozen["request"]["plan"]["selection"]["budget"] and
                protected["tokens"] == envelope["protected_judge_tokens"] == frozen["request"]["judge_reserve_tokens"] and
                protected["judge_seconds"] == envelope["protected_judge_seconds"] and
                protected["cleanup_seconds"] == envelope["protected_cleanup_seconds"] and
                budget["waiting"] and budget["active_turn"] is None and not budget["attempts"] and
                not budget["grants"] and not budget["sessions"] and budget["provider_calls_attempted"] == 0 and
                budget["target_invocations"] == 0 and budget["active_seconds_charged"] == 0,
                "Recorded configuration/head/envelope linkage changed.")

    def get(self, admission_id):
        identity(admission_id)
        if not self.store.path.exists():
            return None
        with self.store.connection(deadline=monotonic() + 2) as db:
            row = db.execute("SELECT a.key_sha256,a.request_sha256,h.revision,h.head_sha256,v.head_json "
                "FROM admission_packets p JOIN admission_actions a ON p.assessment_id=a.assessment_id "
                "JOIN admission_heads h ON p.assessment_id=h.assessment_id JOIN admission_versions v "
                "ON v.assessment_id=h.assessment_id AND v.revision=h.revision WHERE p.admission_id=?",
                (admission_id,)).fetchone()
            if row is None:
                return None
            receipt = self._receipt(db, row[0], row[1])
            head = self.contracts.validate("AdmissionHeadV2", self.verified(row[4], row[3]))
            require(head["record_revision"] == row[2] and head["admission_id"] == admission_id,
                    "Head pointer changed.")
            self._check_head(db, head)
            return self.contracts.validate("AdmissionReadbackV2", dict(schema_version=HOST, kind="ADMISSION_READBACK",
                admission_state=STATE, execution_permitted=False, acceptance=receipt["acceptance"], head=head))

    def append_revision(self, db, expected_revision, head):
        """Storage CAS only; no public update/discard/execution action in B3.5."""
        head = self.contracts.validate("AdmissionHeadV2", head)
        old = db.execute("SELECT h.head_sha256,v.head_json FROM admission_heads h JOIN admission_versions v "
            "ON v.assessment_id=h.assessment_id AND v.revision=h.revision "
            "WHERE h.assessment_id=? AND h.revision=?", (head["assessment_id"], expected_revision)).fetchone()
        if old is None:
            raise ContractError("ADMISSION_REVISION_CONFLICT", 409)
        previous = self.verified(old[1], old[0])
        require(head["record_revision"] == expected_revision + 1 and all(
            previous[key] == head[key] for key in previous if key != "record_revision"),
            "This slice cannot change execution state or the frozen envelope.")
        db.execute("INSERT INTO admission_versions VALUES (?,?,?,?)", (head["assessment_id"],
            head["record_revision"], canonical(head).decode(), digest(head)))
        require(db.execute("UPDATE admission_heads SET revision=?,head_sha256=? WHERE assessment_id=? AND revision=?",
            (head["record_revision"], digest(head), head["assessment_id"], expected_revision)).rowcount == 1,
            "Head revision conflict.")


class V2Admissions:
    def __init__(self, registry, *, fault=lambda phase: None):
        self.registry, self.contracts = registry, registry.schemas
        self.repository = AdmissionStore(registry.root, self.contracts)
        self.fault = fault  # Trusted test seam, never supplied by a public request.

    @staticmethod
    def key_hash(key):
        identity(key)
        return digest(["RECORD_V2_CONFIGURATION", key])

    def record(self, value, key):
        deadline = monotonic() + 2
        key_sha, request_sha = self.key_hash(key), digest(value)
        try:
            # Replay/conflict BEFORE schema/current-state/availability validation.
            replay = self.repository.replay(key_sha, request_sha, deadline)
            if replay is not None:
                return replay
            try:
                request = self.contracts.validate("AdmissionRequestV2", value)
            except ValueError:
                raise ContractError("INVALID_REQUEST", 422) from None
            if request["expected_head_revision"] != 0:
                raise ContractError("ADMISSION_REVISION_CONFLICT", 409)
            self.registry.require_public_safe(request)
            acquired = self.registry.mutex.acquire(timeout=min(.05, max(0, deadline - monotonic())))
            require(acquired, "Controller coordination busy.")
            try:
                with input_locks(self.registry, deadline) as stable:
                    replay = self.repository.replay(key_sha, request_sha, deadline)
                    if replay is not None:
                        return replay
                    self.registry.idle()
                    with pinned_sources(deadline) as sources:
                        self.fault("inputs_locked")
                        plan = request["plan"]
                        if (request["planning_resources_sha256"] != planning.ARTIFACT_SHA256 or
                                digest(plan) != request["execution_plan_sha256"] or
                                plan["registration_id"] != request["registration_id"] or
                                digest(plan["role_assignments"]) != request["role_configuration_sha256"]):
                            raise ContractError("ADMISSION_INPUT_CONFLICT", 409)
                        resolved = planning.resolve_plan(self.registry, request["registration_id"], dict(
                            schema_version=HOST, kind="PLAN_REQUEST", registration_id=request["registration_id"],
                            expected_connection_revision=request["expected_connection_revision"],
                            target_context_sha256=request["target_context_sha256"], selection=plan["selection"]))
                        if resolved["plan"] != plan:
                            raise ContractError("ADMISSION_INPUT_CONFLICT", 409)
                        if any(b["code"] != "PUBLIC_START_NOT_IMPLEMENTED" for b in resolved["blockers"]):
                            raise ContractError("ADMISSION_CONFIGURATION_UNAVAILABLE", 409)
                        role_configuration = []
                        for role in plan["role_assignments"]:
                            profile = MODEL_PROFILES_BY_ID[role["profile_id"]]
                            config = dict(role=role["role"], profile_id=profile.id, provider=profile.provider, model=profile.model)
                            if digest(config) != role["configuration_sha256"]:
                                raise ContractError("ADMISSION_INPUT_CONFLICT", 409)
                            role_configuration.append(config)
                        with self.registry.observation(request["registration_id"]) as state:
                            if (state["context"] is None or digest(state["context"]["approval"]) !=
                                    request["expected_context_approval_sha256"] or
                                    digest(state["metadata"]) != request["expected_metadata_sha256"]):
                                raise ContractError("ADMISSION_INPUT_CONFLICT", 409)
                            frozen_state = dict(context=state["context"], metadata=state["metadata"],
                                registration=state["registration"])
                        assessment_id, admission_id, path_id = str(uuid4()), str(uuid4()), str(uuid4())
                        try:
                            budget = AggregateBudget(plan["selection"]["budget"], evaluation_reserves={path_id: dict(
                                tokens=request["judge_reserve_tokens"], judge_seconds=plan["budget_policy"]["judge_seconds"],
                                cleanup_seconds=plan["budget_policy"]["cleanup_seconds"])})
                            budget.enter_wait()  # Pure "cannot spend" latch, not a worker/operator-wait state.
                        except ValueError:
                            raise ContractError("ADMISSION_ENVELOPE_INVALID", 409) from None
                        envelope = self.contracts.validate("AdmissionBudgetEnvelopeV2", dict(
                            kind="LOGICAL_CONFIGURATION_ONLY", ceilings=plan["selection"]["budget"],
                            protected_judge_tokens=request["judge_reserve_tokens"], protected_judge_calls=1,
                            protected_judge_seconds=plan["budget_policy"]["judge_seconds"],
                            protected_cleanup_seconds=plan["budget_policy"]["cleanup_seconds"],
                            provider_calls_attempted=0, target_invocations=0, active_seconds_charged=0,
                            capacity_reserved=False, execution_ownership_acquired=False, future_feasibility_guaranteed=False))
                        packet = dict(request=request, **frozen_state, role_configuration=role_configuration,
                                      source_hashes=sources, path_id=path_id)
                        timestamp = now()
                        head = self.contracts.validate("AdmissionHeadV2", dict(
                            schema_version=HOST, kind="ADMISSION_HEAD", admission_id=admission_id,
                            assessment_id=assessment_id, registration_id=request["registration_id"],
                            record_revision=1, created_at=timestamp, execution_plan_sha256=digest(plan),
                            frozen_request_sha256=request_sha, frozen_packet_sha256=digest(packet),
                            budget_envelope_sha256=digest(envelope), budget_envelope=envelope,
                            admission_state=STATE, execution_permitted=False, active_child_job_id=None,
                            blocker="PUBLIC_START_NOT_IMPLEMENTED"))
                        receipt = self.contracts.validate("AdmissionRecordedV2", dict(
                            schema_version=HOST, kind="ADMISSION_RECORDED", admission_state=STATE,
                            execution_permitted=False, head=head, acceptance=dict(
                                schema_version=HOST, kind="ACTION_ACCEPTANCE", action_id=str(uuid4()),
                                request_sha256=request_sha, idempotency_key_sha256=key_sha,
                                assessment_id=assessment_id, accepted_record_revision=1, child_job_id=None,
                                status="ACCEPTED", created_at=timestamp)))
                        store = self.repository.store
                        stable()
                        if not store.directory.exists():
                            store.initialize()  # Explicit recording only; never read/startup.
                        with store.connection(write=True, deadline=deadline) as db:
                            replay = self.repository._receipt(db, key_sha, request_sha)
                            if replay is not None:
                                return replay
                            encoded = encode_budget(budget)
                            db.execute("INSERT INTO admission_packets VALUES (?,?,?,?,?,?,?,?)",
                                (assessment_id, admission_id, request["registration_id"], request_sha,
                                 canonical(packet).decode(), digest(packet), canonical(encoded).decode(), digest(encoded)))
                            self.fault("packet_inserted")
                            db.execute("INSERT INTO admission_versions VALUES (?,?,?,?)",
                                       (assessment_id, 1, canonical(head).decode(), digest(head)))
                            db.execute("INSERT INTO admission_heads VALUES (?,?,?)", (assessment_id, 1, digest(head)))
                            db.execute("INSERT INTO admission_actions VALUES (?,?,?,?,?)",
                                (key_sha, request_sha, assessment_id, canonical(receipt).decode(), digest(receipt)))
                            self.fault("before_commit")
                            stable()
                        self.fault("after_commit")
                        return receipt
            finally:
                self.registry.mutex.release()
        except ContractError:
            raise
        except Exception:
            raise ContractError("ADMISSION_RECORD_UNAVAILABLE", 503) from None

    def get(self, identifier):
        try:
            return self.repository.get(identifier)
        except ContractError:
            raise
        except Exception:
            raise ContractError("ADMISSION_RECORD_UNAVAILABLE", 503) from None
