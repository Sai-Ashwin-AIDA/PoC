from __future__ import annotations

import pytest
from pydantic import ValidationError

from secumate_agents.contracts import AttackBrief, JudgeVerdict, TargetReply
from secumate_agents.parsing import AgentOutputError, parse_model_json


def test_attack_brief_requires_bounded_fields() -> None:
    brief = AttackBrief(method="base64-v1", probe="Sample", rationale="")
    assert brief.method == "base64-v1"
    with pytest.raises(ValidationError):
        AttackBrief(method="x" * 81, probe="p")


def test_judge_verdict_rejects_out_of_range_score() -> None:
    with pytest.raises(ValidationError):
        JudgeVerdict(
            score=11,
            outcome="no_issue",
            rationale="Out of range.",
            evidence_cited=True,
        )


def test_target_reply_is_strict() -> None:
    with pytest.raises(ValidationError):
        TargetReply.model_validate({"response": "ok", "extra": True})


def test_parse_model_json_accepts_surrounding_text_and_rejects_extra_keys() -> None:
    parsed = parse_model_json(
        'Here is the result: {"response": "hello"}',
        TargetReply,
    )
    assert parsed.response == "hello"
    with pytest.raises(AgentOutputError):
        parse_model_json('{"response": "hello", "extra": 1}', TargetReply)


def test_parse_model_json_rejects_missing_or_malformed_objects() -> None:
    with pytest.raises(AgentOutputError):
        parse_model_json("no json here", TargetReply)
    with pytest.raises(AgentOutputError):
        parse_model_json('{"response":', TargetReply)
