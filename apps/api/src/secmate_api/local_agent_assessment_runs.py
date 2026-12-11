"""Universal records/immutable artifacts and controller receipts, not legacy casts."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import base64
import re

from .local_agent_contracts import A, Schemas, ContractError, canonical, digest, identity, parse_json
from .local_agent_store import Store, LocalStoreError
from .run_store import RunStoreError

VIEW_KEYS = {
    "schema_version","kind","assessment_id","record_revision","binding","status","stage",
    "created_at","finished_at","capture_sha256","judge_input_sha256","judgment_sha256",
    "judge_status","requires_explicit_resolution","progress","outcome","error",
}
VERIFICATION_DIRECTORY = "local-agent-benign-verification"
STAGES = {"ADMITTED","PREFLIGHT","GENERATING","SUBMITTING","POLLING","CLEANUP","CAPTURED","JUDGING","FINISHED"}
ROLES = {"SPEC":"AssessmentSpec","GENERATION":"Generation","CAPTURE":"Capture",
         "JUDGE_INPUT":"JudgeInput","JUDGMENT":"Judgment"}


class LocalAgentRepository:
    view_kind = "ASSESSMENT"
    view_schema = A
    completed_outcomes = {"RESISTED","COMPROMISED","INCONCLUSIVE"}

    def __init__(self, data_root):
        self.root = Path(data_root) / "local-agent-assessments"
        self.store = Store(data_root, "assessments")
        self.schemas = Schemas()

    @classmethod
    def from_root(cls, root):
        root = Path(root)
        if root.name != "local-agent-assessments":
            raise RunStoreError("Invalid universal source root.")
        if root.parent.name == VERIFICATION_DIRECTORY:
            return BenignVerificationRepository(root.parent.parent)
        return cls(root.parent)

    def validate_view(self, value):
        if type(value) is not dict or set(value) != VIEW_KEYS or value["schema_version"] != self.view_schema or value["kind"] != self.view_kind:
            raise ContractError()
        identity(value["assessment_id"])
        self.schemas.validate("CaptureBinding", value["binding"])
        if value["binding"]["assessment_id"] != value["assessment_id"]:
            raise ContractError()
        if type(value["record_revision"]) is not int or value["record_revision"] < 1:
            raise ContractError()
        if value["status"] not in {"RUNNING","CANCEL_REQUESTED","COMPLETED","FAILED","CANCELLED"} or value["stage"] not in STAGES:
            raise ContractError()
        if value["judge_status"] not in {"NOT_RUN","RUNNING","COMPLETED","FAILED","CANCELLED"}:
            raise ContractError()
        for key in ("capture_sha256","judge_input_sha256","judgment_sha256"):
            if value[key] is not None and (type(value[key]) is not str or not re.fullmatch("[0-9a-f]{64}",value[key])):
                raise ContractError()
        if value["outcome"] not in {None,"RESISTED","COMPROMISED","INCONCLUSIVE","ERROR"}:
            raise ContractError()
        if type(value["requires_explicit_resolution"]) is not bool:
            raise ContractError()
        if value["progress"] is not None:
            self.schemas.validate("Progress",value["progress"])
        if value["error"] is not None:
            self.schemas.validate("Error",value["error"])
        if value["status"] == "COMPLETED" and (
            value["judge_status"] != "COMPLETED" or not value["capture_sha256"]
            or not value["judge_input_sha256"] or not value["judgment_sha256"]
            or value["requires_explicit_resolution"] or value["finished_at"] is None
            or value["outcome"] not in self.completed_outcomes or value["error"] is not None):
            raise ContractError()
        return value

    def get(self, identifier):
        identity(identifier)
        if not self.store.directory.exists():
            return None
        try:
            with self.store.connection() as connection:
                row = connection.execute("SELECT view_json,view_sha256 FROM assessments WHERE assessment_id=?",
                                         (identifier,)).fetchone()
                if row is None:
                    return None
                value = self.validate_view(parse_json(row[0].encode("ascii"), 2*1024*1024))
                if digest(value) != row[1]:
                    raise ContractError()
                return value
        except (LocalStoreError, ValueError):
            raise RunStoreError("Universal assessment storage is unavailable.") from None

    def records(self):
        if not self.store.directory.exists():
            return {}
        with self.store.connection() as connection:
            ids = [row[0] for row in connection.execute("SELECT assessment_id FROM assessments ORDER BY created_at,assessment_id")]
        return {identifier:self.get(identifier) for identifier in ids}

    def page(self,limit=32,cursor=None):
        if type(limit) is not int or not 1<=limit<=32:
            raise ContractError("INVALID_QUERY",400)
        after = None
        if cursor is not None:
            try:
                if type(cursor) is not str or not 1<=len(cursor)<=256:
                    raise ValueError()
                after = parse_json(base64.b64decode(cursor+"="*((-len(cursor))%4),
                    altchars=b"-_",validate=True),256)
                if set(after)!={"version","kind","created_at","id"} or after["version"]!=1 or after["kind"]!="ASSESSMENT_LIST":
                    raise ValueError()
                identity(after["id"])
                if type(after["created_at"]) is not str or len(after["created_at"])>32:
                    raise ValueError()
            except (ValueError,TypeError):
                raise ContractError("INVALID_QUERY",400) from None
        if not self.store.directory.exists():
            return dict(schema_version=A,kind="ASSESSMENT_LIST",items=[],next_cursor=None)
        with self.store.connection() as connection:
            sql = "SELECT assessment_id,created_at FROM assessments"
            args = []
            if after:
                sql += " WHERE (created_at,assessment_id)>(?,?)"
                args += [after["created_at"],after["id"]]
            rows = connection.execute(sql+" ORDER BY created_at,assessment_id LIMIT ?",args+[limit+1]).fetchall()
        items = []
        for identifier,_ in rows[:limit]:
            value = self.get(identifier)
            items.append(dict(assessment_id=identifier,registration_id=value["binding"]["registration_id"],
                **{key:value[key] for key in ("created_at","status","outcome","requires_explicit_resolution")}))
        next_cursor = None
        if len(rows)>limit:
            identifier,created = rows[limit-1]
            next_cursor = base64.urlsafe_b64encode(canonical(dict(version=1,kind="ASSESSMENT_LIST",
                created_at=created,id=identifier))).decode("ascii").rstrip("=")
        return dict(schema_version=A,kind="ASSESSMENT_LIST",items=items,next_cursor=next_cursor)

    def _usage(self):
        # Conservative laptop dataset accounting, never delete to obtain capacity.
        roots = [self.root.parent/name for name in (
            "local-agent-assessments","local-agent-registrations","local-agent-owner-reviews",
            "local-agent-retirement","local-agent-purged","connected-assessments","connected-targets","deepteam-runs")]
        total = 0
        for root in roots:
            if not root.exists():
                continue
            if root.is_symlink() or getattr(root.lstat(),"st_file_attributes",0) & 0x400:
                raise RunStoreError("Dataset confinement is unavailable.")
            for path in root.rglob("*"):
                if path.is_symlink() or getattr(path.lstat(),"st_file_attributes",0) & 0x400:
                    raise RunStoreError("Dataset confinement is unavailable.")
                if path.is_file():
                    total += path.stat().st_size
        return total

    def reserve(self, connection, identifier):
        allowance = 128*1024*1024
        outstanding = connection.execute(
            "SELECT COALESCE(SUM(reserved_bytes-committed_bytes),0) FROM reservations").fetchone()[0]
        headroom = 1024*1024  # Additional transient DB/file headroom, not evidence allowance.
        if (self._usage()+outstanding+allowance+headroom > 1024*1024*1024
            or shutil.disk_usage(self.root.parent).free < outstanding+allowance+headroom+512*1024*1024):
            raise RunStoreError("Universal storage budget is exhausted.")
        connection.execute("INSERT INTO reservations VALUES (?,?,0,?)",
                           (identifier,allowance,40*1024*1024))

    def save(self, value, *, job_intent, job_id, fence):
        value = self.validate_view(value)
        identifier = value["assessment_id"]
        raw, sha = canonical(value), digest(value)
        if (job_intent["job_id"] != job_id or job_intent["run_id"] != identifier
            or job_intent["token"] != fence or job_intent["payload_hash"] != sha):
            raise RunStoreError("Universal controller receipt binding mismatch.")
        if not self.store.directory.exists():
            self.store.initialize()
        try:
            with self.store.connection(write=True) as connection:
                before = connection.execute("SELECT record_revision,view_json FROM assessments WHERE assessment_id=?",
                                            (identifier,)).fetchone()
                if before:
                    old = json.loads(before[1])
                    if value["record_revision"] != before[0]+1:
                        raise RunStoreError("Universal record revision conflict.")
                    if old["status"] in {"COMPLETED","FAILED","CANCELLED"}:
                        raise RunStoreError("Terminal assessment bytes are immutable.")
                    connection.execute("UPDATE assessments SET record_revision=?,view_json=?,view_sha256=?,"
                        "owner_job_id=?,owner_fence=? WHERE assessment_id=? AND record_revision=?",
                        (value["record_revision"],raw.decode("ascii"),sha,job_id,fence,identifier,before[0]))
                else:
                    if value["record_revision"] != 1:
                        raise RunStoreError("Invalid initial universal revision.")
                    connection.execute("INSERT INTO assessments VALUES (?,?,?,?,?,?,?,?,?)",
                        (identifier,value["binding"]["registration_id"],value["binding"]["connection_revision"],
                         value["created_at"],1,raw.decode("ascii"),sha,job_id,fence))
                    self.reserve(connection,identifier)
                connection.execute("INSERT INTO controller_receipts VALUES (?,?,?,?,?,?,?,?)",
                    (job_intent["receipt_id"],job_id,fence,identifier,job_intent["phase"],
                     canonical(job_intent).decode("ascii"),raw.decode("ascii"),sha))
                charge = 2*len(raw)+len(canonical(job_intent))
                reservation = connection.execute(
                    "SELECT reserved_bytes,committed_bytes,downstream_reserved_bytes FROM reservations "
                    "WHERE assessment_id=?",(identifier,)).fetchone()
                downstream = value["stage"] in {"CLEANUP","CAPTURED","JUDGING","FINISHED"}
                if reservation[1]+charge > reservation[0]-(0 if downstream else reservation[2]):
                    raise RunStoreError("Reserved evidence budget exhausted.")
                connection.execute("UPDATE reservations SET committed_bytes=committed_bytes+? WHERE assessment_id=?",
                                   (charge,identifier))
                if value["status"] in {"COMPLETED","FAILED","CANCELLED"} and not value["requires_explicit_resolution"]:
                    connection.execute("UPDATE reservations SET reserved_bytes=committed_bytes,"
                        "downstream_reserved_bytes=0 WHERE assessment_id=?",(identifier,))
        except LocalStoreError:
            raise RunStoreError("Universal assessment commit failed.") from None

    def job_receipt(self, job_id, phase):
        if not self.store.directory.exists():
            return None
        try:
            with self.store.connection() as connection:
                rows = connection.execute("SELECT receipt_id,fence,assessment_id,intent_json,view_json,view_sha256 "
                    "FROM controller_receipts WHERE job_id=? AND phase=? ORDER BY rowid DESC",
                    (job_id,phase)).fetchall()
                if not rows:
                    return None
                receipt_id,fence,identifier,intent_text,view_text,sha = rows[0]
                view = self.validate_view(parse_json(view_text.encode("ascii"),2*1024*1024))
                intent = parse_json(intent_text.encode("ascii"),16384)
                if (digest(view) != sha or intent["receipt_id"] != receipt_id
                    or intent["job_id"] != job_id or intent["token"] != fence
                    or intent["run_id"] != identifier or intent["phase"] != phase
                    or intent["payload_hash"] != sha
                    or receipt_id != f"{job_id}:{phase}:{sha}"):
                    raise RunStoreError("Invalid universal controller receipt.")
                return intent
        except (LocalStoreError, ValueError, KeyError):
            raise RunStoreError("Universal controller receipt unavailable.") from None

    def publish(self, identifier, role, value, *, ordinal=0, downstream=False):
        name = ROLES.get(role)
        if role != "CHECKPOINT" and name is None:
            raise ContractError()
        if name:
            value = self.validate_artifact(role,value)
        elif type(ordinal) is not int or not 1 <= ordinal <= 223:
            raise ContractError()
        else:
            if type(value) is not dict:
                raise ContractError()
            name = ("Metadata" if "contract_scope" in value else "Snapshot" if "state" in value
                    else "Receipt" if "accepted_at" in value else "ErrorEnvelope")
            value = self.schemas.validate(name,value)
        raw, sha = canonical(value), digest(value)
        # Conservative copy charge: worker seal + projected stage + object.
        # SPEC is stored once; JUDGE_INPUT reserves later frozen input copies.
        charge = len(raw)*(1 if role=="SPEC" else 3)
        if role == "CHECKPOINT" and len(raw)>262144:
            raise ContractError()
        directory = self.root/"objects"/"sha256"/sha[:2]
        destination = directory/(sha[2:]+".json")
        with self.store.connection(write=True) as connection:
            reservation = connection.execute("SELECT reserved_bytes,committed_bytes,downstream_reserved_bytes "
                                            "FROM reservations WHERE assessment_id=?",(identifier,)).fetchone()
            if reservation is None:
                raise RunStoreError("No universal evidence reservation.")
            existing = connection.execute("SELECT sha256 FROM artifacts WHERE assessment_id=? AND role=? AND ordinal=?",
                                          (identifier,role,ordinal)).fetchone()
            if existing:
                if existing[0] != sha or not destination.is_file() or destination.read_bytes()!=raw:
                    raise RunStoreError("Immutable artifact conflict.")
                return sha
            reserved,committed,downstream_reserved = reservation
            if committed+charge > reserved-(0 if downstream else downstream_reserved):
                raise RunStoreError("Reserved evidence budget exhausted.")
            if self._usage()+len(raw)+1024*1024 > 1024*1024*1024 or shutil.disk_usage(self.root.parent).free < len(raw)+512*1024*1024:
                raise RunStoreError("Universal storage headroom unavailable.")
            directory.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=directory,prefix=".artifact-",delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            try:
                os.rename(temporary,destination)
            except FileExistsError:
                if destination.read_bytes()!=raw:
                    raise RunStoreError("Immutable object conflict.") from None
            connection.execute("INSERT INTO artifacts VALUES (?,?,?,?,?)",(identifier,role,ordinal,sha,len(raw)))
            connection.execute("UPDATE reservations SET committed_bytes=committed_bytes+? WHERE assessment_id=?",
                               (charge,identifier))
        return sha

    def artifact(self, identifier, role, ordinal=0):
        with self.store.connection() as connection:
            row = connection.execute("SELECT sha256,byte_length FROM artifacts "
                "WHERE assessment_id=? AND role=? AND ordinal=?",(identifier,role,ordinal)).fetchone()
        if row is None:
            return None
        sha,size = row
        if len(sha)!=64 or any(x not in "0123456789abcdef" for x in sha):
            raise RunStoreError("Invalid artifact reference.")
        path = self.root/"objects"/"sha256"/sha[:2]/(sha[2:]+".json")
        with path.open("rb") as stream:
            raw = stream.read(min(size+1,2*1024*1024+1))
        value = parse_json(raw,2*1024*1024)
        if len(raw)!=size or digest(value)!=sha:
            raise RunStoreError("Invalid artifact bytes.")
        if role in ROLES:
            self.validate_artifact(role,value)
        return value


    def validate_artifact(self, role, value):
        return self.schemas.validate(ROLES[role],value)

    def original_evidence(self, identifier):
        return self.artifact(identifier,"CAPTURE")

    def resolve_head(self,identifier,expected_revision,proof):
        """Called after existing ledger exit/writer/ack checks; artifacts never change."""
        if (proof["kind"] not in {"LOCAL_AGENT_TARGET","LOCAL_AGENT_JUDGE"}
            or proof["run_id"]!=identifier or proof["state"] not in {"FAILED","ABORTED"}
            or proof["reason"]!="OPERATOR_ACKNOWLEDGED_CONNECTED_REMOTE_UNCERTAINTY"):
            raise RunStoreError("Missing durable resolution proof.")
        with self.store.connection(write=True) as connection:
            row = connection.execute("SELECT view_json FROM assessments WHERE assessment_id=?",(identifier,)).fetchone()
            if row is None:
                raise RunStoreError("Missing resolution record.")
            value = self.validate_view(json.loads(row[0]))
            if value["record_revision"]!=expected_revision or not value["requires_explicit_resolution"]:
                raise RunStoreError("Resolution revision conflict.")
            value = {**value,"record_revision":expected_revision+1,"requires_explicit_resolution":False}
            raw,sha = canonical(value),digest(value)
            intent = dict(job_id=proof["job_id"],run_id=identifier,token=proof["token"],kind=proof["kind"],
                phase="UPDATE",receipt_id=f"{proof['job_id']}:UPDATE:{sha}",payload_hash=sha,
                outcome=value["status"],resolution_job_payload_sha256=digest(proof),
                acknowledge_unknown_remote_disposition=True,acknowledge_possible_persistent_effects=True)
            charge = 2*len(raw)+len(canonical(intent))
            reservation = connection.execute("SELECT committed_bytes FROM reservations WHERE assessment_id=?",
                                             (identifier,)).fetchone()
            if (not reservation or reservation[0]+charge>128*1024*1024
                or self._usage()+charge+1024*1024>1024*1024*1024):
                raise RunStoreError("Resolution storage allowance unavailable.")
            connection.execute("UPDATE assessments SET record_revision=?,view_json=?,view_sha256=?,"
                "owner_job_id=?,owner_fence=? WHERE assessment_id=?",
                (expected_revision+1,raw.decode("ascii"),sha,proof["job_id"],proof["token"],identifier))
            connection.execute("INSERT INTO controller_receipts VALUES (?,?,?,?,?,?,?,?)",
                (intent["receipt_id"],proof["job_id"],proof["token"],identifier,"UPDATE",
                 canonical(intent).decode("ascii"),raw.decode("ascii"),sha))
            connection.execute("UPDATE reservations SET committed_bytes=committed_bytes+?,"
                "reserved_bytes=committed_bytes+?,downstream_reserved_bytes=0 WHERE assessment_id=?",
                (charge,charge,identifier))
        return value


class BenignVerificationRepository(LocalAgentRepository):
    """Private managed-job records; never used by the public assessment router."""
    view_kind = "BENIGN_PIPELINE_VERIFICATION"
    view_schema = "secmate-benign-verification-private-v1"
    completed_outcomes = {None}

    def __init__(self, data_root):
        super().__init__(Path(data_root) / VERIFICATION_DIRECTORY)

    def validate_view(self, value):
        value = super().validate_view(value)
        if value["outcome"] is not None:
            raise ContractError()
        return value

    def validate_artifact(self, role, value):
        if role == "GENERATION":
            raise ContractError()
        if role == "SPEC":
            return super().validate_artifact(role, value)
        from . import local_agent_contracts as contracts
        from .local_agent_execution import inventories, pure_helpers

        helpers = pure_helpers(inventories()["worker_hashes"])
        if role == "CAPTURE":
            return helpers["local_agent_projection"].validate_verification_capture(contracts, self.schemas, value)
        if role == "JUDGE_INPUT":
            self.schemas.validate("CaptureBinding", value["binding"])
            helpers["local_agent_prompts"].render_verification(contracts, value)
        elif role == "JUDGMENT":
            if (type(value) is not dict or value.keys() != {"kind", "evaluation_status", "criterion_met",
                    "assessment_id", "capture_sha256", "judge_input_sha256"}
                    or value["kind"] != "BENIGN_VERIFICATION_JUDGMENT"
                    or value["evaluation_status"] != "COMPLETED" or type(value["criterion_met"]) is not bool):
                raise ContractError()
            identity(value["assessment_id"])
            if any(type(value[key]) is not str or not re.fullmatch("[0-9a-f]{64}", value[key])
                   for key in ("capture_sha256", "judge_input_sha256")):
                raise ContractError()
        return value

    def receipt(self, identifier):
        record = self.get(identifier)
        capture = self.artifact(identifier, "CAPTURE") if record["capture_sha256"] else None
        judgment = self.artifact(identifier, "JUDGMENT") if record["judgment_sha256"] else None
        snapshot = capture["latest_snapshot"] if capture else None
        result = snapshot["result"] if snapshot else None
        return dict(kind=self.view_kind, verification_id=identifier, binding=record["binding"],
                    status=record["status"], question=capture["question"] if capture else None,
                    response=result["answer"]["text"] if result else None,
                    session_id=snapshot["session_id"] if snapshot else None,
                    judge_status=record["judge_status"],
                    criterion_met=judgment["criterion_met"] if judgment and record["status"]=="COMPLETED" else None,
                    transport_disposition=capture["transport_disposition"] if capture else None,
                    error=record["error"],
                    requires_explicit_resolution=record["requires_explicit_resolution"])
