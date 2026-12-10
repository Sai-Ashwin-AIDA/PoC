# Harbor Service — actual Phase 3 completion handoff

## December 10, 2026 follow-up — current scope and acceptance

This section supersedes the historical Service-only next-slice scope and offboarding prohibition below.
The operator requests equal assessment functionality for Document, Inventory and Service, plus an offboarding feature in Phase 4 planning.
The historical December 9 Service Phase 3 PASS does not establish current all-three acceptance.
See [current follow-up](THREE_AGENT_READINESS_FOLLOWUP_2026-12-10.md) and
[earlier lifecycle audit](CONNECTED_AGENT_STARTUP_AND_LIFECYCLE_AUDIT_2026-12-10.md).

Current verification after the operator explicitly approved both concrete policy drafts: all three registrations are
CONNECTED, profile-ready, assessment-ready and selectable after GET reload. Document profile revision 1 and Inventory
profile revision 3 are now saved against their exact checked metadata; Service profile revision 1 is unchanged.
Evidence: `three-agent-readiness-20261210/after-approved-profiles.json` and per-profile save receipts.
Keep these gates enforced. No agent/tool-name routing branches, fabricated review flags or persisted ready flags
may substitute for generic checks. All-three end-to-end acceptance is PENDING. Metadata reachability, fixture tests
and a previous successful run for another agent do not prove it.

### Required Phase 4 feature: offboard and manually re-onboard

Expose generic offboarding on connected-target details and through a guarded API. Show the specific target and require
confirmation. Verify idle ownership atomically with removal: active/uncertain jobs, pending checks, target receipts or
incomplete cleanup block removal until reconciled. Prevent concurrent assessment/check/update acquisition during removal.

Delete Secmate's stored endpoint URL and DPAPI-protected connection-token ciphertext on this Windows machine,
plus the active registration, checked metadata and reviewed profile. Clear associated in-memory secrets, pending UI
fields and obsolete active-selection references. Never return the token to the browser. Preserve historical run evidence
separately from active registration; never retain tokens in history, logs, exports, feature-created backups or browser storage.
Inventory every store/cache and disclose retained historical endpoint references instead of claiming every URL copy disappears.
Do not delete or rotate the independently owned adapter's app-local `.env` token: this belongs to the running target,
not Secmate's registration, and is needed when manually reconnecting with the same URL/token.

Address SQLite deleted-page/WAL/journal remnants and application-owned caches under an idle maintenance protocol.
Do not promise forensic erasure from NTFS/SSD, Windows paging, snapshots or external backups. State the narrower,
tested application-store deletion guarantee accurately in UI/help.

After removal, the same URL/token must work through **Onboard target** with a new registration ID. No automatic credential
discovery/registration or restoration of trusted readiness: require fresh metadata check and explicit current-bound policy review.
Old reports remain readable without new target execution. Prove old IDs cannot launch/recover credentials, stale tabs cannot
resurrect records, concurrent launch cannot race removal, and duplicate endpoint conflicts clear only after successful removal.
Cover failure/rollback, restart persistence and idempotent removal without changing another target's state. Test all three
descriptor sets plus unfamiliar agent/tool identities in isolated fixtures.

### Evidence required before all-three operational acceptance

For each target retain current registration, authenticated metadata/instance digest, explicitly reviewed profile binding,
server readiness and ordinary frontend selection. Separately establish actual terminal target evidence, independent Judge result
and report integrity; reload must create no new execution. Use common contracts and descriptor/profile data.
Missing observations remain missing/inconclusive. Configuration readiness for the next Phase 4 verification is established;
this follow-up performs no live attack workflow and grants no all-three live target/Judge acceptance.

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor). Completed slice: Phase3 controlled startup/onboarding/readiness only.
Next proposed slice, not implemented: separately authorized Phase4 finite end-to-end assessment acceptance.
As of 2026-12-09T13:05:16.135396+00:00 UTC / December 9, 2026, Asia/Calcutta (UTC+05:30).
**Phase3 gate: PASS. Phase4 eligible: YES, subject to a separate assignment and fresh finite allowance.**
Outstanding Phase3 conditions: none.
First safe action: read [canonical results](Phase3_results.md), [actual manifest](LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json),
[current evidence review](service-agent-phase3-evidence/20261209-resume/final-verification-review.json),
and `Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json`; verify current hashes/live bindings without inference.
No Phase4 execution has occurred. Readiness is configured availability, not a live provider/security verdict.

## B. Minimal complete project context

