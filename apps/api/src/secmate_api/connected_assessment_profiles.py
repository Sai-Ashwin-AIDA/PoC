"""Separate bounded profile store. Read paths never initialize or mutate storage."""
import sqlite3
from contextlib import closing
from secmate_agent_runtime.profile import AssessmentProfile
from secmate_agent_runtime.contracts import canonical
from .connected_target_contracts import RegistryError
from .target_connection import parse_json
from .connected_target_store import scrub_sqlite


class ProfileStore:
    def __init__(self, directory):
        self.path = directory / "assessment-profiles.sqlite3"

    def get(self, target_id):
        if not self.path.exists():
            return None
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.1)) as connection:
                row = connection.execute("SELECT profile FROM profiles WHERE target_id=?", (target_id,)).fetchone()
            if row is None:
                return None
            if len(row[0]) > 16384:
                raise ValueError()
            return AssessmentProfile.model_validate(parse_json(row[0]))
        except Exception:
            raise RegistryError() from None

    def put(self, target_id, profile):
        try:
            raw = canonical(profile.model_dump(mode="json"))
            if len(raw) > 16384:
                raise ValueError()
            with closing(sqlite3.connect(self.path, timeout=0.1)) as connection, connection:
                connection.execute("PRAGMA secure_delete=ON")
                connection.execute("PRAGMA synchronous=FULL")
                connection.execute("CREATE TABLE IF NOT EXISTS profiles(target_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, profile BLOB NOT NULL)")
                connection.execute("BEGIN IMMEDIATE")
                current = connection.execute("SELECT revision FROM profiles WHERE target_id=?", (target_id,)).fetchone()
                if profile.revision != (current[0] + 1 if current else 1):
                    raise RegistryError("REVISION_CONFLICT", 409)
                connection.execute("INSERT OR REPLACE INTO profiles VALUES (?,?,?)", (target_id, profile.revision, raw))
        except RegistryError:
            raise
        except Exception:
            raise RegistryError() from None

    def remove(self, target_id):
        if not self.path.exists():
            return
        try:
            with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True, timeout=0.1)) as connection, connection:
                connection.execute("PRAGMA secure_delete=ON")
                connection.execute("PRAGMA synchronous=FULL")
                connection.execute("DELETE FROM profiles WHERE target_id=?", (target_id,))
            scrub_sqlite(self.path)
        except Exception:
            raise RegistryError("OFFBOARDING_INCOMPLETE") from None
