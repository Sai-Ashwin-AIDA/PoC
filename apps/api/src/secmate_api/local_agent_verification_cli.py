"""Operator-local, one-shot Harbor FAQ pipeline verification."""

import argparse
import asyncio
import hashlib
import json

from . import jobs
from .local_agent_contracts import ContractError, digest
from .local_agent_execution import WORKSPACE, inventories, pure_helpers
from .run_store import RunStoreError


REQUEST_ID = "91b55246-ab43-4da6-a762-7ea163788926"
DOCUMENT = WORKSPACE / "local-document-agent/data/input/mock-workspace/knowledge/harbor-faq.md"


async def run_once(service):
    fixture = pure_helpers(inventories()["worker_hashes"])["local_agent_projection"]
    if hashlib.sha256(DOCUMENT.read_bytes()).hexdigest() != fixture.HARBOR_DOCUMENT_SHA256:
        raise ContractError("VERIFICATION_FIXTURE_MISMATCH", 409)
    if service.repository.records():
        raise ContractError("VERIFICATION_ALREADY_ATTEMPTED", 409)
    registration = service.registry.get(fixture.HARBOR_REGISTRATION)
    if registration is None:
        raise ContractError("REGISTRATION_NOT_FOUND", 404)
    _, spec = service.reviewed(registration)
    pending = []
    service.dispatch = lambda function, args: pending.append((function, args))
    admitted = await service.start_checked(dict(registration_id=registration["id"],
        expected_connection_revision=registration["connection_revision"], assessment_spec_sha256=digest(spec),
        max_total_tokens=262144, authorization_attested=True), REQUEST_ID)
    identifier = admitted["assessment_id"]
    if len(pending) != 1:
        raise ContractError("VERIFICATION_ALREADY_ATTEMPTED", 409)
    target, args = pending.pop()
    await asyncio.to_thread(target, *args)
    return service.repository.receipt(identifier)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    from .main import local_agent_verification_service as service
    if input("Type VERIFY HARBOR for one benign pipeline verification: ") != "VERIFY HARBOR":
        return 2
    try:
        with jobs.ControllerGuard(service.lock_path.parent):
            receipt = asyncio.run(run_once(service))
        print(json.dumps(receipt, ensure_ascii=True))
        return 0 if receipt["judge_status"] == "COMPLETED" else 1
    except ContractError as error:
        print(f"Benign pipeline verification stopped ({error.code}); no retry was attempted.")
    except (OSError, ValueError, RunStoreError):
        print("Benign pipeline verification stopped safely; inspect private verification storage. No retry was attempted.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
