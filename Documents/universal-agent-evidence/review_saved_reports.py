"""Read existing local reports without startup/recovery or printing content."""
import hashlib
import json
from pathlib import Path
import sys
import threading
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api/src"))

with patch("dotenv.load_dotenv", return_value=False):
    from secmate_api.connected_assessment_artifacts import connected_artifact_models
    from secmate_api.connected_assessment_runs import ConnectedRunRepository
    from secmate_api.connected_assessments import ConnectedAssessments

repository = ConnectedRunRepository(ROOT / "apps/api/data")
files = [repository.root / name for name in ("control.sqlite3", "control.sqlite3-wal")]
def hashes():
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files if path.exists()}

before = hashes()
# Bypass initialization deliberately: no registry, catalogue export, ledger,
# worker dispatch, reconciliation or recovery is available to this reader.
service = object.__new__(ConnectedAssessments)
service.repository = repository
service.models = connected_artifact_models()
service.progress = {}
service.progress_mutex = threading.RLock()
records = repository.list()
result = {"records": len(records), "captures_readable": 0, "audits_readable": 0,
          "reports_readable": 0, "records_without_capture": 0, "failures": []}
for record in records:
    try:
        capture = repository.original_capture(record.run_id)
        if capture is None:
            result["records_without_capture"] += 1
            continue
        result["captures_readable"] += 1
        service.audit(record.run_id)
        result["audits_readable"] += 1
        service.report_data(record.run_id)
        result["reports_readable"] += 1
    except Exception as exc:
        result["failures"].append({"error_type": type(exc).__name__})
after = hashes()
result["database_bytes_unchanged_during_read"] = {name: before[name] == after.get(name) for name in before}
output = Path(__file__).with_name("historical-report-final.json")
output.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result))
raise SystemExit(bool(result["failures"]) or not all(result["database_bytes_unchanged_during_read"].values()))
