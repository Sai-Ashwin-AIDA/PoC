"""Explicit-root, dormant B2 campaign journal. No operational default/migration."""

from contextlib import contextmanager, ExitStack
import json
from pathlib import Path
import sqlite3
from time import monotonic

from .local_agent_v2_policy import AggregateBudget
from .local_agent_v2_validation import canonical, digest, require, V2ContractError


def encode_budget(budget):
    value = dict(vars(budget))
    for key in ("submissions", "operations"):
        value[key] = sorted(value[key])
    if value["active_turn"] is not None:
        value["active_turn"] = list(value["active_turn"])
    return value


def decode_budget(value):
    budget = AggregateBudget.__new__(AggregateBudget)
    budget.__dict__.update(value)
    for key in ("submissions", "operations"):
        setattr(budget, key, set(value[key]))
    if value["active_turn"] is not None:
        budget.active_turn = tuple(value["active_turn"])
    return budget


TRANSITIONS = frozenset({
    "reserve_provider", "mark_attempted", "settle_provider", "release_unattempted",
    "reserve_active", "finish_active", "open_session", "begin_turn", "finish_turn",
    "close_session", "branch_operation", "charge_evidence", "enter_wait", "human_continue",
    "charge_active_overhead",
})


def database_identity(path):
    """Filesystem identity, not mtime: normal WAL commits may change file sizes."""
    path = Path(path)
    require(path.is_absolute() and ".." not in path.parts, "Explicit read-only database path required.")
    for item in (path, *path.parents):
        require(not item.exists() and not item.is_symlink() or not (
            item.is_symlink() or getattr(item.lstat(), "st_file_attributes", 0) & 0x400
        ), "Read-only store reparse boundary.")
    if not path.exists():
        return None
    require(path.is_file(), "Read-only database unavailable.")
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(path) + suffix)
        require(not sidecar.is_symlink() and (not sidecar.exists() or (
            sidecar.is_file() and not getattr(sidecar.lstat(), "st_file_attributes", 0) & 0x400
        )), "Read-only sidecar reparse boundary.")
    stat = path.stat()
    require(stat.st_ino != 0, "Database file identity unavailable.")
    return stat.st_dev, stat.st_ino


def check_deadline(deadline):
    require(monotonic() < deadline, "Read-only verification deadline exceeded.")


@contextmanager
def readonly_connection(path, deadline):
    """SQLite-managed WAL read coordination is allowed; application writes are not."""
    check_deadline(deadline)
    identity = database_identity(path)
    require(identity is not None, "Read-only database unavailable.")
    db = sqlite3.connect(Path(path).as_uri() + "?mode=ro", uri=True,
                         timeout=min(0.05, max(0, deadline - monotonic())))
    try:
        db.execute("PRAGMA query_only=ON")
        db.set_progress_handler(lambda: int(monotonic() >= deadline), 1000)
        require(database_identity(path) == identity, "Database replaced while opening.")
        yield db
    finally:
        db.close()


@contextmanager
def readonly_database(path, versions, *, deadline=None):
    """One SQLite-supported read snapshot, including committed uncheckpointed WAL."""
    deadline = monotonic() + 2 if deadline is None else deadline
    with readonly_connection(path, deadline) as db:
        db.execute("BEGIN DEFERRED")
        require(db.execute("PRAGMA user_version").fetchone()[0] in versions,
                "Unsupported read-only database version.")
        yield db
        check_deadline(deadline)


