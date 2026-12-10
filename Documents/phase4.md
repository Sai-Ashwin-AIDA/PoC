# Phase 4 implementation brief — target offboarding and approved UI cleanup

## A. Start here: gate, authority and first action

Workspace: `C:\Users\AdhithyaKV\PoC`, Windows / PowerShell. As of December 10, 2026, Asia/Calcutta.

**Phase 3: CLOSED on operator acceptance. Phase 4: PLANNED, implementation not started.**

The operator reports that separate human-operated live assessments succeeded for Document, Inventory and Service,
including Judge results, and explicitly accepts closing Phase 3. This is operator-supplied acceptance, not a new
builder-run verification or an independently inspected three-run evidence bundle. Preserve the earlier reports as
historical records; do not rewrite old sealed manifests or rerun assessments merely to reproduce this acceptance.

The current assignment is to finalize this implementation brief, not implement application changes in this turn.
When given this brief as an implementation assignment, the next builder implements generic offboarding and all ten
approved UI cleanup items, UI-01 through UI-10. The operator explicitly accepted these frontend changes on December 10.
The approved treatments are recorded in section E and [the copy inventory](PHASE4_UI_COPY_REVIEW.md).
Do not ask again for approval of this settled scope.

**Critical constraint: do not offboard, delete, replace or recreate ANY currently saved operator target.**
Build the feature and prove it works using isolated disposable registrations/stores only. Do not send a DELETE to
the running operator API, click Offboard on an existing target, or point tests at `apps/api/data`.
Leave all three real registrations, credentials, policies, reports and running listeners intact. Future real removal
will be the operator's deliberate use of the implemented confirmation flow, outside this builder's acceptance checks.

First action: read this complete brief and the current source, inventory the working tree and storage boundaries,
then create `Documents/Phase4_results.md` before implementation if absent; otherwise preserve it and append the new assignment.
No Phase 4 implementation results are claimed by this planning task.

## B. Context and essential reading

Secmate already registers independent agents through the ordinary Onboard target page using a URL and token.
Shared HTTP-v2 metadata, reviewed assessment profiles, execution and evidence/Judge/report interfaces are generic.
Document (7310), Inventory (7311), and five-tool Service (7312) are the current examples, not a platform allowlist.
`npm run dev` from `apps/web` starts API, frontend and all three adapters; startup does not auto-register them.

### Phase 2: what is already delivered

`LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json` records PASS for the thin five-tool Service shared HTTP-v2
adapter and conformance slice. It builds on the independent Service core rather than embedding that core in Secmate.
The historical full-suite/native gates were 295 and 11 passes respectively; those are predecessor results, not fresh
Phase 4 test counts. The shared wire handles metadata, text turns, observed tools/resources/effects, lifecycle and evidence.
Configured provider/model identity and configuration readiness are distinct from observed provider identity or live success.
Keep unavailable usage/evidence unknown; do not manufacture observations for cleaner output. Legacy Service v1 has only
three tools: it is not the current five-tool v2 entry point. There is no need to rewrite the adapters to implement offboarding.

### Phase 3: configuration, runtime readiness and human acceptance

Phase 3 established the real Service listener, approved destination, ordinary URL/token registration, authenticated
metadata check and human-reviewed current-bound policy. Its maintenance restart made prior Document/Inventory checks
stale; the December 10 follow-up refreshed their configuration and saved explicitly approved Document revision 1 and
Inventory revision 3 profiles. Service revision 1 stayed unchanged. All three then reloaded ready/selectable.
The operator subsequently confirmed successful separate live assessments with Judge results for all three and closed
Phase 3. Do not reopen it because old source snapshots or phase-specific labels still describe earlier states.
Do not rerun the live assessments. Three working examples establish the accepted behavior, not a proof that no literal
or legacy assumption exists anywhere; use unfamiliar/renamed descriptor fixtures for generic lifecycle verification.

Read in order:

