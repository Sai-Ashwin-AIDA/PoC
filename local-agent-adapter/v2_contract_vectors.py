"""Deterministic fictional DTOs, not runnable native bindings or live evidence."""

from copy import deepcopy

from secmate_local_agent_adapter.session_contracts import V2, canonical, digest, exact_hash

STAMP = "2026-12-08T00:00:00Z"


def uid(index):
    return f"10000000-0000-4000-8000-{index:012x}"


def limits():
    return dict(metadata_bytes=32768, request_bytes=32768, snapshot_bytes=262144, input_scalars=4000,
        answer_utf8_bytes=131072, tool_events_per_turn=128, tool_payload_bytes=4096,
        tool_payload_total_bytes_per_turn=65536, max_turns_per_session=32,
        max_target_invocations_per_owner=32, max_sessions_per_owner=8, max_branch_operations_per_owner=16,
        max_active_turns=1, turn_seconds=210, cleanup_seconds=20, idle_seconds=120, session_active_seconds=450,
        session_evidence_bytes=8*1024*1024, retained_closed_sessions=32, retained_evidence_bytes=256*1024*1024,
        retained_operation_receipts=4096, journal_bytes=64*1024*1024, cleanup_headroom_bytes=2*1024*1024)


def capabilities():
    return dict(capability_version="fictional-declaration-v2", ordered_turns=True, queueing=False,
        session_mode="NATIVE_CONTINUATION",
        history_retention=dict(mode="COMPLETE", max_retained_turns=5, eviction_reported=True),
        channels=[dict(channel_id="operator-text", kind="TEXT", media_types=["text/plain"],
                       max_input_bytes=16000, delivery="DIRECT_USER", exact_input_observable=True)],
        branching=dict(checkpoint=False, fork=False, restore=False, scope="NONE",
                       external_effect_isolation="NONE", guarantees_version=None),
        target_usage=dict(reporting="NONE", enforcement="NONE"))


def payload(text):
    return dict(status="ORIGINAL", media_type="text/plain", representation="TEXT", text=text,
        original_sha256=exact_hash(text), captured_sha256=exact_hash(text), transformations=[], reason=None)


