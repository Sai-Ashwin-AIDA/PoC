# B3 implementation blueprint — public v2 operator workflow

Date: 2026-12-10.
Status: implementation brief incorporating the builder's proposed audit/scope
and additional review; not evidence of implemented or deployed B3.

## 1. Scope and authority

Implement the real public registered-agent workflow over the accepted B2
runtime. Preserve all existing unrelated uncommitted work, including deleted
and untracked files. Do not restore obsolete registered v1 execution/readback,
create another executor, or substitute simulated results.

Read this document, `LANGCHAIN_B3_BUILDER_HANDOFF.md`,
`LANGCHAIN_B2_SUPPORTED_MATRIX.md`, the latest
`LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` entries, and the actual contracts/source.
Use this document for B3-specific refinements; retain the broader architecture
in `LANGCHAIN_REGISTERED_AGENT_REDTEAM_BLUEPRINT.md`.

Before editing implementation files, ask the operator to approve the concrete
file list, source-store revision 203, public action semantics and sequence below.
Once approved, continue routine implementation/testing without repeated
subtask approval requests. Ask before contract deviations, extra scope,
resource increases, installation, service replacement, operational data changes
or live/model calls.

## 2. Verified baseline versus builder proposal

Source spot-checks for this brief confirmed:

- `local_agent_v2_store.py` currently creates and checks SQLite
  `user_version=202`; 203 is a proposed source change, not an installed migration.
- `local_agent_host_contracts.py` already defines WAITING_OPERATOR and the
  Critic, draft, Continue and decision DTOs. Their existence is not implemented
  public routing or complete action validation.
- The B2 matrix records 16 certified methods, both bindings, 171 worker checks
  split between R13/R14, 195 API checks, 148 post-flag checks, and 116 producer
  checks. These are historical offline evidence, not rerun for this document.
- The matrix explicitly excludes public activation, Expanded/Critic execution,
  installation and live verification. Tree and ten uncertified methods stay off.

The detailed file list and execution proposal below came from the new builder's
read-only review. This brief does not independently claim every proposed file
has been audited or every proposed change is already necessary.

## 3. Intended operator experience

Register compatible adapter -> verify connection/context/readiness -> select
target -> choose a supported catalogue risk/method, budget, turn configuration
and Standard/Expanded -> Start -> observe real path/turn progress -> inspect
native evidence and independent Judge -> optionally request Critic guidance ->
explicitly choose and authorize a follow-up.

All six risk categories remain accessible. Relevance is advisory; real
capability/resource requirements and implemented recipe status govern execution.
Do not certify all combinations from representative B2 pairs, or turn those
fixture pairs into a target-specific allowlist.

Keep shared code independent of agent name, tool names, registration UUID,
port and target model. Distinct bindings supply native behavior. No additional
wire expansion is needed for accepted SINGLE/linear MULTI recipes.

## 4. Public contracts and actions

Retain `/api/v1/local-agent-*` as the HTTP namespace. That URL segment is not
the registered adapter protocol version. Dispatch by approved host-v2 schema
discriminator and kind; do not resurrect old execution behavior.

Activate and strictly validate existing DTOs:
`RunSelection`, `ExecutionPlan`, `StartRequestV2`, `StartAccepted`,
`Assessment`, `PathHead`, `BudgetState`, `CriticRequest`, `CriticResult`,
`LinkedDraftRequest`, `LinkedDraft`, `ContinueRequest`, `OperatorDecision`.

| Action | Required behavior |
|---|---|
| POST `/api/v1/local-agent-assessments` | Revalidate frozen selection/context/plan and current readiness; admit through B2 managed execution. |
| GET/list/audit/report routes | Read and independently validate published parent and path evidence; no execution from reads. |
| Cancellation | Correct handling during active stages and operator wait; no false remote closure. |
| POST `/{id}/critic-review` | Explicit dedicated Critic inference against saved evidence and trusted policy. |
| GET `/{id}/critic-review` | Saved readback only. |
| POST `/{id}/linked-drafts` | Create a bounded recommendation-derived configuration; no inference or target delivery. |
| POST `/{id}/continue` | Explicit operator decision; validate revisions, review/evidence and remaining budget; acquire current owner before dispatch. |

Use local write confirmation and distinct action idempotency keys. Require the
record/budget revisions and immutable evidence hashes relevant to each action.
Document exact endpoint request/response DTOs, status codes and rejection codes.
Do not add undocumented required fields solely in a handler.

### Additional action review requirements

- Replaying a previously accepted identical action must return its immutable
  acceptance before stale-current-revision checks. Changed body under the same
  key conflicts. A fresh key against a stale revision rejects.
- Authorization, body hash, action identity, accepted receipt, state transition
  and dispatch ownership must agree. GET/replay must never repeat inference.