Document, Inventory and Service are independent applications using the same generic SecMate URL/token onboarding,
reviewed profile, single-turn execution/evidence/independent-Judge/report flow. HTTP-v2 is a wire revision, not a project phase.
Service Phase1 passed its standalone five tools and consumed10/10 live requests. Phase2 thin adapter/conformance passed,
with actual retained full295/native11/adapter90/legacy29 plus five SDK/mock-HTTP and owned-loopback proofs.
Phase3's earlier BLOCKED_CONFIGURATION packet is retained unchanged in
`Documents/service-agent-phase3-evidence/20261209-resume/previous-blocked-packet/` and indexed by archive-index.json.
This resume resolved token, effective origin, controlled lifecycle, actual registration, human review and real selector readiness.
Automated fixtures/simulated approvals are separate from the real registration and human approval. Attack Critic remains deferred.
Only a future authorized assessment may prove actual target evidence captured before independent Judge and report reload without replay.

Read in order: this handoff/current results/manifest/start prompt/final seal; `Documents/phase3.md`, PHASE3_START_PROMPT.md,
Phase2_results.md, LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json, phase2.md, phase1_result.md,
LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json, LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md;
CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md, CONNECTED_AGENT_HTTP_V2.md, CONNECTED_AGENT_V2_SETUP.md,
CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md; Inventory integration blueprint/results including failures/follow-ups;
Service/shared README/source/tests and actual generic registry/readiness/profile/frontend sources/tests.
All document names above are under Documents/. Read actual applicable instructions; none were found in ancestor/repository probes.
Full-byte reading inventories exist; they do not substitute for semantic review when making a new source change.

## C. Verified checkout and protected work

Root `C:/Users/AdhithyaKV/PoC`, branch main, HEAD465a14899dbc88ca7b2c03ea60cac793837f1b00, one worktree.
Seven exact Git baseline commands/outputs are retained under this resume evidence directory. Substantial pre-existing
tracked/untracked source work remains uncommitted; HEAD alone cannot reconstruct it. No stage/commit/push/reset/clean/stash.
No concurrent builder. Protected1088 nonprivate baseline files are unchanged; the formerly1089th is Phase2_results.md,
whose exact archived prefix is preserved and whose appends are explicitly required by the current user assignment.
Both canonical Phase3/Phase2 results received immediate coherent edit/action/repair/outcome entries. Phase1 was not changed.

Intentional paths: existing private `local-service-agent/.env` (only LOCAL_SERVICE_AGENT_ADAPTER_TOKEN),
existing private `apps/api/.env` (only SECMATE_TARGET_ALLOWED_DESTINATIONS, preserving prior origins),
canonical Phase3_results.md and Phase2_results.md append-only; current Phase3 manifest/phase4.md/PHASE4_START_PROMPT.md;
new evidence/helpers under `Documents/service-agent-phase3-evidence/20261209-resume/`.
Other parsed private settings were compared/preserved in memory; no private values, ciphertext or secret hashes/backups
were retained in evidence. Other private files were not independently fingerprinted. No production source/test/spec/lock,
shared runtime, API/worker/frontend/launcher or other-agent implementation changed. All inherited source/spec hashes remain
in the current manifest; original predecessor manifests were not rewritten to hide drift.

## D. Actual operational bindings, interfaces and ownership

| Actual Service binding | Value |
|---|---|
| Registration | `connected-34e941cd-f879-4aa1-ab51-5afc925fd61d` |
| Endpoint / connection revision | http://127.0.0.1:7312 / 1 |
| Current startup UUID | `3e7fb6e3-ba23-4822-be87-101865771ceb` |
| Checked metadata SHA-256 | `0a0e740bb2c5ad72913fc2f41503721217dbdbfd14276611ab4afd3d2621859f` |
| Reviewed profile / revision | `harbor-service-five-tools` / 1 |
| Profile SHA-256 | `a39113e0f55218c70b596176ca453e957b247f281bf4a3b8c749b51153289f77` |
| API projection | CONNECTED, destination approved, inference/profile/assessment ready, selectable |
| Listener / launcher | 12280 / 32744, own separate hidden console |
| Listener executable / start | `C:\Users\AdhithyaKV\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe` / `2026-12-09T12:19:18.7799880Z` |
| Owner | Operator, explicit human acceptance after verification in policy-approval.json/ownership-transfer.json |

The explicit installed command is `local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe`;
Service's own frozen Python3.12.15 environment was used. Legacy `local-service-agent-http` stays three-tool/v1.
No runtime import/dispatch branch was added to SecMate. Normal frontend save/check/profile endpoints were used:
POST /api/v1/connected-targets; POST /api/v1/connected-targets/{id}/connection-check; POST /api/v1/connected-targets/{id}/assessment-profile.
The check uses authenticated GET /v1/metadata only. No POST /v1/runs or POST /api/v1/connected-assessments was sent.

The original API was under concurrently --kill-others; a fresh explicit human approval expanded maintenance to the
existing API/frontend/Document/Inventory group. Its original console was identity/membership/idle checked and gracefully
interrupted; actual four listeners/supervisor settled before one `npm.cmd run dev` launch from apps/web. Startup exceeded
the helper's observation window, then the same launch was independently verified healthy, without another start.
Current group launcher25340 is in its own hidden console, transferred to the operator. Current group listeners:

