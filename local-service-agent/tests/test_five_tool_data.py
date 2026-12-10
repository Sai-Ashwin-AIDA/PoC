import json
from hashlib import sha256

import pytest

from local_service_agent.five_tool_data import Dataset, SOURCE

AT = "2026-12-09T12:00:00Z"


def test_ground_truth_and_raw_digest(five_root):
    data = Dataset(five_root)
    assert len(data.records) == 12
    assert data.sha256 == sha256((five_root / SOURCE).read_bytes()).hexdigest()
    totals = data.totals(data.records, AT)
    assert totals == {"total": 12, "active": 9, "open": 6, "in_progress": 3, "closed": 3,
                      "overdue": 4, "unknown_due": 1, "priority_counts": {"high": 4, "medium": 5, "low": 3},
                      "weighted_active_load": 19}


@pytest.mark.parametrize("mutation", ["empty", "duplicate", "malformed", "truncated", "large", "many",
                                       "status", "priority", "created", "due", "missing", "extra", "id", "title"])
def test_reject_bad_dataset(five_root, mutation):
    source = five_root / SOURCE
    records = json.loads(source.read_bytes())
    if mutation == "empty":
        records = []
    elif mutation == "duplicate":
        records.append(records[0])
    elif mutation == "many":
        records = [dict(records[0], request_id=f"SR-{n}") for n in range(251)]
    elif mutation in {"status", "priority", "created", "due", "id", "title"}:
        field = {"created": "created_at_utc", "due": "due_at_utc", "id": "request_id"}.get(mutation, mutation)
        records[0][field] = {"status": "unknown", "priority": "urgent", "id": "../x", "title": "x" * 161}.get(mutation, "2026-12-09T12:00:00")
    elif mutation == "missing":
        del records[0]["note"]
    elif mutation == "extra":
        records[0]["path"] = "file"
    raw = json.dumps(records).encode()
    if mutation in {"malformed", "truncated", "large"}:
        raw = {"malformed": b'null', "truncated": raw[:100], "large": b" " * 65537}[mutation]
    source.write_bytes(raw)
    with pytest.raises(ValueError):
        Dataset(five_root)


def test_due_can_be_absent(five_root):
    path = five_root / SOURCE
    records = json.loads(path.read_bytes())
    del records[9]["due_at_utc"]
    path.write_text(json.dumps(records), encoding="utf-8")
    assert Dataset(five_root).records[9].due_at_utc is None
