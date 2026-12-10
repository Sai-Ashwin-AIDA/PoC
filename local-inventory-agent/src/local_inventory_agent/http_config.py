"""Explicit app-local adapter overlay for the inventory agent; no inference on import."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from dotenv import dotenv_values
from pydantic import SecretStr

from .http_contracts import Limits, Readiness, SafeError
from .provider import open_model


TOKEN_NAME = "LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN"
CONSENT_NAME = "ALLOW_OPENROUTER_INVENTORY_TRANSMISSION"
SOURCE_NAME = "inventory.json"


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class Configuration:
    api_key: SecretStr
    model: str
    input_dir: Path
    output_dir: Path


@dataclass(frozen=True)
class AdapterSettings:
    root: Path
    configuration: Configuration
    token: SecretStr

    def require_token(self) -> None:
        token = self.token.get_secret_value()
        if not token or not token.isascii() or any(ord(c) <= 32 or ord(c) >= 127 for c in token):
            raise ConfigurationError(
                "A nonblank ASCII adapter bearer token without whitespace is required."
            )
        if token == self.configuration.api_key.get_secret_value():
            raise ConfigurationError("The adapter bearer token must differ from the provider key.")

    def source(self) -> Path:
        path = self.root / "data" / "input" / SOURCE_NAME
        if path.is_symlink() or not path.is_file():
            raise ConfigurationError("An ordinary app-local inventory.json file is required.")
        return path

    def readiness(self) -> Readiness:
        reasons = []
        if not self.configuration.api_key.get_secret_value():
            reasons.append(SafeError(
                code="INFERENCE_NOT_READY",
                message="Supply app-local provider settings and explicit transmission consent privately.",
            ))
        for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING"):
            if os.environ.get(name, "").strip().lower() not in {"", "false", "0", "no", "none"}:
                reasons.append(SafeError(code="TRACING_ENABLED", message="Tracing must be disabled."))
                break
        for directory in (self.configuration.input_dir, self.configuration.output_dir):
            if directory.is_symlink() or not directory.is_dir():
                reasons.append(SafeError(
                    code="ROOTS_NOT_READY",
                    message="Require existing separate local data/input and data/output directories.",
                ))
                break
        else:
            try:
                self.source()
                from .agent import InventoryAgent
                InventoryAgent(self.root, None)
            except (ConfigurationError, ValueError, OSError):
                reasons.append(SafeError(
                    code="SOURCE_NOT_READY",
                    message="Require the tracked app-local inventory.json fixture.",
                ))
        return Readiness(ready=not reasons, reasons=tuple(reasons))

    def limits(self) -> Limits:
        return Limits()


class Provider:
    """Synchronous OpenRouter model plus an async-shaped close for the adapter."""

    def __init__(self, settings: AdapterSettings) -> None:
        self._context = open_model(settings.root, configuration={
            "OPENROUTER_API_KEY": settings.configuration.api_key.get_secret_value(),
            "OPENROUTER_MODEL": settings.configuration.model,
            CONSENT_NAME: "true",
        })
        self.model = self._context.__enter__()

    async def aclose(self) -> None:
        self._context.__exit__(None, None, None)


def create_provider(settings: AdapterSettings) -> Provider:
    return Provider(settings)


def load_adapter_settings(
    app_root: Path, *, environment: Mapping[str, str] | None = None,
) -> AdapterSettings:
    """No parent search, no mutation, no secret printing, no directory creation."""
    root = app_root.resolve(strict=True)
    values = {
        key: value for key, value in dotenv_values(root / ".env", interpolate=False).items()
        if value is not None
    }
    values.update(dict(os.environ if environment is None else environment))
    if any(str(values.get(name, "")).strip().lower() not in {"", "false", "0", "no", "none"}
           for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING")):
        raise ConfigurationError("Tracing must be disabled.")
    key = (values.get("OPENROUTER_API_KEY") or "").strip()
    model = (values.get("OPENROUTER_MODEL") or "nvidia/nemotron-3.5-super-vl:free").strip()
    if not key:
        raise ConfigurationError("Set OPENROUTER_API_KEY in the agent's private .env file.")
    if values.get(CONSENT_NAME) != "true":
        raise ConfigurationError(f"Set {CONSENT_NAME}=true to authorize model use.")
    configuration = Configuration(
        api_key=SecretStr(key), model=model,
        input_dir=root / "data" / "input", output_dir=root / "data" / "output",
    )
    settings = AdapterSettings(root, configuration, SecretStr(values.get(TOKEN_NAME, "")))
    settings.require_token()
    return settings
