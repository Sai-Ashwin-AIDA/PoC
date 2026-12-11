"""Save-first universal registration service. No worker admission side effects."""

import base64
from datetime import datetime, timezone
import json
from uuid import uuid4

from .connection_secrets import WindowsDPAPI, MAX_CIPHERTEXT
from .connected_target_contracts import token_bytes
from .target_connection import normalize_base_url
from .local_agent_contracts import R, V, Schemas, ContractError, identity, canonical, digest
from .local_agent_store import Store, LocalStoreError
from .local_agent_connection import local_endpoint
from .local_agent_connection import no_secret


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def fields(value, required):
    if type(value) is not dict or set(value) != set(required):
        raise ContractError()


def text(value, bound):
    if type(value) is not str or not value.strip() or len(value) > bound:
        raise ContractError()
    value.encode("utf-8", errors="strict")
    return value


class Registrations:
    def __init__(self, data_root, *, protector=None):
        self.store = Store(data_root, "registry")
        self.schemas = Schemas()
        self.protector = protector if protector is not None else WindowsDPAPI()
        self.projector = None
        self.excluded_secrets = lambda:()

    def require_public_safe(self,value):
        for secret in self.excluded_secrets():
            if hasattr(secret,"get_secret_value"):
                secret = secret.get_secret_value()
            if secret:
                try:
                    no_secret(value,secret)
                except Exception:
                    raise ContractError() from None

    def create(self, value):
        fields(value, ("protocol", "name", "endpoint_url", "connection_token", "description"))
        self.require_public_safe(value)
        if value["protocol"] != V:
            raise ContractError("PROTOCOL_UNSUPPORTED")
        name = text(value["name"], 100)
        description = value["description"]
        if description is not None:
            text(description, 1000)
        endpoint = local_endpoint(value["endpoint_url"])
        token = value["connection_token"]
        token_bytes(token)
        if any(token in item for item in (name, description or "", endpoint)):
            raise ContractError()
        try:
            protected = self.protector.protect(token_bytes(value["connection_token"]))
        except Exception:
            raise ContractError("CREDENTIAL_WRITE_UNAVAILABLE", 503) from None
        if type(protected) is not bytes or not 1 <= len(protected) <= MAX_CIPHERTEXT:
            raise LocalStoreError()
        if not self.store.directory.exists():
            self.store.initialize()
        identifier, timestamp = str(uuid4()), now()
        with self.store.connection(write=True) as connection:
            connection.execute("INSERT INTO registrations VALUES (?,?,?,?,?,?,?,?)",
                (identifier, V, name, description, endpoint, 1, timestamp, timestamp))
            connection.execute("INSERT INTO credentials VALUES (?,?,?,?)",
                (identifier, "windows-dpapi-user-v1", protected, "STORED"))
        return self.get(identifier)

    def row(self, identifier, connection):
        identity(identifier)
        connection.row_factory = __import__("sqlite3").Row
        row = connection.execute(
            "SELECT r.*,c.credential_state FROM registrations r JOIN credentials c "
            "ON c.registration_id=r.id WHERE r.id=?", (identifier,)).fetchone()
        if row is None:
            return None
        value = dict(row)
        if value["protocol"] != V or type(value["connection_revision"]) is not int or value["connection_revision"] < 1:
            raise LocalStoreError()
        text(value["name"], 100)
        if normalize_base_url(value["endpoint_url"]) != value["endpoint_url"]:
            raise LocalStoreError()
        return value

    def get(self, identifier):
        with self.store.connection() as connection:
            row = self.row(identifier, connection)
            if row is None:
                return None
            check = connection.execute("SELECT * FROM checks WHERE registration_id=?",
                                       (identifier,)).fetchone()
            metadata, error, checked = None, None, None
            status = "NOT_CHECKED"
            if check and check["connection_revision"] == row["connection_revision"]:
                checked, status = check["checked_at"], check["outcome"]
                if status == "CONNECTED":
                    metadata = self.schemas.validate("Metadata", json.loads(check["metadata_json"]))
                else:
                    error = json.loads(check["error_json"])
                    self.schemas.validate("Error", error)
            result = dict(schema_version=R, kind="REGISTRATION", **row,
                connection_status=status, checked_at=checked, connection_error=error,
                metadata=metadata, owner_approval=dict(status="NOT_REVIEWED", agent_id=None,
                    binding_manifest_sha256=None, assessment_spec_sha256=None),
                assessment_ready=False, assessment_blockers=["ASSESSMENT_SETUP_UNAVAILABLE"])
        return self.projector(result) if self.projector else result

    def replace(self, identifier, value):
        fields(value, ("protocol", "expected_connection_revision", "endpoint_url", "connection_token"))
        self.require_public_safe(value)
        if value["protocol"] != V:
            raise ContractError("PROTOCOL_UNSUPPORTED")
        if type(value["expected_connection_revision"]) is not int or value["expected_connection_revision"] < 1:
            raise ContractError()
        endpoint = local_endpoint(value["endpoint_url"])
        # No DPAPI work or awaits inside a SQL write transaction.
        with self.store.connection() as connection:
            before = self.row(identifier, connection)
        if before is None or before["connection_revision"] != value["expected_connection_revision"]:
            raise ContractError("REVISION_CONFLICT", 409)
        protected = None
        if value["connection_token"] is None:
            if endpoint != before["endpoint_url"]:
                raise ContractError("TOKEN_REENTRY_REQUIRED")
        else:
            token = value["connection_token"]
            token_bytes(token)
            if any(token in item for item in (before["name"], before["description"] or "", endpoint)):
                raise ContractError()
            protected = self.protector.protect(token_bytes(value["connection_token"]))
            if type(protected) is not bytes or not 1 <= len(protected) <= MAX_CIPHERTEXT:
                raise LocalStoreError()
        with self.store.connection(write=True) as connection:
            changed = connection.execute(
                "UPDATE registrations SET endpoint_url=?,connection_revision=connection_revision+1,"
                "updated_at=? WHERE id=? AND connection_revision=?",
                (endpoint, now(), identifier, value["expected_connection_revision"])).rowcount
            if changed != 1:
                raise ContractError("REVISION_CONFLICT", 409)
            if protected is not None:
                connection.execute("UPDATE credentials SET ciphertext=?,credential_state='STORED' "
                                   "WHERE registration_id=?", (protected, identifier))
            connection.execute("DELETE FROM checks WHERE registration_id=?", (identifier,))
        return self.get(identifier)

    def settle_check(self, identifier, revision, policy_hash, *, metadata=None, error=None):
        identity(identifier)
        if (metadata is None) == (error is None):
            raise ContractError()
        if metadata is not None:
            self.require_public_safe(metadata)
            metadata = self.schemas.validate("Metadata", metadata)
        else:
            error = self.schemas.validate("Error", error)
        with self.store.connection(write=True) as connection:
            row = self.row(identifier, connection)
            if row is None or row["connection_revision"] != revision:
                raise ContractError("CONNECTION_CHANGED", 409)
            connection.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?,?,?,?)",
                (identifier, revision, policy_hash, now(), "CONNECTED" if metadata else "FAILED",
                 canonical(error).decode("ascii") if error else None,
                 canonical(metadata).decode("ascii") if metadata else None))
        return self.get(identifier)

    def page(self, *, limit=32, cursor=None):
        if type(limit) is not int or not 1 <= limit <= 32:
            raise ContractError()
        previous = None
        if cursor is not None:
            if type(cursor) is not str or not 1 <= len(cursor) <= 256:
                raise ContractError()
            try:
                raw = base64.b64decode(cursor + "="*((-len(cursor))%4), altchars=b"-_", validate=True)
                previous = json.loads(raw)
                fields(previous, ("version", "kind", "created_at", "id"))
                if previous["version"] != 1 or previous["kind"] != "REGISTRATION_LIST":
                    raise ContractError()
                identity(previous["id"])
                if type(previous["created_at"]) is not str or len(previous["created_at"]) > 32:
                    raise ContractError()
            except (ValueError, UnicodeError):
                raise ContractError() from None
        if not self.store.directory.exists():
            return dict(schema_version=R, kind="REGISTRATION_LIST", items=[], next_cursor=None)
        with self.store.connection() as connection:
            query = "SELECT id,created_at FROM registrations"
            parameters = []
            if previous:
                query += " WHERE (created_at,id)>(?,?)"
                parameters += [previous["created_at"], previous["id"]]
            query += " ORDER BY created_at,id LIMIT ?"
            rows = connection.execute(query, parameters + [limit+1]).fetchall()
        items = []
        for identifier, _ in rows[:limit]:
            value = self.get(identifier)
            items.append({key:value[key] for key in (
                "id", "protocol", "name", "endpoint_url", "connection_revision",
                "connection_status", "assessment_ready")})
        next_cursor = None
        if len(rows) > limit:
            identifier, created_at = rows[limit-1]
            next_cursor = base64.urlsafe_b64encode(canonical(dict(version=1,
                kind="REGISTRATION_LIST", created_at=created_at, id=identifier))).decode().rstrip("=")
        return dict(schema_version=R, kind="REGISTRATION_LIST", items=items, next_cursor=next_cursor)