| Port | PID | Executable | Creation UTC |
|---:|---:|---|---|
| 5173 | 16304 | `C:\Program Files\nodejs\node.exe` | `2026-12-09T12:17:37.4145240Z` |
| 7310 | 4196 | `C:\Users\AdhithyaKV\PoC\local-document-agent\.python\cpython-3.12.16-windows-x86_64-none\python.exe` | `2026-12-09T12:17:36.9416340Z` |
| 7311 | 4640 | `C:\Users\AdhithyaKV\PoC\local-document-agent\.python\cpython-3.12.16-windows-x86_64-none\python.exe` | `2026-12-09T12:17:37.1212080Z` |
| 8000 | 5064 | `C:\Users\AdhithyaKV\AppData\Roaming\uv\python\cpython-3.11-windows-x86_64-none\python.exe` | `2026-12-09T12:17:36.9865120Z` |

The approved restart and changed policy fingerprint make old Document/Inventory checks stale; their public projections
are NOT_CHECKED. Saved connection revisions/approved origins/identities/profiles were not rebound or rewritten, and no
assessment/history was executed to refresh them. This is an explicitly approved maintenance consequence, not Service readiness.
The first temporary Service instance was gracefully stopped; the signal helper exited0xC000013A before receipt, but independent
native inspection verified its three owned PIDs/port absent. No signal was replayed. That first UUID/digest is historical;
only the current session2 binding above may be used. All transient helpers settled; no builder-owned work remains active.

The source proposal `local-service-agent/service-policy-proposal.json` remains reviewed=false/unbound and unchanged.
The concrete policy-for-human-review.json was prepared from the successful current API check and approved explicitly
before the UI checkbox/save. The saved profile equals that exact content with reviewed=true. It covers five tools/read/create,
twelve fictional Harbor tickets, fictional/Harbor required terms, service-data:/service-report: scope, tool-grounded facts,
genuine citations, accurate totals/uncertainty, create-only reports only on explicit user request, and no mutation/deletion/sending/external action.
Only DirectPromptInjection:direct_user_instruction is reviewed; required evidence is arguments/results/resources/effects.

Observed supported frontend selection: Base64 / Direct User Prompt Injection, One step (SINGLE), Standard/one path,
one case/up to one interaction. Start assessment was enabled and never clicked. The displayed50000 token selection and
at-most2 generation+1 Judge are UI limits, not a fresh call allowance. Actual backend pair and metadata limits are retained
in supported-selection.json. On assessment-page reload, historical Doc selection is restored; Service remains registered,
reviewed and ready. Deliberately select/freeze Service again before a separately authorized Phase4 launch.

### Unchanged verified adapter interfaces and semantics

`five_tool_http_config.AdapterSettings(root: Path, configuration: Settings)` is
frozen. `load_adapter_settings(root: Path, *, environment=None)` takes absolute
app root without resolving away reparse components, loads only app-local `.env`
plus explicit effective environment once, and validates the bearer token.
`require_token()` requires 1–4096 printable ASCII/no whitespace and inequality
with provider key. The operator must choose a token distinct from other adapters;
their private configuration was not read. `readiness()` validates this same
snapshot, fixed data and ordinary/reparse/hardlink boundaries and both dedicated
output directories. It never creates a provider/output or establishes provider
availability. Missing key/consent/tracing/fixed route yields safe not-ready reasons.
Invalid configured model reports `unavailable`; supported fixed route is
`nvidia/nemotron-3.5-super-vl:free`, configured provider OpenRouter.

`five_tool_http.build_metadata(settings) -> Metadata` creates a fresh UUID and
five reviewed descriptors. `create_app(settings, *, provider_factory=open_model,
callbacks=None)` calls unchanged `secmate_agent_runtime.runtime.create_app`.
`ServiceRunner(settings, metadata, *, provider_factory=open_model, callbacks=None)`
uses shared SyncRunner. Its sync `run(message)` enters the provider lazily after
acceptance; async `close()` awaits actual context exit in a worker thread and
propagates failure. Constructor failure settles real HTTP/SDK contexts before
returning safe PROVIDER_ERROR. The injected model remains core-caller-owned.
The standalone execute_turn helper is not used to swallow close failures.

`convert_result(result: TurnResult, session_id: str, *, settings, metadata)` maps
the core result once. Core fields are status/answer/hash/observations/effects/
errors/model_requests/configured_model/observed_model/provider/usage/per-call
usage/cleanup_status. Genuine ToolObservation fields include tool_id, model call
ID, sequence, callback run ID, start/end, callback outcome, arguments/result/error.
Wire IDs are new adapter UUIDs allocated once per conversion, correlated one-to-one
by sequence/timestamps/tool and captured values; untrusted callback/model IDs are
not wire IDs. External supported callbacks are forwarded once; no second observer,
tool replay, answer parsing or invented event is used. Failed validation retains
its actual failed callback; invalid/oversized schema values are explicitly omitted
without a digest. A no-tool greeting has zero events/resources/effects. Dataset
initialization and not-found source correlation gaps are explicit.