- Draft approval is not Start approval. Continue cannot change target identity,
  context, selected risk, or budget implicitly. Define permitted edits and
  re-plan/reapproval behavior explicitly.
- Do not treat a successful status observation as verified published evidence.

## 5. Campaign persistence and execution epochs

Advance the source-level campaign store to revision 203 for public heads,
accepted actions, operator decisions, path/review/draft references and
execution epochs under one aggregate budget.

- Implement using fresh isolated stores for B3 tests.
- Opening a version-202 operational store must fail clearly rather than silently
  modify it, initialize over it, or pretend it is empty. A migration or explicit
  new-store cutover remains separately approved.
- If isolated tests need a 202->203 converter, isolate it, prove transactions and
  rollback, and never invoke it automatically on operational startup.
- Preserve foreign keys, append-only evidence, hashes, fenced writes and
  cancellation/recovery invariants.
- Parent status/revision changes must not rewrite completed path artifacts.
- Standard's completed result remains successful evidence if an optional Critic
  later fails. Store its advisory/action state separately from the verdict.
- Preserve the exact remaining token/call/active-time budget between epochs.
  Human waiting consumes no active grant and creates no replenishment.
- WAITING_OPERATOR means prior native resources are settled and no worker/global
  execution slot is held indefinitely. Reacquire/revalidate on Continue.
- Recover publication from verified artifacts only. Do not resume native turns,
  generate new attacks, or execute a second path from restart recovery.

## 6. Standard, Expanded and advisory Critic

Standard: one path using the selected SINGLE or supported linear MULTI method.
Completed usable evidence can receive an optional explicit Critic review.

Expanded: first path executes and settles, real Critic may run, and the parent
waits durably for the operator. Only explicit Continue launches the second
fresh independent path. STOP records partial coverage without target work.
Fresh session does not imply reset filesystem/tool effects.

Use a dedicated managed Critic role and freeze its actual source evidence,
trusted policy, allowed methods, configuration and budget. Account for every
provider attempt. Validate recommendation IDs and citations without repair or
silently selecting a different method.

Define missing Critic configuration, unusable evidence, review failure and
insufficient remaining budget explicitly. None may erase path-one results.
Unknown native execution remains UNCERTAIN, not WAITING_OPERATOR.

## 7. Implementation file map

Paths below are repository-relative. Expand “relevant components” to exact
files when requesting approval; this is not permission for arbitrary edits.

### API — modify

Under `apps/api/src/secmate_api/`:
`main.py`, `local_agent_api.py`, `local_agent_assessments.py`,
`local_agent_campaigns.py`, `local_agent_plans.py`,
`local_agent_host_contracts.py`, `local_agent_v2_store.py`,
`local_agent_v2_execution.py`, `local_agent_v2_publication.py`,
`local_agent_v2_handoff.py`, `local_agent_v2_managed_recovery.py`,
`local_agent_v2_validation.py`, `local_agent_execution.py`, `jobs.py`,
`reporting.py`, `console.py`.

Add `local_agent_v2_service.py` for public composition,
`local_agent_reviews.py` for review/draft/decision validation, and
`local_agent_v2_reporting.py` for verified protocol-qualified projections.

### Worker — modify

Under `services/deepteam-worker/src/secmate_worker/`:
`local_agent_v2_managed.py`, `local_agent_v2_assessment.py`,
`local_agent_v2_stage.py`, `local_agent_v2_inventory.py`,
`local_agent_v2_projection.py`, `job_runtime.py`, `model_profiles.py`,
`standard_review.py`, `standard_review_contracts.py`.
Add `local_agent_v2_critic.py` for actual dedicated Critic inference.

B2 `method_execution.py`, gateway, native sessions and independent Judge remain
the runtime path. Extend source inventories for new executable dependencies;
do not weaken source/receipt verification to make integration pass.

### Web — modify

Under `apps/web/src/`:
`DeepTeamAssessmentPanel.tsx`, `localAgentPlanService.ts`,
`localAgentV2Contracts.ts`, `localAgentService.ts`, `localAgentLaunch.ts`,
`localAgentAssessmentService.ts`, `localAgentEvidenceProjection.ts`,
`useLocalAgentAssessment.ts`, `LocalAgentAssessmentResults.tsx`,
`LocalAgentOnboardingPage.tsx`, `LocalAgentPage.tsx`,
`assessmentSession.ts`, `ModulePages.tsx`, `StandardReviewPanel.tsx`.
Name necessary shared recommendation/draft components explicitly.
Use `styles.css` only for necessary responsive presentation.

