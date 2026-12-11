"""Deploy only API/static for the approved strict-JSON amendment; Harbor stays owned."""
import argparse
import json
from pathlib import Path

import repair_json_manifests_20261202 as manifests
import run_repair_services_20261202 as services

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"verification/local-agents/repairs-json-20261202"
PIN=HERE/"deployment-pin.json"
services.HERE=HERE
services.PIN=PIN
services.verified=manifests.verified

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["api","static"])
    mode=parser.parse_args().mode
    from secmate_api import jobs
    harbor=json.loads((ROOT/"verification/local-agents/repairs-20261202/harbor-process.json").read_bytes())
    assert jobs.process_identity(harbor["pid"])==harbor["creation_identity"]
    services.main(mode)
