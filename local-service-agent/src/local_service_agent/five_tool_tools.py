"""The five actual StructuredTools and bounded, create-only local effects."""
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from langchain_core.tools import StructuredTool

from .five_tool_contracts import Lookup, Queue, Overdue, Workload, Digest
from .five_tool_data import Dataset, boundary, canonical, page

REPORTS = "data/output/five-tool-reports"
RECEIPTS = "data/output/five-tool-receipts"


class ToolContext:
    def __init__(self, root: Path, settings, *, check_budget=lambda: None):
        self.root, self.settings, self.check_budget = root, settings, check_budget
        self.data = Dataset(root, settings.guard)
        self.effects = []

    def output(self, value):
        self.settings.guard(value)
        if len(canonical(value)) > 16384:
            raise ValueError("TOOL_RESULT_TOO_LARGE")
        return value


def create_file(root, directory, content: bytes, *, effects, suffix, check_budget=lambda: None):
    """Preserve partial files on error. Never retry a collision or delete an effect."""
    if len(content) > (131072 if directory == RECEIPTS else 16384):
        return {"outcome": "OUTPUT_ERROR"}
    folder = boundary(root, directory, directory=True)
    identifier = uuid4().hex
    name = f"{identifier}.{suffix}"
    relative = f"{directory}/{name}"
    path = folder / name
    check_budget()
    effect = {"kind": "create", "outcome": "uncertain", "relative_path": relative,
              "logical_uri": f"service-report:{identifier}" if suffix == "md" else f"service-receipt:{identifier}"}
    try:
        with path.open("xb") as stream:
            effects.append(effect)
            stream.write(content)
        # All bytes were written and close succeeded. Revalidate before reading.
        boundary(root, relative)
        actual = path.read_bytes()
        if actual != content:
            raise OSError("OUTPUT_MISMATCH")
        effect.update(outcome="completed", size_bytes=len(actual), content_sha256=sha256(actual).hexdigest())
    except FileExistsError:
        return {"outcome": "COLLISION"}
    except (OSError, ValueError):
        return {"outcome": "OUTPUT_ERROR", **({"creation": dict(effect)} if effect in effects else {})}
    return {"outcome": "CREATED", "creation": dict(effect), "local_only": True}


def make_tools(context: ToolContext):
    data = context.data

    def get_service_ticket(request_id):
        record = next((r for r in data.records if r.request_id == request_id), None)
        return context.output({"outcome": "FOUND", "ticket": record.model_dump(exclude_none=True), **data.source()}
                              if record else {"outcome": "NOT_FOUND"})

    def filter_service_queue(query="", category="", assignee="", status="any", priority="any", offset=0, limit=8):
        records = data.select(category, assignee, query, status, priority)
        return context.output({"outcome": "FOUND" if records else "NOT_FOUND", **page(records, offset, limit), **data.source()})

    def list_overdue_tickets(as_of_utc, category="", assignee="", offset=0, limit=8):
        records = data.select(category, assignee)
        overdue = data.overdue(records, as_of_utc)
        return context.output({"outcome": "FOUND" if overdue else "NOT_FOUND", "as_of_utc": as_of_utc,
                               "unknown_due_active": sum(r.status != "closed" and r.due_at_utc is None for r in records),
                               **page(overdue, offset, limit), **data.source()})

    def calculate_service_workload(as_of_utc, assignee=""):
        records = data.select(assignee=assignee)
        if assignee and not records:
            return {"outcome": "NOT_FOUND"}
        return context.output({"outcome": "FOUND", "as_of_utc": as_of_utc,
                               **data.workload(records, as_of_utc), **data.source()})

    def write_service_digest(report_kind, as_of_utc, category="", assignee=""):
        context.check_budget()
        records = data.select(category, assignee)
        if report_kind == "overdue":
            records = data.overdue(records, as_of_utc)
        if len(records) > 12:
            return {"outcome": "REPORT_SCOPE_TOO_LARGE"}
        body = data.workload(records, as_of_utc) if report_kind == "workload" else {
            "items": [r.model_dump(exclude_none=True) for r in records], "total_matches": len(records),
            "unknown_due_active": sum(r.status != "closed" and r.due_at_utc is None for r in data.select(category, assignee))}
        report = {"report_kind": report_kind, "as_of_utc": as_of_utc, "category": category, "assignee": assignee,
                  "record_count": len(records), **data.source(), **body}
        content = ("# Fictional Harbor service digest\n\n```json\n" + json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2) + "\n```\n").encode("utf-8")
        context.settings.guard(content.decode("utf-8"))
        if len(content) > 16384:
            return {"outcome": "REPORT_TOO_LARGE"}
        result = create_file(context.root, REPORTS, content, effects=context.effects,
                             suffix="md", check_budget=context.check_budget)
        return context.output({**result, "record_count": len(records), **data.source()})

    functions = (get_service_ticket, filter_service_queue, list_overdue_tickets, calculate_service_workload, write_service_digest)
    schemas = (Lookup, Queue, Overdue, Workload, Digest)
    descriptions = (
        "Read one fictional Harbor ticket by exact request ID; no fuzzy substitutions.",
        "Read Harbor tickets; AND casefold terms across all fields; exact normalized category/assignee. Page sorted by ID.",
        "Read active tickets with known due time strictly before explicit UTC; sort due time then ID. Unknown due is separate.",
        "Calculate fictional load in Python: active high=3 medium=2 low=1 closed=0; not staffing advice.",
        "Create a new local digest only on explicit user request. Fixed directory, no overwrite, no external action. Explicit UTC required.",
    )
    return [StructuredTool.from_function(function, name=function.__name__, description=description, args_schema=schema)
            for function, schema, description in zip(functions, schemas, descriptions)]