class VerificationFence:
    """Conservative overlapping read intervals, NOT an atomic multi-DB snapshot.

    Every participant is fixed before baseline capture. Compare data_version only
    on its own still-open connection, outside read transactions. Any intervening
    commit (including unrelated/ABA writes), replacement or new optional store
    rejects the observation. All baselines precede all snapshots; all snapshots
    end before any post-check, so stable intervals share a common overlap.
    """
    def __init__(self, participants, deadline):
        self.participants, self.deadline = participants, deadline
        self.connections, self.identities, self.baselines = {}, {}, {}
        self.stack = ExitStack()

    def check(self):
        check_deadline(self.deadline)

    def __enter__(self):
        try:
            for name, (path, versions, optional) in self.participants.items():
                self.check()
                identity = database_identity(path)
                self.identities[name] = identity
                if identity is None:
                    require(optional, "Required read-only database missing.")
                    self.connections[name] = None
                    continue
                db = self.stack.enter_context(readonly_connection(path, self.deadline))
                require(database_identity(path) == identity, "Database replaced during fence setup.")
                self.connections[name] = db
            self._capture_baselines()
            self._pin_snapshots()
            return self
        except BaseException:
            self.stack.close()
            raise

    def _capture_baselines(self):
        for name, db in self.connections.items():
            self.check()
            if db is not None:
                self.baselines[name] = db.execute("PRAGMA data_version").fetchone()[0]

    def _pin_snapshots(self):
        for name, db in self.connections.items():
            self.check()
            if db is not None:
                db.execute("BEGIN DEFERRED")
                require(db.execute("PRAGMA user_version").fetchone()[0] in self.participants[name][1],
                        "Unsupported read-only database version.")

    def finish(self):
        self.check()
        for db in self.connections.values():
            if db is not None:
                db.rollback()
        for name, (path, _, _) in self.participants.items():
            self.check()
            require(database_identity(path) == self.identities[name], "Database replaced or missing.")
            db = self.connections[name]
            if db is not None:
                require(db.execute("PRAGMA data_version").fetchone()[0] == self.baselines[name],
                        "Concurrent commit during verification.")
        self.check()

    def __exit__(self, kind, value, traceback):
        try:
            if kind is None:
                self.finish()
        finally:
            self.stack.close()


class ReadOnlyCampaignStore:
    """Restricted publication reader; no initialize/transition/recovery capability."""
    def __init__(self, root):
        self.root = Path(root)
        require(self.root.is_absolute() and ".." not in self.root.parts, "Explicit absolute v2 root required.")
        self.path = self.root / "campaigns-v2.sqlite3"

    @contextmanager
    def transaction(self):
        with readonly_database(self.path, {202}) as db:
            yield db

    def publication(self, campaign_id):
        with self.transaction() as db:
            row = db.execute("SELECT manifest_json,manifest_sha256 FROM publications WHERE campaign_id=?",
                             (campaign_id,)).fetchone()
            require(row is not None, "No published result.")
            return CampaignStore._verified(*row)

    def object(self, ref):
        with self.transaction() as db:
            row = db.execute("SELECT model,value_json FROM objects WHERE sha256=?", (ref["sha256"],)).fetchone()
            require(row is not None and len(row[1].encode("ascii")) == ref["byte_length"], "Missing/changed object.")
            return row[0], CampaignStore._verified(row[1], ref["sha256"])

    def snapshot(self, connection, check):
        return CampaignSnapshot(connection, check)


class CampaignSnapshot:
    """Publication and all objects read through the same pinned transaction."""
    def __init__(self, connection, check):
        self.connection, self.check = connection, check

    def publication(self, campaign_id):
        self.check()
        row = self.connection.execute("SELECT manifest_json,manifest_sha256 FROM publications WHERE campaign_id=?",
                                      (campaign_id,)).fetchone()
        require(row is not None, "No published result.")
        return CampaignStore._verified(*row)

    def object(self, ref):
        self.check()
        row = self.connection.execute("SELECT model,value_json FROM objects WHERE sha256=?",
                                      (ref["sha256"],)).fetchone()
        require(row is not None and len(row[1].encode("ascii")) == ref["byte_length"], "Missing/changed object.")
        return row[0], CampaignStore._verified(row[1], ref["sha256"])