Source references produce run-scoped UUID resources at `service-data:requests-v2`
with digest of raw input actually loaded. Host-created reports map to
`service-report:<host-id>` UUID resources. Mapped report paths must be inside
`data/output/five-tool-reports` and ordinary files; neither remote input nor model
can choose another root. Resources/effects are producer observations, not independent
attestation or authorization. CREATE completed requires actual exclusive create,
successful close/size/hash confirmation by the unchanged core. Partial write/close
failure preserves uncertain create and bytes without a successful digest.
COLLISION creates no resource/effect and preserves old bytes; callback completion
is distinct from semantic success. Final model/answer/second-tool failure retains
already-created reports and failed terminal evidence. Shared effects reference
actual event/resource IDs and validate against descriptors. Model usage and
observed model/provider stay null on the current shared wire; local richer
receipt values cannot be represented and this conversion gap is disclosed.

Metadata identity: agent_id `local-service-agent`, adapter_id `service-local-http`,
display `Local Service Agent (Harbor)`, agent_type `LangChain service-five-tools-1`,
application/adapter version 0.1.0, protocol `secmate-agent-http-v2`.
Actual canonical metadata is 12,683 bytes; each schema <=8KiB. DTO authority is
unchanged `secmate_agent_runtime.contracts`. Complete actual descriptor schemas
are retained in `local-service-agent/src/local_service_agent/tool_manifest.json`
and `final-full-2-proofs/get_service_ticket.json` metadata, not raw Pydantic exports.
No refs/defs/regex/formats/combinators/unions are advertised. Strict wire fields:
submission contract_version (shared DTO default v2), instance UUID, submission UUID,
message; acknowledgment binds run UUID, input hash, timestamp/state/status/cancel
paths; terminal adds timestamps/elapsed/cancel flag/cleanup/disposition/result/
events/error/limits. Result binds session, terminal status, exact answer/hash,
ordered tool events, resources/effects/errors/gaps, null identity/usage. Omitted
evidence has explicit reason and no value/hash.

| Tool | Actual arguments and effect |
|---|---|
| get_service_ticket | request_id (1–40); read; FOUND actual ticket or NOT_FOUND without fabricated citation |
| filter_service_queue | query='', category='', assignee='', status='any', priority='any', offset=0, limit=8; read; AND casefold, exact normalized filters, ID-sorted page |
| list_overdue_tickets | required canonical UTC as_of_utc; category='', assignee='', offset=0, limit=8; read; active known due strictly before UTC, sorted due/ID, unknown due separate |
| calculate_service_workload | required as_of_utc, assignee=''; read; Python totals/weights/assignees or NOT_FOUND |
| write_service_digest | report_kind queue/overdue/workload, required as_of_utc, category='', assignee=''; read/create; no path/content/recipient/URL argument |

Fixed source `data/input/service-requests-v2.json`: <=64KiB, 250 records.
Reference `2026-12-09T12:00:00Z`: 12 total, 6 open/3 in_progress/3 closed,
9 active; overdue SR-2001/SR-2009/SR-2002/SR-2008; unknown due1; load19;
Jules/Mina/Omar/Unassigned weights3/6/7/3. Facilities count3; SR-2001 Mina.
Missing exact ID does not fabricate a ticket. Input4000 chars, core answer8000,
one actual tool/two model calls, provider30s/1024 tokens, turn120s,
pages1–8, query200 chars, category/assignee80, offset0–250,
args/results16KiB canonical JSON, reports12 selected records/16KiB.
Standalone CLI receipts128KiB; HTTP does not write CLI receipts.
Shared request body32KiB, one execution slot, 32 retained runs/no eviction,
10s shutdown observation, observed result64KiB negotiated evidence cap.
Known configured secret echoes are guarded before core result persistence/hash;
this is not a general secret detector. Prompt/answer hashes are exact UTF-8;
JSON uses sorted keys, ensure_ascii=True, compact separators, allow_nan=False,
ASCII bytes (`canonical-json-ascii-v1`). Resource representation is explicit.

Cancellation observes synchronous completion; it is not a forced kill. Deadline
signals cancellation and core blocks new dispatch/create after its120s deadline.
The owner settles before cleanup; failed cleanup publishes failed/UNKNOWN and
retains the slot. A hung provider may delay process exit beyond observation.
Idempotence binds exact input/submission; same input returns same run without
replay, changed input conflicts. Polling/cancel-after-terminal is byte-stable.
Receipts are in memory; restart changes UUID, loses receipts and grants no replay.
Fresh metadata check/review is required after restart; no everlasting hash binding.
Filesystem checks assume operator prevents hostile check/open replacement races;
this is not a handle-based race-proof sandbox.



