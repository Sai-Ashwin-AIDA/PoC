# Universal connected-agent implementation results

**December 9 status update:** Inventory has now completed a saved shared-v2
assessment with sealed evidence and an independent Judge. Two external agents
are registered; Inventory is currently assessment-ready, while Document needs a
fresh check/reviewed v2 profile. See
[the current project status](CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md).
The earlier pending-acceptance statements below describe their dated verification
stages; the new retained-run evidence advances Inventory's minimum live milestone.

Implementation session: December 8, 2026. **Implementation and offline verification
complete; manual registration/live UI acceptance and historical human dispositions
remain pending.** The initial implementation's final gate groups returned exit zero, with the
two prerequisite skips below retained. No commit or push is
authorized or performed. Historical Document Phase 1–5 records are unchanged.

## Checkout and preservation

Verified root `C:/Users/AdhithyaKV/PoC`, branch `main`, HEAD
`465a14899dbc88ca7b2c03ea60cac793837f1b00`, one worktree. The initial checkout had
16 modified tracked files and untracked Inventory/Service packages and logs.
The exact seven requested Git commands and outputs are retained in
[`universal-agent-evidence/baseline.txt`](universal-agent-evidence/baseline.txt).
Pre-edit hashes of tracked documentation/source/tests and the existing untracked
target package sources/tests are in
[`baseline-hashes.json`](universal-agent-evidence/baseline-hashes.json).
No applicable `AGENTS.md` was found in the repository or ancestor locations.

Private `.env` files, provider keys, adapter tokens, existing runtime input/output,
saved reports and historical evidence were not overwritten. Tests use owned
temporary stores and deterministic providers; production listeners were not
started, stopped or reconfigured. Baseline hashing covered the paths above,
not the ignored private runtime databases. Service package source is preserved.

## Implemented boundaries

* A reusable `secmate-agent-runtime` package supplies strict shared v2 DTOs,
  restricted local schema checking, digest rules, an authenticated owned runtime,
  a configured LangChain Runnable runner and a synchronous completion observer.
* Document and Inventory HTTP CLIs use that same runtime. Their normal chat CLIs
  and tool implementations remain intact, with optional callback observation.
  Legacy `http_adapter.create_app` helpers and v1 historical decoding remain.
* The existing pinned gateway negotiates by protocol revision, with no agent-ID
  or tool-name dispatch. Existing destination approval, DPAPI/private handoff,
  request/body/call ceilings, no redirects/replay and UNKNOWN ownership remain.
* Operator-reviewed profiles live separately from the legacy registry. They bind
  checked metadata and connection revisions and travel inside the frozen
  selection through admission, worker, capture, independent Judge and publication.
  Stale bindings fail closed. Metadata cannot authorize policy or destinations.
* The existing selector/onboarding/report flow now renders shared capabilities,
  policies, events, resources, effects and evidence gaps. Saved report endpoints
  remain read-only. Generic policy generation/scope checks use the frozen profile.
* The starting WIP projection incorrectly treated Inventory/Service v1 metadata
  as Document-result-compatible. It now keeps registration/check compatibility
  while withholding execution until a compatible v2 profile is reviewed.
* The starting WIP generalized the historical `document_assessment_spec()`.
  That draft is retained as `connected_assessment_spec_proposal()`, while the
  exact original v1 policy is restored for historical readers. New v2 policy
  comes from the reviewed profile rather than editing historical semantics.
* A read-only review of the actual stored reports then exposed nine unreadable
  Phase 4 captures: their selected-policy and generator bindings also required
  the original historical functions. Those functions are restored behind legacy
  wrappers; reviewed v2 profiles continue through the generic implementation.
  AST comparison confirms both historical functions match baseline `465a148`.
  Frozen public-policy digest regressions now protect this compatibility.

## Evidence classification and focused observations

**Offline ASGI/core/tool evidence:** four initial Inventory checks passed in
1.91 s, including a regression rejecting the old Inventory result as a Document
v1 result. Inventory's first full run passed 33 tests in 2.76 s. Its expanded
focused suite passed six v2 checks in 4.69 s, including owner-task cancellation,
sync-thread ownership and cleanup failure. Document's shared-v2 read/create
check passed in 2.37 s using actual tools and deterministic model responses.

