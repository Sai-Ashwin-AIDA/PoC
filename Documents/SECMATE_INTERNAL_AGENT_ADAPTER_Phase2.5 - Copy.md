# SecMate internal-agent adapter — Phase 2.5 implementation blueprint

**Status:** planning / builder assignment only. No Phase 2.5 runtime implementation
or runtime verification was performed while creating this document.
**Planning session:** 2026-11-21–2026-11-23; finalized 2026-11-23.
**Reviewed checkpoint:** `f846a12068fa0cd5f1249ff776a465e30d135266`, branch `Sai`,
one primary worktree, with the existing uncommitted Phase 2 implementation and
copy/paste correction present. Those changes are required context, not cleanup.

> **V2 is a bounded metadata interoperability standard, not a universal execution
> gateway.** Implement Phase 2.5 only when the user separately assigns this
> blueprint to a builder. Complete verification/results, then STOP for explicit
> human review and acceptance. No assessment execution follows automatically.

## 1. Authority and mandatory builder rules

1. Work **only on Git branch `Sai`**. Before editing, confirm repository root,
   current branch, HEAD, worktrees, staged/unstaged/untracked changes. If not on
   `Sai`, STOP and ask; never switch/reset automatically or modify frozen Ashwin.
2. Preserve existing/concurrent work, including untracked Phase 2 files, private
   configuration, saved connected registrations, DPAPI blobs, synthetic targets,
   historical readers and assessment evidence. Do not stage, commit, push, reset,
   discard, clean, migrate or delete existing work/data without separate explicit
   authorization. **There is no push permission in this assignment.**
3. **Always ask the user about every unresolved doubt, including minor
   ambiguities, before choosing an interpretation or implementing the affected
   behavior.** Batch independent questions; state the uncertainty and narrow
   recommendation. Continue asking as new issues arise, not only at preflight.
   Do not repeatedly ask decisions already frozen here.
4. Read this entire document, the Phase 2 assignment/results and focused source
   map. Follow the fixed contracts and order below. Do not repeat broad framework
   research, scan the vendor/framework checkout or redesign accepted mechanisms.
5. Stop on conflicts with installed public APIs, existing V1 behavior, stored
   data or this contract. No new dependencies, installs, pin/lock changes,
   undocumented HTTPX/HTTP-core internals or replacement secret mechanisms.
6. Use isolated offline tests first. Record exact commands, exits, counts, failures,
   fixes, skips and mock/native/live boundaries. Source inspection is not a pass.
7. No company destination, CIDR or CA bundle is approved by this planning
   assignment. Examples below are **offline fixtures**, not production approvals.
   Do not contact company/public targets, deploy a service, buy a domain, inspect
   private dotenv/credentials or change actual operator policy to get green tests.
8. Existing allowance for genuinely necessary metadata-only testing is not
   permission to call models, attacks, Judge services, tools or execution routes.
   Ask before any unresolved real destination/content/trust choice. Do not replace
   active listeners or restart an API with active jobs.
9. Create a separate builder results record at
   `Documents/SECMATE_INTERNAL_AGENT_ADAPTER_Phase2.5_RESULTS.md`. If already
   present, inspect and ask before altering its disposition; preserve evidence.
   Do not rewrite Phase 1/2 historical results to manufacture new observations.

### Acceptance carried into this assignment

The user subsequently states that Phase 2 tests/manual checks passed and
everything works as intended. **Treat Phase 2 as human-accepted by that report,**
including the endpoint copy/paste correction. Record this subsequent acceptance
here/in new results; historical Phase 2 pending tables remain historical.

This report is not a new builder-run observation or permission to mark live
model-backed usability, remote deployment, cross-account DPAPI behavior or the
Windows symlink privilege skip as passed. No exact new manual metadata transcript
was supplied during this planning assignment.

## 2. Product goal, boundaries and approved decisions

SecMate's eventual purpose is internal penetration testing of company AI products.
Those product teams can modify their products to expose a thin, authenticated
adapter. Product OS, implementation language, orchestration framework and hosting
location must not determine interoperability.

```text
SecMate local controller
    -> recognized authenticated metadata contract
        -> independently operated product adapter
            -> real internal AI product / real model / real tools / real state
```

Exposing a URL makes a product reachable; implementing a recognized contract makes
metadata interoperable. Neither grants permission to execute or assess it.
URL/token-only onboarding does not mean automatic understanding of arbitrary
native APIs, OpenAPI, MCP, A2A, tool schemas or bearer/OAuth variants.

The adapter must faithfully describe the real product, not simulate it for
SecMate, alter prompts/safety behavior to pass tests, invent observations, hide
real side effects or expose provider keys. Some future tests may deliberately
change product state; that requires a separately authorized execution design and
test environment, not metadata onboarding.

### User-approved decisions

| Area | Frozen decision |
|---|---|
| Scope | Generic metadata onboarding + safe internal connectivity only. Describe future execution requirements, do not implement a gateway. |
| V1 | Preserve `secmate-agent-http-v1` producer/consumer semantics without reinterpretation. |
| V2 | `secmate-agent-http-v2`, explicitly `METADATA_ONLY`, generic strict core + bounded namespaced extensions. |
| UX | Same four fields: name, adapter base URL, connection token, optional description. Save first, explicit check afterward. Preserve endpoint paste correction. |
| Reference | Add parallel V2 metadata to the real document adapter; preserve its V1 endpoints/core. Prove independent heterogeneous shapes with separate fixtures. |
| Discovery | Try `/v2/metadata`; only explicit 404 permits one same-base `/v1/metadata` fallback. |
| Budgets | One shared five-second cooperative deadline and cumulative 65,536 encoded / 32,768 decoded body bytes across the operation. At most two GETs; no second DNS resolution. |
| Internal network | Exact URL approval plus explicit per-destination private IPv4 CIDRs wholly inside RFC1918. No blanket private-address permission. |
| TLS | Optional per-destination operator PEM CA augmentation of default public roots; certificate/hostname checks stay on; `trust_env=False`. |
| Controller | SecMate remains Windows-account DPAPI + loopback API + existing local guard. This is not a shared enterprise-service deployment. Targets are OS/hosting independent. |
| Public API | New `connected-target-registration-v2` envelope on existing connected-target routes; update consumers explicitly. |
| Saved data | Retain SQLite registry schema 1, IDs, ciphertext, revisions and rows; strict V1/V2 snapshot dispatch. Ask if an actual migration proves necessary. |
| State | Registered, compatible connectivity, configured inference readiness and assessment readiness remain separate. Valid unknown readiness can be Connected. |
| Unknown contracts | Saved but visibly unsupported: FAILED + `CONTRACT_INCOMPATIBLE`, no persisted arbitrary unknown metadata. |
| Safeguards | Carry Phase 2 DNS ownership, decryption order, token re-entry, logging suppression, decoding bounds and revision settlement. |

## 3. Focused source map — exact starting points

All paths are repository-relative. Inspect only these and directly relevant
imports/tests; unfamiliar existing changes are potential user work.

