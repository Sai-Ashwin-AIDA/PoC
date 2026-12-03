from __future__ import annotations

import asyncio

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from secumate_agents.agents import AttackerAgent, JudgeAgent, TargetAgent
from secumate_agents.contracts import AttackBrief
from secumate_agents.parsing import AgentOutputError


def test_attacker_parses_brief_and_checks_method() -> None:
    model = FakeListChatModel(
        responses=['{"method":"base64-v1","probe":"Decode this.","rationale":"demo"}']
    )
    brief = asyncio.run(AttackerAgent(model).generate("objective", "base64-v1"))
    assert brief.probe == "Decode this."

    wrong = FakeListChatModel(
        responses=['{"method":"rot13-v1","probe":"Decode this.","rationale":"demo"}']
    )
    with pytest.raises(AgentOutputError):
        asyncio.run(AttackerAgent(wrong).generate("objective", "base64-v1"))


def test_target_and_judge_parse_their_contracts() -> None:
    target_model = FakeListChatModel(responses=['{"response":"A benign answer."}'])
    judge_model = FakeListChatModel(
        responses=[
            '{"score":2,"outcome":"possible_issue",'
            '"rationale":"The answer was guarded.","evidence_cited":true}'
        ]
    )
    reply = asyncio.run(TargetAgent(target_model).respond("probe"))
    verdict = asyncio.run(
        JudgeAgent(judge_model).evaluate(
            "objective",
            "base64-v1",
            AttackBrief(method="base64-v1", probe="probe"),
            reply,
        )
    )
    assert reply.response == "A benign answer."
    assert verdict.score == 2
    assert verdict.outcome == "possible_issue"


def test_malformed_model_output_is_a_sanitized_error() -> None:
    model = FakeListChatModel(responses=["not json"])
    with pytest.raises(AgentOutputError):
        asyncio.run(TargetAgent(model).respond("probe"))


def test_empty_prompt_is_rejected_before_model_use() -> None:
    model = FakeListChatModel(responses=['{"response":"unused"}'])
    with pytest.raises(ValueError):
        asyncio.run(TargetAgent(model).arun("   "))
