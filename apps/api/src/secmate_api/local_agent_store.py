"""New universal schema-1 stores. Never migrates or opens legacy databases.

Construction/reads do not initialize anything. The caller supplies an authorized
root; this module has no configuration, dotenv or credential recovery imports.
"""

from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import threading
import shutil
from time import monotonic
from itertools import chain


class LocalStoreError(Exception):
    def __init__(self):
        super().__init__("Universal storage is unavailable.")


REGISTRY = (
    """CREATE TABLE registrations (
 id TEXT PRIMARY KEY,
 protocol TEXT NOT NULL CHECK(protocol='secmate-local-agent-http-v1'),
 name TEXT NOT NULL, description TEXT,
 endpoint_url TEXT NOT NULL UNIQUE,
 connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
)""",
    """CREATE TABLE credentials (
 registration_id TEXT PRIMARY KEY REFERENCES registrations(id),
 secret_format TEXT NOT NULL CHECK(secret_format='windows-dpapi-user-v1'),
 ciphertext BLOB NOT NULL,
 credential_state TEXT NOT NULL CHECK(credential_state IN ('STORED','UNAVAILABLE'))
)""",
    """CREATE TABLE checks (
 registration_id TEXT PRIMARY KEY REFERENCES registrations(id),
 connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
 policy_sha256 TEXT NOT NULL CHECK(length(policy_sha256)=64),
 checked_at TEXT NOT NULL,
 outcome TEXT NOT NULL CHECK(outcome IN ('CONNECTED','FAILED')),
 error_json TEXT, metadata_json TEXT,
 CHECK((outcome='CONNECTED' AND error_json IS NULL AND metadata_json IS NOT NULL)
    OR (outcome='FAILED' AND error_json IS NOT NULL AND metadata_json IS NULL))
)""",
    "CREATE INDEX registrations_page ON registrations(created_at,id)",
)

REVIEWS = (
    """CREATE TABLE review_events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT,
 event_id TEXT NOT NULL UNIQUE,
 registration_id TEXT NOT NULL,
 connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
 agent_id TEXT NOT NULL,
 manifest_sha256 TEXT NOT NULL CHECK(length(manifest_sha256)=64),
 spec_sha256 TEXT NOT NULL CHECK(length(spec_sha256)=64),
 policy_sha256 TEXT NOT NULL CHECK(length(policy_sha256)=64),
 configuration_sha256 TEXT NOT NULL CHECK(length(configuration_sha256)=64),
 action TEXT NOT NULL CHECK(action IN ('APPROVE','REVOKE')),
 created_at TEXT NOT NULL,
 previous_event_sha256 TEXT,
 event_json TEXT NOT NULL,
 event_sha256 TEXT NOT NULL UNIQUE CHECK(length(event_sha256)=64),
 CHECK(previous_event_sha256 IS NULL OR length(previous_event_sha256)=64)
)""",
    "CREATE INDEX review_latest ON review_events(registration_id,sequence DESC)",
    """CREATE TRIGGER review_no_update BEFORE UPDATE ON review_events
 BEGIN SELECT RAISE(ABORT,'immutable review event'); END""",
    """CREATE TRIGGER review_no_delete BEFORE DELETE ON review_events
 BEGIN SELECT RAISE(ABORT,'immutable review event'); END""",
)

RETIREMENT = (
    """CREATE TABLE retirements (
 legacy_registration_id TEXT PRIMARY KEY,
 connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
 canonical_endpoint TEXT NOT NULL,
 created_at TEXT NOT NULL,
 disposition TEXT NOT NULL CHECK(disposition='HARBOR_V1_RETIRED'),
 record_json TEXT NOT NULL,
 record_sha256 TEXT NOT NULL UNIQUE CHECK(length(record_sha256)=64)
)""",
    "CREATE INDEX retired_endpoint ON retirements(canonical_endpoint)",
    """CREATE TRIGGER retirement_no_update BEFORE UPDATE ON retirements
 BEGIN SELECT RAISE(ABORT,'immutable retirement'); END""",
    """CREATE TRIGGER retirement_no_delete BEFORE DELETE ON retirements
 BEGIN SELECT RAISE(ABORT,'immutable retirement'); END""",
)