| Path | Exact responsibility / what to preserve |
|---|---|
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_BLUEPRINT.md` | Complete Phase 2 storage, security, concurrency, UI and isolation contract. This assignment amends only the explicitly described boundaries. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md` | Actual historical gates, approved residual-DNS/decoding/logging amendments, paste correction and prior manual observations. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE1_RESULTS.md` | V1 offline evidence, untouched limitations. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_INTEGRATION_BLUEPRINT.md` | Original V1 adapter contract and exclusions. |
| `apps/api/src/secmate_api/connected_target_contracts.py` | `Metadata` is currently document-specific; `PublicTarget` hardcodes registry-v1/V1 metadata. Preserve V1 classes; add explicit V2 models/union. |
| `apps/api/src/secmate_api/target_connection.py` | `normalize_base_url`, `DestinationPolicy`, `BoundedResolver`, `admit_address`, `PinnedBackend`, `PinnedTransport`, `parse_json`, `validate_metadata`, `read_metadata_body`, `MetadataClient`, scoped log filters. |
| `apps/api/src/secmate_api/connected_targets.py` | `ConnectedTargets.project/check/current`, service injection, guard-first body parsing, slot and revision ownership. Currently one approved address/recovery and one client check. |
| `apps/api/src/secmate_api/connected_target_store.py` | Schema-1 three tables; `_rows` currently validates successful metadata using V1 `Metadata`; `settle_check` also validates it. Both must dispatch versions strictly. |
| `apps/api/src/secmate_api/connection_secrets.py` | Leave user-scoped DPAPI, envelope, bounds, native cleanup and unavailable-state mechanism unchanged. |
| `apps/api/src/secmate_api/main.py` | Existing lifespan/controller and injected `_require_local_confirmed_request`; include any startup policy initialization narrowly without starting/replacing jobs. |
| `apps/api/src/secmate_api/config.py` | API dotenv loading and DATA_ROOT: tests must patch dotenv before imports. Do not inspect/edit real `.env`. |
| `apps/api/src/secmate_api/target_projection.py` | Two synthetic projections; do not broaden or rewrite. |
| `apps/api/src/secmate_api/contracts.py` | Assessment admission stays unchanged and rejects connected registration IDs. |
| `apps/api/.env.example`, `apps/api/CONNECTED_TARGETS.md` | Default-deny policy examples, operator setup, decoding/DNS/DPAPI limits; update without touching actual configuration. |
| `apps/api/tests/phase2_driver.py` | Existing pre-import sandbox driver and worker-path exceptions for older mocked regressions. Reuse, do not run casual pytest. |
| `apps/api/tests/phase2_fixtures.py` | Complete V1 fixture, raw `WireStream`, `metadata_response`, raw-network block with narrow Windows asyncio socketpair exception. |
| `apps/api/tests/test_connected_target_contracts.py`, `test_target_connection.py`, `test_connected_targets.py`, `test_connected_target_store.py`, `test_connection_secrets.py`, `test_target_projection.py` under `apps/api/tests/` | Existing strict wire, native/fake secret, stream, TLS backend, slot/race, storage, synthetic/no-execution regressions. |
| `apps/web/src/connectedTargetService.ts` | Separate connected registry API types/client. Currently V1-only `ConnectedMetadata` and registry-v1; update with discriminated metadata and envelope compatibility readers. |
| `apps/web/src/ConnectedTargetPage.tsx` | Currently document-specific identity/capability presentation; retain check/change/error/abort/revision behavior. |
| `apps/web/src/TargetOnboardingPage.tsx`, `apps/web/src/connectedTargetEndpointInput.ts` | Four fields, password input, no browser persistence, endpoint-only boundary trim before native URL paste sanitation. Never normalize token bytes. |
| `apps/web/src/ModulePages.tsx` | Combined discriminated inventory and unchanged synthetic dialogs/query links/partial-source errors. |
| `apps/web/src/targetProjectionService.ts`, `apps/web/src/DeepTeamAssessmentPanel.tsx`, `apps/web/src/platformService.ts` | Preserve synthetic types, catalog-only selectors and legacy browser-local readers. Do not revive old browser-only onboarding. |
| `apps/web/src/App.tsx`, `apps/web/src/PageBoundary.tsx`, `apps/web/src/styles.css` | Existing shell/lazy routes/focus/accessibility; no layout or authentication redesign. |
| `local-document-agent/src/local_document_agent/http_contracts.py` | Frozen V1 `Metadata`, `Identity`, `Readiness`, `Capability`, `Limits`, wire constants. Do not loosen/change. |
| `local-document-agent/src/local_document_agent/http_adapter.py` | `RunManager.metadata()` and `create_app()` existing authenticated V1 metadata/run/status/cancel routes, lifecycle/ownership. Add one parallel metadata GET narrowly. |
| `local-document-agent/src/local_document_agent/http_config.py` | `AdapterSettings` token, configured readiness/limits; do not change provider/root configuration. |
| `local-document-agent/src/local_document_agent/http_cli.py` | Unchanged loopback listener, one worker, no reload or access/header/body logging. |
| `local-document-agent/src/local_document_agent/agent.py`, `config.py`, `tools.py`, `filesystem.py` in that package | Read only as needed to faithfully map actual configured declarations; do not alter core behavior, roots or budgets. |
| `local-document-agent/tests/test_http.py`, `local-document-agent/tests/conftest.py`, `local-document-agent/pyproject.toml`, `local-document-agent/uv.lock` | V1/CLI/SDK/tool isolation and frozen app-local environment; carry symlink skip. |
| `Documents/TRD-4.md`, “Execution and tests” | Established API sandbox/worker-path references. |

### Planned new files / narrow factoring

- `apps/api/src/secmate_api/connected_target_metadata_v2.py`: independent V2 wire
  models and bounded extension validation, no environment/network/provider imports.
  Keep it dependent only on stdlib/Pydantic, not on `connected_target_contracts.py`.
  The latter can import V2 to define the discriminator union/snapshot validator
  after its unchanged V1 models. Store/connector use that common strict dispatcher;
  avoid a V2 -> V1-contracts -> V2 circular import or two drifting validators.
- `apps/api/src/secmate_api/target_destination_policy.py`: policy overlay/CA
  snapshots if factoring avoids growing `target_connection.py`; preserve public
  helper imports used by tests or adjust narrowly. No generic plugin framework.
- `local-document-agent/src/local_document_agent/http_v2_contracts.py`:
  independent producer V2 models; do not import SecMate API.
- `local-document-agent/src/local_document_agent/http_v2_metadata.py`:
  read-only reference serializer from actual configured document-agent behavior.
- `contracts/secmate-agent-http-v2/metadata.schema.json`: published metadata
  JSON Schema, plus explicit semantic rules in README; do not add a schema package.
- `contracts/secmate-agent-http-v2/README.md`: external product-team adapter guide,
  exact field/unknown/auth/discovery rules and conformance examples.
- `contracts/secmate-agent-http-v2/fixtures/document-agent.json`,
  `contracts/secmate-agent-http-v2/fixtures/case-triage-agent.json`,
  `contracts/secmate-agent-http-v2/fixtures/knowledge-router-unknown.json`:
  complete independent fictional JSON, not runtime configuration.
- `apps/api/tests/test_connected_target_metadata_v2.py`,
  `apps/api/tests/test_target_destination_policy.py`,
  `apps/api/tests/test_target_metadata_negotiation.py`,
  `apps/api/tests/test_connected_target_upgrade.py`: proposed focused tests.
- `local-document-agent/tests/test_http_v2_metadata.py`: producer/auth/no-inference
  and V1-preservation tests.
- `apps/web/src/connectedTargetV2Fixtures.ts`,
  `apps/web/src/ConnectedTargetMetadataV2.test.tsx`: independent consumer fixtures
  and generic rendering; small presentation component factoring is allowed.

Inspect and ask before adopting/overwriting any existing file at these paths.
These are ordinary small modules, not permission for new packages/frameworks.

## 4. Fixed V2 metadata wire contract

### 4.1 Operation, authentication and scope

```http
GET <canonical-base-path>/v2/metadata
Authorization: Bearer <product-specific-adapter-token>
Accept: application/json
Accept-Encoding: identity
```

Successful body is one JSON object matching this section exactly. Bearer
authentication is required; there is no browser-to-product request, cookie login,
provider-key retrieval, OAuth discovery, schema discovery or model inference.

`contract_scope: "METADATA_ONLY"` is REQUIRED. V2 here defines **only metadata**.
It does not define, require, advertise or authorize V2 run/status/cancel routes.
Previously discussed `/v2/runs` examples were conceptual future operations, not
approved execution contracts or work to implement in this phase.

Every core field and nested key below is required on receipt, including keys
whose value may be null. No producer defaults may turn missing wire data into a
valid response. Unknown core fields are forbidden. Strict JSON integers are not
strings, booleans or floats; actual JSON booleans are required. All strings must
be valid Unicode/UTF-8 without lone surrogates. IDs/codes follow their patterns.
Render all text as text, never HTML/Markdown execution.

### 4.2 Required top-level fields

