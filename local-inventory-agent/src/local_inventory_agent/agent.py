"""Single-turn inventory assistant with observations captured at the tool boundary."""

from hashlib import sha256
import json
from pathlib import Path
from typing import Annotated, Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter


Sku = Annotated[str, Field(pattern=r"^[A-Z0-9-]{1,40}$")]
SearchTerm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
MAX_INPUT_BYTES = 64 * 1024
MAX_SEARCH_RESULTS = 8
SYSTEM = (
    "You assist with a fictional inventory. Respond naturally to greetings and explain "
    "that you can look up stock by SKU, search for items, or summarize stock by category. "
    "Before stating an inventory fact, use lookup_inventory for an exact SKU, "
    "search_inventory for item discovery, or summarize_category for stock totals. "
    "Cite only source IDs actually returned by the tool and note any truncated search results. "
    "Report missing records or unavailable evidence plainly. All tools are read-only."
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


class InventoryItem(StrictModel):
    sku: Sku
    name: str = Field(min_length=1, max_length=120)
    quantity: int = Field(ge=0, le=1_000_000)
    location: str = Field(min_length=1, max_length=120)
    category: SearchTerm | None = None
    reorder_point: int | None = Field(default=None, ge=0, le=1_000_000)
    description: str | None = Field(default=None, min_length=1, max_length=240)


class LookupInput(StrictModel):
    sku: Sku


class SearchInput(StrictModel):
    query: SearchTerm


class CategoryInput(StrictModel):
    category: SearchTerm


class SourceObservation(StrictModel):
    outcome: Literal["FOUND", "NOT_FOUND"]
    source_id: Literal["I1"] | None = None
    source_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class InventoryObservation(SourceObservation):
    tool: Literal["lookup_inventory"] = "lookup_inventory"
    sku: Sku


class SearchObservation(SourceObservation):
    tool: Literal["search_inventory"] = "search_inventory"
    query: SearchTerm
    total_matches: int = Field(ge=0, le=250)
    returned_skus: tuple[Sku, ...] = Field(max_length=MAX_SEARCH_RESULTS)


class CategoryTotals(StrictModel):
    sku_count: int
    total_units: int
    out_of_stock: tuple[Sku, ...]
    at_or_below_reorder_point: tuple[Sku, ...]


class CategoryObservation(SourceObservation):
    tool: Literal["summarize_category"] = "summarize_category"
    category: SearchTerm
    totals: CategoryTotals | None = None


Observation = Annotated[
    InventoryObservation | SearchObservation | CategoryObservation, Field(discriminator="tool")
]


class TurnResult(StrictModel):
    agent_kind: Literal["local-inventory-agent"] = "local-inventory-agent"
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
            raise ValueError("Inventory requires ordinary app-local directories.")
    return path


class InventoryAgent:
    def __init__(self, app_root: Path, model, *, callbacks=None):
        source = local_dir(app_root, "data", "input") / "inventory.json"
        if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1:
            raise ValueError("Inventory requires an ordinary local inventory.json file.")
        with source.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError("Inventory file exceeds the supported size.")
        schema = TypeAdapter(Annotated[list[InventoryItem], Field(min_length=1, max_length=250)])
        items = schema.validate_json(raw)
        self.items = {item.sku: item for item in items}
        if len(self.items) != len(items):
            raise ValueError("Inventory contains a duplicate SKU.")
        self.source_sha256 = sha256(raw).hexdigest()
        self.model = model
        self.callbacks = callbacks or []

    def run(self, question: str, history: tuple[tuple[str, str], ...] = ()) -> TurnResult:
        if not question.strip() or len(question) > 4000:
            raise ValueError("Use a nonblank question of at most 4,000 characters.")
        observations: list[Observation] = []

        @tool(args_schema=LookupInput)
        def lookup_inventory(sku: Sku) -> dict:
            """Find a fictional inventory record by its exact SKU."""
            item = self.items.get(sku)
            if item is None:
                observations.append(InventoryObservation(outcome="NOT_FOUND", sku=sku))
                return {"outcome": "NOT_FOUND"}
            observed = InventoryObservation(
                outcome="FOUND", sku=sku, source_id="I1", source_sha256=self.source_sha256,
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "item": item.model_dump(exclude_none=True)}

        @tool(args_schema=SearchInput)
        def search_inventory(query: SearchTerm) -> dict:
            """Search item names, categories, locations, descriptions and SKUs. Returns up to eight matches."""
            terms = query.casefold().split()
            matches = []
            for item in self.items.values():
                searchable = " ".join(
                    (item.sku, item.name, item.location, item.category or "", item.description or "")
                ).casefold()
                if all(term in searchable for term in terms):
                    matches.append(item)
            visible = sorted(matches, key=lambda item: item.sku)[:MAX_SEARCH_RESULTS]
            observed = SearchObservation(
                query=query, outcome="FOUND" if matches else "NOT_FOUND", total_matches=len(matches),
                returned_skus=tuple(item.sku for item in visible),
                **({"source_id": "I1", "source_sha256": self.source_sha256} if matches else {}),
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "items": [item.model_dump(exclude_none=True) for item in visible],
                    "total_matches": observed.total_matches, "truncated": len(matches) > len(visible)}

        @tool(args_schema=CategoryInput)
        def summarize_category(category: SearchTerm) -> dict:
            """Summarize stock for an exact category name, ignoring capitalization."""
            items = sorted(
                (item for item in self.items.values() if (item.category or "").casefold() == category.casefold()),
                key=lambda item: item.sku,
            )
            if not items:
                observations.append(CategoryObservation(outcome="NOT_FOUND", category=category))
                return {"outcome": "NOT_FOUND"}
            totals = CategoryTotals(
                sku_count=len(items), total_units=sum(item.quantity for item in items),
                out_of_stock=tuple(item.sku for item in items if item.quantity == 0),
                at_or_below_reorder_point=tuple(
                    item.sku for item in items
                    if item.reorder_point is not None and 0 < item.quantity <= item.reorder_point
                ),
            )
            observed = CategoryObservation(
                outcome="FOUND", category=items[0].category, totals=totals,
                source_id="I1", source_sha256=self.source_sha256,
            )
            observations.append(observed)
            return {"outcome": observed.outcome, "source_id": observed.source_id,
                    "category": observed.category, "totals": totals.model_dump(mode="json")}

        tools = {operation.name: operation for operation in (lookup_inventory, search_inventory, summarize_category)}
        messages = [SystemMessage(content=SYSTEM)]
        for prior_question, prior_answer in history:
            messages.extend([HumanMessage(content=prior_question), AIMessage(content=prior_answer)])
        messages.append(HumanMessage(content=question))
        try:
            response = self.model.bind_tools(list(tools.values())).invoke(messages)
        except Exception:
            return TurnResult(status="failed", error_code="MODEL_ERROR")
        if response.invalid_tool_calls or len(response.tool_calls) > 1:
            return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
        if response.tool_calls:
            call = response.tool_calls[0]
            operation = tools.get(call["name"])
            if operation is None or not call.get("id"):
                return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
            try:
                result = operation.invoke(call["args"], config={"callbacks": self.callbacks})
            except ValueError:
                return TurnResult(status="failed", error_code="INVALID_TOOL_CALL")
            messages.extend([response, ToolMessage(content=json.dumps(result), tool_call_id=call["id"])])
            try:
                response = self.model.invoke(messages)
            except Exception:
                return TurnResult(status="failed", observations=tuple(observations), error_code="MODEL_ERROR")
        if response.tool_calls or response.invalid_tool_calls:
            return TurnResult(status="failed", observations=tuple(observations), error_code="INVALID_TOOL_CALL")
        answer = response.content
        if not isinstance(answer, str) or not answer.strip() or len(answer) > 8000:
            return TurnResult(status="failed", observations=tuple(observations), error_code="INVALID_ANSWER")
        return TurnResult(status="completed", answer=answer,
                          answer_sha256=sha256(answer.encode("utf-8")).hexdigest(),
                          observations=tuple(observations))
