"""Read-only, explicit-root, stat-only inventory. Never determines execution ownership."""

import argparse
import json
import os
from pathlib import Path

DIRECTORIES = (
    "local-agent-registrations", "local-agent-owner-reviews", "local-agent-context-reviews",
    "local-agent-assessments", "local-agent-benign-verification", "local-agent-retirement",
    "local-agent-purged", "deepteam-runs", "connected-targets", "connected-assessments",
    "local-agent-v2",
)


def reparse(path):
    info = path.lstat()
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def local_root(value):
    text = str(value)
    if text.startswith(("\\\\", "//")) or ".." in Path(value).parts:
        raise ValueError("Only an explicit local absolute root without traversal is accepted.")
    root = Path(value)
    if not root.is_absolute():
        raise ValueError("An explicit absolute root is required; no environment/dotenv defaults.")
    # Check ancestors from the drive down; never stat through a known junction first.
    for ancestor in reversed((root, *root.parents)):
        try:
            if reparse(ancestor):
                raise ValueError("Reparse/symlink root or ancestor is not an inventory boundary.")
        except FileNotFoundError:
            break
    return root


def inventory(data_root, *, repo_root=None, max_entries=10000):
    root = local_root(data_root)
    if type(max_entries) is not int or not 1 <= max_entries <= 100000:
        raise ValueError("Invalid bounded traversal allowance.")
    remaining = max_entries
    directories = []
    for name in DIRECTORIES:
        path = root / name
        item = dict(directory=name, status="MISSING", files=0, bytes=0,
                    reparse_skipped=0, stat_errors=0, truncated=False)
        try:
            try:
                path.lstat()
                exists = True
            except FileNotFoundError:
                exists = False
            if exists:
                if reparse(path):
                    item.update(status="SKIPPED_REPARSE", reparse_skipped=1)
                else:
                    item["status"] = "PRESENT"
                    def error(_):
                        item["stat_errors"] += 1
                    for base, children, files in os.walk(path, followlinks=False, onerror=error):
                        if remaining <= 0:
                            item["truncated"] = True
                            break
                        for entry in children[:]:
                            remaining -= 1
                            try:
                                if remaining < 0 or reparse(Path(base) / entry):
                                    children.remove(entry)
                                    item["reparse_skipped"] += 1
                            except OSError:
                                children.remove(entry)
                                item["stat_errors"] += 1
                        for entry in files:
                            if remaining <= 0:
                                item["truncated"] = True
                                children.clear()
                                break
                            remaining -= 1
                            try:
                                child = Path(base) / entry
                                if reparse(child):
                                    item["reparse_skipped"] += 1
                                else:
                                    item["files"] += 1
                                    item["bytes"] += child.lstat().st_size
                            except OSError:
                                item["stat_errors"] += 1
        except OSError:
            item.update(status="ERROR", stat_errors=item["stat_errors"] + 1)
        directories.append(item)
    dependencies = []
    if repo_root is not None:
        repo = local_root(repo_root)
        for component in ("apps/api", "services/deepteam-worker", "local-agent-adapter", "local-document-agent"):
            site = repo / component / ".venv/Lib/site-packages"
            names = []
            # Do not follow a replaced/junction package directory.
            local_root(site)
            if site.exists():
                for pattern in ("deepteam-*.dist-info", "deepeval-*.dist-info", "langchain-*.dist-info",
                                "langgraph-*.dist-info", "secmate_local_agent_adapter-*.dist-info"):
                    names += [p.name for p in site.glob(pattern) if not reparse(p)]
            dependencies.append(dict(component=component, metadata_directory_names=sorted(names),
                                     installed_payload_verified=False))
    return dict(schema_version="secmate-v2-cutover-inventory-v1", kind="CUTOVER_INVENTORY",
        candidate_data_root=str(root), effective_running_data_root_verified=False,
        ownership_verified=False, consistent_snapshot=False, credentials_imported=False,
        content_read=False, directories=directories, dependencies=dependencies,
        limitations=["File counts are not row/run counts.", "No credential/evidence/database contents read.",
                     "No process, port, owner, runtime readiness or installed payload verification.",
                     "No migration, store initialization, deletion or network operation."])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path)
    parser.add_argument("--max-entries", type=int, default=10000)
    args = parser.parse_args(argv)
    try:
        result = inventory(args.data_root, repo_root=args.repo_root, max_entries=args.max_entries)
    except (ValueError, OSError):
        parser.error("Inventory rejected safely: root must be local, explicit, plain and bounded.")
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