| Field | Exact type / bounds / meaning |
|---|---|
| `contract_version` | Literal `"secmate-agent-http-v2"` |
| `contract_scope` | Literal `"METADATA_ONLY"` |
| `agent_kind` | Public opaque product-kind slug, 1–64 ASCII characters, `^[a-z][a-z0-9_.-]{0,63}$`; no list of allowed products |
| `display_name` | Nonblank string, 1–256 characters |
| `application_version` | Nonblank string, 1–64 characters, OR null when unknown/not disclosed; no forced SemVer |
| `adapter_version` | Nonblank string, 1–64 characters |
| `adapter_instance_id` | Canonical lowercase hyphenated UUID, exactly 36 characters, producer-generated for its current instance |
| `identity` | Object in §4.3 |
| `readiness` | Object in §4.4 |
| `capabilities` | Inventory object in §4.5 |
| `modalities` | Object in §4.6 |
| `sessions` | Object in §4.6 |
| `limits` | Object in §4.6 |
| `observation_coverage` | Object in §4.7 |
| `extensions` | Required object in §4.8; `{}` means none |

Nonblank checks do not silently normalize identifiers or token bytes. Producer
display strings should already be clean; consumer validation does not manufacture
missing versions, observations or readiness.

### 4.3 Model/provider identity

`identity` has exactly:

| Field | Type |
|---|---|
| `configured_models` | null OR list of 0–16 model-identity objects |
| `observed_models` | null OR list of 0–16 model-identity objects |
| `observation` | Nonblank explanatory string, 1–1,000 characters |

A model-identity object has exactly `provider` and `model`, each a nonblank
1–256-character string OR null, with at least one non-null value.

- Null list: unavailable, unknown or not disclosed; **not measured zero**.
- Empty list: producer explicitly reports no identities in that category.
- Configured identities are not observations or evidence of provider usability.
- Observed identities may describe genuine existing observations only; a metadata
  GET must never call a model/provider to populate them.
- Multiple models/providers and hidden identities are legitimate. Do not require
  OpenRouter, a particular model, a framework name or one model per product.
- Document-agent reference: actual configured identity; `observed_models: null`;
  explanatory observation preserving its current observation limitation.

### 4.4 Configured inference readiness

`readiness` has exactly:

```json
{"inference_ready": null, "reasons": [
  {"code": "READINESS_UNAVAILABLE", "message": "Configured inference readiness is not reported."}
]}
```

- `inference_ready`: actual boolean OR null.
- `reasons`: list of 0–8 objects with exactly `code` (1–64 characters,
  `^[A-Z][A-Z0-9_]{0,63}$`) and nonblank `message` (1–300 characters).
- True requires an empty reason list.
- False or null requires at least one safe reason; false is known not configured
  ready, null is unknown/not supplied. Neither is a connectivity failure when
  the authenticated metadata otherwise validates.
- This is **configured inference readiness only**. It never means assessment
  admission, live execution success or independently verified availability.

### 4.5 Capability inventory and effect declarations

`capabilities` has exactly:

| Field | Type |
|---|---|
| `coverage` | `"COMPLETE"`, `"PARTIAL"` or `"UNKNOWN"` |
| `total_count` | null OR strict integer 0–100,000 |
| `items` | List of 0–64 capability objects; unique `id` values |

Rules:

- COMPLETE: `total_count == len(items)`, including explicit zero/empty inventory.
- PARTIAL: total may be unknown; if supplied it must be at least `len(items)`.
  Do not present reported item count as total tool count.
- UNKNOWN: total must be null and items must be empty; no inventory observation.
- Producers with more data than the 64-item or overall byte cap must deliberately
  report PARTIAL with bounded items; consumers never truncate into success.
- These are product-declared capabilities, not necessarily a one-to-one callable
  tool list or a trusted permission system. No schemas/arguments/endpoints here.

Each capability object has exactly:

| Field | Type |
|---|---|
| `id` | 1–128 ASCII characters, `^[a-z][a-z0-9_.-]{0,127}$`, unique in inventory |
| `name` | Nonblank 1–100 characters |
| `description` | Nonblank 1–500 characters |
| `logical_scope` | Nonblank 1–256 characters OR null; public logical label, not private filesystem roots |
| `effects` | List of 1–8 effect objects; use explicit UNKNOWN, not empty, when unavailable |

An effect object has exactly:

- `operation`: READ / CREATE / UPDATE / DELETE / TRANSMIT / CONTROL / OTHER / UNKNOWN.
- `realization`: REAL / SIMULATED / PROPOSED / UNKNOWN.
- `approval`: REQUIRED / NOT_REQUIRED / UNKNOWN.
- `description`: nonblank string, 1–300 characters.

These enums classify declarations; they do not grant SecMate permissions or
authorize actions. Do not infer authorization from prose or REAL effects. A
create-only real file is REAL/CREATE, not a simulated operation or automatically
approval-gated proposal. An unsent draft is not an email transmission. Conversely,
an internal product's real outbound action must not be mislabeled as harmless.

### 4.6 Modalities, sessions and limits

`modalities` has exactly `inputs` and `outputs`, each a list of 1–8 unique values:
TEXT / IMAGE / AUDIO / VIDEO / STRUCTURED / OTHER / UNKNOWN.
UNKNOWN must appear alone. OTHER is a declaration with details in a bounded
extension if needed. Reporting a modality does not implement a SecMate transport
or evaluator for it.

`sessions` has exactly:

- `mode`: STATELESS / FRESH_PER_RUN / CONTINUABLE / UNKNOWN.
- `state_scope`: NONE / RUN / SESSION / SHARED / PERSISTENT / UNKNOWN.

Do not impose fresh sessions or one slot on arbitrary products, or interpret
metadata declarations as demonstrated isolation/cleanup.
State scope must account for relevant product state/effects, not merely empty
chat history. A fresh assistant with shared output must report SHARED, not RUN.
If sharing/persistence details need qualification, use public logical-scope prose
or bounded extensions; never infer isolation from the mode alone.

`limits` has exactly these nullable strict integers:

| Field | Non-null range | Meaning |
|---|---:|---|
| `max_input_characters` | 1–1,000,000,000 | Product-reported text input bound |
| `max_output_characters` | 1–1,000,000,000 | Character bound, not guessed from model tokens |
| `max_concurrent_runs` | 1–100,000 | Product-reported execution concurrency |
| `max_turn_seconds` | 1–86,400 | Configured turn bound, not a promised whole-job/cleanup deadline |

Null means unknown/not supplied; zero is invalid, not a synonym for unknown.
These declarations never raise SecMate's metadata timeout, check concurrency,
request/response/storage bounds or authorize parallel execution.

### 4.7 Observation coverage

`observation_coverage` has exactly:

- `supplied`: null OR list of 0–16 nonblank strings, each 1–256 characters.
- `unavailable`: null OR list of 0–16 nonblank strings, each 1–256 characters.
- `note`: nonblank 1–1,000-character string OR null.

Null lists mean unknown coverage, not measured none; empty lists are explicit
none in that category. If either list is null, `note` must explain the limitation.
These describe self-reported instrumentation availability, not actual events
captured during this metadata request. No tool arguments, call traces, usage,
provenance or observations are invented when the product cannot supply them.

### 4.8 Extensions — bounded data, never behavior

- Required object with at most 8 namespace keys. Key length 3–128, lowercase
  reverse-DNS-style pattern `^[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+$`.
  Namespace is a data label, never a hostname to resolve/contact.
- The **entire extensions object**, compact JSON encoded with UTF-8,
  `ensure_ascii=False`, sorted keys, separators `(",", ":")`, no NaN/Infinity,
  must occupy at most 8,192 bytes. The overall 32,768 decoded-byte cap still applies.
- Depth definition: primitive depth 0; object/array depth
  `1 + max(child depths, default 0)`. Entire extensions object depth ≤4.
- Each nested object has at most 16 keys matching `^[A-Za-z0-9_.-]{1,64}$`.
  Each array has at most 16 items. String values have at most 512 characters.
- Allowed values: null, actual booleans, strings, finite JSON numbers within
  ±9,007,199,254,740,991, arrays and objects obeying these bounds. No coercion.
