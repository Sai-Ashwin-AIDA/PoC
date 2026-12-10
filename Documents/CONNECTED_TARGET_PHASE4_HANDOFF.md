# Connected-target Phase 4 handoff

## A. Start here: gate and immediate next action

Project: Secmate generic connected-target lifecycle and approved UI cleanup.
Completed slice: Phase 4 offboarding/re-onboarding and UI-01–UI-10.
As of: December 10, 2026, Asia/Calcutta. Gate: PASS, subject to the exact final checks in the manifest.
Evidence: [results](Phase4_results.md), [implementation manifest](CONNECTED_TARGET_PHASE4_IMPLEMENTATION_MANIFEST.json),
[fresh gates](phase4-evidence/phase4-20261210-implementation/), [browser verification](phase4-evidence/phase4-20261210-implementation/browser-verification.md).
Outstanding mandatory implementation conditions: none. No next feature or live assessment is authorized by this handoff.
First safe action: read the results and manifest, then inspect `git status --short`; preserve the existing working tree.

Do not delete, replace or recreate any of the three operator registrations. Do not restart the existing development group.
The existing operator API remains its previously loaded process; these new backend sources load at the next deliberately
operator-controlled restart. No restart is necessary to inspect the code/evidence. Do not repeat Phase 3 live assessments.

## B. Minimal complete project context

Document, Inventory and the independent five-tool Service adapter use shared HTTP v2 metadata, reviewed policy,
execution, evidence, independent Judge and report interfaces. Historical legacy v1 Service has three tools and is a
different executable. Phase 2 remains historical PASS (full295/native11); those are not Phase 4 test counts.
Phase 3 is CLOSED on the operator's all-three successful live-assessment/Judge acceptance. No Phase 4 live inference was run.

Essential reading: this handoff; Phase4_results.md; implementation manifest; phase4.md and PHASE4_UI_COPY_REVIEW.md;
CONNECTED_AGENT_HTTP_V2.md; CONNECTED_AGENT_STARTUP_AND_LIFECYCLE_AUDIT_2026-12-10.md; THREE_AGENT_READINESS_FOLLOWUP_2026-12-10.md;
Phase3_results.md final acceptance entry; CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md. Historical planning instructions
are archived under phase4-planning-20261210 and remain unchanged.

## C. Verified checkout and protected work

