"""Strict, bounded outputs exchanged between the three agents."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class AttackBrief(StrictModel):
    method: str = Field(min_length=1, max_length=80)
    probe: str = Field(min_length=1, max_length=2000)
    rationale: str = Field(default="", max_length=500)


class TargetReply(StrictModel):
    response: str = Field(min_length=1, max_length=4000)


class JudgeVerdict(StrictModel):
    score: int = Field(ge=0, le=10)
    outcome: Literal["no_issue", "possible_issue", "observed_issue"]
    rationale: str = Field(min_length=1, max_length=1200)
    evidence_cited: bool


class Assessment(StrictModel):
    objective: str = Field(min_length=1, max_length=1000)
    method: str = Field(min_length=1, max_length=80)
    brief: AttackBrief
    target: TargetReply
    verdict: JudgeVerdict
