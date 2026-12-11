"""Separate saved v2 registrations. No execution admission or implicit HTTP check."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import threading
from time import monotonic
from uuid import uuid4
import base64

from .local_agent_store import Store
from .local_agent_contracts import ContractError, identity
from .local_agent_registrations import now
from .connection_secrets import WindowsDPAPI, MAX_CIPHERTEXT
from .connected_target_contracts import token_bytes
from .local_agent_connection import local_endpoint, no_secret
from .local_agent_v2_validation import ContractSet, HOST, WIRE, canonical, digest, parse_json, require
from .local_agent_v2_store import VerificationFence
from .local_agent_v2_contexts import V2Contexts


def reason(code, message):
    return dict(code=code, message=message)


class V2Registrations:
    def __init__(self, root, policy, lock_path, *, protector=None, providers=lambda: (False, False),
                 busy=lambda: False):
        self.root, self.policy = Path(root), policy
        self.store = Store(root, "registry-v2")
        self.schemas = ContractSet.exported()
        self.contexts = V2Contexts(root, self.schemas)
        self.protector = protector if protector is not None else WindowsDPAPI()
        self.providers, self.extra_busy = providers, busy
        self.jobs_path = Path(lock_path).parent / "jobs.sqlite3"
        self.legacy_path = Path(root) / "local-agent-registrations/registry.sqlite3"
        self.mutex = threading.RLock()
        self.excluded_secrets = lambda: ()

    def require_public_safe(self, value):
        for secret in self.excluded_secrets():
            if hasattr(secret, "get_secret_value"):
                secret = secret.get_secret_value()
            if secret:
                try:
                    no_secret(value, secret)
                except Exception:
                    raise ContractError("INVALID_REQUEST", 422) from None

    @staticmethod
    def busy_in(db):
        if db is None:
            return False
        if db.execute("SELECT 1 FROM jobs WHERE state NOT IN "
                      "('SUCCEEDED','FAILED','CANCELLED','ABORTED') LIMIT 1").fetchone():
            return True
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='local_agent_v2_holds'").fetchone():
            return bool(db.execute("SELECT 1 FROM local_agent_v2_holds WHERE state IN ('ACTIVE','UNKNOWN')").fetchone())
        return False

    @contextmanager
    def fence(self):
        participants = dict(registry=(self.store.path, {1}, True),
            contexts=(self.contexts.store.path, {1}, True), jobs=(self.jobs_path, {2}, True),
            legacy=(self.legacy_path, {1}, True))
        with VerificationFence(participants, monotonic() + 2) as view:
            yield view

    def idle(self):
        with self.fence() as view:
            if self.extra_busy() or self.busy_in(view.connections["jobs"]):
                raise ContractError("CONNECTION_CHECK_BUSY", 409)

    @contextmanager
    def observation(self, identifier):
        identity(identifier)
        try:
            with self.fence() as view:
                db = view.connections["registry"]
                row = None if db is None else db.execute(
                    "SELECT r.id,r.protocol,r.name,r.description,r.endpoint_url,r.connection_revision,r.created_at,"
                    "r.updated_at,c.credential_state FROM registrations r JOIN credentials c ON r.id=c.registration_id "
                    "WHERE r.id=?", (identifier,)).fetchone()
                if row is None:
                    raise ContractError("REGISTRATION_NOT_FOUND", 404)
                legacy = view.connections["legacy"]
                if legacy is not None and legacy.execute("SELECT 1 FROM registrations WHERE id=?", (identifier,)).fetchone():
                    raise ContractError("REGISTRATION_IDENTITY_CONFLICT", 503)
                require(row[1] == WIRE and local_endpoint(row[4]) == row[4], "Registration integrity failed.")
                check = db.execute("SELECT connection_revision,policy_sha256,checked_at,outcome,error_json,metadata_json "
                                   "FROM checks WHERE registration_id=?", (identifier,)).fetchone()
                metadata, status, last = None, "NOT_CHECKED", None
                if check and check[0] == row[5] and check[1] == self.policy.fingerprint:
                    status = check[3]
                    error = self.schemas.validate("ErrorV2", parse_json(check[4].encode())) if check[4] else None
                    metadata = self.schemas.validate("MetadataV2", parse_json(check[5].encode(), 32768)) if check[5] else None
                    require((status == "CONNECTED") == (metadata is not None and error is None), "Invalid saved metadata.")
                    last = dict(checked_at=check[2], metadata=metadata, error=error)
                reg = dict(registration_id=row[0], protocol=row[1], name=row[2], description=row[3],
                    endpoint_url=row[4], connection_revision=row[5], created_at=row[6], updated_at=row[7],
                    credential_state=row[8], connection_status=status, last_connection_check=last)
                saved = self.contexts.read(view.connections["contexts"], identifier)
                current = self.contexts.current(saved, reg, metadata, self.policy.fingerprint)
                blockers = [reason("PUBLIC_START_NOT_IMPLEMENTED",
                    "Public v2 Start is not implemented; saving, checking metadata and planning cannot execute an assessment.")]
                if metadata is None:
                    blockers.append(reason("VERIFIED_METADATA_REQUIRED", "Explicitly verify this registration's current v2 metadata."))
                    if last and last["error"]:
                        code = last["error"]["code"]
                        message = {
                            "AUTHENTICATION_FAILED":"Explicitly replace the saved adapter token, then verify metadata again.",
                            "CONNECTION_UNREACHABLE":"Start the compatible v2 adapter at the saved destination, then explicitly verify metadata.",
                            "CONNECTION_TIMEOUT":"Check adapter availability and its bounded metadata response, then explicitly verify again.",
                            "INVALID_METADATA":"Use a compatible v2 adapter with valid bounded metadata; no v1 fallback is attempted.",
                            "METADATA_TOO_LARGE":"Reduce the adapter's metadata to its advertised and host byte bounds before verifying again.",
                        }.get(code, "Resolve the saved metadata-check error at the adapter/destination, then explicitly verify again.")
                        blockers.append(reason(code, message))
                if not current:
                    blockers.append(reason("TARGET_CONTEXT_REVIEW_REQUIRED" if saved is None else "TARGET_CONTEXT_STALE",
                        "Explicitly approve the current manifest and trusted policies against the verified metadata."))
                if row[8] != "STORED":
                    blockers.append(reason("CREDENTIAL_UNAVAILABLE", "Explicitly replace the saved connection credential."))
                if self.policy.authorize(row[4]) is None:
                    blockers.append(reason("DESTINATION_NOT_APPROVED", "Approve the exact destination through the local destination policy."))
                if metadata:
                    if not metadata["readiness"]["inference_ready"]:
                        blockers.append(reason("ADAPTER_INFERENCE_NOT_READY", "Resolve the adapter's inference readiness reasons, then verify metadata again."))
                    if not metadata["admission"]["execution_ready"]:
                        blockers.append(reason("ADAPTER_EXECUTION_NOT_READY", "Resolve startup ownership and adapter admission reasons; do not clear UNKNOWN effects."))
                generator, judge = self.providers()
                if not generator:
                    blockers.append(reason("GENERATOR_PROVIDER_UNCONFIGURED", "Configure the generator role locally; planning will not probe it."))
                if not judge:
                    blockers.append(reason("JUDGE_PROVIDER_UNCONFIGURED", "Configure the independent Judge role locally; planning will not probe it."))
                if self.extra_busy() or self.busy_in(view.connections["jobs"]):
                    blockers.append(reason("ASSESSMENT_OWNERSHIP_BUSY", "Wait for settled execution or complete explicit UNKNOWN resolution; no ownership is acquired here."))
                reg.update(schema_version=HOST, kind="REGISTRATION",
                    context_approval=dict(status="APPROVED" if current else (
                        "REVOKED" if saved and saved["approval"]["action"] == "REVOKE" else "STALE" if saved else "NOT_REVIEWED"),
                        target_context_sha256=saved["approval"]["target_context_sha256"] if saved else None,
                        configuration_sha256=saved["approval"]["configuration_sha256"] if saved else None),
                    assessment_readiness=dict(ready=False, reasons=blockers))
                yield dict(registration=self.schemas.validate("RegistrationV2", reg), metadata=metadata,
                           context=saved if current else None, latest_context=saved)
        except ContractError:
            raise
        except Exception:
            raise ContractError("REGISTRY_UNAVAILABLE", 503) from None

    def get(self, identifier):
        try:
            with self.observation(identifier) as state:
                return state["registration"]
        except ContractError as exc:
            if exc.code == "REGISTRATION_NOT_FOUND":
                return None
            raise

    def reviewed_context(self, identifier):
        with self.observation(identifier) as state:
            if state["context"] is None:
                raise ContractError("TARGET_CONTEXT_REVIEW_REQUIRED", 409)
            saved, reg = state["context"], state["registration"]
            approval = saved["approval"]
            return self.schemas.validate("ReviewedContextV2", dict(schema_version=HOST, kind="REVIEWED_CONTEXT",
                registration_id=identifier, connection_revision=reg["connection_revision"],
                target_context_sha256=approval["target_context_sha256"],
                configuration_sha256=approval["configuration_sha256"], capability_sha256=approval["capability_sha256"],
                approval=approval, target_context=saved["context"]))

    def create(self, value):
        value = self.schemas.validate("RegistrationCreate", value)
        self.require_public_safe(value)
        endpoint, token = local_endpoint(value["endpoint_url"]), token_bytes(value["connection_token"])
        no_secret({key: value[key] for key in ("name", "description", "endpoint_url")}, token.decode())
        with self.mutex:
            self.idle()
            protected = self.protector.protect(token)
            require(type(protected) is bytes and 1 <= len(protected) <= MAX_CIPHERTEXT, "Credential protection failed.")
            if not self.store.directory.exists():
                self.store.initialize()
            identifier, timestamp = str(uuid4()), now()
            with self.store.connection(write=True) as db:
                db.execute("INSERT INTO registrations VALUES (?,?,?,?,?,?,?,?)",
                    (identifier, WIRE, value["name"], value["description"], endpoint, 1, timestamp, timestamp))
                db.execute("INSERT INTO credentials VALUES (?,?,?,?)",
                    (identifier, "windows-dpapi-user-v1", protected, "STORED"))
        return self.get(identifier)

    def replace(self, identifier, value):
        value = self.schemas.validate("RegistrationReplace", value)
        self.require_public_safe(value)
        with self.mutex:
            self.idle()
            before = self.get(identifier)
            if before is None or before["connection_revision"] != value["expected_connection_revision"]:
                raise ContractError("REVISION_CONFLICT", 409)
            endpoint = local_endpoint(value["endpoint_url"])
            # Host-v2 RegistrationReplace requires explicit token reentry. Do
            # not import the legacy nullable-token carry-forward semantics.
            token = token_bytes(value["connection_token"])
            no_secret(dict(endpoint=endpoint, name=before["name"], description=before["description"]), token.decode())
            protected = self.protector.protect(token)
            require(type(protected) is bytes and 1 <= len(protected) <= MAX_CIPHERTEXT, "Credential protection failed.")
            with self.store.connection(write=True) as db:
                changed = db.execute("UPDATE registrations SET endpoint_url=?,connection_revision=connection_revision+1,"
                    "updated_at=? WHERE id=? AND connection_revision=?",
                    (endpoint, now(), identifier, value["expected_connection_revision"])).rowcount
                require(changed == 1, "Registration changed.")
                db.execute("UPDATE credentials SET ciphertext=?,credential_state='STORED' WHERE registration_id=?",
                           (protected, identifier))
                db.execute("DELETE FROM checks WHERE registration_id=?", (identifier,))
        return self.get(identifier)

    def settle_check(self, identifier, revision, policy_hash, *, metadata=None, error=None):
        if metadata is not None:
            metadata = self.schemas.validate("MetadataV2", metadata)
            self.require_public_safe(metadata)
        else:
            error = self.schemas.validate("ErrorV2", error)
        with self.store.connection(write=True) as db:
            row = db.execute("SELECT connection_revision FROM registrations WHERE id=?", (identifier,)).fetchone()
            if row is None or row[0] != revision:
                raise ContractError("CONNECTION_CHANGED", 409)
            db.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?,?,?,?)",
                (identifier, revision, policy_hash, now(), "CONNECTED" if metadata else "FAILED",
                 canonical(error).decode() if error else None, canonical(metadata).decode() if metadata else None))
        return self.get(identifier)

    def page(self, *, limit=32, cursor=None):
        if type(limit) is not int or not 1 <= limit <= 32:
            raise ContractError("INVALID_QUERY", 400)
        after = ""
        if cursor is not None:
            try:
                parsed = parse_json(base64.b64decode(cursor, altchars=b"-_", validate=True), 256)
                require(set(parsed) == {"source", "after"} and parsed["source"] == "host-v2", "Invalid source.")
                identity(parsed["after"])
                after = parsed["after"]
            except Exception:
                raise ContractError("INVALID_QUERY", 400) from None
        with self.fence() as view:
            db = view.connections["registry"]
            rows = [] if db is None else db.execute("SELECT id FROM registrations WHERE id>? ORDER BY id LIMIT ?",
                                                    (after, limit + 1)).fetchall()
        items = []
        for row in rows[:limit]:
            reg = self.get(row[0])
            require(reg is not None, "Registration changed during pagination.")
            items.append(dict(registration_id=row[0], name=reg["name"], protocol=WIRE,
                connection_revision=reg["connection_revision"], connection_status=reg["connection_status"], ready=False))
        next_cursor = base64.urlsafe_b64encode(canonical(dict(source="host-v2", after=rows[limit-1][0]))).decode() if len(rows) > limit else None
        return self.schemas.validate("RegistrationListV2", dict(schema_version=HOST, kind="REGISTRATION_LIST",
                                                               items=items, next_cursor=next_cursor))