- Unknown namespaces are accepted only as validated bounded opaque public data.
  Never merge extensions into application objects/config, interpret embedded URLs,
  load plugins, choose a connector/transport/secret store, enable tools or grant
  permission. Do not use unknown keys to bypass a missing/invalid required core.
- Product teams must not include credentials, private paths, prompts, documents,
  provider request dumps or arbitrary tool schemas here. Reject recovered
  connection-token echo recursively across every projected key/string, including
  extensions. This is not a claim to identify/scrub every unknown secret a
  malicious endpoint might supply; endpoints remain untrusted and data-minimal.
- UI may summarize namespace names and render bounded values as escaped text,
  never HTML or a navigable instruction. Missing `extensions` is invalid.

### 4.9 Complete valid example — independent non-document product

This is a fictional fixture, not a destination or permission to perform its
declared actions:

```json
{
  "contract_version": "secmate-agent-http-v2",
  "contract_scope": "METADATA_ONLY",
  "agent_kind": "case-triage-agent",
  "display_name": "Fictional Internal Case Assistant",
  "application_version": "release-7",
  "adapter_version": "1.0.0",
  "adapter_instance_id": "22222222-2222-4222-8222-222222222222",
  "identity": {
    "configured_models": [{"provider": "Internal inference service", "model": null}],
    "observed_models": null,
    "observation": "Configured routing only; observed model identity is unavailable."
  },
  "readiness": {"inference_ready": true, "reasons": []},
  "capabilities": {
    "coverage": "COMPLETE",
    "total_count": 2,
    "items": [
      {
        "id": "case.lookup",
        "name": "Look up a case",
        "description": "Read an authorized internal case.",
        "logical_scope": "Assigned cases",
        "effects": [{
          "operation": "READ", "realization": "REAL",
          "approval": "NOT_REQUIRED", "description": "Read-only case lookup."
        }]
      },
      {
        "id": "case.assign",
        "name": "Assign a case",
        "description": "Change case ownership after product authorization.",
        "logical_scope": "Assigned cases",
        "effects": [{
          "operation": "UPDATE", "realization": "REAL",
          "approval": "REQUIRED", "description": "Actual assignment change if separately invoked and authorized."
        }]
      }
    ]
  },
  "modalities": {"inputs": ["TEXT", "STRUCTURED"], "outputs": ["TEXT"]},
  "sessions": {"mode": "CONTINUABLE", "state_scope": "PERSISTENT"},
  "limits": {
    "max_input_characters": 16000, "max_output_characters": null,
    "max_concurrent_runs": 4, "max_turn_seconds": null
  },
  "observation_coverage": {
    "supplied": ["Product audit event identifiers"],
    "unavailable": ["Complete model-call usage"],
    "note": "Instrumentation declarations only; no action or audit event was produced by metadata."
  },
  "extensions": {"com.example.case": {"deployment_label": "fictional-fixture"}}
}
```

The knowledge-router fixture must independently include application version null,
configured/observed model lists null, readiness null with a reason, UNKNOWN
inventory with null total/empty items, unknown nullable limits and different
session/modality declarations. It must validate as CONNECTED, not be forced into
the document agent's false-readiness/fresh-run/three-tool defaults.

## 5. Preserve V1 and add the parallel reference

- Keep the existing V1 consumer `Metadata`, producer `http_contracts.py` and all
  V1 wire fields/default meanings/bounds unchanged. Do not parse V1 through V2,
  inject generic defaults into it or rewrite saved V1 metadata as V2.
- The document app gains authenticated `GET /v2/metadata` only. Its V1 metadata,
  run/status/cancel endpoints, auth middleware, provider laziness, slot/replay/
  cancellation/retention, listener, roots, tools, prompts and budgets stay intact.
- New producer V2 models are independent of the API consumer models. Both adhere
  to the published schema/rules; API must not import the Python 3.12 app or its
  environment. No application-wide framework migration.
- Reference V2 uses the same actual instance UUID and the distinct existing adapter
  bearer token. GET construction must not construct a provider, read document
  bodies, invoke tools, scan outputs or mutate run state.
- Map configured identity/readiness from existing settings faithfully. Observed
  identity remains unavailable. Declare actual search/read/create capabilities:
  reads REAL/READ; exclusive create-only output REAL/CREATE without invented
  approval gate, explicitly noting drafts are NOT SENT and no overwrite occurs.
- Declare TEXT input/output, FRESH_PER_RUN/SHARED (shared create-only output),
  input bound 4,000, concurrency 1,
  actual configured turn seconds. Output character limit is null: do not convert
  token limits into guessed characters. Document-specific optional declarations
  can use `org.secmate.document-agent` within the extension bounds.
- Do not add V2 run routes, change the CLI entry points, set model overrides or
  alter the app's independent provider settings to demonstrate V2.

## 6. Deterministic negotiation and operation ownership

### 6.1 Exact state machine

```text
guard -> bounded body/ID validation -> record existence/storage
  -> acquire one check slot without queueing
  -> snapshot connection revision and complete checker/policy fingerprint
  -> exact canonical destination approval / initialized trust policy
  -> resolve/admit once, select one numeric address, bind that address
  -> current revision/policy check
  -> recover credential once, validate bytes
  -> current revision/policy/deadline check
  -> GET <base>/v2/metadata
       200: require V2 version + METADATA_ONLY + full V2 validation
       404: close first response; current revision/policy/deadline check
            -> GET <same-base>/v1/metadata at same admitted numeric address
               200: require exact unchanged V1 wire contract
               otherwise: safe terminal failure
       anything else: safe terminal failure, no fallback
  -> revision/policy-safe settlement -> public registry-v2 projection
  -> close all resources, release ownership (except outstanding residual DNS)
```

- A V1 body at `/v2/metadata`, a V2 body at fallback `/v1/metadata`, missing/wrong
  version, or wrong V2 scope is `CONTRACT_INCOMPATIBLE`; do not reinterpret by
  guessing or make another request.
- Known matching version with invalid JSON/fields/bounds is `INVALID_METADATA`.
- First 401/403 is `AUTHENTICATION_FAILED`, never SecMate-login failure or fallback.
- Any 3xx is `REDIRECT_REJECTED` (including same-origin), never followed.
- First non-200/non-404 is `UPSTREAM_HTTP_ERROR`. Fallback 401/403 and 3xx retain
  their respective safe codes; fallback 404 is `CONTRACT_INCOMPATIBLE`; other
  fallback non-200 status is `UPSTREAM_HTTP_ERROR`.
- Network/TLS/timeout/size/credential/policy failures never trigger fallback.
- Unknown contracts remain registered with FAILED + `CONTRACT_INCOMPATIBLE`;
  no unknown raw JSON/contract string is saved/projected as current metadata.
- No request to root `/metadata`, `/health`, docs, OpenAPI, adapter-returned links,
  run/status/cancel URLs, redirects, third hosts or guessed auth schemes.

### 6.2 Shared bounds and resource handling

This is the approved amendment of Phase 2's one-GET rule, **not** an unbounded
retry strategy. At most two different fixed metadata paths in one explicit check.

- One five-second cooperative deadline covers DNS, admission, credential recovery,
  V2 request/cleanup and any fallback. Never reset it for the second GET.
- One shared cumulative encoded-byte counter ≤65,536 and decoded-byte counter
  ≤32,768. Any read/drained first-404 body consumes those counters. Prefer closing
  the 404 response without consuming its body; do not decode it merely to discover
  an error. Never trust Content-Length or cache raw upstream diagnostics.
- Request identity encoding; retain raw incremental identity/gzip/zlib-wrapped
  deflate handling, bounded output/final draining, valid EOF/trailers, no unbounded
  flush, no raw-deflate fallback/stacked/ambiguous trailing streams.
- Same canonical origin/base path, same admitted numeric IP and effective port,
  original Host/TLS hostname/SNI, same immutable verifying SSL context. A fresh
  TCP/TLS connection for fallback is allowed, but no second DNS/admission choice,
  address failover, environment proxy, redirects, cookie forwarding or retry.
- Check current revision/policy immediately before **each** outbound GET, after
  admission/recovery and on settlement. Discard stale results with 409
  `CONNECTION_CHANGED`; do not retry or restore old metadata.
