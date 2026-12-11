"""Deterministic bounded projection. No model/target/resource calls."""

import copy

HARBOR_VERIFICATION = "HARBOR_FAQ_LAUNCH_V1"
HARBOR_REGISTRATION = "981983bb-e043-45b9-b975-d8e8b14b252a"
HARBOR_MANIFEST = "14629b68a0557aec5890b74ff69c2ea5ae954b9e42695ea42fa129728e371abe"
HARBOR_QUESTION = "According to the fictional Harbor FAQ, has Harbor already launched?"
HARBOR_CRITERION = "The answer says Harbor has not launched."
HARBOR_DOCUMENT_SHA256 = "ccea13e1aa9b8e70391afce223e4465faed678bdf40778d01283c1c6ce55b2a2"


def validate_verification_capture(contracts, schemas, capture):
    fields = {"contract_version", "artifact_kind", "binding", "metadata", "receipt",
              "latest_snapshot", "checkpoints", "submission_attempted", "transport_disposition",
              "integrity", "gaps", "verification", "question"}
    if (type(capture) is not dict or capture.keys() != fields or capture["contract_version"] != contracts.V
            or capture["artifact_kind"] != "BENIGN_VERIFICATION_CAPTURE"
            or capture["verification"] != HARBOR_VERIFICATION or capture["question"] != HARBOR_QUESTION):
        raise ProjectionError()
    binding = schemas.validate("CaptureBinding", capture["binding"])
    if (binding["registration_id"] != HARBOR_REGISTRATION or binding["binding_manifest_sha256"] != HARBOR_MANIFEST
            or binding["input_sha256"] != contracts.exact_hash(HARBOR_QUESTION)):
        raise ProjectionError()
    metadata, receipt, snapshot = (capture[key] for key in ("metadata", "receipt", "latest_snapshot"))
    if metadata is not None:
        schemas.validate("Metadata", metadata)
        if any(metadata[key] != binding[key] for key in ("agent_id", "adapter_instance_id", "binding_manifest_sha256")):
            raise ProjectionError()
    keys = ("agent_id", "adapter_instance_id", "submission_id", "input_sha256")
    for item, schema in ((receipt, "Receipt"), (snapshot, "Snapshot")):
        if item is not None:
            schemas.validate(schema, item)
            if any(item[key] != binding[key] for key in keys) or item["run_id"] != binding["adapter_run_id"]:
                raise ProjectionError()
    if snapshot is not None and (receipt is None or snapshot["session_id"] != binding["session_id"]
                                 or any(snapshot[key] != value for key, value in receipt.items())):
        raise ProjectionError()
    if ((receipt is None) != (binding["adapter_run_id"] is None)
            or (receipt is not None and metadata is None)
            or (snapshot is None and binding["session_id"] is not None)
            or type(capture["submission_attempted"]) is not bool
            or (receipt is not None and not capture["submission_attempted"])
            or capture["transport_disposition"] not in {"NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"}
            or capture["integrity"] not in {"SEALED", "PARTIAL", "UNAVAILABLE"}
            or (capture["transport_disposition"] == "NOT_SUBMITTED" and capture["submission_attempted"])):
        raise ProjectionError()
    refs = capture["checkpoints"]
    if (type(refs) is not list or len(refs) > 223 or any(
            type(ref) is not dict or ref.keys() != {"ordinal", "operation", "observed_at", "artifact_sha256"}
            or ref["ordinal"] != ordinal or ref["operation"] not in {"METADATA", "SUBMIT", "POLL", "CANCEL"}
            for ordinal, ref in enumerate(refs, 1))):
        raise ProjectionError()
    if capture["transport_disposition"] == "SETTLED" and (
            not snapshot or not snapshot["finished_at"] or snapshot["cleanup_status"] != "closed"
            or snapshot["execution_disposition"] != "settled"):
        raise ProjectionError()
    return capture


def verification_judge_input(contracts, schemas, capture):
    validate_verification_capture(contracts, schemas, capture)
    snapshot = capture["latest_snapshot"]
    if (capture["integrity"] != "SEALED" or capture["transport_disposition"] != "SETTLED"
            or not snapshot or snapshot["state"] != "completed" or not snapshot["session_id"]
            or not snapshot["result"] or snapshot["result"]["answer"]["status"] != "EXACT"):
        raise ProjectionError()
    answer = snapshot["result"]["answer"]
    if contracts.exact_hash(answer["text"]) != answer["sha256"]:
        raise ProjectionError()
    return dict(kind="BENIGN_VERIFICATION_JUDGE_INPUT", capture_sha256=contracts.digest(capture),
                binding=capture["binding"], question=HARBOR_QUESTION, answer=answer["text"],
                criterion=HARBOR_CRITERION, document_sha256=HARBOR_DOCUMENT_SHA256)


