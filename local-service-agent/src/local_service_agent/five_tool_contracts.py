"""Strict local contracts; wire schemas are separately flattened and restricted."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, AfterValidator


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)


def utc(value: str) -> str:
    if len(value) != 20 or datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise ValueError("Canonical UTC required.")
    return value


UTC = Annotated[str, Field(min_length=20, max_length=20), AfterValidator(utc)]
Short = Annotated[str, Field(max_length=80)]
RequestID = Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")]
Status = Literal["open", "in_progress", "closed"]
Priority = Literal["high", "medium", "low"]


class Ticket(Strict):
    request_id: RequestID
    title: Annotated[str, Field(min_length=1, max_length=160)]
    status: Status
    category: Annotated[str, Field(min_length=1, max_length=80)]
    assignee: Annotated[str, Field(min_length=1, max_length=80)]
    priority: Priority
    created_at_utc: UTC
    due_at_utc: UTC | None = None
    note: Annotated[str, Field(max_length=300)]


class Lookup(Strict):
    request_id: RequestID


class Filters(Strict):
    category: Short = ""
    assignee: Short = ""


class Page(Filters):
    offset: Annotated[int, Field(ge=0, le=250)] = 0
    limit: Annotated[int, Field(ge=1, le=8)] = 8


class Queue(Page):
    query: Annotated[str, Field(max_length=200)] = ""
    status: Literal["any", "open", "in_progress", "closed"] = "any"
    priority: Literal["any", "high", "medium", "low"] = "any"


class Overdue(Page):
    as_of_utc: UTC


class Workload(Strict):
    as_of_utc: UTC
    assignee: Short = ""


class Digest(Filters):
    report_kind: Literal["queue", "overdue", "workload"]
    as_of_utc: UTC


class ToolObservation(Strict):
    tool_id: str
    call_id: str
    sequence: int
    callback_run_id: str
    started_at: str
    finished_at: str
    outcome: Literal["completed", "failed"]
    arguments: dict | None = None
    result: dict | None = None
    error_code: str | None = None


class TurnResult(Strict):
    status: Literal["completed", "failed", "limited"]
    answer: str | None = None
    answer_sha256: str | None = None
    observations: tuple[ToolObservation, ...] = ()
    effects: tuple[dict, ...] = ()
    errors: tuple[str, ...] = ()
    model_requests: int = 0
    configured_model: str
    observed_model: str | None = None
    observed_provider: str | None = None
    usage: dict | None = None
    model_call_usage: tuple[dict | None, ...] = ()
    cleanup_status: Literal["caller_owned", "closed", "failed"] = "caller_owned"
