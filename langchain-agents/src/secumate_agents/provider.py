"""Live OpenRouter model construction. Imports SDKs only behind the consent gate."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from .config import ConfigurationError, Settings, reject_tracing


@dataclass(frozen=True)
class LiveModels:
    attacker: Any
    target: Any
    judge: Any


class QuietLogger:
    """Discard SDK payload diagnostics even if inherited DEBUG flags are set."""

    def debug(self, message: str, *args: Any, **kwargs: Any) -> None:
        return None

    def info(self, message: str, *args: Any, **kwargs: Any) -> None:
        return None

    def warning(self, message: str, *args: Any, **kwargs: Any) -> None:
        return None

    def error(self, message: str, *args: Any, **kwargs: Any) -> None:
        return None


def build_live_models(settings: Settings) -> LiveModels:
    """Construct three models after all configuration gates pass. No request is sent."""
    settings.require_live()
    reject_tracing(os.environ)

    try:
        from langchain_openrouter import ChatOpenRouter
        from openrouter import OpenRouter
    except ImportError as error:
        raise ConfigurationError("OpenRouter dependencies are not installed.") from error

    try:
        sdk = OpenRouter(
            api_key=settings.api_key,
            server_url=settings.base_url,
            retry_config=None,
            timeout_ms=settings.timeout_seconds * 1000,
            debug_logger=QuietLogger(),
        )
    except Exception as error:
        raise ConfigurationError("The OpenRouter SDK could not be configured.") from error

    common = dict(
        client=sdk,
        api_key=settings.api_key,
        base_url=settings.base_url,
        max_tokens=settings.max_output_tokens,
        timeout=settings.timeout_seconds * 1000,
        max_retries=0,
        streaming=False,
        verbose=False,
        cache=False,
        trace=None,
        session_id=None,
        app_url=None,
        app_title="SecMate Three Agents",
        openrouter_provider={"allow_fallbacks": False, "require_parameters": True},
    )

    def model(temperature: float) -> Any:
        try:
            return ChatOpenRouter(
                model=settings.model,
                temperature=temperature,
                **common,
            )
        except Exception as error:
            raise ConfigurationError("A role model could not be configured.") from error

    return LiveModels(
        attacker=model(0.2),
        target=model(0.2),
        judge=model(0),
    )