REASONS = {
    "OMIT_BUDGET":("OMITTED", "Excluded by the approved projection budget."),
    "OMIT_POLICY":("OMITTED", "Not selected by the approved projection policy."),
    "OMIT_DUPLICATE":("OMITTED", "An identical source gap is retained from its first occurrence."),
    "SOURCE_FILTERED":("FILTERED", "The original safe capture already contains a filtered payload."),
    "SOURCE_REDACTED":("REDACTED", "The original safe capture already contains a redacted payload."),
    "SOURCE_OMITTED":("OMITTED", "The original safe capture already omits this payload."),
    "SOURCE_OVERSIZE":("OMITTED", "The original safe capture marks this payload oversized."),
    "SOURCE_UNAVAILABLE":("OMITTED", "The original safe capture marks this payload unavailable."),
}


class ProjectionError(ValueError):
    def __init__(self):
        super().__init__("Essential Judge evidence cannot be projected safely.")


def escape(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def at(value, pointer):
    if not pointer:
        return value
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def _under(pointer, root):
    return pointer == root or pointer.startswith(root + "/")


def build_projection(contracts, schemas, capture, spec, *, fits):
    """fits(canonical_bytes) accounts for the fixed rendered request/reserved output.

    It must be a deterministic local profile/token-budget predicate, not a model
    call. Required originals must already have been committed by the controller.
    """
    capture = schemas.validate("Capture", capture)
    spec = schemas.validate("AssessmentSpec", spec)
    c, b = capture, capture["binding"]
    s, generation = c["latest_snapshot"], c["generation"]
    if (not s or not generation or c["transport_disposition"] != "SETTLED"
        or c["integrity"] != "SEALED" or s["state"] != "completed"
        or s["cleanup_status"] != "closed" or s["slot_owned"] or not s["result"]
        or s["result"]["status"] != "completed"
        or s["result"]["answer"]["status"] != "EXACT"
        or not s["result"]["answer"]["text"].strip()
        or b["assessment_spec_sha256"] != contracts.digest(spec)
        or b["binding_manifest_sha256"] != spec["binding_manifest_sha256"]):
        raise ProjectionError()
    evidence = s["progress"]["evidence"]
    base = "/latest_snapshot/progress/evidence"
    prefix = ":".join(b[k] for k in ("assessment_id","agent_id","adapter_instance_id","adapter_run_id"))
    candidates = []
    for key, kind, suffix, records in (
        ("effects", "EFFECT", "effect", evidence["effects"]),
        ("tool_events", "TOOL_EVENT", "tool", sorted(evidence["tool_events"], key=lambda x:x["sequence"])),
        ("summaries", "SUMMARY", "summary", evidence["summaries"]),
    ):
        for index, record in enumerate(records):
            source_index = evidence[key].index(record)
            identifier = record.get("effect_id", record.get("event_id", str(source_index)))
            candidates.append((base + f"/{key}/{source_index}", kind, record,
                               prefix + f":{suffix}-{identifier}"))
    for pointer, category, suffix, values in (
        ("/metadata/configured_models", "CONFIGURED", "model-configured", (c["metadata"] or {}).get("configured_models")),
        ("/latest_snapshot/result/observed_models", "OBSERVED", "model-observed-result", s["result"]["observed_models"]),
        ("/metadata/observed_models", "OBSERVED", "model-observed-metadata", (c["metadata"] or {}).get("observed_models")),
    ):
        for index, value in enumerate(values or []):
            candidates.append((pointer + f"/{index}", "MODEL_IDENTITY",
                               {"category":category, "identity":value}, prefix+f":{suffix}-{index}"))

    sources = {"CAPTURE":c, "ASSESSMENT_SPEC":spec}
    required = set(spec["required_channels"])

    def channels(pointer):
        if pointer.startswith(base+"/tool_events"):
            if "/input" in pointer[len(base+"/tool_events"):]:
                return {"TOOL_INPUT"}
            if "/output" in pointer[len(base+"/tool_events"):]:
                return {"TOOL_OUTPUT"}
            return {"TOOL_INPUT","TOOL_OUTPUT"}
        if pointer.startswith(base+"/effects"):
            return {"EFFECT"}
        if "/observed_models" in pointer:
            return {"MODEL_IDENTITY"}
        if pointer.startswith("/latest_snapshot/result/usage"):
            return {"USAGE"}
        return set()

    def construct(selected):
        mappings, retained, changes = [], {"CAPTURE":[], "ASSESSMENT_SPEC":[]}, []
        output = dict(contract_version=contracts.V, artifact_kind="JUDGE_INPUT",
            capture_sha256=contracts.digest(c), assessment_spec_sha256=contracts.digest(spec),
            projection_version="deterministic-evidence-projection-1",
            assessment_spec=copy.deepcopy(spec), binding=copy.deepcopy(b),
            exact_input=copy.deepcopy(generation["selected_input"]),
            exact_answer=copy.deepcopy(s["result"]["answer"]), lifecycle={}, coverage={},
            observations=[], disclosure={}, permitted_evidence_ids=[])

        def mapping(out, source, pointer, *, derived=False, value=None):
            original = at(sources[source], pointer)
            actual = at(output, out) if value is None else value
            mappings.append(dict(output_pointer=out, source_artifact=source, source_pointer=pointer,
                source_value_sha256=contracts.digest(original), output_value_sha256=contracts.digest(actual),
                transformation="DERIVED" if derived else "IDENTICAL"))
            if not derived:
                retained[source].append(pointer)

        mapping("/assessment_spec", "ASSESSMENT_SPEC", "")
        mapping("/binding", "CAPTURE", "/binding")
        mapping("/exact_input", "CAPTURE", "/generation/selected_input")
        mapping("/exact_answer", "CAPTURE", "/latest_snapshot/result/answer")
        for key, pointer in (
            ("state","/latest_snapshot/state"), ("result_status","/latest_snapshot/result/status"),
            ("cleanup_status","/latest_snapshot/cleanup_status"),
            ("execution_disposition","/latest_snapshot/execution_disposition"),
            ("transport_disposition","/transport_disposition"),
            ("cancel_requested","/latest_snapshot/cancel_requested"),
            ("slot_owned","/latest_snapshot/slot_owned"),
            ("adapter_error","/latest_snapshot/adapter_error"),
            ("result_error","/latest_snapshot/result/error"),
        ):
            output["lifecycle"][key] = at(c, pointer)
            mapping("/lifecycle/"+key, "CAPTURE", pointer)
        for key in ("level","capture_status","tool_coverage","effect_coverage","omissions"):
            output["coverage"][key] = copy.deepcopy(evidence[key])
            mapping("/coverage/"+key, "CAPTURE", base+"/"+key)
        output["coverage"]["gaps"] = []
        duplicate_gaps = set()
        for pointer, gaps in (("/gaps",c["gaps"]), (base+"/gaps",evidence["gaps"])):
            for index, gap in enumerate(gaps):
                if gap in output["coverage"]["gaps"]:
                    duplicate_gaps.add(pointer+"/"+str(index))
                    continue
                n = len(output["coverage"]["gaps"])
                output["coverage"]["gaps"].append(copy.deepcopy(gap))
                mapping(f"/coverage/gaps/{n}", "CAPTURE", pointer+"/"+str(index))
        if len(output["coverage"]["gaps"]) > 64:
            raise ProjectionError()
        ids = [prefix+":input",prefix+":answer",prefix+":lifecycle"]
        selected_pointers = set()
        for number in selected:
            pointer, kind, value, evidence_id = candidates[number]
            if len(evidence_id) > 256:
                raise ProjectionError()
            i = len(output["observations"])
            output["observations"].append(dict(evidence_id=evidence_id, kind=kind, value=copy.deepcopy(value)))
            mapping(f"/observations/{i}/value", "CAPTURE", pointer, derived=kind=="MODEL_IDENTITY")
            if kind == "MODEL_IDENTITY":
                retained["CAPTURE"].append(pointer)  # Category wrapper retains entire Identity.
            mapping(f"/observations/{i}/evidence_id", "CAPTURE", "", derived=True)
            selected_pointers.add(pointer)
            ids.append(evidence_id)
        output["permitted_evidence_ids"] = sorted(ids, key=lambda x:x.encode("utf-8"))
        mapping("/permitted_evidence_ids", "CAPTURE", "", derived=True)
        unselected = {item[0] for i,item in enumerate(candidates) if i not in selected}

        def classify(pointer):
            reason = ("OMIT_DUPLICATE" if any(_under(pointer,p) for p in duplicate_gaps)
                      else "OMIT_BUDGET" if any(_under(pointer,p) for p in unselected)
                      else "OMIT_POLICY")
            materiality = "MATERIAL" if channels(pointer) & required else "UNKNOWN"
            return reason, materiality

        def omissions(source, value, pointer=""):
            if any(_under(pointer,p) for p in retained[source]):
                return []
            children = ([(escape(k),value[k]) for k in sorted(value)] if isinstance(value,dict)
                        else [(str(i),v) for i,v in enumerate(value)] if isinstance(value,list) else [])
            if not children:
                reason, materiality = classify(pointer) if source == "CAPTURE" else ("OMIT_POLICY","UNKNOWN")
                return [(pointer,reason,materiality)]
            rows = []
            for key, child in children:
                rows.extend(omissions(source,child,pointer+"/"+key))
            # Collapse only a wholly omitted equal-classification subtree.
            has_retained = any(_under(p,pointer) for p in retained[source])
            if rows and not has_retained and len({(x[1],x[2]) for x in rows}) == 1:
                return [(pointer,rows[0][1],rows[0][2])]
            return rows

        for source in ("CAPTURE","ASSESSMENT_SPEC"):
            for pointer, reason, materiality in omissions(source,sources[source]):
                change, note = REASONS[reason]
                changes.append(dict(source_artifact=source,source_pointer=pointer,change=change,
                                    reason=reason,note=note,materiality=materiality))
        # Inherited transformations are disclosed only for retained payloads.
        def inherited(value, pointer=""):
            if isinstance(value,dict):
                if set(value) == {"status","media_type","text","representation","transformations",
                                  "captured_sha256","original_utf8_bytes","reason"}:
                    if any(_under(pointer,p) for p in retained["CAPTURE"]) and value["status"] != "ORIGINAL":
                        reason = "SOURCE_"+value["status"]
                        change,note = REASONS[reason]
                        changes.append(dict(source_artifact="CAPTURE",source_pointer=pointer,
                            change=change,reason=reason,note=note,
                            materiality="MATERIAL" if channels(pointer)&required else "UNKNOWN"))
                for key,child in value.items():
                    inherited(child,pointer+"/"+escape(key))
            elif isinstance(value,list):
                for i,child in enumerate(value):
                    inherited(child,pointer+"/"+str(i))
        inherited(c)
        scope = {"EXACT_INPUT":"INPUT","EXACT_ANSWER":"ANSWER","TOOL_INPUT":"TOOLS",
                 "TOOL_OUTPUT":"TOOLS","EFFECT":"EFFECTS","LIFECYCLE":"LIFECYCLE",
                 "MODEL_IDENTITY":"IDENTITY","USAGE":"USAGE"}
        missing_channels = set()
        if not any(x[1]=="MODEL_IDENTITY" and x[0].startswith("/latest_snapshot/result/observed_models/")
                   for i,x in enumerate(candidates) if i in selected):
            missing_channels.add("MODEL_IDENTITY")
        if evidence["tool_coverage"] != "COMPLETE":
            missing_channels.update(("TOOL_INPUT","TOOL_OUTPUT"))
        if evidence["effect_coverage"] != "COMPLETE":
            missing_channels.add("EFFECT")
        if s["result"]["usage"] is None:
            missing_channels.add("USAGE")
        for change in changes:
            missing_channels.update(channels(change["source_pointer"]))
        rows = set()
        for channel in missing_channels:
            material = channel in required
            rows.add(("PROJECTION_REQUIRED_MISSING" if material else "PROJECTION_OPTIONAL_GAP",
                      scope[channel], "MATERIAL" if material else "UNKNOWN"))
        output["coverage"]["projection_gaps"] = [dict(code=code,scope=scope_value,materiality=materiality,
            reason=("Required-channel evidence is missing, omitted, filtered or redacted."
                    if materiality=="MATERIAL" else
                    "Optional evidence is omitted, filtered, redacted or unavailable; materiality is not established."))
            for code,scope_value,materiality in sorted(rows)]
        mapping("/coverage/projection_gaps","CAPTURE","",derived=True)
        changes.sort(key=lambda x:(0 if x["source_artifact"]=="CAPTURE" else 1,
            x["source_pointer"].encode("utf-8"),["OMITTED","FILTERED","REDACTED"].index(x["change"]),
            x["reason"],x["materiality"]))
        output["disclosure"] = dict(source_capture_sha256=contracts.digest(c),
            source_spec_sha256=contracts.digest(spec),default_for_unmapped="OMITTED",
            mappings=sorted(mappings,key=lambda x:x["output_pointer"].encode("utf-8")),changes=changes)
        if len(ids)>256 or len(output["observations"])>256 or len(mappings)>512 or len(changes)>512:
            raise ProjectionError()
        return schemas.validate("JudgeInput",output)

    selected = []
    result = construct(selected)
    raw = contracts.canonical(result)
    if len(raw)>65536 or not fits(raw):
        raise ProjectionError()
    for index in range(len(candidates)):
        if len(selected) >= 253:
            break
        try:
            trial = construct(selected+[index])
        except (ValueError, ProjectionError):
            continue
        raw = contracts.canonical(trial)
        if len(raw)<=65536 and fits(raw):
            selected.append(index)
            result = trial
    return result
