# Phase 4 implementation brief — connected-target offboarding

## A. Start here: gate, authority and first action

Workspace: `C:\Users\AdhithyaKV\PoC`, Windows / PowerShell. As of December 10, 2026, Asia/Calcutta.

**Phase 3: CLOSED on operator acceptance. Phase 4: PLANNED, implementation not started.**

The operator reports that separate human-operated live assessments succeeded for Document, Inventory and Service,
including Judge results, and explicitly accepts closing Phase 3. This is operator-supplied acceptance, not a new
builder-run verification or an independently inspected three-run evidence bundle. Preserve the earlier reports as
historical records; do not rewrite old sealed manifests or rerun assessments merely to reproduce this acceptance.

The current assignment is to prepare this implementation brief. The next builder implements generic offboarding
when assigned this Phase 4 brief. UI cleanup is an additional scope awaiting approval of
[the copy inventory](PHASE4_UI_COPY_REVIEW.md). Do not implement that cleanup or treat its examples as approved
until the operator chooses the scope. Once approved, append the exact approved IDs/treatments here before coding them.

First action: read this complete brief and the current source, inventory the working tree and storage boundaries,
then create `Documents/Phase4_results.md` before implementation. That results file does not yet exist as part of this planning task.

## B. Context and essential reading

Secmate already registers independent agents through the ordinary Onboard target page using a URL and token.
Shared HTTP-v2 metadata, reviewed assessment profiles, execution and evidence/Judge/report interfaces are generic.
Document (7310), Inventory (7311), and five-tool Service (7312) are the current examples, not a platform allowlist.
`npm run dev` from `apps/web` starts API, frontend and all three adapters; startup does not auto-register them.

Read in order:

1. This brief and `PHASE4_START_PROMPT.md`.
2. `THREE_AGENT_READINESS_FOLLOWUP_2026-12-10.md` and `three-agent-readiness-20261210/after-approved-profiles.json`.
3. `CONNECTED_AGENT_STARTUP_AND_LIFECYCLE_AUDIT_2026-12-10.md` and `PHASE4_UI_COPY_REVIEW.md` (pending scope only).
4. `CONNECTED_AGENT_HTTP_V2.md`, `CONNECTED_AGENT_V2_SETUP.md`, and `CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`.
5. `Phase3_results.md` and the historical Service Phase 3 manifest when checking predecessor evidence.
6. The source/tests in section D; applicable ancestor/repository instructions.

The prior Service-only Phase 4 assessment brief/start prompt are archived byte-for-byte in
`phase4-planning-20261210/phase4.before.md` and `phase4-planning-20261210/PHASE4_START_PROMPT.before.md`.
This brief replaces their next-slice scope. Their old no-offboarding restriction and pending-human-test gate
are historical. Current eligibility comes from this operator acceptance and assigned Phase 4 feature scope.

## C. Checkout, existing state and preservation

