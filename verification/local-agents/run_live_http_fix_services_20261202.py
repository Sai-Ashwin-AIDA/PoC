"""Pinned current deployment; never runs models or acknowledges startup implicitly."""
import argparse
from pathlib import Path
import live_http_manifests_20261202 as manifests
import run_repair_services_20261202 as services

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"verification/local-agents/live-http-fix-20261202"
services.HERE=HERE
services.PIN=HERE/"deployment-pin.json"
services.verified=manifests.verified

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["api","harbor","static"])
    services.main(parser.parse_args().mode)
