# Phase 4 implementation results

## Assignment baseline — December 10, 2026 (Asia/Calcutta)

Scope: generic connected-target offboarding/re-onboarding and approved UI-01–UI-10. Phase 3 remains closed on operator acceptance; no live assessments are repeated. All existing registrations, private credentials, profiles, reports, policies and listeners are protected from mutation. Tests use disposable stores only. No staging, commits, pushes, reset, clean or stash.

Branch main; HEAD 465a14899dbc88ca7b2c03ea60cac793837f1b00. Extensive predecessor changes are present, including the registry/profile/frontend integrations. Baseline status and listening PIDs are retained in phase4-evidence/phase4-20261210-implementation. No applicable AGENTS.md was found in workspace ancestors or apps. Existing development group is not restarted.

Storage boundary: DATA_ROOT/connected-targets/registry.sqlite3 stores registrations, ciphertext and checked metadata. assessment-profiles.sqlite3 is separate. Connected assessments use their own sealed RunStore; job ownership is durable in jobs.sqlite3. Main lifespan holds jobs.ControllerGuard (OS lock) before reconciliation and throughout serving. In-process lifecycle admission uses the shared execution guard mutex. Target adapters/configuration are independently owned.

Frozen interface: DELETE /api/v1/connected-targets/{id}, JSON {expected_connection_revision: positive strict integer}, existing local-confirmation header and trusted-origin guard. 204 with no body only after durable cleanup; same completed ID/revision is idempotent. Unknown ID 404, stale revision 409 REVISION_CONFLICT, check ownership 409 CONNECTION_CHECK_BUSY, assessment/uncertain/cleanup ownership 409 CONNECTION_EXECUTION_ACTIVE, interrupted cleanup 503 OFFBOARDING_INCOMPLETE. Errors contain fixed public messages only, with no endpoint/token/ciphertext echo.

Design: versioned registry deletion intents persist ID/revision/state only. Pending IDs cannot be projected, checked, updated, reviewed or launched. Delete profile, active registry rows and scrub owned SQLite stores before marking complete. Retry/restart resumes pending intents without credentials or network. secure_delete plus VACUUM and WAL TRUNCATE address application-owned deleted pages/free pages/WAL; busy maintenance remains incomplete. No forensic SSD/NTFS/paging/backup erasure guarantee. Historical sealed evidence and any historical endpoint/metadata copies remain immutable; no token is intentionally retained in history. Cache projections/selector lists refresh after removal; historical run references remain.

Status: implementation and fresh acceptance verification in progress. No Phase 4 completion claim.

## Implementation and repairs — December 10, 2026

Backend changes: strict OffboardTarget DTO and fixed public OFFBOARDING_INCOMPLETE message; guarded DELETE route; RegistryStore v1/v2 reader with transactional lazy v2 migration and durable PENDING/COMPLETE intents containing ID/revision/state only. Pending IDs are hidden from inventory and reject reads/use. Profile removal precedes registry-row removal; secure_delete, VACUUM and WAL TRUNCATE finish before completion. Cleanup is idempotent and startup resumes pending intents under the existing lifetime OS controller lock. A pinned SQLite reader produces a truthful incomplete state until released. No plaintext recovery is part of removal.

Shared lifecycle mutex spans durable assessment ownership/history checks, deletion intent, cleanup and completion. Persisted terminal uncertainty/private-writer/publication flags also retain ownership; existing explicit uncertainty resolution is respected. Launch uses the same mutex through reservation. Pending connection checks/DNS block offboarding. Existing connection edits can still invalidate an in-flight check via revision, preserving the tested stale-settlement behavior. Creation is blocked while cleanup is incomplete, preventing premature same-endpoint reuse. Capability references are forgotten after completed removal. No worker/runtime/adapter/provider code was changed.

Frontend changes: typed no-store DELETE client, revision-bearing confirmation dialog reusing DialogFrame/ChatMateConfirmation/danger actions; synchronous duplicate-request ownership, disabled confirmation during work, focus trapping/restoration, public-state reconciliation after failures, and navigation to refreshed Targets. Same-tab events, cross-tab nonsecret storage epochs and focus refresh invalidate inventories/details/selectors; removed active selections clear while report references remain. All UI-01–UI-10 treatments are implemented in the named components: concise onboarding/hints, token labels, no static live-verification row, compact facts with collapsed revisions/approval/identity/protocol/coverage, current review consent, Ready to start, consolidated service/budget information, recorded coverage, state-specific outcomes and neutral actual setup blockers. No inferred gateway-implementation diagnosis remains.