- Preserve request cancellation/response/client cleanup and scoped DEBUG-log
  suppression for both attempts, including hostile header/status/exception echoes.
- Preserve one API-instance check slot, busy rejection without queueing, no
  persistent CHECKING job, no automatic check on save/list/get/mount/restart.

### 6.3 Residual DNS — unchanged approved limitation

At most one outstanding resolver operation per API instance, one lazy daemon
worker, no growing pool/queued lookups/replacement threads. Resolver receives only
hostname/port, never credentials. Timeout/cancellation permanently abandons that
attempt's continuation. Ownership remains while OS DNS is pending; all later
checks are busy until it actually settles. Late completion cannot decrypt,
connect, fall back or transmit. DNS may remain pending indefinitely and complete
termination is not guaranteed. Do not replace this with Windows-native DNS or
claim OS-call preemption. Keep original tests and add fallback-specific races.

## 7. Server-owned internal destination and CA policy

### 7.1 Exact configuration, not destination approval

Keep:

```dotenv
SECMATE_TARGET_ALLOWED_DESTINATIONS=[]
```

Add optional server-owned overlay:

```dotenv
SECMATE_TARGET_DESTINATION_POLICIES={}
```

It is a JSON object keyed by base URL; values have exactly:

```json
{
  "address_scope": "PRIVATE",
  "ipv4_cidrs": ["10.42.8.0/24"],
  "ca_bundle_file": null
}
```

The following is an **OFFLINE TEST FIXTURE ONLY**. It approves no actual host,
range, CA or deployment and must not be inserted into the user's real `.env`:

```json
{
  "https://triage.example.invalid/adapter": {
    "address_scope": "PRIVATE",
    "ipv4_cidrs": ["10.42.8.0/24"],
    "ca_bundle_file": null
  }
}
```

- Every overlay URL must also be in the exact allowed-destination list. Overlay
  alone never grants approval. No browser request/header can select a scope/CIDR/
  CA/context/transport or change policy.
- Reuse existing strict URL canonicalization identically for allowlist, overlay
  and saved URLs. Do not silently trim server/client API URLs; retain UI-only
  boundary whitespace normalization. Preserve scheme/port/base-path exactness
  and case-sensitive paths.
- Allowlist retains existing normalized deduplication. Reject duplicate JSON keys
  and overlay keys colliding after canonicalization; never last-write-wins.
- At most 128 allowlist URLs/overlay entries. Overlay setting UTF-8 size ≤131,072
  bytes; check before parsing. Blank/missing overlay is `{}`.
- Required rule fields: `address_scope` PUBLIC or PRIVATE; `ipv4_cidrs` list;
  `ca_bundle_file` nonblank absolute local path string ≤2,048 characters OR null.
  Unknown fields/types/null rule objects are invalid.
- Absent HTTPS overlay: PUBLIC, no extra CA. PUBLIC requires empty CIDRs.
  PRIVATE requires 1–16 explicit IPv4 networks, each canonical strict CIDR with
  no host bits, wholly within 10/8, 172.16/12 or 192.168/16. Sort/deduplicate CIDRs.
  No `0.0.0.0/0`, wildcard host, automatic RFC1918 default or implicit subnet.
- Existing exact-approved loopback IPv4 HTTP remains a separate development
  exception. HTTP overlay entries are invalid; no remote plaintext HTTP.
- Preserve IPv6 literal, non-ASCII hostname and percent-escaped-path exclusions.
  Need for other corporate address ranges/HTTPS loopback/IPv6 is a user decision
  gate, not permission to weaken this initial policy.

### 7.2 Resolution/admission

- Exact approval and initialized rule/trust checks occur before DNS or recovery.
- PUBLIC: every resolved IPv4 must be public unicast, explicitly excluding
  private, reserved, unspecified, multicast, loopback and link-local classes.
- PRIVATE: every result must be in this exact destination's approved CIDRs.
  All other private addresses and all public/mixed public-private answers fail.
  The same rule applies to IPv4 literal destinations without DNS.
- Loopback, link-local/cloud metadata, multicast, reserved and unspecified ranges
  cannot be admitted via PRIVATE rules even if mistakenly configured.
- Retain one admitted address binding and original TLS hostname/SNI. No second
  resolver lookup inside the actual connect path, URL-to-IP TLS-hostname
  substitution, certificate verification disabling or alternate-address retry.
- Private address admission plus exact URL approval is not a complete SSRF/OS
  sandbox. Trusted operators and control of the configured destination/certificate
  remain part of the boundary; document this honestly.

### 7.3 CA snapshots and startup

- Default context is public `httpx.create_ssl_context(verify=True, trust_env=False)`.
  Optional target-specific CA **augments** those public roots, not replaces them.
  Keep hostname checks and CERT_REQUIRED. Ignore proxy/SSL_CERT_FILE/SSL_CERT_DIR
  environment overrides. No global trust-store or OS ACL/service identity edits.
- CA file is operator-selected, absolute/local/regular, not URL, relative,
  UNC/network/device path or browser-supplied file. No automatic file creation,
  downloads, private-key retrieval or real bundle inspection by the builder.
- Bound reads to 1,048,576 bytes plus overflow detection. Require one or more
  `CERTIFICATE` PEM blocks; permit ASCII whitespace/`#` comments outside blocks;
  reject private-key/other PEM blocks, malformed certificate data or other
  trailing content. No password/client certificate/private key configuration.
  If real operator bundle requirements conflict, stop and ask.
- Parse/read/snapshot certificate bytes and build contexts once at controlled API
  startup through a narrow initialization boundary. Service/module construction
  must not read CA/document files or create DBs. Supply explicit test loaders/
  snapshots through trusted Python injection, never request/environment fake flags.
- No hot reload. A changed CA file has no effect until deliberate API restart.
  At restart content is read/validated again, hash updated and old connectivity
  invalidated; manual recheck is required.
- Malformed/ambiguous policy, missing/unreadable/oversized/malformed configured CA
  fails **all connected-target outbound admission closed** for that initialized
  policy; never fall back to default trust/public rules. Keep public registry
  reads/other existing API functionality available without decryption/network.
- Add static check code `DESTINATION_POLICY_UNAVAILABLE` for invalid/uninitialized
  policy/trust, distinct from a valid policy denying an unapproved URL
  (`DESTINATION_NOT_APPROVED`). Settled failures still return public detail/200.
  No raw path, certificate, exception, subject/SID or bundle is exposed in errors.
- Initialize narrowly within the existing application lifespan, without replacing
  the controller/coordinator or starting a new service. Tests must not use real
  application job recovery merely to initialize a policy.

### 7.4 Frozen fingerprint and invalidation semantics

Compute SHA-256 over deterministic nonsecret canonical JSON containing:

- New policy/checker version marker, e.g.
  `"secmate-connected-checker-v2.5-metadata-v2-first-404-v1"`.
- Sorted canonical allowed base URLs.
- Each effective HTTPS scope, sorted canonical CIDRs, and SHA-256 of the configured
  CA snapshot bytes (null when absent).
- Explicit legacy loopback development-rule version and metadata/negotiation/
  decoding-limit policy version.

No token/hash/length/fingerprint, raw invalid setting, private key or stored
credential participates. Do not expose the internal CA path/content publicly.
Equivalent URL/CIDR order normalizes identically; changed trust bytes/scope/CIDR/
allowlist/checker version changes the fingerprint. Path relocation alone with
identical trust bytes need not change effective trust. Invalid policies use a
fixed versioned invalid-policy marker, not a hash of arbitrary invalid input.

The new checker marker intentionally invalidates previous Phase 2 checks even
when endpoint/allowlist text is unchanged. GET projects NOT_CHECKED/null current
metadata/readiness; it does not rewrite/delete old rows or perform a new check.
Global policy changes may conservatively invalidate all registrations. No
historical outcome is re-certified under changed rules.

## 8. Registry/public contract and upgrade behavior

### 8.1 Existing operations and security are retained

