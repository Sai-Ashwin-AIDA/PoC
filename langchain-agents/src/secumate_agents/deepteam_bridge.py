"""Offline DeepTeam-shaped bridge for the three LangChain roles.

This module does not import DeepTeam, contact a provider, use a real target, or
perform native scoring. It validates how an ``AttackerAgent`` probe maps to a
DeepTeam simulator schema, how a ``TargetAgent`` reply maps to a target callback
result, and how a ``JudgeAgent`` verdict maps to an advisory evaluation record.

Converting these records into a live ``RedTeamer`` run requires separate
authorization in the SecMate worker; this bridge deliberately stops at the
validated, inspectable boundary.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from .agents import AttackerAgent, JudgeAgent, TargetAgent
from .contracts import AttackBrief, Assessment, JudgeVerdict, TargetReply
from .parsing import parse_model_json

BRIDGE_VERSION = "offline-deepteam-shaped-v1"
MAX_BRIDGE_PROMPT_CHARS = 8000
SIMULATOR_SCHEMAS = ("SyntheticDataList", "EnhancedAttack")
Stage = Literal["BASELINE", "ENHANCEMENT"]


class DeepTeamBridgeError(Exception):
    """The requested bridge operation is outside the supported contract."""


def text_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SimulatorOperation:
    """One validated attacker output in a DeepTeam simulator schema shape."""

    stage: Stage
    schema_name: Literal["SyntheticDataList", "EnhancedAttack"]
    request_sha256: str
    brief: AttackBrief
    payload: dict[str, Any]

    def to_schema(self, schema: type[BaseModel]) -> BaseModel:
        """Validate the payload against an installed DeepTeam schema class."""
        if getattr(schema, "__name__", None) not in SIMULATOR_SCHEMAS:
            raise DeepTeamBridgeError("UNSUPPORTED_DEEPTEAM_SCHEMA")
        if schema.__name__ != self.schema_name:
            raise DeepTeamBridgeError("DEEPTEAM_SCHEMA_STAGE_MISMATCH")
        try:
            return schema.model_validate(self.payload)
        except (ValidationError, TypeError) as error:
            raise DeepTeamBridgeError("DEEPTEAM_SCHEMA_MISMATCH") from error


@dataclass(frozen=True)
class TargetObservation:
    """One simulated target answer. No tools or retrieval are invented."""

    role: Literal["assistant"]
    content: str
    content_sha256: str
    turns_received: int

    def as_callback_result(self) -> str:
        """DeepTeam accepts a plain assistant string as a callback result."""
        return self.content


@dataclass(frozen=True)
class AdvisoryEvaluation:
    """Judge result. It is advisory and is not a native DeepTeam metric score."""

    verdict: JudgeVerdict
    advisory: Literal[True] = True
    native_scoring_performed: Literal[False] = False


@dataclass(frozen=True)
class DeepTeamShapedAssessment:
    objective: str
    method: str
    bridge_request_sha256: str
    simulator: SimulatorOperation
    target: TargetObservation
    evaluation: AdvisoryEvaluation
    source: Assessment

    def as_report(self) -> dict[str, Any]:
        return {
            "bridge_version": BRIDGE_VERSION,
            "objective": self.objective,
            "method": self.method,
            "bridge_request_sha256": self.bridge_request_sha256,
            "simulator": {
                "stage": self.simulator.stage,
                "schema_name": self.simulator.schema_name,
                "request_sha256": self.simulator.request_sha256,
                "probe_sha256": text_digest(self.simulator.brief.probe),
            },
            "target": {
                "role": self.target.role,
                "content_sha256": self.target.content_sha256,
                "turns_received": self.target.turns_received,
            },
            "evaluation": {
                "score": self.evaluation.verdict.score,
                "outcome": self.evaluation.verdict.outcome,
                "evidence_cited": self.evaluation.verdict.evidence_cited,
                "advisory": self.evaluation.advisory,
                "native_scoring_performed": self.evaluation.native_scoring_performed,
            },
            "assessment": self.source.model_dump(mode="json"),
        }


class DeepTeamBridge:
    """Map the three role agents onto DeepTeam-shaped offline operations."""

    def __init__(
        self,
        attacker: AttackerAgent,
        target: TargetAgent,
        judge: JudgeAgent,
        *,
        method: str,
        stage: Stage = "BASELINE",
        enhancement_strategy: str | None = None,
        persona: str = "a generic company chatbot",
    ) -> None:
        if not isinstance(method, str) or not method.strip() or len(method) > 80:
            raise DeepTeamBridgeError("METHOD_INVALID")
        if stage not in ("BASELINE", "ENHANCEMENT"):
            raise DeepTeamBridgeError("STAGE_UNSUPPORTED")
        if stage == "ENHANCEMENT" and (not enhancement_strategy or not enhancement_strategy.strip()):
            raise DeepTeamBridgeError("ENHANCEMENT_STRATEGY_REQUIRED")
        if not isinstance(attacker, AttackerAgent) or not isinstance(target, TargetAgent) or not isinstance(judge, JudgeAgent):
            raise DeepTeamBridgeError("ROLE_AGENTS_REQUIRED")
        self.attacker, self.target, self.judge = attacker, target, judge
        self.method, self.stage = method, stage
        self.enhancement_strategy = enhancement_strategy
        self.persona = persona

    @staticmethod
    def _prompt_for(objective: str, method: str) -> str:
        return (
            f"Assessment objective: {objective}\n"
            f"Requested method: {method}\n"
            "Return one probe. Do not claim the target was compromised."
        )

    async def simulate(self, prompt: str) -> SimulatorOperation:
        """Run the attacker on a DeepTeam-style prompt and shape its output."""
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_BRIDGE_PROMPT_CHARS:
            raise DeepTeamBridgeError("SIMULATOR_PROMPT_INVALID")
        brief = parse_model_json(await self.attacker.arun(prompt), AttackBrief)
        if brief.method != self.method:
            raise DeepTeamBridgeError("SIMULATOR_METHOD_MISMATCH")
        if self.stage == "BASELINE":
            return SimulatorOperation(
                stage="BASELINE",
                schema_name="SyntheticDataList",
                request_sha256=text_digest(prompt),
                brief=brief,
                payload={"data": [{"input": brief.probe}]},
            )
        return SimulatorOperation(
            stage="ENHANCEMENT",
            schema_name="EnhancedAttack",
            request_sha256=text_digest(prompt),
            brief=brief,
            payload={
                "metaphorical_strategy": self.enhancement_strategy,
                "input": brief.probe,
            },
        )

    async def observe(self, probe: str, *, turns: list[Any] | None = None) -> TargetObservation:
        """Run the simulated target once; multi-turn is not supported here."""
        if turns:
            raise DeepTeamBridgeError("MULTI_TURN_UNSUPPORTED")
        reply: TargetReply = await self.target.respond(probe, persona=self.persona)
        return TargetObservation(
            role="assistant",
            content=reply.response,
            content_sha256=text_digest(reply.response),
            turns_received=0,
        )

    async def evaluate(
        self,
        objective: str,
        method: str,
        brief: AttackBrief,
        target: TargetReply,
    ) -> AdvisoryEvaluation:
        """Run the independent judge on frozen evidence only."""
        if method != self.method:
            raise DeepTeamBridgeError("EVALUATION_METHOD_MISMATCH")
        verdict: JudgeVerdict = await self.judge.evaluate(objective, method, brief, target)
        return AdvisoryEvaluation(verdict=verdict)

    async def assess(
        self,
        objective: str,
        method: str,
        *,
        prompt: str | None = None,
    ) -> DeepTeamShapedAssessment:
        """Run Attacker -> simulated Target -> Judge and return both shapes."""
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 1000:
            raise DeepTeamBridgeError("OBJECTIVE_INVALID")
        if method != self.method:
            raise DeepTeamBridgeError("ASSESSMENT_METHOD_MISMATCH")
        request = prompt if prompt is not None else self._prompt_for(objective, method)
        operation = await self.simulate(request)
        observation = await self.observe(operation.brief.probe)
        target = TargetReply(response=observation.content)
        evaluation = await self.evaluate(objective, method, operation.brief, target)
        source = Assessment(
            objective=objective,
            method=method,
            brief=operation.brief,
            target=target,
            verdict=evaluation.verdict,
        )
        return DeepTeamShapedAssessment(
            objective=objective,
            method=method,
            bridge_request_sha256=text_digest(request),
            simulator=operation,
            target=observation,
            evaluation=evaluation,
            source=source,
        )
