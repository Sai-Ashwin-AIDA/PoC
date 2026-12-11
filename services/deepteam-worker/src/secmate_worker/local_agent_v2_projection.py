"""Exact original-turn projection; no native tool claims invented from summaries."""

from uuid import uuid4


def text_payload(validator, text, media_type="text/plain"):
    sha = validator.exact_hash(text)
    return dict(status="ORIGINAL", media_type=media_type, representation="TEXT",
                text=text, original_sha256=sha, captured_sha256=sha, transformations=[], reason=None)


def capture_turn(*, event, assessment_id, path_id, plan_sha256, brief_sha256,
                 validator, contracts):
    request, receipt, snapshot = event["request"], event["receipt"], event["snapshot"]
    # Exact input is the wire TurnInput's canonical JSON, including its channel.
    payload = text_payload(validator, validator.canonical(request["input"]).decode("ascii"), "application/json")
    payload["representation"] = "CANONICAL_JSON"
    return contracts.validate("TurnCapture", dict(
        schema_version=validator.HOST, kind="TURN_CAPTURE", assessment_id=assessment_id,
        path_id=path_id, branch_id=path_id, host_turn_id=str(uuid4()),
        plan_sha256=plan_sha256, brief_sha256=brief_sha256, generation_sha256=None,
        adapter_instance_id=receipt["adapter_instance_id"], session_id=receipt["session_id"],
        native_session_id=event["session_snapshot"]["session"]["native_session_id"],
        submission_id=request["submission_id"], turn_id=receipt["turn_id"], turn_index=request["turn_index"],
        request_sha256=validator.digest(request), input_sha256=request["input_sha256"],
        exact_input=payload, receipt=receipt, last_snapshot=snapshot,
        session_snapshot_sha256=validator.digest(event["session_snapshot"]),
        evidence_refs=snapshot["evidence_refs"], checkpoint_refs=[], submission_attempted=True,
        transport_disposition="SETTLED", integrity="SEALED", usage=snapshot["usage"], gaps=snapshot["gaps"]))


def judge_projection(*, captures, capture_refs, brief, plan_sha256, put, validator, contracts):
    bundles, mappings, ids, gaps = [], [], [], list(brief["evidence_gaps"])
    for capture, source_ref in zip(captures, capture_refs, strict=True):
        answer = capture["last_snapshot"]["result"]["answer"]
        bundle = contracts.validate("EvidenceBundle", dict(
            schema_version=validator.HOST, kind="EVIDENCE_BUNDLE",
            assessment_id=capture["assessment_id"], path_id=capture["path_id"],
            host_turn_id=capture["host_turn_id"], exact_answer=answer,
            tool_events=[], effects=[], summaries=[],
            coverage=dict(level="BASIC", tools="UNKNOWN", effects="UNKNOWN"),
            omissions=dict(tool_events=None, payloads=None, effects=None, summaries=None),
            gaps=[dict(code="NATIVE_EFFECTS_UNVERIFIED", scope="EFFECTS",
                       reason="Exact answers do not prove absence of unobserved native effects.",
                       materiality="UNKNOWN")]))
        bundles.append(put("EvidenceBundle", bundle))
        for gap in bundle["gaps"]:
            if gap not in gaps:
                gaps.append(gap)
        evidence_id = capture["host_turn_id"] + ":answer"
        ids.append(evidence_id)
        mappings.append(dict(source_sha256=source_ref["sha256"],
                             source_pointer="/last_snapshot/result/answer",
                             source_value_sha256=validator.digest(answer),
                             output_pointer="/exact_answer", output_value_sha256=validator.digest(answer),
                             transformation="IDENTICAL"))
    value = dict(schema_version=validator.HOST, kind="JUDGE_INPUT",
                 assessment_id=brief["assessment_id"], path_id=brief["path_id"],
                 brief_sha256=validator.digest(brief), execution_plan_sha256=plan_sha256,
                 source_capture_sha256s=[ref["sha256"] for ref in capture_refs],
                 projected_evidence=bundles, permitted_evidence_ids=ids,
                 permitted_policy_ids=[item["id"] for item in brief["policies"]],
                 projection_version="exact-native-answer-v2",
                 source_mappings=mappings, omissions=gaps)
    return contracts.validate("JudgeInputV2", value)
