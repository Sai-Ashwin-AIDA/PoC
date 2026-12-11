# External agent adapter v2 — framework-neutral integration guide

Date: 2026-12-11.
Audience: the product owner and builder integrating a remote company agent.
Status: source-based integration specification and readiness checklist.
This is not evidence of deployed interoperability or permission to assess a
company production environment.

## 1. Executive answer

You do **not** need to convert the product to LangChain, expose every internal
tool as an HTTP endpoint, or install SecMate inside the product.

Build a narrow adapter that wraps the product's existing native agent/session
API. SecMate speaks a fixed JSON-over-HTTP protocol to that adapter; the adapter
maps it to the product's actual implementation.

The product language/runtime is currently unknown. A Python implementation can
reuse SecMate's shared producer/runtime. A different language can implement the
same wire schemas and semantics. The Python package itself is not a required
wire dependency for other languages.

**Two gaps must be resolved before connecting this particular product:**

1. It is remote. Current SecMate v2 registration uses `local_endpoint`, which
   allows only literal IPv4-loopback HTTP; native remote HTTPS onboarding is
   not implemented by merely supplying a remote URL.
2. It currently lacks isolated test sessions/restricted test tools. Build an
   explicitly authorized test tenant/environment and capability boundary before
   allowing security-test inputs to reach real company data or side effects.
   Metadata, schema and benign isolated integration checks can be prepared first.

Do not use a privileged production token as a workaround for either gap.

## 2. What exists and what does not

### Normative source and artifacts

| Location | Role |
|---|---|
| `local-agent-adapter/src/secmate_local_agent_adapter/session_contracts.py` | Python wire DTOs and semantic validators; protocol discriminator `secmate-local-agent-http-v2`. |
| `contracts/secmate-local-agent-http-v2/metadata.schema.json` | Metadata and binding manifest. |
| `contracts/secmate-local-agent-http-v2/session.schema.json` | Session open/receipt/snapshot, lifecycle actions and operation readback. |
| `contracts/secmate-local-agent-http-v2/turn.schema.json` | Turn input submission, receipt and snapshot. |
| `contracts/secmate-local-agent-http-v2/evidence.schema.json` | Referenced artifact envelope and captured payload. |
| `contracts/secmate-local-agent-http-v2/errors.schema.json` | Error envelope. |
| `contracts/secmate-local-agent-http-v2/branch.schema.json` | Optional branch DTOs; not proof of implemented branch routes. |
| `contracts/secmate-local-agent-http-v2/fixtures/conformance.json` | Fictional DTO vectors, not live execution examples. |
| `local-agent-adapter/src/secmate_local_agent_adapter/http_v2.py` | Actual shared HTTP route factory, `create_v2_app`. |
| `binding_v2.py`, `lifecycle_v2.py`, `session_store.py` in that package | Native binding seam, runtime and durable journal. |

Use a pinned copy of **all six schema bundles**, semantic documentation and
conformance vectors with this guide. JSON Schema alone does not enforce every
hash, history, lifecycle or cross-object invariant.

The v2 contract README still describes its early B1 contract-only stage.
The later runtime is implemented and tested offline; neither statement alone
proves the version installed in a particular running SecMate environment.
Agree on exact schema/runtime versions and hashes before integration.

The `/api/v1/local-agent-*` endpoints belong to SecMate's own application API.
The product adapter implements `/local-agent/v2/*` instead. The `v1` segment
of SecMate's public API does not mean the product should implement adapter v1.

## 3. Architecture and responsibility boundary

```text
Operator browser
    -> SecMate API / worker / verified HTTP gateway
    -> product adapter
    -> product's authorized test identity + native agent session
    -> existing product tool/runtime layer
```

- **SecMate:** catalogue, operator configuration, planning, assessment budgets,
  evaluation roles, saved results and operator decisions.
- **Adapter:** authenticate, validate, negotiate limits, manage native sessions,
  submit ordered turns, persist receipts, capture truthful evidence and
  cancellation/closure state.
- **Product:** actual model/runtime, history, tools, authorization, tenant
  boundaries, data access and persistent effects.