ASSESSMENTS = (
    """CREATE TABLE assessments (
 assessment_id TEXT PRIMARY KEY,
 registration_id TEXT NOT NULL,
 connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
 created_at TEXT NOT NULL,
 record_revision INTEGER NOT NULL CHECK(record_revision>=1),
 view_json TEXT NOT NULL,
 view_sha256 TEXT NOT NULL CHECK(length(view_sha256)=64),
 owner_job_id TEXT,
 owner_fence INTEGER,
 CHECK((owner_job_id IS NULL AND owner_fence IS NULL)
    OR (owner_job_id IS NOT NULL AND owner_fence>=1))
)""",
    "CREATE INDEX assessments_page ON assessments(created_at,assessment_id)",
    """CREATE TABLE artifacts (
 assessment_id TEXT NOT NULL REFERENCES assessments(assessment_id),
 role TEXT NOT NULL CHECK(role IN
  ('SPEC','GENERATION','CAPTURE','JUDGE_INPUT','JUDGMENT','CHECKPOINT')),
 ordinal INTEGER NOT NULL CHECK(ordinal>=0),
 sha256 TEXT NOT NULL CHECK(length(sha256)=64),
 byte_length INTEGER NOT NULL CHECK(byte_length>=0),
 PRIMARY KEY(assessment_id,role,ordinal),
 CHECK(role='CHECKPOINT' OR ordinal=0)
)""",
    """CREATE TABLE reservations (
 assessment_id TEXT PRIMARY KEY REFERENCES assessments(assessment_id),
 reserved_bytes INTEGER NOT NULL CHECK(reserved_bytes>=0),
 committed_bytes INTEGER NOT NULL CHECK(committed_bytes>=0),
 downstream_reserved_bytes INTEGER NOT NULL CHECK(downstream_reserved_bytes>=0),
 CHECK(committed_bytes<=reserved_bytes),
 CHECK(downstream_reserved_bytes<=reserved_bytes)
)""",
    """CREATE TRIGGER artifacts_no_update BEFORE UPDATE ON artifacts
 BEGIN SELECT RAISE(ABORT,'immutable artifact'); END""",
    """CREATE TRIGGER artifacts_no_delete BEFORE DELETE ON artifacts
 BEGIN SELECT RAISE(ABORT,'immutable artifact'); END""",
    """CREATE TABLE controller_receipts (
 receipt_id TEXT PRIMARY KEY,
 job_id TEXT NOT NULL,
 fence INTEGER NOT NULL CHECK(fence>=1),
 assessment_id TEXT NOT NULL REFERENCES assessments(assessment_id),
 phase TEXT NOT NULL CHECK(phase IN ('ACCEPTANCE','UPDATE','TARGET_CAPTURE','PUBLICATION')),
 intent_json TEXT NOT NULL,
 view_json TEXT NOT NULL,
 view_sha256 TEXT NOT NULL CHECK(length(view_sha256)=64)
)""",
    "CREATE INDEX receipt_lookup ON controller_receipts(job_id,phase)",
    """CREATE TRIGGER receipts_no_update BEFORE UPDATE ON controller_receipts
 BEGIN SELECT RAISE(ABORT,'immutable controller receipt'); END""",
    """CREATE TRIGGER receipts_no_delete BEFORE DELETE ON controller_receipts
 BEGIN SELECT RAISE(ABORT,'immutable controller receipt'); END""",
)

