"""One immutable settings snapshot; no inference or parent configuration search."""
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping

from dotenv import dotenv_values
from pydantic import SecretStr

from .provider import DEFAULT_MODEL, SetupError

TRACING = ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING")


@dataclass(frozen=True)
class Settings:
    api_key: SecretStr
    adapter_token: SecretStr = SecretStr("")
    model: str = DEFAULT_MODEL
    consent: bool = False
    tracing: bool = False

    def require_inference(self):
        if not self.api_key.get_secret_value():
            raise SetupError("OPENROUTER_API_KEY is required.")
        if not self.consent:
            raise SetupError("ALLOW_OPENROUTER_SERVICE_TRANSMISSION must be exactly true.")
        if self.tracing:
            raise SetupError("Tracing must be disabled.")
        if self.model != DEFAULT_MODEL:
            raise SetupError("The Phase 1 model route is fixed.")

    def guard(self, value):
        import json
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=True)
        for secret in (self.api_key, self.adapter_token):
            raw = secret.get_secret_value()
            if raw and (raw in text or json.dumps(raw, ensure_ascii=True)[1:-1] in text):
                raise ValueError("KNOWN_SECRET_ECHO")
        return value


def load_settings(root: Path, *, environment: Mapping[str, str] | None = None) -> Settings:
    values = {**dotenv_values(root / ".env", interpolate=False), **dict(os.environ if environment is None else environment)}
    return Settings(
        api_key=SecretStr((values.get("OPENROUTER_API_KEY") or "").strip()),
        adapter_token=SecretStr(values.get("LOCAL_SERVICE_AGENT_ADAPTER_TOKEN") or ""),
        model=(values.get("OPENROUTER_MODEL") or DEFAULT_MODEL).strip(),
        consent=values.get("ALLOW_OPENROUTER_SERVICE_TRANSMISSION") == "true",
        tracing=any(str(values.get(k, "")).strip().lower() not in {"", "false", "0", "no", "none"} for k in TRACING),
    )
