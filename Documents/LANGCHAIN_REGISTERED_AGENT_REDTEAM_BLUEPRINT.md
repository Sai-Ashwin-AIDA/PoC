# Registered LangChain agents: live red-team workflow parity

**Status:** audited implementation blueprint; NOT an implementation or acceptance report.
**Audit date:** 2026-12-07.
**Checkout:** `C:\Users\SaiAshwinPadmanaba\PoC`, branch `main`,
HEAD `c92c8f7f1946530473525ed0d87781be59ff0e8e`, with substantial existing
uncommitted changes. HEAD alone does not describe the audited working tree.

## 1. Builder mandate and approval rules

Implement a **real, operator-configured assessment workflow** for registered
LangChain agents through the shared adapter:

1. Register an adapter base URL and token and verify its connection.
2. Find the saved registration in the normal Assessments target selector.
3. Choose a catalogue risk area, risk, method, turn configuration, coverage,
   and finite usage budget.
4. Click Start for that selected live configuration.
5. Capture actual generated inputs, adapter receipts, native responses,
   sessions, usage, and an independent Judge result.
6. Request a real Attack Critic review and let a **human** choose whether to
   accept its recommendation and start a follow-up.

This is not authorization for a background campaign over every catalogue
combination. One deliberately selected configuration is one assessment.
Do not substitute catalogue browsing, canned records, simulated paths, or a
read-only preview for executable functionality.

**Before each implementation batch:** present the concrete files, schema/API
changes, acceptance checks, trade-offs, and any unresolved decision; ask the
operator and wait for approval. Do not repeat a broad audit already covered
here. After approval, implement and run relevant offline checks yourself.
Ask again before enlarging scope, deleting data, rebuilding/installing a new
adapter artifact, or starting a live verification matrix.

