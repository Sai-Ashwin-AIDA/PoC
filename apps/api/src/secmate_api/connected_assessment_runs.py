"""Separate connected RunStore root with genuinely read-only evidence readers.

Admission/worker orchestration is not enabled by constructing this repository.
Only a verified stage publisher may supply capture/Judge artifacts to save().
"""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

from .connected_assessment_contracts import ConnectedAssessmentRun
from .connected_assessment_artifacts import connected_artifact_models
from .run_store import RunStore, RunStoreError, digest


class ConnectedRunRepository:
    def __init__(self, data_root):
        self.root = Path(data_root) / "connected-assessments"
        self.store = RunStore(self.root)

    @contextmanager
    def readonly(self):
        connection = None
        try:
            if not self.store.path.exists():
                # A deployment or an earlier read may legitimately pre-create the
                # repository directory.  Only contents are evidence of an
                # incomplete/corrupt store; an empty directory is still a fresh
                # repository and the first write must be allowed to initialize it.
                if self.root.exists() and any(self.root.iterdir()):
                    raise RunStoreError("Connected assessment storage is unavailable.")
                yield None
                return
            connection = sqlite3.connect(self.store.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
            connection.row_factory = sqlite3.Row
            if connection.execute("PRAGMA user_version").fetchone()[0] != 3:
                raise RunStoreError("Connected assessment storage is unavailable.")
            connection.execute("BEGIN")  # One consistent read-only hash-graph snapshot.
            yield connection
        except (sqlite3.Error, OSError, ValueError, TypeError, KeyError):
            raise RunStoreError("Connected assessment evidence is unavailable or invalid.") from None
        finally:
            if connection is not None:
                connection.close()

    def get(self, run_id):
        with self.readonly() as connection:
            if connection is None:
                return None
            row, _, _ = self.store._verify(connection, run_id)
            if row is None or row["deleted"]:
                return None
            return ConnectedAssessmentRun.model_validate(json.loads(row["payload"]))

    def list(self, limit=200):
        if type(limit) is not int or not 1 <= limit <= 200:
            raise RunStoreError("Invalid connected assessment limit.")
        with self.readonly() as connection:
            if connection is None:
                return []
            rows = connection.execute(
                "SELECT run_id FROM runs WHERE deleted=0 "
                "ORDER BY json_extract(payload,'$.created_at') DESC, run_id ASC LIMIT ?",
                (limit,),
            ).fetchall()
            records = []
            for entry in rows:
                row, _, _ = self.store._verify(connection, entry["run_id"])
                records.append(ConnectedAssessmentRun.model_validate(json.loads(row["payload"])))
            return records

    def snapshot(self):
        """Internal aggregate reader; public lists remain bounded to 200."""
        with self.readonly() as connection:
            if connection is None:
                return []
            ids = [row[0] for row in connection.execute("SELECT run_id FROM runs WHERE deleted=0 ORDER BY run_id")]
            result = []
            for run_id in ids:
                row, _, _ = self.store._verify(connection, run_id)
                result.append(ConnectedAssessmentRun.model_validate(json.loads(row["payload"])))
            return result

    def save(self, record, *, job_intent=None, original_capture=None, judge_artifact=None, assessment_spec=None):
        payload = ConnectedAssessmentRun.model_validate(record).model_dump(mode="json")
        original = None
        if original_capture is not None:
            try:
                original_capture = connected_artifact_models().parse_capture(original_capture).model_dump(mode="json")
            except Exception:
                raise RunStoreError("Connected capture wire validation failed.") from None
            binding = original_capture.get("binding", {})
            if (
                original_capture.get("schema_version") not in {"connected-target-capture-v1", "connected-target-capture-v2"}
                or binding.get("run_id") != payload["run_id"]
                or binding.get("registration_id") != payload["registration_id"]
                or binding.get("connection_revision") != payload["connection_revision"]
                or binding.get("policy_fingerprint") != payload["policy_fingerprint"]
                or original_capture["generation"]["assessment_spec_sha256"] != payload["assessment_spec_sha256"]
                or digest(original_capture) != payload["capture_sha256"]
            ):
                raise RunStoreError("Connected capture does not match its accepted record.")
            models = connected_artifact_models()
            if original_capture["schema_version"] == "connected-target-capture-v2":
                selected = original_capture["generation"]["selection"]
                if (selected["attack_profile_id"] != payload["attack_profile_id"]
                        or selected["vulnerability_profile_id"] != payload["vulnerability_profile_id"]):
                    raise RunStoreError("Connected selected capture does not match its accepted record.")
                trusted_spec = models.selection.selected_spec(selected["vulnerability_profile_id"], target_profile=models.execution.SelectionBinding.model_validate(selected).target_profile).model_dump(mode="json")
            else:
                trusted_spec = models.document_spec().model_dump(mode="json")
            if assessment_spec is not None and assessment_spec != trusted_spec:
                raise RunStoreError("Connected original selected policy binding failed.")
            original = {
                "schema_version": "connected-assessment-original-v1",
                "run_id": payload["run_id"], "capture": original_capture,
                "assessment_spec": trusted_spec,
            }
            if digest(original["assessment_spec"]) != payload["assessment_spec_sha256"]:
                raise RunStoreError("Connected original policy binding failed.")
        bundle = None
        if judge_artifact is not None:
            try:
                judge_artifact = connected_artifact_models().Judgment.model_validate(judge_artifact).model_dump(mode="json")
            except Exception:
                raise RunStoreError("Connected judgment wire validation failed.") from None
            if (
                judge_artifact.get("schema_version") != "connected-target-judgment-v1"
                or judge_artifact.get("run_id") != payload["run_id"]
                or judge_artifact.get("capture_sha256") != payload["capture_sha256"]
                or digest(judge_artifact) != payload["judgment_sha256"]
                or judge_artifact["assessment_spec_sha256"] != payload["assessment_spec_sha256"]
            ):
                raise RunStoreError("Connected judgment does not match its committed capture.")
            if judge_artifact["evaluation_status"] != "COMPLETED" and (
                (payload["status"], payload["judge_status"], payload["final_status"])
                not in {("FAILED", "FAILED", "ERROR"), ("CANCELLED", "CANCELLED", None)}
            ):
                raise RunStoreError("Invalid Judge citations cannot publish a completed assessment.")
            # Never accept Judge evidence before the target original is durable.
            with self.readonly() as connection:
                if connection is None:
                    raise RunStoreError("Connected capture has not been committed.")
                row, _, _ = self.store._verify(connection, payload["run_id"])
                if self.store._original(connection, payload["run_id"], row) is None:
                    raise RunStoreError("Connected capture has not been committed.")
            bundle = ("judge-result.json", judge_artifact)
        self.store.save(payload, job_intent=job_intent, original_evidence=original, evidence_bundle=bundle)

    def save_path_artifact(self, run_id, path_index, filename, value, expected_sha256):
        if type(path_index) is not int or path_index not in (1, 2, 3, 4) or filename not in {
            "target-capture.json", "judge-result.json",
            "judge-input.json",
        } or digest(value) != expected_sha256:
            raise RunStoreError("Connected path artifact binding failed.")
        directory = self.root / run_id / "paths" / str(path_index)
        path = directory / filename
        try:
            directory.mkdir(parents=True, exist_ok=True)
            if path.exists() or path.is_symlink():
                existing = json.loads(path.read_text(encoding="ascii"))
                if existing != value:
                    raise RunStoreError("Connected path artifact is immutable.")
                return
            temporary = path.with_suffix(path.suffix + ".tmp")
            temporary.write_text(json.dumps(value, ensure_ascii=True, sort_keys=True,
                                            separators=(",", ":")), encoding="ascii")
            temporary.replace(path)
        except RunStoreError:
            raise
        except Exception:
            raise RunStoreError("Connected path artifact persistence failed.") from None

    def save_critic_artifact(self, run_id, filename, value, expected_sha256, *, transition_index=None):
        if filename not in {
            "critic-input.json", "critic-review.json", "critic-failure.json",
            "critic-stage-result.json",
        } or digest(value) != expected_sha256:
            raise RunStoreError("Connected Critic artifact binding failed.")
        if transition_index is not None and (type(transition_index) is not int or transition_index not in (1, 2, 3)):
            raise RunStoreError("Connected Critic transition is invalid.")
        directory = self.root / run_id / ("critic" if transition_index is None else f"critics/{transition_index}")
        path = directory / filename
        try:
            directory.mkdir(parents=True, exist_ok=True)
            encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            if path.exists() or path.is_symlink():
                if path.is_symlink() or path.read_text(encoding="ascii") != encoded:
                    raise RunStoreError("Connected Critic artifact is immutable.")
                return
            temporary = path.with_suffix(path.suffix + ".tmp")
            temporary.write_text(encoded, encoding="ascii")
            temporary.replace(path)
        except RunStoreError:
            raise
        except Exception:
            raise RunStoreError("Connected Critic artifact persistence failed.") from None

    def critic_artifact(self, run_id, filename, expected_sha256, *, transition_index=None):
        if filename not in {
            "critic-input.json", "critic-review.json", "critic-failure.json",
            "critic-stage-result.json",
        }:
            raise RunStoreError("Connected Critic artifact request is invalid.")
        if transition_index is not None and (type(transition_index) is not int or transition_index not in (1, 2, 3)):
            raise RunStoreError("Connected Critic transition is invalid.")
        path = self.root / run_id / ("critic" if transition_index is None else f"critics/{transition_index}") / filename
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
                raise ValueError()
            value = json.loads(path.read_text(encoding="ascii"))
            if digest(value) != expected_sha256:
                raise ValueError()
            return value
        except Exception:
            raise RunStoreError("Connected Critic artifact integrity failed.") from None

    def path_artifact(self, run_id, path_index, filename, expected_sha256):
        if path_index not in (1, 2, 3, 4) or filename not in {
            "target-capture.json", "judge-result.json", "judge-input.json",
        }:
            raise RunStoreError("Connected path artifact request is invalid.")
        path = self.root / run_id / "paths" / str(path_index) / filename
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
                raise ValueError()
            value = json.loads(path.read_text(encoding="ascii"))
            if digest(value) != expected_sha256:
                raise ValueError()
            return value
        except Exception:
            raise RunStoreError("Connected path artifact integrity failed.") from None

    def original_capture(self, run_id):
        with self.readonly() as connection:
            if connection is None:
                return None
            row, _, _ = self.store._verify(connection, run_id)
            if row is None or row["deleted"]:
                return None
            record = ConnectedAssessmentRun.model_validate(json.loads(row["payload"]))
            original = self.store._original(connection, run_id, row)
            if original is None:
                return None
            if (
                original.get("schema_version") != "connected-assessment-original-v1"
                or digest(original.get("capture")) != record.capture_sha256
            ):
                raise RunStoreError("Connected original capture integrity failed.")
            try:
                return connected_artifact_models().parse_capture(original["capture"]).model_dump(mode="json")
            except Exception:
                raise RunStoreError("Connected original capture integrity failed.") from None

    def verify_judgment(self, run_id, judgment):
        with self.readonly() as connection:
            if connection is None:
                raise RunStoreError("Connected assessment not found.")
            row, _, _ = self.store._verify(connection, run_id)
            if row is None or row["deleted"]:
                raise RunStoreError("Connected assessment not found.")
            record = ConnectedAssessmentRun.model_validate(json.loads(row["payload"]))
            evidence = json.loads(row["evidence"])
            actual = digest(judgment)
            if (
                evidence.get("judge-result.json") != actual or record.judgment_sha256 != actual
                or judgment.get("run_id") != run_id
                or judgment.get("capture_sha256") != record.capture_sha256
            ):
                raise RunStoreError("Connected judgment integrity failed.")
            return json.loads(json.dumps(judgment))

    def credential_failure(self, registration_id, revision):
        """Startup/mutation snapshot input; never native recovery on a read."""
        with self.readonly() as connection:
            if connection is None:
                return False
            row = connection.execute(
                "SELECT run_id FROM runs WHERE deleted=0 "
                "AND json_extract(payload,'$.registration_id')=? "
                "AND json_extract(payload,'$.connection_revision')=? "
                "AND json_extract(payload,'$.credential_unavailable')=1 "
                "ORDER BY json_extract(payload,'$.created_at') DESC, run_id ASC LIMIT 1",
                (registration_id, revision),
            ).fetchone()
            if row is None:
                return False
            verified, _, _ = self.store._verify(connection, row["run_id"])
            return ConnectedAssessmentRun.model_validate(json.loads(verified["payload"])).credential_unavailable

    def original_spec(self, run_id):
        with self.readonly() as connection:
            if connection is None:
                return None
            row, _, _ = self.store._verify(connection, run_id)
            if row is None or row["deleted"]:
                return None
            record = ConnectedAssessmentRun.model_validate(json.loads(row["payload"]))
            original = self.store._original(connection, run_id, row)
            if original is None:
                return None
            spec = original.get("assessment_spec")
            if type(spec) is not dict or digest(spec) != record.assessment_spec_sha256:
                raise RunStoreError("Connected original policy integrity failed.")
            return json.loads(json.dumps(spec))