Repairs retained in evidence:

- api-offboarding-1: 18 passed / 5 failed. New test fixture denied the Windows host lookup used by JobLedger.prepare; replaced only that test-owned machine identity with an inert value.
- api-affected-1: 112 passed / 4 failed. An initial blanket check-idle guard unnecessarily changed established connection-edit behavior. Restricted check/DNS exclusion to offboarding; revision invalidation during existing edits remains supported.
- web-affected-1: 107 passed / 1 failed. Updated the existing protocol-label assertion to its approved collapsed-details presentation.
- Browser attempt 1: lifecycle save/remove/re-onboard worked, but the eager MockTransport response could not be streamed. Reused the existing metadata_response fixture. Browser attempt 2 also exposed incomplete synthetic report bindings (null adapter IDs); populated the fixture from its stored capture before creating a new isolated attempt 3. No runtime evidence checks were weakened. The test profile initially omitted its required fictional prompt term and was correctly rejected; adding that explicit term allowed the disposable review.
- Browser desktop inspection found dialog content flush against its border; added scoped padding using existing spacing. At narrow width controls wrapped without horizontal overflow. An onboarding fill raced the new page's heading focus; observing the mounted form before filling resolved it without a repeated save.

## Fresh verification

Evidence root: `Documents/phase4-evidence/phase4-20261210-implementation/`. Every gate JSON records exact cwd/argv/start UTC/exit/duration/counts and log/JUnit paths. run_gate.py strips inherited provider/token variables; API runs use phase2_driver.py (temporary DATA_ROOT, dotenv suppression). No operator API DELETE or target/provider/Judge execution occurred.

| Gate | Exit | Actual result | Wall seconds |
|---|---:|---|---:|
| api-offboarding-1 | 1 | 18 pass, 5 fail, 0 error/skip | 18.272 |
| api-affected-1 | 1 | 112 pass, 4 fail, 0 error/skip | 69.105 |
| web-affected-1 | 1 | 107 pass, 1 fail, 0 error/skip | 76.624 |
| web-build-1 | 0 | TypeScript/Vite pass | 8.503 |
| api-affected-2 | 0 | 122 pass, 0 fail/error/skip | 58.875 |
| web-affected-2 | 0 | 108 pass, 0 fail/error/skip | 48.644 |
| api-final | 0 | 186 pass, 0 fail/error/skip | 110.923 |
| web-final | 0 | 115 pass, 0 fail/error/skip | 37.159 |
| web-build-final | 0 | TypeScript/Vite pass | 5.927 |
| api-maintenance-final | 0 | 32 offboarding tests pass, 0 fail/error/skip | 45.009 |

The final API regression group includes registry/store/profile/capability/recovery/history/secrets/offboarding/admission/artifact/contracts tests. The 32-case focused rerun overlaps that group and adds an actual pinned-reader/maintenance recovery case; counts must not be summed as distinct tests. No application behavior changed after the final API/web/build gates. Only that additional test and documentation/evidence followed. The final web group includes all ten specified files plus connectedAssessmentProjection.test.ts.

Exact test and build commands are retained in api-final.json, api-maintenance-final.json, web-final.json and web-build-final.json. These are fresh Phase 4 results, not the historical Phase 2 full295/native11 counts. API emitted pre-existing pytest-asyncio/Starlette/assert-rewrite warnings; no required check was skipped. No worker/shared-runtime gate was needed because those sources were unchanged.

Browser verification used separate API 8174 / frontend 5175 with a new resolved test-owned root outside apps/api/data. The frontend's /api/v1/phase4-isolation response proved proxy destination and storage before removal. Only disposable registrations were removed. Attempt 3 retained history, unchanged neighbour, same-endpoint/token new ID, zero metadata calls from saving, one deliberate inert metadata check, empty/unreviewed new profile and explicit policy review. Report reload displayed the original target label and exact captured prompt/response without new work. Screenshots/AX observations checked desktop 1280 and narrow requested 375 (360 CSS-pixel content width), Cancel focus, wrapped controls, collapsed diagnostics and no horizontal overflow. Browser UI logs are summarized in browser-verification.md; final fixture facts are in browser3-final-isolation.json. Only owned temporary processes were shut down; their ports are absent from final-listeners.json.

