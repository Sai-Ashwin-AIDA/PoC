"""Explicit source/schema export only; never imported by main or startup."""

import argparse
import hashlib
import json
from pathlib import Path

from .local_agent_host_contracts import schema
from .local_agent_v2_validation import CONTRACT_ROOT, HOST


def export_bytes():
    return json.dumps(schema(), ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False).encode("ascii") + b"\n"


def export_files():
    from .local_agent_v2_vectors import fixtures
    return {"host.schema.json": export_bytes(), "fixtures/conformance.json":
        json.dumps(fixtures(), ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False).encode("ascii") + b"\n"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CONTRACT_ROOT / HOST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    for filename, raw in sorted(export_files().items()):
        path = args.output / filename
        if args.check:
            if not path.is_file() or path.read_bytes() != raw:
                raise SystemExit("Host schema export differs: " + filename)
        else:
            if path.is_symlink() or args.output.is_symlink():
                raise SystemExit("Refusing a reparse/symlink export.")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        print(filename + " " + hashlib.sha256(raw).hexdigest() + " (contract-only; no runtime enabled)")


if __name__ == "__main__":
    main()