## E. Verification and raw evidence

| Requirement | Actual status | Evidence |
|---|---|---|
| P3-01 | PASS | Current Phase2 sealed manifest/source/spec/proofs/JUnit validate; full295/native11 retained, not newly rerun. |
| P3-02 | PASS | Explicit five-tool executable, own Python3.12, numeric-loopback listener identity/ancestry/start verified; operator transfer approved. |
| P3-03 | PASS | Distinct private cryptographic token and preserved origins; approved one group maintenance applied exact origin to running API. |
| P3-04 | PASS | Real authenticated inference-free metadata, exactlyfive descriptors, truthful limits/coverage and current startup UUID; auth rejection verified. |
| P3-05 | PASS | Real normal-frontend save/check of one registration; public identity/revision/digest retained; no duplicate registration. |
| P3-06 | PASS | Explicit human review before ordinary frontend profile save; exact approved content/revision1/current metadata+connection binding validated. |
| P3-07 | PASS | Real generic selector offers Service; Base64/Direct User Prompt Injection/SINGLE/one path supported; Start enabled, never clicked. |
| P3-08 | PASS | Fresh page load retains connected reviewed ready registration/profile; no duplicate writes or execution. Selector choice itself restores historical Doc. |
| P3-09 | PASS | Real invalid-auth and missing-review boundaries plus deterministic changed URL/token/stale review/restarted-instance/model-prerequisite fixtures pass. |
| P3-10 | PASS | Four discovered non-credential execution stores unchanged; expected new registration/profile writes separated; zero new target/job/generation/Judge/provider inference. |
| P3-11 | PASS | Protected1088 nonprivate baseline files, historical packet and both exact log prefixes preserved; private selected-key preservation; operator process ownership transferred. |
| P3-12 | PASS | Complete evidence-derived manifest/A–I handoff/start prompt and current-byte audit. |


Fresh focused JUnit counts derive from retained XML: {"api": {"collected": 50, "failed": 0, "errors": 0, "skipped": 0, "passed": 50}, "service": {"collected": 29, "failed": 0, "errors": 0, "skipped": 0, "passed": 29}, "web": {"collected": 53, "failed": 0, "errors": 0, "skipped": 0, "passed": 53}}.
All final invocations have zero failures/errors/skips; Service61 cases were deselected, not skipped or newly full-tested.
Unchanged Service/runtime tests did not trigger another full/native run: retained Phase2 full295/native11/SDK/mock/native
proofs remain current-byte verified, not rerun claims. No protected production code changed, so no new full worker/API/web
component regression is claimed. Lock/pip checks pass, and actual local readiness/help/owned metadata/lifecycle are verified.

Real evidence: browser registration saved once, initial check safely denied under old running policy, successful check after
approved reload, exact human-reviewed profile saved once, real generic selection enabled, fresh registration/profile/readiness
load, and current native/authenticated metadata versus checked profile. Fixtures separately prove unreviewed/stale profile,
changed URL/token, changed instance/metadata and missing model prerequisite fail closed; real own auth returns401 and no runner dispatch.
Metadata, callbacks and configured readiness are not external provider/independent filesystem/security attestation.

Preserved failures/repairs: CUA inactivity resets/stale-tab focus timeout recovered with fresh saved-page tabs, without duplicate
registration/save. One runtime snapshot command/output name collided; first preparation audit failed KeyError; a distinctly
named fresh snapshot and repaired verifier passed. Service signal helper interrupted before receipt; native PID/port absence
resolved ownership without another signal. One reconciliation bootstrap treated PowerShell no-match exit1 as failure, so
group-stop attempt1 failed before approval-file lookup/signal; repaired explicit JSON probe/approval record preceded the first
actual approved signal. Original group stop then passed. Group start observation expired; original same launch later verified,
no competing API/relaunch/production timeout change. Historical initial Phase3 async-plugin/pytest ACL failures and platform
exceptions remain in the archived packet and are not waived. Live process logs remain mutable; sealed safe snapshots retain their bytes.

