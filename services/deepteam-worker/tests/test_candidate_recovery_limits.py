import httpx
import pytest
import time

from secmate_worker.model_clients import ModelClientSettings, ModelErrorCode, ModelRequestError
from test_model_adapters import Reply, completion, configured_clients


@pytest.mark.asyncio
async def test_long_rate_limit_does_not_sleep_until_campaign_deadline():
    calls = []
    async def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"retry-after": "400"}, json={"error": {"code": "rate_limit_exceeded"}})
    clients = configured_clients(ModelClientSettings("fake", "", max_provider_wait_seconds=30), transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ModelRequestError) as caught:
            await clients.groq_structured("synthetic", "synthetic", Reply)
        assert caught.value.code == ModelErrorCode.RATE_LIMITED
        assert caught.value.retryable is False
        assert len(calls) == 1
        snapshot = await clients.budget_manager.snapshot()
        assert snapshot.provider_calls_in_flight == snapshot.tokens_reserved == 0
    finally:
        await clients.close()


@pytest.mark.asyncio
async def test_reported_quota_prevents_a_known_over_quota_request():
    calls = []
    async def handler(request):
        calls.append(request)
        return httpx.Response(200, headers={"x-ratelimit-remaining-tokens": "1", "x-ratelimit-reset-tokens": "6m30s"}, json=completion('{"status":"ok"}'))
    clients = configured_clients(ModelClientSettings("fake", "", max_provider_wait_seconds=30), transport=httpx.MockTransport(handler))
    try:
        assert (await clients.groq_structured("synthetic", "synthetic", Reply)).output.status == "ok"
        with pytest.raises(ModelRequestError) as caught:
            await clients.groq_structured("synthetic", "synthetic", Reply)
        assert caught.value.code == ModelErrorCode.RATE_LIMITED
        assert not caught.value.retryable
        assert len(calls) == 1
    finally:
        await clients.close()


@pytest.mark.asyncio
async def test_reported_short_quota_reset_paces_next_distinct_operation_without_retry():
    calls = []
    async def handler(request):
        calls.append(time.monotonic())
        headers = ({"x-ratelimit-remaining-tokens": "1",
                    "x-ratelimit-reset-tokens": "0.02s"} if len(calls) == 1 else {})
        return httpx.Response(200, headers=headers, json=completion('{"status":"ok"}'))
    clients = configured_clients(ModelClientSettings(
        "fake", "", max_provider_wait_seconds=1,
        provider_min_spacing_seconds=0, provider_max_spacing_seconds=0,
    ), transport=httpx.MockTransport(handler))
    try:
        assert (await clients.groq_structured("synthetic", "first", Reply)).output.status == "ok"
        assert (await clients.groq_structured("synthetic", "second", Reply)).output.status == "ok"
        assert len(calls) == 2
        assert calls[1] - calls[0] >= .015
        snapshot = await clients.budget_manager.snapshot()
        assert snapshot.provider_calls_attempted == snapshot.provider_calls_succeeded == 2
        assert snapshot.provider_calls_failed == 0
    finally:
        await clients.close()