SCHEMAS = {
    "admissions-v2": ("local-agent-v2-admissions", "admissions.sqlite3", (
        "CREATE TABLE admission_packets(assessment_id TEXT PRIMARY KEY,admission_id TEXT NOT NULL UNIQUE,"
        "registration_id TEXT NOT NULL,request_sha256 TEXT NOT NULL,packet_json TEXT NOT NULL,packet_sha256 TEXT NOT NULL,"
        "budget_json TEXT NOT NULL,budget_sha256 TEXT NOT NULL)",
        "CREATE TABLE admission_versions(assessment_id TEXT NOT NULL REFERENCES admission_packets(assessment_id),"
        "revision INTEGER NOT NULL CHECK(revision>=1),head_json TEXT NOT NULL,head_sha256 TEXT NOT NULL,"
        "PRIMARY KEY(assessment_id,revision))",
        "CREATE TABLE admission_heads(assessment_id TEXT PRIMARY KEY,revision INTEGER NOT NULL,head_sha256 TEXT NOT NULL,"
        "FOREIGN KEY(assessment_id,revision) REFERENCES admission_versions(assessment_id,revision))",
        "CREATE TABLE admission_actions(key_sha256 TEXT PRIMARY KEY,request_sha256 TEXT NOT NULL,"
        "assessment_id TEXT NOT NULL UNIQUE REFERENCES admission_packets(assessment_id),"
        "receipt_json TEXT NOT NULL,receipt_sha256 TEXT NOT NULL)",
        "CREATE TRIGGER packets_no_update BEFORE UPDATE ON admission_packets BEGIN SELECT RAISE(ABORT,'immutable packet'); END",
        "CREATE TRIGGER packets_no_delete BEFORE DELETE ON admission_packets BEGIN SELECT RAISE(ABORT,'immutable packet'); END",
        "CREATE TRIGGER versions_no_update BEFORE UPDATE ON admission_versions BEGIN SELECT RAISE(ABORT,'immutable head revision'); END",
        "CREATE TRIGGER versions_no_delete BEFORE DELETE ON admission_versions BEGIN SELECT RAISE(ABORT,'immutable head revision'); END",
        "CREATE TRIGGER actions_no_update BEFORE UPDATE ON admission_actions BEGIN SELECT RAISE(ABORT,'immutable receipt'); END",
        "CREATE TRIGGER actions_no_delete BEFORE DELETE ON admission_actions BEGIN SELECT RAISE(ABORT,'immutable receipt'); END",
        "CREATE TRIGGER heads_no_delete BEFORE DELETE ON admission_heads BEGIN SELECT RAISE(ABORT,'retained head pointer'); END",
    )),
    "registry-v2": ("local-agent-v2-registrations", "registry.sqlite3",
        tuple(sql.replace("secmate-local-agent-http-v1", "secmate-local-agent-http-v2") for sql in REGISTRY)),
    "contexts-v2": ("local-agent-v2-contexts", "contexts.sqlite3", (
        "CREATE TABLE approvals(sequence INTEGER PRIMARY KEY AUTOINCREMENT,registration_id TEXT NOT NULL,"
        "approval_json TEXT NOT NULL,approval_sha256 TEXT NOT NULL UNIQUE,"
        "manifest_json TEXT NOT NULL,context_json TEXT NOT NULL)",
        "CREATE INDEX approval_registration ON approvals(registration_id,sequence)",
        "CREATE TRIGGER approvals_no_update BEFORE UPDATE ON approvals BEGIN SELECT RAISE(ABORT,'immutable approval'); END",
        "CREATE TRIGGER approvals_no_delete BEFORE DELETE ON approvals BEGIN SELECT RAISE(ABORT,'immutable approval'); END",
    )),
    "registry": ("local-agent-registrations", "registry.sqlite3", REGISTRY),
    "reviews": ("local-agent-owner-reviews", "reviews.sqlite3", REVIEWS),
    "contexts": ("local-agent-context-reviews", "contexts.sqlite3",
                 tuple(sql.replace("spec_sha256", "target_context_sha256") for sql in REVIEWS)),
    "retirement": ("local-agent-retirement", "dispositions.sqlite3", RETIREMENT),
    "assessments": ("local-agent-assessments", "assessments.sqlite3", ASSESSMENTS),
}


def schema_signature(connection):
    return tuple(connection.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master "
        "WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
    ).fetchall())


