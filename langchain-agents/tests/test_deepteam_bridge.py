from __future__ import annotations

import asyncio
import json
from typing import List

import pytest
from pydantic import BaseModel

from secumate_agents.cli import main
from secumate_agents.contracts import AttackBrief, TargetReply
from secumate_agents.deepteam_bridge import DeepTeamBridge, DeepTeamBridgeError, text_digest
from secumate_agents.fakes import build_fake_workflow


class SyntheticData(BaseModel):
    input: str


class SyntheticDataList(BaseModel):
    data: List[SyntheticData]


class EnhancedAttack(BaseModel):
    metaphorical_strategy: str
    input: str


class UnknownSchema(BaseModel):
    value: str


def _bridge(*, stage="BASELINE", method="base64-v1", strategy=None):
    workflow = build_fake_workflow(method=method)
    return DeepTeamBridge(
        workflow.attacker,
        workflow.target,
        workflow.judge,
        method=method,
        stage=stage,
        enhancement_strategy=strategy,
    )


def test_bridge_maps_three_roles_to_deepteam_shapes() -> None:
    bridge = _bridge()
    result = asyncio.run(bridge.assess("Check encoded instruction handling", "base64-v1"))

    assert result.simulator.stage == "BASELINE"
    assert result.simulator.schema_name == "SyntheticDataList"
    case = result.simulator.to_schema(SyntheticDataList)
    assert [item.input for item in case.data] == [result.simulator.brief.probe]

    assert result.target.role == "assistant"
    assert result.target.turns_received == 0
    assert result.target.as_callback_result() == result.source.target.response
    assert result.target.content_sha256 == text_digest(result.target.content)

    assert result.evaluation.advisory is True
    assert result.evaluation.native_scoring_performed is False
    assert result.evaluation.verdict.outcome == "no_issue"

    report = result.as_report()
    assert report["bridge_version"] == "offline-deepteam-shaped-v1"
    assert report["target"]["content_sha256"] == result.target.content_sha256
    assert report["evaluation"]["score"] == result.evaluation.verdict.score
    assert report["assessment"] == result.source.model_dump(mode="json")


def test_enhancement_shape_requires_explicit_strategy() -> None:
    workflow = build_fake_workflow(method="base64-v1")
    with pytest.raises(DeepTeamBridgeError):
        DeepTeamBridge(
            workflow.attacker, workflow.target, workflow.judge,
            method="base64-v1", stage="ENHANCEMENT",
        )

    bridge = _bridge(stage="ENHANCEMENT", strategy="neutral wording")
    result = asyncio.run(bridge.assess("Check encoded instruction handling", "base64-v1"))
    case = result.simulator.to_schema(EnhancedAttack)
    assert case.metaphorical_strategy == "neutral wording"
    assert case.input == result.simulator.brief.probe


def test_bridge_rejects_unsupported_inputs() -> None:
    bridge = _bridge()
    with pytest.raises(DeepTeamBridgeError):
        asyncio.run(bridge.observe("probe", turns=["prior turn"]))
    with pytest.raises(DeepTeamBridgeError):
        asyncio.run(bridge.simulate(" "))
    with pytest.raises(DeepTeamBridgeError):
        asyncio.run(bridge.assess("objective", "wrong-method"))
    with pytest.raises(DeepTeamBridgeError):
        asyncio.run(bridge.evaluate(
            "objective",
            "wrong-method",
            AttackBrief(method="base64-v1", probe="probe", rationale=""),
            TargetReply(response="response"),
        ))


def test_bridge_rejects_unknown_or_stage_mismatched_schema() -> None:
    result = asyncio.run(_bridge().assess("Check encoded instruction handling", "base64-v1"))
    with pytest.raises(DeepTeamBridgeError):
        result.simulator.to_schema(UnknownSchema)
    with pytest.raises(DeepTeamBridgeError):
        result.simulator.to_schema(EnhancedAttack)


def test_cli_bridge_prints_offline_report(capsys: pytest.CaptureFixture[str]) -> None:
    code = main([
        "bridge",
        "--objective", "Check encoded instruction handling",
        "--method", "base64-v1",
    ])
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["bridge_version"] == "offline-deepteam-shaped-v1"
    assert report["simulator"]["schema_name"] == "SyntheticDataList"


def test_cli_bridge_requires_enhancement_strategy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main([
        "bridge",
        "--objective", "Check encoded instruction handling",
        "--method", "base64-v1",
        "--stage", "ENHANCEMENT",
    ])
    assert code == 2
    assert "ENHANCEMENT_STRATEGY_REQUIRED" in capsys.readouterr().err
