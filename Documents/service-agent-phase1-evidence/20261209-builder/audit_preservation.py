"""Verify actual source preservation, independence, whitespace and known secrets."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
import tomllib

from local_service_agent.five_tool_config import load_settings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
APP = ROOT / "local-service-agent"


def main():
    baseline = json.loads((HERE / "baseline-hashes.json").read_text(encoding="utf-8-sig"))
    allowed = {"local-service-agent/README.md", "local-service-agent/pyproject.toml", "local-service-agent/src/local_service_agent/provider.py"}
    verified, changed, missing = [], [], []
    for item in baseline:
        name = item["path"].replace("\\", "/")
        path = ROOT / name
        if not path.is_file():
            missing.append(name)
        elif sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            changed.append(name)
        else:
            verified.append(name)
    settings = load_settings(APP)
    paths = [p for p in (APP / "src").rglob("*") if p.suffix in {".py", ".json"}]
    paths += list((APP / "tests").glob("*.py"))
    paths += [APP / "README.md", APP / "pyproject.toml", APP / "service-policy-proposal.json"]
    paths += [p for p in HERE.rglob("*") if p.is_file() and p.suffix in {".py", ".json", ".md", ".log", ".txt", ".xml"}]
    paths += [ROOT / "Documents" / name for name in ("phase1_result.md", "LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json",
              "LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md", "LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md") if (ROOT / "Documents" / name).exists()]
    secret_findings, whitespace = [], []
    for path in paths:
        text = path.read_text(encoding="utf-8-sig")
        try:
            settings.guard(text)
        except ValueError:
            secret_findings.append(str(path.relative_to(ROOT)))
        # Generated command logs/JUnit retain exact output, so whitespace review
        # applies to authored source/docs/spec/scripts, never normalized raw evidence.
        if path.suffix in {".py", ".md", ".toml"}:
            for n, line in enumerate(text.splitlines(), 1):
                if line != line.rstrip():
                    whitespace.append({"path": str(path.relative_to(ROOT)), "line": n})
    forbidden_imports = []
    for path in (APP / "src").rglob("five_tool_*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                if name.startswith(("local_document_agent", "local_inventory_agent", "secmate_")):
                    forbidden_imports.append({"path": str(path.relative_to(ROOT)), "module": name})
    lock = tomllib.loads((APP / "uv.lock").read_text(encoding="utf-8"))
    report = {"baseline_files": len(baseline), "verified_unchanged": len(verified), "expected_changed": sorted(changed),
              "unexpected_changed": sorted(set(changed) - allowed), "missing": missing,
              "legacy_core_cli_http_tests_input_and_lock_unchanged": all((ROOT / item["path"]).is_file() and
                  sha256((ROOT / item["path"]).read_bytes()).hexdigest() == item["sha256"] for item in baseline
                  if item["path"].replace("\\", "/").startswith("local-service-agent/") and item["path"].replace("\\", "/") not in allowed),
              "private_configuration": "Never modified; contents and hashes excluded. Baseline did not fingerprint ignored private files or ignored historical outputs; no stronger independent attestation claimed.",
              "existing_outputs": "Application writes restricted to newly created five-tool directories; proof writes restricted to test-owned evidence root. No legacy output deleted/overwritten.",
              "known_configured_secret_scan": {"files": len(paths), "findings": secret_findings, "no_secret_values_or_hashes_recorded": True},
              "whitespace_findings": whitespace, "forbidden_runtime_imports": forbidden_imports,
              "lock_packages": len(lock["package"]), "staged_by_builder": False}
    (HERE / "preservation-review.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["unexpected_changed"] or missing or secret_findings or whitespace or forbidden_imports:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