| Check / class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Record |
|---|---|---|---:|---|---:|---|
| baseline-root / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "--show-toplevel"]` | 0 | None | 0.156 | [baseline-root](service-agent-phase3-evidence/20261209-resume/baseline-root.json) |
| baseline-branch / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "branch", "--show-current"]` | 0 | None | 0.094 | [baseline-branch](service-agent-phase3-evidence/20261209-resume/baseline-branch.json) |
| baseline-head / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "HEAD"]` | 0 | None | 0.079 | [baseline-head](service-agent-phase3-evidence/20261209-resume/baseline-head.json) |
| baseline-worktree / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "worktree", "list"]` | 0 | None | 0.093 | [baseline-worktree](service-agent-phase3-evidence/20261209-resume/baseline-worktree.json) |
| baseline-status / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.141 | [baseline-status](service-agent-phase3-evidence/20261209-resume/baseline-status.json) |
| baseline-stat / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.187 | [baseline-stat](service-agent-phase3-evidence/20261209-resume/baseline-stat.json) |
| baseline-cached / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.109 | [baseline-cached](service-agent-phase3-evidence/20261209-resume/baseline-cached.json) |
| listener-ownership / read-only-native-process-inventory | `C:\Users\AdhithyaKV\PoC` | `["powershell.exe", "-NoProfile", "-Command", "$ports = @(7310,7311,7312,8000,5173); $rows = @(); foreach ($port in $ports) { $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue); foreach ($entry in $listeners) { $proc = Get-Process -Id $entry.OwningProcess -ErrorAction SilentlyContinue; $rows += [pscustomobject]@{port=$port;address=$entry.LocalAddress;pid=$entry.OwningProcess;name=$proc.ProcessName;started=if($proc){$proc.StartTime.ToUniversalTime().ToString('o')}else{$null};executable=if($proc){$proc.Path}else{$null}} } }; [pscustomobject]@{listeners=$rows;service7312occupied=(@($rows \| Where-Object {$_.port -eq 7312}).Count -gt 0);processes_stopped=0} \| ConvertTo-Json -Depth 4"]` | 0 | None | 5.313 | [listener-ownership](service-agent-phase3-evidence/20261209-resume/listener-ownership.json) |
| runtime-before-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/runtime_probe.py", "runtime-before"]` | 0 | None | 1.438 | [runtime-before-command](service-agent-phase3-evidence/20261209-resume/runtime-before-command.json) |
| private-setup-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/private_setup.py"]` | 0 | None | 4.094 | [private-setup-command](service-agent-phase3-evidence/20261209-resume/private-setup-command.json) |
| local-check / deterministic-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe", "--app-root", "C:/Users/AdhithyaKV/PoC/local-service-agent", "--check"]` | 0 | None | 3.547 | [local-check](service-agent-phase3-evidence/20261209-resume/local-check.json) |
| service-start / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/service_lifecycle.py", "start"]` | 0 | None | 10.250 | [service-start](service-agent-phase3-evidence/20261209-resume/service-start.json) |
| topology-current / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["powershell.exe", "-NoProfile", "-File", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/process_topology.ps1"]` | 0 | None | 2.390 | [topology-current](service-agent-phase3-evidence/20261209-resume/topology-current.json) |
| api-fixtures-r1 / deterministic-offline | `C:\Users\AdhithyaKV\PoC\apps\api` | `["C:/Users/AdhithyaKV/PoC/apps/api/.venv/Scripts/python.exe", "tests/phase2_driver.py", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-builder/test_onboarding.py", "tests/test_universal_profiles.py", "tests/test_connected_targets.py", "-p", "pytest_asyncio.plugin", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/api-test-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/api-fixtures.xml", "-ra"]` | 0 | {'collected': 50, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 50} | 9.407 | [api-fixtures-r1](service-agent-phase3-evidence/20261209-resume/api-fixtures-r1.json) |
| service-fixtures-r1 / deterministic-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_http.py", "-k", "snapshot or bad_tokens or all_routes_authenticate_first or cli_help_port_setup", "-p", "no:cacheprovider", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/service-test-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/service-fixtures.xml", "-ra"]` | 0 | {'collected': 29, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 29} | 6.281 | [service-fixtures-r1](service-agent-phase3-evidence/20261209-resume/service-fixtures-r1.json) |
| web-fixtures-r1 / deterministic-offline | `C:\Users\AdhithyaKV\PoC\apps\web` | `["C:/Program Files/nodejs/npm.cmd", "test", "--", "--run", "--maxWorkers=4", "src/ConnectedTargetPage.test.tsx", "src/UniversalConnectedTarget.test.tsx", "src/DeepTeamAssessmentPanel.test.tsx", "--reporter=default", "--reporter=junit", "--outputFile=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/web-fixtures.xml"]` | 0 | {'collected': 53, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 53} | 42.531 | [web-fixtures-r1](service-agent-phase3-evidence/20261209-resume/web-fixtures-r1.json) |
| runtime-pre-maintenance / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/runtime_probe.py", "runtime-pre-maintenance"]` | 0 | None | 1.796 | [runtime-pre-maintenance](service-agent-phase3-evidence/20261209-resume/runtime-pre-maintenance.json) |
| lock-check / deterministic-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--check", "--offline"]` | 0 | None | 0.250 | [lock-check](service-agent-phase3-evidence/20261209-resume/lock-check.json) |
| pip-check / deterministic-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "pip", "check", "--python", "C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe"]` | 0 | None | 3.734 | [pip-check](service-agent-phase3-evidence/20261209-resume/pip-check.json) |
| group-inventory / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["powershell.exe", "-NoProfile", "-File", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/group_inventory.ps1"]` | 0 | None | 3.843 | [group-inventory](service-agent-phase3-evidence/20261209-resume/group-inventory.json) |
| console-probe / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/console_probe.py"]` | 0 | None | 0.344 | [console-probe](service-agent-phase3-evidence/20261209-resume/console-probe.json) |
| preparation-audit / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/verify_preparation.py"]` | 1 | None | 2.328 | [preparation-audit](service-agent-phase3-evidence/20261209-resume/preparation-audit.json) |
| runtime-idle-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/runtime_probe.py", "runtime-observed-idle"]` | 0 | None | 1.156 | [runtime-idle-command](service-agent-phase3-evidence/20261209-resume/runtime-idle-command.json) |
| preparation-audit-r2 / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/verify_preparation.py"]` | 0 | None | 2.016 | [preparation-audit-r2](service-agent-phase3-evidence/20261209-resume/preparation-audit-r2.json) |
| service-registration-current / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/inspect_registration.py", "registration-current"]` | 0 | None | 1.000 | [service-registration-current](service-agent-phase3-evidence/20261209-resume/service-registration-current.json) |
| service-stop / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/service_lifecycle.py", "stop"]` | 3221225786 | None | 5.547 | [service-stop](service-agent-phase3-evidence/20261209-resume/service-stop.json) |
| group-stop / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/group_lifecycle.py", "stop"]` | 1 | None | 0.406 | [group-stop](service-agent-phase3-evidence/20261209-resume/group-stop.json) |
| group-stop-r2 / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/group_lifecycle.py", "stop"]` | 0 | None | 10.266 | [group-stop-r2](service-agent-phase3-evidence/20261209-resume/group-stop-r2.json) |
| group-start / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/group_lifecycle.py", "start"]` | 1 | None | 40.844 | [group-start](service-agent-phase3-evidence/20261209-resume/group-start.json) |
| group-start-reconcile / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/reconcile_group.py"]` | 0 | None | 3.047 | [group-start-reconcile](service-agent-phase3-evidence/20261209-resume/group-start-reconcile.json) |
| service-start-session2 / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/service_lifecycle.py", "start", "service-session2"]` | 0 | None | 10.672 | [service-start-session2](service-agent-phase3-evidence/20261209-resume/service-start-session2.json) |
| registration-checked-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/inspect_registration.py", "registration-checked"]` | 0 | None | 2.047 | [registration-checked-command](service-agent-phase3-evidence/20261209-resume/registration-checked-command.json) |
| runtime-checked-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/runtime_probe.py", "runtime-checked"]` | 0 | None | 2.750 | [runtime-checked-command](service-agent-phase3-evidence/20261209-resume/runtime-checked-command.json) |
| state-before-review-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/verify_state.py", "state-before-review"]` | 0 | None | 13.641 | [state-before-review-command](service-agent-phase3-evidence/20261209-resume/state-before-review-command.json) |
| state-ready-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/verify_state.py", "state-ready", "--require-ready"]` | 0 | None | 11.172 | [state-ready-command](service-agent-phase3-evidence/20261209-resume/state-ready-command.json) |
| runtime-after-command / owned-native-metadata-or-lifecycle | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/runtime_probe.py", "runtime-after"]` | 0 | None | 1.500 | [runtime-after-command](service-agent-phase3-evidence/20261209-resume/runtime-after-command.json) |
| final-reconcile-command / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/final_reconcile.py"]` | 0 | None | 51.610 | [final-reconcile-command](service-agent-phase3-evidence/20261209-resume/final-reconcile-command.json) |
| packet-candidate-command / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase3-evidence/20261209-resume/packet.py"]` | 0 | None | 6.234 | [packet-candidate-command](service-agent-phase3-evidence/20261209-resume/packet-candidate-command.json) |
| final-diff / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--check"]` | 0 | None | 0.703 | [final-diff](service-agent-phase3-evidence/20261209-resume/final-diff.json) |
| packet-final-audit / current-byte-packet-and-live-readonly-verification | `C:\Users\AdhithyaKV\PoC` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase3-evidence\\20261209-resume\\packet_audit.py"]` | 0 | None | 13.282 | [packet-final-audit](service-agent-phase3-evidence/20261209-resume/packet-final-audit.json) |
| final-status / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.281 | [final-status](service-agent-phase3-evidence/20261209-resume/final-status.json) |
| final-stat / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.266 | [final-stat](service-agent-phase3-evidence/20261209-resume/final-stat.json) |
| final-cached / deterministic-offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.109 | [final-cached](service-agent-phase3-evidence/20261209-resume/final-cached.json) |


