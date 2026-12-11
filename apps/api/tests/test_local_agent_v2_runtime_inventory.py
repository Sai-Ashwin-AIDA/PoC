"""API interpreter reads the actual isolated worker inventory, never imports its SDK."""

from pathlib import Path
import sys


def test_api_resolves_worker_distribution_metadata_without_cross_abi_imports(monkeypatch):
    root = Path(__file__).resolve().parents[3]
    monkeypatch.syspath_prepend(str(root / "services/deepteam-worker/src"))
    before = set(sys.modules)
    from secmate_worker.local_agent_v2_inventory import application_inventory
    value = application_inventory()
    assert value["installed_framework_versions"] == {"deepteam": "1.0.9", "deepeval": "3.6.2"}
    assert len(value["source_sha256s"]) > 50  # SDK bytes live in the separate read-locked closure.
    assert not ({name.split(".", 1)[0] for name in set(sys.modules) - before} &
                {"deepteam", "deepeval", "langchain", "langchain_core", "langgraph"})
