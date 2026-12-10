"""Real OpenRouter model with explicit consent and an injectable HTTP transport."""

from contextlib import contextmanager
import os
from pathlib import Path

import httpx
from dotenv import dotenv_values


BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "nvidia/nemotron-3.5-super-vl:free"


class SetupError(ValueError):
    pass


class QuietSDKLogger:
    def debug(self, *_args, **_kwargs):
        pass

    info = warning = error = debug


class DisabledAsyncClient:
    """Resource-free async transport: this package's provider is sync-only.

    Supplying it prevents the SDK from silently allocating an unowned AsyncClient.
    """
    async def send(self, *args, **kwargs):
        raise RuntimeError("Synchronous provider only.")

    def build_request(self, *args, **kwargs):
        raise RuntimeError("Synchronous provider only.")

    async def aclose(self):
        pass


@contextmanager
def open_model(root: Path, *, transport: httpx.BaseTransport | None = None, settings=None):
    if settings is not None:
        settings.require_inference()
        config = {"OPENROUTER_API_KEY": settings.api_key.get_secret_value(),
                  "OPENROUTER_MODEL": settings.model, "ALLOW_OPENROUTER_SERVICE_TRANSMISSION": "true"}
    else:
        config = {**dotenv_values(root / ".env", interpolate=False), **os.environ}
    key = (config.get("OPENROUTER_API_KEY") or "").strip()
    model = (config.get("OPENROUTER_MODEL") or DEFAULT_MODEL).strip()
    if not key:
        raise SetupError("Set OPENROUTER_API_KEY in the agent's private .env file.")
    if config.get("ALLOW_OPENROUTER_SERVICE_TRANSMISSION") != "true":
        raise SetupError("Set ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true to authorize model use.")
    if any(str(config.get(name, "")).strip().lower() not in {"", "false", "0", "no", "none"}
           for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING")):
        raise SetupError("Disable LangChain and LangSmith tracing for service inference.")

    from langchain_openrouter import ChatOpenRouter
    from openrouter import OpenRouter

    with httpx.Client(transport=transport, trust_env=False, follow_redirects=False) as client:
        with OpenRouter(api_key=key, server_url=BASE_URL, client=client,
                        async_client=DisabledAsyncClient(), retry_config=None,
                        timeout_ms=30_000, debug_logger=QuietSDKLogger()) as sdk:
            yield ChatOpenRouter(
                client=sdk, api_key=key, base_url=BASE_URL, model=model,
                temperature=0, max_tokens=1024, timeout=30_000, max_retries=0,
                streaming=False, verbose=False, cache=False, trace=None,
                app_title="Local Service Agent",
                openrouter_provider={"allow_fallbacks": False, "require_parameters": True},
            )