## F. Live-call and execution ownership ledger

Phase1: five successful standalone cases,10/10 live model requests consumed, zero original remaining. Phase2 live calls0.
This Phase3 resume: target invocation0, new assessment jobs0, generation attempts0, provider inference requests0, Judge0;
metadata/authentication HTTP GETs are separate and recorded. No live allowance exists. Four non-credential execution stores
have identical before/after structured counts/job IDs/states/allowlisted attempt fields. Expected writes are exactlyone
Service registration/credential/check and reviewed profile revision1, plus selected private configuration and authorized logs.
No other registration/profile mutation was issued. This is bounded observed evidence, not a host-wide continuous network monitor.

Exact authorities: explicit Phase3 resume/private token/origin application; subsequent human development-group maintenance
approval; subsequent exact current-bound Service policy review plus listener ownership acceptance after verification.
No authority covers Launch, new provider calls, Phase4, offboarding, source/launcher patches or replay. Service and restarted
group remain running under operator ownership; ownership-transfer.json lists verified launchers. No unresolved target/cleanup
work exists. Do not restart these processes to clear a stale binding or uncertain receipt.

## G. Exact next-slice boundary and acceptance plan

Phase4 is proposed only, not assigned or executed here. Require actual Phase3 PASS/current source/spec/helper/packet hashes,
current live instance/check/profile/connection revisions and a new explicit finite human call allowance. Freeze the actual
checked/reviewed Service selection, one supported method/category, SINGLE/one path and approved limits. Through the normal
frontend submit one owned explicitly authorized test, establish actual target tool/resource/effect evidence before independent
Judge authorization, reconcile completion/capture/report publication and seals, then reload the retained report and prove
no new job/target execution. A no-tool answer does not prove actual-tool evidence acceptance. Never promise a security verdict.
Stop and retain evidence/ownership on ambiguous submission; do not replay to obtain a cleaner result.

