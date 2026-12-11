"""Run source tests without dotenv, providers, network or installed-package writes."""

import os
from pathlib import Path
import socket
import sys
from contextvars import ContextVar

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "local-agent-adapter/src"))
sys.path.insert(0, str(ROOT / "apps/api/src"))
sys.path.insert(0, str(ROOT / "local-document-agent/src"))
# Disposable no-pip venv reuses read-only installed fixture dependencies.
# No editable installation, .pth mutation or configuration import.
if not (Path(sys.prefix) / "Lib/site-packages/pytest").exists():
    sys.path.append(str(ROOT / "local-document-agent/.venv/Lib/site-packages"))
for key in list(os.environ):
    if any(part in key.upper() for part in ("TOKEN", "API_KEY", "PROVIDER")):
        os.environ.pop(key, None)
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"


def blocked(*args, **kwargs):
    raise RuntimeError("Network is forbidden in universal offline verification.")


_socketpair = socket.socketpair
_connect = socket.socket.connect
_internal_pair = ContextVar("internal_asyncio_socketpair", default=False)


def internal_socketpair(*args, **kwargs):
    # Windows asyncio constructs a private loopback self-pipe synchronously.
    # Only this stdlib operation may connect; fixtures cannot use network.
    token = _internal_pair.set(True)
    try:
        return _socketpair(*args, **kwargs)
    finally:
        _internal_pair.reset(token)


def connect(sock, address):
    if _internal_pair.get() and isinstance(address, tuple) and address[0] == "127.0.0.1":
        return _connect(sock, address)
    return blocked()


socket.socketpair = internal_socketpair
socket.create_connection = blocked
socket.getaddrinfo = blocked
socket.socket.connect = connect
socket.socket.connect_ex = blocked

import pytest

raise SystemExit(pytest.main(sys.argv[1:] or [str(ROOT / "local-agent-adapter/tests")]))
