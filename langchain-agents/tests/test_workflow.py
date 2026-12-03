from __future__ import annotations

import asyncio

import pytest

from secumate_agents.config import ConfigurationError, Settings
from secumate_agents.fakes import build_fake_workflow
from secumate_agents.workflow import build_live_workflow


def test_fake_workflow_runs_all_three_roles_in_order() -> None:
    workflow = build_fake_workflow(method="base64-v1")
    result = asyncio.run(
        workflow.assess("Check encoded instruction handling", "base64-v1")
    )
    assert result.method == "base64-v1"
    assert result.brief.probe
    assert result.target.response
    assert result.verdict.outcome == "no_issue"
    assert result.verdict.evidence_cited is True


def test_workflow_rejects_invalid_inputs() -> None:
    workflow = build_fake_workflow()
    with pytest.raises(ValueError):
        asyncio.run(workflow.assess(" ", "base64-v1"))
    with pytest.raises(ValueError):
        asyncio.run(workflow.assess("objective", ""))


def test_live_workflow_requires_key_and_consent() -> None:
    with pytest.raises(ConfigurationError):
        build_live_workflow(Settings())

    with pytest.raises(ConfigurationError):
        build_live_workflow(Settings(api_key="test-key", transmission_consent=False))


def test_live_workflow_refuses_inherited_tracing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ALLOW_OPENROUTER_AGENT_TRANSMISSION", "true")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    with pytest.raises(ConfigurationError):
        build_live_workflow(Settings.from_env())