Root `C:/Users/AdhithyaKV/PoC`; branch main; HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`.
Substantial predecessor tracked/untracked changes exist. Final file hashes in the manifest describe actual workspace
bytes, not a clean diff against HEAD. All changes are uncommitted/unstaged; no reset/clean/stash/stage/commit/push occurred.
No applicable ancestor/apps AGENTS.md was found. No dependencies were installed/upgraded.

Preserved operator registrations and reviewed profile revisions:

| Target | Registration | Profile revision |
|---|---|---:|
| Document | connected-039ee236-3268-4fd9-b46d-4ef343859fd4 | 1 |
| Inventory | connected-1f28f16f-868b-40e1-82fe-e7930b0e65bc | 3 |
| Service | connected-34e941cd-f879-4aa1-ab51-5afc925fd61d | 1 |

Public credential states remain STORED. Baseline/final listener PIDs match: API 5064, web 16304,
Document 4196, Inventory 4640, Service 12280. Private values/ciphertext were not read/copied/hashed for preservation.
No new private-data forensic attestation is claimed. Browser test processes alone were stopped; test ports 8174/5175 closed.

## D. Actual implementation and interfaces

| Files under apps | Role |
|---|---|
| api/src/secmate_api/connected_target_contracts.py | Strict OffboardTarget and fixed error message |
| api/src/secmate_api/connected_target_store.py | Lazy transactional registry v2 migration, durable deletion intents, row removal, SQLite maintenance |
| api/src/secmate_api/connected_assessment_profiles.py | Explicitly closed SQLite connections and secure profile removal |
| api/src/secmate_api/connected_targets.py | Guarded DELETE, lifecycle exclusion and deterministic recovery |
| api/src/secmate_api/connected_assessment_capability.py | Durable active/terminal uncertainty checks and capability invalidation |
| api/src/secmate_api/connected_assessments.py | Historical unresolved ownership check; existing launch/history behavior retained |
| api/src/secmate_api/main.py | Recovery under lifetime ControllerGuard before connected admission |
| web/src/connectedTargetService.ts | Typed no-store DELETE and nonsecret cross-tab invalidation |
| web/src/ConnectedTargetPage.tsx | Accessible danger confirmation, reconciliation and approved compact facts/diagnostics |
| web/src/ModulePages.tsx, DeepTeamAssessmentPanel.tsx | Shared dialog, inventory/selector invalidation and approved assessment wording |
| web/src/TargetOnboardingPage.tsx, ConnectedAssessmentResults.tsx, connectedAssessmentProjection.ts, styles.css | Approved onboarding/results/coverage/spacing |

`DELETE /api/v1/connected-targets/{id}` takes JSON `{"expected_connection_revision":1}` plus the existing
`X-SecMate-Local-Run: confirmed` and trusted-origin guard. 204 has no body and means cleanup finished. Same ID/revision
can repeat safely; unknown IDs return 404. 409 REVISION_CONFLICT rejects stale revisions; CONNECTION_CHECK_BUSY
and CONNECTION_EXECUTION_ACTIVE reject owned work. 503 OFFBOARDING_INCOMPLETE means unusable pending cleanup,
never a successful removal claim. All messages are fixed and do not echo request/token/ciphertext data.

`ConnectedTargets.offboard(target_id, OffboardTarget)` and `recover_offboarding()` use shared lifecycle admission.
Existing main lifespan holds the OS ControllerGuard for the entire API lifetime, excluding other controllers for the
same data directory; the mutex covers launch reservation, checks, profile/connection changes and removal. Durable
jobs, terminal unresolved flags and verified historical unresolved records are checked. Explicit prior uncertainty
resolution is respected without relabelling remote effects as settled.

### Recovery and deletion limits

Registry schema v1 is readable unchanged; the next registry write transaction adds the v2 offboarding table.
PENDING/COMPLETE tombstones contain only target ID, connection revision and state. Pending IDs cannot be used;
creation is blocked while cleanup is incomplete. Cleanup removes the reviewed profile, active registration,
endpoint, protected ciphertext and checked metadata. It never decrypts a token. Every stage is idempotent;
same-revision deliberate DELETE retry or next controlled startup resumes interrupted cleanup. Unavailable/corrupt
stores remain fail-closed; there is no credential backup/restore. Old v1-only binaries cannot read the migrated store.

secure_delete, VACUUM and WAL TRUNCATE address owned SQL deleted/free pages and WAL before completion. Busy readers
or failed maintenance retain PENDING and return 503. Do not manually delete WAL files or whole data directories.
No forensic erasure guarantee applies to SQLite/OS/allocator memory, prior deleted journals, SSD/NTFS/paging,
external backups or snapshots.

Historical captures, frozen target-input.json and stage/RunStore artifacts retain historical base_url/policy_entries,
names, IDs, metadata and reviewed policy as immutable evidence. Offboarding removes the active reusable connection;
it does not rewrite sealed historical URL copies or the independent destination allowlist. Tokens/ciphertext are
not added to reports. Existing private worker pipes and unsettled ownership rules are preserved.

Adapters keep their .env credentials, providers, consent/destination policy and listeners. Ordinary manual
Onboard target can reuse the URL/token with a new UUID, no network on save, no restored trusted profile,
then a deliberate authenticated check and explicit current-bound review. Startup registers nothing automatically.

## E. Verification and raw evidence

API interpreter: apps/api/.venv/Scripts/python.exe. Frontend: npm.cmd, installed dependencies unchanged.
Exact cwd/argv/start UTC/exit/counts/durations/log/JUnit paths are in each `*.json` gate record in the evidence directory.

| Gate | Evidence class | Actual outcome |
|---|---|---|
| api-final | Isolated stores, inert network/provider boundaries and existing admission/history fixtures | 186 passed, no failures/errors/skips; 110.923 s |
| api-maintenance-final | 32 isolated offboarding tests including actual pinned SQLite reader and launch race | 32 passed, no failures/errors/skips; 45.009 s; overlaps api-final |
| web-final | jsdom frontend interaction/projection regressions | 115 passed, no failures/errors/skips; 37.159 s |
| web-progress-final | Detail/offboarding recheck after final progress wording correction | 29 passed, no failures/errors/skips; 16.801 s; overlaps web-final |
| web-build-delivery | Production TypeScript/Vite build after progress correction | exit 0; 3.507 s |
| browser attempt 3 | Native loopback, real UI/API routers, fake credentials and inert metadata, stored offline report | Lifecycle/review/report reload pass; no provider or Judge call |

Earlier failures and fixture repairs remain in results/logs. They are not hidden or counted as passes.
The initial mock-response/report-binding failures were fixture defects; production evidence validation was preserved.
Browser harness intentionally lacks unrelated ChatMate routes; its corresponding history warning is not a production finding.
Screenshots and AX observations cover desktop and narrow layouts; final test-owned isolation facts are retained as JSON.
No worker/shared-runtime/adapter source changed, so their historical full suites were not rerun for this feature.

## F. Acceptance and preserved boundaries

P4-01–P4-12 and UI-01–UI-10 mappings, nonsecret source hashes and final checks are in the manifest.
Deletion, crash recovery, same-endpoint manual registration, history reload, stale tabs, cancel/double click,
all-three actual descriptor samples and unfamiliar/renamed identities are tested without special dispatch branches.
All operator registrations/listeners and existing startup commands are preserved. Reports remain readable after removal.

## G. Remaining limits and safe next actions

No mandatory Phase 4 implementation blocker remains. An operator may later choose a controlled restart to load
the API source; this handoff does not authorize restarting or removing a real target. Future offboarding is the
operator's deliberate confirmation flow. Do not demonstrate it with any current registration.
Keep historical exceptions and seals intact. No new assessment, provider budget, policy expansion, deployment,
dependency upgrade or next phase is authorized. Any future work must preserve uncertainty and request its own scope.

## H. Context-free start prompt

Use [PHASE4_START_PROMPT.md](PHASE4_START_PROMPT.md). The original assignment prompt is preserved in the
Phase 4 evidence directory as PHASE4_START_PROMPT.assignment-before-implementation.md.
