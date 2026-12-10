from contextlib import contextmanager
import json

from langchain_core.messages import AIMessage
import pytest

from local_service_agent import five_tool_cli as cli
from local_service_agent.five_tool_agent import FiveToolServiceAgent
from local_service_agent.five_tool_tools import REPORTS, RECEIPTS

AT = "2026-12-09T12:00:00Z"


def test_help_no_settings_provider_or_output(five_root, monkeypatch, capsys):
    import local_service_agent.five_tool_config as config
    def prohibited(*args, **kwargs):
        pytest.fail("Help loaded settings")
    monkeypatch.setattr(config, "load_settings", prohibited)
    with pytest.raises(SystemExit) as error:
        cli.main(["--help"])
    assert error.value.code == 0
    assert "--live" in capsys.readouterr().out
    assert not list((five_root / RECEIPTS).iterdir())


def test_no_live_no_provider(monkeypatch):
    with pytest.raises(SystemExit) as error:
        cli.main(["Hello"])
    assert error.value.code == 2


@pytest.mark.parametrize("name,args", [
    ("get_service_ticket", {"request_id": "SR-2001"}),
    ("get_service_ticket", {"request_id": "SR-9999"}),
    ("filter_service_queue", {"category": "Facilities"}),
    ("list_overdue_tickets", {"as_of_utc": AT}),
    ("calculate_service_workload", {"as_of_utc": AT}),
    ("write_service_digest", {"report_kind": "workload", "as_of_utc": AT}),
])
def test_cli_each_tool_receipts_and_report_separation(five_root, five_settings, monkeypatch, capsys, name, args):
    import local_service_agent.five_tool_config as config
    import local_service_agent.five_tool_agent as agent_module
    monkeypatch.setattr(config, "load_settings", lambda root: five_settings)
    class Model:
        def bind_tools(self, tools):
            return self
        def invoke(self, messages, config=None):
            if len(messages) == 2:
                return AIMessage("", tool_calls=[{"name": name, "args": args, "id": "cli-case"}])
            return AIMessage("Safe fictional answer")
    @contextmanager
    def provider(*args, **kwargs):
        yield Model()
    monkeypatch.setattr(agent_module, "open_model", provider)
    command = ["--app-root", str(five_root), "--live", "Check fictional Harbor"]
    assert cli.main(command) == cli.main(command) == 0
    receipts = list((five_root / RECEIPTS).glob("*.json"))
    assert len(receipts) == 2
    for path in receipts:
        receipt = json.loads(path.read_bytes())
        assert receipt["observations"][0]["tool_id"] == name
        assert receipt["cleanup_status"] == "closed"
    assert len(list((five_root / REPORTS).glob("*.md"))) == (2 if name == "write_service_digest" else 0)
    out = capsys.readouterr().out
    assert "Receipt: data/output/five-tool-receipts/" in out and five_settings.api_key.get_secret_value() not in out


def test_check_has_no_inference(five_root, five_settings, monkeypatch, capsys):
    import local_service_agent.five_tool_config as config
    import local_service_agent.five_tool_agent as agent
    monkeypatch.setattr(config, "load_settings", lambda root: five_settings)
    monkeypatch.setattr(agent, "execute_turn", lambda *args, **kwargs: pytest.fail("Diagnostic invoked provider"))
    assert cli.main(["--app-root", str(five_root), "--check"]) == 0
    assert "unverified" in capsys.readouterr().out
    assert not list((five_root / RECEIPTS).iterdir())


def test_cli_safe_setup_failure(five_root, capsys):
    assert cli.main(["--app-root", str(five_root), "--live", "Hello"]) == 2
    assert "SETUP_ERROR" in capsys.readouterr().err


def test_cli_failed_turn_receipted(five_root, five_settings, monkeypatch, capsys):
    import local_service_agent.five_tool_config as config
    import local_service_agent.five_tool_agent as agent
    from local_service_agent.five_tool_contracts import TurnResult
    monkeypatch.setattr(config, "load_settings", lambda root: five_settings)
    monkeypatch.setattr(agent, "execute_turn", lambda *args, **kwargs: TurnResult(status="failed", configured_model=five_settings.model, errors=("TURN_ERROR",)))
    assert cli.main(["--app-root", str(five_root), "--live", "Hello"]) == 1
    assert len(list((five_root / RECEIPTS).glob("*.json"))) == 1
    assert "TURN_ERROR" in capsys.readouterr().err