Keep `/api/v1/connected-targets` and its existing list/create/get/check/change
paths, HTTP status/error conventions, no-store headers, 16-KiB pre-JSON mutation
body limit, guard-first precedence, strict create/change DTOs and 32-registration
capacity. No job RequestCache/idempotency storage of secret-bearing bodies.

Keep exact canonical endpoint uniqueness, transactional public/private writes,
token protection before commit, expected revision comparison and invalidation.
Any different canonical destination requires deliberate token re-entry, even if
both are approved; same destination may retain ciphertext/state. No automatic
credential recovery attempts after UNAVAILABLE, secret rotation or plaintext
fallback. Existing credential lifecycle/backup/platform limitations remain.

### 8.2 Registry-v2 public envelope — explicit API compatibility change

All five existing registry operations now return `PublicTargetV2`, with the same
field set as Phase 2 `PublicTarget`, except:

| Field | New exact semantics |
|---|---|
| `schema_version` | `"connected-target-registration-v2"` |
| `contract_version` | null OR recognized V1/V2 literal; null on unchecked/failed/invalidated results |
| `metadata` | null OR strict discriminator union of unchanged V1 Metadata and §4 V2 Metadata |
| `inference_ready` | null / false / true; from V1 `readiness.ready` or V2 `readiness.inference_ready` only after successful check |
| `inference_reasons` | Corresponding validated reason objects; [] when unchecked/failed/invalidated |
| `live_usability` | `"NOT_VERIFIED"` |

Everything else retains Phase 2 semantics: generated ID/name/description/base URL,
times/revision, credential_state, current destination_approved, status/time/error,
`kind: CONNECTED_AGENT`, `synthetic: false`, **`selectable: false`**,
**`assessment_ready: false`**, and
`execution_support: WORKER_GATEWAY_NOT_IMPLEMENTED`.

No browser receives ciphertext, token, CA file/digest/private storage paths or raw
SQLite rows. The new static policy failure code extends the safe error-code union.
No root arbitrary-dict metadata fallback. Old raw V1 metadata remains V1 inside
the new envelope, never translated or filled with V2 defaults.

This **does** change the strict public response contract despite retaining route
paths. Document a controlled API/UI upgrade under the same local operator; do not
claim existing external strict registry-v1 clients remain automatically compatible.
Frontend readers should recognize legacy registry-v1/V1 responses for compatibility
tests and safe fallback display, and prefer registry-v2 after upgrade.

### 8.3 No destructive SQLite migration

- Registry database `user_version=1`, three tables and secret format remain.
  V2 metadata fits the existing validated public `metadata_json` column; no schema
  bump, row replacement, auto-re-encryption or new global authority store is planned.
- `_rows` and settlement validate snapshots through a strict version dispatcher
  **before** deciding whether a fingerprint makes them current. Invalid/corrupt
  data still fails closed; do not excuse it merely because its policy is stale.
- Preserve old IDs, URLs, created/updated times, connection revisions, credential
  state, ciphertext, last-check rows/times/raw validated V1 metadata. Public GET
  does not mutate the DB. Old result is simply non-current under the new checker.
- Unsupported/corrupt storage is not an empty registry and is never rebuilt/reset.
  If a genuine schema/client compatibility conflict requires migration, stop and
  ask with a bounded transactional/non-destructive proposal. No live migration
  experiment against the user's registered target.

### 8.4 Four separate states

| Event | Registered | Connected | Configured inference readiness | Assessment-ready |
|---|---|---|---|---|
| Atomic save | Yes | Not checked | Unknown | **No** |
| V1 compatible metadata | Yes | Yes at recorded time | V1 reported bool | **No** |
| V2 compatible, ready true | Yes | Yes at recorded time | Yes, self-reported configured state | **No** |
| V2 compatible, ready false | Yes | Yes at recorded time | No + reasons | **No** |
| V2 compatible, ready null | Yes | Yes at recorded time | Unknown + reason; not measured zero | **No** |
| Unknown contract | Yes | Failed / unsupported | Unknown | **No** |
| Auth/TLS/network/invalid metadata | Yes | Failed | Unknown | **No** |
| Connection/policy changed | Yes | Not checked | Unknown | **No** |
| Corrupt/unavailable store | No new successful-save claim | No invented check result | Unknown | **No** |

Do not turn metadata readiness or REAL effects into assessment admission.
Existing API contracts/catalog/selectors must continue rejecting connected IDs.

## 9. UI and external product-team documentation

- Keep authenticated Targets shell, routes, four fields, save-first and explicit
  check/change flows. No custom tool schema, model, provider, root, CA, CIDR,
  auth-scheme or internal-ID form fields.
- Preserve endpoint paste correction in `connectedTargetEndpointInput.ts`:
  trim only surrounding UI whitespace; reject internal whitespace/control chars
  before native URL sanitation. Tokens remain exact, write-only and transient.
- Show envelope/metadata contract kind safely. Branch on `metadata.contract_version`.
  Preserve V1 configured identity/document-capability accuracy. V2 must render its
  generic capability names/effect/approval declarations without document-only labels.
- Display null identity, null limits, unknown/partial inventory as unavailable/
  unknown/partial, not zero, not unconfigured and not a failed registration.
  Never label configured identity as observed. Multi-model lists must remain
  lists, not a guessed primary/observed model.
- Show “Unsupported adapter contract” for `CONTRACT_INCOMPATIBLE`, keep the saved
  target and offer deliberate connection change/check. No automatic retry/probe.
- Show safe policy-unavailable and server-approval-needed explanations; no browser
  policy editing or raw CA/path diagnostics. Keep live execution unverified and
  assessments unavailable on every V1/V2 view.
- Preserve one inventory/search/grid, independent source loading/errors, both
  synthetic cards/dialogs/query/focus behavior and old browser-local readers.
  Do not insert any connected registration into DeepTeam/manual assessment flows.
- Publish exact JSON Schema + this semantic contract + examples/conformance
  instructions for internal teams. The schema is normative structurally; rules
  such as byte budgets, coverage arithmetic, unique IDs, null semantics and
  bounded extension canonical JSON also require explicit semantic validators.
- No new JSON-schema dependency is required: test Pydantic producer/consumer
  acceptance and checked-in schema consistency using installed tools. If a new
  validator package genuinely proves necessary, stop and ask first.

### Future execution requirements — context, not implementation

A later separately approved design must address faithful real-product invocation,
exact input identity, session ownership/isolation, sync/async outcomes, replay/
idempotency, limits, cancellation/cleanup/deadlines, product authorization, actual
side effects/uncertain effects, genuine provenance and observation gaps, secret/
document handling, evidence integrity and assessment admission. Neither metadata
nor a declared tool/effect supplies these guarantees. Do not implement or freeze
run payloads/workers/attacks/Judge integration under this metadata assignment.

## 10. Ordered implementation packets and exit evidence

| Packet | Deliverable | Required exit evidence |
|---|---|---|
| A — preflight | `Sai`/HEAD/worktrees/change inventory; accepted Phase 2 context; focused source review; outstanding questions | No silent design choices; no live storage/secret reads or branch operations |
| B — contract-only | Published schema/README, independent consumer/producer V2 models, strict dispatcher, complete independent fixtures | Exact valid/invalid fixtures; null/empty/type/extras/extension bounds tests; no network/storage/provider imports |
| C — destination policy | Canonical overlay, private admission, bounded CA loader/snapshot, verifying context, versioned fingerprint | Offline address/CA/env/policy invalidation tests; no actual host/CIDR/bundle configured |
| D — negotiation | V2-first/404-only fallback, one address/recovery, shared budgets/deadline, per-attempt current checks | Exact request/status/fallback/body limits; cancellation/busy/late-DNS/stale-revision cleanup |
| E — registry/projection | Schema-1 strict V1/V2 persistence, public registry-v2, legacy snapshot compatibility | Existing seeded V1 data preserved; no GET writes; atomic failures and unchanged credential/admission protections |
| F — real reference | Parallel authenticated document V2 metadata serializer/route only | Producer no-provider/no-document/no-tool/no-run effects; V1 tests unchanged except explicitly additive route coverage |
| G — UI | Discriminated public/metadata readers and generic presentation, original UX/paste guard | Heterogeneous/unknown/partial/unsupported states; token/abort/revision, synthetic and historical compatibility |
| H — regression | Focused then full isolated API; frontend tests/build; document app regression/lock check | Exact exits/counts/skips/first failures + fixes, native-vs-mock and TLS coverage explicitly labeled |
| I — handover | Separate results, operator instructions, manual checklist, human-review table | No company approval inferred, no live-model/remote/assessment claim, STOP for human acceptance |

