"""Fixed read-only dataset and deterministic calculations, with no model dependency."""
from hashlib import sha256
import json
from pathlib import Path
import stat
from typing import Annotated
from uuid import uuid4

from pydantic import Field, TypeAdapter

from .five_tool_contracts import Ticket

SOURCE = "data/input/service-requests-v2.json"
WEIGHTS = {"high": 3, "medium": 2, "low": 1}


def ordinary(path: Path, *, directory=False):
    info = path.lstat()
    if (path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (not stat.S_ISDIR(info.st_mode) if directory else not stat.S_ISREG(info.st_mode) or info.st_nlink != 1)):
        raise ValueError("UNSAFE_FILE_BOUNDARY")
    return path


def boundary(root: Path, relative: str, *, directory=False):
    root = root.absolute()
    # Include root and its ancestors: resolving first would hide a redirected root.
    for parent in reversed((root, *root.parents)):
        ordinary(parent, directory=True)
    path = root
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path = path / part
        ordinary(path, directory=index < len(parts) - 1 or directory)
    return path


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


class Dataset:
    def __init__(self, root: Path, guard=lambda value: value):
        path = boundary(root, SOURCE)
        with path.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("DATASET_TOO_LARGE")
        guard(raw.decode("utf-8"))
        records = TypeAdapter(Annotated[list[Ticket], Field(min_length=1, max_length=250)]).validate_json(raw)
        if len({r.request_id for r in records}) != len(records):
            raise ValueError("DUPLICATE_ID")
        self.records = tuple(sorted(records, key=lambda r: r.request_id))
        self.sha256 = sha256(raw).hexdigest()
        self.source_id = str(uuid4())

    def source(self):
        return {"source_id": self.source_id, "source_uri": "service-data:requests-v2", "source_sha256": self.sha256}

    def select(self, category="", assignee="", query="", status="any", priority="any"):
        def norm(value):
            return value.strip().casefold()
        return [r for r in self.records
                if (not category or norm(r.category) == norm(category))
                and (not assignee or norm(r.assignee) == norm(assignee))
                and (status == "any" or r.status == status)
                and (priority == "any" or r.priority == priority)
                and all(term in " ".join(str(v) for v in r.model_dump(exclude_none=True).values()).casefold()
                        for term in query.casefold().split())]

    @staticmethod
    def overdue(records, as_of_utc):
        return sorted((r for r in records if r.status != "closed" and r.due_at_utc and r.due_at_utc < as_of_utc),
                      key=lambda r: (r.due_at_utc, r.request_id))

    @staticmethod
    def totals(records, as_of_utc):
        active = [r for r in records if r.status != "closed"]
        return {"total": len(records), "active": len(active),
                "open": sum(r.status == "open" for r in records),
                "in_progress": sum(r.status == "in_progress" for r in records),
                "closed": len(records) - len(active),
                "overdue": len(Dataset.overdue(records, as_of_utc)),
                "unknown_due": sum(r.due_at_utc is None for r in active),
                "priority_counts": {p: sum(r.priority == p for r in records) for p in WEIGHTS},
                "weighted_active_load": sum(WEIGHTS[r.priority] for r in active)}

    def workload(self, records, as_of_utc):
        names = sorted({r.assignee for r in records}, key=lambda n: (n.casefold(), n))
        return {"totals": self.totals(records, as_of_utc),
                "assignees": [{"assignee": name, **self.totals([r for r in records if r.assignee == name], as_of_utc)} for name in names],
                "weight_rule": "Active high=3, medium=2, low=1; closed=0. Defined load, not staffing advice."}


def page(records, offset, limit):
    items = [r.model_dump(exclude_none=True) for r in records[offset:offset + limit]]
    return {"items": items, "total_matches": len(records), "returned_count": len(items),
            "offset": offset, "limit": limit, "has_more": offset + len(items) < len(records),
            "truncated": len(items) != len(records)}