Keep selected configuration on refresh; a late response for another target
must not replace it. No singleton `Reviewed policy` substitute, hidden forced
Standard mode, separate simulation workflow, or new Harbor-only results panel.
Keep technical details expandable and report actual capacity/unknown usage.

### Generated contracts

`contracts/secmate-local-agent-host-v2/{host.schema.json,fixtures/conformance.json,README.md}`.
Change the source exporter first, regenerate deterministically, and verify
API/worker/web schema parity. Ask before materially changing approved DTO semantics.

### Tests

Add/extend API `test_local_agent_v2_public_api.py`,
`test_local_agent_v2_campaigns.py`, `test_local_agent_v2_reviews.py`,
`test_local_agent_v2_reporting.py`, plus ownership/store/handoff/recovery tests.
Worker `test_local_agent_v2_critic.py` and existing managed/end-to-end/deadline/
dependency/method checks. Web `localAgentV2Workflow.test.tsx` plus plan,
contract, launch, native-pipeline, page, pointer and reporting tests.

## 8. Execution sequence and acceptance

1. Capture preservation baseline and approved scope in the results log.
2. Resolve executable descriptor/planning integration for the accepted 16 recipes.
3. Implement revision-203 persistence and atomic idempotent actions.
4. Wire public Start to actual B2 managed child execution and verified publication.
5. Implement version-aware parent/path/turn/status/audit and cancellation.
6. Implement dedicated Critic, drafts, decisions, wait/STOP/Continue and budgets.
7. Integrate normal setup/results/restore and protocol-safe reporting/navigation.
8. Test failure/recovery at each new boundary, then final-source full regressions.
9. Perform isolated desktop/mobile browser integration with both bindings.
10. Record source/offline acceptance and separately propose artifact/install/
    enrollment/cutover/live verification. Do not perform those operations in B3.

Required proof is public route -> managed worker -> native binding -> saved
evidence -> independent Judge -> verified parent -> browser rendering. Separate
unit successes are not this proof. Offline scripted providers are test tools,
not a user-facing simulation feature.

Check concurrent/duplicate actions, lost acknowledgments, stale plans/reviews,
context changes, budget exhaustion, cancellation during Judge/Critic/wait, STOP
without delivery, partial second-path failure, and restart while awaiting a
human. Verify two agents use the same implementation without identity branches.

Run focused checks during implementation; after final edits run relevant full
API/worker/producer/frontend regressions, TypeScript and isolated build.
Use established sandbox drivers; never collect against real dotenv/data roots.
Do not duplicate active long-running test commands. Capture eventual completion
and record failed/interrupted rounds honestly.

## 9. Mandatory implementation results and B1/B2 change tracking

Create **`Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` at implementation
start**, not just at the final response. Keep it current after every logical
batch/checkpoint and finalize it when B3 ends.

Include:

- Scope approval, date, branch/HEAD and dirty-tree baseline.
- Current status: partial, blocked, source/offline accepted, or deployed/live
  (the latter cannot be claimed under current approval).
- A changed-file ledger: path, added/modified/deleted, purpose, prior owner
  batch (B1/B2/B3/shared), contract/store impact and regression checks.
- **For every B3 edit to B1/B2 code:** previous behavior/invariant, exact new
  behavior, reason, affected callers/schema/generated artifacts and tests
  proving retained invariants. Record whether B2 evidence is still applicable
  or has been superseded by a new final-source check.
- A contract/API/store change ledger including revision 202->203 semantics,
  action validation, generated export digests and inventory updates.
- Test commands, environment/isolation, artifact/JUnit paths, outcomes,
  failures/fixes/skips and final-source fingerprints. Do not invent missing
  historical B1/B2 details; link their original audit entries.
- A two-binding capability and acceptance table: runtime, public routes,
  normal UI, Expanded, Critic, reporting, deployment and live verification.
- Remaining blockers, exclusions, operator decisions and exact continuation
  instructions if session limits interrupt the work.

Also append dated concise entries and links to
`Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`. Preserve historical outcomes;
append corrections, not retroactive claims that B1/B2 tested later B3 code.
Update `LANGCHAIN_B2_SUPPORTED_MATRIX.md` only when new evidence changes a
stated status; retain its dated original acceptance and explain the delta.

If README/current handoff instructions become stale because B3 changes behavior,
update only the relevant current guidance within the approved scope or request
approval to include it. Do not rewrite unrelated historical reports.

## 10. Final builder handover

Report: implemented operator actions, exact supported/blocked recipes, actual
offline results on both bindings, final-source checks, and outstanding
operational steps. Link the new B3 results file and cumulative audit.

No installation, operational store migration/initialization, credential import,
service replacement, legacy purge, provider call or live target call is
authorized by this document. Verify effective DATA_ROOT and active/UNKNOWN
ownership under a separately approved cutover before touching running data.