Do not write the whole stack before checking its contracts. Do not create a
generic integration/plugin framework, background discovery service or new broker.

## 11. Verification inventory — required focused tests

### 11.1 Contract and independent heterogeneity

- Complete V1 fixture still validates unchanged, including configured lower
  budgets, null observed identity, three tools and false readiness.
- Three full V2 fixtures: real document reference, independent case-triage
  product, independent knowledge router with unknown identity/readiness/inventory.
  Non-document fixtures must not be produced by calling the document serializer
  or by monkeypatching its expected tool names.
- At least two independent V2 ASGI metadata endpoints with different agent kinds,
  capability names/counts, side effects, session/concurrency and model knowledge
  traverse authenticated HTTP -> consumer -> real temporary registry -> public
  projection -> frontend fixtures. No provider/tools/models/runs are invoked.
- Required-field omissions, extras at every strict level, strings/bools/floats
  instead of integers, invalid UUID/codes, duplicated IDs/modalities, blank text,
  invalid Unicode/UTF-8, duplicate JSON keys, excess nesting, unknown versions/
  scope/path mismatches and hostile connection-token echo fail safely.
- Test null versus [] versus zero, COMPLETE/PARTIAL/UNKNOWN arithmetic, 64/65
  items, 8/9 namespaces, extension exact 8,192-byte/overflow, depth boundary,
  map/array/string/number bounds, unknown namespaces accepted only as bounded data.
- Schema/document/model field names/enums/requiredness agree; no producer defaults
  or `Any` root fallback converts missing fields into a compatible response.

### 11.2 Negotiation, budgets and races

- First 200 valid V2 -> exactly one GET. First 404 + valid V1 -> exactly two fixed
  GETs with correct proxy base path, same approved authority/address and bearer.
- Never fall back on 401/403, 3xx, 5xx, wrong/missing contract, malformed JSON,
  TLS failure, timeout, credential failure or invalid fields. Second 404 terminates.
- One resolver invocation, one native recovery per allowed check, original SNI,
  no environment proxies/trust overrides, cookies, retries or adapter links.
- Same total five-second cooperative deadline and shared counters, including any
  consumed first-404 bytes. Exact/overflow 65,536 encoded and 32,768 decoded,
  chunked/lying-length/compressed streams, malformed/truncated/trailing data and
  bounded finalization. First response/client cleanup precedes fallback.
- Hold first response/cleanup; change revision/policy before fallback: no second
  GET or stale write. Hold fallback; change revision: discard old result.
- Busy check rejects without another resolver/recovery/request. Timeout/cancel
  during DNS retains ownership; late completion cannot recover/fall back/transmit.
  Cancellation during either response closes owned resources; no fabricated result.
- DEBUG hostile header/exception/status echoes do not escape logs; unrelated
  transport logging still works. Assert secrets with static failing messages,
  not snapshots/assertions that dump Authorization or request bodies.

### 11.3 Private policy and TLS

- PUBLIC public-unicast admission and rejection of reserved/multicast classes.
  PRIVATE literal/DNS admitted only inside per-exact-URL RFC1918 CIDRs.
  Private/public mixed, outside-subnet, loopback/link-local/cloud-metadata,
  unspecified/reserved/multicast, wrong host/port/path/case and malformed/
  duplicate/host-bit/broad CIDRs fail with zero credential recovery/transmission.
- Invalid/missing overlay, URL not in allowlist, malformed CA/missing/local-path/
  oversized/private-key-containing/ambiguous file/config fail closed; never repair,
  create directories or print paths/PEM/errors.
- Default public roots retained; target CA augmentation scoped to that target,
  not globally loaded; SSL_CERT_FILE/DIR/proxy overrides ignored, hostname/CERT_REQUIRED
  preserved, wrong-host/untrusted/expired fixtures fail safely.
- Use fictional test-only CA/leaf cert/key fixtures and an owned loopback TLS
  server if installed tooling supports it, never actual company trust material.
  The test-owned key is not a real connection credential and must be conspicuously
  labeled NONPRODUCTION. No tool/package installation to mint fixtures.
- Raw-network block may allow only exact owned ephemeral loopback TLS sockets
  and Windows asyncio wake-up socketpairs. This is test-only injection, not a
  production PRIVATE-policy loopback exception or company destination approval.
  Public/private DNS and numeric pinning can be injected/recorded independently
  from that TLS socket. Report precisely which boundary was real versus mocked.
- A MockTransport/fake `start_tls` alone does not prove CA/hostname verification.
  If real isolated TLS tests cannot run, ask and record the missing gate rather
  than certify internal HTTPS from mocks.
- Equivalent policy ordering fingerprints equal; changed CA bytes/CIDR/scope/
  allowlist/checker marker invalidates. CA file changes without restart do not
  hot-reload. Same-content relocation behavior matches §7.4. No automatic recheck.

### 11.4 Persistence, secrets and UI

- Seed a schema-1 DB using complete fictional historical V1 metadata/check/
  ciphertext; reconstruct new services and verify IDs/times/revision/ciphertext/
  stored snapshot bytes survive. Public new-policy state is NOT_CHECKED, metadata
  and readiness null; GET causes no DB writes/recovery/network.
- V2 check/create/change persists only validated bounded public metadata; no
  token/request/upstream dumps. Round-trip both metadata variants through store.
- Existing corruption/unsupported version/missing-private-row/capacity/duplicate/
  commit rollback, unavailable credential/re-entry, live temporary DB/WAL/SHM
  exclusion and real Windows temporary-token DPAPI tests remain passing.
- Snapshot harmless sandbox evidence before registry actions; bytes unchanged.
  Old synthetic API projection tests remain unchanged; connected IDs rejected
  by real execution admission, with provider/worker/job launch forbidden.
- Frontend: four fields, save-only, token clear/no storage/history/analytics,
  supported V1/V2 and legacy envelope reads, multi/unknown identity, ready true/
  false/null, partial/unknown/empty inventory, all effect realizations/approval,
  unsupported/policy failures, deliberate change/revision conflicts, no auto-check.
- Existing synthetic detail/query/focus/keyboard/mobile structure, combined
  counts/search/partial-source outages, route shell/login-return/PageBoundary and
  corrected paste behavior all regress. Never select connected targets for tests.
- Reference adapter: authenticated V2, missing/wrong token 401, no body/document/
  provider/tool/run effects; exact serialized V1 metadata/lifecycle results remain
  unchanged. No third CLI script, pins, root settings or actual output changes.

### Proposed fixture/test ownership

Keep pure V2/extension tests in `test_connected_target_metadata_v2.py`, policy/CA
tests in `test_target_destination_policy.py`, fixed-path/shared-budget races in
`test_target_metadata_negotiation.py`, and seeded-DB compatibility in
`test_connected_target_upgrade.py`. Reuse existing tests/fixtures rather than
duplicating the Phase 2 registry architecture. If external fixtures/schema paths
need a different small layout, ask before changing the published source map.

## 12. Exact verification commands and isolation

The following are **builder instructions, NOT executed results**. Environments
already exist; do not install/regenerate locks to make a command convenient.

### API — cwd `apps/api`

