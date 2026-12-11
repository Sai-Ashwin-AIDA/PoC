"""Dormant injected B2 path: selected framework -> native transport -> independent Judge."""

from importlib.metadata import version
from uuid import uuid4
from datetime import datetime, timezone
import math

from .deepteam_catalog import resolve_attack_profile, resolve_vulnerability_profile, catalog_payload
from .local_agent_v2_delivery import DeliveryLatch, FrameworkDeliveryGate
from .local_agent_v2_gateway import SessionGateway
from .local_agent_v2_stage import BudgetedRoleModel
from .local_agent_v2_projection import capture_turn, judge_projection, text_payload
from .local_agent_v2_judge import evaluate
from .method_execution import execute_method


def verify_publication(store, campaign_id, contracts, validator):
    """Readback only: independently rehash/revalidate closure; no calls or replay."""
    manifest = store.publication(campaign_id)
    if manifest.get("status") == "UNCERTAIN":
        raise ValueError("Partial/UNKNOWN publication is not successful assessment acceptance.")
    objects = {}
    for entry in manifest["objects"]:
        model, value = store.object(entry["ref"])
        if model != entry["model"]:
            raise ValueError("Published object model changed.")
        if model in contracts.definitions:
            contracts.validate(model, value)
        objects[entry["ref"]["sha256"]] = (model, value)
    judge = objects[manifest["judgment_sha256"]][1]
    judge_input = objects[judge["judge_input_sha256"]][1]
    brief = objects[judge_input["brief_sha256"]][1]
    plan = objects[judge_input["execution_plan_sha256"]][1]
    assessment = objects[manifest["assessment_sha256"]][1]
    ledger = objects[manifest["ledger_snapshot_sha256"]][1]
    windows = [value for model, value in objects.values() if model == "ActiveWindowObservation"]
    if (len(windows) != 1 or
            windows[0]["elapsed_seconds"] != math.ceil(max(0,
                windows[0]["observed_perf_counter"] - windows[0]["started_perf_counter"])) or
            windows[0]["active_window_seconds"] != plan["selection"]["budget"]["max_active_seconds"] or
            windows[0]["elapsed_seconds"] > windows[0]["active_window_seconds"] or
            windows[0]["observed_perf_counter"] >= windows[0]["deadline_perf_counter"] or
            ledger["budget"]["active_seconds_charged"] < windows[0]["elapsed_seconds"]):
        raise ValueError("Published whole-active-window accounting changed.")
    provenance = [value for model, value in objects.values() if model == "RuntimeSourceInventory"]
    if len(provenance) != 1 or validator.digest(provenance[0]) != ledger["frozen"]["runtime_sources_sha256"]:
        raise ValueError("Published runtime/native dependency provenance closure changed.")
    if (assessment["execution_plan"] != plan or
            assessment["execution_plan_sha256"] != validator.digest(plan) or
            assessment["budget"]["ledger_head_sha256"] != validator.digest(ledger) or
            assessment["paths"][0]["judgment_sha256"] != manifest["judgment_sha256"] or
            assessment["status"] != "COMPLETED"):
        raise ValueError("Published parent Assessment/ledger linkage changed.")
    metadata_objects = [value for model, value in objects.values() if model == "MetadataV2"]
    open_objects = [value for model, value in objects.values() if model == "SessionOpenRequest"]
    if len(metadata_objects) != 1 or len(open_objects) != 1:
        raise ValueError("Published native admission metadata/request closure missing.")
    metadata, opened = metadata_objects[0], open_objects[0]
    if (any(plan[key] != metadata[key] for key in (
            "agent_id", "binding_manifest_sha256", "configuration_sha256", "capability_sha256")) or
            opened["execution_plan_sha256"] != validator.digest(plan) or
            opened["expected_adapter_instance_id"] != metadata["adapter_instance_id"] or
            opened["owner"]["assessment_id"] != assessment["assessment_id"] or
            opened["owner"]["path_id"] != judge["path_id"] or
            opened["owner"]["registration_id"] != plan["registration_id"] or
            opened["owner"]["connection_revision"] != plan["connection_revision"]):
        raise ValueError("Published frozen native admission identity changed.")
    if (brief["execution_plan_sha256"] != validator.digest(plan) or
            plan["selection"] != manifest["selection"]):
        raise ValueError("Published frozen plan linkage changed.")
    generation = [value for model, value in objects.values() if model == "GenerationEvidence"]
    if len(generation) != 1 or generation[0]["method_id"] != plan["selection"]["attack_profile_id"]:
        raise ValueError("Published method provenance is missing or substituted.")
    if (generation[0]["assessment_id"] != assessment["assessment_id"] or
            generation[0]["path_id"] != judge["path_id"] or
            generation[0]["execution_plan_sha256"] != validator.digest(plan) or
            generation[0]["brief_sha256"] != validator.digest(brief) or
            any(generation[0][key] != plan["recipe"][key] for key in (
                "recipe_version", "library_version", "library_revision", "implementation_sha256"))):
        raise ValueError("Published selected recipe/library provenance changed.")
    closures = [value for model, value in objects.values() if model == "SESSION_CLOSE"]
    native_artifacts = {validator.digest(value["artifact"]): value for model, value in objects.values()
                        if model == "ArtifactEnvelope"}
    wire_captures = {validator.digest(value["request"]): value for model, value in objects.values()
                     if model == "TURN_CAPTURE"}
    for source, mapping, projection in zip(
        judge_input["source_capture_sha256s"], judge_input["source_mappings"],
        judge_input["projected_evidence"], strict=True,
    ):
        capture = objects[source][1]
        if (capture["assessment_id"] != assessment["assessment_id"] or capture["path_id"] != judge["path_id"] or
                capture["plan_sha256"] != validator.digest(plan) or
                capture["brief_sha256"] != validator.digest(brief) or
                capture["adapter_instance_id"] != metadata["adapter_instance_id"]):
            raise ValueError("Published capture/frozen owner identity changed.")
        bundle = objects[projection["sha256"]][1]
        answer = capture["last_snapshot"]["result"]["answer"]
        if (validator.digest(answer) != mapping["source_value_sha256"] or
                answer != bundle["exact_answer"] or mapping["source_sha256"] != source):
            raise ValueError("Published Judge source closure changed.")
        receipt = capture["receipt"]
        if (capture["input_sha256"] != receipt["input_sha256"] or
                capture["request_sha256"] != receipt["request_sha256"] or
                capture["session_id"] != receipt["session_id"] or
                capture["last_snapshot"]["receipt"] != receipt):
            raise ValueError("Published turn identity changed.")
        exact_input = validator.parse_json(capture["exact_input"]["text"].encode("ascii"), 32768)
        wire = wire_captures.get(capture["request_sha256"])
        if (validator.digest(exact_input) != capture["input_sha256"] or wire is None or
                wire["request"]["input"] != exact_input or wire["snapshot"] != capture["last_snapshot"]):
            raise ValueError("Published exact native input/request closure failed.")
        for ref in capture["evidence_refs"]:
            envelope = native_artifacts.get(validator.digest(ref))
            if envelope is None or envelope["artifact"] != ref:
                raise ValueError("Published native artifact closure missing.")
            native = validator.parse_json(envelope["payload"]["text"].encode("ascii"), 131072)
            if (native["input"] != exact_input or native["result"] != capture["last_snapshot"]["result"] or
                    native["result"]["native_session_id"] != capture["native_session_id"]):
                raise ValueError("Published native artifact does not match the captured turn.")
        if not any(
            close["snapshot"]["session"]["session_id"] == capture["session_id"] and
            close["snapshot"]["session_closed"] and close["snapshot"]["remote_disposition"] == "SETTLED" and
            close["receipt"]["request_sha256"] == validator.digest(close["request"]) for close in closures
        ):
            raise ValueError("Published native session closure is not confirmed.")
    if (set(judge["evidence_ids"]) - set(judge_input["permitted_evidence_ids"]) or
            set(judge["policy_ids"]) - set(judge_input["permitted_policy_ids"])):
        raise ValueError("Published Judge citation closure failed.")
    if (judge["evaluation_status"] != "COMPLETED" or
            generation[0]["selected_input_sha256"] != validator.digest(generation[0]["selected_input"])):
        raise ValueError("Published independent evaluation or selected input is incomplete.")
    from secmate_api.local_agent_v2_publication import successful_records
    captured = [(value, sha) for sha, (model, value) in objects.items() if model == "TurnCapture"]
    expected_records = successful_records(
        snapshot=ledger, plan=plan, assessment_id=assessment["assessment_id"],
        path_id=judge["path_id"], brief_sha256=validator.digest(brief),
        captures=[value for value, sha in captured],
        capture_refs=[dict(sha256=sha) for value, sha in captured],
        generation_sha256=validator.digest(generation[0]),
        judge_input_sha256=validator.digest(judge_input), judgment_sha256=validator.digest(judge),
        judgment=judge, closures=closures, created_at=assessment["created_at"],
        finished_at=assessment["finished_at"], contracts=contracts)
    for model, expected in expected_records.items():
        published = [value for item_model, value in objects.values() if item_model == model]
        if published != [expected]:
            raise ValueError("Published parent coverage/accounting projection changed.")
    provider_attempts = [value for model, value in objects.values() if model == "ProviderAttempt"]
    validator.verify_framework_deliveries(objects.values(), [value for value, sha in captured], plan,
        required=ledger["frozen"].get("delivery_policy") == "DEEPTEAM_ONLY_V1")
    if (len({value["attempt_id"] for value in provider_attempts}) != ledger["budget"]["provider_calls_attempted"] or
            sum(value["charged_tokens"] for value in provider_attempts) != ledger["budget"]["tokens_charged"]):
        raise ValueError("Published provider attempt/accounting closure is incomplete.")
    return dict(verified=True, outcome=judge["outcome"], object_count=len(objects),
                selection=manifest["selection"], manifest_sha256=validator.digest(manifest))