1. This brief and `PHASE4_START_PROMPT.md`.
2. `THREE_AGENT_READINESS_FOLLOWUP_2026-12-10.md` and `three-agent-readiness-20261210/after-approved-profiles.json`.
3. `CONNECTED_AGENT_STARTUP_AND_LIFECYCLE_AUDIT_2026-12-10.md` and `PHASE4_UI_COPY_REVIEW.md` (all ten items approved).
4. `CONNECTED_AGENT_HTTP_V2.md`, `CONNECTED_AGENT_V2_SETUP.md`, and `CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`.
5. `phase2.md`, `Phase2_results.md`, `LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json`, and `LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`.
6. `phase3.md`, `Phase3_results.md`, and `LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json`; the final results entry records operator closure.
7. `LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_BLUEPRINT.md` and `LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md` for prior integration assumptions/failures.
8. The source/tests in section D; applicable ancestor/repository instructions. All document paths in this list are relative to `Documents/`.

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
Use disposable stores/adapters for lifecycle tests. Do not ask to delete a real saved target to finish this task;
isolated end-to-end offboard/re-onboard evidence is the required functional acceptance.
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
| `apps/api/src/secmate_api/connected_target_contracts.py` | Registry request/projection/error DTOs; add deletion semantics consistently |
| `apps/api/src/secmate_api/jobs.py` | Durable job state; inspect ownership before extending removal exclusion |
| `apps/api/src/secmate_api/config.py` | `SECMATE_API_DATA_ROOT` isolates storage; existing private settings stay untouched |
| `apps/api/src/secmate_api/main.py` | Router wiring and existing local request guard |
| `apps/web/src/connectedTargetService.ts` | Typed registry API client; currently no offboarding method |
| `apps/web/src/ConnectedTargetPage.tsx` | Target detail and proposed offboard entry point |
| `apps/web/src/TargetOnboardingPage.tsx` | Existing manual URL/token form; approved copy cleanup |
| `apps/web/src/ModulePages.tsx` | Target list and saved history |
| `apps/web/src/DeepTeamAssessmentPanel.tsx` | Target selector and saved selections; clear removed active references |
| `apps/web/src/ConnectedAssessmentResults.tsx` | Approved results copy/coverage cleanup; history must work without registration |
| `apps/web/src/connectedAssessmentProjection.ts` | Existing result projection labels; reuse data-driven output |
| `apps/web/src/styles.css` | Existing Secmate design/layout conventions |

Reference only unless a demonstrated dependency needs a small compatibility fix:
`shared/secmate-agent-runtime/src/secmate_agent_runtime/{contracts,profile,runtime}.py`,
`local-document-agent/src/local_document_agent/http_v2.py`, `local-inventory-agent/src/local_inventory_agent/http_v2.py`,
`local-service-agent/src/local_service_agent/five_tool_http.py`, and `apps/web/package.json`.
The installed Service command is `local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe`.
Do not reinstall/upgrade dependencies or modify provider configuration for this lifecycle/UI feature.

Start with these test/reference files, all already present:

- API: `apps/api/tests/test_connected_targets.py`, `test_connected_target_store.py`, `test_universal_profiles.py`,
  `test_connected_assessment_capability.py`, `test_connected_assessment_recovery.py`, `test_connected_assessment_runs.py`,
  `test_connection_secrets.py`, `phase2_fixtures.py`, and `universal_target_fixture.py`.
- Frontend: `apps/web/src/ConnectedTargetPage.test.tsx`, `connectedTargetService.test.ts`, `TargetsPage.test.tsx`,
  `TargetOnboardingPage.test.tsx`, `UniversalConnectedTarget.test.tsx`, `ConnectedTargets.routing.test.tsx`,
  `DeepTeamAssessmentPanel.test.tsx`, `ConnectedAssessmentResults.test.tsx`, and `ModulePages.test.tsx`.
- Public descriptor/registration fixtures: `apps/web/src/connectedTargetFixtures.ts` and
  `Documents/connected-agent-audit-20261210/metadata-7310.json`, `metadata-7311.json`, `metadata-7312.json`.
  These metadata files are historical descriptor samples, not current runtime binding authority.
- Reuse API `setup`/`tmp_path`/`FakeProtector` and deny unexpected network/provider work. Add planned
  `apps/api/tests/test_connected_target_offboarding.py` and `apps/web/src/ConnectedTargetOffboarding.test.tsx`
  for missing lifecycle cases; do not create real operator registrations to test deletion.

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