**Native loopback with deterministic providers:** the initial third-agent and
zero-tool managed pipeline test passed both cases in 83.52 s. It exercises real
Windows DPAPI, Job Objects/private handoff, the pinned gateway, actual Runnable
tool callbacks, capture before Judge authorization, durable publication and
reload with zero replay. Cooperative cancellation is a separate explicit owned
run. The later three-case run adds the actual Inventory binding and configured
local factory path and passes, as recorded below. These are not live model claims.

**Offline registry/schema evidence:** nine tests passed in 1.27 s. They reject
unreviewed profiles, remote schema refs/patterns and coercion, accept arbitrary
tool IDs and zero tools, invalidate checks/profile bindings after tool additions
or renames, and prove metadata cannot replace the approved policy/destination.

**Worker focused:** 3,441 selection/contract tests passed in 24.81 s; a broader
237-test connected-stage/DeepTeam/evidence/Judge group passed in 119.17 s.

**Browser fixtures:** initial focused UI checks exposed three obsolete WIP label
expectations; corrected tests now use generic declared effects. The first full
frontend suite passed 609 tests. Later shared-v2 arbitrary-tool/profile and report
digest checks passed seven focused tests; the final full gate is listed below.
These are intercepted/component fixtures, not manual live UI acceptance.

**Retained live evidence:** no new live-model or manual UI acceptance was run.
Historical Document Phase 5 observations and pending human dispositions are
preserved in their original results documents.

## Commands, failures and corrections

All final gate commands run from their component directories. The reproducible
[`run_gate.py`](universal-agent-evidence/run_gate.py) records exact argv, absolute
cwd, UTC start, exit code, wall duration and log path in each component JSON.
It sets `UV_NO_ENV_FILE=1`, disables auto-loaded pytest plugins for target gates,
and preserves API/worker driver isolation. Worker runs use the retained verified
160-case acceptance JUnit and a fresh owned synthetic-memory evidence root.

Observed repair attempts are retained rather than counted as passing gates:

| Attempt | Observed result / disposition |
|---|---|
| Local shared-package install with `--no-build-isolation` | Failed in all four environments: hatchling absent in runtime environments. Retried with normal isolated build and offline cache; succeeded without changing existing dependency pins. |
| Document `uv lock --offline`, default and old app cache | Failed because required pinned metadata was absent from those caches. One normal `uv lock` succeeded, adding only the shared package; subsequent offline checks passed. |
| Initial gate recorder startup | Four launch attempts failed before tests because Windows relative executable lookup used the parent cwd. Corrected by resolving executables against each component cwd. |
| First frontend build after edit | Failed on an inserted non-UTF-8 character. Encoding repaired; TypeScript and Vite build passed. |
| First focused API legacy readiness gate | 4 failed / 120 passed in 20.53 s. WIP assertions incorrectly expected v1 Inventory/Service execution compatibility; updated to require v2 migration. |
| First focused Document legacy HTTP gate | 1 failed / 47 passed in 7.95 s: startup test inspected the old manager's settings attribute. Updated to the shared metadata readiness interface. |
| First profile fixture gate | 2 failed / 7 passed in 1.61 s; then 1 failed with `-x` in 1.64 s. Eager HTTPX fixture responses could not supply raw streamed bodies. Replaced with the existing bounded streaming fixture; nine checks pass. |
| Diagnostic one-line Python quoting attempt | SyntaxError before executing the diagnostic; no runtime operation. Replaced by structured script input. |
| Worker collection log redirect | First path pointed outside the repository to a nonexistent directory and failed before execution. Corrected to the workspace evidence directory. |
| Initial full worker gate | Observed failures at collected items 63 and 4391: historical Document policy drift from starting WIP, and exact dependency-list assertion lacking the new shared package. Stopped the verified test-owned process tree after those repairs; no completed full count is claimed. The partial log is retained separately. |
| First attempt to stop the test-owned worker gate | Process-identity guard refused a mismatched PID; no process was terminated. The verified worker gate tree was then stopped. No production process was affected. |

## Final gates

Latest completed component observations are below. Final passing counts are:
Inventory **46**, Document **191 with 1 skipped**, API **945**, worker **5239 with
1 skipped**, and frontend **613 plus a successful build**. The repository
whitespace gate also passes. Earlier failed attempts remain in the same table.
JSON records contain the exact cwd, argv,
UTC start, wall time, exit and log; pytest/Vitest durations are in their logs.

