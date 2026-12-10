"""Check current nonsecret artifact hashes, links and public preservation evidence."""
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
manifest = json.loads((ROOT / "Documents/CONNECTED_TARGET_PHASE4_IMPLEMENTATION_MANIFEST.json").read_text())
for section in ("implementation_files", "test_files", "handoff_files", "unchanged_reference_files"):
    for item in manifest[section]:
        assert hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() == item["sha256"], item["path"]
        if section != "unchanged_reference_files":
            for line_number, line in enumerate((ROOT / item["path"]).read_text(encoding="utf-8-sig").splitlines(), 1):
                assert line == line.rstrip(), (item["path"], line_number, "trailing whitespace")
links = []
for relative in [p["path"] for p in manifest["handoff_files"]] + [str((HERE / "browser-verification.md").relative_to(ROOT))]:
    source = ROOT / relative
    for destination in re.findall(r"\[[^\]]*\]\(([^)]+)\)", source.read_text(encoding="utf-8-sig")):
        if destination.startswith(("https:", "http:", "mailto:", "#")):
            continue
        destination = destination.strip("<>").split("#")[0]
        assert (source.parent / destination).exists(), (relative, destination)
        links.append([relative, destination])
for key in ("acceptance", "approved_ui"):
    assert all(value["status"] == "PASS" for value in manifest[key].values())
for name in ("api-final", "api-maintenance-final", "web-final", "web-progress-final", "web-build-delivery"):
    gate = json.loads((HERE / (name + ".json")).read_text())
    assert gate["exit"] == 0, name
    if gate["counts"]:
        assert all(gate["counts"][key] == 0 for key in ("failures", "errors", "skipped")), name
before = json.loads((HERE / "operator-public-before-final.json").read_text(encoding="utf-8-sig"))
after = json.loads((HERE / "operator-public-final.json").read_text(encoding="utf-8-sig"))
assert before == after and len(after) == 3
assert [r["profile_revision"] for r in after] == [1, 3, 1]
assert all(r["credential_state"] == "STORED" for r in after)
normalize = lambda values: sorted((r["LocalAddress"], r["LocalPort"], r["OwningProcess"]) for r in values)
assert normalize(manifest["preservation"]["baseline_listeners"]) == normalize(manifest["preservation"]["final_listeners"])
browser = manifest["browser"]["final"]
assert browser["test_owned"] and browser["history_unchanged"] and browser["metadata_requests"] == 1
assert browser["initial_id"] not in browser["registrations"] and browser["other_id"] in browser["registrations"]
assert Path(browser["data_root"]).resolve().is_relative_to(HERE)
assert not Path(browser["data_root"]).resolve().is_relative_to(ROOT / "apps/api/data")
assert len(manifest["acceptance"]) == 12 and len(manifest["approved_ui"]) == 10
report = {"hashes": "PASS", "local_links_checked": len(links), "links": links, "public_registrations_preserved": 3,
          "profile_revisions": [1, 3, 1], "operator_listener_pids_unchanged": True, "isolated_browser": "PASS",
          "acceptance_rows": 12, "approved_ui_rows": 10}
(HERE / "packet-check-details.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report))
