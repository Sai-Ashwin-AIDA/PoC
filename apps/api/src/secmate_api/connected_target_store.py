"""Bounded, separate version-1 registry. No plaintext credential enters SQL."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import threading
from uuid import UUID, uuid4

from .connected_target_contracts import Metadata, RegistryError, ConnectionError, MESSAGES, parse_metadata
from .connection_secrets import MAX_CIPHERTEXT, SECRET_FORMAT
from .target_connection import normalize_base_url, parse_json

_INITIALIZE = threading.Lock()
_SCHEMA = (
    """CREATE TABLE registrations (
       id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT, endpoint_url TEXT NOT NULL UNIQUE,
       connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
       created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
    """CREATE TABLE connection_credentials (
       target_id TEXT PRIMARY KEY REFERENCES registrations(id), secret_format TEXT NOT NULL,
       ciphertext BLOB NOT NULL, credential_state TEXT NOT NULL
       CHECK(credential_state IN ('STORED','UNAVAILABLE')))""",
    """CREATE TABLE connection_checks (
       target_id TEXT PRIMARY KEY REFERENCES registrations(id),
       connection_revision INTEGER NOT NULL CHECK(connection_revision>=1),
       policy_fingerprint TEXT NOT NULL, checked_at TEXT NOT NULL,
       outcome TEXT NOT NULL CHECK(outcome IN ('CONNECTED','FAILED')),
       error_code TEXT, metadata_json TEXT)""",
)
_COLUMNS = {
    "registrations": ("id", "name", "description", "endpoint_url", "connection_revision", "created_at", "updated_at"),
    "connection_credentials": ("target_id", "secret_format", "ciphertext", "credential_state"),
    "connection_checks": ("target_id", "connection_revision", "policy_fingerprint", "checked_at", "outcome", "error_code", "metadata_json"),
}
_OFFBOARD_SCHEMA = """CREATE TABLE offboarding (
    target_id TEXT PRIMARY KEY, connection_revision INTEGER NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('PENDING','COMPLETE')))"""


def scrub_sqlite(path):
    """Compact owned pages and truncate WAL. Busy readers mean incomplete cleanup.

    This is application-store maintenance, not forensic filesystem erasure.
    Caller holds lifecycle exclusion; never remove sidecars by hand.
    """
    connection = None
    try:
        if not path.exists():
            return
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=0.1)
        connection.execute("PRAGMA secure_delete=ON")
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute("VACUUM")
        if connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] != 0:
            raise RegistryError("OFFBOARDING_INCOMPLETE")
    except Exception:
        raise RegistryError("OFFBOARDING_INCOMPLETE") from None
    finally:
        if connection is not None:
            connection.close()


def now():
    return datetime.now(timezone.utc).isoformat()


def valid_id(value):
    try:
        return value.startswith("connected-") and str(UUID(value[10:])) == value[10:]
    except (ValueError, AttributeError):
        return False


def timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
        raise ValueError()
    return value


@dataclass(frozen=True)
class PublicRow:
    id: str
    name: str
    description: str | None
    endpoint_url: str
    connection_revision: int
    created_at: str
    updated_at: str
    credential_state: str
    check: dict | None = field(default=None, repr=False)


@dataclass(frozen=True)
class CheckMaterial:
    row: PublicRow
    ciphertext: bytes = field(repr=False)