| Component / command (component cwd) | Exit | Actual observation | Evidence |
|---|---:|---|---|
| Inventory: `.venv/Scripts/python.exe -m pytest -ra` | 0 | **46 passed**, 5.72 pytest s / 7.951 wall s | `inventory-final2-1.log`, `inventory-final2.json` |
| Inventory: `uv lock --check --offline` | 0 | Lock unchanged/valid; 0.106 wall s | `inventory-final2-2.log` |
| Inventory: `uv pip check --python .venv/Scripts/python.exe` | 0 | Installed dependencies valid; 0.518 wall s | `inventory-final2-3.log` |
| Document: `.tools/bin/uv.exe run --frozen --no-sync pytest -ra` | 0 | **191 passed, 1 skipped**, 33.97 pytest s / 35.893 wall s | `document-final2-1.log`, `document-final2.json` |
| Document: `.tools/bin/uv.exe lock --check --offline` | 0 | Lock valid; 0.106 wall s | `document-final2-2.log` |
| Document: `.tools/bin/uv.exe pip check --python .venv/Scripts/python.exe` | 0 | Installed dependencies valid; 1.753 wall s | `document-final2-3.log` |
| Frontend: `npm.cmd test -- --run --maxWorkers=4` | 0 | **613 passed** in 48 files; 134.34 Vitest s / 138.410 wall s | `web-delivery-1.log`, `web-delivery.json` |
| Frontend: `npm.cmd run build` | 0 | TypeScript/Vite pass; 5.863 wall s | `web-delivery-2.log` |
| API first full gate | 1 | **940 passed, 4 failed**, 767.83 pytest s / 770.491 wall s; cached-source rejection after the historical-policy repair during the run | `api-1.log`, `api.json` |
| API second full gate | 1 | **944 passed, 1 failed**, 1561.69 pytest s / 1565.298 wall s; linked standard-review child did not complete | `api-r2-1.log`, `api-r2.json` |
| API third full gate | 1 | **927 passed, 18 setup errors**, 1004.16 pytest s / 1008.535 wall s; the shared standard-review fixture subprocess exceeded its 30-second startup wait | `api-r3-1.log`, `api-r3.json` |
| Worker completed full gate | 1 | **5233 passed, 2 failed, 1 skipped**, 3341.05 pytest s / 3361.633 wall s | `worker-r3-1.log`, `worker-r3.json` |
| API fourth full gate | 1 | **943 passed, 2 failed**, 2399.75 pytest s / 2403.068 wall s; catalogue provenance startup timeout and linked-child startup before authorization | `api-final-1.log`, `api-final.json` |
| API repaired handover gate | 0 | **945 passed**, 1493.59 pytest s / 1495.979 wall s; completed before the final historical-wrapper repair | `api-handover-1.log`, `api-handover.json` |
| API post-historical-repair gate | 1 | **944 passed, 1 failed**, 1435.60 pytest s / 1437.986 wall s; legacy standard-review migration retry correctly refused after the test's preceding mocked run became uncertain | `api-closure-1.log`, `api-closure.json` |
| API final verified gate | 0 | **945 passed**, 1282.77 pytest s / 1287.085 wall s; includes native unseen-agent, zero-tool and actual Inventory managed pipelines | `api-verified-1.log`, `api-verified.json` |
| Worker post-historical-repair gate, before polling-fixture correction | 1 | **5237 passed, 2 failed, 1 skipped**, 4550.04 pytest s / 4569.575 wall s; ASGI child bridge failure and the existing 30-second fresh managed-process completion timeout | `worker-closure-1.log`, `worker-closure.json` |
| Worker final verified gate: `.venv/Scripts/python.exe tests/phase3_driver.py -ra` | 0 | **5239 passed, 1 skipped**, 3505.19 pytest s / 3518.238 wall s; gateway variants and fresh managed execution pass with original production limits | `worker-verified-1.log`, `worker-verified.json` |
| Repository: `git diff --check` | 0 | No whitespace errors; 2.271 wall s | `diff-delivery-1.log`, `diff-delivery.json` |

Document's actual skip remains `tests/test_filesystem.py:93`: Windows symlink
creation privilege/developer mode is unavailable. Worker's actual skip is
`tests/test_synthetic_chatmate_calendar_remediation.py:371`: the authentic frozen
predecessor archive is missing; preservation is not demonstrated. Neither is
counted as a pass or newly waived.

