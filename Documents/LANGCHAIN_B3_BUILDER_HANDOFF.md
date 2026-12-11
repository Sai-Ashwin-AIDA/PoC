# B3 builder handoff — real registered-agent operator workflow

Date: 2026-12-09. Status: next implementation scope; not a deployment report.

## Read this first

B2 passed its **revised offline/runtime** acceptance goal. Do not restart B2,
build another simulation, or infer that the deployed UI already uses v2.

Read, in this order:

1. This handoff.
2. `Documents/LANGCHAIN_B2_SUPPORTED_MATRIX.md` — exact execution evidence and exclusions.
3. Latest completed B2 entries in `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`.
4. `Documents/LANGCHAIN_REGISTERED_AGENT_REDTEAM_BLUEPRINT.md` — architecture;
   later explicit scope decisions in the audit override its earlier all-methods goal.
5. The actual contracts and source. Documentation is not proof of installed/runtime state.

Work in `C:\Users\SaiAshwinPadmanaba\PoC`. Preserve all existing uncommitted
work. No reset, deletion of old data, staging, commit or push is authorized.

## Accepted B2 state

- 12 single-turn method implementations and four linear multi-turn implementations
  verified against **both document and counter bindings**, through shared code.
- Final worker evidence comprises R13's 32 selected-pair cases plus R14's remaining
  139 checks: 171 checks total. These were split final-source checks, not a claim
  that an earlier interrupted all-in-one run succeeded.
- API 195 passed, post-flag compatibility 148 passed, producer 116 passed,
  as recorded in the completed B2 report. Do not add overlapping counts together.
- Provider responses were scripted. Native sessions, tools, managed process
  authorization, receipts, budgets, history, Judge-role artifacts and publication
  were exercised. This is not live model-provider acceptance.
- Recipe flags are enabled in the native-v2 descriptor only for the accepted
  implementations. The older planning-only projection remains disabled.
- No public dispatcher, deployed v2 UI, adapter installation, operational store
  initialization or live verification was activated by B2.
- Standard can use one or multiple turns; coverage and turn mode are independent.
- Expanded and actual Critic execution are still unactivated runtime foundations.
- Tree and ten uncertified methods remain disabled. Completing every method is
  **not required** for this sprint; broad genuine support and target independence are.

The matrix contains representative risk/method pairs spanning all six risk
areas, not certification of every risk/method combination on every agent.

## B3 outcome

Implement the normal **source-level v2 application workflow**:

registered adapter -> verified context/capabilities -> select risk/method and
finite budget -> Standard or Expanded -> real runtime dispatch -> saved paths,
turns and independent Judge -> advisory Critic -> human-approved continuation.

Build public routes/components in source and test them in isolated application
instances. Installation, replacing the running stack and live verification
remain separately approved operational gates.

No preview mode, canned results, adapter-direct request masquerading as full
assessment acceptance, or frontend-only enablement.

## Non-negotiable behavior

1. Use B2's executor/gateway/session/accounting/publication implementation.
   Do not create a second executor in React or the API process.
2. Catalogue and plan capability data drive selection. No Harbor name, port,
   registration UUID, tool-name or target-model branches in shared code.
3. Risk relevance is advisory; actual channel/session/resource requirements
   and recipe implementation status determine technical feasibility.
4. Keep all six areas and catalogue descriptions accessible. Enable only
   method implementations supported by the current v2 descriptor and resolved
   plan. Distinguish not implemented, technically unsupported and not yet
   verified. Do not hardcode the 32 fixture pairs as a new target allowlist.
5. Preserve actual selected IDs, context/manifest/configuration/plan hashes,
   budget, turns, coverage and recipe version from Start through saved restore.
6. No silent baseline substitution; retain actual enhancer attempts/fallbacks.
7. Real Critic and independent Judge are distinct stages and results.
8. A human chooses and starts any Critic-driven follow-up. Merely reading a
   recommendation or creating a draft cannot generate/deliver a target request.
9. Expanded uses independent fresh sessions, not reset tool effects. Preserve
   path-one evidence if path two is declined, unavailable, cancelled or fails.
10. Recovery never automatically replays UNKNOWN native delivery.
11. No v1 runtime/readback compatibility is required by the operator's breaking
   cutover decision. Preserve legacy bytes until separately approved cleanup.
   Do not spend B3 restoring obsolete execution routes.

## Proposed work sequence

Ask for approval of a concrete B3 file list and any schema changes before edits.
Within that approved scope, continue implementation and offline checks without
stopping after every small subtask.

### B3.1 Public v2 application integration

- Resolve the dormant/native-v2 descriptor distinction explicitly; use the
  accepted executable descriptor without widening unaccepted recipe flags.
- Wire registration/context/plan/readiness and assessment Start/status/audit/
  cancellation to the actual managed v2 runtime.
- Revalidate plan/context/revision/capabilities on Start. Keep idempotency,
  source authorization, credential handoff and shared ownership intact.
- Restore/read the published parent Assessment, not test-only child artifacts.
- Provide actionable readiness reasons. URL/token alone cannot supply missing
  native capabilities, provider configuration or trusted policy declarations.
- Do not make a generic agent depend on the hardcoded Harbor demo launcher.