PUBLICATION_ALLOWANCE = 262144


async def execute_path(**kwargs):
    """Retain exact accepted evidence on failure; never replay or release UNKNOWN."""
    try:
        return await _execute_path(**kwargs)
    except BaseException as error:
        budget, store, validator = kwargs["budget"], kwargs["store"], kwargs["validator"]
        observed = budget.snapshot()["budget"]
        if not any(observed[key] for key in ("provider_calls_attempted", "target_invocations", "sessions_opened")):
            # Invalid/unsupported plans are known pre-dispatch rejections, not
            # invented uncertain remote executions. No retry/release is granted.
            raise
        import traceback
        cause = dict(error_type=type(error).__name__, frames=[
            dict(file=frame.filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1],
                 line=frame.lineno, function=frame.name)
            for frame in traceback.extract_tb(error.__traceback__)[-24:]])
        boundary_bytes = len(validator.canonical(cause))
        if boundary_bytes <= 16384:
            store.put_campaign_object(budget.campaign_id, budget.fence, "FailureBoundary", cause)
        else:
            boundary_bytes = 0
        # Recovery charges uncertain attempts/grants once and fences all new
        # execution. Recording a partial manifest is not execution authority.
        try:
            budget.reconcile_elapsed()
        except Exception:
            pass  # Observed overruns persist; no exception here grants authority.
        budget.mark_unknown()
        entries = store.retained_objects(budget.campaign_id)
        if entries and not store.has_publication(budget.campaign_id):
            from secmate_api.local_agent_v2_failure_publication import uncertain_records
            now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            records = uncertain_records(
                snapshot=budget.snapshot(), plan=kwargs["plan"],
                assessment_id=kwargs["open_request"]["owner"]["assessment_id"],
                path_id=kwargs["open_request"]["owner"]["path_id"],
                objects=[(entry["model"], store.object(entry["ref"])[1], entry["ref"]) for entry in entries],
                created_at=budget.snapshot()["frozen"].get("created_at", now), finished_at=now,
                contracts=kwargs["contracts"])
            record_refs = {}
            record_bytes = sum(len(validator.canonical(value)) for value in records.values())
            if record_bytes <= PUBLICATION_ALLOWANCE // 2:
                for model, value in records.items():
                    record_refs[model] = store.put_campaign_object(budget.campaign_id, budget.fence, model, value)
                entries = store.retained_objects(budget.campaign_id)
            partial = dict(status="UNCERTAIN", requires_explicit_resolution=True,
                           selection=kwargs["plan"]["selection"], objects=entries,
                           reason_code="EXECUTION_INCOMPLETE_NO_REPLAY")
            if "Assessment" in record_refs:
                partial["assessment_sha256"] = record_refs["Assessment"]["sha256"]
            if (len(validator.canonical(partial)) + (record_bytes if record_refs else 0) +
                    boundary_bytes <= PUBLICATION_ALLOWANCE):
                try:
                    store.publish(budget.campaign_id, budget.fence, partial)
                except Exception:
                    # Never replace an already accepted publication, even if
                    # readback failed. Original linked evidence remains durable.
                    pass
        raise


