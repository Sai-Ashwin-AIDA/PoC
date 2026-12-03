"""Strict parsing of agent text output. Errors never include raw model content."""

from __future__ import annotations

import json
from typing import TypeVar

from pydantic import ValidationError

from .contracts import StrictModel

T = TypeVar("T", bound=StrictModel)


class AgentOutputError(Exception):
    """The model output was empty, malformed, or outside the agreed contract."""


def parse_model_json(text: str, schema: type[T]) -> T:
    if not isinstance(text, str) or not text.strip():
        raise AgentOutputError("EMPTY_RESPONSE")
    start = text.find("{")
    if start < 0:
        raise AgentOutputError("NO_JSON_OBJECT")
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError as error:
        raise AgentOutputError("MALFORMED_JSON") from error
    if not isinstance(value, dict):
        raise AgentOutputError("JSON_OBJECT_REQUIRED")
    try:
        return schema.model_validate(value)
    except ValidationError as error:
        raise AgentOutputError("CONTRACT_MISMATCH") from error