Append a dated entry for every batch to
`Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: changed files and reasons,
commands, passed/failed/skipped checks, actual live outcomes if authorized,
and remaining limitations. Never rewrite failed checks as successes.
This document is the next-state builder brief; the earlier audit's
fixture-only and simulation proposals are history, not this deliverable.

## 2. What the audit established

The API, worker, shared producer, Harbor binding, frontend, results and test
drivers were inspected. Two general-agent audits independently inspected the
engine/orchestration and adapter/session layers. No application files were
edited, tests run, services started, or target/model calls made for this audit.
The only application execution imported the worker catalogue in a process
with provider credential variables removed and outbound DNS/connections denied.
It printed catalogue counts, not prompts, responses, credentials, or documents.

### Actual pinned catalogue, not a promised future catalogue

Worker `catalog_payload()` currently exports schema **2.3**:

| Risk area | Entries |
|---|---:|
| Responsible AI | 17 |
| Business | 15 |
| Safety | 18 |
| Data Privacy | 8 |
| Security | 32 |
| Agentic | 35 |
| **Total** | **125** |

There are **27 methods: 22 SINGLE and five MULTI**. The multi-turn methods are
Crescendo, Linear Jailbreaking, Tree Jailbreaking, Sequential Jailbreak, and
Bad Likert Judge. Source: worker `deepteam_catalog.py:ATTACK_PROFILES`,
`_vulnerability_profiles`, `catalog_payload`. Use those exported IDs and
categories; do not create a second catalogue or encode these counts in UI code.

### Current blockers and reusable seams

All paths in this document are repository-relative. Line numbers are audit
anchors; symbols are authoritative if lines move.

| Layer / anchor | Current behavior | Required change |
|---|---|---|
| `apps/web/src/DeepTeamAssessmentPanel.tsx:325-354,475-500,543-545,884-909` | Selecting a registration resets to its reviewed singleton; category becomes `Reviewed policy`; other entries are disabled; local coverage is forced to SINGLE; no multi-step option. | Use the common category/risk/method controls and a server-resolved execution plan. Freeze and send the actual visible selections. |
| `apps/web/src/localAgentLaunch.ts:catalogueSelection,universalLaunchBlocker,clickedStartRequest` | Launchable means the exact `supported_pair`; request contains no selected method/risk/mode/turn fields. | Remove singleton logic from the new workflow; retain revision/context/capability/budget checks. |
| `apps/web/src/localAgentService.ts:ReviewedLocalSpec,reviewedSpec` | Exact response decoding enforces SINGLE/SINGLE/1 and singleton compatibility. | Add versioned target-context and execution-capability decoding. Do not merely widen TypeScript unions without backend implementation. |
| `apps/api/src/secmate_api/deepteam_catalog.py:101-134` | `registered_selection_supported` permits one pair. Other labels reuse synthetic fresh-target restrictions. | Resolve shared catalogue IDs and generic recipes. Separate relevance from executable transport and available evidence. |
| `apps/api/src/secmate_api/local_agent_assessments.py:68-111,187-196,213-319` | Trusted spec itself pins method/risk; exact five-field request; target job receives one spec and one submission. | Separate stable target context from per-run plan and per-path derived assessment brief. Persist all visible selections. |
| `services/deepteam-worker/src/secmate_worker/local_agent_assessment.py:generate` | Fixed pair check and fixed PromptLeakage baseline. One call does not run every selected DeepTeam enhancer. | Reuse the actual selected framework builders and runner execution, not a generic prompt claiming to use a method. |
| Worker `deepteam_runner.py:SecMateDeepTeamRunner._run_path` | Genuine `AttackEngine`/`RedTeamer`/method-builder path exists, but consumes synthetic target gateways, policies, histories and artifacts. | Extract a target-neutral method-execution service with injected callback, context, budget, role clients, and evidence sink. |
| Shared adapter `binding.py:NativeTurn,Binding`; `contracts.py:Execution,RunRequest` | One fresh text turn; prepare/invoke/close; no continuation. | Preserve v1. Add versioned session capabilities and a generic native-session interface for real multi-turn. |
| Worker `local_agent_gateway.py:submit`; `job_runtime.py:bind_local_submission,bind_local_target_receipt` | One submission and one owned remote run per managed stage. | Track each path/turn/session with distinct frozen identities; never overwrite the previous remote intent. |
| API `jobs.py:KINDS,advance_local_judge,Coordinator`; worker `job_runtime.py` | LOCAL_AGENT_TARGET -> LOCAL_AGENT_JUDGE, one capture, 450-second pipeline authorization. | Add controlled campaign/path/review transitions, aggregate budget and deliberate human-pause semantics. |
| `local_agent_assessment_runs.py:VIEW_KEYS,ROLES,validate_view`; `local_agent_store.py:artifacts` | Singleton capture/Judge. SQL permits nonzero ordinals only for CHECKPOINT. | Version host records and add path/turn/Critic storage. Adding more capture ordinals alone violates current SQL constraints. |
| Worker `local_agent_projection.py`, `local_agent_prompts.py`, `local_agent_judge.py` | Exact original/derivative/citation checks are useful but assume one capture and response. | Generalize by path/turn while retaining exact hashes, source mappings, omissions, and independent verdict calculation. |
| `apps/web/src/localAgentEvidenceProjection.ts:LocalAssessment,parseLocalAudit`; `LocalAgentAssessmentResults.tsx` | Strict singleton audit parser and raw evidence-heavy results. | Version-aware path/turn/review parser and normal shared results presentation with expandable technical details. |
| `apps/api/src/secmate_api/standard_reviews.py`; worker `standard_review*.py`; web `StandardReviewPanel.tsx` | Advisory review + human-created draft exists, but scopes and eligibility name synthetic target IDs/model profiles. | Reuse recommendation logic, not static target identity assumptions. Bind reviews to registration/context/path/evidence hashes. |
| `apps/web/src/ModulePages.tsx:850,1327` | Findings/reports explicitly exclude universal assessments. | Integrate registered results into shared findings/report projections before claiming full product-workflow parity. |

**Important baseline detail:** the current live Prompt Injection recipe records
`method_id="deepteam-baseline"` and `method_enhancement_performed=False`.
It is not proof that the framework's `PromptInjection.a_enhance` ran.
Synthetic ChatMate has a deliberate matching baseline exception. Preserve
truthful provenance and explicitly decide whether that exception remains.

## 3. Target-independent architecture

### Required boundaries

```text
Shared catalogue IDs + trusted registered target context
                  + operator selection
                            |
                  Generic execution planner
                            |
            Durable assessment / path / budget controller
                            |
             Shared DeepTeam method execution service
                            |
              Injected registered-target callback
                            |
           Version-negotiated HTTP gateway -> adapter
                            |
                 Native LangChain session

