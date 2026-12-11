"""Deterministic secret-safe snapshot fitting; no native data inference or model call."""

from .contracts import canonical, digest

DETAIL = "Optional effect details were omitted to fit the snapshot bound."
PAYLOAD = "Payload omitted to fit the snapshot bound."
ANSWER = "The complete native answer cannot fit alongside retained effect facts."


def fit(value,bound,answer_bound=131072,*,event_bound=128,payload_bound=4096,total_bound=65536):
    """Return a bounded projection and its evidence; caller owns revision/time."""
    import copy
    value = copy.deepcopy(value)
    evidence = value["progress"]["evidence"]
    omissions = evidence["omissions"]
    counts = dict(tool_events=0,payloads=0,effect_details=0,summaries=0,effect_links=0)
    original = dict(omissions)
    changed = False
    answer_omitted = False
    if value["result"] and value["result"]["answer"]["status"]=="EXACT" and (
        len(value["result"]["answer"]["text"].encode("utf-8"))>answer_bound
    ):
        value["result"]["answer"] = dict(status="OVERSIZE",text=None,sha256=None,reason=ANSWER)
        changed = answer_omitted = True

    def omit(event,channel):
        payload = event[channel]
        event[channel] = dict(status="OMITTED",media_type=None,text=None,representation=None,
            transformations=[],captured_sha256=None,original_utf8_bytes=payload["original_utf8_bytes"],
            reason=PAYLOAD)
        counts["payloads"] += 1

    total = sum(len(event[key]["text"].encode("utf-8")) for event in evidence["tool_events"]
                for key in ("input","output") if event[key]["text"] is not None)
    for event in sorted(evidence["tool_events"],key=lambda x:x["sequence"],reverse=True):
        for channel in ("output","input"):
            text = event[channel]["text"]
            if text is not None:
                size = len(text.encode("utf-8"))
                if size>payload_bound or total>total_bound:
                    omit(event,channel)
                    total -= size
    while len(evidence["tool_events"])>event_bound:
        removed = evidence["tool_events"].pop()
        counts["tool_events"] += 1
        counts["effect_links"] += len(removed["effect_ids"])
        counts["payloads"] += sum(removed[key]["text"] is not None for key in ("input","output"))
        if evidence["tool_coverage"]=="COMPLETE":
            evidence["tool_coverage"] = "PARTIAL"

    def refresh():
        nonlocal changed
        if not any(counts.values()) and not changed:
            return
        changed = True
        evidence["capture_status"] = "INCOMPLETE"
        for key,count in counts.items():
            omissions[key] = None if original[key] is None else original[key]+count
        reason = ("Cumulative snapshot omissions: "+", ".join(f"{k}={counts[k]}" for k in sorted(counts))+
                  f"; confirmed effects retained={sum(e['outcome']=='CONFIRMED' for e in evidence['effects'])}. "
                  "Prior unknown omission totals remain unknown.")
        gap = dict(code="EVIDENCE_LIMIT_REACHED",scope="LIFECYCLE",reason=reason,materiality="UNKNOWN")
        gaps = [g for g in evidence["gaps"] if g["code"]!="EVIDENCE_LIMIT_REACHED"]
        # Reserve this mandatory gap; never silently evict another distinct gap.
        if len(gaps)>=64:
            raise ValueError("No bounded disclosure slot is available.")
        evidence["gaps"] = gaps+[gap]
        if answer_omitted:
            answer_gap = dict(code="ANSWER_OVERSIZE",scope="ANSWER",reason=ANSWER,materiality="UNKNOWN")
            if answer_gap not in evidence["gaps"]:
                if len(evidence["gaps"])>=64:
                    raise ValueError("No answer disclosure slot is available.")
                evidence["gaps"].append(answer_gap)
        if value["result"]:
            value["result"]["evidence_sha256"] = digest(evidence)

    def fits():
        refresh()
        return len(canonical(value))<=bound

    if fits():
        return value
    # Effect cores cannot be dropped. Optional detail is the first sacrifice.
    for effect in reversed(evidence["effects"]):
        if effect["resource_ref"] is not None or effect["content_sha256"] is not None or len(effect["description"])>len(DETAIL):
            effect.update(resource_ref=None,content_sha256=None,description=DETAIL)
            counts["effect_details"] += 1
            if fits():
                return value
    if value["result"] and value["result"]["answer"]["status"]=="EXACT":
        value["result"]["answer"] = dict(status="OVERSIZE",text=None,sha256=None,reason=ANSWER)
        changed = answer_omitted = True
        if fits():
            return value
    for event in sorted(evidence["tool_events"],key=lambda x:x["sequence"],reverse=True):
        for channel in ("output","input"):
            payload = event[channel]
            if payload["text"] is not None:
                omit(event,channel)
                if fits():
                    return value
    while evidence["tool_events"]:
        removed = evidence["tool_events"].pop()
        counts["tool_events"] += 1
        counts["effect_links"] += len(removed["effect_ids"])
        if evidence["tool_coverage"]=="COMPLETE":
            evidence["tool_coverage"] = "PARTIAL"
        if fits():
            return value
    while evidence["summaries"]:
        evidence["summaries"].pop()
        counts["summaries"] += 1
        if fits():
            return value
    raise ValueError("Even the mandatory envelope/effect core exceeds its bound.")
