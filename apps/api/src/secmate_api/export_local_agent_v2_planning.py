"""Explicit OFFLINE descriptor export. Never imported/executed by request handlers."""

from pathlib import Path
import argparse
import hashlib
import inspect
import json
import os
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]


def export_bytes():
    for name in tuple(os.environ):
        if any(part in name.upper() for part in ("API_KEY", "TOKEN", "PROVIDER")):
            os.environ.pop(name, None)
    os.environ.update(DEEPTEAM_TELEMETRY_OPT_OUT="YES", DEEPEVAL_TELEMETRY_OPT_OUT="1",
                      TELEMETRY_OPT_OUT="YES", ERROR_REPORTING="NO")
    def forbidden(*args, **kwargs):
        raise RuntimeError("Network forbidden during offline planning export.")
    sys.path.insert(0, str(ROOT / "services/deepteam-worker/src"))
    with patch("dotenv.load_dotenv", return_value=False), patch("socket.getaddrinfo", forbidden), \
            patch("socket.create_connection", forbidden), patch("socket.socket.connect", forbidden), \
            patch("socket.socket.sendto", forbidden):
        from secmate_worker import registered_recipe_requirements as requirements
        from secmate_worker import deepteam_catalog as catalog
        native = requirements.payload()
        descriptor = ROOT / "contracts/secmate-local-agent-host-v2/recipes.json"
        if json.loads(descriptor.read_bytes()) != native:
            raise ValueError("Accepted native descriptor/source mismatch.")
        files = {Path(requirements.__file__), Path(catalog.__file__), Path(__file__)}
        files.update(Path(inspect.getsourcefile(getattr(catalog, p.class_name))) for p in catalog.ATTACK_PROFILES)
        sources = {p.resolve().relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(files)}
        resource_matrix = {p.profile_id: {r.profile_id: requirements.requirements(p, r.profile_id)["resource_requirements"]
            for r in sorted(catalog.VULNERABILITY_PROFILES, key=lambda v: v.profile_id)}
            for p in sorted(catalog.ATTACK_PROFILES, key=lambda v: v.profile_id)}
        raw_catalog = json.dumps(catalog.catalog_payload(), sort_keys=True, ensure_ascii=True,
                                 separators=(",", ":"), allow_nan=False).encode("ascii")
        value = dict(schema_version="secmate-v2-planning-resources-v1",
            descriptor_sha256=hashlib.sha256(descriptor.read_bytes()).hexdigest(),
            catalogue_sha256=hashlib.sha256(raw_catalog).hexdigest(),
            source_hashes=sources, methods=native["methods"], risks=native["risks"],
            resource_matrix=resource_matrix)
        return json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False).encode("ascii") + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = export_bytes()
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != raw:
            raise SystemExit("Planning resource export drift.")
    else:
        if args.output.is_symlink() or args.output.parent.is_symlink():
            raise SystemExit("Unsafe export destination.")
        args.output.write_bytes(raw)
    print(hashlib.sha256(raw).hexdigest(), "offline planning resources; no public execution")


if __name__ == "__main__":
    main()
