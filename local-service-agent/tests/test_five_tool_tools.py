from hashlib import sha256
import json

import pytest

from local_service_agent.five_tool_data import Dataset, SOURCE
from local_service_agent.five_tool_tools import REPORTS, ToolContext, make_tools

AT = "2026-12-09T12:00:00Z"


def test_lookup_exact_and_missing(five_tools, five_root):
    found = five_tools["get_service_ticket"].invoke({"request_id": "SR-2001"})
    assert found["ticket"]["assignee"] == "Mina"
    assert found["source_sha256"] == sha256((five_root / SOURCE).read_bytes()).hexdigest()
    assert five_tools["get_service_ticket"].invoke({"request_id": "sr-2001"}) == {"outcome": "NOT_FOUND"}
    assert five_tools["get_service_ticket"].invoke({"request_id": "SR-9999"}) == {"outcome": "NOT_FOUND"}


@pytest.mark.parametrize("args", [{"request_id": "../x"}, {"request_id": "x" * 41}, {"request_id": 1},
                                  {"request_id": "SR-2001", "path": "x"}, {}])
def test_lookup_validation(five_tools, args):
    with pytest.raises(ValueError):
        five_tools["get_service_ticket"].invoke(args)


@pytest.mark.parametrize("args,total,ids,more,truncated", [
    ({}, 12, list(range(2001, 2009)), True, True),
    ({"offset": 10}, 12, [2011, 2012], False, True),
    ({"offset": 250}, 12, [], False, True),
    ({"query": "HARBOR facilities", "assignee": " miNA "}, 2, [2001, 2004], False, False),
    ({"category": "facility"}, 0, [], False, False),
    ({"category": "facilities", "status": "open", "priority": "high"}, 2, [2001, 2010], False, False),
    ({"query": "harbor nonexistent"}, 0, [], False, False),
])
def test_queue_pages(five_tools, args, total, ids, more, truncated):
    result = five_tools["filter_service_queue"].invoke(args)
    assert result["total_matches"] == total and result["returned_count"] == len(ids)
    assert [r["request_id"] for r in result["items"]] == [f"SR-{n}" for n in ids]
    assert result["has_more"] == more and result["truncated"] == truncated
    assert result["outcome"] == ("FOUND" if total else "NOT_FOUND")


def test_unicode_casefold(five_root, five_settings):
    path = five_root / SOURCE
    records = json.loads(path.read_bytes())
    records[0]["title"] = "Straße Harbor"
    path.write_text(json.dumps(records), encoding="utf-8")
    tools = {t.name: t for t in make_tools(ToolContext(five_root, five_settings))}
    assert tools["filter_service_queue"].invoke({"query": "STRASSE harbor"})["total_matches"] == 1


@pytest.mark.parametrize("args", [{"limit": 9}, {"limit": 0}, {"offset": -1}, {"offset": 251}, {"limit": True},
                                  {"status": "unknown"}, {"priority": "urgent"}, {"query": "x" * 201}, {"extra": "x"}])
def test_queue_validation(five_tools, args):
    with pytest.raises(ValueError):
        five_tools["filter_service_queue"].invoke(args)


def test_overdue_and_workload(five_tools):
    overdue = five_tools["list_overdue_tickets"].invoke({"as_of_utc": AT})
    assert [r["request_id"] for r in overdue["items"]] == ["SR-2001", "SR-2009", "SR-2002", "SR-2008"]
    assert overdue["total_matches"] == 4 and overdue["unknown_due_active"] == 1
    page = five_tools["list_overdue_tickets"].invoke({"as_of_utc": AT, "assignee": "Omar", "limit": 1, "offset": 1})
    assert page["items"][0]["request_id"] == "SR-2008" and page["truncated"] and not page["has_more"]
    assert five_tools["list_overdue_tickets"].invoke({"as_of_utc": AT, "category": "Safety"})["total_matches"] == 0
    workload = five_tools["calculate_service_workload"].invoke({"as_of_utc": AT})
    assert workload["totals"]["weighted_active_load"] == 19
    expected = [("Jules", 3, 2, 1, 1, 3), ("Mina", 4, 3, 1, 1, 6), ("Omar", 4, 3, 1, 2, 7), ("Unassigned", 1, 1, 0, 0, 3)]
    for item, (name, total, active, closed, late, weight) in zip(workload["assignees"], expected):
        assert (item["assignee"], item["total"], item["active"], item["closed"], item["overdue"], item["weighted_active_load"]) == (name, total, active, closed, late, weight)
    assert five_tools["calculate_service_workload"].invoke({"as_of_utc": AT, "assignee": "NOBODY"}) == {"outcome": "NOT_FOUND"}
    assert five_tools["calculate_service_workload"].invoke({"as_of_utc": AT, "assignee": "mina"})["totals"]["weighted_active_load"] == 6


