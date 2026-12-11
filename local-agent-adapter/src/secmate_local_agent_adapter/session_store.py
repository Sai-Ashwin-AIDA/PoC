"""Explicit-root durable v2 intent journal. Never opens an operational default."""

from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

from .contracts import canonical, digest


class JournalConflict(ValueError):
    pass


class SessionStore:
    """Single owner, write-ahead intents and immutable accepted receipts.

    Construction does not initialize storage. Recovery marks incomplete intents
    UNKNOWN; it never invokes a binding or manufactures a settled receipt.
    """

    def __init__(self, root):
        self.root = Path(root)
        if not self.root.is_absolute() or ".." in self.root.parts:
            raise ValueError("An explicit absolute journal root is required.")
        self.path = self.root / "sessions-v2.sqlite3"

    def _plain(self):
        for path in (self.root, *self.root.parents):
            if path.exists() and (path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400):
                raise ValueError("Journal reparse boundary rejected.")

    def initialize(self):
        self._plain()
        self.root.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            raise JournalConflict("Journal already exists; never replace it.")
        # Exclusive creation prevents silently opening/reinitializing another store.
        with self.path.open("xb"):
            pass
        with sqlite3.connect(self.path) as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                PRAGMA synchronous=FULL;
                CREATE TABLE owner (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    owner_json TEXT NOT NULL, disposition TEXT NOT NULL
                    CHECK(disposition IN ('ACTIVE','UNKNOWN','CLOSED'))
                );
                CREATE TABLE operations (
                    operation_id TEXT PRIMARY KEY,
                    request_sha256 TEXT NOT NULL, request_json TEXT NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('INTENT','ACCEPTED','COMPLETED','FAILED','UNKNOWN')),
                    receipt_json TEXT, receipt_sha256 TEXT
                );
                CREATE TABLE events (
                    sequence INTEGER PRIMARY KEY,
                    operation_id TEXT NOT NULL REFERENCES operations(operation_id),
                    payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL
                );
                CREATE TABLE session_heads (
                    session_id TEXT PRIMARY KEY,
                    revision INTEGER NOT NULL CHECK(revision>=1),
                    head_json TEXT NOT NULL, head_sha256 TEXT NOT NULL
                );
                CREATE TABLE active_turn (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    session_id TEXT NOT NULL REFERENCES session_heads(session_id),
                    turn_id TEXT NOT NULL UNIQUE
                );
                CREATE TABLE reservations (
                    session_id TEXT PRIMARY KEY,
                    journal_bytes INTEGER NOT NULL CHECK(journal_bytes>0),
                    evidence_bytes INTEGER NOT NULL CHECK(evidence_bytes>0),
                    receipts INTEGER NOT NULL CHECK(receipts>0)
                );
                CREATE TABLE storage_policy(
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    maximum_bytes INTEGER NOT NULL, cleanup_bytes INTEGER NOT NULL
                );
                INSERT INTO storage_policy VALUES(1,67108864,2097152);
                CREATE TRIGGER receipt_immutable BEFORE UPDATE ON operations
                WHEN OLD.receipt_json IS NOT NULL AND
                    (NEW.receipt_json IS NOT OLD.receipt_json OR NEW.receipt_sha256 IS NOT OLD.receipt_sha256)
                BEGIN SELECT RAISE(ABORT,'immutable receipt'); END;
                CREATE TRIGGER operations_no_delete BEFORE DELETE ON operations
                BEGIN SELECT RAISE(ABORT,'immutable intent'); END;
                CREATE TRIGGER events_no_update BEFORE UPDATE ON events
                BEGIN SELECT RAISE(ABORT,'immutable event'); END;
                CREATE TRIGGER events_no_delete BEFORE DELETE ON events
                BEGIN SELECT RAISE(ABORT,'immutable event'); END;
                PRAGMA user_version=4;
            """)

    @contextmanager
    def transaction(self, *, cleanup=False):
        self._plain()
        if not self.path.is_file() or self.path.is_symlink():
            raise JournalConflict("Journal is not initialized.")
        for path in (self.path, Path(str(self.path) + "-wal"), Path(str(self.path) + "-shm")):
            if path.exists() and (path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400):
                raise JournalConflict("Journal file reparse boundary rejected.")
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=1)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("PRAGMA cache_size=-65536")
            db.execute("PRAGMA cache_spill=OFF")
            if db.execute("PRAGMA user_version").fetchone()[0] != 4:
                raise JournalConflict("Wrong journal version.")
            # No append may grow an old, reader-pinned WAL without capacity.
            # A failed checkpoint is not permission to delete/rebuild the log.
            checkpoint = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if checkpoint[0]:
                raise JournalConflict("Journal checkpoint is reader-pinned; no unbounded WAL growth.")
            db.execute("BEGIN IMMEDIATE")
            maximum, headroom = db.execute("SELECT maximum_bytes,cleanup_bytes FROM storage_policy").fetchone()
            allowance = maximum - (0 if cleanup else headroom)
            page_size = db.execute("PRAGMA page_size").fetchone()[0]
            # Reserve DB + a full dirty-page WAL + another full-page safety pool
            # and SHM overhead. Disabled spilling keeps each dirty page in memory.
            page_cap = (allowance - 65536) // (3 * page_size)
            if page_cap < db.execute("PRAGMA page_count").fetchone()[0]:
                raise JournalConflict("Physical journal capacity exhausted.")
            db.execute(f"PRAGMA max_page_count={page_cap}")
            yield db
            maximum, headroom = db.execute("SELECT maximum_bytes,cleanup_bytes FROM storage_policy").fetchone()
            allowance = maximum - (0 if cleanup else headroom)
            if db.execute("PRAGMA page_count").fetchone()[0] * 3 * page_size + 65536 > allowance:
                raise JournalConflict("Lower physical journal limit cannot be honored.")
            actual = sum(path.stat().st_size for path in (
                self.path, Path(str(self.path) + "-wal"), Path(str(self.path) + "-shm")) if path.exists())
            if actual + db.execute("PRAGMA page_count").fetchone()[0] * page_size > allowance:
                raise JournalConflict("Physical journal/WAL reservation exhausted.")
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def intent(self, request, *, receipt_capacity=4096, reservation=None):
        """Commit before prepare/invoke. Duplicate intent is readback, never permission."""
        if type(receipt_capacity) is not int or not 1 <= receipt_capacity <= 4096:
            raise ValueError("Invalid receipt capacity.")
        operation_id = request["operation_id"]
        raw, sha = canonical(request).decode("ascii"), digest(request)
        owner = canonical(request["owner"]).decode("ascii")
        with self.transaction(cleanup=request.get("kind") == "LIFECYCLE_ACTION") as db:
            existing = db.execute(
                "SELECT request_sha256,state,receipt_json FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
            if existing:
                if existing[0] != sha:
                    raise JournalConflict("Operation ID is bound to different bytes.")
                if existing[2] is not None:
                    receipt = json.loads(existing[2])
                    saved = db.execute("SELECT receipt_sha256 FROM operations WHERE operation_id=?",
                                       (operation_id,)).fetchone()[0]
                    if digest(receipt) != saved or canonical(receipt).decode("ascii") != existing[2]:
                        raise JournalConflict("Immutable receipt integrity failed.")
                return dict(new=False, state=existing[1],
                            receipt=json.loads(existing[2]) if existing[2] else None)
            if "submission_id" in request:
                for (previous_raw,) in db.execute("SELECT request_json FROM operations"):
                    previous = json.loads(previous_raw)
                    if previous.get("submission_id") == request["submission_id"]:
                        raise JournalConflict("Submission ID is immutable across operation IDs.")
            held = db.execute("SELECT owner_json,disposition FROM owner WHERE singleton=1").fetchone()
            cleanup = request.get("kind") == "LIFECYCLE_ACTION"
            if held and held[1] != "CLOSED" and (held[0] != owner or held[1] == "UNKNOWN" and not cleanup):
                raise JournalConflict("Another or uncertain owner holds the journal.")
            if db.execute("SELECT COUNT(*) FROM operations").fetchone()[0] >= receipt_capacity:
                raise JournalConflict("Receipt capacity exhausted; no eviction or replay.")
            if reservation is not None:
                self._reserve(db, **reservation)
            if not held:
                db.execute("INSERT INTO owner VALUES (1,?,'ACTIVE')", (owner,))
            elif held[1] == "CLOSED":
                db.execute("UPDATE owner SET owner_json=?,disposition='ACTIVE' WHERE singleton=1", (owner,))
            db.execute("INSERT INTO operations VALUES (?,?,?,'INTENT',NULL,NULL)", (operation_id, sha, raw))
            return dict(new=True, state="INTENT", receipt=None)

    def accept(self, operation_id, receipt):
        raw, sha = canonical(receipt).decode("ascii"), digest(receipt)
        with self.transaction(cleanup=receipt.get("kind") == "ACTION_RECEIPT") as db:
            row = db.execute("SELECT state,receipt_json,request_sha256 FROM operations WHERE operation_id=?",
                             (operation_id,)).fetchone()
            if row is None:
                raise JournalConflict("No committed intent.")
            if receipt["operation_id"] != operation_id or receipt["request_sha256"] != row[2]:
                raise JournalConflict("Receipt does not bind the committed request.")
            if row[1] is not None:
                if row[1] != raw:
                    raise JournalConflict("Accepted receipt cannot change.")
                return
            if row[0] != "INTENT":
                raise JournalConflict("Uncertain intent cannot be accepted by recovery.")
            db.execute("UPDATE operations SET state='ACCEPTED',receipt_json=?,receipt_sha256=? WHERE operation_id=?",
                       (raw, sha, operation_id))

    def append(self, operation_id, payload, *, state):
        if state not in {"ACCEPTED", "COMPLETED", "FAILED", "UNKNOWN"}:
            raise ValueError("Invalid journal state.")
        raw = canonical(payload).decode("ascii")
        cleanup = state == "UNKNOWN" or payload.get("kind") == "SESSION_SNAPSHOT" and payload.get("session_closed") is True
        with self.transaction(cleanup=cleanup) as db:
            row = db.execute("SELECT state FROM operations WHERE operation_id=?", (operation_id,)).fetchone()
            if not row or row[0] in {"COMPLETED", "FAILED", "UNKNOWN"}:
                raise JournalConflict("Terminal/uncertain operation cannot advance.")
            db.execute("INSERT INTO events(operation_id,payload_json,payload_sha256) VALUES (?,?,?)",
                       (operation_id, raw, digest(payload)))
            db.execute("UPDATE operations SET state=? WHERE operation_id=?", (state, operation_id))
            if state == "UNKNOWN":
                db.execute("UPDATE owner SET disposition='UNKNOWN' WHERE singleton=1")

    def recover(self):
        """Conservative crash reconciliation, with no binding/transport callback."""
        with self.transaction(cleanup=True) as db:
            count = db.execute("SELECT COUNT(*) FROM operations WHERE state IN ('INTENT','ACCEPTED')").fetchone()[0]
            db.execute("UPDATE operations SET state='UNKNOWN' WHERE state IN ('INTENT','ACCEPTED')")
            # An owner can have an idle native session even with no active turn.
            db.execute("UPDATE owner SET disposition='UNKNOWN' WHERE disposition='ACTIVE'")
            for session_id, raw, sha in db.execute(
                "SELECT session_id,head_json,head_sha256 FROM session_heads"
            ).fetchall():
                head = json.loads(raw)
                if canonical(head).decode("ascii") != raw or digest(head) != sha:
                    raise JournalConflict("Session head integrity failed during recovery.")
                if head.get("session_closed") is False:
                    head.update(revision=head["revision"] + 1, state="UNCERTAIN",
                                remote_disposition="UNKNOWN", cleanup_status="UNKNOWN",
                                idle_expires_at=None)
                    db.execute("UPDATE session_heads SET revision=?,head_json=?,head_sha256=? WHERE session_id=?",
                               (head["revision"], canonical(head).decode("ascii"), digest(head), session_id))
            return count

    def operation(self, operation_id):
        """Verified durable readback; never an invocation grant."""
        with self.transaction(cleanup=True) as db:
            row = db.execute(
                "SELECT request_json,request_sha256,state,receipt_json,receipt_sha256 "
                "FROM operations WHERE operation_id=?", (operation_id,)
            ).fetchone()
            if row is None:
                return None
            request = json.loads(row[0])
            if canonical(request).decode("ascii") != row[0] or digest(request) != row[1]:
                raise JournalConflict("Operation request integrity failed.")
            receipt = json.loads(row[3]) if row[3] is not None else None
            if receipt is not None and (
                canonical(receipt).decode("ascii") != row[3] or digest(receipt) != row[4]
            ):
                raise JournalConflict("Operation receipt integrity failed.")
            events = []
            for raw, sha in db.execute(
                "SELECT payload_json,payload_sha256 FROM events WHERE operation_id=? ORDER BY sequence",
                (operation_id,),
            ):
                event = json.loads(raw)
                if canonical(event).decode("ascii") != raw or digest(event) != sha:
                    raise JournalConflict("Operation event integrity failed.")
                events.append(event)
            return dict(request=request, request_sha256=row[1], state=row[2],
                        receipt=receipt, events=events)

    def heads(self):
        with self.transaction(cleanup=True) as db:
            identities = [row[0] for row in db.execute("SELECT session_id FROM session_heads")]
        return [self.head(identity) for identity in identities]

    def reserve(self, session_id, *, journal_bytes, evidence_bytes, limits):
        """Retained worst-case capacity; never released while receipts are retained."""
        if min(journal_bytes, evidence_bytes) <= 0:
            raise ValueError("Reservation must be positive.")
        with self.transaction() as db:
            self._reserve(db, session_id=session_id, journal_bytes=journal_bytes,
                          evidence_bytes=evidence_bytes, limits=limits)

    def _reserve(self, db, *, session_id, journal_bytes, evidence_bytes, limits):
        retained = db.execute(
            "SELECT h.head_json,h.head_sha256 FROM reservations r LEFT JOIN session_heads h ON h.session_id=r.session_id"
        ).fetchall()
        for raw, sha in retained:
            if raw is not None and (canonical(json.loads(raw)).decode("ascii") != raw or digest(json.loads(raw)) != sha):
                raise JournalConflict("Session reservation head integrity failed.")
        if sum(raw is None or not json.loads(raw)["session_closed"] for raw, sha in retained) >= limits.max_sessions_per_owner:
            raise JournalConflict("Durable open-session capacity exhausted; no concurrent prepare.")
        used = db.execute(
                "SELECT COALESCE(SUM(journal_bytes),0),COALESCE(SUM(evidence_bytes),0),"
                "COALESCE(SUM(receipts),0) FROM reservations"
            ).fetchone()
        if used[0] + journal_bytes > limits.journal_bytes - limits.cleanup_headroom_bytes:
            raise JournalConflict("Journal reservation exhausted.")
        if used[1] + evidence_bytes > limits.retained_evidence_bytes:
            raise JournalConflict("Retained evidence reservation exhausted.")
        receipts = limits.max_turns_per_session * 2 + 3
        if used[2] + receipts > limits.retained_operation_receipts:
            raise JournalConflict("Receipt reservation lacks cleanup headroom.")
        db.execute("INSERT INTO reservations VALUES (?,?,?,?)",
                       (session_id, journal_bytes, evidence_bytes, receipts))
        maximum, cleanup = db.execute("SELECT maximum_bytes,cleanup_bytes FROM storage_policy").fetchone()
        maximum = min(maximum, limits.journal_bytes)
        cleanup = max(cleanup, limits.cleanup_headroom_bytes) if used[0] else limits.cleanup_headroom_bytes
        physical = sum(path.stat().st_size for path in (
                self.path, Path(str(self.path) + "-wal"), Path(str(self.path) + "-shm")) if path.exists())
        if physical * 3 + cleanup > maximum:
            raise JournalConflict("Physical storage cannot honor the lower journal limit.")
        db.execute("UPDATE storage_policy SET maximum_bytes=?,cleanup_bytes=? WHERE singleton=1",
                       (maximum, cleanup))

    def settle_owner(self):
        with self.transaction(cleanup=True) as db:
            require_pending = db.execute(
                "SELECT COUNT(*) FROM operations WHERE state IN ('INTENT','ACCEPTED','UNKNOWN')"
            ).fetchone()[0]
            if require_pending or db.execute("SELECT COUNT(*) FROM active_turn").fetchone()[0]:
                raise JournalConflict("Unsettled native ownership cannot be released.")
            for raw, sha in db.execute("SELECT head_json,head_sha256 FROM session_heads"):
                head = json.loads(raw)
                if canonical(head).decode("ascii") != raw or digest(head) != sha:
                    raise JournalConflict("Session integrity failed before owner settlement.")
                if not head.get("session_closed") or head.get("remote_disposition") != "SETTLED":
                    return False
            db.execute("UPDATE owner SET disposition='CLOSED' WHERE singleton=1 AND disposition='ACTIVE'")
            return True

    def head(self, session_id):
        with self.transaction(cleanup=True) as db:
            row = db.execute("SELECT revision,head_json,head_sha256 FROM session_heads WHERE session_id=?",
                             (session_id,)).fetchone()
            if row is None:
                return None
            value = json.loads(row[1])
            if digest(value) != row[2] or value["revision"] != row[0] or canonical(value).decode("ascii") != row[1]:
                raise JournalConflict("Session head integrity failed.")
            return value

    def save_head(self, session_id, value, *, expected_revision, active_turn_id=None):
        """Compare-and-swap session state and the adapter-wide native-turn slot."""
        raw = canonical(value).decode("ascii")
        with self.transaction(cleanup=value.get("state") in {"CLOSING", "CLOSED", "EXPIRED", "UNCERTAIN"}) as db:
            old = db.execute("SELECT revision FROM session_heads WHERE session_id=?", (session_id,)).fetchone()
            if (old[0] if old else 0) != expected_revision or value["revision"] != expected_revision + 1:
                raise JournalConflict("Session revision conflict.")
            active = db.execute("SELECT session_id,turn_id FROM active_turn WHERE singleton=1").fetchone()
            if active_turn_id is not None and active and active != (session_id, active_turn_id):
                raise JournalConflict("Another native turn is active; no queue.")
            if old:
                db.execute("UPDATE session_heads SET revision=?,head_json=?,head_sha256=? WHERE session_id=?",
                           (value["revision"], raw, digest(value), session_id))
            else:
                db.execute("INSERT INTO session_heads VALUES (?,?,?,?)",
                           (session_id, value["revision"], raw, digest(value)))
            if active_turn_id is not None and active is None:
                db.execute("INSERT INTO active_turn VALUES (1,?,?)", (session_id, active_turn_id))
            elif active_turn_id is None and active and active[0] == session_id:
                if value.get("remote_disposition") != "UNKNOWN":
                    db.execute("DELETE FROM active_turn WHERE singleton=1")
