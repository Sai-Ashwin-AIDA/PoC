"""Immutable owner review/revocation ledger; no browser route or network imports."""

from datetime import datetime, timezone
import hashlib
import json
import re
from uuid import UUID, uuid4

from .local_agent_store import Store, LocalStoreError

BINDING_KEYS = (
    "registration_id", "connection_revision", "agent_id", "manifest_sha256",
    "spec_sha256", "policy_sha256", "configuration_sha256",
)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


def validate_binding(binding, keys=BINDING_KEYS):
    if type(binding) is not dict or set(binding) != set(keys):
        raise LocalStoreError()
    for key in ("registration_id", "agent_id"):
        value = binding[key]
        if type(value) is not str or str(UUID(value)) != value:
            raise LocalStoreError()
    if type(binding["connection_revision"]) is not int or not 1 <= binding["connection_revision"] <= 9007199254740991:
        raise LocalStoreError()
    for key in keys[3:]:
        if type(binding[key]) is not str or not re.fullmatch("[0-9a-f]{64}", binding[key]):
            raise LocalStoreError()


class OwnerReviews:
    """Caller must hold exclusive owner-control lock for append operations.

    Deliberately not wired to a CLI/API until that ownership boundary is tested.
    """

    binding_keys = BINDING_KEYS

    def __init__(self, data_root):
        self.store = Store(data_root, "reviews")

    def _events(self, connection, registration_id):
        connection.row_factory = __import__("sqlite3").Row
        rows = connection.execute(
            "SELECT * FROM review_events WHERE registration_id=? ORDER BY sequence",
            (registration_id,),
        ).fetchall()
        previous = None
        for row in rows:
            value = json.loads(row["event_json"])
            expected_keys = set(self.binding_keys) | {"event_id", "action", "created_at", "previous_event_sha256"}
            if set(value) != expected_keys or canonical(value) != row["event_json"]:
                raise LocalStoreError()
            validate_binding({key: value[key] for key in self.binding_keys}, self.binding_keys)
            if (digest(value) != row["event_sha256"]
                or value["previous_event_sha256"] != previous
                or any(value[key] != row[key] for key in expected_keys)):
                raise LocalStoreError()
            previous = row["event_sha256"]
        return rows

    def append(self, binding, action):
        validate_binding(binding, self.binding_keys)
        if action not in {"APPROVE", "REVOKE"}:
            raise LocalStoreError()
        with self.store.connection(write=True) as connection:
            rows = self._events(connection, binding["registration_id"])
            value = dict(binding, event_id=str(uuid4()), action=action,
                created_at=datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
                previous_event_sha256=rows[-1]["event_sha256"] if rows else None)
            keys = list(value)
            connection.execute(
                f"INSERT INTO review_events ({','.join(keys)},event_json,event_sha256) "
                f"VALUES ({','.join('?' for _ in range(len(keys)+2))})",
                [value[key] for key in keys] + [canonical(value), digest(value)],
            )
            return value["event_id"]

    def status(self, binding):
        validate_binding(binding, self.binding_keys)
        with self.store.connection() as connection:
            rows = self._events(connection, binding["registration_id"])
            if not rows:
                return "NOT_REVIEWED"
            last = rows[-1]
            if last["action"] != "APPROVE" or any(last[key] != binding[key] for key in self.binding_keys):
                return "STALE"
            return "APPROVED"


class ContextReviews(OwnerReviews):
    """Separate opt-in ledger; never interprets a v1 spec approval as context."""

    binding_keys = tuple("target_context_sha256" if key == "spec_sha256" else key for key in BINDING_KEYS)

    def __init__(self, data_root):
        self.store = Store(data_root, "contexts")