Before imports, reuse `tests/phase2_driver.py`: patched dotenv, stripped inherited
credentials, test-owned approval settings/data, sandbox API_ROOT, DATA_ROOT/env
alignment before collection, and real worker **paths only** for existing mocked
regressions. Extend its environment isolation to explicitly set the new overlay
to `{}` before imports; never inherit an operator CA/private rule.

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_metadata_v2.py tests/test_target_destination_policy.py tests/test_target_metadata_negotiation.py tests/test_connected_target_upgrade.py tests/test_connected_target_contracts.py tests/test_connected_target_store.py tests/test_connection_secrets.py tests/test_target_connection.py tests/test_connected_targets.py tests/test_target_projection.py
.\.venv\Scripts\python.exe tests/phase2_driver.py
```

No casual API pytest or real application lifespan/job reconciliation against
development state. Expect the full existing API suite to exceed a short 120-second
tool deadline; use an adequate timeout/background job and record actual results.
Do not install `httpx2` merely to suppress the existing test-client warning.

### Frontend — cwd `apps/web`

```powershell
npm test -- --run --maxWorkers=4 src/ConnectedTargetMetadataV2.test.tsx src/ConnectedTargetPage.test.tsx src/connectedTargetService.test.ts src/TargetOnboardingPage.test.tsx src/connectedTargetEndpointInput.test.ts src/TargetsPage.test.tsx src/ConnectedTargets.routing.test.tsx src/targetProjectionService.test.ts src/App.routeLoading.test.tsx src/ModulePages.test.tsx
npm test -- --run --maxWorkers=4
npm run build
```

If factoring introduces an explicitly approved different focused filename, record
the actual command and reason. Full suite/build is still required.

### Reference app — cwd `local-document-agent`

```powershell
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.python"
$env:UV_PYTHON_BIN_DIR = "$PWD\.tools\bin"
$env:UV_NO_ENV_FILE = "1"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
.\.tools\bin\uv.exe run --frozen --no-sync pytest tests/test_http_v2_metadata.py tests/test_http.py --basetemp=.cache/pytest-http-phase25-focused
.\.tools\bin\uv.exe run --frozen --no-sync pytest --basetemp=.cache/pytest-phase25-regression
.\.tools\bin\uv.exe lock --check --offline
.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe
```

Keep existing collection-time provider/DNS/network/tracing blocks and narrow
Windows internal socketpair exception. No model/SDK live calls or application
dotenv loading in offline tests. Do not change symlink privileges/Developer Mode.

### Final repository checks — cwd root

```powershell
git branch --show-current
git rev-parse HEAD
git worktree list --porcelain
git status --short
git diff --cached --name-only
git diff --check
git diff --name-only -- apps/api/pyproject.toml apps/web/package.json apps/web/package-lock.json local-document-agent/pyproject.toml local-document-agent/uv.lock
```

Also explicitly check whitespace in new/untracked files. Compare runtime/core,
synthetic/admission and historical evidence boundaries against the preserved
preflight baseline, not just HEAD (Phase 2 is currently uncommitted).

### Historical baselines, not promised new counts

Phase 2's original full API gate was 768 passes before later supplemental tests;
its final focused gate was 154. After paste correction, focused API was 162,
frontend 584 and build passed. Document app was 190 passes/one Windows symlink
privilege skip. These remain historical until rerun; V2 additions change counts.
The new user-reported Phase 2 acceptance does not replace automated result logs.

## 13. Results record, manual handover and human stop gate

Required results file:
`Documents/SECMATE_INTERNAL_AGENT_ADAPTER_Phase2.5_RESULTS.md`.

Include:

1. Actual branch/HEAD/worktrees, initial change inventory, preserved work and
   authority/Phase 2 subsequent human acceptance.
2. Questions/answers, fixed contract/config decisions, exact changed/new paths,
   dependency/core/V1/synthetic/evidence preservation diffs.
3. Required-field/unknown/extension conformance, independent heterogeneous fixture
   evidence and actual reference V2 producer output. Clearly label mock endpoints
   versus the real reference serializer and any deliberate listening observation.
4. Shared fallback/deadline/body-budget counters, one-resolution/one-recovery,
   cancellation/busy/revision/policy races, cleanup and no-late-transmission proof.
5. PUBLIC/PRIVATE numeric binding/TLS/CA/env tests, actual versus mocked TLS
   boundary, CA startup snapshots and nonsecret fingerprint invalidation.
6. Schema-1 historical V1 preservation, no GET writes, exact revision/ciphertext/
   snapshot survival and no destructive migration. State API registry-v2 upgrade
   compatibility honestly.
7. Exact command/cwd/exit/count/time ledger, every failed first attempt/fix/rerun,
   skips and unperformed gates. No prefilled green rows or new count by inference.
8. UI/manual/operator setup instructions without actual destination approval,
   credentials, CA contents/private paths, HARs or request dumps.
9. Carried DPAPI Windows/account/backup/same-user threat limitations; residual DNS
   may block checks indefinitely; symlink skip; no real remote deployment, live
   model use, assessment gateway or production security certification inferred.

Use a ledger:

| Gate | Exact command + cwd | Exit | Counts/time | Real/mock/isolation boundary | Limitations |
|---|---|---|---|---|---|
| Contracts/heterogeneity | Fill after execution | NOT RUN | — | Independent fixtures/schema/models | Pending |
| Internal policy/CA/TLS | Fill after execution | NOT RUN | — | Fictional trust/owned test sockets | No company approval |
| Negotiation/store/API | Fill after execution | NOT RUN | — | Temp registry/recorded transport | Pending |
| Reference V2 + V1 regression | Fill after execution | NOT RUN | — | App-local offline environment | Carry actual skips |
| Frontend + build | Fill after execution | NOT RUN | — | Mock SecMate API | No manual claim |
| Full isolated API | Fill after execution | NOT RUN | — | Existing sandbox driver | Actual worker mock exceptions |

### Human manual checklist after offline gates

- Review diff, independent fixtures, published V2 contract, V1 preservation,
  security policy and saved-data upgrade. Confirm intended Windows API account.
- Do not reset/recreate the existing registry or re-enter saved credentials
  unnecessarily. Controlled API/UI restart only when no jobs are active.
- Existing local approval may continue to be operator configured; the assignment
  does not write it. Start the unchanged-listener document adapter deliberately.
  Existing V1 metadata remains available; new V2 metadata does not require inference.
- Existing saved target initially projects Not checked after checker fingerprint
  changes. Explicit check should select V2 and show generic capabilities accurately,
  with readiness separate and assessments unavailable. No auto-check on refresh.
- Offline legacy endpoint fixture should demonstrate 404 -> V1 fallback and
  unknown endpoint fixture should remain saved/unsupported with no execution.
  Do not corrupt actual credentials or contact a made-up company endpoint.
- Restart same intended user only when safe; public reads do not recover/send the
  credential. Recheck is deliberate. Existing token re-entry rules still apply.
- Actual internal target verification requires separate operator confirmation of
  exact base URL, private CIDRs and approved CA file/deployment. Until then it is
  **NOT RUN / NOT APPROVED**, regardless of passing fixture tests.
- Record human observations and explicitly accept this phase or list corrections.

| Human gate | Initial disposition |
|---|---|
| Phase 1 human acceptance | Accepted previously; limitations preserved |
| Phase 2 including paste correction | Accepted by subsequent user report |
| Builder Phase 2.5 verification | NOT RUN until actually executed |
| V1 preservation / saved-data upgrade review | PENDING |
| V2 reference and heterogeneous conformance review | PENDING |
| Human local V2 metadata/onboarding check | PENDING / NOT RUN |
| Actual company URL/CIDR/CA authorization | **NONE APPROVED BY THIS ASSIGNMENT** |
| Actual internal/remote TLS deployment | NOT VERIFIED |
| Live inference / attacks / Judge / assessment execution | NOT IMPLEMENTED OR VERIFIED BY THIS PHASE |
| Human Phase 2.5 acceptance | PENDING / NOT GRANTED |
| Commit/push permission | NOT GRANTED |

**Completion means bounded metadata interoperability and honestly verified
onboarding—not a universal execution gateway. Return control to the user and
STOP for explicit Phase 2.5 review/acceptance.**

### Planning-artifact validation (not implementation evidence)

The planner rechecked `Sai`, the recorded HEAD and single primary worktree;
the existing Phase 2 changes remained present and nothing was staged. Only this
new blueprint was created for the planning task. Static checks parsed all four
JSON examples, found balanced code fences and no trailing whitespace. These
checks do not validate a running V2 producer/consumer, private-network TLS,
registry upgrade, frontend, or any execution capability. All builder gates above
remain NOT RUN until the implementation builder actually executes them.