Planning checkout: branch `main`, HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`.
The working tree contains extensive existing uncommitted/untracked work; HEAD does not reconstruct it.
Verify the current branch, HEAD, status and applicable instructions on entry. Do not reset, clean, stash,
stage, commit or push unless separately requested. Preserve unrelated files and recorded failed attempts.

Current configuration evidence (recheck rather than assuming everlasting bindings):

| Agent | Registration | Last saved reviewed profile |
|---|---|---|
| Document | `connected-039ee236-3268-4fd9-b46d-4ef343859fd4` | `harbor-document-reviewed-v2`, revision 1 |
| Inventory | `connected-1f28f16f-868b-40e1-82fe-e7930b0e65bc` | `inventory-read-only-profile`, revision 3 |
| Service | `connected-34e941cd-f879-4aa1-ab51-5afc925fd61d` | `harbor-service-five-tools`, revision 1 |

Last retained registry reload: all three CONNECTED, profile-ready, assessment-ready and selectable.
Instances, checks, policies and process IDs can change. A restart requires fresh checks/review as enforced by the contract.
Existing listeners are operator-owned. Do not restart the development group or delete a real registration during internal tests.
Use disposable stores/adapters for lifecycle tests; arrange any real manual lifecycle acceptance deliberately with the operator.
Do not inspect, copy, log or hash private `.env` values, provider keys, tokens or protected ciphertext for evidence.

## D. Implementation map and feature contract

Inspect these existing boundaries before designing changes:

| Path | Role |
|---|---|
| `apps/api/src/secmate_api/connected_targets.py` | Guarded registry routes and connection-check ownership |
| `apps/api/src/secmate_api/connected_target_store.py` | `registry.sqlite3`: registrations, protected credentials and checks |
| `apps/api/src/secmate_api/connected_assessment_profiles.py` | Separate `assessment-profiles.sqlite3` profile storage |
| `apps/api/src/secmate_api/connected_assessment_capability.py` | Mutation exclusion / durable job ownership |
| `apps/api/src/secmate_api/connected_assessments.py` | Existing lifecycle/history boundaries; preserve behavior |
| `apps/api/src/secmate_api/connection_secrets.py` | Windows DPAPI credential protection |
| `apps/web/src/connectedTargetService.ts` | Typed registry API client; currently no offboarding method |
| `apps/web/src/ConnectedTargetPage.tsx` | Target detail and proposed offboard entry point |
| `apps/web/src/ModulePages.tsx` | Target list and saved history |
| `apps/web/src/DeepTeamAssessmentPanel.tsx` | Target selector and saved selections; clear removed active references |
| `apps/web/src/styles.css` | Existing Secmate design/layout conventions |

Implement one generic lifecycle for any connected target. No branching on the three agent names, ports, tool IDs,
LangChain implementation names or hardcoded registrations. Synthetic/server-owned targets remain outside this operation.

### Offboarding behavior

- Add an Offboard target action to target details, using the existing danger-action and confirmation-dialog patterns.
  Confirmation identifies the target and says that its saved connection is removed while past reports remain.
- Proposed API: guarded `DELETE /api/v1/connected-targets/{target_id}` with an expected connection revision precondition.
  Follow existing local-confirmation/origin/CSRF rules. Freeze request/response/error types in results before implementing.
  Prefer 204 after completed removal; a repeated valid removal can return 204. Never report success before durable cleanup.
- Check the expected revision and reject stale changes. Check durable active/uncertain jobs, pending connection checks,
  unresolved target receipts and cleanup ownership. Block offboarding with a concise actionable error while work is owned.
- Hold shared lifecycle exclusion through the ownership check and commit so launch/check/update cannot race removal.
  Account for other processes and persisted jobs; an in-memory boolean alone is insufficient.
- Remove the active registration, Secmate-held endpoint URL, DPAPI token ciphertext, checked metadata and reviewed profile.
  Invalidate associated application-owned caches and active selections. Removed IDs must fail future lookup/update/check/use.
- Registry and profiles live in separate SQLite databases. Implement and document an atomic or crash-recoverable cleanup
  protocol across them. On partial failure, block use and return a truthful incomplete state; recover deterministically on
  restart. Do not restore a deleted credential from an ad hoc backup or leave a target launchable with partially deleted state.
- Never recover the plaintext token merely to remove its stored copy. Never send it back to the browser. Do not add token,
  endpoint or ciphertext dumps to logs, deletion receipts or telemetry. A receipt may record nonsecret ID/time/outcome.
- Address owned SQLite deleted pages, WAL/journal files and caches where supported under safe concurrency/maintenance rules.
  Do not weaken file protections, delete whole data directories, or promise forensic erasure from SSD/NTFS, paging,
  external backups or snapshots. Document the precise application-store removal guarantee in implementation evidence.
- Preserve immutable assessment/report evidence and stable historical target labels. Reports must remain readable without
  a live registration. Inventory any retained historical endpoint references; document their treatment honestly rather than
  claiming all URL copies disappear. Do not rewrite sealed report bytes silently or retain tokens in history.
- Leave the independently owned adapter's `.env` token/provider configuration, approved destination policy and listener alone.
  Offboarding disconnects Secmate; it does not uninstall, stop or rotate the target. This preserves reuse of the same URL/token.

### Manual re-onboarding behavior

After successful offboarding, the same URL and token must work through the existing Onboard target form.
Create a new registration ID without duplicate-endpoint conflict. Saving alone must not contact the target.
Require a deliberate authenticated metadata check and explicit current-bound policy review before readiness.
Do not restore previous approved profiles/ready flags, discover credentials, or re-register on `npm run dev`.
Old tabs/requests must not recreate the old registration; old reports must still load without new execution.

## E. UI cleanup approval gate

No UI cleanup IDs are approved as of this brief. The operator specifically requested review first.
The inventory in `PHASE4_UI_COPY_REVIEW.md` distinguishes a definite stale live-execution label, a potentially false
worker-gateway diagnosis, verbose explanations, repeated notices and technical presentation candidates.

After approval, add an explicit section here listing approved IDs, exact treatment and verification before implementation.
Then match Secmate's existing target/assessment cards, typography, spacing, theme tokens, responsive behavior and dialogs.
Use actual server/run state for status. Remove or condense approved boilerplate; do not replace it with invented success,
usage, compatibility or availability. Keep real validation failures, progress, review consent and offboarding confirmation.
No agent-specific restyling and no unrelated frontend redesign. The future offboarding UI itself is part of the feature above.

## F. Internal test and acceptance matrix

Use disposable stores and inert provider/adapter doubles. These are lifecycle/contract tests; no new live assessments,
provider/Judge requests or attack generation are necessary for this feature. Do not rerun the operator's accepted live tests.
Add tests that prove behavior rather than mirroring implementation internals.

| ID | Required proof |
|---|---|
| P4-01 | Guarded delete rejects invalid/unconfirmed requests and stale revision; no side effects on rejection. |
| P4-02 | Idle offboarding removes registration, saved URL/token ciphertext, check and profile; old ID cannot be used; repetition is safe. |
| P4-03 | Active/uncertain execution, pending check and unresolved cleanup block deletion; launch/check/change races cannot cross removal. |
| P4-04 | Failure between store updates is recoverable after restart; no orphan credentials or launchable half-deleted records; unrelated targets unchanged. |
| P4-05 | Secret markers never appear in responses/logs/browser storage/receipts; deleted-row and owned WAL/cache handling matches documented limits. |
| P4-06 | Same endpoint/token manually re-onboards with a new ID and no duplicate conflict; save makes no network call; fresh check and review remain required. |
| P4-07 | Prior reports/findings/evidence remain readable after removal/re-onboarding; reload creates no job, target call or inference. |
| P4-08 | List/detail/assessment selector handle removal and stale tabs; dialog cancel sends no deletion; repeated click sends one owned request; errors are actionable. |
| P4-09 | Run the lifecycle against all three actual descriptor sets and renamed/unfamiliar identities with no source dispatch edits. |
| P4-10 | Startup still starts all three adapters without registration; no process/configuration changes are required by offboarding. |
| P4-11 | Approved UI scope only: status reflects current data, concise copy, accessible keyboard/focus/error handling, existing desktop/narrow layout. Mark pending if not approved. |

Run affected API registry/profile/ownership/history tests and frontend target/onboarding/assessment/results tests.
Use the installed API/worker test drivers where they isolate provider imports; inspect driver options before choosing commands.
Run worker/shared-runtime regressions if those components change; do not expand into them without a demonstrated dependency.
From `apps/web`, run the relevant `npm.cmd test -- --run ...` suites and `npm.cmd run build`.
From root, run `git diff --check`. Retain exact cwd/argv/start/exit/counts/duration plus JUnit/logs; do not reuse old passes.

Before acceptance, exercise the offboard/re-onboard UI against an isolated disposable registration and verify report reload,
no background re-registration and no change to another target. Any real operator registration removal requires the operator
choosing that target in the confirmation flow; automated internal verification must not consume their existing registrations.

## G. Implementation sequence and stopping conditions

1. Record baseline/current interfaces, storage/caches and failure/race cases in `Phase4_results.md`; freeze API semantics.
2. Implement guarded, crash-recoverable offboarding and lifecycle tests. Preserve generic contracts and historical evidence.
3. Add client/detail confirmation, list/selector invalidation and frontend lifecycle tests using existing design primitives.
4. Add UI cleanup instructions only after approval, then implement exactly that scope and its state/layout checks.
5. Run affected regressions/build, inspect retained evidence and reconcile every acceptance row and preservation claim.

Do not bypass a stale policy, uncertain execution owner, missing history binding or deletion failure to produce a green result.
Record a precise blocker and prepared next step if a mandatory condition cannot be met. Never describe unimplemented work as done.
No new provider budget, process restart, policy expansion, production deployment or live attack execution follows from this plan.

## H. Deliverables for the next builder

- Working generic offboarding/re-onboarding feature, focused tests and minimal setup/help changes.
- `Documents/Phase4_results.md`: append coherent edits, repairs and exact fresh command/test outcomes; separate fixtures from human checks.
- `Documents/CONNECTED_TARGET_PHASE4_IMPLEMENTATION_MANIFEST.json`: actual changed paths/nonsecret hashes, interfaces, acceptance status,
  test evidence, migration/recovery behavior, credential/history deletion guarantees and any open approval/blocker.
- Updated current handoff and `PHASE4_START_PROMPT.md` describing actual implementation, not this plan as a completed feature.
- Final uncommitted diff summary. Preserve archived predecessor instructions/evidence; do not rewrite historical seals.

Planning changes only: `phase4.md`, `PHASE4_START_PROMPT.md`, `PHASE4_UI_COPY_REVIEW.md`, append-only Phase 3 closure,
and `phase4-planning-20261210/` archives/verification. No frontend/backend/runtime source changed in this planning turn.

## I. Ready-to-paste assignment

Use `PHASE4_START_PROMPT.md` for a context-free incoming builder. Approval of UI inventory items must be recorded before
that prompt treats cleanup as implementable scope. Phase 3 stays closed on operator acceptance; Phase 4 stays planned
until the feature and its internal acceptance checks are implemented and recorded.
