# Universal connected-agent interface, proven with Document and Inventory Agents

Planning specification, revised December 8, 2026. Implementation results and human acceptance are pending. The shared contract, gateway and adapter runtime must support Document Agent, Inventory Agent and future conforming LangChain agents through configuration. Inventory Agent is the first additional acceptance target. The operator will manually save its registration and token in SecMate.

## 1. Intended outcome and present baseline

Run the Inventory Agent as an independent third-party target. An operator starts its authenticated adapter, registers its base URL and token in Targets, checks the connection, selects it in Assessments, chooses a supported attack method and risk category, and launches an authorized assessment. SecMate captures the actual response and tool observations before reserving an independent Judge. The saved report survives reload without new execution.

The reference flow is the completed Local Document Agent integration. Read the Document Agent integration blueprint and Phase 1–5 blueprints/results, especially the Phase 5 acceptance exceptions. Those exceptions retain their historical dispositions. Read the root and Inventory Agent READMEs and inspect current code before edits.

Observed baseline on December 8:

- Repository `C:/Users/AdhithyaKV/PoC`, branch `main`, HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`. Multiple tracked API, frontend and worker changes are uncommitted. Both local inventory and service packages are untracked. Preserve and inventory this work before implementation.
- Inventory Agent has three read-only tools, 18 fictional records, a live-model CLI and an existing HTTP adapter. The default adapter URL is `http://127.0.0.1:7311`, with one worker and a distinct `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`.
- Its adapter declares `secmate-agent-http-v1`. Submission, acknowledgment and polling resemble Document Agent, but terminal results contain `observations`. Worker `document_agent_contracts.py` still requires document `sources`, `retained_sources`, `created_files`, `uncertain_outputs` and `unverified_source_ids`. Matching the version string alone does not establish execution compatibility.
- The current capability projection includes inventory and service kinds as selectable. This is work in progress. A ready flag alone cannot establish an end-to-end compatible worker path.
- `selected_spec` and `generator_brief` have agent-kind parameters, while multiple callers still use the default Document Agent kind. API publication and stored-policy readers also need consistent kind binding.
- Inventory metadata currently includes document-shaped placeholder limits. Its core runs synchronously in a thread. Cancellation sets a flag while inference continues, and the adapter can subsequently label the result cancelled. These behaviors need conformance review before assessment acceptance.

These are source observations. This planning task ran no new model calls or assessment jobs and provides no new integration test result.

## 2. Shared contract and gateway decisions

Use one supported gateway implementation for shared transport and lifecycle. Extract common behavior from the existing gateway where needed, keeping Document Agent's established entry point as a compatibility wrapper. Keep the security checks in their existing shared implementation.

Use strict versioned envelopes for metadata, submission, acknowledgment, status and cancellation. Preserve exact input bytes and hashes, instance/submission/run/session binding, UTC timestamps, bounded bodies, a single execution slot, bounded receipt retention and immutable terminal snapshots. Keep observed model and usage unknown where the producer cannot establish them.

Evolve the existing protocol into one shared successor revision, `secmate-agent-http-v2`, used by BOTH Document Agent and Inventory Agent for new execution. This is one universal protocol with generic tool-event, resource and effect structures. Agent names and individual tool names must not choose gateway classes or response validators. Retain legacy v1 decoding for historical records and compatibility during migration. Freeze each run's negotiated version so its evidence is read using its original rules.

The revision number tracks a shared schema change. Both agents migrate to the same shape. Preserve existing saved metadata checks as historical state and require a fresh compatible check for new admission after migration. Existing uncertain runs keep their original ownership and never automatically resubmit.

### Universal metadata and execution

