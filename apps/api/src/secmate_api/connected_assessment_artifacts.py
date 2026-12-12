"""Fixed, hash-bound import of new pure connected artifact DTOs only.

This is not a worker launcher and exposes no provider/gateway execution function.
An import-isolation failure is fatal; never broaden this boundary as a fallback.
"""
from dataclasses import dataclass
import hashlib
import importlib
from pathlib import Path
import sys
import threading


PURE_SOURCES = (
    "__init__.py", "contracts.py", "critic_contracts.py", "runtime_policy.py",
    "connected_assessment.py", "connected_assessment_judge.py", "connected_assessment_stage.py",
    "connected_evidence.py", "document_agent_contracts.py", "document_agent_profile.py",
    "document_agent_security.py", "evidence_inventory.py",
    "connected_selection.py",
    "connected_execution_contracts.py", "connected_attack_critic.py",
)
_mutex = threading.RLock()
_loaded = None


class ArtifactImportError(Exception):
    def __init__(self):
        super().__init__("CONNECTED_ARTIFACT_IMPORT_UNAVAILABLE")


def worker_source_directory():
    return Path(__file__).resolve().parents[4] / "services/deepteam-worker/src/secmate_worker"


def pure_source_hashes():
    try:
        root = worker_source_directory()
        return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in PURE_SOURCES}
    except OSError:
        raise ArtifactImportError() from None


@dataclass(frozen=True)
class ConnectedArtifactModels:
    TargetInput: type
    TargetResult: type
    JudgeInput: type
    JudgeResult: type
    JudgeEvidence: type
    Capture: type
    Judgment: type
    document_spec: object
    worker_hashes: object
    worker_source_names: tuple
    operation_limits: dict
    source_hashes: dict
    Generation: type
    Metadata: type
    Snapshot: type
    observations: object
    judgment_for_output: object
    Acknowledgment: type
    selection: object
    execution: object
    TargetInputV2: type
    TargetResultV2: type
    JudgeEvidenceV2: type
    CaptureV2: type
    parse_capture: object
    parse_target_input: object
    parse_target_result: object
    parse_judge_input: object
    parse_judge_stage_input: object
    parse_judge_stage_result: object
    critic: object


def _forbidden(name):
    return (
        name.startswith(("deepteam", "deepeval", "local_document_agent"))
        or name in {
            "dotenv", "secmate_api.main", "secmate_api.config",
            "secmate_worker.model_clients", "secmate_worker.model_adapters",
            "secmate_worker.document_agent_gateway", "secmate_worker.target_gateway",
        }
    )


def connected_artifact_models(expected_hashes=None):
    global _loaded
    with _mutex:
        try:
            actual = pure_source_hashes()
            if expected_hashes is not None and expected_hashes != actual:
                raise ArtifactImportError()
            if _loaded is not None:
                if _loaded.source_hashes != actual:
                    raise ArtifactImportError()
                return _loaded
            root = worker_source_directory().resolve()
            for name, module in tuple(sys.modules.items()):
                if name == "secmate_worker" or name.startswith("secmate_worker."):
                    filename = Path(module.__file__).resolve()
                    if filename.parent != root or filename.name not in PURE_SOURCES:
                        raise ArtifactImportError()
            before = set(sys.modules)
            sys.path.insert(0, str(root.parent))
            try:
                stage = importlib.import_module("secmate_worker.connected_assessment_stage")
                judge = importlib.import_module("secmate_worker.connected_assessment_judge")
                evidence = importlib.import_module("secmate_worker.connected_evidence")
                profile = importlib.import_module("secmate_worker.document_agent_profile")
                generation = importlib.import_module("secmate_worker.connected_assessment")
                wire = importlib.import_module("secmate_worker.document_agent_contracts")
                selection = importlib.import_module("secmate_worker.connected_selection")
                execution = importlib.import_module("secmate_worker.connected_execution_contracts")
                critic = importlib.import_module("secmate_worker.connected_attack_critic")
            finally:
                sys.path.remove(str(root.parent))
            if any(_forbidden(name) for name in set(sys.modules) - before):
                raise ArtifactImportError()
            for name in set(sys.modules) - before:
                if name == "secmate_worker" or name.startswith("secmate_worker."):
                    path = Path(sys.modules[name].__file__).resolve()
                    if path.parent != root or path.name not in PURE_SOURCES:
                        raise ArtifactImportError()
            if pure_source_hashes() != actual:
                raise ArtifactImportError()
            _loaded = ConnectedArtifactModels(
                stage.TargetStageInput, stage.TargetStageResult, stage.JudgeStageInput,
                stage.JudgeStageResult, judge.ConnectedJudgeInput, evidence.TargetCapture,
                evidence.JudgmentArtifact, profile.document_assessment_spec,
                stage.worker_source_hashes, stage.WORKER_SOURCES, dict(stage.OPERATION_LIMITS), dict(actual),
                generation.GenerationArtifact, wire.Metadata, wire.RunSnapshot,
                evidence.observations, judge.judgment_for_output,
                wire.Acknowledgement,
                selection,
                execution, stage.TargetStageInputV2, stage.TargetStageResultV2,
                judge.ConnectedJudgeInputV2, evidence.TargetCaptureV2,
                evidence.parse_capture, stage.parse_target_input, stage.parse_target_result,
                judge.parse_judge_input, stage.parse_judge_stage_input, stage.parse_judge_stage_result,
                critic,
            )
            return _loaded
        except Exception:
            raise ArtifactImportError() from None