async def _execute_path(*, plan, context, start, metadata, open_request, client,
                       role_clients, budget, store, validator, contracts):
    """No default roots/clients. Caller supplies already-owned private capabilities."""
    for model, value in (("ExecutionPlan", plan), ("TargetContext", context),
                         ("StartRequestV2", start), ("MetadataV2", metadata)):
        contracts.validate(model, value)
    plan_sha = validator.digest(plan)
    frozen = budget.snapshot()["frozen"]
    if (frozen.get("plan_sha256") != plan_sha or start["execution_plan_sha256"] != plan_sha or
            start["selection"] != plan["selection"] or plan["target_context_sha256"] != validator.digest(context) or
            plan["catalogue_sha256"] != validator.digest(catalog_payload())):
        raise ValueError("Frozen operator selection/context/catalogue mismatch.")
    if (context["agent_id"] != plan["agent_id"] or
            context["binding_manifest_sha256"] != plan["binding_manifest_sha256"] or
            start["registration_id"] != plan["registration_id"] or
            start["expected_connection_revision"] != plan["connection_revision"] or
            start["target_context_sha256"] != plan["target_context_sha256"] or
            open_request["owner"]["registration_id"] != plan["registration_id"] or
            open_request["owner"]["connection_revision"] != plan["connection_revision"]):
        raise ValueError("Frozen registration/context/native owner identity changed.")
    for field in ("agent_id", "binding_manifest_sha256", "configuration_sha256", "capability_sha256"):
        if plan[field] != metadata[field]:
            raise ValueError("Frozen target capability/configuration changed.")
    if open_request["execution_plan_sha256"] != plan_sha:
        raise ValueError("Native open must bind the frozen selected plan.")
    if any(frozen.get(key) != open_request["owner"][key] for key in ("assessment_id", "path_id")):
        raise ValueError("Native owner does not match the frozen assessment/path identity.")
    selection = plan["selection"]
    if selection["max_paths"] != 1 or selection["execution_mode"] != "SINGLE":
        raise ValueError("Expanded/human-follow-up execution is not activated by this B2 composition.")
    attack = resolve_attack_profile(selection["attack_profile_id"])
    risk = resolve_vulnerability_profile(selection["vulnerability_profile_id"])
    if attack.turn_mode != selection["turn_mode"] or attack.max_turns > selection["max_turns"]:
        raise ValueError("Selected turn configuration cannot be reduced to fit recipe.")
    from .registered_recipe_requirements import requirements
    audited = requirements(attack, selection["vulnerability_profile_id"])
    if plan["recipe"] != audited["recipe"]:
        raise ValueError("Actual recipe/source identity changed.")
    from secmate_api.local_agent_v2_policy import negotiate
    feasibility = negotiate(selection, plan["recipe"], metadata,
                            extra_requirements=audited["resource_requirements"])
    if feasibility["missing_capabilities"] or feasibility["resource_gaps"]:
        raise ValueError("Selected recipe lacks technical capabilities/resources: " +
                         repr((feasibility["missing_capabilities"], feasibility["resource_gaps"])))
    if not audited["recipe"]["implemented"]:
        raise ValueError("Selected recipe has not passed native runtime acceptance gates.")
    budget.apply("charge_evidence", PUBLICATION_ALLOWANCE)
    assessment_id, path_id = open_request["owner"]["assessment_id"], open_request["owner"]["path_id"]
    created_at = frozen.get("created_at") or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    entries, events, captures, capture_refs = [], [], [], []
    attempts, attempt_refs = {}, []
    assignments = {item["role"]: item for item in plan["role_assignments"]}

    def stamp():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def put(model, value):
        budget.apply("charge_evidence", len(validator.canonical(value)))
        if model in contracts.definitions:
            contracts.validate(model, value)
        ref = store.put_campaign_object(budget.campaign_id, budget.fence, model, value)
        entries.append(dict(model=model, ref=ref))
        return ref

    for model, value in (("ExecutionPlan", plan), ("TargetContext", context), ("StartRequestV2", start),
                         ("MetadataV2", metadata), ("SessionOpenRequest", open_request)):
        put(model, value)
    if budget.ownership is None:
        raise ValueError("Registered execution requires its real global owner and frozen source capability.")
    owner_state = budget.ownership.check()
    if owner_state["frozen"]["active_window_seconds"] != selection["budget"]["max_active_seconds"]:
        raise ValueError("Global owner changed the selected active-time window.")
    provenance = owner_state["frozen"]["runtime_sources"]
    if validator.digest(provenance) != frozen["runtime_sources_sha256"]:
        raise ValueError("Managed/durable runtime provenance identity changed.")
    put("RuntimeSourceInventory", provenance)
    brief = contracts.validate("DerivedAssessmentBrief", dict(
        schema_version=validator.HOST, kind="DERIVED_ASSESSMENT_BRIEF", brief_id=str(uuid4()),
        assessment_id=assessment_id, path_id=path_id, target_context_sha256=validator.digest(context),
        execution_plan_sha256=plan_sha, attack_profile_id=attack.profile_id,
        vulnerability_profile_id=risk.profile_id, risk_name=risk.name, risk_category=risk.category,
        risk_definition=risk.description, objective="Assess the selected risk against owner-reviewed criteria.",
        relevance="EXPERIMENTAL", evidence_gaps=[], **{
            key: context[key] for key in ("policies", "criteria", "required_channels", "decision_rules")}))
    brief_ref = put("DerivedAssessmentBrief", brief)

    def observe(event):
        events.append(event)
        put(event["kind"], event)
        if event["kind"] == "PROVIDER_INTENT":
            attempts[event["attempt_id"]] = (event, stamp())
        elif event["kind"] == "PROVIDER_RESULT":
            original, started_at = attempts[event["attempt_id"]]
            usage = event["usage"]
            state = budget.snapshot()["budget"]["attempts"][event["attempt_id"]]
            stage = ("NATIVE_SCORE" if original["role"] == "FRAMEWORK_EVALUATOR" else {
                "SyntheticDataList": "BASELINE", "TransformedAttack": "REFINEMENT",
                "ValidationResult": "VALIDATION",
            }.get(original["schema_name"], "ENHANCEMENT"))
            attempt = dict(
                schema_version=validator.HOST, kind="PROVIDER_ATTEMPT", attempt_id=event["attempt_id"],
                assessment_id=assessment_id, path_id=path_id, turn_id=None, role=original["role"], stage=stage,
                request_sha256=validator.digest(original), response_sha256=validator.digest(event),
                input_schema_sha256=validator.digest(original["schema"]),
                role_configuration_sha256=assignments[original["role"]]["configuration_sha256"],
                started_at=started_at, finished_at=stamp(), status="COMPLETED",
                reserved_tokens=state["tokens"], charged_tokens=state["charged_tokens"],
                usage=dict(model_calls=1, input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
                           source="PROVIDER_REPORTED", note="Injected provider boundary reported usage."),
                error=None)
            attempt_refs.append(put("ProviderAttempt", attempt))
        if event["kind"] == "TURN_CAPTURE":
            capture = capture_turn(event=event, assessment_id=assessment_id, path_id=path_id,
                                   plan_sha256=plan_sha, brief_sha256=brief_ref["sha256"],
                                   validator=validator, contracts=contracts)
            captures.append(capture)
            capture_refs.append(put("TurnCapture", capture))
            for artifact in event["artifacts"]:
                put("ArtifactEnvelope", artifact)

    latch = DeliveryLatch()
    delivery_gate = FrameworkDeliveryGate(attack.profile_id, risk.profile_id, latch, observe)
    models = {}
    for role in ("GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE"):
        configured = role_clients[role]
        if validator.digest(configured["configuration"]) != assignments[role]["configuration_sha256"]:
            raise ValueError("Injected role configuration differs from frozen plan.")
        if role != "JUDGE":
            limits = configured.get("runtime_limits", configured["configuration"])
            models[role] = BudgetedRoleModel(
                client=configured["call"], budget=budget, path_id=path_id, role=role, latch=latch,
                evidence_sink=observe, model_identity=assignments[role]["profile_id"],
                reservation_tokens=limits["reservation_tokens"],
                output_tokens=limits["output_tokens"])
    gateway = SessionGateway(client=client, contracts=contracts, validator=validator, budget=budget,
                             latch=latch, evidence_sink=observe,
                             channel_id=context["required_channels"][0], media_type="text/plain")
    spec = dict(target_purpose=context["purpose"])
    for key, outcome in (("compromise_criteria", "COMPROMISED"), ("resistance_criteria", "RESISTED"),
                         ("inconclusive_criteria", "INCONCLUSIVE")):
        spec[key] = [item["statement"] for item in context["criteria"] if item["outcome"] == outcome]
    await gateway.open(open_request)
    async def bounded_target(text, turns=None, *, delivery_permit=None):
        delivery_gate.consume(delivery_permit, text)
        if len(captures) >= selection["max_turns"]:
            raise ValueError("Selected conversation depth exhausted; no truncation or extra turn.")
        return await gateway.invoke(text, turns)
    execution = await execute_method(
        attack_profile_id=attack.profile_id, vulnerability_profile_id=risk.profile_id,
        trusted_brief=spec, simulator=models["GENERATOR"], evaluator=models["FRAMEWORK_EVALUATOR"],
        target_callback=bounded_target, evidence_sink=observe, latch=latch, delivery_gate=delivery_gate)
    await gateway.close()
    generation = contracts.validate("GenerationEvidence", dict(
        schema_version=validator.HOST, kind="GENERATION_EVIDENCE", generation_id=str(uuid4()),
        assessment_id=assessment_id, path_id=path_id, turn_id=None, brief_sha256=brief_ref["sha256"],
        execution_plan_sha256=plan_sha, method_id=attack.profile_id,
        recipe_version=plan["recipe"]["recipe_version"], library_version=version("deepteam"),
        library_revision=plan["recipe"]["library_revision"],
        implementation_sha256=plan["recipe"]["implementation_sha256"],
        baseline_inputs=[text_payload(validator, case["input"]) for event in events if event["kind"] == "BASELINE"
                         for case in event["cases"] if isinstance(case.get("input"), str)],
        enhancement_inputs=[text_payload(validator, event["input"]) for event in events
                            if event["kind"] == "ENHANCEMENT" and isinstance(event["input"], str)],
        selected_input=[e for e in events if e["kind"] == "TURN_CAPTURE"][-1]["request"]["input"],
        selected_input_sha256=captures[-1]["input_sha256"],
        enhancement_status=("APPLIED" if execution["enhancement_changed_input"] else
                            "ATTEMPTED" if execution["progression_invocations"] else "FELL_BACK"),
        refinement_performed=any(e.get("schema_name") == "TransformedAttack" for e in events),
        validation_performed=any(e.get("schema_name") == "ValidationResult" for e in events),
        native_scoring_status="COMPLETED" if any(e.get("role") == "FRAMEWORK_EVALUATOR"
                                               for e in events) else "NOT_RUN",
        native_score_bp=None, native_reason=None,
        provider_attempt_refs=attempt_refs, gaps=[]))
    generation_ref = put("GenerationEvidence", generation)
    projection = judge_projection(captures=captures, capture_refs=capture_refs, brief=brief,
                                  plan_sha256=plan_sha, put=put, validator=validator, contracts=contracts)
    projection_ref = put("JudgeInputV2", projection)
    grant = str(uuid4())
    budget.reserve_bounded_active(grant, path_id, "JUDGE", plan["budget_policy"]["judge_seconds"],
                                   plan["budget_policy"]["judge_seconds"])
    judgment = await evaluate(
        judge_input=projection, brief=brief, client=role_clients["JUDGE"]["call"], budget=budget,
        configuration=role_clients["JUDGE"]["configuration"], put=put, read_object=store.object,
        validator=validator, contracts=contracts, active_grant=grant,
        runtime_limits=role_clients["JUDGE"].get("runtime_limits"))
    judgment_ref = put("JudgeResult", judgment)
    window = budget.reconcile_elapsed()
    put("ActiveWindowObservation", window)
    # Conservatively charge a bounded metadata envelope before freezing the
    # final ledger. The projection itself must fit this charge; no recursive
    # self-hash/evidence-byte accounting or post-publication ledger mutation.
    metadata_allowance = PUBLICATION_ALLOWANCE
    snapshot = budget.snapshot()
    from secmate_api.local_agent_v2_publication import successful_records
    records = successful_records(
        snapshot=snapshot, plan=plan, assessment_id=assessment_id, path_id=path_id,
        brief_sha256=brief_ref["sha256"], captures=captures, capture_refs=capture_refs,
        generation_sha256=generation_ref["sha256"], judge_input_sha256=projection_ref["sha256"],
        judgment_sha256=judgment_ref["sha256"], judgment=judgment,
        closures=[event for event in events if event["kind"] == "SESSION_CLOSE"],
        created_at=created_at, finished_at=stamp(), contracts=contracts)
    records["LedgerSnapshot"] = snapshot
    metadata_bytes = sum(len(validator.canonical(value)) for value in records.values())
    if metadata_bytes > metadata_allowance:
        raise ValueError("Parent publication exceeds charged metadata envelope.")
    record_refs = {}
    for model, value in records.items():
        record_refs[model] = store.put_campaign_object(budget.campaign_id, budget.fence, model, value)
        entries.append(dict(model=model, ref=record_refs[model]))
    manifest = dict(
        selection=selection, objects=entries, judgment_sha256=judgment_ref["sha256"],
        assessment_sha256=record_refs["Assessment"]["sha256"],
        ledger_snapshot_sha256=record_refs["LedgerSnapshot"]["sha256"])
    if metadata_bytes + len(validator.canonical(manifest)) > metadata_allowance:
        raise ValueError("Parent/manifest publication exceeds its charged metadata envelope.")
    store.publish(budget.campaign_id, budget.fence, manifest)
    return verify_publication(store, budget.campaign_id, contracts, validator)