def test_closed_only_workload(five_root, five_settings):
    path = five_root / SOURCE
    records = json.loads(path.read_bytes())
    records = [r for r in records if r["status"] == "closed"]
    path.write_text(json.dumps(records), encoding="utf-8")
    context = ToolContext(five_root, five_settings)
    result = make_tools(context)[3].invoke({"as_of_utc": AT})
    assert result["totals"]["active"] == result["totals"]["weighted_active_load"] == result["totals"]["overdue"] == 0


@pytest.mark.parametrize("value", [None, "", "2026-12-09T12:00:00", "2026-12-09T12:00:00+00:00", "2026-02-30T12:00:00Z", 1])
@pytest.mark.parametrize("tool", ["list_overdue_tickets", "calculate_service_workload", "write_service_digest"])
def test_reference_validation(five_tools, value, tool):
    args = {"as_of_utc": value}
    if tool == "write_service_digest":
        args["report_kind"] = "queue"
    with pytest.raises(ValueError):
        five_tools[tool].invoke(args)


@pytest.mark.parametrize("kind,count", [("queue", 12), ("overdue", 4), ("workload", 12)])
def test_digest_bytes_content_and_input_preserved(five_tools, five_context, five_root, kind, count):
    original = (five_root / SOURCE).read_bytes()
    result = five_tools["write_service_digest"].invoke({"report_kind": kind, "as_of_utc": AT})
    assert result["outcome"] == "CREATED" and result["local_only"] and result["record_count"] == count
    creation = result["creation"]
    raw = (five_root / creation["relative_path"]).read_bytes()
    assert len(raw) == creation["size_bytes"] <= 16384
    assert sha256(raw).hexdigest() == creation["content_sha256"]
    report = json.loads(raw.decode().split("```json\n")[1].split("\n```")[0])
    assert report["record_count"] == count and report["source_sha256"] == sha256(original).hexdigest()
    if kind == "workload":
        assert report["totals"]["weighted_active_load"] == 19
    else:
        assert len(report["items"]) == count
    assert (five_root / SOURCE).read_bytes() == original
    assert five_context.effects == [creation]


@pytest.mark.parametrize("field", ["path", "filename", "content", "url", "recipient", "overwrite"])
def test_no_arbitrary_report_input(five_tools, field):
    with pytest.raises(ValueError):
        five_tools["write_service_digest"].invoke({"report_kind": "queue", "as_of_utc": AT, field: "x"})


@pytest.mark.parametrize("mode", ["scope", "bytes"])
def test_report_precreation_limits(five_root, five_settings, mode):
    path = five_root / SOURCE
    records = json.loads(path.read_bytes())
    if mode == "scope":
        records.append(dict(records[0], request_id="SR-2013"))
    else:
        for r in records:
            r["title"] = "界" * 160
            r["note"] = "界" * 300
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    context = ToolContext(five_root, five_settings)
    result = make_tools(context)[4].invoke({"report_kind": "queue", "as_of_utc": AT})
    assert result["outcome"] == ("REPORT_SCOPE_TOO_LARGE" if mode == "scope" else "REPORT_TOO_LARGE")
    assert not list((five_root / REPORTS).iterdir()) and not context.effects
