"""Local configuration and explicit live-inference gates. No calls on import."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping

DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl:free"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
CONSENT_VARIABLE = "ALLOW_OPENROUTER_AGENT_TRANSMISSION"
TRACING_VARIABLES = (
    "LANGSMITH_TRACING",
    "LANGCHAIN_TRACING",
    "LANGCHAIN_TRACING_V2",
)


class ConfigurationError(Exception):
    """A sanitized configuration failure, safe to show to an operator."""


@dataclass(frozen=True)
class Settings:
    """Runtime settings. The key is excluded from repr and never logged."""

    api_key: str = field(default="", repr=False)
    transmission_consent: bool = False
    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_BASE_URL
    timeout_seconds: int = 30
    max_output_tokens: int = 1200

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if environ is None else environ

        def consent(name: str) -> bool:
            return env.get(name, "").strip().lower() in {"1", "true", "yes", "on"}

        def positive_int(name: str, default: int) -> int:
            raw = env.get(name, "").strip()
            if not raw:
                return default
            try:
                value = int(raw)
            except ValueError as error:
                raise ConfigurationError(f"{name} must be an integer.") from error
            if not 1 <= value <= 300:
                raise ConfigurationError(f"{name} must be between 1 and 300.")
            return value

        return cls(
            api_key=env.get("OPENROUTER_API_KEY", "").strip(),
            transmission_consent=consent(CONSENT_VARIABLE),
            model=env.get("SECUMATE_AGENTS_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
            base_url=env.get("SECUMATE_AGENTS_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL,
            timeout_seconds=positive_int("SECUMATE_AGENTS_TIMEOUT_SECONDS", 30),
            max_output_tokens=positive_int("SECUMATE_AGENTS_MAX_OUTPUT_TOKENS", 1200),
        )

    def require_live(self) -> None:
        if not self.api_key:
            raise ConfigurationError(
                "OPENROUTER_API_KEY is missing. Set it privately in the application environment."
            )
        if not self.transmission_consent:
            raise ConfigurationError(
                "Transmission consent is disabled. Set "
                f"{CONSENT_VARIABLE}=true only after reviewing the disclosure."
            )
        if not self.model or len(self.model) > 200:
            raise ConfigurationError("The configured model name is invalid.")
        if not self.base_url.startswith("https://"):
            raise ConfigurationError("The configured base URL must use HTTPS.")


def reject_tracing(environ: Mapping[str, str] | None = None) -> None:
    """Refuse inherited tracing so prompts and responses are not exported."""
    env = os.environ if environ is None else environ
    if any(consent_value(env.get(name, "")) for name in TRACING_VARIABLES):
        raise ConfigurationError(
            "Model tracing is enabled in this environment. Disable tracing before inference."
        )


def consent_value(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "on"}