The worker's full failures were `test_fresh_managed_process_completes_with_real_gate_and_schema_pipeline`
(reading `ready.json` raised Windows PermissionError) and
`test_groq_retries_rate_limit_using_retry_after` (observed remaining delay
2.9839999999385327 s against 3 ± 0.01 s). A separate earlier focused managed
process attempt also exceeded its existing 30-second completion wait; that
observation remains recorded. The fixture now polls the same receipt within its
original 20-second startup deadline, and the rate-limit test uses its existing
FakeTime helper for both clock and sleep. No application timeout, authorization
lease, provider attempt, target retry or call ceiling was increased. The repaired
36-test group passes; its observed 1208.66-second duration is retained in
`worker-timing-repairs.log`.

The isolated standard-review fixture initially had 10 failures / 8 passes in
98.57 s because its Popen interceptor caught `platform.uname()`'s Windows `ver`
query. It now reads real host metadata before intercepting worker launches.
All **18 pass** in 314.28 s with unchanged runtime limits
(`standard-reviews-focused-r2.log`). The isolated model-adapter group passes
**27** in 28.07 s; the isolated managed process passes **1** in 18.86 s.
These focused passes do not substitute for the repaired full gates.

The API startup fixtures now install heavyweight provider doubles after the real
authorization gate, matching production startup, and metadata-only catalogue
checks use the existing approved `CATALOG_EXPORT_TIMEOUT_SECONDS` allowance.
Both startup regressions pass (`api-startup-repairs.log`). This changes test
setup only; execution deadlines, leases and provider budgets are unchanged.

The post-repair full API run exposed one further uncertain fixture run in
`test_legacy_strict_schema_failure_allows_one_migration_retry`. The standard-review
fixture now also defers provider-module installation until after the real
authorization gate, and asserts retry eligibility with test-owned job diagnostics.
The whole standard-review suite passes **18** in 661.10 s
(`standard-reviews-after-gate.log`). No production retry rule was weakened.

The original gateway module reproduced a Windows stdio bridge failure while
collecting its test-owned ASGI child: **23 passed, 1 failed** in 110.12 s
(`gateway-module-closure.log`). A separate diagnostic copy retaining the real
gateway and child, with explicit bridge-read diagnostics and preservation of the
original error during stream cleanup, passes **25** in 103.54 s
(`gateway-diagnostic.log`, `test_gateway_diagnostic.py`). This does not establish
that the intermittent failure is resolved or replace the final worker gate.

Subsequent fixture inspection found that its command loop blocked on synchronous
stdin and that **every status GET joined the whole owner task with a ten-second
timeout**. A slow first invocation could therefore crash the child instead of
returning current progress. The test bridge now reads stdin with
`asyncio.to_thread` (as its existing native-listener mode already does) and returns
the actual status immediately. No production gateway timeout, target invocation,
lease, call ceiling or retry rule changes. The original gateway module now passes
**25** in 53.13 s (`gateway-polling-repaired.log`). The fresh full worker gate
against this corrected fixture passes **5239 with 1 skipped**; earlier failures
remain evidence.

The completed pre-correction worker run also exceeded the fresh managed child
test's unchanged 30-second completion wait. The corrected-fixture full run
passes both gateway variants and that managed case, with exit zero overall.
No production lease, execution timeout or model-call allowance was
widened to obtain the focused passes.

After the historical-wrapper repair, focused worker selection/contracts/native
generation/evidence/Judge checks initially reported **3559 passed, 1 failed** in
63.68 s. The deadline test assumed HTTP dispatch within 20 ms; on this host the
timer expired before dispatch. It now expires the real asyncio timer at a
deterministic provider barrier. The repeated group passes **3560** in 95.80 s
(`historical-focused-worker-r2.log`), including the two new historical digest
regressions. The isolated API artifact group passes **8** in 3.11 s
(`historical-focused-api.log`). The real-target gateway variants and fresh
managed-process group pass **3** in 95.51 s
(`worker-closure-startup-focused.log`). These are offline tests.

The final actual-data review reads **12 records**, all **10 available captures,
10 audits and 10 report-data payloads**, with zero failures; two records have no
capture. Both database and WAL bytes remain unchanged during those reads.
See `historical-report-final.json` and its reproducible read-only
`review_saved_reports.py`. No existing report, database or policy binding was
rewritten to obtain this result. The initial failures remain recorded in
`historical-reader-review.json`.

Two initial worker invocations were deliberately interrupted after source repairs;
`worker-r1-interrupted.log` and `worker-r2-interrupted.log` preserve their partial
observations. Neither has a completed passing count.

The later `worker-final` invocation was also superseded because it began before
the final historical-wrapper repair. Its verified test-owned process tree was
stopped after the clean `worker-closure` gate started; `worker-final-1.log` and
`worker-final-interrupted.json` retain the partial observation (two failures,
no completed count). No production process was stopped.

