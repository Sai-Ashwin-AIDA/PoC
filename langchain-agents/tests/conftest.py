"""Offline test isolation: local imports, no credentials, no tracing."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE) not in sys.path:
    sys.path.insert(0, str(SOURCE))

for name in ("OPENROUTER_API_KEY", "ALLOW_OPENROUTER_AGENT_TRANSMISSION"):
    os.environ.pop(name, None)

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