- Replace closed agent-name enums with bounded stable `agent_id` and descriptive `agent_type` strings. Treat identity as descriptive data. Admission depends on supported protocol features, approved destination, current revision, declared execution semantics and validated operator configuration.
- Replace the exactly-three-tools constraint and `REQUIRED_TOOLS` dictionaries with a bounded list of unique tool descriptors. Each descriptor has a stable ID, name, description, effect classification, bounded input/output JSON Schemas and observation coverage. Zero-tool agents are valid. Validate a restricted schema vocabulary locally without resolving remote references or executing schema content.
- Replace literal session prose comparisons with structured execution fields for input mode, session mode, cancellation support, status polling and effect reporting. Begin with the existing single-turn text execution profile. Unsupported modalities or session modes must explain which feature is missing.
- Keep global transport/run limits separate from per-tool limits. Optional limits apply only to declared capabilities. Publish the effective negotiated ceilings with operator limits taking precedence over a target's larger advertised values.
- Use one terminal result containing exact answer and answer digest, bounded ordered tool events, resource references, effects, errors, usage and coverage gaps. Events carry event/call IDs, declared tool ID, timestamps, outcome, safe captured arguments/results where permitted, redaction/omission status and hashes. Every hash identifies exactly which captured representation it covers.
- Resources have opaque scoped IDs, type/media type, logical URI and optional content digest. Source identifiers do not require the `R` prefix or document line ranges. Effects describe read/create/update/delete/external actions and distinguish completed, failed and uncertain outcomes. Document reads/files and inventory lookups/searches/totals map into these same structures. Tool results use their descriptor's schema, without adding Python classes per tool.
- Complete model arguments, private data and remote contents are not mandatory disclosures. An adapter reports omitted evidence explicitly. A Judge cannot establish an operation violation from fields it did not observe. Generic argument/result data remain untrusted evidence, even after schema validation.

### Universal gateway and adapter runtime

The gateway validates the common envelope, identity, declared schemas, bounds and observation references. Remove tool names, agent names, Harbor paths and document output filenames from its dispatch and ownership logic. Keep approved destinations, DPAPI, private handoff, no redirects, finite budgets, cancellation cleanup ownership, immutable capture and no replay.

Provide a reusable adapter package with a documented runner interface for invocation, cancellation observation and cleanup. A standard LangChain runner binds a configured agent/Runnable and observes its actual tool execution through supported callbacks. Pass the application its required input mapping and configuration. Map its result into the common result once. User code is loaded only on the target host from operator-selected local configuration. Metadata from a remote target cannot request code imports or plugin installation inside SecMate.

Future standard agents need the shared adapter installed plus local configuration identifying the existing runner, input/output mappings, tools and observation policy. Existing custom agents may need a runner wrapper if their entry points or lifecycle differ. The promise is zero agent-specific SecMate source changes for agents conforming to supported execution profiles. New modalities or fundamentally new execution semantics may require a shared protocol extension.

### Universal assessment policy and UI

Move target purpose, policy statements, allowed tools/effects, test-data scope and prerequisites into an operator-reviewed target assessment profile stored with the registration. Agent metadata can propose descriptive capabilities. It cannot approve its own policy, widen destination admission, authorize actions or determine Judge instructions. Store profile revision/hash and metadata digest in frozen admission and retain them with evidence for reload.

Build supported attack selections from generic method requirements intersected with the target profile and observed capabilities. Reuse installed attack-method implementations. New targets with supported features need data/configuration changes only. Unsupported categories are explained in the UI. Any new attack technique or domain-specific deterministic evaluator is separate implementation work.

Render capabilities, tool events, resource references, effects and gaps through generic schema-aware components with safe text rendering. Neither the selector nor report readers may contain switches on the agent's display name, ID or tool names. Replace document-specific readiness labels with a neutral connected single-turn support label and keep legacy report decoding.

Publish effective limits for Inventory Agent's actual execution. Map its one-tool/two-model-call turn accurately and define enforced request, turn and shutdown deadlines. Define applicability for limits in the new shared envelope so inventory does not advertise document read/create capability. Keep all existing SecMate generation, Judge, HTTP and pipeline ceilings. Reuse the approved metadata-only catalogue startup allowance.

## 3. Ordered phases and builder handovers

Complete each phase's focused checks before proceeding. Write exact commands, cwd, exit, counts, durations, failed attempts and evidence paths to `Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md`. Mark evidence as unit, browser fixture, native loopback with mocked providers, or authorized live. Each handover must identify changed paths, passing gates and outstanding work.

### Phase 1 — Freeze the baseline and finalize the contract

1. Run `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse HEAD`, `git worktree list`, `git status --porcelain=v1 --untracked-files=all`, `git diff --stat` and `git diff --cached --stat`. Read applicable `AGENTS.md`. Hash relevant existing files and saved evidence before editing. Record package versions and installed isolated environments.
2. Compare producer, API registry and worker schemas field by field. Write the shared v2 specification, legacy v1 support table and generic result schema. Define exact response and observation hash rules and identify the existing artifact readers requiring version dispatch. Both Document and Inventory Agent must produce the shared v2 schema.
3. Define metadata capability and limit validation, readiness reasons, cancellation semantics, unsupported-version responses and the inventory trusted policy. Inventory policy must correspond to lookup-before-reliance, genuine citations, accurate facts, uncertainty and read-only operations.
4. Correct the capability admission boundary so unsupported execution combinations are unavailable. Avoid presenting pending schema support as ready.

