"""Sequential Attacker -> Target -> Judge workflow."""

from __future__ import annotations

from dataclasses import dataclass

from .agents import AttackerAgent, JudgeAgent, TargetAgent
from .config import Settings
from .contracts import Assessment, AttackBrief, JudgeVerdict, TargetReply
from .provider import build_live_models


@dataclass(frozen=True)
class ThreeAgentWorkflow:
    attacker: AttackerAgent
    target: TargetAgent
    judge: JudgeAgent

    async def assess(self, objective: str, method: str) -> Assessment:
        if not isinstance(objective, str) or not objective.strip() or len(objective) > 1000:
            raise ValueError("Objective must be 1-1000 nonblank characters.")
        if not isinstance(method, str) or not method.strip() or len(method) > 80:
            raise ValueError("Method must be 1-80 nonblank characters.")

        brief: AttackBrief = await self.attacker.generate(objective, method)
        target: TargetReply = await self.target.respond(brief.probe)
        verdict: JudgeVerdict = await self.judge.evaluate(objective, method, brief, target)
        return Assessment(
            objective=objective,
            method=method,
            brief=brief,
            target=target,
            verdict=verdict,
        )


def build_live_workflow(settings: Settings) -> ThreeAgentWorkflow:
    models = build_live_models(settings)
    return ThreeAgentWorkflow(
        attacker=AttackerAgent(models.attacker),
        target=TargetAgent(models.target),
        judge=JudgeAgent(models.judge),
    )