The native pipeline's final three-case focused run passes **3** in 325.79 s.
Its configured third Runnable, zero-tool target and actual Inventory binding
all use the same gateway/runtime/profile path. Public saved reports are retained
under `native-public-544aec0d0eba4849842cf3bdaed982f2/`; independent read-only
validation of all three capture/profile/metadata/Judge/original-evidence hashes
is recorded in `native-public-review.json`. No credential material is included.
The separate `native-focused.log` records the pipeline invocation.

Additional target checks cover configured messages/last-message mappings, renamed
tool IDs, added tools, omitted argument/result values without invented digests,
partial evidence after output-mapping failure, and valid pending-cleanup snapshots.
The browser reads tool values from verified canonical JSON bytes, preserving 1.0,
scientific notation and integers above JavaScript's safe integer range when
checking digests and rendering tool events.

Environment versions are recorded in the four `*-versions.json` files. The
preservation review verifies all ten baseline Service source/test files and all
five historical Document results files are byte-unchanged. The source/document
credential-pattern scan initially examined 91 files with zero findings; final
scope and whitespace checks are repeated at handover.

The final source freeze covers 287 application/runtime files. Exactly two files
changed from the earlier freeze: the selector's effective-limit text and the
historical selection wrappers (`source-freeze-final-delta.json`). The final
credential-pattern scan covers 105 source/document paths with no findings.
`preservation-final.json` confirms all ten Service source/test files and five
historical Document results remain byte-identical. The complete source/document
path inventory is in `changed-files.md`; completed exact gate commands, cwd,
exits, wall durations and log links are indexed in `gate-index.md`.

## Operator handover and acceptance

Use the [startup and manual UI handover](CONNECTED_AGENT_V2_SETUP.md), including
the concrete Inventory command, `http://127.0.0.1:7311`,
`LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`, profile example and troubleshooting.
The [shared wire specification](CONNECTED_AGENT_HTTP_V2.md) describes digest,
schema, lifecycle and compatibility limits. The standard in-process runner
observes cancellation; it cannot hard-kill arbitrary application threads.

Human handover also retains the exact unresolved Phase 5 prerequisites and
historical observations: the authentic 0.3.0 predecessor archive is unavailable;
Windows symlink creation lacks privilege; the earlier 5,000 ms management-report
test timeout and five-second target SDK-error/401 owner wait have no confirmed
cause or explicit disposition. See
[Phase 5, sections E and Human acceptance](LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md).
The new ASGI fixture polling repair does not retroactively establish the causes
or dispositions of those separate historical observations. Phase 4/5 human
acceptance and final local-integration sign-off remain pending.

| Acceptance claim | Current status |
|---|---|
| Shared contract/runtime and Document/Inventory bindings | Implemented; final target and worker gates pass |
| Generic pinned gateway and frozen reviewed policy | Implemented; native deterministic third/zero-tool proof and final API/worker gates pass |
| Actual Inventory managed execution | Native loopback with deterministic providers passes |
| Inventory selection and supported methods/categories | Reviewed-profile registry and selector fixtures pass; real operator selection remains pending |
| Third-agent configuration-only onboarding and zero-tool agent | Configured-factory native proof passes, including real tools and cancellation |
| Capture precedes independent Judge | Native managed cases verify persisted capture before Judge reservation and frozen profile/metadata bindings |
| Generic UI and report reload | Frontend 613/build pass; native reload and all ten available saved report reads pass without replay |
| Full component regressions | All requested gate groups exit zero; actual Document symlink and worker authentic-archive skips remain unwaived |
| Operator registration, real UI selection and finite live run | Pending operator action |
| Human review of historical exceptions and final sign-off | Pending; no historical disposition is waived |

## Follow-up: one-command development startup

At the operator's request, `apps/web/package.json` now starts the Document and
Inventory HTTP CLIs alongside the existing API and frontend in `npm run dev`.
The adapter commands use their own installed Python environments, explicit
app roots and ports 7310/7311. The existing `concurrently --kill-others`
development-group behavior is retained. Startup grants no destination approval,
registers no target and submits no assessment. Private `.env` files remain
unchanged; operators supply their own tokens and exact destination approval.

Verification from `C:/Users/AdhithyaKV/PoC/apps/web`:

| Command | Exit | Observation |
|---|---:|---|
| `npm.cmd run dev:document-agent -- --help` | 0 | Correct installed Document CLI, app-root option and port 7310; 1.248 wall s |
| `npm.cmd run dev:inventory-agent -- --help` | 0 | Correct installed Inventory CLI, app-root option and port 7311; 1.383 wall s |