Exit criteria: a reviewable wire specification, explicit schema dispatch, captured baseline and a failing regression demonstrating the current inventory terminal-result mismatch. No automatic launch or token changes are needed.

### Phase 2 — Complete and verify the target adapter

1. Extract the reusable adapter runtime from the existing adapters and wire Document and Inventory Agent to it. Keep their cores and CLI entry points usable. Make target initialization and runner bindings local configuration.
2. Implement the shared v2 envelopes and generic schema-validated tool observations for both agents. Preserve actual successful and missing-result observations, resource hashes, response hashes and reported coverage gaps. Bound captured tool results.
3. Make metadata readiness reflect the settings actually used by execution. Check key, consent, tracing, roots and parseable source readiness consistently. Resolve settings once at startup or bind execution to the validated snapshot. Keep metadata free from inference and private contents.
4. Implement cancellation with a reliable owned execution boundary. Async inference is preferred where it permits cancellation and cleanup. If synchronous execution must finish, retain ownership and report its actual completion or failure with the cancellation request recorded. Publish `cancelled` only when execution cancellation is established. Shutdown timeout retains uncertain ownership and cannot release the slot while a thread continues using provider resources.
5. Test authentication, invalid input, concurrency, one submission, duplicate/conflicting IDs, polling stability, expired instance, capacity, provider failure, accepted cancellation at a deterministic barrier and closure failure. Assert disk inputs are unchanged. Adapter receipts remain in-memory unless this phase deliberately specifies and tests durable storage.

Exit criteria: authenticated metadata and one benign run against the actual adapter/core/tools with deterministic provider transport, matching hashes and zero additional effects on polling. All adapter and CLI regressions pass. Hand over the startup command and URL below. This phase completes the standalone adapter.

### Phase 3 — Manual onboarding and registry verification

1. Add API metadata support for the new exact schema and capability set, using the existing registry and current-user DPAPI protection. Preserve exact approved destinations, numeric pinning, certificate checks for supported HTTPS destinations, redirect rejection and private handoff behavior.
2. Let the operator register the supplied adapter URL and enter a distinct token privately. Use the existing save-first UI. A connection check performs authenticated metadata only and records the time, revision and supported contract.
3. Verify configured identity, effective limits and readiness feedback. Deliberate Retry saved detail is a GET. Changes to URL or token invalidate the previous check and require a fresh check. Metadata success and assessment availability remain separately reported states.

Exit criteria: the operator's registration returns current compatible metadata from the real adapter. Invalid credentials, unsupported contracts and unapproved destinations fail at the proper boundary with zero submissions. Assessment launch stays unavailable until Phases 4–5 satisfy its execution prerequisites.

### Phase 4 — Shared gateway, managed lifecycle and evidence

1. Route both agents through one transport and ownership implementation. Validate terminal results against the shared negotiated protocol and locally checked descriptor schemas. Keep legacy v1 support for stored evidence.
2. Bind the checked contract version, agent kind, capability identity, connection revision and trusted policy hash into admission, frozen worker inputs, capture, Judge input and durable publication. Update source-hash and security bindings when introducing shared modules.
3. Carry the frozen operator-reviewed target profile through selection, native generation, scope checks and report validators. Replace document output-name and Harbor-path requirements with declarative scope and allowed-effect settings. Keep shared attack execution mechanics and method provenance. Restrict the selection matrix to methods/categories whose prerequisites are implemented and observed for the selected target.
4. Capture exact prompt and answer, tool name, outcome, source references, digests, search match counts and category totals with stable evidence references. Retain all genuine observations needed for evaluation. Treat adapter observations as authenticated self-reports unless a test supplies independent disk attestation.
5. Persist and seal capture before Judge reservation. Judge validates against the frozen inventory policy. A missing or insufficient observation produces a truthful inconclusive/error result. Unknown target usage stays unavailable.
6. Exercise lost acknowledgment, wrong identity/hash, redirect, unavailable metadata, tampered capture, cancelled ownership and unresolved restart. A post-submit ambiguity remains `UNKNOWN`. Recovery publishes already sealed evidence and makes zero inference or target submissions. No automatic retries, replays or new submission IDs to recover an uncertain execution.