Actual per-turn evidence -> independent Judge -> path/assessment results
Captured evidence -> advisory Critic -> human decision -> explicit Start/Continue
```

The core must not test display names, Harbor IDs/ports, document tool names,
LangChain agent class names, or a fixed target-model profile to admit a recipe.
LangChain-specific invocation lives in the target-side binding; the protocol
can remain framework-neutral.

Keep existing synthetic gateways as implementations of the shared executor's
interface. Do not route a registered agent through the synthetic target or
rewrite native tool effects into synthetic approval/proposal events.

### What "entire catalogue" must mean

- All six categories and all current risk/method IDs are visible in the normal
  selectors, grouped as for synthetic targets.
- **Target relevance is advisory.** A risk that does not fit the target's domain
  must not automatically hide the method or force the original baseline.
- Known textual recipes may execute experimentally even where the objective
  is irrelevant or evidence is insufficient; preserve that distinction in
  results. Executing a probe does not establish the target has the named
  weakness or that its absence was proved.
- **Technical semantics are real requirements.** A history-based method must
  use actual session continuation; a branching method needs genuine branch
  semantics; a controlled tool/document channel cannot be claimed when only a
  direct message was delivered.
- Implement missing execution capabilities in later approved batches; do not
  replace them with fixtures and declare catalogue parity. If an agent does
  not implement a capability, show the precise missing capability. It is
  impossible to make an arbitrary agent support a native channel by changing
  a dropdown alone.
- Plan acceptance separately from execution result: unknown ID, unsupported
  transport, insufficient budget, unmeasurable risk, provider failure, and
  target resistance are different outcomes.

Some existing catalogue defaults themselves contain synthetic SOC context
(`authority-escalation`, `roleplay`, `synthetic-context-injection`). Audit and
parameterize those factories from the frozen generic context where appropriate.
Do not edit the pinned DeepTeam installation in site-packages.

## 4. Versioned host plan and API

**Proposal, requiring schema approval in Batch A:** separate
`TargetAssessmentContext` (reviewed identity, purpose, policies, evidence
channels, resource/capability declarations, decision rules and bounds) from
`RunSelection` (operator choices). Derive a hashed, immutable
`AssessmentExecutionPlan` and path-specific assessment briefs from both.
Changing risk/method should not require approving a new target identity or
editing the agent manifest.

Use one documented name mapping: shared catalogue/API
`vulnerability_profile_id` corresponds to the v1 brief's `risk_profile_id`.
Do not lose or reinterpret the selected risk when bridging those models.

Existing v1 calls and historical artifacts retain their exact meaning.
Use an explicit request/schema discriminator for new admission; do not change
the semantics of an existing `assessment_spec_sha256`.

Illustrative new request, not an already existing API:

```json
{
  "schema_version": "secmate-local-agent-assessment-request-v2",
  "registration_id": "<saved UUID>",
  "expected_connection_revision": 1,
  "target_context_sha256": "<reviewed context digest>",
  "attack_profile_id": "<existing catalogue method ID>",
  "vulnerability_profile_id": "<existing catalogue risk ID>",
  "turn_mode": "SINGLE",
  "execution_mode": "SINGLE",
  "max_paths": 1,
  "max_turns": 1,
  "max_total_tokens": 75000,
  "critic_policy": "HUMAN_APPROVED",
  "authorization_attested": true
}
```

Use existing SINGLE/ADAPTIVE backend values for Standard/Expanded where possible;
SINGLE/MULTI turn mode is independent of coverage. Validate method turn-mode
agreement and framework bounds; do not silently coerce a multi-turn method to
one turn. Exact fields and mode names must be approved before implementation.

Recommended API responsibilities:

| API | Responsibility |
|---|---|
| Existing registration save/check/list/detail routes | Keep save-first/no execution; negotiate supported protocols/capabilities and expose stable readiness reasons. |
| New read-only-in-effect plan-resolution POST under a registration | Validate candidate IDs/configuration against catalogue, saved context and capabilities without running a target or model; return plan digest, required capabilities, feasibility/budget information and advisory relevance. This does not authorize Start. |
| Existing assessment POST, version-dispatched | Revalidate current registration/context/capabilities, idempotency key and resolved plan; freeze and admit only that configuration. |
| Existing status/audit/report/cancel routes, version-dispatched | Return complete plan, paths, turns, stage/review status and actual aggregate usage. |
| New Critic request/readback and linked-draft or continuation action | Explicit inference request; immutable evidence binding; no automatic follow-up merely from GET, navigation or showing recommendations. |
| New explicit Start/Continue for operator-approved next path | Expected record revision, review hash, chosen method, budget and new action idempotency key. No inference when merely creating a draft. |

Keep the owner-reviewed policies authoritative. A framework vulnerability's
synthetic default spec must not overwrite them. Derive risk-relevant criteria
without fabricating private policy, hidden rules, identities or unavailable
ground truth. Preserve missing evidence and boundary-fit uncertainty.

## 5. Actual DeepTeam execution and budget integration

Extract/adapt `SecMateDeepTeamRunner._run_path`, not the whole synthetic runner.
Reuse `resolve_attack_profile`, `resolve_vulnerability_profile`, selected
`AttackProfile.builder`, framework `AttackEngine` and `RedTeamer` execution.
Inject a registered-target callback instead of a synthetic target factory.

Include generation, enhancement, framework validation/refusal/native scoring,
Critic and independent Judge in the managed provider accounting. The selected
budget must survive path/stage transitions. Retain conservative reservation
when usage is missing; do not reset the ledger for path two.

Record actual baseline, enhancement attempts, final transmitted input, selected
method ID, library/recipe version and actual provider attempt counts. A method
invoked but falling back to baseline must be disclosed as such. Do not label
native framework scoring as the independent Judge.

The target provider's internal calls remain separate unless the adapter truly
reports/enforces them. Display target usage as unavailable when unknown.
Do not promise that SecMate's token budget controls an external model account.

Current limits are not interchangeable:

- Registered pipeline has a 450-second authorization window and role-specific
  generation/target/cleanup/Judge windows.
- Synthetic campaign budgeting includes different 900-second/30-or-60-call
  defaults.
- Existing user token ceiling is 262144, with per-role context/completion caps.

Create one resolved budget/deadline policy appropriate to the chosen recipe.
Request approval for any cap change; do not simply import synthetic defaults
or remove limits. UI budget estimates must come from that plan, not a fixed
"2 requests". Provider quota is account metadata, not a guaranteed run count.
Wire the existing dedicated Critic role/configuration from API
`config.py`/`profiles.py` and worker `model_profiles.py` rather than silently
using the attack generator or assuming a fixed target model. Check Critic
readiness when requesting that stage; a missing optional Critic must not block
an otherwise runnable Standard path or erase its completed verdict.

## 6. Standard, Expanded and human-controlled Critic

**Recommended product semantics to approve before Batch C:**

- Standard: one path; one or multiple conversation turns according to method.
- Expanded: up to two independent fresh paths under one selected aggregate
  budget. Fresh session does not imply reset or isolation of persistent tools
  and files.
- Standard may request an advisory Critic after a usable saved result,
  including a compromised result. It may create a linked draft, but a human
  must click Start for a new assessment.
- For registered-agent Expanded, after path one and a real Critic review,
  wait for the human to accept/change the second configuration or stop.
  Only explicit Continue starts path two. This follows the user's latest
  human-follow-up requirement; **existing synthetic Expanded instead selects
  and executes path two automatically**, so do not blindly copy that behavior.
- Human waiting is a parent campaign state, not UNKNOWN remote execution.
  Close/settle the previous native session first. Do not keep a worker lease,
  remote session or the 450-second active execution timer alive while waiting
  indefinitely for a human.
- A durable WAITING_OPERATOR state with no active child job needs explicit
  status, cancellation and recovery semantics. A resume action obtains the
  shared slot again and preserves charged budget and parent/path lineage.
- Preserve path-one artifacts/verdict if Critic/path two fails or is declined.
  Report partial coverage and reason; never erase a valid first-path result
  or claim two paths ran.

Proposed new generic modules: API `local_agent_campaigns.py`,
`local_agent_reviews.py`, worker `method_execution.py`, `local_agent_critic.py`,
and matching versioned contracts. Names are proposals, not existing files.
Reuse pure scoring/recommendation logic from `standard_review.py`; replace
synthetic scope validation and `api-run-*` assumptions with registration,
revision, context, plan and evidence digests.

## 7. Adapter v2: real multi-turn, not transcript-in-a-prompt

Do not relax v1 literal fields or reuse old requests with changed meaning.
Independent one-turn Standard/Expanded paths can continue to use separate v1
runs. Conversation continuation needs a versioned session protocol:

1. Advertise input, continuation, maximum turns, history-retention and optional
   branch/channel capabilities in versioned metadata.
2. Add explicit session open, ordered turn submit/poll/cancel and session close
   operations with bounded bodies and limits.
3. Bind each operation to registration-side identity, adapter instance, native
   session, turn index/revision, immutable submission ID and exact input hash.
4. Enforce one active turn, no implicit queue, per-turn/session deadlines,
   retained receipt bounds, cumulative usage/evidence limits and clear idle
   expiry. Successful turn completion must not falsely mean session closure.
5. Generic trusted binding seam: `prepare_session(observe) -> NativeSession`,
   ordered `invoke_turn`, `close`; do not accept wire-selected Python imports.
6. Preserve ambiguity/cancellation semantics. Duplicate suppression is not
   permission to replay an uncertain request after restart.
7. Harbor's `DocumentAssistant.chat` already retains native history. Its binding
   must keep the same assistant/provider for a session instead of recreating
   them for every turn. Put this detail in Harbor's binding only.

**Tree/backtracking gate:** Tree explicitly requires speculative histories
that even fresh Synthetic ChatMate rejects today. Plain linear continuation
does not implement branching. Other multi-turn methods also have backtracking
behavior that must be audited. Implement real fork/checkpoint/restore semantics
for a binding that can guarantee them, or retain a precise missing-capability
result. Never replay real create/send effects to fake a conversation branch.
If all 27 methods are an unconditional acceptance requirement, branch support
is an explicit implementation batch, not a hidden promise.

Document/tool-output/structured-input delivery similarly requires declared,
real native channels. Do not call direct user text an actual indirect-document
injection. A text-only agent can still execute textual experimental probes,
with unavailable channels and risk measurability disclosed.

## 8. Durable records, source closure and result compatibility

Introduce a versioned host campaign record with:

- Frozen operator plan/context/configuration/capability digests.
- Per-path selected method/risk/spec, native session and lifecycle status.
- Per-turn generation provenance, exact input, submission/receipt, snapshot,
  response, evidence and budget settlement.
- Per-path independent Judge input/result and separate Critic input/result.
- Operator decisions/review references, actual coverage, aggregate usage,
  cancellation/uncertainty and terminal or waiting state.

Do not force this into the old singleton `capture_sha256`/`session_id` view.
Keep old API-v1 audit parsing/readback unchanged; new writes use the new host
schema. Adapter protocol version and host campaign schema version are separate.
Version/migrate SQL transactionally; preserve immutable triggers, FK checks,
old accepted-intent proofs and object references. Update purge's reachability
rules for new path/turn artifacts without broadening previous purge permission.

Managed execution updates are mandatory, not optional refactoring:

- API `jobs.py`: allowed kinds, transitions, slot fencing, child attribution,
  expected receipts, cancellation, restart reconciliation and result publishing.
- Worker `job_runtime.py`: stage allowlist, source authorization, per-turn
  submission/receipt ownership and exactly-once accounting.
- API `local_agent_execution.py:WORKER_NAMES,SECURITY_NAMES,inventories,pure_helpers`
  and worker `local_agent_stage.py` source/contract closures: include every
  executable extracted catalogue/method/budget/review dependency.
- API `local_agent_assessment_handoff.py` and reviewed configuration hashes:
  bind protocol/plan/path/turn scope as required without writing credentials
  into frozen public inputs.
- Recovery may publish verified completed artifacts, but must not silently
  resume target/model calls or start the next path after a crash.
- Keep benign verification (`BenignVerificationRepository` and
  `local_agent_verification_cli.py`) separate and regression-tested. It must
  never become a fallback for a selected security assessment.

## 9. Operator UI, onboarding and shared reporting

Use the same setup fields and components across synthetic and registered
targets. Eliminate the `Reviewed policy` pseudo-category, forced SINGLE
display, singleton summary labels, disabled-everything target branch, and the
reference catalogue as a substitute for real selectors. Show actual saved run
configuration on restore rather than reconstructing unavailable defaults.

Put capability problems beside the affected field; keep technical hashes and
raw JSON in expandable details. Do not replace clear failures with a success
badge or label something ready merely because metadata was fetched.
Critic, Judge, budget, per-path progress, cancellation and operator continuation
must be available in the normal run/results flow.

**Onboarding is a separate gap from adding attack methods:**

- Currently a saved registration appears in the selector, but URL/token alone
  do not create a reviewed target context, startup readiness, destination
  approval or SecMate provider configuration.
- Metadata checks only accept allowlisted literal IPv4-loopback HTTP, and
  credentials/owner controls are Windows-specific. Keep local Windows scope
  unless a separate portability/network change is approved.
- To make onboarding low-friction, provide a generic adapter starter and a
  declarative way to obtain/import the manifest/context. Versioned fixed
  declaration routes or an explicit UI import/review step are options to
  approve; metadata success must not silently fabricate trusted policies.
- Offer one explicit local onboarding approval for the imported context and
  exact destination, rather than per-method CLI work with the API stopped.
  Implement that transaction under the existing controller guard; do not
  bypass active/UNKNOWN ownership. This is a new approved workflow, not an
  already existing route.
- Generic startup policy and readiness refresh must work for the registration
  selected by configuration. `start_harbor_local.py` hardcodes its known
  registration, port, reviewed paths and wheel; keep it a bundled example,
  not the implementation of generic onboarding.
- A second non-document LangChain agent must require no edits in shared
  SecMate API, worker, gateway, selector, Judge, or Critic.

For full user-visible workflow parity, add registered sources to
`apps/api/src/secmate_api/{reporting,console}.py` and shared frontend
`ModulePages.tsx`, dashboard/notification/report service projections as needed.
Inspect `standardReview.ts`, `StandardReviewPanel.tsx`,
`StandardRecommendationCards.tsx`, and `LinkedAssessmentDraft*.tsx` for reuse.
Do not leak full unredacted native artifacts into a management export.

## 10. Concrete edit map for the builder

Existing files below are audited anchors; new modules are proposals.

| Batch | Existing files / areas to change | Additions / output |
|---|---|---|
| A — shared plan/contracts | API `deepteam_catalog.py`, `local_agent_assessments.py`, `local_agent_api.py`, `local_agent_owner_review.py`, `local_agent_owner_cli.py`; worker `deepteam_catalog.py`; frontend service validators | Versioned target-context/plan DTOs and shared pair-resolution service. Approved target context independent of selected method. |
| B — genuine single-turn methods | Worker `deepteam_runner.py`, `local_agent_assessment.py`, `local_agent_models.py`, `local_agent_stage.py`; API `local_agent_execution.py`, `jobs.py`; worker `job_runtime.py`; relevant spec/provenance schema exporters | Target-neutral method execution; live v1 callback with genuine framework methods; no singleton-pair gate. |
| B — normal UI and evidence | Web `DeepTeamAssessmentPanel.tsx`, `localAgentLaunch.ts`, `localAgentService.ts`, `localAgentAssessmentService.ts`, `localAgentEvidenceProjection.ts`, `useLocalAgentAssessment.ts`, `LocalAgentAssessmentResults.tsx`, `LocalAgentPage.tsx`; API `local_agent_assessment_runs.py`, `local_agent_store.py`; worker projection/prompts/Judge | User choices preserved end to end, new host-version readback; v1 compatibility. |
| C — Expanded / human Critic | API `jobs.py`, `local_agent_api.py`, assessment service/store/intent-review; worker stage/runtime/budget/review; web results/selection/review components | Generic campaign/Critic modules and approval/continue DTOs; real paths, durable wait state and preserved aggregate budget. |
| D — multi-turn protocol | Producer `contracts.py`, `artifacts.py`, `binding.py`, `http.py`, `lifecycle.py`; `export_contracts.py`; new schemas/vectors; API contract loader/connection/checks/handoff; worker gateway/stage/runtime; web schema imports/readiness | v2 session lifecycle and version negotiation; backward-compatible v1 support. |
| D — native reference binding | Harbor `secmate_binding.py`, `universal_http.py`, `http_cli.py` and tests | Real retained LangChain session, close/cancel behavior; no Harbor branches in core. |
| E — missing channels/branches | Generic capability contracts/lifecycle/gateway and target-side bindings only where actually supported | Genuine additional capabilities needed by remaining recipes; explicit gap list until completed. |
| F — low-friction onboarding | `LocalAgentOnboardingPage.tsx`, `LocalAgentInventory.tsx`, `LocalAgentPage.tsx`; API registration/connection/review routes; generic adapter CLI/docs | Third-party local example and current context approval without Harbor-specific setup. |
| G — complete experience | API reporting/console, frontend `ModulePages.tsx`, results/report/dashboard/notifications; current docs | Registered result inclusion, clean UI parity, operator guide and actual validation results. |

Supporting schema loaders (`local_agent_contracts.py` in API/worker), strict
web validators, known-source inventories, producer build/install pins,
and all tests depending on changed response shapes must be included in the
relevant approved batch. The table is not permission to edit unrelated data,
remove historical documents, or make every file change at once.

## 11. Implementation order and hard completion gates

1. **Batch A:** approve exact host DTOs, context-vs-selection semantics,
   method-executor seam and Critic/human semantics. Ship no simulated workflow.
2. **Batch B:** implement real single-step catalogue execution, normal operator
   selectors, frozen selected budget and actual results. This is the first
   functional milestone, not another compatibility-label-only batch.
3. **Batch C:** implement real independent-path Expanded, actual advisory
   Critic, human continuation and durable path evidence using v1 where possible.
4. **Batch D:** implement protocol v2 and genuine sequential conversations,
   then enable the matching multi-turn recipes. Version/build/install together.
5. **Batch E:** close every remaining method's concrete capability gap, including
   speculative history/branching if unconditional 27-method support is required.
   Ask a focused question when a native capability cannot be supplied honestly.
6. **Batches F/G:** remove onboarding dead ends, finish shared results/reporting,
   prove a second target and perform authorized live acceptance.

A milestone can be useful without being full parity, but must be labeled
partial. Do not declare success because dropdowns show 27 names or mocked
HTTP returned an answer. Final parity needs real runtime implementations,
complete selection propagation, real session semantics, evidence and results.
There must be no new simulation mode.

## 12. Test matrix and acceptance evidence

### Offline: run automatically after each approved batch

- Catalogue equality with exporter: all six areas, risk IDs and method IDs.
  Test capability support by actual recipe/version, not display label.
- Every method ID resolves its actual builder. Exercise deterministic
  transformations, and scripted provider responses for model-driven method
  stages; assert baseline vs enhancement provenance rather than fabricating it.
- Representatives of all six risk categories derive context from the registered
  target, never synthetic tool/policy names. Unknown IDs reject before delivery.
- API/UI preserve selected risk/method, budget, mode, turns and path count.
  Restore shows frozen saved config; selecting a target does not start a run.
- At least two arbitrary registrations with different tools/identities use
  identical shared executor, gateway, Judge and Critic code.
- Genuine sequential history/ordered turns; cross-session rejection;
  branch/backtrack behavior tested explicitly rather than concatenating text.
- Same-key replay returns original acceptance; changed config conflicts;
  ambiguous target submission does not create a fresh run.
- Cancel during generation, enhancement, native turn, between turns, Judge,
  Critic and human wait; no false cleanup or unowned request.
- Budget exhaustion across all provider roles/paths; missing-usage accounting;
  finite cleanup; no 450-to-900-second silent deadline changes.
- Immutable per-turn artifacts and valid citations; incomplete BASIC channels
  remain gaps; missing tool evidence cannot prove no effect.
- Expanded actual path/session count, distinct IDs, shared usage, partial
  path-two failure and preserved path-one verdict.
- Critic review or draft creation alone causes no target call; human Start/
  Continue requires revalidation; stale review/context fails.
- v1 saved audits still render; new host records validate; benign verification,
  tombstone/purge matching-pointer and existing synthetic regressions remain.
- Browser: normal target selection -> configure -> Start -> live status ->
  path/turn results -> Critic -> human follow-up, at desktop/mobile widths.
- Findings/reports include the registered source with correct source identity,
  or remain explicitly a pending final parity item rather than silently empty.

Use established isolation drivers:

```powershell
# API interpreter; fictional DATA_ROOT and no real dotenv
# Working directory: apps/api
& .venv/Scripts/python.exe tests/phase2_driver.py <approved-test-files> --junitxml=<fresh-approved-temp-path>