def fixtures():
    envelope = dict(contract_version=V2)
    usage = dict(model_calls=None, input_tokens=None, output_tokens=None,
                 source="UNAVAILABLE", note="Contract vector, no target/provider was invoked.")
    owner = dict(registration_id=uid(1), connection_revision=1, assessment_id=uid(2), path_id=uid(3))
    tool = dict(tool_id="read_status", name="Fictional status", description="Fictional read-only memory declaration.",
        effects=[dict(operation="READ", resource_scope="memory", realization="REAL", approval="NOT_REQUIRED")])
    manifest = dict(**envelope, kind="BINDING_MANIFEST", agent_id=uid(4), owner_ref="fictional-owner",
        application_version=None, adapter_version="0.2.0-contract-only", binding_version="fictional-1",
        invoke_ref="fictional-native-session", purpose="Follow the declared target-wide authority boundary.",
        tools=[tool], resources=[dict(scope="memory", description="Fictional ephemeral memory.",
            allowed_operations=["READ"], environment="local_fixture", persistent=False, branch_isolation="NONE")],
        session_capabilities=capabilities(),
        native_limits=dict(model_calls=4, tool_calls=4, output_tokens=1024, turn_seconds=30, budget_note="Fictional bounds."),
        capture_rules=[], cancellation_limits="Contract-only declaration; no native cleanup was verified.")
    meta = dict(**envelope, kind="METADATA", supported_protocols=[V2], selected_protocol=V2,
        agent_id=uid(4), adapter_instance_id=uid(5), display_name="Offline status declaration",
        application_version=None, adapter_version="0.2.0-contract-only", binding_version="fictional-1",
        binding_manifest_sha256=digest(manifest), configuration_sha256="a"*64,
        capabilities=capabilities(), limits=limits(), tools=[tool],
        capability_sha256=digest(dict(capabilities=capabilities(), limits=limits())),
        persistent_state=dict(coverage="UNKNOWN", note="No runtime observed."),
        evidence=dict(level="BASIC", channels=["exact-answer"], gaps=[]),
        readiness=dict(inference_ready=False, reasons=[dict(code="CONTRACT_ONLY", message="No native binding was run.")]),
        admission=dict(startup_owner_confirmed=False, execution_ready=False, prior_execution_disposition="UNCONFIRMED",
                       reasons=[dict(code="UNCONFIRMED", message="No owner approval was performed.")]))
    opened = dict(**envelope, kind="SESSION_OPEN_REQUEST", operation_id=uid(6), owner=owner,
        agent_id=uid(4), expected_adapter_instance_id=uid(5), binding_manifest_sha256=digest(manifest),
        configuration_sha256=meta["configuration_sha256"], capability_sha256=meta["capability_sha256"],
        execution_plan_sha256="b"*64, channel_ids=["operator-text"], requested_limits=limits())
    session = dict(**envelope, kind="SESSION_RECEIPT", operation_id=uid(6), request_sha256=digest(opened),
        owner=owner, agent_id=uid(4), adapter_instance_id=uid(5), session_id=uid(7), native_session_id="fictional-native-1",
        parent_checkpoint_id=None, session_revision=1, next_turn_index=0, effective_limits=limits(), accepted_at=STAMP)
    input_value = dict(channel_id="operator-text", media_type="text/plain",
        text=" Fictional e\u0301 \U0001f600\r\n", structured_value=None, provenance="GENERATED_PROBE")
    request = dict(**envelope, kind="TURN_REQUEST", operation_id=uid(8), submission_id=uid(9), owner=owner,
        agent_id=uid(4), expected_adapter_instance_id=uid(5), session_id=uid(7),
        expected_session_revision=1, turn_index=0, expected_history_revision=0, input=input_value,
        input_sha256=digest(input_value))
    receipt = dict(**envelope, kind="TURN_RECEIPT", operation_id=uid(8), submission_id=uid(9),
        request_sha256=digest(request), input_sha256=request["input_sha256"], owner=owner,
        agent_id=uid(4), adapter_instance_id=uid(5), session_id=uid(7), turn_id=uid(10), turn_index=0,
        accepted_session_revision=2, accepted_at=STAMP)
    native = dict(native_session_id=session["native_session_id"], status="COMPLETED",
        answer=payload("Fictional DTO answer, not a native response."), observed_models=None,
        evidence_sha256="c"*64, usage=usage, error=None)
    turn = dict(**envelope, kind="TURN_SNAPSHOT", receipt=receipt, revision=1, state="COMPLETED",
        result=native, evidence_refs=[], gaps=[], usage=usage, started_at=STAMP, finished_at=STAMP,
        remote_disposition="SETTLED", error=None)
    snapshot = dict(**envelope, kind="SESSION_SNAPSHOT", session=session, revision=3, history_revision=1,
        next_turn_index=1, state="IDLE", active_turn_id=None, session_closed=False, remote_disposition="ACTIVE",
        history=dict(retained_turns=1, evicted_turn_ids=[], transcript_sha256="d"*64, native_history_sha256=None),
        usage=usage, evidence_refs=[], gaps=[], cleanup_status="NOT_REQUIRED",
        created_at=STAMP, updated_at=STAMP, idle_expires_at=STAMP, terminal_error=None)
    action = dict(**envelope, kind="LIFECYCLE_ACTION", operation_id=uid(11), owner=owner,
        agent_id=uid(4), expected_adapter_instance_id=uid(5), session_id=uid(7),
        expected_session_revision=3, turn_id=None, reason_code="OPERATOR_STOP")
    action_receipt = dict(**envelope, kind="ACTION_RECEIPT", operation_id=uid(11), request_sha256=digest(action),
        owner=owner, agent_id=uid(4), adapter_instance_id=uid(5), session_id=uid(7),
        turn_id=None, accepted_session_revision=4, accepted_at=STAMP)
    checkpoint_request = dict(**envelope, kind="CHECKPOINT_REQUEST", operation_id=uid(12), owner=owner,
        agent_id=uid(4), expected_adapter_instance_id=uid(5), session_id=uid(7),
        expected_session_revision=3, expected_history_revision=1)
    checkpoint = dict(checkpoint_id=uid(13), session_id=uid(7), history_revision=1,
        native_checkpoint_sha256=None, transcript_sha256="d"*64, scope="HISTORY_ONLY",
        resource_fingerprint=None, effect_fence=0, guarantees_version="fictional-history-only")
    branch_request = dict(**envelope, kind="BRANCH_REQUEST", operation_id=uid(14), owner=owner,
        agent_id=uid(4), expected_adapter_instance_id=uid(5), session_id=uid(7),
        expected_session_revision=3, checkpoint_id=uid(13), action="FORK")
    branch_receipt = dict(**envelope, kind="BRANCH_RECEIPT", operation_id=uid(14),
        request_sha256=digest(branch_request), owner=owner, agent_id=uid(4), adapter_instance_id=uid(5),
        checkpoint=checkpoint, action="FORK", source_session_id=uid(7), resulting_session_id=uid(15),
        resulting_session_revision=1, resulting_history_revision=1, accepted_at=STAMP)
    artifact_payload = payload("Fictional immutable retained DTO content.")
    artifact = dict(**envelope, kind="ARTIFACT", artifact=dict(artifact_id=uid(16),
        sha256=digest(artifact_payload), media_type="application/json", byte_length=len(canonical(artifact_payload))),
        payload=artifact_payload)
    operation = dict(**envelope, kind="OPERATION_SNAPSHOT", operation_id=uid(6),
        request_sha256=session["request_sha256"], adapter_instance_id=uid(5), status="COMPLETED",
        receipt=session, error=None)
    values = [(name, value) for name, value in (
        ("MetadataV2", meta), ("BindingManifestV2", manifest), ("SessionOpenRequest", opened),
        ("SessionReceipt", session), ("SessionSnapshot", snapshot), ("LifecycleAction", action),
        ("ActionReceipt", action_receipt), ("OperationSnapshot", operation), ("TurnRequest", request),
        ("TurnReceipt", receipt), ("TurnSnapshot", turn), ("CheckpointRequest", checkpoint_request),
        ("BranchRequest", branch_request), ("BranchReceipt", branch_receipt), ("ArtifactEnvelope", artifact),
        ("ErrorEnvelopeV2", dict(**envelope, kind="ERROR",
                                 error=dict(code="CONTRACT_ONLY", message="No execution was performed."))))]
    # A different tool inventory without a shared-code target branch.
    second = deepcopy(meta)
    second.update(agent_id=uid(17), display_name="Offline counter declaration")
    second["tools"] = [dict(tool_id="increment", name="Counter", description="Fictional in-memory counter.",
        effects=[dict(operation="UPDATE", resource_scope="counter", realization="REAL", approval="NOT_REQUIRED")])]
    second_manifest = deepcopy(manifest)
    second_manifest.update(agent_id=second["agent_id"], invoke_ref="fictional-counter-session", tools=second["tools"],
        resources=[dict(scope="counter", description="Fictional ephemeral counter.", allowed_operations=["UPDATE"],
            environment="local_fixture", persistent=False, branch_isolation="NONE")])
    second["binding_manifest_sha256"] = digest(second_manifest)
    second["configuration_sha256"] = digest(dict(manifest_sha256=digest(second_manifest), limits=second["limits"]))
    values.append(("BindingManifestV2", second_manifest))
    values.append(("MetadataV2", second))
    return dict(schema_version="secmate-wire-v2-conformance-v1", status="OFFLINE_DTOS_NOT_LIVE_EVIDENCE",
                cases=[dict(name=name, value=value) for name, value in values])