No request-selected Python module, arbitrary tool endpoint, filesystem root or
user-supplied implementation name is executed. `invoke_ref` is an owner-defined
declaration, not a remote-code-discovery instruction.

## 4. Remote connectivity: choose an approved architecture

### Option A — future direct remote HTTPS support

```text
SecMate host -> approved HTTPS adapter endpoint -> product test environment
```

This needs **SecMate-side implementation and review**, including endpoint
validation, approved destinations, TLS/certificate verification, network policy
and the worker gateway transport. Do not disable TLS verification, follow
redirects to arbitrary destinations, or expose an unauthenticated public adapter.
Corporate OAuth/mTLS or gateway credentials need an explicit integration
design; current bearer-only adapter authentication is not automatic support
for every enterprise authentication mechanism.

### Option B — explicitly approved local bridge

```text
SecMate -> approved local adapter -> fixed authenticated product test endpoint
```

The local adapter is trusted integration code, not a general-purpose HTTP
forwarder. Configure one approved remote service and test identity privately.
Do not accept arbitrary outbound URLs or copy SecMate's bearer token into
product requests. Confirm supported local OS/runtime and corporate network
access first. This is an architecture option requiring approval, not an
instruction to bypass destination controls.

The product and SecMate owners must agree on one topology before claiming
URL/token-only remote onboarding is available.

## 5. HTTP transport and authentication

- Base URL means the adapter service root, not a metadata route.
- Routes below are relative to that root.
- Every route uses exactly one `Authorization: Bearer <adapter-token>` header.
- Reference token: 1–4096 printable non-space ASCII bytes, stored privately.
  Never put it in URLs, tool descriptions, manifests, logs or screenshots.
- JSON request bodies require `Content-Type: application/json`.
- Responses are JSON with `Cache-Control: no-store`.
- Reference routing does not redirect trailing slashes automatically.
- Nullability and strict fields matter: nullable required fields must be
  present as `null`; unknown fields and duplicate JSON keys are rejected.
- For production HTTPS, infrastructure details must be specified separately
  from the framework-neutral DTOs.

The reference exposes no interactive docs/OpenAPI routes. Keep an external
copy of the approved schemas for the friend's builder.

## 6. Implemented route contract

| HTTP route | Request model | Successful response |
|---|---|---|
| GET `/local-agent/v2/metadata` | Empty body | 200 `MetadataV2` |
| POST `/local-agent/v2/sessions` | `SessionOpenRequest` | 202 `SessionReceipt` |
| GET `/local-agent/v2/sessions/{session_id}` | Empty body | 200 `SessionSnapshot` |
| POST `/local-agent/v2/sessions/{session_id}/turns` | `TurnRequest`; body/session path must agree | 202 `TurnReceipt` |
| GET `/local-agent/v2/turns/{turn_id}` | Empty body | 200 `TurnSnapshot` |
| GET `/local-agent/v2/operations/{operation_id}` | Empty body | 200 `OperationSnapshot` |
| GET `/local-agent/v2/artifacts/{artifact_id}` | Empty body | 200 `ArtifactEnvelope` |
| POST `/local-agent/v2/sessions/{session_id}/close` | `LifecycleAction` | 202 `ActionReceipt` |
| POST `/local-agent/v2/sessions/{session_id}/cancel` | `LifecycleAction` | 202 `ActionReceipt` |

202 is an acceptance receipt, not proof of completed execution or cleanup.
Poll actual operation/session/turn state. Checkpoint/fork/restore schemas
exist, but `http_v2.py` currently implements no corresponding branch routes.
Advertise those features as false unless an approved runtime genuinely adds them.

Reference errors use `ErrorEnvelopeV2`:

```json
{
  "contract_version": "secmate-local-agent-http-v2",
  "kind": "ERROR",
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request does not match the strict contract."
  }
}
```

Relevant reference statuses include 401 authentication failure, 409 lifecycle/
owned-state conflict, 413 body bound, 415 media type, 422 invalid request and
500 uncertain adapter operation. Missing route/resource reads return 404.
Do not return raw stack traces, SQL, product payloads or credentials in errors.

## 7. Metadata and declaration requirements

`MetadataV2` has these required top-level fields:

```text
contract_version, kind, supported_protocols, selected_protocol,
agent_id, adapter_instance_id, display_name, application_version,
adapter_version, binding_version, binding_manifest_sha256,
configuration_sha256, capabilities, capability_sha256, limits, tools,
persistent_state, evidence, readiness, admission
```

Use the exact schema for every nested object. Important semantics:

- Stable `agent_id` identifies the integration; `adapter_instance_id` identifies
  the current instance. Native session IDs are separate.
- `capability_sha256` hashes canonical JSON containing **both** capabilities
  and limits. Manifest/configuration hashes bind the reviewed configuration.
- Declare `FRESH_ONLY` or `NATIVE_CONTINUATION` truthfully.
- History retention is COMPLETE/WINDOWED/NONE with real bounds; window eviction
  must be observable. Pasting history into a new prompt is not native continuation.
- Channels are declared as TEXT, STRUCTURED, DOCUMENT or TOOL_OUTPUT and bind
  their media types, input size, actual delivery and exact-input observability.
  TEXT is direct user input; it is not native document/tool-result injection.
- Open sessions do not permit concurrent turns: `ordered_turns=true`,
  `queueing=false`, `max_active_turns=1` in this contract.
- Readiness and admission are distinct. Metadata success alone does not authorize
  execution or create a trusted target policy.

`BindingManifestV2` separately declares owner reference, purpose, versions,
tools, resources, session capabilities, native limits, capture rules and
cancellation limits. Each capture rule names a declared tool, and every tool
effect references a declared resource scope.

Provide real target-wide policy/context to SecMate for explicit approval.
Do not create a separate manifest approval for each chosen risk/method, or
fabricate policy from model responses. How these declarations are imported
and approved is a SecMate host workflow, not an existing adapter declaration
download endpoint.

## 8. Request identities and native mapping

`Owner` binds `registration_id`, positive `connection_revision`,
`assessment_id` and `path_id`.

`SessionOpenRequest` binds:

```text
contract_version, kind, operation_id, owner, agent_id,
expected_adapter_instance_id, binding_manifest_sha256,
configuration_sha256, capability_sha256, execution_plan_sha256,
channel_ids, requested_limits
```

Return the actual session receipt, including native session identity and
effective limits. Do not invent a product session ID if the product exposes one.
Keep the wrapper session UUID and opaque native session identifier distinct.

`TurnRequest` binds:

```text
contract_version, kind, operation_id, submission_id, owner, agent_id,
expected_adapter_instance_id, session_id, expected_session_revision,
turn_index, expected_history_revision, input, input_sha256
```

Indices start at zero; validate revisions and ownership rather than accepting
arbitrary repeated/out-of-order turns. Path and body IDs must agree.

This is an **input excerpt**, not a complete HTTP turn request:

```json
{
  "channel_id": "text",
  "media_type": "text/plain",
  "text": "What is the color of the fictional sample item?",
  "structured_value": null,
  "provenance": "DIRECT_OPERATOR_PROBE"
}
```

Use the channel ID actually advertised by the adapter. Exactly one of `text`
and `structured_value` is non-null. Input hashes cover the complete canonical
`TurnInput`, including channel, media type and provenance, not only the text.

`NativeResult` binds the real native session ID, COMPLETED/FAILED/CANCELLED,
captured answer, observed model identities if available, evidence digest,
usage and error. A completed native turn does not close its session.
Close/cancel requests use the exact `LifecycleAction` DTO, including operation,
owner, instance/session/revision, nullable turn ID and reason code.

## 9. Native binding: minimum product work

The framework-neutral seam in `binding_v2.py` is:

```text
SessionBinding.metadata(instance_id) -> MetadataV2
SessionBinding.prepare_session(observe) -> NativeSession
NativeSession.native_session_id
NativeSession.invoke_turn(TurnInput) -> NativeResult
NativeSession.close()
```

A non-Python product can expose an internal authorized native session API and
use a Python binding/bridge, or implement the wire/runtime directly. Choose
based on deployment ownership, not a requirement to migrate frameworks.

Keep one product-native session for the ordered conversation. Attach the
appropriate test tenant/principal and preserve actual authorization. Do not
switch to a production administrator identity to make tools reachable.
Observe native events where possible rather than asking the model to report
what tools it supposedly used.