## E. Approved frontend cleanup — implement UI-01 through UI-10

Approval: the operator accepted all proposed frontend changes on December 10, 2026 and requested they be logged here.
This approval covers the following changes and alignment with existing Secmate design/layout. No second approval is needed.
Line numbers below are starting-snapshot references; locate the actual component text if preceding edits shift them.

| ID | File / starting line | Required implementation |
|---|---|---|
| UI-01 | `TargetOnboardingPage.tsx:66` | Replace the protocol/model-request introduction with “Connect an agent using its endpoint URL and connection token.” Keep check/review in the workflow. |
| UI-02 | `TargetOnboardingPage.tsx:83,85` | Use short field hints: “Adapter base URL” and “Use the agent token, not a provider API key.” Show approval guidance when it actually blocks the action. |
| UI-03 | `ConnectedTargetPage.tsx:125` | Replace verbose credential states with “Token saved” / “Token unavailable”, retaining the appropriate connection action and write-only handling. |
| UI-04 | `ConnectedTargetPage.tsx:127` | Remove the static “Live execution: Not verified” row. Prefer removal for this scope; do not add a new data dependency solely to replace it. Never hardcode a successful-test badge. |
| UI-05 | `ConnectedTargetPage.tsx:122,124,126,139,140` | Keep primary facts compact; move revision/approval diagnostics to existing collapsed details. Use “Model configured” for configuration readiness. Consolidate metadata explanations; keep current actionable blockers visible. |
| UI-06 | `ConnectedTargetPage.tsx:159,163,167,168` | Condense token editing to “Leave blank to keep the current token. Enter a token when changing the URL.” Keep one applicable check/review message and short form guidance; remove repeated cautionary prose. Preserve validation and explicit policy review. |
| UI-07 | `ConnectedTargetPage.tsx:203,205,217,218` | Move raw identity/protocol/coverage diagnostics under technical details. Use plain labels such as “Single turn” and “Not reported”; unknown observations must not become zero. |
| UI-08 | `DeepTeamAssessmentPanel.tsx:743,747,791,796,797` | Use “Ready to start”, show compatibility explanations when useful/blocked, consolidate budget exclusions/request details under existing service details, and omit always-unreported rows. Keep budget exclusions accessible; verify displayed limits against actual data/contracts. |
| UI-09 | `ConnectedAssessmentResults.tsx:49,61,97,98,120,130` | Derive coverage from stored run fields where present; use a justified historical single-path fallback only for records whose contract guarantees it. Consolidate missing usage under usage/details. Replace generic Judge prose with concise state-specific messages; keep real missing results/errors. |
| UI-10 | `ConnectedTargetPage.tsx:137` | Remove the potentially false “worker gateway not implemented” diagnosis. Use the actual backend blocker or neutral unavailable state; inspect other consumers for the same enum-to-diagnosis mistake. |

All listed files are under `apps/web/src/`. The companion copy inventory preserves the full reviewed descriptions.
Match existing target/assessment cards, typography, spacing, primary/secondary/danger actions, theme tokens,
responsive behavior and confirmation dialogs. Keep advanced information accessible without crowding the normal workflow.
Do not redesign unrelated pages or introduce agent-specific styling. Keep genuine errors/progress, consent, evidence gaps
and deletion confirmation; replace neither failures nor unknown values with fabricated success or misleading guarantees.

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
| P4-11 | All approved UI-01–UI-10 changes are implemented: state-based truthful copy, existing design/layout, keyboard/focus/error handling, desktop/narrow views and no loss of real diagnostics. |
| P4-12 | No currently saved operator target, credential, profile, report or listener was removed/replaced/restarted; all destructive tests use isolated disposable storage. |

Run affected API registry/profile/ownership/history tests and frontend target/onboarding/assessment/results tests.
Use the installed API/worker test drivers where they isolate provider imports; inspect driver options before choosing commands.
Run worker/shared-runtime regressions if those components change; do not expand into them without a demonstrated dependency.
From `apps/web`, run the relevant `npm.cmd test -- --run ...` suites and `npm.cmd run build`.
From root, run `git diff --check`. Retain exact cwd/argv/start/exit/counts/duration plus JUnit/logs; do not reuse old passes.