class CampaignStore:
    VERSION = 202

    def __init__(self, root):
        self.root = Path(root)
        require(self.root.is_absolute() and ".." not in self.root.parts, "Explicit absolute v2 root required.")
        self.path = self.root / "campaigns-v2.sqlite3"

    def _plain(self):
        for path in (self.root, *self.root.parents):
            require(not path.exists() or not (
                path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400
            ), "V2 store reparse boundary.")

    def _schema_sql(self):
        return """
                PRAGMA journal_mode=WAL;
                PRAGMA synchronous=FULL;
                CREATE TABLE campaigns(
                    campaign_id TEXT PRIMARY KEY, revision INTEGER NOT NULL,
                    fence TEXT NOT NULL, disposition TEXT NOT NULL,
                    value_json TEXT NOT NULL, value_sha256 TEXT NOT NULL
                );
                CREATE TABLE transitions(
                    campaign_id TEXT NOT NULL REFERENCES campaigns(campaign_id),
                    revision INTEGER NOT NULL, action_id TEXT NOT NULL UNIQUE,
                    request_json TEXT NOT NULL, request_sha256 TEXT NOT NULL,
                    result_json TEXT NOT NULL, result_sha256 TEXT NOT NULL,
                    PRIMARY KEY(campaign_id,revision)
                );
                CREATE TRIGGER transitions_no_update BEFORE UPDATE ON transitions
                BEGIN SELECT RAISE(ABORT,'immutable campaign transition'); END;
                CREATE TRIGGER transitions_no_delete BEFORE DELETE ON transitions
                BEGIN SELECT RAISE(ABORT,'immutable campaign transition'); END;
                CREATE TABLE objects(
                    sha256 TEXT PRIMARY KEY, model TEXT NOT NULL, value_json TEXT NOT NULL
                );
                CREATE TABLE campaign_objects(
                    campaign_id TEXT NOT NULL REFERENCES campaigns(campaign_id),
                    ordinal INTEGER NOT NULL, model TEXT NOT NULL,
                    sha256 TEXT NOT NULL REFERENCES objects(sha256),
                    PRIMARY KEY(campaign_id,ordinal)
                );
                CREATE TRIGGER campaign_objects_no_update BEFORE UPDATE ON campaign_objects
                BEGIN SELECT RAISE(ABORT,'immutable campaign object linkage'); END;
                CREATE TRIGGER campaign_objects_no_delete BEFORE DELETE ON campaign_objects
                BEGIN SELECT RAISE(ABORT,'immutable campaign object linkage'); END;
                CREATE TABLE publications(
                    campaign_id TEXT PRIMARY KEY REFERENCES campaigns(campaign_id),
                    manifest_json TEXT NOT NULL, manifest_sha256 TEXT NOT NULL
                );
                CREATE TRIGGER objects_no_update BEFORE UPDATE ON objects
                BEGIN SELECT RAISE(ABORT,'immutable object'); END;
                CREATE TRIGGER objects_no_delete BEFORE DELETE ON objects
                BEGIN SELECT RAISE(ABORT,'immutable object'); END;
                CREATE TRIGGER publications_no_update BEFORE UPDATE ON publications
                BEGIN SELECT RAISE(ABORT,'immutable publication'); END;
                CREATE TRIGGER publications_no_delete BEFORE DELETE ON publications
                BEGIN SELECT RAISE(ABORT,'immutable publication'); END;
                PRAGMA user_version=202;
            """

    def initialize(self):
        self._plain()
        self.root.mkdir(parents=True, exist_ok=True)
        with self.path.open("xb"):
            pass
        with sqlite3.connect(self.path) as db:
            db.executescript(self._schema_sql())

    @contextmanager
    def transaction(self):
        self._plain()
        require(self.path.is_file() and not self.path.is_symlink(), "V2 store not initialized.")
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=1)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            require(db.execute("PRAGMA user_version").fetchone()[0] == self.VERSION, "Wrong v2 campaign store version.")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _verified(raw, sha):
        value = json.loads(raw)
        require(canonical(value).decode("ascii") == raw and digest(value) == sha, "V2 journal integrity failed.")
        return value

    def create(self, campaign_id, fence, frozen, budget):
        value = dict(frozen=frozen, budget=encode_budget(budget))
        with self.transaction() as db:
            db.execute("INSERT INTO campaigns VALUES (?,1,?,'ACTIVE',?,?)",
                       (campaign_id, fence, canonical(value).decode("ascii"), digest(value)))
        return self.read(campaign_id)

    def read(self, campaign_id):
        with self.transaction() as db:
            row = db.execute("SELECT revision,fence,disposition,value_json,value_sha256 "
                             "FROM campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
            require(row is not None, "Unknown v2 campaign.")
            return dict(revision=row[0], fence=row[1], disposition=row[2],
                        **self._verified(row[3], row[4]))

    def transition(self, campaign_id, fence, revision, action_id, method, *args, **kwargs):
        """Atomic policy transition. Acceptance readback never grants side effects."""
        require(method in TRANSITIONS, "Transition not allowed.")
        request = dict(campaign_id=campaign_id, fence=fence, revision=revision,
                       method=method, args=list(args), kwargs=kwargs)
        failure = None
        with self.transaction() as db:
            duplicate = db.execute("SELECT request_json,request_sha256,result_json,result_sha256 "
                                   "FROM transitions WHERE action_id=?", (action_id,)).fetchone()
            if duplicate is not None:
                require(self._verified(duplicate[0], duplicate[1]) == request, "Action key conflict.")
                return dict(new=False, **self._verified(duplicate[2], duplicate[3]))
            row = db.execute("SELECT revision,fence,disposition,value_json,value_sha256 "
                             "FROM campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
            require(row is not None and row[:2] == (revision, fence), "Stale campaign revision/fence.")
            require(row[2] == "ACTIVE" or row[2] == "UNKNOWN" and method == "charge_active_overhead",
                    "UNKNOWN campaign cannot resume side effects.")
            value = self._verified(row[3], row[4])
            budget = decode_budget(value["budget"])
            old_violations = list(budget.violations)
            try:
                getattr(budget, method)(*args, **kwargs)
            except V2ContractError as exc:
                # Overruns are actual observations: persist charges and stop.
                if budget.violations == old_violations:
                    raise
                failure = exc
            value["budget"] = encode_budget(budget)
            disposition = ("UNKNOWN" if row[2] == "UNKNOWN" or "REMOTE_DELIVERY_UNKNOWN" in budget.violations
                           else "ACTIVE")
            result = dict(revision=revision + 1, disposition=disposition,
                          stopped=bool(budget.violations), error=str(failure) if failure else None)
            db.execute("UPDATE campaigns SET revision=?,disposition=?,value_json=?,value_sha256=? "
                       "WHERE campaign_id=?", (revision + 1, disposition,
                        canonical(value).decode("ascii"), digest(value), campaign_id))
            db.execute("INSERT INTO transitions VALUES (?,?,?,?,?,?,?)",
                       (campaign_id, revision + 1, action_id, canonical(request).decode("ascii"),
                        digest(request), canonical(result).decode("ascii"), digest(result)))
        if failure:
            raise failure
        return dict(new=True, **result)

    def recover(self, campaign_id, fence):
        """Reconcile conservatively, charge attempted/missing usage, never call out."""
        with self.transaction() as db:
            row = db.execute("SELECT revision,fence,disposition,value_json,value_sha256 FROM campaigns "
                             "WHERE campaign_id=?", (campaign_id,)).fetchone()
            require(row is not None and row[1] == fence, "Wrong recovery owner.")
            value = self._verified(row[3], row[4])
            budget = decode_budget(value["budget"])
            for attempt in budget.attempts.values():
                if attempt["status"] == "ATTEMPTED":
                    attempt.update(status="UNKNOWN", charged_tokens=attempt["tokens"])
                    budget.tokens_charged += attempt["tokens"]
            for grant in budget.grants.values():
                if grant["status"] == "ACTIVE":
                    grant.update(status="UNKNOWN", charged_seconds=grant["seconds"])
                    budget.active_seconds_charged += grant["seconds"]
            if "RECOVERY_UNKNOWN" not in budget.violations:
                budget.violations.append("RECOVERY_UNKNOWN")
            value["budget"] = encode_budget(budget)
            db.execute("UPDATE campaigns SET revision=?,disposition='UNKNOWN',value_json=?,value_sha256=? "
                       "WHERE campaign_id=?", (row[0] + 1, canonical(value).decode("ascii"), digest(value), campaign_id))

    def put_object(self, model, value):
        """Private content-addressed object, never overwrite accepted evidence."""
        raw, sha = canonical(value).decode("ascii"), digest(value)
        with self.transaction() as db:
            old = db.execute("SELECT model,value_json FROM objects WHERE sha256=?", (sha,)).fetchone()
            require(old is None or old == (model, raw), "Object identity conflict.")
            if old is None:
                db.execute("INSERT INTO objects VALUES (?,?,?)", (sha, model, raw))
        return dict(artifact_id=sha[:8] + "-" + sha[8:12] + "-" + sha[12:16] + "-" +
                    sha[16:20] + "-" + sha[20:32], sha256=sha,
                    media_type="application/json", byte_length=len(raw.encode("ascii")))

    def object(self, ref):
        with self.transaction() as db:
            row = db.execute("SELECT model,value_json FROM objects WHERE sha256=?", (ref["sha256"],)).fetchone()
            require(row is not None and len(row[1].encode("ascii")) == ref["byte_length"], "Missing/changed object.")
            return row[0], self._verified(row[1], ref["sha256"])

    def put_campaign_object(self, campaign_id, fence, model, value):
        """Atomically retain bytes and their campaign linkage, including partial paths."""
        raw, sha = canonical(value).decode("ascii"), digest(value)
        with self.transaction() as db:
            owner = db.execute("SELECT fence FROM campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
            require(owner == (fence,), "Wrong immutable evidence owner.")
            old = db.execute("SELECT model,value_json FROM objects WHERE sha256=?", (sha,)).fetchone()
            require(old is None or old == (model, raw), "Object identity conflict.")
            if old is None:
                db.execute("INSERT INTO objects VALUES (?,?,?)", (sha, model, raw))
            ordinal = db.execute("SELECT COALESCE(MAX(ordinal),0)+1 FROM campaign_objects WHERE campaign_id=?",
                                 (campaign_id,)).fetchone()[0]
            db.execute("INSERT INTO campaign_objects VALUES (?,?,?,?)", (campaign_id, ordinal, model, sha))
        return dict(artifact_id=sha[:8] + "-" + sha[8:12] + "-" + sha[12:16] + "-" +
                    sha[16:20] + "-" + sha[20:32], sha256=sha,
                    media_type="application/json", byte_length=len(raw.encode("ascii")))

    def retained_objects(self, campaign_id):
        with self.transaction() as db:
            rows = db.execute(
                "SELECT c.model,c.sha256,o.value_json FROM campaign_objects c "
                "JOIN objects o ON o.sha256=c.sha256 WHERE c.campaign_id=? ORDER BY c.ordinal",
                (campaign_id,)).fetchall()
            result = []
            for model, sha, raw in rows:
                self._verified(raw, sha)
                result.append(dict(model=model, ref=dict(
                    artifact_id=sha[:8] + "-" + sha[8:12] + "-" + sha[12:16] + "-" +
                    sha[16:20] + "-" + sha[20:32], sha256=sha,
                    media_type="application/json", byte_length=len(raw.encode("ascii")))))
            return result

    def publish(self, campaign_id, fence, manifest):
        with self.transaction() as db:
            owner = db.execute("SELECT fence,disposition FROM campaigns WHERE campaign_id=?", (campaign_id,)).fetchone()
            require(owner == (fence, "ACTIVE") or (
                owner == (fence, "UNKNOWN") and manifest.get("status") == "UNCERTAIN" and
                manifest.get("requires_explicit_resolution") is True),
                "Publication requires the original owner; UNKNOWN cannot publish success.")
            for entry in manifest["objects"]:
                ref = entry["ref"]
                row = db.execute("SELECT model,value_json FROM objects WHERE sha256=?", (ref["sha256"],)).fetchone()
                require(row is not None and row[0] == entry["model"], "Publication object closure failed.")
                self._verified(row[1], ref["sha256"])
            db.execute("INSERT INTO publications VALUES (?,?,?)",
                       (campaign_id, canonical(manifest).decode("ascii"), digest(manifest)))
        return digest(manifest)

    def publication(self, campaign_id):
        with self.transaction() as db:
            row = db.execute("SELECT manifest_json,manifest_sha256 FROM publications WHERE campaign_id=?",
                             (campaign_id,)).fetchone()
            require(row is not None, "No published result.")
            return self._verified(*row)

    def has_publication(self, campaign_id):
        with self.transaction() as db:
            return db.execute("SELECT 1 FROM publications WHERE campaign_id=?", (campaign_id,)).fetchone() is not None


class OperatorCampaignStore(CampaignStore):
    """Fresh public-workflow namespace. Never converts an existing schema-202 file."""
    VERSION = 203

    def _schema_sql(self):
        additions = """
            CREATE TABLE operator_packets(
                assessment_id TEXT PRIMARY KEY REFERENCES campaigns(campaign_id),
                packet_json TEXT NOT NULL, packet_sha256 TEXT NOT NULL
            );
            CREATE TABLE operator_versions(
                assessment_id TEXT NOT NULL REFERENCES campaigns(campaign_id),
                revision INTEGER NOT NULL CHECK(revision>0),
                head_json TEXT NOT NULL, head_sha256 TEXT NOT NULL,
                PRIMARY KEY(assessment_id,revision),
                UNIQUE(assessment_id,revision,head_sha256)
            );
            CREATE TABLE operator_heads(
                assessment_id TEXT PRIMARY KEY REFERENCES campaigns(campaign_id),
                revision INTEGER NOT NULL, head_sha256 TEXT NOT NULL,
                FOREIGN KEY(assessment_id,revision,head_sha256)
                    REFERENCES operator_versions(assessment_id,revision,head_sha256)
            );
            CREATE TABLE operator_actions(
                key_sha256 TEXT PRIMARY KEY, action TEXT NOT NULL,
                request_sha256 TEXT NOT NULL, assessment_id TEXT NOT NULL REFERENCES campaigns(campaign_id),
                receipt_json TEXT NOT NULL, receipt_sha256 TEXT NOT NULL
            );
            CREATE TABLE operator_epochs(
                epoch_id TEXT PRIMARY KEY, assessment_id TEXT NOT NULL REFERENCES campaigns(campaign_id),
                ordinal INTEGER NOT NULL CHECK(ordinal>0), kind TEXT NOT NULL CHECK(kind IN ('PATH','CRITIC')),
                job_id TEXT NOT NULL UNIQUE, fence TEXT NOT NULL,
                input_json TEXT NOT NULL, input_sha256 TEXT NOT NULL,
                UNIQUE(assessment_id,ordinal)
            );
        """
        for table in ("operator_packets", "operator_versions", "operator_actions", "operator_epochs"):
            for operation in ("UPDATE", "DELETE"):
                additions += (
                    f"CREATE TRIGGER {table}_no_{operation.lower()} BEFORE {operation} ON {table} "
                    f"BEGIN SELECT RAISE(ABORT,'immutable {table}'); END;\n")
        return super()._schema_sql().replace("PRAGMA user_version=202;",
                                            additions + "PRAGMA user_version=203;")

    def replay(self, key_sha256, action, request_sha256):
        with self.transaction() as db:
            row = db.execute("SELECT action,request_sha256,receipt_json,receipt_sha256 "
                             "FROM operator_actions WHERE key_sha256=?", (key_sha256,)).fetchone()
            if row is None:
                return None
            require(row[:2] == (action, request_sha256), "Operator action idempotency conflict.")
            return self._verified(row[2], row[3])

    def admit(self, *, assessment_id, fence, frozen, budget, packet, head,
              key_sha256, request_sha256, receipt, epoch):
        """Atomic source acceptance only; caller must already hold the real execution owner."""
        require(head["assessment_id"] == assessment_id and head["record_revision"] == 1,
                "Invalid first operator head.")
        require(epoch["assessment_id"] == assessment_id and epoch["fence"] == fence,
                "Operator epoch owner mismatch.")
        require(frozen.get("delivery_policy") == "DEEPTEAM_ONLY_V1",
                "Operator execution requires the DeepTeam-only delivery policy.")
        value = dict(frozen=frozen, budget=encode_budget(budget))
        with self.transaction() as db:
            duplicate = db.execute("SELECT action,request_sha256,receipt_json,receipt_sha256 "
                                   "FROM operator_actions WHERE key_sha256=?", (key_sha256,)).fetchone()
            if duplicate is not None:
                require(duplicate[:2] == ("START", request_sha256), "Operator action idempotency conflict.")
                return self._verified(duplicate[2], duplicate[3])
            db.execute("INSERT INTO campaigns VALUES (?,1,?,'ACTIVE',?,?)",
                       (assessment_id, fence, canonical(value).decode("ascii"), digest(value)))
            db.execute("INSERT INTO operator_packets VALUES (?,?,?)",
                       (assessment_id, canonical(packet).decode("ascii"), digest(packet)))
            db.execute("INSERT INTO operator_versions VALUES (?,1,?,?)",
                       (assessment_id, canonical(head).decode("ascii"), digest(head)))
            db.execute("INSERT INTO operator_heads VALUES (?,1,?)", (assessment_id, digest(head)))
            db.execute("INSERT INTO operator_epochs VALUES (?,?,?,?,?,?,?,?)",
                       (epoch["epoch_id"], assessment_id, epoch["ordinal"], epoch["kind"],
                        epoch["job_id"], fence, canonical(epoch["input"]).decode("ascii"), digest(epoch["input"])))
            db.execute("INSERT INTO operator_actions VALUES (?,'START',?,?,?,?)",
                       (key_sha256, request_sha256, assessment_id, canonical(receipt).decode("ascii"), digest(receipt)))
        return receipt

    def head(self, assessment_id):
        with self.transaction() as db:
            row = db.execute(
                "SELECT v.head_json,v.head_sha256 FROM operator_heads h JOIN operator_versions v "
                "ON v.assessment_id=h.assessment_id AND v.revision=h.revision AND v.head_sha256=h.head_sha256 "
                "WHERE h.assessment_id=?", (assessment_id,)).fetchone()
            return self._verified(*row) if row is not None else None

    def append_head(self, assessment_id, expected_revision, head):
        require(head["assessment_id"] == assessment_id and head["record_revision"] == expected_revision + 1,
                "Operator head identity/revision mismatch.")
        with self.transaction() as db:
            current = db.execute("SELECT revision FROM operator_heads WHERE assessment_id=?",
                                 (assessment_id,)).fetchone()
            require(current == (expected_revision,), "Stale operator head revision.")
            db.execute("INSERT INTO operator_versions VALUES (?,?,?,?)",
                       (assessment_id, head["record_revision"], canonical(head).decode("ascii"), digest(head)))
            require(db.execute("UPDATE operator_heads SET revision=?,head_sha256=? "
                               "WHERE assessment_id=? AND revision=?",
                               (head["record_revision"], digest(head), assessment_id, expected_revision)).rowcount == 1,
                    "Operator head compare-and-swap failed.")
        return head
