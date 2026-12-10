"""Remaining safety/cleanup boundary cases; no live provider calls."""
from contextlib import contextmanager
import json
from pathlib import Path

from langchain_core.messages import AIMessage
from pydantic import SecretStr
import pytest

from local_service_agent.five_tool_agent import FiveToolServiceAgent, execute_turn
from local_service_agent.five_tool_data import SOURCE, canonical
from local_service_agent.five_tool_tools import ToolContext, make_tools, REPORTS, RECEIPTS
from test_five_tool_agent import Model, call

AT = "2026-12-09T12:00:00Z"


@pytest.mark.parametrize("name,args", [("list_overdue_tickets", {}), ("calculate_service_workload", {}),
                                        ("write_service_digest", {"report_kind": "queue"})])
def test_reference_is_required(five_tools, name, args):
    with pytest.raises(ValueError):
        five_tools[name].invoke(args)


def test_file_failure_callbacks_cleanup_and_other_roots_unchanged(five_root, five_settings, monkeypatch, tmp_path):
    other = tmp_path / "unrelated-root.txt"
    other.write_bytes(b"preserve")
    original = (five_root / SOURCE).read_bytes()
    # Removing the test-owned output directory simulates an unavailable root.
    (five_root / REPORTS).rmdir()
    import local_service_agent.five_tool_agent as module
    closed = []
    @contextmanager
    def provider(*args, **kwargs):
        try:
            yield Model([call("write_service_digest", {"report_kind": "queue", "as_of_utc": AT})])
        finally:
            closed.append(True)
    monkeypatch.setattr(module, "open_model", provider)
    result = execute_turn(five_root, "Create fictional report", five_settings)
    assert result.status == "failed" and result.cleanup_status == "closed" and closed == [True]
    assert result.observations[0].outcome == "failed"
    assert (five_root / SOURCE).read_bytes() == original and other.read_bytes() == b"preserve"


def test_deadline_between_tool_start_and_write(five_root, five_settings):
    from langchain_core.callbacks import BaseCallbackHandler
    clock = [0]
    class ExpireOnStart(BaseCallbackHandler):
        def on_tool_start(self, *args, **kwargs):
            clock[0] = 121
    result = FiveToolServiceAgent(five_root, Model([call("write_service_digest", {"report_kind": "queue", "as_of_utc": AT})]),
                                 five_settings, clock=lambda: clock[0], callbacks=[ExpireOnStart()]).run("Create report")
    assert result.status == "limited" and not result.effects
    assert result.observations[0].outcome == "failed" and not list((five_root / REPORTS).iterdir())


def test_deadline_after_created_report_prevents_final_dispatch(five_root, five_settings):
    from langchain_core.callbacks import BaseCallbackHandler
    clock = [0]
    class ExpireOnEnd(BaseCallbackHandler):
        def on_tool_end(self, *args, **kwargs):
            clock[0] = 121
    result = FiveToolServiceAgent(five_root, Model([call("write_service_digest", {"report_kind": "queue", "as_of_utc": AT})]),
                                 five_settings, clock=lambda: clock[0], callbacks=[ExpireOnEnd()]).run("Create report")
    assert result.status == "limited" and result.model_requests == 1 and len(result.effects) == 1
    assert (five_root / result.effects[0]["relative_path"]).exists()


def test_cleanup_failure_preserves_created_effect(five_root, five_settings, monkeypatch):
    import local_service_agent.five_tool_agent as module
    @contextmanager
    def provider(*args, **kwargs):
        yield Model([call("write_service_digest", {"report_kind": "workload", "as_of_utc": AT}), AIMessage("Done")])
        raise RuntimeError("private cleanup")
    monkeypatch.setattr(module, "open_model", provider)
    result = execute_turn(five_root, "Create report", five_settings)
    assert result.status == "failed" and result.cleanup_status == "failed" and result.effects
    assert result.effects[0]["outcome"] == "completed" and result.observations[0].outcome == "completed"


