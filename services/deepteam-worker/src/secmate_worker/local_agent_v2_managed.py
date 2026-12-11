"""Dormant managed composition; no default roots, clients, secrets or dispatcher."""

import os
import sys
from pathlib import Path
from time import perf_counter

from . import job_runtime
from .local_agent_v2_contracts import load_contracts, source_hashes
from .local_agent_v2_inventory import source_inventory, application_inventory
from .local_agent_v2_dependencies import adopt_controller_closures


async def execute_managed(input_path, *, role_client_factory, client_factory, stream=None):
    """Factories are trusted capabilities injected by the authorized composition.

    The public frozen input cannot name/import a provider, binding or factory.
    No factory runs until PID/fence/source/plan/private-frame checks succeed.
    """
    job_runtime.require_permission("WATCHDOG")
    from .runtime_policy import validate_runtime
    validate_runtime()
    job = job_runtime.job()
    if job["kind"] != "REGISTERED_V2_PATH":
        raise RuntimeError("Wrong managed registered-agent stage.")
    validator, contracts, _ = load_contracts(source_hashes())
    public = validator.parse_json(job_runtime.read_frozen(input_path), 1048576)
    from secmate_api.jobs import JobLedger
    from secmate_api.local_agent_v2_execution import DurableBudget, V2ExecutionOwner
    from secmate_api.local_agent_v2_store import CampaignStore
    from secmate_api.local_agent_v2_handoff import decode_private_frame
    from secmate_api.connected_assessment_handoff import read_worker_frame
    from secmate_api.connection_secrets import WindowsDPAPI

    if (public["campaign_id"] != job["v2_campaign_id"] or public["fence"] != job["v2_fence"]):
        raise RuntimeError("Managed public/global ownership identity mismatch.")
    ledger = JobLedger(Path(public["lock_path"]))
    if ledger.path.resolve() != Path(os.environ["SECMATE_JOB_DB"]).resolve():
        raise RuntimeError("Managed public input selected a different job ledger.")
    hold = ledger.v2_ownership(public["campaign_id"], public["fence"])
    frozen = hold["frozen"]
    expected_application = {key: value for key, value in frozen["runtime_sources"].items()
                            if key != "installed_dependency_closures"}
    if (validator.digest(public["plan"]) != frozen["plan_sha256"] or
            public["host_root"] != frozen["host_root"] or
            application_inventory() != expected_application):
        raise RuntimeError("Managed plan/store/source capability changed.")
    binding = {key: job[key] for key in (
        "job_id", "token", "worker_pid", "worker_identity", "v2_campaign_id", "v2_fence")}
    binding.update(frozen_sha256=job["v2_frozen_sha256"],
                   plan_sha256=frozen["plan_sha256"], assessment_id=frozen["assessment_id"],
                   path_id=frozen["path_id"])
    ciphertexts = read_worker_frame(
        sys.stdin.buffer if stream is None else stream, binding,
        deadline=min(perf_counter() + 30, hold["deadline"]),
        permission=lambda: job_runtime.require_permission("WATCHDOG"),
        decoder=decode_private_frame)
    job_runtime.require_permission("WATCHDOG")
    secrets = {role: WindowsDPAPI().unprotect(ciphertext)
               for role, ciphertext in ciphertexts.items()}
    job_runtime.bind_registered_v2_private(binding)
    adopt_controller_closures(frozen["runtime_sources"]["installed_dependency_closures"],
                             job["controller_pid"], job["controller_identity"])
    if source_inventory() != frozen["runtime_sources"]:
        raise RuntimeError("Private controller dependency capability changed.")
    # Framework imports may be substantial and must not consume the short
    # private-frame transfer window or run before credential authorization.
    from .local_agent_v2_assessment import execute_path
    owner = V2ExecutionOwner.attach_managed(
        ledger, public["campaign_id"], public["fence"], source_guard=source_inventory,
        managed_guard=job_runtime.require_permission)
    store = CampaignStore(Path(public["host_root"]))
    budget = DurableBudget(store, public["campaign_id"], public["fence"], ownership=owner)
    role_clients = role_client_factory(public, secrets)
    try:
        async with client_factory(public, secrets["ADAPTER"]) as client:
            return await execute_path(
                **{key: public[key] for key in ("plan", "context", "start", "metadata", "open_request")},
                client=client, role_clients=role_clients, budget=budget,
                store=store, validator=validator, contracts=contracts)
    finally:
        # No plaintext is returned, persisted in the plan, or added to diagnostics.
        # Python does not promise cryptographic erasure of already constructed clients.
        secrets.clear()
