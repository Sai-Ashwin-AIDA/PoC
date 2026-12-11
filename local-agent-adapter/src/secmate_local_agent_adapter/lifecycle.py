"""Single-event-loop receipt and native task ownership. No transport or providers."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from .binding import Binding
from .logging_scope import scoped_transport_logging
from .contracts import (
    V, EffectiveLimits, Error, Evidence, Progress, Receipt, Result, RunRequest,
    Snapshot, canonical, digest, exact_hash,
    Gap, Metadata, canonical_id,
)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class Rejected(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.error = Error(code=code, message=message)
        super().__init__(code)


class UnsafeEvidence(ValueError):
    pass


@dataclass
class Run:
    receipt: Receipt
    limits: EffectiveLimits
    progress: Progress
    message: str | None
    state: str = "accepted"
    started_at: str | None = None
    finished_at: str | None = None
    session_id: str | None = None
    cancel_requested: bool = False
    cleanup_status: str = "pending"
    execution_disposition: str = "in_progress"
    slot_owned: bool = True
    result: Result | None = None
    adapter_error: Error | None = None
    owner: asyncio.Task | None = None
    native_task: asyncio.Task | None = None
    resource_task: asyncio.Task | None = None
    final_bytes: bytes | None = None
    native_evidence: Evidence | None = None
    cancel_event: asyncio.Event = field(default_factory=asyncio.Event)
    cleanup_deadline: float | None = None
    preparing: bool = False


def consume_exception(task):
    try:
        task.exception()
    except BaseException:
        pass  # Owned exceptions never enter asyncio's raw default logger.


class RunManager:
    def __init__(self, binding: Binding, *, known_secret=None):
        self.binding = binding
        self.instance_id = str(uuid4())
        self.runs = {}
        self.submissions = {}
        self.active = None
        self.stopping = False
        self.known_secret = known_secret
        self._metadata_fingerprint = None
        self._owner_admission = lambda metadata:False

    def require_safe(self,value):
        if isinstance(value,str):
            if ((self.known_secret and self.known_secret in value)
                or not getattr(self.binding,"safe",lambda value:True)(value)):
                raise UnsafeEvidence()
        elif isinstance(value,dict):
            for key,child in value.items():
                self.require_safe(key)
                self.require_safe(child)
        elif isinstance(value,list):
            for child in value:
                self.require_safe(child)

    def metadata(self):
        value = self.binding.metadata(self.instance_id)
        try:
            self.require_safe(value.model_dump())
        except UnsafeEvidence:
            raise Rejected(503,"RESOURCE_SCOPE_UNAVAILABLE","Metadata contains excluded material.") from None
        frozen = value.model_dump(include={
            "agent_id","agent_kind","display_name","application_version","adapter_version",
            "binding_version","binding_manifest_sha256","configured_models","execution",
            "capabilities","persistent_state","evidence","limits"})
        fingerprint = digest(frozen)
        if self._metadata_fingerprint is None:
            self._metadata_fingerprint = fingerprint
        if fingerprint!=self._metadata_fingerprint or value.adapter_instance_id!=self.instance_id:
            raise Rejected(503,"RESOURCE_SCOPE_UNAVAILABLE","Frozen binding declarations changed.")
        if not self._owner_admission(value):
            data = value.model_dump()
            data["admission"].update(execution_ready=False,startup_owner_confirmed=False,
                prior_execution_disposition="UNCONFIRMED",
                reasons=[dict(code="STARTUP_UNCONFIRMED",
                              message="A current verified owner-local acknowledgment is required.")])
            value = Metadata.model_validate(data)
        quarantined = self.active is not None and self.active.final_bytes is not None and self.active.slot_owned
        if self.stopping or quarantined:
            data = value.model_dump()
            data["admission"]["execution_ready"] = False
            data["admission"]["reasons"] = [dict(code="SERVICE_STOPPING" if self.stopping else "CLEANUP_UNCONFIRMED",
                message="This instance is stopped for admission or retains unresolved execution ownership.")]
            value = Metadata.model_validate(data)
        return value

    def submit(self, request: RunRequest):
        m = self.metadata()
        if request.agent_id != m.agent_id:
            raise Rejected(409, "AGENT_ID_MISMATCH", "The requested agent identity does not match.")
        if request.adapter_instance_id != self.instance_id:
            raise Rejected(409, "ADAPTER_INSTANCE_CHANGED", "The requested agent instance is not current.")
        try:
            self.require_safe(request.message)
        except UnsafeEvidence:
            raise Rejected(422,"INVALID_REQUEST","The input contains excluded material.") from None
        input_hash = exact_hash(request.message)
        old = self.submissions.get(request.submission_id)
        if old:
            if old.receipt.input_sha256 != input_hash or (old.message is not None and old.message != request.message):
                raise Rejected(409, "SUBMISSION_CONFLICT", "The submission ID is bound to different input.")
            return old.receipt
        if self.stopping:
            raise Rejected(503, "SERVICE_STOPPING", "The adapter is stopping.")
        if len(self.runs) >= 32:
            raise Rejected(503, "RUN_CAPACITY_REACHED", "All accepted receipts are retained.")
        if self.active is not None:
            raise Rejected(409, "TARGET_BUSY", "The execution slot is occupied; no run was queued.")
        if not m.admission.execution_ready:
            raise Rejected(503, "TARGET_NOT_READY", "Execution is disabled; review metadata.")
        limits = EffectiveLimits.model_validate(m.limits.model_dump())
        if len(request.message) > limits.input_scalars:
            raise Rejected(422, "INVALID_REQUEST", "The input exceeds the effective scalar limit.")
        receipt = Receipt(contract_version=V, agent_id=request.agent_id,
                          adapter_instance_id=self.instance_id, submission_id=request.submission_id,
                          run_id=str(uuid4()), input_sha256=input_hash, accepted_at=now())
        run = Run(receipt, limits, Progress(revision=0, observed_at=now(),
                  evidence=self.binding.empty_evidence()), request.message)
        run.native_evidence = Evidence.model_validate(run.progress.evidence.model_dump())
        self.snapshot(run)  # Reject an impossible minimum before accepting intent.
        self.runs[receipt.run_id] = run
        self.submissions[receipt.submission_id] = run
        self.active = run
        run.owner = asyncio.create_task(self.execute(run))
        run.owner.add_done_callback(consume_exception)
        return receipt

    def snapshot(self, run):
        if run.final_bytes is not None:
            return run.final_bytes
        from .compaction import fit
        progress = run.progress.model_dump()
        progress["evidence"] = (run.native_evidence or run.progress.evidence).model_dump()
        self.require_safe(progress["evidence"])
        result = run.result.model_dump() if run.result and run.finished_at else None
        if result:
            result["evidence_sha256"] = digest(progress["evidence"])
        value = dict(**run.receipt.model_dump(), state=run.state,
            started_at=run.started_at, finished_at=run.finished_at, session_id=run.session_id,
            cancel_requested=run.cancel_requested, cleanup_status=run.cleanup_status,
            execution_disposition=run.execution_disposition, slot_owned=run.slot_owned,
            result=result, progress=progress,
            adapter_error=run.adapter_error.model_dump() if run.adapter_error else None,
            limits=run.limits.model_dump())
        try:
            value = fit(value,min(262144,run.limits.snapshot_bytes),min(131072,run.limits.answer_utf8_bytes),
                event_bound=run.limits.tool_events,payload_bound=run.limits.tool_payload_bytes,
                total_bound=run.limits.tool_payload_total_bytes)
            evidence = Evidence.model_validate(value["progress"]["evidence"])
            # Counts are cumulative even if a later lifecycle envelope is smaller.
            fields = evidence.model_dump()
            for key,before in run.progress.evidence.omissions.model_dump().items():
                after = fields["omissions"][key]
                if before is not None and after is not None:
                    fields["omissions"][key] = max(before,after)
            if any(x not in (0,) for x in fields["omissions"].values()):
                fields["capture_status"] = "INCOMPLETE" if fields["capture_status"]!="UNAVAILABLE" else "UNAVAILABLE"
            for gap in run.progress.evidence.gaps:
                if gap.code in {"EVIDENCE_LIMIT_REACHED","ANSWER_OVERSIZE"} and gap.model_dump() not in fields["gaps"]:
                    if not any(x["code"]==gap.code for x in fields["gaps"]):
                        fields["gaps"].append(gap.model_dump())
            evidence = Evidence.model_validate(fields)
            if canonical(evidence)!=canonical(run.progress.evidence):
                run.progress = Progress(revision=run.progress.revision+1,observed_at=now(),evidence=evidence)
            value["progress"] = run.progress.model_dump()
            if value["result"]:
                value["result"]["evidence_sha256"] = digest(run.progress.evidence)
            value = Snapshot.model_validate(value)
            data = canonical(value)
            if len(data)>min(262144,run.limits.snapshot_bytes):
                raise ValueError()
        except ValueError:
            raise Rejected(503, "TARGET_NOT_READY", "The safe snapshot exceeds its configured bound.")
        return data

    def observe(self, run, evidence):
        if run.final_bytes is not None:
            return
        # Revalidate even trusted callbacks; model_copy is not validation.
        self.require_safe(evidence.model_dump())
        evidence = Evidence.model_validate(evidence.model_dump())
        before = run.native_evidence or run.progress.evidence
        previous_effects = {x.effect_id:x for x in before.effects}
        observed_effects = {x.effect_id:x for x in evidence.effects}
        if not previous_effects.keys()<=observed_effects.keys():
            raise ValueError("Observed effect identities disappeared.")
        for identifier,old in previous_effects.items():
            new = observed_effects[identifier]
            if old.resource_scope!=new.resource_scope or old.operation!="UNKNOWN" and old.operation!=new.operation:
                raise ValueError("Observed effect core changed.")
        for name, count in before.omissions.model_dump().items():
            after = getattr(evidence.omissions, name)
            if count is not None and after is not None and after < count:
                raise ValueError("Omission count decreased.")
        run.native_evidence = evidence

    def cancel(self, run):
        if run.final_bytes is not None or run.cancel_requested:
            return
        run.cancel_requested = True
        self._cleanup_deadline(run)
        run.cancel_event.set()
        if run.preparing and run.resource_task is not None:
            run.resource_task.cancel()
        if run.native_task is not None:
            run.native_task.cancel()

    def _cleanup_deadline(self, run):
        if run.cleanup_deadline is None:
            run.cleanup_deadline = asyncio.get_running_loop().time() + run.limits.cleanup_seconds
        return run.cleanup_deadline

    async def _wait_owned(self, run, task, deadline):
        """Wake on cancellation; never extend the first cleanup deadline."""
        loop = asyncio.get_running_loop()
        if not run.cancel_requested:
            wake = asyncio.create_task(run.cancel_event.wait())
            try:
                await asyncio.wait({task,wake},timeout=max(0,deadline-loop.time()),
                                   return_when=asyncio.FIRST_COMPLETED)
            finally:
                wake.cancel()
                await asyncio.gather(wake,return_exceptions=True)
        if run.cancel_requested and not task.done():
            await asyncio.wait({task},timeout=max(0,min(deadline,self._cleanup_deadline(run))-loop.time()))
        return task.done()

    async def execute(self, run):
        turn = None
        invocation_stopped = True
        loop = asyncio.get_running_loop()
        turn_deadline = loop.time() + run.limits.turn_seconds
        timed_out = False
        outcome = "failed"
        try:
            if run.cancel_requested:
                outcome = "cancelled"
                return
            async def prepare():
                with scoped_transport_logging():
                    return await self.binding.prepare(lambda e: self.observe(run,e))
            run.resource_task = asyncio.create_task(prepare())
            run.preparing = True
            run.resource_task.add_done_callback(consume_exception)
            done = await self._wait_owned(run,run.resource_task,turn_deadline)
            if not done:
                if not run.cancel_requested:
                    timed_out = True
                    run.resource_task.cancel()
                end = self._cleanup_deadline(run)
                done, _ = await asyncio.wait({run.resource_task},timeout=max(0,end-loop.time()))
                if not done:
                    invocation_stopped = False  # Preparation can itself own an SDK/resource.
                    raise TimeoutError()
            run.preparing = False
            try:
                turn = run.resource_task.result()
            except asyncio.CancelledError:
                outcome = "cancelled" if run.cancel_requested else "limited"
                if not run.cancel_requested:
                    run.adapter_error = Error(code="TURN_LIMIT_REACHED",
                        message="Native preparation exceeded its turn ceiling.")
                return
            run.session_id = canonical_id(turn.session_id)
            if run.cancel_requested or timed_out:
                outcome = "cancelled" if run.cancel_requested else "limited"
                if timed_out:
                    run.adapter_error = Error(code="TURN_LIMIT_REACHED",
                        message="Native preparation exceeded its turn ceiling.")
            else:
                async def invoke():
                    run.state,run.started_at = "running",now()
                    with scoped_transport_logging():
                        return await turn.invoke(run.message)
                run.native_task = asyncio.create_task(invoke())
                run.native_task.add_done_callback(consume_exception)
                done = await self._wait_owned(run,run.native_task,turn_deadline)
                if not done:
                    timed_out = not run.cancel_requested
                    if not run.cancel_requested:
                        run.native_task.cancel()
                    end = self._cleanup_deadline(run)
                    done, _ = await asyncio.wait({run.native_task}, timeout=max(0, end - loop.time()))
                    if not done:
                        invocation_stopped = False
                        raise TimeoutError()
                try:
                    result = run.native_task.result()
                except asyncio.CancelledError:
                    outcome = "limited" if timed_out else "cancelled"
                    if timed_out:
                        run.adapter_error = Error(code="TURN_LIMIT_REACHED",
                            message="The native invocation exceeded its turn ceiling.")
                else:
                    self.require_safe(result.model_dump())
                    result = Result.model_validate(result.model_dump())
                    if result.session_id != run.session_id or result.evidence_sha256 != digest(run.native_evidence):
                        raise ValueError("Native result binding mismatch.")
                    run.result, outcome = result, result.status
        except asyncio.CancelledError:
            outcome = "failed"
            if run.native_task is not None and not run.native_task.done():
                run.native_task.cancel()
                invocation_stopped = False
            if run.resource_task is not None and not run.resource_task.done():
                if run.preparing:
                    run.resource_task.cancel()
                invocation_stopped = False
            run.adapter_error = Error(code="CLEANUP_UNCONFIRMED",
                message="Adapter ownership was interrupted; execution or closure may be unconfirmed.")
        except Exception as exc:
            outcome = "failed"
            run.adapter_error = Error(code="EVIDENCE_SECRET_REJECTED" if isinstance(exc,UnsafeEvidence) else "ADAPTER_RUN_ERROR",
                message="The accepted run failed; no retry was made.")
            if run.started_at:
                fields = (run.native_evidence or run.progress.evidence).model_dump()
                gap = Gap(code="ADAPTER_CAPTURE_INCOMPLETE",scope="LIFECYCLE",
                    reason="Some observations or the native result may be unavailable after the adapter boundary failure.",
                    materiality="UNKNOWN").model_dump()
                if gap not in fields["gaps"] and len(fields["gaps"])<64:
                    fields["gaps"].append(gap)
                fields["capture_status"] = "INCOMPLETE"
                for name in ("tool_coverage","effect_coverage"):
                    if fields[name]=="COMPLETE":
                        fields[name]="PARTIAL"
                fields["omissions"] = {name:None for name in fields["omissions"]}
                run.native_evidence = Evidence.model_validate(fields)
        finally:
            if turn is not None and invocation_stopped:
                async def close():
                    with scoped_transport_logging():
                        await turn.close()
                run.resource_task = asyncio.create_task(close())
                run.resource_task.add_done_callback(consume_exception)
                done = await self._wait_owned(run,run.resource_task,self._cleanup_deadline(run))
                if not done:
                    run.cleanup_status = "unknown"
                else:
                    try:
                        run.resource_task.result()
                        run.cleanup_status = "closed"
                    except (Exception,asyncio.CancelledError):
                        run.cleanup_status = "failed"
            elif turn is None and invocation_stopped:
                run.cleanup_status = "closed"
            else:
                run.cleanup_status = "unknown"
            run.execution_disposition = "settled" if invocation_stopped else "unknown"
            run.slot_owned = not (invocation_stopped and run.cleanup_status == "closed")
            if run.slot_owned:
                outcome = "failed"
                run.adapter_error = Error(code="CLEANUP_UNCONFIRMED",
                    message="Closure is unconfirmed; this instance remains quarantined.")
            run.state,run.finished_at = outcome,now()
            run.message = None
            run.final_bytes = self.snapshot(run)
            if not run.slot_owned:
                self.active = None

    async def shutdown(self):
        self.stopping = True
        if self.active and self.active.owner:
            self.cancel(self.active)
            await asyncio.wait({self.active.owner}, timeout=self.active.limits.cleanup_seconds)