Inspect API `main.py`, `local_agent_api.py`, `local_agent_plans.py`,
`local_agent_campaigns.py`, `local_agent_v2_execution.py`,
`local_agent_v2_store.py`, `local_agent_v2_publication.py`,
`local_agent_v2_validation.py`, `local_agent_v2_handoff.py`,
`local_agent_v2_managed_recovery.py`, `jobs.py`, source inventories, and the
actual v2 worker modules. Some integration modules may be needed; name them
as proposed additions rather than assuming they already exist.

### B3.2 Shared setup, progress and results

Inspect web `DeepTeamAssessmentPanel.tsx`, `localAgentPlanService.ts`,
`localAgentV2Contracts.ts`, `localAgentService.ts`, `localAgentLaunch.ts`,
`localAgentAssessmentService.ts`, `localAgentEvidenceProjection.ts`,
`useLocalAgentAssessment.ts`, `LocalAgentAssessmentResults.tsx`,
`LocalAgentOnboardingPage.tsx`, `LocalAgentPage.tsx`, `assessmentSession.ts`
and shared result/review components.

- Remove registered singleton/category/Standard-only UI restrictions where
  the actual v2 plan supports the user's selection.
- Show proper catalogue names, grouped by the six actual categories.
- Turn mode follows genuine selected method semantics; don't present MULTI
  as several unrelated fresh requests.
- Show actual progress, paths, native turns/sessions, usage, independent verdicts,
  cancellations, partial results and human-wait status.
- Preserve selected plan and record revision through reload/navigation.
- Put technical JSON/hashes under details, not new Harbor-only panels.
- Use honest plan-derived capacity estimates. Account quota is not a guaranteed
  number of remaining assessments; unknown target usage remains unknown.

### B3.3 Expanded, Critic and human decisions

- Standard: one real path; optional explicit Critic review afterward.
- Expanded: up to two real independent paths; generate a real advisory review,
  then require explicit operator approval/configuration before path two.
- Review/draft creation is not permission to deliver.
- Add revisioned, idempotent Continue/Start actions bound to actual saved
  evidence, review and remaining budget. A stale recommendation must not run.
- WAITING_OPERATOR must be durable with native resources settled and no active
  worker slot held indefinitely. Waiting neither consumes nor replenishes the
  aggregate active-time grant. Reacquire current execution ownership on Continue.
- Keep completed first-path verdicts even if the review or second path fails.
- Scope Critic instructions to frozen trusted target policies and actual evidence.
  Do not import synthetic fixed target-model/scope checks unchanged.

Reuse pure review logic and shared presentation from `standard_reviews.py`,
worker `standard_review*.py`, `StandardReviewPanel.tsx` and recommendation/draft
components as applicable; replace their static synthetic identities.

### B3.4 Reporting and normal navigation

Inspect `ModulePages.tsx`, API `reporting.py`/`console.py`, report/dashboard/
notification projections and saved-run references.
Registered results must not disappear from history/reporting while the UI
claims parity. Prevent cross-protocol ID routing and stale-pointer replacement.
Any reporting item left out must be explicitly recorded as incomplete.

## Tests and acceptance

Use established isolated API/worker/producer drivers and fresh temporary stores.
No real dotenv/provider keys or operational data during offline test collection.
Use the exact commands/environments from the accepted B2 audit as the baseline.

Required B3 checks:

- Real production route composition -> managed worker -> native binding -> Judge
  -> published parent -> UI readback, with scripted providers and both bindings.
- Selected method/risk/budget/turn mode/coverage preserved end to end and on reload.
- Supported methods execute; disabled methods cannot be invoked by forging a
  request. Unknown IDs, stale plans and missing technical capabilities reject.
- Standard plus real sequential history; Expanded with distinct sessions.
- Real Critic inference path tested offline at provider boundary; advisory
  display/draft creates no target work; explicit Continue starts only approved work.
- Shared budgets across paths/reviews, wait/resume, cancellation and UNKNOWN
  behavior; partial second-path failure retains first-path evidence.
- Normal browser interaction at desktop/mobile widths in isolated test instances.
- Relevant API/worker/producer/frontend regressions, TypeScript and isolated build.
- Final-source checks after the last code/recipe change; don't cite earlier
  green runs as covering later source changes.

Offline mocks are legitimate tests, not a new user-facing simulation feature.
Public route tests and real managed child processes are necessary; proving each
module separately is not enough.

## Limits and exclusions

Use approved B1/B2 limits, including aggregate tokens/calls and 450 active
seconds, with actual lower binding/operator bounds. The matrix documents the
current defaults. No hidden grant reset, limit increase, method truncation or
automatic target replay. Tree remains excluded; do not add branching in B3.

Do not rebuild/install the adapter, replace services, import credentials,
initialize/convert operational stores, delete legacy data or make live/model
calls without a separate approval. Effective running DATA_ROOT, process
identities and current ownership must be verified at operational cutover.

## Logging and final report

Append dated changes, commands, failures/fixes, tests and open gaps to
`Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`.
Update the supported matrix only when evidence changes; do not promote offline
certification into live verification.

Distinguish:
1. implemented and offline-tested source;
2. available through isolated public-route/UI tests;
3. installed/deployed locally;
4. live-verified with actual model providers.

Stop after B3 acceptance and propose the exact artifact/install, enrollment,
cutover and bounded live-verification actions for separate approval.