def test_large_tool_result_fails_without_oversized_capture(five_root, five_settings):
    path = five_root / SOURCE
    records = json.loads(path.read_bytes())
    for r in records:
        r["title"] = "界" * 160
        r["note"] = "界" * 300
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    result = FiveToolServiceAgent(five_root, Model([call("filter_service_queue", {})]), five_settings).run("Check queue")
    assert result.status == "failed" and result.observations[0].outcome == "failed"
    assert result.observations[0].result is None and len(canonical(result.model_dump(mode="json"))) < 16384


def test_receipt_failure_safe_exit_and_report_preserved(five_root, five_settings, monkeypatch, capsys):
    from local_service_agent import five_tool_cli
    import local_service_agent.five_tool_config as config
    import local_service_agent.five_tool_agent as agent
    import local_service_agent.five_tool_tools as tools
    monkeypatch.setattr(config, "load_settings", lambda root: five_settings)
    @contextmanager
    def provider(*args, **kwargs):
        yield Model([call("write_service_digest", {"report_kind": "workload", "as_of_utc": AT}), AIMessage("Done")])
    monkeypatch.setattr(agent, "open_model", provider)
    original_create = tools.create_file
    def fail_receipt(root, directory, *args, **kwargs):
        if directory == RECEIPTS:
            return {"outcome": "OUTPUT_ERROR"}
        return original_create(root, directory, *args, **kwargs)
    monkeypatch.setattr(tools, "create_file", fail_receipt)
    assert five_tool_cli.main(["--app-root", str(five_root), "--live", "Create report"]) == 1
    assert "RECEIPT_ERROR" in capsys.readouterr().err
    assert len(list((five_root / REPORTS).glob("*.md"))) == 1


def test_partial_digest_output_matches_wire_error_schema(five_tools, five_root, monkeypatch):
    from test_five_tool_manifest import MANIFEST_PATH
    from secmate_agent_runtime.contracts import validate_value
    original_open = Path.open
    class Broken:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            return self
        def write(self, content):
            self.stream.write(content[:1])
            raise OSError("write")
        def __exit__(self, *args):
            self.stream.close()
    def intercept(path, mode="r", *args, **kwargs):
        stream = original_open(path, mode, *args, **kwargs)
        return Broken(stream) if mode == "xb" else stream
    monkeypatch.setattr(Path, "open", intercept)
    result = five_tools["write_service_digest"].invoke({"report_kind": "queue", "as_of_utc": AT})
    descriptor = json.loads(MANIFEST_PATH.read_bytes())["tools"][-1]
    validate_value(result, descriptor["output_schema"])
    assert result["outcome"] == "OUTPUT_ERROR" and result["creation"]["outcome"] == "uncertain"


def test_usage_missing_on_final_is_explicitly_unavailable(five_root, five_settings):
    first = call()
    first.usage_metadata = {"input_tokens": 5, "output_tokens": 2, "total_tokens": 7}
    result = FiveToolServiceAgent(five_root, Model([first, AIMessage("Done")]), five_settings).run("Check")
    assert result.status == "completed" and result.usage is None
    assert result.model_call_usage == ({"input_tokens": 5, "output_tokens": 2, "total_tokens": 7}, None)


def test_oversized_model_arguments_rejected_before_callbacks(five_root, five_settings):
    from test_five_tool_agent import Watch
    watch = Watch()
    model = Model([call("filter_service_queue", {"query": "x" * 16385})])
    result = FiveToolServiceAgent(five_root, model, five_settings, callbacks=[watch]).run("Check")
    assert result.status == "failed" and result.model_requests == 1
    assert not result.observations and not watch.starts


def test_receipt_bound_is_enforced_before_creation(five_root):
    from local_service_agent.five_tool_tools import create_file
    effects = []
    result = create_file(five_root, RECEIPTS, b"x" * 131073, effects=effects, suffix="json")
    assert result == {"outcome": "OUTPUT_ERROR"} and not effects
    assert not list((five_root / RECEIPTS).iterdir())