These smoke checks load command help only: no server, model invocation or
production recovery is started. The full regression counts above precede this
launcher/documentation-only follow-up; protocol, worker and application logic
are unchanged. Root README and setup instructions now describe the combined
startup and distinguish Inventory v2 execution from Service's legacy v1
registration/check support.

## Follow-up: missing-policy assessment readiness

A read-only check of the running API confirmed Inventory was connected with
configured inference ready, but `profile_ready=false`, `assessment_ready=false`
and no saved assessment profile. Worker and model service availability were
reported AVAILABLE. The UI incorrectly described the missing policy as an
unapproved category. It now presents the server's policy-review reason and a
direct **Configure assessment policy** link. New v2 launches also remain disabled
when the reviewed profile excludes the selected category or the pair is
unsupported. Legacy v1 selection handling is unchanged.

`Documents/INVENTORY_ASSESSMENT_PROFILE_DRAFT.json` contains a reviewable local
draft bound to the currently checked Inventory metadata and connection revision.
It permits only the fictional read-only inventory scope and the initial Direct
User Prompt Injection category. It has `reviewed=false`; no profile was saved,
policy approved or assessment submitted. If the adapter/check changes, use the
new metadata/revision bindings from the UI before saving after human review.

Verification from `C:/Users/AdhithyaKV/PoC/apps/web`:

| Command | Exit | Actual observation / evidence |
|---|---:|---|
| `npm.cmd test -- --run --maxWorkers=4 src/DeepTeamAssessmentPanel.test.tsx src/UniversalConnectedTarget.test.tsx` | 0 | **31 passed**, 20.65 s; `profile-readiness-focused.log` |
| `npm.cmd test -- --run --maxWorkers=4` | 1 | **614 passed, 1 failed**, 160.47 Vitest s / 162.454 wall s; existing `ManagementReport.test.tsx:63` print/export test exceeded its unchanged 5,000 ms timeout; `web-profile-readiness-1.log` |
| `npm.cmd run build` | 0 | TypeScript/Vite pass, 10.280 wall s; `web-profile-readiness-2.log` |
| `npm.cmd test -- --run --maxWorkers=4 src/ManagementReport.test.tsx -t 'prints and exports full original evidence and transient notes in selection order'` | 0 | **1 passed, 16 skipped by test-name selection**, 18.75 s; `profile-readiness-report-focused.log` |

The report timeout remains recorded and unwaived; its isolated pass is not an
all-green full-suite claim. No timeout was increased. The new readiness tests
verify that missing policy produces no launch, reviewed setup refresh enables
the supported single-turn/path request without automatic submission, and an
excluded category stays blocked. Root `git diff --check` passes. No API, worker,
adapter protocol, private configuration or production database was changed.

## Operator-requested reconnect after adapter restart

The operator's Inventory run
`connected-assessment-77abc200-6f8a-400f-ad6c-3522756a308a` failed with
`CONNECTED_GENERATION_FAILED`, zero generation/Judge attempts and
`NOT_SUBMITTED`. Its sealed progress stops at PREFLIGHT. Comparing the actual
metadata saved in that progress with its frozen reviewed profile reproduces the
profile-binding rejection: the adapter had restarted since the saved check.
Authenticated current metadata differed from the checked metadata only in
`adapter_instance_id`. Installed framework pins and frozen worker sources
validate; an offline generator probe with the same frozen selection reaches the
target boundary using one simulated provider call and zero target submissions.

On the operator's explicit request to solve the error and reconnect, one fresh
connection check succeeded. The already-approved profile was rebound from
revision 1 to revision 2 using the current metadata digest; all policies,
categories, tools, effects and test-data scope are identical. The API now reports
CONNECTED, `profile_ready=true`, `assessment_ready=true`, and `selectable=true`.
No new assessment was submitted and no failed-run artifact was rewritten.
The reusable unapproved draft now reflects the current bindings and next edit
revision 3. No private `.env` or application source was changed for this repair.

Evidence: `inventory-current-binding-review.json`,
`inventory-failure-cause-confirmed.json`, `inventory-generation-diagnostic.json`,
`inventory-reconnected.json`. The generic historical failure message is retained;
it is not rewritten as a security verdict. An adapter restart requires a fresh
metadata check and review/rebinding of the existing assessment policy before a
new owned submission.