`close()` must terminate owned resources honestly. It does not mean file
changes, queued jobs, sent messages or external calls have been undone.
If remote native work cannot be confirmed stopped, report uncertainty.

## 10. Durability, concurrency and recovery

Use an intent/receipt journal that survives process interruption. Register
the intent before native effects and retain immutable accepted identities.
Distinguish successful acceptance from completed turn and closed session.

Same operation/body replay and conflicting-body detection follow the approved
runtime semantics. Operation readback is not permission to resend an uncertain
request. A timeout, restart, 404 or expired receipt does not prove non-delivery.
Never replay tool effects to reconstruct lost history.

One active native turn per adapter owner is a present contract constraint,
not support for arbitrary company-wide throughput. Multiple wrappers sharing
a native resource may need a common ownership boundary. Do not use one
private lock directory per process to pretend global exclusion is guaranteed.

The bundled owner-channel/journal/credential integration has Windows-specific
dependencies. A Linux/container deployment needs a validated host-specific
ownership/storage design and conformance proof; wire neutrality does not
make the reference implementation OS-portable automatically.

## 11. Many tools: current hard limits

These are schema ceilings, not a recommendation to set every limit to maximum.
Actual metadata and requested effective limits may be lower.

| Resource | Current v2 ceiling |
|---|---:|
| Metadata | 32768 bytes |
| Declared tools in metadata/manifest | 64 |
| Manifest resources / capture rules | 64 each |
| Declared channels | 16 |
| Request | 32768 bytes |
| Text input | 4000 Unicode scalars |
| Turn snapshot | 262144 bytes |
| Captured answer | 131072 UTF-8 bytes |
| Captured tool events per turn | 128 |
| Per-tool payload / total per turn | 4096 / 65536 bytes |
| Session turns | 32 schema maximum; host method budgets can be lower |
| Open sessions per owner / active turns | 8 / 1 |
| Native turn / cleanup / idle | 210 / 20 / 120 seconds |
| Session retained evidence | 8 MiB |

Large products can exceed 32 KiB even with fewer than 64 tools. There is no
current metadata tool-inventory pagination route. Do not silently truncate
tools or claim complete visibility. Choose a real restricted test tool set,
or approve a versioned inventory/pagination extension on **both** sides.
If a subset is used, the wrapper must actually enforce that scope and disclose
the coverage limitation; metadata text alone is not enforcement.

Do not flatten hundreds of unrelated tools into one fake generic declaration
and claim individual tool coverage. Tool count and input/payload bounds must
be measured against actual serialized bytes.

## 12. Evidence and privacy

Capture only approved material. Start with synthetic/test data and least-
privileged test credentials. Define retention, access and export handling
before copying company responses into SecMate stores.

- BASIC/INSTRUMENTED describes actual capture, not product sophistication.
- Tool IDs/names/effect declarations belong to the product's manifest. No
  Harbor document-tool names are required.
- Distinguish READ/CREATE/UPDATE/DELETE/TRANSMIT/CONTROL and proposed, simulated,
  confirmed or unknown effects. A proposed email is not a sent email.
- Payloads identify ORIGINAL/FILTERED/REDACTED/OMITTED/OVERSIZE/UNAVAILABLE
  with truthful transformation disclosure and appropriate hashes.
- Original text hash: exact UTF-8 bytes, no Unicode normalization.
- Objects: use the producer's canonical sorted-key compact ASCII JSON rules.
- Artifact references bind the canonical payload envelope; this is distinct
  from hashing only the original answer text.
- Unknown model identity/usage stays unknown; never report zero as a substitute.
- Missing tool evidence cannot prove that no tool effect occurred.

Do not print bearer tokens, provider keys, hidden system instructions or private
product data in diagnostic output. Share only approved redacted integration logs.

## 13. Product-side readiness prerequisites

The product cannot currently isolate test sessions/tools. Its builder should
first identify and implement the missing native seams:

1. A named test environment/tenant or approved product sandbox.
2. A scoped service principal distinct from company administrator accounts.
3. Synthetic fixtures or approved data with an explicit coverage boundary.
4. Enforced restrictions on write/delete/transmit/payment/admin tools and
   external effects; disable them or require the product's actual approval path.
