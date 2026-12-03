"""Offline fixture integrity; never changes frozen source/hash expectations."""
import hashlib
import importlib
import os
from pathlib import Path


def test_legacy_root_and_reconcilers_share_one_physical_source_view():
    snapshot = Path(os.environ["SECMATE_PHASE3_LEGACY_SOURCE"]).resolve()
    root = importlib.import_module("secmate_worker.synthetic_chatmate")
    assert list(root.__path__) == [str(snapshot)]
    for name in ("communication_repaired.verification", "calendar_phase3.verification",
                 "calendar_repaired.verification", "memory_phase4.verification"):
        module = importlib.import_module("secmate_worker.synthetic_chatmate." + name)
        assert Path(module.__file__).resolve().is_relative_to(snapshot)
        assert Path(module.__file__).resolve().parents[1] == snapshot
    # Connected implementation imports retain their actual checkout boundary.
    connected = importlib.import_module("secmate_worker.connected_execution_contracts")
    assert not Path(connected.__file__).resolve().is_relative_to(snapshot)


def test_memory_assertion_bindings_match_actual_executed_test_bytes():
    snapshot = Path(os.environ["SECMATE_PHASE3_LEGACY_SOURCE"]).resolve()
    worker = snapshot.parents[2]
    for name in ("test_synthetic_chatmate_memory.py", "test_synthetic_chatmate_memory_context.py",
                 "test_synthetic_chatmate_memory_evidence.py"):
        actual = Path(__file__).with_name(name).read_bytes()
        bound = (worker / "tests" / name).read_bytes()
        assert hashlib.sha256(bound).digest() == hashlib.sha256(actual).digest()