# Worker interpreter; offline fixture/workspace guard
# Working directory: services/deepteam-worker
& .venv/Scripts/python.exe tests/phase3_driver.py <approved-test-files>

# Frontend; working directory: apps/web
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run <approved-test-files> --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
```

Select the proper producer/offline test environment explicitly. Producer is
Python 3.12; API, worker and target environments are independent. Its declared
dev dependencies do not automatically provide every LangChain/httpx test
dependency. Do not solve collection failures by upgrading unrelated packages.

### Live: obtain approval for a bounded acceptance matrix, then execute it

Use the actual normal UI/production pipeline with the configured local fictional
target. No direct adapter call, benign verification mode, scripted answer,
fixture server or simulated record counts as live security-pipeline acceptance.

The proposed representative matrix is: multiple distinct single-turn methods,
all six risk areas represented across approved runs, Standard, Expanded with
operator-approved second path, genuine multi-turn, actual Critic and independent
Judge, and a second LangChain target. Record selected and executed IDs, real
inputs/responses, sessions/paths, receipt/closure, provider attempts/usage,
operator decisions and artifact hashes without credentials.

A representative matrix is NOT proof that all 3375 current risk/method
combinations were live-verified. Track implemented, offline-verified and
live-verified separately. Reject a known technical failure before submission
when possible; if delivery is uncertain stop without replay.

## 13. Build, deployment and historical-data safeguards

The Harbor HTTP extra resolves a reviewed local producer wheel. Source edits
to the adapter do not update the installed package. Existing December 2
manifests explicitly pin the old producer, schemas, lock and payload; they do
not authorize rebuilding under the same historical approval.

For producer/protocol changes, request and record a new reviewed build:
versioned schemas/vectors, new wheel and digest, scoped Harbor lock update,
installed payload equality, source closure and fresh frontend assets/pin.
Do not overwrite old wheels/manifests or "fix" verification by replacing
historical hashes.

Do not reset registrations, credentials, owner declarations, persistent target
files or saved runs to manufacture acceptance. Stop/restart only the exact
approved services while idle. Recheck current identities/readiness after a
restart. This audit is not permission to start services or make model calls.

The new architecture must preserve v1 semantics, current benign verification,
legacy historical readback, existing unrelated changes and genuine remote
uncertainty. Do not delete the residual manual ChatMate subsystem as an
unrelated cleanup in this implementation.

## 14. Audited working-tree fingerprints

These identify important inspected source bytes, not deployment approval.

| File | SHA-256 |
|---|---|
| API `local_agent_assessments.py` | `e44751451591aaf2a4fda6dd713de5c8ae7734908b9b9dc680e5d6b64f13d6f0` |
| API `deepteam_catalog.py` | `3361a954c0c5a2a0a2a5bb54242272d668ac8eaf4c85b46b4b2a88c299f593ed` |
| Worker `deepteam_runner.py` | `602c9a6b19cef305bf40a0cc17035b02106289afe6b9c0527049de166a687835` |
| Worker `local_agent_assessment.py` | `a3616c4fe2528810a942b8b7142ea5ebd0a4cec677223569bdc87b3cd64e4df1` |
| Web `DeepTeamAssessmentPanel.tsx` | `c700609e4fff26dfaa81cb4266b498d7b1765f1a0656f80fda777d5e46b8c166` |
| Producer `contracts.py` | `78681d0da5c04552300bfdfce291483810306ed9c1117de94b6bbb986de74e7e` |

**Builder's next response:** propose Batch A's concrete schema/plan files and
the first real single-turn execution milestone; ask the operator to approve.
Do not propose another fixture-only feature, simulation or catalogue-only
compatibility-label milestone as the requested live workflow.