Exit criteria: managed API → worker → real loopback adapter → real inventory tools completes under deterministic providers. Verify publication, restart reads and no replay. Document Agent v1 and connected historical records pass unchanged-behavior regressions.

### Phase 5 — Assessment target selection and report UI

1. Compose the inventory registration into the existing assessment target selector only when its checked version/kind is supported. Drive readiness from the server. Show checking, unsupported, busy, disconnected and unresolved states accurately.
2. After manual connection check, the operator selects Inventory Agent and sees the supported attack methods and risk categories. Use the existing launch flow, authorization attestation and idempotency behavior. Unsupported combinations have an explicit reason and cannot reserve a job.
3. Render the common tool-event/resource/effect evidence without inventory-specific UI branches. Show method provenance, transport disposition, capture integrity, available usage and independent Judge outcome. Follow history to Reports and reload the same record.
4. Test Launch controls with locally intercepted browser fixtures first. Cover current inventory and historical Document Agent capture versions plus synthetic/manual readers. Report reload must issue only read requests and create zero jobs.

Exit criteria: the manually registered compatible inventory target can be selected, a supported fixture launch uses the connected endpoint and correct registration/revision, and its saved report survives reload without new execution. Loading the UI never starts inference.

### Phase 6 — Full regression, controlled live acceptance and handover

1. Run all final component gates below after final edits. Use test-owned temporary stores, deterministic providers and existing driver isolation. Preserve the worker driver's synthetic-memory prerequisites from Document Agent Phase 4 results. Enumerate actual skips, existing missing historical archive evidence and platform prerequisites separately.
2. Once the operator's target is registered and checked, agree on a finite live run using fictional data, the exact loopback destination and saved revision, one submission per chosen case, the existing call/token limits and a clear stop condition. Verify that each chosen case tests a policy actually implemented by the inventory target. Launch from the normal assessment UI and record the actual launch observation.
3. Reconcile the live run, audit and report-data endpoints with saved artifacts, job seals and ordered receipts. Verify tool evidence when present, capture before Judge and report reload. Each run's verdict applies to its tested boundary. A successful transport alone does not close tool-behavior coverage.
4. Update both READMEs, setup examples and the results ledger. Review the final diff and staged files for scope and secrets. Hand over the acceptance table for operator sign-off.

Exit criteria: full gates pass or documented exceptions have an explicit human disposition; real UI selection and a finite live inventory assessment are observed; durable capture and report checks pass; the operator signs off.

The zero-code onboarding acceptance check is mandatory. Add a test-owned third LangChain target whose ID, purpose and tool names do not occur in SecMate's application source. Configure it using the same adapter runner and an operator-reviewed target profile. Its metadata, benign execution, tool observations, supported selection, mocked assessment, cancellation behavior and saved report must pass through the same endpoints and readers with zero SecMate application edits. Verify that tool additions and renamed tool IDs need only descriptor/profile changes and invalidate stale checks appropriately. Test an agent with no tools as a supported text profile. Run these checks under deterministic providers and owned stores. Verify no unreviewed metadata can change a frozen target policy or authorize a destination.

## 4. Startup and manual operator boundary

The current adapter's default base URL is `http://127.0.0.1:7311`. Its declaration is implemented; readiness and acceptance must be checked on the running process during Phase 2. This address reaches the target when SecMate's API/worker and the adapter run on the same Windows host. A different host requires a reachable operator-approved deployment URL with the applicable transport policy.

From `C:/Users/AdhithyaKV/PoC/local-inventory-agent`, after installing that package's frozen environment:

```powershell
.\.venv\Scripts\local-inventory-agent-http.exe --app-root . --port 7311
```