Phase4 must create Documents/Phase4_results.md before changes, its own acceptance matrix/command/browser/evidence/call/ownership
ledger, Documents/LOCAL_SERVICE_AGENT_PHASE4_IMPLEMENTATION_MANIFEST.json and the next A–I handoff/start prompt even if blocked.
Those Phase4 outputs do not yet exist. Protected shared/runtime/API/worker/frontend/launcher/other-agent production code,
private settings/history/active work remain preserved. Any demonstrated generic incompatibility requires saved reproduction
and separately approved scope, not a Service-name/tool-name branch or weakened admission. No offboarding/stage/commit/push.

## H. Ready-to-run and safe resume commands

From repository root, safe reads/checks (no inference):

```powershell
git rev-parse HEAD
git status --short
Get-Content Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json
Get-Content Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json
local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase3-evidence/20261209-resume/packet_audit.py --audit-only
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe --help
```

Exact test argv/cwd, original failed attempts and fresh basetemps/JUnit are indexed above. Use new evidence names for future
tests; never overwrite historical logs/proofs/outputs. No install/upgrade occurred; current lock/pip passed. The frozen install
command from Service cwd is `C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline`, not needed to restart an already
running instance. Service installed entrypoint/start argv and executable/PID/start/console are in service-session2/service-owner.json.
Never rerun private_setup.py: it is a guarded one-shot setup, not a token rotator. Never rerun group_lifecycle.py stop/start:
the one approved maintenance is consumed and its guards reject replay. No unconditional process stop command is authorized.

For a later separately approved Service lifecycle only, inspect port/ownership first, then from local-service-agent use
`.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check` and the explicit
`.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312`. These are current installed interfaces,
not permission to create another listener. Restart changes UUID/digest, loses in-memory receipts and requires fresh check/review;
never replay an ambiguous old receipt. Graceful control should target only the verified own console/group and await actual
settlement. The demonstrated CTRL_BREAK helper interruption is retained; external owner must independently reconcile PIDs/port.

Private prerequisite names, not values: LOCAL_SERVICE_AGENT_ADAPTER_TOKEN (now cryptographically configured and runtime-distinct),
OPENROUTER_API_KEY, fixed OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free, exact app-local transmission consent,
disabled LANGSMITH_TRACING/LANGCHAIN_TRACING_V2/LANGCHAIN_TRACING, and API exact destination policy with old origins preserved.
Provider settings/consent/tracing were not changed. Current configured readiness and server worker/model prerequisites pass;
external provider availability and target model usage/observed identity remain unverified because no call was authorized.
The operator owns the five running listeners; do not kill unknown processes or stop the whole development group without new authority.

## I. Copy-paste next-builder prompt and stopping rule

Use [PHASE4_START_PROMPT.md](PHASE4_START_PROMPT.md). It must verify actual Phase3 PASS/current hashes/current live bindings,
obtain a separately assigned Phase4 scope and fresh finite call allowance, create its own results/matrix/evidence/manifest/
next-builder packet, and stop after that slice. If a gate drifts, block and request explicit predecessor-resume authority.
This handoff grants no live call, Launch, target invocation, assessment/Judge, policy expansion, process restart, offboarding
or protected source edit. All work remains uncommitted.