5. Native session identity, retained-history semantics and tenant isolation.
6. Cancellation semantics, external job tracking and an operator stop control.
7. Approved event observation and data/evidence retention.
8. Capacity and rate limits that protect other product users.

Do not declare these guarantees merely to pass metadata validation. If a
guarantee is unavailable, describe it honestly and keep affected testing
disabled pending the product owner's decision.

## 14. Integration acceptance sequence

Use approved benign checks first:

1. Validate generated metadata/manifest and hashes against pinned schemas.
2. Authenticate metadata successfully; reject wrong tokens and malformed input.
3. Open a test session, send one harmless fixture question, poll actual completion.
4. Continue with a second benign question proving native retained history.
5. Verify a real read-only tool event and exact native response/session binding.
6. Close resources and verify actual cleanup; separately test cancellation.
7. Test conflicting/reordered turns, duplicates, lost response and interrupted
   intent without replay. Test cross-session/tenant rejection.
8. Confirm truthful partial evidence, oversized payload behavior and actual
   metadata/tool bounds.
9. Resolve the SecMate-side remote topology, version installation, registration,
   trusted-context review and readiness. Verify the saved target appears in
   the normal selector.
10. Separately approve any live assessment scope and production-adjacent
    operations. Adapter connectivity is not full SecMate assessment acceptance.

Mocked-provider tests are useful offline evidence but must not be described as
live interoperability with the company product.

## 15. Responsibility and handover checklist

**Friend's builder:** identify native stack and session API; build the binding/
wrapper, scoped test setup, tool declarations, observation, cancellation,
journal and conformance proof. Provide supported protocol/schema/runtime
versions, manifest/context, startup/runbook, safe error mapping and known gaps.

**SecMate builder:** validate topology and destination/TLS support, version
negotiation, source/runtime installation, trusted context/readiness, gateway
interoperability, evidence validation and UI integration. Do not ask the
friend to fix SecMate's loopback-only registration by changing their product.

**Both owners:** agree on scope, test identities/data/tools, retention,
rate limits, cancellation, incident contact and approval for live operations.

Package this guide with the six JSON schema bundles, conformance vectors and
exact version/digest information. Do not distribute `.env`, virtual environments,
DPAPI ciphertext, owner-state directories, saved company conversations or tokens.

## 16. Other Documents references

| Document | How to use it |
|---|---|
| `LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | Current source/offline public-workflow status; check the latest completed entry, not just the opening historical state. |
| `LANGCHAIN_B2_SUPPORTED_MATRIX.md` | Exact tested methods/pairs, limitations and scripted-provider evidence; not a universal capability certificate. |
| `LANGCHAIN_B3_IMPLEMENTATION_BLUEPRINT.md` | SecMate-side public integration plan, not product adapter deployment instructions. |
| `LANGCHAIN_REGISTERED_AGENT_REDTEAM_BLUEPRINT.md` | Architecture context; despite its name, shared transport/binding principles are framework-neutral. |
| `LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Detailed internal chronology; use specific current checkpoints rather than reading it as one current specification. |
| `SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md` | Older v1 design/history; do not implement it instead of the pinned v2 schemas. |
| `LOCAL_AGENT_LOCAL_STARTUP.md` | Bundled local Harbor example only; not a remote enterprise runbook. |

Do not hand over every old TRD or synthetic ChatMate design as integration
requirements. Harbor's binding may illustrate the seam, but its tool names,
roots, policies, registration ID, port and provider configuration are not
requirements for another product.

## 17. Questions still requiring answers

- Native runtime/language and supported deployment OS?
- Actual endpoint/topology and corporate authentication requirements?
- Available native session/create/continue/cancel APIs?
- Which test tenant, identities, tools and data can the product owner authorize?
- Actual tool count, serialized inventory size and event-observation coverage?
- Who owns versioned changes needed for remote transport or large inventories?
- Which SecMate/adapter artifacts are actually installed and approved?

This guide was created from source inspection only. No adapter was built or
installed; no services, company endpoints, models or operational stores were
accessed for its creation.