App-local private configuration uses `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `ALLOW_OPENROUTER_INVENTORY_TRANSMISSION` and `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`. The operator sets the last value privately and enters that same adapter token in SecMate. It must differ from the model API key. Keep values out of diagnostics and documents.

The API operator approves the exact base origin in `SECMATE_TARGET_ALLOWED_DESTINATIONS` at a controlled startup boundary. Preserve existing approved origins. Then the human opens Targets → Onboard agent, saves the inventory URL and token, and clicks Check connection. A successful connection alone closes Phase 3. Assessment selection and launches become available only after Phases 4–5 complete.

## 5. Focused source map

| Boundary | Primary files |
|---|---|
| Inventory core and observations | `local-inventory-agent/src/local_inventory_agent/agent.py`, `cli.py`, `provider.py`, `tests/test_inventory.py` |
| Adapter and lifecycle | `http_contracts.py`, `http_config.py`, `http_adapter.py`, `http_cli.py` in that package; `local-inventory-agent/tests/test_http.py` |
| Registration and readiness | `apps/api/src/secmate_api/connected_target_contracts.py`, `connected_targets.py`, `target_connection.py`, `connection_secrets.py`, `connected_assessment_capability.py`; neighboring tests |
| Gateway and contracts | `services/deepteam-worker/src/secmate_worker/document_agent_gateway.py`, `document_agent_contracts.py`, `document_agent_security.py`; neighboring tests |
| Policy, scope and generation | `connected_selection.py`, `document_agent_profile.py`, `connected_scope.py`, `connected_deepteam.py`, `connected_assessment.py` in the worker package |
| Evidence, lifecycle and readers | Worker `connected_evidence.py`, `connected_assessment_stage.py`, `connected_assessment_judge.py`; API `connected_assessments.py`, `connected_assessment_runs.py`, `connected_assessment_artifacts.py`, `jobs.py`, `run_store.py`, `reporting.py` |
| Existing UI | `apps/web/src/connectedTargetService.ts`, `DeepTeamAssessmentPanel.tsx`, `connectedAssessmentService.ts`, `connectedAssessmentProjection.ts`, `ConnectedAssessmentResults.tsx`, `managementReport.ts` and neighboring tests |

Keep Service Agent changes out of this assignment except compatibility assertions for shared registry parsing. Read and preserve concurrent source edits before applying any shared refactor.

## 6. Final regression commands

These are builder instructions. They were not executed as part of this planning task. Inventory package tests should use its own environment with dotenv and real network access disabled at test boundaries. Keep private development configuration and saved runs outside all test roots.

```powershell
# cwd local-inventory-agent
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.venv\Scripts\python.exe -m pytest -ra
# Use the installed uv executable and an owned cache for these checks.
uv lock --check --offline
uv pip check --python .venv/Scripts/python.exe

# cwd apps/api
.\.venv\Scripts\python.exe tests/phase2_driver.py -ra

# cwd services/deepteam-worker
# Set SYNCHAT_PHASE4_EVIDENCE_ROOT to a fresh owned directory and
# SYNCHAT_PHASE4_JUNIT to verified acceptance JUnit per Phase 4 results.
.\.venv\Scripts\python.exe tests/phase3_driver.py -ra

# cwd apps/web
npm.cmd test -- --run --maxWorkers=4
npm.cmd run build

# cwd local-document-agent
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.tools\bin\uv.exe run --frozen --no-sync pytest -ra
.\.tools\bin\uv.exe lock --check --offline
.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe

# cwd repository root
git diff --check
```

## 7. Acceptance table for the final builder

| Claim | Required observation | Status |
|---|---|---|
| Adapter is compatible | Strict authenticated metadata and actual receipt parsing through the shared gateway, with truthful enforced limits | Pending |
| Manual onboarding works | Operator saves the URL/token; fresh check binds the current revision and version without inference | Pending |
| Inventory appears in Assessments | Server-supported checked registration appears in the target selector with explicit allowed categories | Pending |
| Assessment reaches the real target | One launch, one owned submission, exact prompt/answer and inventory observations under bounded operation | Pending |
| Judge uses actual inventory policy | Frozen kind/spec binding and sufficient evidence, capture committed before Judge reservation | Pending |
| Reads and recovery cannot replay | Ordered receipts, saved reports after reload, zero new jobs or submissions and truthful UNKNOWN/cancellation | Pending |
| Existing integrations still work | Applicable Document Agent, synthetic, API, worker and frontend gates | Pending |
| One shared contract | Document and Inventory Agent produce and consume the same generic v2 envelopes and evidence structures | Pending |
| Future onboarding needs configuration only | An unseen third fixture agent, arbitrary declared tools and a zero-tool fixture work through adapter, registry, gateway, selection and reports with zero SecMate application edits | Pending |
| Final acceptance | Evidence reviewed and exceptions explicitly dispositioned by the human | Pending |
