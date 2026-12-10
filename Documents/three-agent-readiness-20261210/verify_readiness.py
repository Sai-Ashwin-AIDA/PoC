"""Metadata-only refresh through public registry API; never invokes an agent run."""
import datetime
import json
from pathlib import Path
import sqlite3
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8000/api/v1/connected-targets"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(url, *, check=False):
    headers = {"X-SecMate-Local-Run": "confirmed"} if check else {}
    req = urllib.request.Request(url, method="POST" if check else "GET", headers=headers)
    with opener.open(req, timeout=45) as response:
        return json.load(response)


def snapshot():
    result = {}
    for path in sorted((ROOT / "apps/api/data").rglob("*.sqlite3")):
        if "connected-targets" in path.parts:
            continue
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
            db.execute("BEGIN")
            tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            entry = {table: db.execute('SELECT count(*) FROM "' + table.replace('"', '""') + '"').fetchone()[0] for table in tables}
            if "jobs" in tables:
                jobs = list(db.execute("SELECT job_id, run_id, state FROM jobs ORDER BY job_id"))
                assert all(row[2] in {"SUCCEEDED", "FAILED", "CANCELLED"} for row in jobs), "Unsettled work; no check performed"
                entry["job_states"] = jobs
            result[str(path.relative_to(ROOT))] = entry
    return result


def write(name, value):
    with (HERE / name).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def main():
    assert not (HERE / "live-readiness.json").exists(), "Evidence exists; do not replay"
    before = snapshot()
    rows = request(BASE)
    selected = [row for row in rows if row["endpoint_url"] in {"http://127.0.0.1:7310", "http://127.0.0.1:7311", "http://127.0.0.1:7312"}]
    assert len(selected) == 3
    checked = []
    for row in selected:
        # Persist metadata checks only when stale. No credential access or re-registration.
        current = request(BASE + "/" + row["id"] + "/connection-check", check=True) if row["connection_status"] != "CONNECTED" else row
        checked.append(current)
        write(row["id"] + ".json", current)
    after = snapshot()
    result = {"at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "before": before, "after": after, "no_execution_delta": before == after,
              "agents": [{key: row.get(key) for key in ["id", "name", "endpoint_url", "connection_status", "checked_metadata_sha256", "connection_revision", "profile_ready", "assessment_ready", "selectable", "readiness_reason"]} for row in checked],
              "actions": "Refresh stale metadata checks only; no policy save, registration change, target execution or provider/Judge request."}
    write("live-readiness.json", result)
    assert before == after, "Concurrent execution delta; inspect evidence"
    assert all(row["connection_status"] == "CONNECTED" for row in checked)
    print(json.dumps(result["agents"], indent=2))


if __name__ == "__main__":
    main()
