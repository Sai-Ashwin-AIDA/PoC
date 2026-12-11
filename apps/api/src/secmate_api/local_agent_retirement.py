"""Explicit Harbor retirement persistence. No heuristic identification or unretire."""

from datetime import datetime, timezone
import json

from .local_agent_owner_review import canonical, digest
from .local_agent_store import Store, LocalStoreError
from .connected_target_store import valid_id
from .target_connection import normalize_base_url


class Retirements:
    """Owner-control locking/legacy admission integration is still required."""

    def __init__(self, data_root):
        self.store = Store(data_root, "retirement")

    @staticmethod
    def endpoint(value):
        try:
            normalized = normalize_base_url(value)
        except Exception:
            raise LocalStoreError() from None
        if normalized != value:
            raise LocalStoreError()
        return normalized

    def records(self, connection):
        rows = connection.execute(
            "SELECT legacy_registration_id,connection_revision,canonical_endpoint,"
            "created_at,disposition,record_json,record_sha256 FROM retirements"
        ).fetchall()
        result = []
        keys = ("legacy_registration_id", "connection_revision", "canonical_endpoint", "created_at", "disposition")
        for row in rows:
            value = json.loads(row[5])
            if set(value) != set(keys) or canonical(value) != row[5] or digest(value) != row[6]:
                raise LocalStoreError()
            if any(value[key] != row[i] for i, key in enumerate(keys)):
                raise LocalStoreError()
            if not valid_id(value["legacy_registration_id"]):
                raise LocalStoreError()
            self.endpoint(value["canonical_endpoint"])
            result.append(value)
        return result

    def append(self, legacy_registration_id, revision, endpoint):
        if not valid_id(legacy_registration_id) or type(revision) is not int or revision < 1:
            raise LocalStoreError()
        endpoint = self.endpoint(endpoint)
        with self.store.connection(write=True) as connection:
            rows = self.records(connection)
            old = next((x for x in rows if x["legacy_registration_id"] == legacy_registration_id), None)
            if old:
                if old["connection_revision"] != revision or old["canonical_endpoint"] != endpoint:
                    raise LocalStoreError()
                return  # Exact idempotent operator action only.
            value = dict(legacy_registration_id=legacy_registration_id,
                connection_revision=revision, canonical_endpoint=endpoint,
                created_at=datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
                disposition="HARBOR_V1_RETIRED")
            connection.execute("INSERT INTO retirements VALUES (?,?,?,?,?,?,?)",
                (*value.values(), canonical(value), digest(value)))

    def denied(self, registration_id=None, endpoint=None):
        if endpoint is not None:
            endpoint = self.endpoint(endpoint)
        with self.store.connection() as connection:
            return any(x["legacy_registration_id"] == registration_id
                       or (endpoint is not None and x["canonical_endpoint"] == endpoint)
                       for x in self.records(connection))
