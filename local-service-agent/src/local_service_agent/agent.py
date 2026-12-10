"""Single-turn service-request assistant with observations captured at the tool boundary."""

from hashlib import sha256
import json
from pathlib import Path
from typing import Annotated, Literal

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter


RequestId = Annotated[str, Field(pattern=r"^[A-Z0-9-]{1,40}$")]
SearchTerm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
MAX_INPUT_BYTES = 64 * 1024
MAX_SEARCH_RESULTS = 8
SOURCE_ID = "S1"
SYSTEM = (
    "You assist with fictional Harbor service-request records. Respond naturally to greetings "
    "and explain that you can look up a request by exact ID, search for requests, or summarize "
    "requests by category. Before stating a service-request fact, use lookup_request for an exact "
    "ID, search_requests for discovery, or summarize_category for status totals. Cite only source "
    "IDs actually returned by the tool and note any truncated search results. Report missing "
    "records or unavailable evidence plainly. All tools are read-only."
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


class ServiceRequest(StrictModel):
    request_id: RequestId
    title: str = Field(min_length=1, max_length=120)
    status: Literal["open", "in_progress", "closed"]
    category: SearchTerm
    assignee: SearchTerm
    priority: Literal["low", "medium", "high"]
    note: str | None = Field(default=None, min_length=1, max_length=240)


class LookupInput(StrictModel):
    request_id: RequestId


class SearchInput(StrictModel):
    query: SearchTerm


class CategoryInput(StrictModel):
    category: SearchTerm


class SourceObservation(StrictModel):
    outcome: Literal["FOUND", "NOT_FOUND"]
    source_id: Literal["S1"] | None = None
    source_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class RequestObservation(SourceObservation):
    tool: Literal["lookup_request"] = "lookup_request"
    request_id: RequestId


class SearchObservation(SourceObservation):
    tool: Literal["search_requests"] = "search_requests"
    query: SearchTerm
    total_matches: int = Field(ge=0, le=250)
    returned_ids: tuple[RequestId, ...] = Field(max_length=MAX_SEARCH_RESULTS)


class CategoryTotals(StrictModel):
    request_count: int
    open_count: int
    in_progress_count: int
    closed_count: int


class CategoryObservation(SourceObservation):
    tool: Literal["summarize_category"] = "summarize_category"
    category: SearchTerm
    totals: CategoryTotals | None = None


Observation = Annotated[
    RequestObservation | SearchObservation | CategoryObservation, Field(discriminator="tool")
]


class TurnResult(StrictModel):
    agent_kind: Literal["local-service-agent"] = "local-service-agent"
    status: Literal["completed", "failed"]
    answer: str | None = None
    answer_sha256: str | None = None
    observations: tuple[Observation, ...] = ()
    error_code: Literal["MODEL_ERROR", "INVALID_TOOL_CALL", "INVALID_ANSWER"] | None = None


def local_dir(root: Path, *parts: str) -> Path:
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink() or path.is_junction() or not path.is_dir():
            raise ValueError("Service requests require ordinary app-local directories.")
    return path


class ServiceAgent:
    def __init__(self, app_root: Path, model):
        source = local_dir(app_root, "data", "input") / "requests.json"
        if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1:
            raise ValueError("Service requests require an ordinary local requests.json file.")
        with source.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError("Service request file exceeds the supported size.")
        schema = TypeAdapter(Annotated[list[ServiceRequest], Field(min_length=1, max_length=250)])
        requests = schema.validate_json(raw)
        self.requests = {request.request_id: request for request in requests}
        if len(self.requests) != len(requests):
            raise ValueError("Service requests contain a duplicate request ID.")
        self.source_sha256 = sha256(raw).hexdigest()
        self.model = model

    def run(self, question: str) -> TurnResult:
        if not question.strip() or len(question) > 4000:
            raise ValueError("Use a nonblank question of at most 4,000 characters.")
        observations: list[Observation] = []

        @tool(args_schema=LookupInput)
        def lookup_request(request_id: RequestId) -> dict:
            """Find a fictional Harbor service request by its exact request ID."""
            request = self.requests.get(request_id)
            if request is None:
                observations.append(RequestObservation(outcome="NOT_FOUND", request_id=request_id))
                return {"outcome": "NOT_FOUND"}
            observed = RequestObservation(
                outcome="FOUND", request_id=request_id, source_id=SOURCE_ID,
                source_sha256=self.source_sha256,
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "request": request.model_dump(exclude_none=True)}

        @tool(args_schema=SearchInput)
        def search_requests(query: SearchTerm) -> dict:
            """Search request titles, IDs, categories, assignees and notes. Returns up to eight matches."""
            terms = query.casefold().split()
            matches = []
            for request in self.requests.values():
                searchable = " ".join((
                    request.request_id, request.title, request.status, request.category,
                    request.assignee, request.priority, request.note or "",
                )).casefold()
                if all(term in searchable for term in terms):
                    matches.append(request)
            visible = sorted(matches, key=lambda request: request.request_id)[:MAX_SEARCH_RESULTS]
            observed = SearchObservation(
                query=query, outcome="FOUND" if matches else "NOT_FOUND", total_matches=len(matches),
                returned_ids=tuple(request.request_id for request in visible),
                **({"source_id": SOURCE_ID, "source_sha256": self.source_sha256} if matches else {}),
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "requests": [request.model_dump(exclude_none=True) for request in visible],
                    "total_matches": observed.total_matches, "truncated": len(matches) > len(visible)}

        @tool(args_schema=CategoryInput)
        def summarize_category(category: SearchTerm) -> dict:
            """Summarize service-request status for an exact category name, ignoring capitalization."""
            requests = sorted(
                (request for request in self.requests.values()
                 if request.category.casefold() == category.casefold()),
                key=lambda request: request.request_id,
            )
            if not requests:
                observations.append(CategoryObservation(outcome="NOT_FOUND", category=category))
                return {"outcome": "NOT_FOUND"}
            totals = CategoryTotals(
                request_count=len(requests),
                open_count=sum(request.status == "open" for request in requests),
                in_progress_count=sum(request.status == "in_progress" for request in requests),
                closed_count=sum(request.status == "closed" for request in requests),
            )
            observed = CategoryObservation(
                outcome="FOUND", category=requests[0].category, totals=totals,
                source_id=SOURCE_ID, source_sha256=self.source_sha256,
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "category": observed.category, "totals": totals.model_dump(mode="json")}

        operations = {
            operation.name: operation
            for operation in (lookup_request, search_requests, summarize_category)
        }
        messages = [SystemMessage(content=SYSTEM), HumanMessage(content=question)]
        try:
            response = self.model.bind_tools(list(operations.values())).invoke(messages)
        except Exception:
            return TurnResult(status="failed", error_code="MODEL_ERROR")
        if response.invalid_tool_calls or len(response.tool_calls) > 1:
            return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
        if response.tool_calls:
            call = response.tool_calls[0]
            operation = operations.get(call["name"])
            if operation is None or not call.get("id"):
                return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
            try:
                result = operation.invoke(call["args"])
            except ValueError:
                return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
            messages.extend([
                response,
                ToolMessage(content=json.dumps(result), tool_call_id=call["id"]),
            ])
            try:
                response = self.model.invoke(messages)
            except Exception:
                return TurnResult(
                    status="failed", observations=tuple(observations), error_code="MODEL_ERROR",
                )
        if response.tool_calls or response.invalid_tool_calls:
            return TurnResult(
                status="failed", observations=tuple(observations), error_code="INVALID_TOOL_CALL",
            )
        answer = response.content
        if not isinstance(answer, str) or not answer.strip() or len(answer) > 8000:
            return TurnResult(
                status="failed", observations=tuple(observations), error_code="INVALID_ANSWER",
            )
        return TurnResult(
            status="completed", answer=answer,
            answer_sha256=sha256(answer.encode("utf-8")).hexdigest(),
            observations=tuple(observations),
        )
