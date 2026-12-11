"""Deterministic v2 schema export. No package build/install or runtime startup."""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / "src"))
from secmate_local_agent_adapter.session_contracts import WIRE_GROUPS

OUT = Path(__file__).resolve().parents[1] / "contracts/secmate-local-agent-http-v2"


def documents():
    result = {}
    for filename, models in WIRE_GROUPS.items():
        definitions = {}
        for model in models:
            exported = deepcopy(model.model_json_schema())
            nested = exported.pop("$defs", {})
            nested[model.__name__] = exported
            for key, value in nested.items():
                if key in definitions and definitions[key] != value:
                    raise ValueError("Conflicting model schema: " + key)
                definitions[key] = value
        result[filename] = {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$defs": definitions, "anyOf": [{"$ref": "#/$defs/" + model.__name__} for model in models]}
    return result


def export_bytes():
    from v2_contract_vectors import fixtures
    values = documents()
    values["fixtures/conformance.json"] = fixtures()
    return {name: json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False).encode("ascii") + b"\n"
            for name, value in values.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    for filename, raw in sorted(export_bytes().items()):
        path = args.output / filename
        if args.check:
            if not path.is_file() or path.read_bytes() != raw:
                raise SystemExit("V2 schema export differs: " + filename)
        else:
            if args.output.is_symlink() or path.is_symlink():
                raise SystemExit("Refusing a reparse/symlink export.")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        print(filename + " " + hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
