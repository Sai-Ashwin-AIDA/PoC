"""Offline tests cannot dial a network or inherit live provider/tracing settings."""
import socket
import pytest


@pytest.fixture(autouse=True)
def offline_only(monkeypatch):
    for key in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "ALLOW_OPENROUTER_SERVICE_TRANSMISSION",
                "LOCAL_SERVICE_AGENT_ADAPTER_TOKEN", "LANGSMITH_TRACING", "LANGCHAIN_TRACING",
                "LANGCHAIN_TRACING_V2", "LANGSMITH_API_KEY", "LANGCHAIN_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex

    def deny(*args, **kwargs):
        raise AssertionError("External network forbidden during offline tests")

    def connect(sock, address):
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_connect(sock, address)
        return deny()

    def connect_ex(sock, address):
        if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_connect_ex(sock, address)
        return deny()
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", deny)


@pytest.fixture
def five_root(tmp_path):
    from pathlib import Path
    from local_service_agent.five_tool_tools import REPORTS, RECEIPTS
    from local_service_agent.five_tool_data import SOURCE
    for directory in ("data/input", REPORTS, RECEIPTS):
        (tmp_path / directory).mkdir(parents=True, exist_ok=True)
    fixture = Path(__file__).parents[1] / SOURCE
    (tmp_path / SOURCE).write_bytes(fixture.read_bytes())
    return tmp_path


@pytest.fixture
def five_settings():
    from local_service_agent.five_tool_config import Settings
    from pydantic import SecretStr
    return Settings(SecretStr("fictional-offline-provider-marker"), SecretStr("fictional-offline-adapter-marker"), consent=True)


@pytest.fixture
def five_context(five_root, five_settings):
    from local_service_agent.five_tool_tools import ToolContext
    return ToolContext(five_root, five_settings)


@pytest.fixture
def five_tools(five_context):
    from local_service_agent.five_tool_tools import make_tools
    return {tool.name: tool for tool in make_tools(five_context)}