class RegistryStore:
    def __init__(self, data_root: Path):
        self.directory = Path(data_root) / "connected-targets"
        self.path = self.directory / "registry.sqlite3"
        self._expected = False

    @staticmethod
    def _schema(connection):
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (1, 2):
            raise RegistryError()
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columns_by_table = {**_COLUMNS, **({"offboarding": ("target_id", "connection_revision", "state")} if version == 2 else {})}
        if tables != set(columns_by_table):
            raise RegistryError()
        for table, columns in columns_by_table.items():
            if tuple(r[1] for r in connection.execute(f"PRAGMA table_info({table})")) != columns:
                raise RegistryError()

    @contextmanager
    def connection(self, *, write=False):
        connection = None
        try:
            with _INITIALIZE:
                if not self.directory.exists():
                    if self._expected:
                        raise RegistryError()
                    if not write:
                        yield None
                        return
                    self.directory.mkdir(parents=True)
                    self._expected = True
                    connection = sqlite3.connect(self.path, timeout=0.1)
                    connection.execute("PRAGMA foreign_keys=ON")
                    connection.execute("PRAGMA journal_mode=WAL")
                    connection.execute("PRAGMA synchronous=FULL")
                    connection.execute("BEGIN IMMEDIATE")
                    for statement in _SCHEMA:
                        connection.execute(statement)
                    connection.execute("PRAGMA user_version=1")
                    connection.commit()
                elif not self.path.is_file():
                    raise RegistryError()
                else:
                    self._expected = True
            if connection is None:
                uri = self.path.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro")
                connection = sqlite3.connect(uri, uri=True, timeout=0.1)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            if write:
                connection.execute("PRAGMA synchronous=FULL")
                connection.execute("PRAGMA secure_delete=ON")
            self._schema(connection)
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            if write and connection.execute("PRAGMA user_version").fetchone()[0] == 1:
                connection.execute(_OFFBOARD_SCHEMA)
                connection.execute("PRAGMA user_version=2")
            yield connection
            if write:
                connection.commit()
        except RegistryError:
            if connection is not None:
                connection.rollback()
            raise
        except Exception:
            if connection is not None:
                connection.rollback()
            raise RegistryError() from None
        finally:
            if connection is not None:
                connection.close()

    def _rows(self, connection):
        if connection is None:
            return []
        # A bound also catches unexpected oversized databases; never truncate success.
        rows = connection.execute(
            """SELECT r.*, c.secret_format,c.credential_state,
               length(c.ciphertext) AS ciphertext_size, typeof(c.ciphertext) AS ciphertext_type
               FROM registrations r LEFT JOIN connection_credentials c ON c.target_id=r.id
               ORDER BY r.created_at,r.id LIMIT 33"""
        ).fetchall()
        if len(rows) > 32:
            raise RegistryError()
        if connection.execute("SELECT count(*) FROM connection_credentials").fetchone()[0] != len(rows):
            raise RegistryError()
        checks = connection.execute("SELECT * FROM connection_checks LIMIT 33").fetchall()
        if len(checks) > len(rows) or any(c["target_id"] not in {r["id"] for r in rows} for c in checks):
            raise RegistryError()
        by_id = {c["target_id"]: dict(c) for c in checks}
        result = []
        for row in rows:
            if (not valid_id(row["id"]) or row["secret_format"] != SECRET_FORMAT
                    or row["credential_state"] not in ("STORED", "UNAVAILABLE")
                    or row["ciphertext_type"] != "blob"
                    or not 1 <= row["ciphertext_size"] <= MAX_CIPHERTEXT
                    or type(row["connection_revision"]) is not int or row["connection_revision"] < 1
                    or not isinstance(row["name"], str) or not 1 <= len(row["name"]) <= 100
                    or row["name"] != row["name"].strip()
                    or not isinstance(row["endpoint_url"], str)
                    or normalize_base_url(row["endpoint_url"]) != row["endpoint_url"]):
                raise RegistryError()
            if row["description"] is not None and (not isinstance(row["description"], str) or len(row["description"]) > 1000):
                raise RegistryError()
            timestamp(row["created_at"])
            timestamp(row["updated_at"])
            check = by_id.get(row["id"])
            if check is not None:
                timestamp(check["checked_at"])
                fingerprint = check["policy_fingerprint"]
                if (check["connection_revision"] != row["connection_revision"] or not isinstance(fingerprint, str)
                        or len(fingerprint) != 64 or any(c not in "0123456789abcdef" for c in fingerprint)):
                    raise RegistryError()
                if check["outcome"] == "CONNECTED":
                    if row["credential_state"] != "STORED" or check["error_code"] is not None or not isinstance(check["metadata_json"], str) or len(check["metadata_json"].encode("utf-8")) > 32768:
                        raise RegistryError()
                    check["metadata"] = parse_metadata(parse_json(check["metadata_json"].encode("utf-8")))
                elif check["outcome"] == "FAILED":
                    if check["metadata_json"] is not None:
                        raise RegistryError()
                    ConnectionError(code=check["error_code"], message=MESSAGES[check["error_code"]])
                else:
                    raise RegistryError()
                check.pop("metadata_json")
            result.append(PublicRow(**{k: row[k] for k in (
                "id", "name", "description", "endpoint_url", "connection_revision", "created_at", "updated_at", "credential_state"
            )}, check=check))
        return result

    def list_public_rows(self):
        with self.connection() as connection:
            pending = self._intents(connection)
            return [row for row in self._rows(connection) if row.id not in pending]

    def get_public_row(self, target_id):
        with self.connection() as connection:
            intent = self._intents(connection).get(target_id)
            if intent is not None and intent["state"] == "PENDING":
                raise RegistryError("OFFBOARDING_INCOMPLETE")
        return next((r for r in self.list_public_rows() if r.id == target_id), None)

    def _get(self, connection, target_id):
        if target_id in self._intents(connection):
            raise RegistryError("OFFBOARDING_INCOMPLETE")
        row = next((r for r in self._rows(connection) if r.id == target_id), None)
        if row is None:
            raise RegistryError("TARGET_NOT_FOUND", 404)
        return row

    @staticmethod
    def _intents(connection):
        if connection is None or connection.execute("PRAGMA user_version").fetchone()[0] == 1:
            return {}
        return {r["target_id"]: dict(r) for r in connection.execute("SELECT * FROM offboarding")}

    def pending_offboarding(self):
        with self.connection() as connection:
            return [r for r in self._intents(connection).values() if r["state"] == "PENDING"]

    def begin_offboarding(self, target_id, revision):
        with self.connection(write=True) as connection:
            intent = self._intents(connection).get(target_id)
            if intent is not None:
                if intent["connection_revision"] != revision:
                    raise RegistryError("REVISION_CONFLICT", 409)
                return intent["state"]
            row = self._get(connection, target_id)
            if row.connection_revision != revision:
                raise RegistryError("REVISION_CONFLICT", 409)
            connection.execute("INSERT INTO offboarding VALUES (?,?,'PENDING')", (target_id, revision))
        return "PENDING"

    def remove_offboarding_rows(self, target_id):
        with self.connection(write=True) as connection:
            if self._intents(connection).get(target_id, {}).get("state") != "PENDING":
                raise RegistryError("OFFBOARDING_INCOMPLETE")
            for table in ("connection_checks", "connection_credentials"):
                connection.execute(f"DELETE FROM {table} WHERE target_id=?", (target_id,))
            connection.execute("DELETE FROM registrations WHERE id=?", (target_id,))
        scrub_sqlite(self.path)

    def complete_offboarding(self, target_id):
        with self.connection(write=True) as connection:
            connection.execute("UPDATE offboarding SET state='COMPLETE' WHERE target_id=?", (target_id,))

    @staticmethod
    def _ciphertext(ciphertext):
        if type(ciphertext) is not bytes or not 1 <= len(ciphertext) <= MAX_CIPHERTEXT:
            raise RegistryError("CREDENTIAL_WRITE_UNAVAILABLE")

    def create(self, name, description, endpoint_url, ciphertext):
        self._ciphertext(ciphertext)
        target_id, created = "connected-" + str(uuid4()), now()
        with self.connection(write=True) as connection:
            existing = self._rows(connection)
            if any(r.endpoint_url == endpoint_url for r in existing):
                raise RegistryError("ENDPOINT_EXISTS", 409)
            if len(existing) >= 32:
                raise RegistryError("REGISTRY_CAPACITY")
            connection.execute("INSERT INTO registrations VALUES (?,?,?,?,?,?,?)",
                               (target_id, name, description, endpoint_url, 1, created, created))
            connection.execute("INSERT INTO connection_credentials VALUES (?,?,?,?)",
                               (target_id, SECRET_FORMAT, ciphertext, "STORED"))
            row = self._get(connection, target_id)
        return row

    def replace_connection(self, target_id, expected_revision, endpoint_url=None, ciphertext=None):
        if ciphertext is not None:
            self._ciphertext(ciphertext)
        with self.connection(write=True) as connection:
            row = self._get(connection, target_id)
            if row.connection_revision != expected_revision:
                raise RegistryError("REVISION_CONFLICT", 409)
            endpoint = endpoint_url if endpoint_url is not None else row.endpoint_url
            if endpoint != row.endpoint_url and ciphertext is None:
                raise RegistryError("TOKEN_REENTRY_REQUIRED", 422)
            if any(r.id != target_id and r.endpoint_url == endpoint for r in self._rows(connection)):
                raise RegistryError("ENDPOINT_EXISTS", 409)
            connection.execute("UPDATE registrations SET endpoint_url=?,connection_revision=connection_revision+1,updated_at=? WHERE id=?",
                               (endpoint, now(), target_id))
            if ciphertext is not None:
                connection.execute("UPDATE connection_credentials SET ciphertext=?,credential_state='STORED' WHERE target_id=?",
                                   (ciphertext, target_id))
            connection.execute("DELETE FROM connection_checks WHERE target_id=?", (target_id,))
            saved = self._get(connection, target_id)
        return saved

    def read_check_material(self, target_id):
        with self.connection() as connection:
            row = self._get(connection, target_id)
            ciphertext = connection.execute("SELECT ciphertext FROM connection_credentials WHERE target_id=?", (target_id,)).fetchone()[0]
            return CheckMaterial(row, ciphertext)

    def settle_check(self, target_id, expected_revision, policy_fingerprint, *, metadata=None, error_code=None):
        with self.connection(write=True) as connection:
            row = self._get(connection, target_id)
            if row.connection_revision != expected_revision:
                raise RegistryError("CONNECTION_CHANGED", 409)
            if (metadata is None) == (error_code is None):
                raise RegistryError()
            if metadata is not None:
                metadata = parse_metadata(metadata.model_dump(mode="json"))
            else:
                ConnectionError(code=error_code, message=MESSAGES[error_code])
            if error_code == "CREDENTIAL_UNAVAILABLE":
                connection.execute("UPDATE connection_credentials SET credential_state='UNAVAILABLE' WHERE target_id=?", (target_id,))
            connection.execute("INSERT OR REPLACE INTO connection_checks VALUES (?,?,?,?,?,?,?)",
                               (target_id, expected_revision, policy_fingerprint, now(),
                                "CONNECTED" if metadata else "FAILED", error_code,
                                metadata.model_dump_json() if metadata else None))
            saved = self._get(connection, target_id)
        return saved
