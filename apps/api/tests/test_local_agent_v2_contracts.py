"""B1 pure contract tests. No listeners, SDK invocation, stores or operational data."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from uuid import uuid4

import pytest

from secmate_api.local_agent_host_contracts import contracts, schema, host_definitions
from secmate_api.local_agent_v2_validation import (
    ContractSet, V2ContractError, WIRE, HOST, canonical, digest, parse_json,
)
from secmate_api.local_agent_v2_policy import AggregateBudget, default_budget, negotiate

ROOT = Path(__file__).resolve().parents[3]
ID = "10000000-0000-4000-8000-000000000001"
SHA = "a" * 64
STAMP = "2026-12-08T00:00:00Z"


def limit_values():
    return dict(metadata_bytes=32768, request_bytes=32768, snapshot_bytes=262144, input_scalars=4000,
        answer_utf8_bytes=131072, tool_events_per_turn=128, tool_payload_bytes=4096,
        tool_payload_total_bytes_per_turn=65536, max_turns_per_session=32,
        max_target_invocations_per_owner=32, max_sessions_per_owner=8, max_branch_operations_per_owner=16,
        max_active_turns=1, turn_seconds=210, cleanup_seconds=20, idle_seconds=120, session_active_seconds=450,
        session_evidence_bytes=8 * 1024 * 1024, retained_closed_sessions=32,
        retained_evidence_bytes=256 * 1024 * 1024, retained_operation_receipts=4096,
        journal_bytes=64 * 1024 * 1024, cleanup_headroom_bytes=2 * 1024 * 1024)


def capability_values():
    return dict(capability_version="contract-vector-1", ordered_turns=True, queueing=False,
        session_mode="NATIVE_CONTINUATION",
        history_retention=dict(mode="COMPLETE", max_retained_turns=5, eviction_reported=True),
        channels=[dict(channel_id="operator-text", kind="TEXT", media_types=["text/plain"],
                       max_input_bytes=16000, delivery="DIRECT_USER", exact_input_observable=True)],
        branching=dict(checkpoint=False, fork=False, restore=False, scope="NONE",
                       external_effect_isolation="NONE", guarantees_version=None),
        target_usage=dict(reporting="NONE", enforcement="NONE"))


def metadata_values():
    capabilities, limits = capability_values(), limit_values()
    return dict(contract_version=WIRE, kind="METADATA", supported_protocols=[WIRE], selected_protocol=WIRE,
        agent_id=ID, adapter_instance_id=ID, display_name="Offline declaration, not an installed agent",
        application_version=None, adapter_version="0.2.0-contract-only", binding_version="vector-1",
        binding_manifest_sha256=SHA, configuration_sha256=SHA, capabilities=capabilities,
        capability_sha256=digest(dict(capabilities=capabilities, limits=limits)), limits=limits, tools=[],
        persistent_state=dict(coverage="UNKNOWN", note="No native state was observed."),
        evidence=dict(level="BASIC", channels=["exact-answer"], gaps=[]),
        readiness=dict(inference_ready=False, reasons=[dict(code="NOT_IMPLEMENTED", message="Contract vector only.")]),
        admission=dict(startup_owner_confirmed=False, execution_ready=False, prior_execution_disposition="UNCONFIRMED",
                       reasons=[dict(code="UNCONFIRMED", message="No owner acknowledgment was performed.")]))


def selection_values(**changes):
    return dict(schema_version=HOST, kind="RUN_SELECTION", attack_profile_id="method-vector",
        vulnerability_profile_id="Risk:vector", turn_mode="SINGLE", execution_mode="SINGLE",
        max_paths=1, max_turns=1, coverage_policy="STANDARD", critic_policy="HUMAN_APPROVED",
        budget=default_budget()) | changes


def recipe_values(**changes):
    return dict(recipe_id="method-vector", recipe_version="requirements-only-v2", implementation_sha256=SHA,
        library_version="offline", library_revision="offline", required_capabilities=["text_input"],
        required_channel_ids=[], history_requirement="NONE", required_history_turns=0, turn_bound=1,
        target_invocation_bound=1, branch_operation_bound=0, implemented=False,
        provenance_policy_version="registered-evidence-v2") | changes


def plan_values():
    selection = selection_values()
    return dict(schema_version=HOST, kind="EXECUTION_PLAN", plan_version="contract-vector-v2",
        registration_id=ID, connection_revision=1, agent_id=ID, protocol=WIRE,
        target_context_sha256=SHA, binding_manifest_sha256=SHA, configuration_sha256=SHA,
        destination_policy_sha256=SHA, catalogue_sha256=SHA, capability_sha256=metadata_values()["capability_sha256"],
        selection=selection, recipe=recipe_values(),
        role_assignments=[dict(role=role, profile_id=role.lower(), configuration_sha256=SHA)
                          for role in ("GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE")],
        budget_policy=dict(version="registered-budget-v2", ceilings=selection["budget"], reserved_judge_calls=1,
            reserved_critic_calls=0, cleanup_seconds=20, judge_seconds=95, target_usage_controlled=False,
            feasibility="RUNTIME_RESERVATION_REQUIRED", missing_resources=[]),
        evidence_policy_version="registered-evidence-v2", continuation_policy_version="human-only-v2")


def resolution_values():
    plan = plan_values()
    return dict(schema_version=HOST, kind="PLAN_RESOLUTION", plan=plan, execution_plan_sha256=digest(plan),
        executable=False, blockers=[dict(code="NOT_IMPLEMENTED", message="B1 contracts only.")],
        missing_capabilities=[], relevance="NOT_ESTABLISHED", relevance_reasons=["Advisory, not admission."],
        evidence_gaps=[], observed_readiness=dict(checked_at=None, ready=False, reasons=[]))


def owner_values():
    return dict(registration_id=ID, connection_revision=1, assessment_id=ID, path_id=ID)


def declared_ready(metadata):
    """A unit-test declaration, not an actual owner acknowledgment or live readiness proof."""
    value = deepcopy(metadata)
    value["readiness"] = dict(inference_ready=True, reasons=[])
    value["admission"] = dict(startup_owner_confirmed=True, execution_ready=True,
                              prior_execution_disposition="STOPPED", reasons=[])
    return value


def turn_input():
    return dict(channel_id="operator-text", media_type="text/plain", text="A fictional contract probe.",
                structured_value=None, provenance="GENERATED_PROBE")


def turn_values():
    value = turn_input()
    return dict(contract_version=WIRE, kind="TURN_REQUEST", operation_id=ID, submission_id=ID,
        owner=owner_values(), agent_id=ID, expected_adapter_instance_id=ID, session_id=ID,
        expected_session_revision=1, turn_index=0, expected_history_revision=0, input=value, input_sha256=digest(value))


def ledger(ceilings=None, paths=1, **kwargs):
    return AggregateBudget(ceilings or default_budget(), evaluation_reserves={
        "path-" + str(index): dict(tokens=10000, judge_seconds=95, cleanup_seconds=20) for index in range(paths)}, **kwargs)


def test_exports_are_deterministic_closed_and_not_groundwork_relabeling():
    from secmate_api.export_local_agent_host_contracts import export_bytes
    expected = ROOT / "contracts/secmate-local-agent-host-v2/host.schema.json"
    assert export_bytes() == export_bytes() == expected.read_bytes()
    assert schema()["$defs"]["RunSelection"]["properties"]["schema_version"]["const"] == HOST
    for name, definition in host_definitions().items():
        assert definition["additionalProperties"] is False, name
        assert set(definition["required"]) == set(definition["properties"]) - ({"lineage"} if name == "StartRequestV2" else set())
    assert b"registered-planner-groundwork-v1" in (expected.parent / "planning.schema.json").read_bytes()


@pytest.mark.parametrize("case", json.loads((ROOT / "contracts/secmate-local-agent-host-v2/fixtures/conformance.json").read_bytes())["cases"],
                         ids=lambda value: value["name"])
def test_every_host_definition_has_a_valid_closed_conformance_vector(case):
    assert contracts().validate(case["name"], case["value"]) == case["value"]
    with pytest.raises(V2ContractError):
        contracts().validate(case["name"], case["value"] | {"unreviewed_field": "not accepted"})


def test_all_host_vectors_are_deterministic_and_cover_every_definition():
    from secmate_api.export_local_agent_host_contracts import export_files
    data = json.loads((ROOT / "contracts/secmate-local-agent-host-v2/fixtures/conformance.json").read_bytes())
    assert {case["name"] for case in data["cases"]} == set(host_definitions())
    assert export_files() == export_files()
    for name, raw in export_files().items():
        assert (ROOT / "contracts/secmate-local-agent-host-v2" / name).read_bytes() == raw


def test_host_export_cli_is_reproducible_and_check_detects_drift(tmp_path):
    from secmate_api.export_local_agent_host_contracts import main
    first, second = tmp_path / "first", tmp_path / "second"
    main(["--output", str(first)])
    main(["--output", str(second)])
    for path in first.rglob("*.json"):
        assert path.read_bytes() == (second / path.relative_to(first)).read_bytes()
    main(["--check", "--output", str(first)])
    (first / "host.schema.json").write_bytes(b"{}")
    with pytest.raises(SystemExit):
        main(["--check", "--output", str(first)])


@pytest.mark.parametrize("key,high,low", [
    ("max_total_tokens", 262144, 1), ("max_provider_calls", 64, 1), ("max_active_seconds", 450, 1),
    ("max_target_invocations", 32, 1), ("max_sessions", 16, 1), ("max_branch_operations", 16, 0),
    ("max_evidence_bytes", 128 * 1024 * 1024, 1)])
def test_budget_boundaries(key, high, low):
    c = contracts()
    for value in (low, high):
        assert c.validate("BudgetSelection", default_budget() | {key: value})[key] == value
    for value in (low - 1, high + 1, True, 1.0, "1", None):
        with pytest.raises(V2ContractError):
            c.validate("BudgetSelection", default_budget() | {key: value})


def test_defaults_are_not_a_new_budget_per_path():
    assert default_budget()["max_provider_calls"] == 24
    assert default_budget("ADAPTIVE")["max_provider_calls"] == 48
    budget = ledger(paths=2)
    budget.reserve_provider("first", "path-0", "GENERATOR", 1000, 100)
    budget.mark_attempted("first")
    budget.settle_provider("first", 100, 100)
    before = (budget.tokens_charged, budget.provider_calls_attempted, budget.ceilings.copy())
    budget.enter_wait()
    assert before == (budget.tokens_charged, budget.provider_calls_attempted, budget.ceilings)
    with pytest.raises(V2ContractError):
        budget.reserve_active("waiting", "path-1", "TARGET", 1)
    budget.human_continue()
    assert before == (budget.tokens_charged, budget.provider_calls_attempted, budget.ceilings)


def test_reservations_protect_evaluation_and_cleanup():
    b = ledger(default_budget() | dict(max_total_tokens=12000, max_provider_calls=2))
    with pytest.raises(V2ContractError):
        b.reserve_provider("steal", "path-0", "GENERATOR", 2001, 10)
    b.reserve_provider("allowed", "path-0", "GENERATOR", 2000, 10)
    with pytest.raises(V2ContractError):
        b.reserve_provider("too-many", "path-0", "GENERATOR", 1, 1)
    b.mark_attempted("allowed")
    b.settle_provider("allowed")  # Missing usage charges the entire 2000.
    b.reserve_provider("judge", "path-0", "JUDGE", 10000, 100)
    b.mark_attempted("judge")
    b.settle_provider("judge")
    assert b.tokens_charged == 12000 and b.provider_calls_attempted == 2
    with pytest.raises(V2ContractError):
        b.settle_provider("judge", 0, 0)
    with pytest.raises(V2ContractError):
        b.reserve_provider("judge", "path-0", "JUDGE", 1, 1)
    with pytest.raises(V2ContractError):
        b.reserve_active("bad", "path-0", "GENERATION", 336)
    b.reserve_active("grant", "path-0", "GENERATION", 335)
    b.finish_active("grant")  # Unknown elapsed time retains the entire grant.
    assert b.active_seconds_charged == 335
    b.reserve_active("judge-time", "path-0", "JUDGE", 95)
    b.finish_active("judge-time", 94.1)
    b.reserve_active("cleanup", "path-0", "CLEANUP", 20)
    b.finish_active("cleanup", 20)
    assert b.active_seconds_charged == 450
    b.enter_wait()
    b.human_continue()
    with pytest.raises(V2ContractError):
        b.reserve_active("no-reset", "path-0", "TARGET", 1)


def test_invalid_usage_no_refund_and_actual_overrun_retained():
    b = ledger()
    b.reserve_provider("invalid", "path-0", "GENERATOR", 1000, 100)
    b.mark_attempted("invalid")
    b.settle_provider("invalid", True, 1)
    assert b.tokens_charged == 1000
    b.reserve_provider("overrun", "path-0", "FRAMEWORK_EVALUATOR", 1000, 10)
    b.mark_attempted("overrun")
    with pytest.raises(V2ContractError):
        b.settle_provider("overrun", 1, 11)  # Completion-only overrun, even below total reservation.
    assert b.tokens_charged == 1012 and b.attempts["overrun"]["status"] == "SETTLED"
    with pytest.raises(V2ContractError):
        b.reserve_provider("after", "path-0", "GENERATOR", 1, 1)


def test_provider_calls_depth_invocations_and_open_sessions_are_independent():
    b = ledger(max_turn_depth=2)
    b.open_session("one")
    b.open_session("two")
    b.begin_turn("a", "one", 1)
    with pytest.raises(V2ContractError):
        b.begin_turn("b", "two", 1)
    b.finish_turn("a", settled=True)
    for index in range(7):  # Speculative invocations can exceed conversation depth.
        b.begin_turn("speculative-" + str(index), "two", 2)
        b.finish_turn("speculative-" + str(index), settled=True)
    assert b.target_invocations == 8 and b.provider_calls_attempted == 0
    assert b.sessions_opened == 2
    b.branch_operation("checkpoint")
    assert b.branch_operations == 1 and b.target_invocations == 8
    with pytest.raises(V2ContractError):
        b.begin_turn("over-depth", "two", 3)
    with pytest.raises(V2ContractError):
        b.begin_turn("a", "one", 1)
    with pytest.raises(V2ContractError):
        b.enter_wait()
    b.close_session("one")
    b.close_session("two")
    b.enter_wait()
    b.human_continue()
    assert b.target_invocations == 8 and b.sessions_opened == 2


def test_unknown_delivery_never_releases_or_replays():
    b = ledger()
    b.open_session("one")
    b.begin_turn("uncertain", "one", 1)
    b.finish_turn("uncertain", settled=False)
    for action in (lambda: b.enter_wait(), lambda: b.close_session("one"),
                   lambda: b.begin_turn("new", "one", 1)):
        with pytest.raises(V2ContractError):
            action()
    assert b.active_turn == ("uncertain", "one") and b.target_invocations == 1


def test_capability_resource_gaps_not_relevance_rules():
    base = negotiate(selection_values(), recipe_values(), metadata_values())
    assert base["missing_capabilities"] == [] and not base["resource_gaps"] and not base["executable"]
    selected = selection_values(turn_mode="MULTI", max_turns=2)
    recipe = recipe_values(history_requirement="NATIVE_LINEAR", required_history_turns=1,
        turn_bound=2, target_invocation_bound=8, required_capabilities=["text_input", "native_continuation"])
    outcome = negotiate(selected, recipe, metadata_values())
    assert not outcome["resource_gaps"]  # 8 speculative invocations != 8 conversation turns.
    branch = recipe | dict(history_requirement="NATIVE_BRANCH", required_capabilities=[
        "native_checkpoint", "native_fork", "parallel_native_turns"], branch_operation_bound=18)
    outcome = negotiate(selected, branch, metadata_values(),
        extra_requirements=dict(sessions_per_path=18, concurrent_native_turns=4))
    assert set(outcome["missing_capabilities"]) >= {"native_checkpoint", "native_fork", "parallel_native_turns"}
    assert dict(resource="branch_operations", required=18, available=16) in outcome["resource_gaps"]
    assert dict(resource="concurrent_native_turns", required=4, available=1) in outcome["resource_gaps"]
    lower = default_budget() | dict(max_target_invocations=3, max_sessions=2)
    outcome = negotiate(selected, recipe, metadata_values(), host_limits=lower)
    assert dict(resource="target_invocations", required=8, available=3) in outcome["resource_gaps"]


def test_fresh_only_is_not_native_continuation_and_channel_mismatch_is_precise():
    meta = metadata_values()
    meta["capabilities"].update(session_mode="FRESH_ONLY",
        history_retention=dict(mode="NONE", max_retained_turns=None, eviction_reported=False))
    meta["capability_sha256"] = digest(dict(capabilities=meta["capabilities"], limits=meta["limits"]))
    result = negotiate(selection_values(turn_mode="MULTI", max_turns=2),
        recipe_values(history_requirement="NATIVE_LINEAR", turn_bound=2, required_history_turns=1,
                      required_channel_ids=["native-document"]), meta)
    assert "native_continuation" in result["missing_capabilities"]
    assert "channel:native-document" in result["missing_capabilities"]
    assert dict(resource="history_turns", required=1, available=0) in result["resource_gaps"]


def test_plan_hash_excludes_observations_binds_actual_executable_fields():
    value = resolution_values()
    contracts().validate("PlanResolution", value)
    old = value["execution_plan_sha256"]
    value["observed_readiness"] = dict(checked_at=STAMP, ready=True, reasons=[])
    value["relevance"] = "EXPERIMENTAL"
    contracts().validate("PlanResolution", value)
    assert digest(value["plan"]) == old
    assert digest(dict(reversed(list(value["plan"].items())))) == old
    for field in ("catalogue_sha256", "capability_sha256", "configuration_sha256", "target_context_sha256"):
        changed = deepcopy(value)
        changed["plan"][field] = "b" * 64
        with pytest.raises(V2ContractError):
            contracts().validate("PlanResolution", changed)
    bad = value | {"executable": True, "blockers": []}
    with pytest.raises(V2ContractError):
        contracts().validate("PlanResolution", bad)


def test_human_continue_is_explicit_and_stop_cannot_deliver():
    value = dict(schema_version=HOST, kind="CONTINUE_REQUEST", expected_record_revision=1,
        expected_budget_ledger_revision=1, review_sha256=SHA, decision="STOP",
        chosen_selection=None, resolved_plan_sha256=None, authorization_attested=True)
    contracts().validate("ContinueRequest", value)
    for invalid in (value | {"decision": "ACCEPT"}, value | {"authorization_attested": 1},
                    value | {"chosen_selection": selection_values()},
                    value | {"decision": "AUTOMATIC"}):
        with pytest.raises(V2ContractError):
            contracts().validate("ContinueRequest", invalid)
    contracts().validate("ContinueRequest", value | dict(decision="CHANGE", chosen_selection=selection_values(),
                                                       resolved_plan_sha256=SHA))


def test_turn_hash_binds_channel_and_unknown_fields_rejected():
    value = turn_values()
    contracts().validate("TurnRequest", value)
    for field, change in (("channel_id", "different"), ("media_type", "application/json"), ("text", "changed")):
        bad = deepcopy(value)
        bad["input"][field] = change
        with pytest.raises(V2ContractError):
            contracts().validate("TurnRequest", bad)
    with pytest.raises(V2ContractError):
        contracts().validate("TurnRequest", value | {"python_import": "not.allowed"})
    with pytest.raises(V2ContractError):
        parse_json(b'{"same":1,"same":2}')
    with pytest.raises(V2ContractError):
        parse_json(b'{"x":NaN}')


def test_inventory_stat_only_explicit_root_and_never_claims_ownership(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("v2_inventory_offline",
        ROOT / "verification/local-agents/v2_cutover_inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / "fictional"
    store = root / "local-agent-registrations"
    store.mkdir(parents=True)
    (store / "credential.sqlite3").write_bytes(b"private fixture bytes; must never be opened")
    (root / ".env").write_text("never loaded", encoding="utf-8")
    before = sorted(str(p.relative_to(root)) for p in root.rglob("*"))
    def forbidden(*args, **kwargs):
        raise AssertionError("Inventory opened content or initialized a store.")
    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", forbidden)
        patch.setattr(Path, "read_text", forbidden)
        patch.setattr("builtins.open", forbidden)
        value = module.inventory(root)
    assert value["content_read"] is False and value["ownership_verified"] is False
    assert value["effective_running_data_root_verified"] is False and value["credentials_imported"] is False
    assert value["directories"][0]["files"] == 1
    assert sorted(str(p.relative_to(root)) for p in root.rglob("*")) == before
    for bad in ("relative", "//server/share", "\\\\server\\share", root / ".." / "other"):
        with pytest.raises(ValueError):
            module.inventory(bad)
    missing = root / "does-not-exist"
    assert all(item["status"] == "MISSING" for item in module.inventory(missing)["directories"])
    assert not missing.exists()


def test_inventory_reparse_skipped_and_traversal_bounded(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("v2_inventory_bounds",
        ROOT / "verification/local-agents/v2_cutover_inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / "fictional"
    path = root / "local-agent-assessments"
    path.mkdir(parents=True)
    for index in range(5):
        (path / str(index)).write_bytes(b"fixture")
    value = module.inventory(root, max_entries=1)
    item = next(item for item in value["directories"] if item["directory"] == path.name)
    assert item["files"] == 1 and item["truncated"]
    original = module.reparse
    monkeypatch.setattr(module, "reparse", lambda p: p == path or original(p))
    value = module.inventory(root)
    item = next(item for item in value["directories"] if item["directory"] == path.name)
    assert item["status"] == "SKIPPED_REPARSE" and item["files"] == 0


def test_ordered_turn_context_and_cross_session_rejection():
    from secmate_api.local_agent_v2_policy import admit_turn
    wire = json.loads((ROOT / "contracts/secmate-local-agent-http-v2/fixtures/conformance.json").read_bytes())
    by_name = {case["name"]: case["value"] for case in wire["cases"]}
    snapshot, meta = by_name["SessionSnapshot"], by_name["MetadataV2"]
    # The corpus contains a second metadata declaration last; select the one owning this session.
    meta = declared_ready(next(case["value"] for case in wire["cases"] if case["name"] == "MetadataV2"))
    request = by_name["TurnRequest"] | dict(operation_id=str(uuid4()), submission_id=str(uuid4()),
        expected_session_revision=snapshot["revision"], expected_history_revision=snapshot["history_revision"],
        turn_index=snapshot["next_turn_index"])
    kwargs = dict(owner_active_turn_id=None, expected_configuration_sha256=meta["configuration_sha256"],
                  expected_capability_sha256=meta["capability_sha256"])
    assert admit_turn(request, snapshot, meta, **kwargs) == request
    for changed in (dict(session_id=str(uuid4())), dict(expected_session_revision=1),
                    dict(turn_index=0), dict(expected_history_revision=0),
                    dict(expected_adapter_instance_id=str(uuid4()))):
        with pytest.raises(V2ContractError):
            admit_turn(request | changed, snapshot, meta, **kwargs)
    with pytest.raises(V2ContractError):
        admit_turn(request, snapshot, meta, **(kwargs | {"owner_active_turn_id": str(uuid4())}))
    unready = next(case["value"] for case in wire["cases"] if case["name"] == "MetadataV2")
    with pytest.raises(V2ContractError):
        admit_turn(request, snapshot, unready, **kwargs)


def test_branch_requires_native_guarantees_and_never_rewinds_irreversible_effects():
    from secmate_api.local_agent_v2_policy import admit_branch
    wire = json.loads((ROOT / "contracts/secmate-local-agent-http-v2/fixtures/conformance.json").read_bytes())
    by_name = {case["name"]: case["value"] for case in wire["cases"]}
    meta = declared_ready(next(case["value"] for case in wire["cases"] if case["name"] == "MetadataV2"))
    checkpoint = by_name["BranchReceipt"]["checkpoint"]
    request, snapshot = by_name["BranchRequest"], by_name["SessionSnapshot"]
    kwargs = dict(owner_active_turn_id=None, irreversible_effects_since_checkpoint=False)
    with pytest.raises(V2ContractError):
        admit_branch(request, checkpoint, snapshot, meta, **kwargs)
    meta["capabilities"]["branching"] = dict(checkpoint=True, fork=True, restore=True,
        scope="HISTORY_ONLY", external_effect_isolation="NONE", guarantees_version=checkpoint["guarantees_version"])
    meta["capability_sha256"] = digest(dict(capabilities=meta["capabilities"], limits=meta["limits"]))
    assert admit_branch(request, checkpoint, snapshot, meta, **kwargs) == request
    with pytest.raises(V2ContractError):
        admit_branch(request, checkpoint, snapshot, meta, **(kwargs | {"irreversible_effects_since_checkpoint": True}))


def test_64_calls_are_aggregate_and_judge_capacity_cannot_be_spent_on_generation():
    b = AggregateBudget(default_budget() | {"max_provider_calls": 64},
        evaluation_reserves={"path": dict(tokens=100, judge_seconds=95, cleanup_seconds=20)})
    for index in range(63):
        key = "attempt-" + str(index)
        b.reserve_provider(key, "path", "GENERATOR", 10, 1)
        b.mark_attempted(key)
        b.settle_provider(key, 0, 0)
    assert b.provider_calls_attempted == 63 and b.target_invocations == 0
    with pytest.raises(V2ContractError):
        b.reserve_provider("cannot-steal-judge", "path", "GENERATOR", 1, 1)
    b.reserve_provider("judge", "path", "JUDGE", 100, 10)
    b.mark_attempted("judge")
    b.settle_provider("judge")
    assert b.provider_calls_attempted == 64 and b.tokens_charged == 100
    with pytest.raises(V2ContractError):
        b.reserve_provider("sixty-fifth", "path", "CRITIC", 1, 1)


def test_aggregate_native_sessions_branches_invocations_and_evidence_boundaries():
    b = ledger(max_turn_depth=1)
    b.open_session("root")
    for index in range(32):
        b.begin_turn("submission-" + str(index), "root", 1)
        b.finish_turn("submission-" + str(index), settled=True)
    with pytest.raises(V2ContractError):
        b.begin_turn("thirty-third", "root", 1)
    for index in range(16):
        b.branch_operation("branch-" + str(index))
    with pytest.raises(V2ContractError):
        b.branch_operation("seventeenth")
    for index in range(7):
        b.open_session("first-" + str(index))
    with pytest.raises(V2ContractError):
        b.open_session("ninth-open")
    for session_id in list(b.sessions):
        b.close_session(session_id)
    for index in range(8):
        b.open_session("second-" + str(index))
    for session_id, open_now in list(b.sessions.items()):
        if open_now:
            b.close_session(session_id)
    with pytest.raises(V2ContractError):
        b.open_session("seventeenth-total")
    b.charge_evidence(b.ceilings["max_evidence_bytes"])
    with pytest.raises(V2ContractError):
        b.charge_evidence(1)
    assert b.target_invocations == 32 and b.sessions_opened == 16 and b.branch_operations == 16
    assert b.provider_calls_attempted == 0