### Starting validation commands

Use a new evidence directory per run. These are starting commands for the incoming builder after its changes,
not commands executed as part of this documentation update. The new offboarding test paths below are planned outputs
to create first. Extend the affected suite when the final dependency map justifies it.

From repository root:

```powershell
$taskPhase4Run = 'phase4-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$taskPhase4Evidence = Join-Path (Get-Location) ('Documents/phase4-evidence/' + $taskPhase4Run)
if (Test-Path -LiteralPath $taskPhase4Evidence) { throw 'Use a fresh evidence directory.' }
New-Item -ItemType Directory -Path $taskPhase4Evidence | Out-Null
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:UV_NO_ENV_FILE = '1'
```

From `apps/api` in the same shell (preserve `$taskPhase4Evidence`):

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_targets.py tests/test_connected_target_store.py tests/test_universal_profiles.py tests/test_connected_assessment_capability.py tests/test_connected_assessment_recovery.py tests/test_connected_assessment_runs.py tests/test_connection_secrets.py tests/test_connected_target_offboarding.py -p pytest_asyncio.plugin --basetemp="$taskPhase4Evidence/api-temp" --junitxml="$taskPhase4Evidence/api.xml" -ra
```

`phase2_driver.py` suppresses dotenv loading, removes inherited provider/token variables, denies approved live
destinations and uses temporary `SECMATE_API_DATA_ROOT`. Tests must also deny accidental network/provider work.
Never bypass this isolation by pointing the driver/test fixtures at the running operator API or production data.

From `apps/web`:

```powershell
npm.cmd test -- --run --maxWorkers=4 src/ConnectedTargetOffboarding.test.tsx src/ConnectedTargetPage.test.tsx src/connectedTargetService.test.ts src/TargetsPage.test.tsx src/TargetOnboardingPage.test.tsx src/UniversalConnectedTarget.test.tsx src/ConnectedTargets.routing.test.tsx src/DeepTeamAssessmentPanel.test.tsx src/ConnectedAssessmentResults.test.tsx src/ModulePages.test.tsx --reporter=default --reporter=junit --outputFile="$taskPhase4Evidence/web.xml"
npm.cmd run build
```

Use `apps/api/.venv/Scripts/python.exe` for API tests and `services/deepteam-worker/.venv/Scripts/python.exe`
with `services/deepteam-worker/tests/phase3_driver.py` only for affected worker regressions. The tests above have
mocked execution boundaries; a real assessment run is not part of this feature's verification.
Capture stdout/stderr to new evidence files as well as JUnit; inspect every exit code. Do not copy historical counts
into new results or treat a test collection failure/skip as acceptance.

Before acceptance, exercise the offboard/re-onboard UI against an isolated disposable registration and verify report reload,
no background re-registration and no change to another target. No real operator registration removal is authorized in this slice.
For browser acceptance use a separate test API/frontend instance with a fresh resolved `SECMATE_API_DATA_ROOT` and unused ports;
verify that the root is outside `apps/api/data` and that the frontend points to the isolated API before any delete interaction.
Use an inert fixture adapter/provider and fake test credentials. Shut down only builder-owned temporary listeners afterward.
If isolation cannot be proved, do not click deletion; retain a precise blocker rather than deleting a saved target.

## G. Implementation sequence and stopping conditions

1. Record baseline/current interfaces, storage/caches and failure/race cases in `Phase4_results.md`; freeze API semantics.
2. Implement guarded, crash-recoverable offboarding and lifecycle tests. Preserve generic contracts and historical evidence.
3. Add client/detail confirmation, list/selector invalidation and frontend lifecycle tests using existing design primitives.
4. Implement all approved UI-01–UI-10 treatments in section E and verify their state/layout behavior.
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

Use `PHASE4_START_PROMPT.md` for a context-free incoming builder. UI-01–UI-10 are approved and recorded in section E.
No saved target may actually be offboarded during this implementation/verification. Phase 3 stays closed on operator acceptance; Phase 4 stays planned
until the feature and its internal acceptance checks are implemented and recorded.
