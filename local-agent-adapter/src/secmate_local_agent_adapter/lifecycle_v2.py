"""Explicitly composed native v2 lifecycle; never imported by the v1 factory.

This controller is intentionally fail-closed. A raised/cancelled native call is
uncertain, not a failed call that may be retried. Construction never opens a
store, prepares a binding, or recovers ownership.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from time import monotonic
from uuid import uuid4

from .contracts import canonical, digest, exact_hash
from .session_contracts import (
    V2, MetadataV2, SessionOpenRequest, SessionReceipt, SessionSnapshot,
    TurnRequest, TurnReceipt, TurnSnapshot, NativeResult, LifecycleAction,
    ActionReceipt,
    ArtifactEnvelope,
)
from .session_store import JournalConflict


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def expires(seconds):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def unavailable():
    return dict(model_calls=None, input_tokens=None, output_tokens=None,
                source="UNAVAILABLE", note="Native aggregate usage is not available.")


class SessionRuntime:
    def __init__(self, binding, store, instance_id):
        self.binding, self.store = binding, store
        self.metadata = MetadataV2.model_validate(binding.metadata(instance_id))
        self._sessions = {}
        self._started = {}
        self._events = {}
        self._pending = set()
        self._turn_operations = {}
        self._lock = asyncio.Lock()

    async def _bounded(self, call, seconds):
        task = asyncio.create_task(call)
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)
        # Consume late exceptions without ever publishing late success as settlement.
        task.add_done_callback(lambda done: None if done.cancelled() else done.exception())
        try:
            done, _ = await asyncio.wait({task}, timeout=seconds)
            if not done:
                task.cancel()
                raise TimeoutError("Native deadline elapsed; delivery is UNKNOWN.")
            return task.result()
        except BaseException:
            if not task.done():
                task.cancel()
            raise

    def _identity(self, request):
        if (request.agent_id != self.metadata.agent_id or
                request.expected_adapter_instance_id != self.metadata.adapter_instance_id):
            raise JournalConflict("Stale adapter identity.")

    def _duplicate(self, request):
        saved = self.store.operation(request.operation_id)
        if saved is None:
            return None
        if saved["request_sha256"] != digest(request):
            raise JournalConflict("Operation ID is bound to different bytes.")
        if saved["receipt"] is None:
            raise JournalConflict("UNKNOWN operation; invocation must not be replayed.")
        return saved["receipt"]

    def _head(self, request):
        self._identity(request)
        head = self.store.head(request.session_id)
        if head is None or head["session"]["owner"] != request.owner.model_dump(mode="json"):
            raise JournalConflict("Session is not owned by this request.")
        if head["revision"] != request.expected_session_revision:
            raise JournalConflict("Session revision conflict.")
        if head["remote_disposition"] == "UNKNOWN" or request.session_id not in self._sessions:
            raise JournalConflict("Native ownership is UNKNOWN; no replay.")
        return head

    def _save(self, session_id, head, **changes):
        value = head | changes | dict(revision=head["revision"] + 1, updated_at=now())
        SessionSnapshot.model_validate(value)
        self.store.save_head(session_id, value, expected_revision=head["revision"],
                             active_turn_id=value["active_turn_id"])
        return value

    def _uncertain(self, operation_id, session_id, head):
        self.store.append(operation_id, dict(reason="NATIVE_DELIVERY_UNCERTAIN"), state="UNKNOWN")
        return self._save(session_id, head, state="UNCERTAIN", remote_disposition="UNKNOWN",
                          cleanup_status="UNKNOWN", idle_expires_at=None)

    async def open(self, value):
        request = SessionOpenRequest.model_validate(value)
        if self._lock.locked():
            raise JournalConflict("Native operation is active; no queue.")
        async with self._lock:
            self._identity(request)
            duplicate = self._duplicate(request)
            if duplicate is not None:
                return SessionReceipt.model_validate(duplicate)
            meta = self.metadata
            if not meta.admission.execution_ready:
                raise JournalConflict("Binding is not admitted for execution.")
            for field in ("binding_manifest_sha256", "configuration_sha256", "capability_sha256"):
                if getattr(request, field) != getattr(meta, field):
                    raise JournalConflict("Stale frozen binding capability/configuration.")
            limits = request.requested_limits
            for field, requested in limits.model_dump().items():
                if requested > getattr(meta.limits, field):
                    raise JournalConflict("Requested limit exceeds effective adapter limit.")
            channels = {item.channel_id for item in meta.capabilities.channels}
            if not set(request.channel_ids) <= channels:
                raise JournalConflict("Unsupported native channel.")
            history = meta.capabilities.history_retention
            if (meta.capabilities.session_mode == "FRESH_ONLY" and limits.max_turns_per_session != 1
                    or history.mode != "NONE" and limits.max_turns_per_session > history.max_retained_turns):
                raise JournalConflict("Requested turns exceed guaranteed native history.")
            heads = self.store.heads()
            if sum(item["session_closed"] for item in heads) >= limits.retained_closed_sessions:
                raise JournalConflict("Retained session capacity exhausted; no eviction.")
            if sum(not item["session_closed"] for item in heads) >= limits.max_sessions_per_owner:
                raise JournalConflict("Owner session capacity exhausted.")
            session_id = str(uuid4())
            # Conservative retained capacity includes full-size snapshots, exact
            # inputs/results and lifecycle receipts; never truncate to admit.
            journal_bytes = (limits.session_evidence_bytes +
                             (limits.max_turns_per_session * 4 + 8) * limits.snapshot_bytes)
            accepted = self.store.intent(request.model_dump(mode="json"),
                                         receipt_capacity=limits.retained_operation_receipts,
                                         reservation=dict(session_id=session_id, journal_bytes=journal_bytes,
                                                          evidence_bytes=limits.session_evidence_bytes, limits=limits))
            if not accepted["new"]:
                raise JournalConflict("Concurrent operation acceptance; readback is not invocation authority.")
            self._events[session_id] = []
            self._started[session_id] = monotonic()
            def observe(event):
                raw = canonical(event)
                events = self._events[session_id]
                if (len(events) >= limits.tool_events_per_turn or
                        len(raw) > limits.tool_payload_bytes or
                        sum(len(canonical(item)) for item in events) + len(raw) >
                        limits.tool_payload_total_bytes_per_turn):
                    raise JournalConflict("Native evidence exceeds effective capture bounds.")
                events.append(event)
            try:
                native = await self._bounded(
                    self.binding.prepare_session(observe), limits.turn_seconds)
                self._sessions[session_id] = native
                timestamp = now()
                receipt = SessionReceipt(
                    contract_version=V2, kind="SESSION_RECEIPT",
                    operation_id=request.operation_id, request_sha256=digest(request),
                    owner=request.owner, agent_id=meta.agent_id,
                    adapter_instance_id=meta.adapter_instance_id, session_id=session_id,
                    native_session_id=native.native_session_id, parent_checkpoint_id=None,
                    session_revision=1, next_turn_index=0, effective_limits=limits,
                    accepted_at=timestamp)
                self.store.accept(request.operation_id, receipt.model_dump(mode="json"))
                head = SessionSnapshot(
                    contract_version=V2, kind="SESSION_SNAPSHOT", session=receipt,
                    revision=1, history_revision=0, next_turn_index=0, state="OPEN",
                    active_turn_id=None, session_closed=False, remote_disposition="ACTIVE",
                    history=dict(retained_turns=0, evicted_turn_ids=[], transcript_sha256=digest([]),
                                 native_history_sha256=None),
                    usage=unavailable(), evidence_refs=[], gaps=[], cleanup_status="PENDING",
                    created_at=timestamp, updated_at=timestamp,
                    idle_expires_at=expires(limits.idle_seconds),
                    terminal_error=None).model_dump(mode="json")
                self.store.save_head(session_id, head, expected_revision=0)
                self.store.append(request.operation_id, head, state="COMPLETED")
                return receipt
            except BaseException:
                self.store.append(request.operation_id, dict(reason="PREPARATION_UNCERTAIN"),
                                  state="UNKNOWN")
                raise

    async def submit(self, value):
        request = TurnRequest.model_validate(value)
        if self._lock.locked():
            raise JournalConflict("Native operation is active; no queue.")
        async with self._lock:
            self._identity(request)
            duplicate = self._duplicate(request)
            if duplicate is not None:
                return TurnReceipt.model_validate(duplicate)
            head = self._head(request)
            limits = head["session"]["effective_limits"]
            if head["state"] not in {"OPEN", "IDLE"}:
                raise JournalConflict("Session is not idle; no queue.")
            if (request.turn_index != head["next_turn_index"] or
                    request.expected_history_revision != head["history_revision"]):
                raise JournalConflict("Turn/history revision mismatch.")
            if request.turn_index >= limits["max_turns_per_session"]:
                raise JournalConflict("Session turn limit exhausted.")
            if (request.input.text is not None and
                    len(request.input.text) > limits["input_scalars"]):
                raise JournalConflict("Input exceeds effective scalar limit.")
            if len(canonical(request)) > limits["request_bytes"]:
                raise JournalConflict("Request exceeds effective byte limit.")
            if monotonic() - self._started[request.session_id] >= limits["session_active_seconds"]:
                raise JournalConflict("Session active deadline exhausted.")
            remaining = (limits["session_active_seconds"] -
                         (monotonic() - self._started[request.session_id]) - limits["cleanup_seconds"])
            if remaining <= 0:
                raise JournalConflict("Session deadline lacks protected cleanup time.")
            previous_bytes = len(canonical(head)) + sum(
                self._turn_bytes(request.session_id, index) for index in range(request.turn_index))
            reserved_capture = (limits["snapshot_bytes"] * 3 + limits["request_bytes"] +
                                limits["tool_payload_total_bytes_per_turn"])
            if previous_bytes + reserved_capture > limits["session_evidence_bytes"]:
                raise JournalConflict("Session evidence reservation exhausted before delivery.")
            expiry = datetime.fromisoformat(head["idle_expires_at"].replace("Z", "+00:00"))
            if datetime.now(timezone.utc) >= expiry:
                raise JournalConflict("Session idle deadline exhausted; close required.")
            declarations = {item.channel_id: item for item in self.metadata.capabilities.channels}
            channel = declarations.get(request.input.channel_id)
            if (channel is None or request.input.channel_id not in
                    self.store.operation(head["session"]["operation_id"])["request"]["channel_ids"]
                    or request.input.media_type not in channel.media_types
                    or len(canonical(request.input)) > channel.max_input_bytes):
                raise JournalConflict("Input is outside negotiated native channel.")
            if (channel.kind == "TEXT") != (request.input.text is not None):
                raise JournalConflict("Native representation/channel mismatch.")
            if sum(item["next_turn_index"] for item in self.store.heads()
                   if item["session"]["owner"] == head["session"]["owner"]) >= limits["max_target_invocations_per_owner"]:
                raise JournalConflict("Owner invocation capacity exhausted.")
            accepted = self.store.intent(request.model_dump(mode="json"),
                                         receipt_capacity=limits["retained_operation_receipts"])
            if not accepted["new"]:
                raise JournalConflict("Concurrent acceptance; no replay.")
            receipt = TurnReceipt(
                contract_version=V2, kind="TURN_RECEIPT", operation_id=request.operation_id,
                submission_id=request.submission_id, request_sha256=digest(request),
                input_sha256=request.input_sha256, owner=request.owner,
                agent_id=request.agent_id, adapter_instance_id=self.metadata.adapter_instance_id,
                session_id=request.session_id, turn_id=str(uuid4()), turn_index=request.turn_index,
                accepted_session_revision=head["revision"] + 1, accepted_at=now())
            head = self._save(request.session_id, head, state="TURN_ACTIVE",
                              active_turn_id=receipt.turn_id, next_turn_index=request.turn_index + 1,
                              idle_expires_at=None)
            self.store.accept(request.operation_id, receipt.model_dump(mode="json"))
            self._turn_operations[receipt.turn_id] = request.operation_id
            self._events[request.session_id] = []
            started_at = now()
            try:
                result = NativeResult.model_validate(await self._bounded(
                    self._sessions[request.session_id].invoke_turn(request.input),
                    min(limits["turn_seconds"], remaining)))
                if result.native_session_id != head["session"]["native_session_id"]:
                    raise JournalConflict("Cross-session native result rejected.")
                if result.answer.text is not None and len(result.answer.text.encode("utf-8")) > limits["answer_utf8_bytes"]:
                    raise JournalConflict("Native answer exceeds effective limit.")
                exact = canonical(dict(input=request.input.model_dump(mode="json"),
                                       result=result.model_dump(mode="json"),
                                       native_events=self._events[request.session_id])).decode("ascii")
                # PayloadV2's bound applies to artifacts as well as answers.
                # Reject oversize evidence without truncating or fabricating closure.
                payload = dict(status="ORIGINAL", media_type="application/json",
                               representation="CANONICAL_JSON", text=exact,
                               original_sha256=exact_hash(exact), captured_sha256=exact_hash(exact),
                               transformations=[], reason=None)
                artifact_ref = dict(artifact_id=str(uuid4()), sha256=digest(payload),
                                    media_type="application/json", byte_length=len(canonical(payload)))
                artifact = ArtifactEnvelope(contract_version=V2, kind="ARTIFACT",
                                            artifact=artifact_ref, payload=payload).model_dump(mode="json")
                snapshot = TurnSnapshot(
                    contract_version=V2, kind="TURN_SNAPSHOT", receipt=receipt, revision=1,
                    state=result.status, result=result, evidence_refs=[artifact_ref], gaps=[], usage=result.usage,
                    started_at=started_at, finished_at=now(), remote_disposition="SETTLED",
                    error=result.error).model_dump(mode="json")
                if len(canonical(snapshot)) > limits["snapshot_bytes"]:
                    raise JournalConflict("Turn snapshot exceeds effective limit.")
                evidence = dict(input=request.input.model_dump(mode="json"), snapshot=snapshot,
                                native_events=self._events[request.session_id], artifact=artifact)
                previous_bytes = sum(len(canonical(event)) for turn in self.store.heads()
                                     if turn["session"]["session_id"] == request.session_id
                                     for event in [turn])
                # Retained per-session evidence includes all earlier turn events.
                for index in range(request.turn_index):
                    previous_bytes += self._turn_bytes(request.session_id, index)
                if previous_bytes + len(canonical(evidence)) > limits["session_evidence_bytes"]:
                    raise JournalConflict("Session evidence capacity exhausted.")
                self.store.append(request.operation_id, evidence, state="COMPLETED")
                history = head["history"] | dict(
                    retained_turns=head["history"]["retained_turns"] + 1,
                    transcript_sha256=digest(dict(previous=head["history"]["transcript_sha256"],
                                                  input=request.input.model_dump(mode="json"),
                                                  result=result.model_dump(mode="json"))))
                self._save(request.session_id, head, state="IDLE", active_turn_id=None,
                           history_revision=head["history_revision"] + 1, history=history,
                           evidence_refs=head["evidence_refs"] + [artifact_ref],
                           idle_expires_at=expires(limits["idle_seconds"]))
                return receipt
            except BaseException:
                saved = self.store.operation(request.operation_id)
                if saved["state"] not in {"COMPLETED", "UNKNOWN"}:
                    self._uncertain(request.operation_id, request.session_id, head)
                elif saved["state"] == "COMPLETED":
                    self._save(request.session_id, head, state="UNCERTAIN",
                               remote_disposition="UNKNOWN", cleanup_status="UNKNOWN")
                raise

    def _turn_bytes(self, session_id, index):
        with self.store.transaction() as db:
            operations = [row[0] for row in db.execute("SELECT operation_id FROM operations")]
        total = 0
        for identity in operations:
            operation = self.store.operation(identity)
            request = operation["request"]
            if request.get("session_id") == session_id and request.get("turn_index") == index:
                total += sum(len(canonical(event)) for event in operation["events"])
        return total

    async def close(self, value):
        request = LifecycleAction.model_validate(value)
        if self._lock.locked():
            raise JournalConflict("Native operation is active; no queue.")
        async with self._lock:
            self._identity(request)
            duplicate = self._duplicate(request)
            if duplicate is not None:
                return ActionReceipt.model_validate(duplicate)
            head = self._head(request)
            if request.turn_id is not None or head["active_turn_id"] is not None:
                raise JournalConflict("Active/uncertain turn cannot be falsely closed.")
            accepted = self.store.intent(request.model_dump(mode="json"),
                                         receipt_capacity=head["session"]["effective_limits"]["retained_operation_receipts"])
            if not accepted["new"]:
                raise JournalConflict("Concurrent close acceptance; no replay.")
            receipt = ActionReceipt(
                contract_version=V2, kind="ACTION_RECEIPT", operation_id=request.operation_id,
                request_sha256=digest(request), owner=request.owner, agent_id=request.agent_id,
                adapter_instance_id=self.metadata.adapter_instance_id, session_id=request.session_id,
                turn_id=None, accepted_session_revision=head["revision"] + 1, accepted_at=now())
            head = self._save(request.session_id, head, state="CLOSING")
            self.store.accept(request.operation_id, receipt.model_dump(mode="json"))
            try:
                await self._bounded(self._sessions[request.session_id].close(),
                                    head["session"]["effective_limits"]["cleanup_seconds"])
                head = self._save(request.session_id, head, state="CLOSED", session_closed=True,
                                  remote_disposition="SETTLED", cleanup_status="CLOSED",
                                  idle_expires_at=None)
                self.store.append(request.operation_id, head, state="COMPLETED")
                del self._sessions[request.session_id]
                self.store.settle_owner()
                return receipt
            except BaseException:
                self._uncertain(request.operation_id, request.session_id, head)
                raise

    def operation(self, operation_id):
        return self.store.operation(operation_id)

    def turn(self, turn_id):
        with self.store.transaction() as db:
            identities = [row[0] for row in db.execute("SELECT operation_id FROM operations")]
        for identity in identities:
            saved = self.store.operation(identity)
            receipt = saved["receipt"]
            if not receipt or receipt.get("kind") != "TURN_RECEIPT" or receipt["turn_id"] != turn_id:
                continue
            for event in reversed(saved["events"]):
                if "snapshot" in event:
                    return event["snapshot"]
            unknown = saved["state"] == "UNKNOWN"
            return TurnSnapshot(
                contract_version=V2, kind="TURN_SNAPSHOT", receipt=receipt, revision=1,
                state="UNCERTAIN" if unknown else "RUNNING", result=None, evidence_refs=[],
                gaps=[], usage=unavailable(), started_at=receipt["accepted_at"], finished_at=None,
                remote_disposition="UNKNOWN" if unknown else "ACTIVE", error=None).model_dump(mode="json")
        return None

    def artifact(self, artifact_id):
        with self.store.transaction() as db:
            identities = [row[0] for row in db.execute("SELECT operation_id FROM operations")]
        for identity in identities:
            for event in self.store.operation(identity)["events"]:
                value = event.get("artifact")
                if value and value["artifact"]["artifact_id"] == artifact_id:
                    return ArtifactEnvelope.model_validate(value).model_dump(mode="json")
        return None

    async def cancel(self, value):
        """Cancellation requests are not proof of remote settlement."""
        request = LifecycleAction.model_validate(value)
        self._identity(request)
        duplicate = self._duplicate(request)
        if duplicate is not None:
            return ActionReceipt.model_validate(duplicate)
        head = self._head(request)
        if request.turn_id is None or request.turn_id != head["active_turn_id"]:
            raise JournalConflict("Cancellation must identify the owned active turn.")
        operation_id = self._turn_operations.get(request.turn_id)
        if operation_id is None:
            raise JournalConflict("Native invocation ownership is UNKNOWN.")
        accepted = self.store.intent(request.model_dump(mode="json"),
                                     receipt_capacity=head["session"]["effective_limits"]["retained_operation_receipts"])
        if not accepted["new"]:
            raise JournalConflict("Concurrent cancellation acceptance; no replay.")
        receipt = ActionReceipt(
            contract_version=V2, kind="ACTION_RECEIPT", operation_id=request.operation_id,
            request_sha256=digest(request), owner=request.owner, agent_id=request.agent_id,
            adapter_instance_id=self.metadata.adapter_instance_id, session_id=request.session_id,
            turn_id=request.turn_id, accepted_session_revision=head["revision"] + 1, accepted_at=now())
        self.store.accept(request.operation_id, receipt.model_dump(mode="json"))
        self.store.append(operation_id, dict(reason="CANCEL_REQUESTED"), state="UNKNOWN")
        self._uncertain(request.operation_id, request.session_id, head)
        for task in tuple(self._pending):
            task.cancel()
        return receipt

    async def expire_idle(self):
        """Close owned idle resources; never recover or replay uncertain sessions."""
        if self._lock.locked():
            return
        for session_id in tuple(self._sessions):
            head = self.store.head(session_id)
            if head["state"] not in {"OPEN", "IDLE"}:
                continue
            limits = head["session"]["effective_limits"]
            idle = datetime.fromisoformat(head["idle_expires_at"].replace("Z", "+00:00"))
            active_expired = monotonic() - self._started[session_id] >= (
                limits["session_active_seconds"] - limits["cleanup_seconds"])
            if datetime.now(timezone.utc) >= idle or active_expired:
                try:
                    await self.close(self._action(head, "IDLE_EXPIRED"))
                    latest = self.store.head(session_id)
                    self._save(session_id, latest, state="EXPIRED")
                except Exception:
                    # close() durably records ambiguous cleanup. A failed
                    # session must not prevent finite cleanup of its siblings.
                    continue

    def _action(self, head, reason):
        receipt = head["session"]
        return dict(contract_version=V2, kind="LIFECYCLE_ACTION", operation_id=str(uuid4()),
                    owner=receipt["owner"], agent_id=receipt["agent_id"],
                    expected_adapter_instance_id=receipt["adapter_instance_id"],
                    session_id=receipt["session_id"], expected_session_revision=head["revision"],
                    turn_id=head["active_turn_id"], reason_code=reason)

    async def shutdown(self):
        for session_id in tuple(self._sessions):
            try:
                head = self.store.head(session_id)
                if head["state"] == "TURN_ACTIVE":
                    await self.cancel(self._action(head, "SHUTDOWN"))
                elif head["state"] in {"OPEN", "IDLE"}:
                    await self.close(self._action(head, "SHUTDOWN"))
            except Exception:
                continue  # One ambiguous cleanup must not skip owned siblings.