## Deletion guarantees and retained history

A successful 204 guarantees active connection rows (URL, protected ciphertext, authenticated checked metadata) and reviewed profile are removed from the two owned stores, compacted, and WAL checkpoint/truncation completed. Completed tombstones retain only ID/revision/state for guarded repetition. The operation never decrypts a credential. Busy/failing maintenance returns 503 and retains a durable unusable intent; deliberate same-revision retry or the next controlled API startup resumes it. A corrupt/unavailable store remains fail-closed; no credential backup is created or restored. v1 data is read without migration; the next registry write migrates transactionally to v2. Downgrading to old v1-only binaries after migration is unsupported and fails closed.

SQLite maintenance addresses owned active files/deleted/free pages/WAL under lifecycle exclusion; it cannot promise erasure of prior filesystem-deleted journals, SQLite/OS/allocator memory, SSD blocks, NTFS history, paging, external backups or snapshots. Old readers can retain snapshots until they close; success is withheld when they block checkpointing. Browser HTTP responses use no-store, tokens remain write-only and browser storage gets only a nonsecret invalidation epoch. No general forensic-memory erasure claim is made.

Historical endpoint references intentionally remain in immutable captures (binding.base_url), frozen target-input.json (base_url and policy_entries), stage/run artifacts and their sealed RunStore evidence. Saved names/IDs/profiles/metadata in historical artifacts remain as evidence. Those retained historical copies and the independently owned destination allowlist are not an active reusable registration. Historical stores are not silently rewritten to remove URLs. Credentials are handed to owned workers through the existing private pipe, not added to reports; active/uncertain/private-writer ownership blocks deletion until settled or explicitly resolved. No history token copy is introduced.

Target-owned .env credentials, provider settings, consent/destination policy and listeners are untouched. Re-onboarding is manual and creates a new ID with no prior trust/profile; explicit authenticated check and current-bound human policy review are still required. Startup remains non-registering.

## Preservation and acceptance

Baseline and final listener inventories have the same operator PIDs: API 5064, frontend 16304, Document 4196, Inventory 4640, Service 12280. No existing group/listener was stopped or restarted. Read-only operator registry GETs retain all three documented registrations with STORED credentials and reviewed profile revisions Document 1 / Inventory 3 / Service 1. Private .env values, tokens and ciphertext were neither inspected nor fingerprinted for evidence. Preservation is supported by restricted write scope, public projections and listener ownership; no new forensic/private-file attestation or repeat of Phase 3 live acceptance is claimed.

P4-01–P4-12 and UI-01–UI-10 evidence mapping is recorded in the implementation manifest. Phase 3 remains CLOSED on operator acceptance. Phase 4 implementation acceptance: PASS after final artifact/link/whitespace/preservation checks. Existing operator API is intentionally still the old loaded process; these backend source changes take effect at the next operator-controlled restart, outside this assignment's no-restart boundary. This does not require deleting or re-registering any current target.

All changes remain uncommitted and unstaged. No current operator target was removed, replaced, recreated or used for a destructive demonstration.

## Delivery follow-up and final checks

A final two-line progress correction labels an owned deletion “Offboarding target…” and keeps the disabled connection button from saying “Checking…” during deletion. This is the only application edit after web-final; web-progress-final reran both affected detail/offboarding suites: exit 0, 29 passed, zero failures/errors/skips, 16.801 seconds. web-build-delivery reran TypeScript/Vite: exit 0, 3.507 seconds. No backend behavior changed after api-final; api-maintenance-final adds one pinned-reader test and passes all 32 offboarding cases. These delivery checks supersede the earlier “no application behavior changed” sentence for the frontend progress text only.

Context-free handoff is Documents/CONNECTED_TARGET_PHASE4_HANDOFF.md; the current PHASE4_START_PROMPT.md describes implemented behavior and preserves the original assignment in the evidence directory. Manifest emission hashes only explicit nonsecret source/test/document/reference paths, never private settings, data stores, tokens or ciphertext. packet-check and diff-delivery gate records retain exact command/cwd/start/exit/duration for current-file hashes, local Markdown links, all acceptance/UI rows, public registration/profile equality, unchanged listener PIDs, isolated-browser final facts and git diff --check. The final delivery check is rerun after emitting the manifest. Git line-ending advisories on existing LF/CRLF files are not whitespace errors. Source/test/doc changes remain uncommitted; no operator-process restart, production DELETE or new assessment occurred.
