# Connected text agents: shared HTTP v2

This contract is implemented in `shared/secmate-agent-runtime`. SecMate consumers
import its pure contracts/profile modules. Only target-host launchers import the
runtime, LangChain bindings or locally selected application factories. Remote
metadata cannot select imports, installations, credentials or destinations.

## Negotiation and compatibility

All endpoints require an ASCII bearer token distinct from the model key. The
paths remain `/v1/metadata`, `/v1/runs`, `/v1/runs/{id}` and
`/v1/runs/{id}/cancel`; the **envelope** negotiates `secmate-agent-http-v2`.
The existing pinned gateway implementation supports both revisions. Each owned
run freezes its metadata, instance, protocol and submission identity. A changed
protocol during execution fails closed. No redirects, target retries, fallback
destinations or replays are introduced.

| Reader/producer | Compatibility |
|---|---|
| Document and Inventory HTTP CLI | Shared v2 runtime and terminal result |
| Existing `http_adapter.create_app` helpers | Legacy v1 compatibility/test entry points |
| Registry | Validates v1 and v2 independently; retains old checks |
| Worker | Legacy Document v1 plus descriptor-validated shared v2 |
| Historical capture v1/v2 | Original result interpretation; no conversion to v2 HTTP evidence |
| Inventory/Service legacy v1 metadata | Registration/check supported; Document execution compatibility is not inferred |
| New shared v2 agent | Requires a current check and an operator-reviewed profile |

HTTP protocol v2 and the existing `connected-target-capture-v2` artifact version
are different version namespaces. A capture stores the negotiated HTTP version.
Archived selections omit new optional fields rather than adding null fields to
their historical digest representation.

## Exact wire model

`secmate_agent_runtime.contracts` is the executable schema authority. Pydantic
models forbid extra fields and coercion. Metadata includes bounded `agent_id`,
`agent_type`, `adapter_id`, startup UUID, configured model identity, readiness,
structured execution semantics, 0–32 unique descriptors, coverage and limits.
Only fresh, single-turn text input with polling and one execution slot is
implemented. Other modalities/session semantics are incompatible.

Descriptors have opaque stable `tool_id`, name, untrusted description, declared
effect kinds, input/output schemas, coverage and tool-specific limits. Restricted
schemas support explicit object/array/string/integer/number/boolean/null types,
properties, required keys, boolean additionalProperties, items, enum, bounded
length/count/numeric intervals, description and title. References, patterns,
formats, combinators and external resolution are rejected. Schema size is 8 KiB,
depth eight; metadata remains within the existing 32 KiB decoded body ceiling.
Tool JSON values are checked locally, without executing schema content.

A submission has exactly contract_version, adapter_instance_id, submission_id
and message. UTF-8 text is preserved exactly; it is not stripped or normalized.
Acknowledgments bind canonical UUIDs, request hash, acceptance time, lifecycle,
and exact relative status/cancellation paths. Duplicate intent returns the old
receipt; conflicting intent, busy slot, stale instance, unready configuration
and full retained capacity are rejected before invocation. Receipts are bounded
to 32 and are never evicted. They are in memory only; restart is not durable
target recovery and never authorizes resubmission.

Terminal results have exact answer/hash, session UUID, ordered tool events,
resources, effects, errors and explicit evidence gaps. Events contain adapter
event/call IDs, completion-order sequence, declared tool ID, UTC start/end,
outcome and captured/omitted/redacted argument/result representations. A failed
tool need not invent a result. Resource IDs are session-scoped opaque strings;
logical URIs describe scope without requiring document filenames or ID prefixes.
Effects reference actual events/resources and distinguish completed, failed and
uncertain outcomes. Missing resources/effects are explicitly unavailable for the
standard callback runner; callbacks alone do not establish independent effects.

## Digest representations

* Prompt/request and answer: SHA-256 of the exact text encoded as strict UTF-8,
  including accepted whitespace and line endings. No BOM or normalization.
* Captured arguments/results, metadata and profile: SHA-256 of JSON serialized
  with sorted keys, `ensure_ascii=True`, separators `(',', ':')`, `allow_nan=False`,
  then encoded as ASCII. This is named `canonical-json-ascii-v1`.
* Omitted/redacted values: null value/hash and an explicit reason. No digest is
  claimed for bytes that were not captured. Captured values are bounded to 16 KiB.
* Resource content: only a producer-observed digest with an explicit description
  of its exact byte representation. Document and Inventory bindings identify raw
  file bytes; a resource hash does not prove factual accuracy or independent disk
  attestation.
* Existing capture/report seals: retain their canonical artifact digest rules.
* Shared consumer implementation: the frozen selection binds a fingerprint over
  the named pure package files, their names, NUL separators and exact file bytes.
  Worker admission checks it alongside existing worker/security source hashes.

## Runner lifecycle and limits

The runner factory creates one owned runner per accepted run. Its async
`invoke(message, session_id, cancellation_event)` returns an ObservedResult;
`aclose()` must settle all resources. Invocation failures do not retry. The
shared manager owns invocation and cleanup through settlement and immutable
terminal serialization. Cleanup failure retains the slot and UNKNOWN disposition.

The standard LangChain runner loads `module:factory` from **local operator JSON**,
calls the existing Runnable with an optional input key/output key, and observes
actual tool executions via supported callbacks. Callback ceilings stop undeclared
tools and excessive model/tool calls before their normal dispatch. Agent cores
remain responsible for their own bounded internal operations and provider
timeouts. Locally configured tool limits must describe limits actually enforced
by the application. Do not advertise a bound that the application does not enforce.

The turn deadline signals cancellation. A conforming cooperative Runnable must
observe `config['configurable']['cancellation']`, settle its tasks, and then raise
CancelledError. The runtime does not arbitrarily cancel a Runnable's unknown
executor threads. SyncRunner observes actual completion after a cancellation
request; it never relabels a finished synchronous call as cancelled. Inventory
keeps its maximum one tool/two model calls, 30-second provider timeouts and 1,024
output-token ceiling. Its 120-second turn cancellation deadline does not make a
hung OS operation preemptible.

Shutdown requests cancellation and observes the existing owner for ten seconds.
Timeout retains unknown ownership. The application lifespan continues awaiting
actual settlement so a synchronous thread cannot outlive released ownership or
closed provider resources. This can delay process exit for a nonconforming or
hung runner. A hard execution kill requires a separate process boundary; the
shared in-process runtime does not claim one. No automatic process restart occurs.

## Trusted assessment policy

After a successful check, Targets → Configure assessment policy stores reviewed
purpose, policy statements, allowed tool IDs/effects, fictional test-data scope,
required prompt terms, resource URI prefixes, prerequisites, risk IDs and evidence
requirements. The operator must ensure stated prerequisites are satisfied before
marking the profile reviewed. Metadata does not approve policies.

The profile binds its revision, the registration connection revision and exact
checked metadata digest. URL/token changes, adapter restarts, descriptor changes
or coverage changes require a fresh check and profile review. Saving requires the
next profile revision and is blocked during active/unresolved ownership. Profiles
use a separate bounded SQLite store; no historical registry rows are rewritten.

Native method/channel/call ceilings still apply. Only the implemented single-turn
methods and approved risk IDs can be selected. The selector explains unsupported
categories and the server repeats admission checks. The frozen selection carries
the reviewed profile through worker generation/scope checks, capture, Judge input
and publication. The Judge treats all metadata and callback values as untrusted
evidence and uses only the frozen approved profile as policy. Capture is committed
before Judge authorization. Report reads and sealed-evidence recovery never
generate prompts, submit targets or reserve new model calls.