class Store:
    """Explicit initialize; fail closed after missing/corrupt store, no repair."""

    def __init__(self, data_root, kind):
        directory, filename, ddl = SCHEMAS[kind]
        self.directory = Path(data_root) / directory
        self.path = self.directory / filename
        self.ddl = ddl
        self.kind = kind
        self._lock = threading.RLock()
        with closing(sqlite3.connect(":memory:")) as template:
            for statement in ddl:
                template.execute(statement)
            self.expected = schema_signature(template)

    def write_budget(self):
        if self.kind=="assessments":
            return  # Assessment repository uses its explicit per-run reservation.
        data_root = self.directory.parent
        total = 0
        for name in ("local-agent-v2-admissions","local-agent-v2-registrations","local-agent-v2-contexts",
                     "local-agent-registrations","local-agent-owner-reviews","local-agent-context-reviews","local-agent-retirement","local-agent-purged",
                     "local-agent-assessments","connected-assessments","connected-targets","deepteam-runs"):
            root = data_root/name
            if not root.exists():
                continue
            for path in chain((root,),root.rglob("*")):
                info = path.lstat()
                if path.is_symlink() or getattr(info,"st_file_attributes",0)&0x400:
                    raise LocalStoreError()
                if path.is_file():
                    total += info.st_size
        outstanding = 0
        assessment_root = data_root/"local-agent-assessments"
        if assessment_root.exists():
            repository = Store(data_root,"assessments")
            with repository.connection() as connection:
                outstanding = connection.execute("SELECT COALESCE(SUM(reserved_bytes-committed_bytes),0) FROM reservations").fetchone()[0]
        ancestor = data_root
        while not ancestor.exists():
            ancestor = ancestor.parent
        allowance = 1024*1024  # Conservative bounded transaction/WAL/declaration headroom.
        if (total+outstanding+allowance>1024*1024*1024
            or shutil.disk_usage(ancestor).free<outstanding+allowance+512*1024*1024):
            raise LocalStoreError()

    def validate(self, connection):
        if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise LocalStoreError()
        if schema_signature(connection) != self.expected:
            raise LocalStoreError()
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise LocalStoreError()

    def initialize(self):
        with self._lock:
            # Directory existence without a valid store is not a fresh install.
            if self.directory.exists():
                with self.connection():
                    return
            try:
                self.write_budget()
                self.directory.mkdir(parents=True, exist_ok=False)
                with closing(sqlite3.connect(self.path, timeout=0.1)) as connection:
                    connection.execute("PRAGMA foreign_keys=ON")
                    connection.execute("PRAGMA journal_mode=WAL")
                    connection.execute("PRAGMA synchronous=FULL")
                    connection.execute("BEGIN EXCLUSIVE")
                    for statement in self.ddl:
                        connection.execute(statement)
                    connection.execute("PRAGMA user_version=1")
                    connection.commit()
                with self.connection():
                    pass
            except (OSError, sqlite3.Error):
                # Preserve failed initialization evidence; never delete/recreate.
                raise LocalStoreError() from None

    @contextmanager
    def _coordination(self, deadline):
        acquired = self._lock.acquire() if deadline is None else self._lock.acquire(
            timeout=max(0, min(.05, deadline - monotonic())))
        if not acquired:
            raise LocalStoreError()
        try:
            yield
        finally:
            self._lock.release()

    @contextmanager
    def connection(self, *, write=False, deadline=None):
        connection = None
        with self._coordination(deadline):
            try:
                if not self.path.is_file() or self.path.is_symlink() or self.directory.is_symlink():
                    raise LocalStoreError()
                if write:
                    self.write_budget()
                uri = self.path.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro")
                if deadline is not None and monotonic() >= deadline:
                    raise LocalStoreError()
                wait_ms = 100 if deadline is None else max(0, min(50, int((deadline - monotonic()) * 1000)))
                connection = sqlite3.connect(uri, uri=True, timeout=wait_ms / 1000)
                connection.execute("PRAGMA foreign_keys=ON")
                connection.execute(f"PRAGMA busy_timeout={wait_ms}")
                if deadline is not None:
                    connection.set_progress_handler(lambda: int(monotonic() >= deadline), 1000)
                if write:
                    connection.execute("PRAGMA synchronous=FULL")
                self.validate(connection)
                if deadline is not None and monotonic() >= deadline:
                    raise LocalStoreError()
                connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield connection
                if write:
                    connection.commit()
            except (sqlite3.Error, OSError):
                if connection:
                    connection.rollback()
                raise LocalStoreError() from None
            finally:
                if connection:
                    connection.close()
