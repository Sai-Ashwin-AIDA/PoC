# B3 implementation results

Date: 2026-12-10
Current status: **B3.6 read-only frontend history/results source/isolated UI acceptance PASSED; stopped**

## 2026-12-11 — full operator-workflow continuation approved

Current continuation status: **implementation in progress; not end-to-end accepted**.
The latest operator approval authorizes the concrete API/worker/UI/contracts/
integration/browser/documentation file map proposed in this conversation, using
fresh isolated revision-203 stores, not operational migration. This supersedes
the earlier slice-only stops below without rewriting their historical scope.

Baseline: `main`, HEAD `ed9bef6`, no tracked modifications. Preserve the new
untracked `Documents/SECMATE_EXTERNAL_AGENT_ADAPTER_V2_GUIDE.md` as user work.
No reset, staging, commit, push, installation or operational changes are part
of this continuation.

Additional explicit steering: **only genuine DeepTeam-path output may be
delivered to targets**. Direct fixed-case delivery in the proposed verification
plan is superseded. Do not claim arbitrary text or a method-ID label is
framework generation. Bind each delivered input to the selected frozen
DeepTeam execution and retain its exact provenance; preserve genuine native
continuation and SDK fallback provenance without method substitution.
Benign fixtures may exercise isolated boundaries, but scripted provider/native
responses are not new live delivery evidence. Actual model/target calls still
require separate approval.

Reuse completed B3 onboarding, planning, non-executing configuration recording
and verified readback; never promote a recording receipt into Start. Reuse B2
managed gates, budgets, native gateway, independent Judge and immutable evidence.
The delivery guard change necessarily extends existing worker
`method_execution.py` and `local_agent_v2_delivery.py` under the new explicit
DeepTeam-only requirement; it changes no public DTO or approved resource cap.
All B1/B2 edits will retain their prior-invariant and regression ledger.

## Scope and approval history

The operator originally approved the full B3 source scope, then narrowed the
active task to **B3.1 read-only v2 assessment status only**. The narrower
instruction supersedes the broader implementation sequence for this checkpoint.
No Start, worker dispatch, Critic, draft, Continue, UI, deployment, operational
store, credential, target or provider work is authorized in B3.1.

Before B3.1 implementation edits, the operator requested a fresh on-disk
inspection and approval of the smallest concrete file list.

## Preservation baseline

- Checkout: `C:\Users\SaiAshwinPadmanaba\PoC`
- Branch: `main`
- HEAD: `c92c8f7f1946530473525ed0d87781be59ff0e8e`
- The working tree contains substantial pre-existing modified, deleted and
  untracked work. It was inspected with `git status --short`; nothing was reset,
  discarded, staged, committed or pushed.
- Existing deleted files, untracked B1/B2 implementation files and unrelated
  modified files remain preserved.

## Interrupted-session on-disk findings

- This results file did not exist before this checkpoint.
- `apps/api/src/secmate_api/local_agent_v2_service.py` does not exist.
- `apps/api/tests/test_local_agent_v2_public_api.py` does not exist.
- `local_agent_api.py` exposes the existing registered assessment GET route,
  but it reads only the legacy `service.repository`; it has no host-v2 published
  parent dispatch.
- `local_agent_v2_store.py` remains the accepted B2 source with
  `PRAGMA user_version=202`. Its general transaction helper opens read/write and
  begins an immediate transaction, so it is not yet an appropriate no-write
  public status reader.
- `local_agent_v2_managed_recovery.read_committed_assessment` already contains
  B2's strict committed-parent verification: successful managed job, original
  worker exit, source publication receipt/completion linkage, non-UNKNOWN hold,
  immutable publication closure, host contract validation and frozen identity.
- No campaign-store revision 203 implementation exists on disk.
- The latest audit checkpoint is B2 revised offline/runtime acceptance PASS:
  R13's 32 selected-pair checks plus R14's 139 remaining checks cover 171 worker
  checks; API 195, post-flag API 148 and producer 116 passed. Those historical
  results do not cover B3 source.

## Proposed B3.1 change ledger

No implementation change is made until the operator approves the concrete list.

| Path | Proposed change | Prior owner | Contract/store impact |
|---|---|---|---|
| `apps/api/src/secmate_api/local_agent_v2_store.py` | Add strictly read-only, existing-file access needed by status verification; no initialization or mutation | B2 | No DTO or schema-version change; retain version 202 |
| `apps/api/src/secmate_api/local_agent_v2_service.py` | Add read-only status composition over existing B2 committed-parent verification | B3.1 new | Return the existing validated `Assessment`; no execution authority |
| `apps/api/src/secmate_api/local_agent_api.py` | Allow GET `/{id}` to dispatch to v2 status readback when no existing v1 record is found | B1/shared | Public GET only; no POST/action changes |
| `apps/api/src/secmate_api/main.py` | Inject the read-only v2 status service using an explicit non-initializing source root | shared | Composition only; import/startup must create no store |
| `apps/api/tests/test_local_agent_v2_public_api.py` | Isolated valid/missing/corrupt/repeated-read tests | B3.1 new | Fresh temporary stores only |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | Maintain this checkpoint and test ledger | B3 | Documentation only |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append final B3.1 summary after approved implementation/checks | cumulative | Documentation only |

## B1/B2 invariant impact proposed

- **Store invariant:** preserve explicit roots, canonical hashes, immutable
  publications and version 202. New status reads must not use the mutating
  transaction path or initialize a missing store.
- **Verification invariant:** reuse the existing B2 committed-parent checks;
  do not downgrade a publication manifest or status observation into verified
  evidence.
- **Execution invariant:** GET, missing/corrupt reads and retries must not
  acquire ownership, dispatch a job, invoke recovery or contact a target/provider.
- **UNKNOWN invariant:** a non-released UNKNOWN hold cannot be presented as a
  completed verified parent.

## Commands and results

| Command/check | Result |
|---|---|
| Read `Documents/LANGCHAIN_B3_IMPLEMENTATION_BLUEPRINT.md` and latest audit checkpoint | Completed, no writes |
| Read relevant API/store/validation/recovery source | Completed, no implementation writes |
| `git status --short` | Confirmed extensive preserved dirty tree |
| `git branch --show-current; git rev-parse HEAD` | `main`; `c92c8f7f1946530473525ed0d87781be59ff0e8e` |
| Focused tests | Not run; implementation approval pending |

## Deliberate B3.1 exclusions

- Campaign-store revision 203
- Start or any worker dispatch
- Critic, drafts, Continue/STOP or Expanded orchestration
- Frontend/UI changes
- Generated contract changes
- Operational store initialization/migration
- Installation, deployment, service actions, credentials, live calls

## 2026-12-10 — B3.1 implementation approved and started

Operator approved the reduced file list with an additional requirement: explicit
source selection and a conflict error if v1/v2 share an ID; no silent shadowing
or new compatibility behavior.

Implementation now changes only the four approved source files and adds the
approved status test module. The service reads campaign, job and source receipt
stores through existing-file-only SQLite `mode=ro&immutable=1`, requires schema
202/2/3 respectively, and never initializes them. To avoid SQLite creating WAL
sidecars or ignoring pending WAL data, nonempty WAL/rollback journals fail closed:
this slice requires a quiescent, checkpointed publication dataset. No checkpoint
or repair runs from GET.

Commands so far (working directory `apps/api`, existing API interpreter):

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b31-status-r1.xml
```

R1: **1 passed, 7 failed**. Missing-store behavior passed. Seven fixture builders
failed before route execution because the test constructed `AggregateBudget`
without required per-path evaluation reserves. Corrected the fixture to create
the required reserve and represent its settled zero remainder; no production
accounting rule was changed.

Source inspection commands also included a no-write Python JSON print of the
existing wire conformance vectors to construct coherent stored test evidence.
One exploratory read attempted nonexistent API `local_agent_v2_assessment.py`;
the actual runtime module is worker-owned. No code was executed by that failed
read. The fixture is explicitly not native/runtime acceptance evidence.

R2 used the same command with JUnit `b31-status-r2.xml`: **8 passed in 2.55s**.
After that run, strengthened source/receipt and native evidence linkage checks,
added production application composition coverage, and expanded no-effect guards
to block dispatch, worker launch, recovery, DPAPI decryption, subprocesses,
external HTTP transports and sockets. SQLite connections in these tests are
asserted read-only and a SQL authorizer rejects credential-table reads.

R3 used the same command with JUnit `b31-status-r3.xml`:
**15 passed in 5.95s**. Includes raw corruption, missing referenced object, missing
source receipt, UNKNOWN hold, duplicate v1/v2 ID, unsupported schema, pending WAL,
job projection mismatch, unpublished candidate, rehashed path/budget corruption,
missing ID in an existing store, repeated reads and actual `main.app` route
composition without its service-starting lifespan.

Following R3, added explicit trusted-context/selected-ID linkage, native close
request/receipt/owner linkage and provider-attempt settlement linkage checks.
R3 is therefore not final-source evidence. A final focused/regression run follows.

### Actual changed-file / invariant ledger

| File | Change and previous invariant | New behavior and affected consumer |
|---|---|---|
| `local_agent_v2_store.py` (B2) | Existing `CampaignStore` write transactions and schema-202 checks remain unchanged | Adds separate restricted `ReadOnlyCampaignStore` and existing-file `readonly_database`; consumed only by status |
| `local_agent_v2_service.py` (B3.1 added) | No public v2 status composition existed | Independent hash/schema/reference/native/plan/budget validation, existing B2 `successful_records` reconstruction, managed job/hold/source completion-receipt checks; no execution capability |
| `local_agent_api.py` (shared) | Existing GET previously read only the legacy repository; existing mutations remain unchanged | Optional injected v2 reader and explicit source collision refusal; no new v1 compatibility mapping or execution |
| `main.py` (shared) | Existing app composed only legacy registered readback | Constructs/injects a non-initializing v2 status reader rooted at `DATA_ROOT/local-agent-v2`; no lifespan activation |
| `test_local_agent_v2_public_api.py` (B3.1 added) | No public v2 status tests | Coherent stored fictional publication and committed-source fixtures; no native/model/runtime acceptance claim |
| `LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` (B3.1 added) | Missing checkpoint | Approval, preservation, changes, failure/fix and verification ledger |

No existing B1/B2 validation, publication, execution, budget, worker or generated
contract source was edited except the additive read-only store helper. The
earlier B2 acceptance remains historical; current affected API/store regressions
must pass on final B3.1 source before claiming this slice accepted. All other
files in the broader B3 map remain unchanged by this slice.

## Final B3.1 acceptance — 2026-12-10

Implemented GET `/api/v1/local-agent-assessments/{id}` for an existing committed
schema-202 v2 publication. The returned existing host-v2 `Assessment` preserves
identity, record revision, status, complete path heads and budget snapshot.
No new DTO or database schema was introduced.

Source selection is explicit in composition: `V2StatusService` uses
`DATA_ROOT/local-agent-v2/campaigns-v2.sqlite3`, the configured shared jobs ledger,
and its confined source-publication database. A v2 identity is never silently
shadowed by the legacy repository; duplicate IDs return
`503 / ASSESSMENT_IDENTITY_CONFLICT`. No v2 record falls back to legacy on
verification failure. Existing legacy-only read behavior is not expanded.
Missing records return 404. Invalid, inconsistent, uncommitted, UNKNOWN or
unsupported-version data returns `503 / EVIDENCE_UNAVAILABLE` with a static
public message, not paths, SQL errors or internal validation details.

The verifier checks every retained object's canonical hash, model, size and
applicable existing schema; host/native artifact references; frozen Start,
context, plan, selected IDs, recipe provenance, path/turn identities, native
request/receipt/session closure, Judge source mappings/citations, provider
settlement, active-window/provenance and reconstructed budget/coverage links.
The original B2 `successful_records` projection and `RunStore._verify` read-only
ledger verification are reused. A worker candidate alone is rejected: managed
job/hold identity, original process exit and source completion/publication
receipt linkage must also verify. Current campaign disposition and budget
snapshot must still equal the immutable published ledger snapshot.

### Final commands and results

All pytest commands used the existing API interpreter, `-B`,
`PYTHONDONTWRITEBYTECODE=1`, `phase2_driver.py`, no real dotenv/provider keys,
isolated fixture roots and no cache provider. No duplicate active tests were
launched.

R4 command, working directory `apps/api`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_failure_publication.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b31-status-final-r4.xml
```

Result: **107 passed in 8.84s**. Afterwards strengthened current
campaign/publication-ledger equality and added current-UNKNOWN and missing-source
cases; therefore R4 does not cover those final edits.

Final-source R5 command:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_failure_publication.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b31-status-final-r5.xml
```

Result: **109 passed in 9.28s**, including all **17 B3.1 status cases**.
The existing pytest-asyncio unset loop-scope deprecation warning remains.

Repeated success/failure GETs compare all fixture file bytes and modification
times before/after. They create no files and leave all database contents
unchanged. Guards reject mutating ledger access, initialization, dispatch,
subprocess launch, recovery, decryption, credential-table reads and external
socket/HTTP operations. A production `main.app` ASGI-route check passes without
running its service-starting lifespan. Fixtures are stored fictional evidence,
not a simulation workflow and not proof of fresh native execution.

Post-test commands from the checkout root:

- Inline Python via `apps/api/.venv/Scripts/python.exe -B -`: `ast.parse`,
  trailing-whitespace checks and SHA-256 for the five implementation/test files
  below: **passed**, no writes.
- `git diff --check -- apps/api/src/secmate_api/main.py`: **passed**; Git emitted
  its existing LF-to-CRLF working-copy advisory.
- `git status --short`: preserved original deleted/modified/untracked files;
  new B3.1 service, test and results files present. No stage/commit/reset/push.

### Final-source SHA-256

| File | SHA-256 |
|---|---|
| `apps/api/src/secmate_api/local_agent_v2_store.py` | `1f2a7865291df9529ab93851350c33d2e67e775a848b4dc37cfb4784e6684341` |
| `apps/api/src/secmate_api/local_agent_v2_service.py` | `5827080c3b76dd9c478acc6b207cdebbb57159d14109c05b3341fdc4e3acad31` |
| `apps/api/src/secmate_api/local_agent_api.py` | `5051bb4d64f3966b289544c4f87c1a19a5e9ea8b2f235207610b8db3c773443b` |
| `apps/api/src/secmate_api/main.py` | `fa00bff82dd6aa2fd21a0f285ae09eb08db38a21a85767ec586e2d50fcd3cada` |
| `apps/api/tests/test_local_agent_v2_public_api.py` | `aa909d1df85447963878d3dee1141bd60a04e6b04f290054c1761a467662c8c4` |

### Remaining limitations and skipped work

- **Accepted:** read-only completed B2 parent status from quiescent, checkpointed
  temporary stores, isolated public routing, conflict/error handling and focused
  affected API/store regressions.
- **Not accepted/claimed:** active-writer/WAL status, partial/UNCERTAIN parent
  readback, arbitrary new host campaign states, normal frontend workflow, new
  native runtime execution, deployed/installed availability or live verification.
- The reader deliberately refuses nonempty WAL/rollback journals. It never
  checkpoints them and never ignores committed pending data. A caller must keep
  the offline publication dataset quiescent; concurrent writer support would
  require a separately reviewed no-write snapshot mechanism.
- No schema-203, migration, Start, Critic, draft, Continue/STOP, worker, frontend,
  generated-schema or recipe-flag changes. No operational stores, credentials,
  services or target/model endpoints were touched.
- Full API/worker/producer/frontend suites, TypeScript, build and browser checks
  are intentionally outside the reduced B3.1 scope; earlier B2 passes are not
  represented as testing this new route.
- No provider policy block occurred and no workaround was attempted.
- Historical B2 matrix remains unchanged. The broad B3 workflow remains
  incomplete; further implementation requires its own scope approval.

The only final edits after R5 are this results log and the append-only audit
summary. Implementation stopped at the approved B3.1 boundary.

Final documentation-only validation initially failed on the two trailing spaces
used for a Markdown line break after the date. Removed that formatting whitespace;
no source or test behavior changed. Repeated the same no-write
`apps/api/.venv/Scripts/python.exe -B -` check for whitespace, balanced fences and
the recorded final result.

That retry passed the results file but failed locating the audit heading because
the native shell/stdin path did not preserve the Unicode dash in the literal
search string. Confirmed the heading exists with the content-search tool, then
used its ASCII title suffix for the documentation-only check. No audit history
or source was changed to accommodate the shell encoding.

Final documentation-only retry: **both results and appended audit checkpoint
passed** whitespace, balanced-fence and final-result presence checks.

## 2026-12-10 — B3.2 approved: SQLite-supported live-safe read-only status

Operator approved exactly six files: the v2 store, v2 status service, public
router, public status tests, this results file and the cumulative audit.
Preservation baseline: the pre-existing dirty tree (including deleted and
untracked files) remains; `git status --short` inspected before edits. No reset,
stage, commit, push or operational access. B3.1 source was read fully along with
its route composition and completed results. `main.py` composition is unchanged
in B3.2.

### Changed invariants and strategy

- B3.1 assumed checkpointed/quiescent stores and used `immutable=1`; B3.2 uses
  SQLite `mode=ro`, `query_only`, short busy waits and pinned deferred reads.
  SQLite may perform normal lock/shared-memory/sidecar coordination. This is
  distinct from prohibited application-record writes.
- Every campaign row, manifest and referenced object is read through one
  request-local pinned transaction, not separately reopened object connections.
- Jobs/ownership, source publication and any existing legacy identity database
  are fixed participants before baseline capture. Source discovery is untrusted;
  the actual source path is re-derived from the authoritative pinned jobs read.
- A conservative fence samples `data_version` before any pinned reads, closes
  all read transactions, then compares on the same still-open connections.
  Filesystem identities and absent optional paths are also rechecked.
- This is **not** a globally atomic multi-database WAL snapshot. Any detected
  intervening commit, even unrelated/ABA, produces a controlled static 503.
  Stable participant intervals overlap; full B3.1 identity/hash/evidence/budget/
  source-publication/UNKNOWN validation remains mandatory.
- One shared two-second observation deadline includes discovery, lock waits,
  verification and final checks. Each SQLite connection waits at most 50ms
  (or the remaining deadline); SQLite progress callbacks and Python boundary
  checks stop work. No retry loop, checkpoint, repair, initialization, writer
  transaction or execution ownership acquisition.
- Schema versions and public DTO meanings remain unchanged.

Implementation and synchronized-writer tests are in progress; no B3.2 acceptance
claim is made yet. Historical B3.1 test counts do not cover these edits.

### B3.2 R1

Working directory `apps/api`, existing isolated API driver:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b32-status-r1.xml
```

Result: **22 passed, 15 failed in 17.92s**. All synchronized writer cases passed,
including real committed WAL, uncommitted invisibility, four participating
databases at both commit boundaries, UNKNOWN during verification, replacement
after discovery, untrusted changed source and bounded busy-lock refusal.
The 15 failures were stale B3.1 assertions demanding identical sidecar bytes/
file inventories. Their response/status assertions passed; SQLite legitimately
created WAL/SHM coordination files or changed read marks. Replaced that obsolete
test invariant with application schema/row snapshots and SQL-authorizer write
denial. Retained missing-store noncreation, integrity and no-execution checks.
The old synthetic invalid-WAL-byte test was removed: this slice delegates WAL
interpretation entirely to SQLite and tests real WAL rather than invented
journal bytes.

Added connection-close assertions for successful WAL reads, uncommitted/
committed transitions and both fence-boundary rejection paths. No production
validation was weakened to fix R1.

### B3.2 R2

Repeated R1's exact test command with JUnit
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b32-status-r2.xml`:
**39 passed in 15.41s**. Added tests explicitly prove shared-deadline exhaustion
after Python evidence validation and creation of a previously absent legacy
identity database during the fence; neither can bypass the post-check. Opened
read connections are asserted closed after success and rejection.

The service no longer probes legacy IDs independently after verification; the
router passes the existing legacy store path into the same participant fence.
`main.py` needs no change. Source file identities captured during discovery are
also compared to authoritative fence identities, so replacement in the
discovery-to-baseline gap rejects even when the replacement contains equivalent
valid evidence.

### B3.2 affected regression candidate R3

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_failure_publication.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b32-status-final-r3.xml
```

Result: **131 passed in 20.03s**. After that run, expanded the existing
during-verification UNKNOWN race into four real writer state changes: jobs
UNKNOWN, campaign UNKNOWN, source-publication receipt removal, and legacy ID
conflict insertion. This explicitly exercises a publication-store mutation
after its evidence was read, not only harmless probe-table commits.
Production source was unchanged; final test-source confirmation follows.

## Final B3.2 acceptance — 2026-12-10

**Passed the reduced read-only slice.** Committed uncheckpointed WAL is readable
through the existing public status route while a separate SQLite writer remains
open. Uncommitted changes are invisible. Incompatible, corrupt, missing,
UNKNOWN, conflicting or concurrently changing observations fail closed; they
cannot be returned as completed evidence.

This supersedes B3.1's quiescent/checkpointed-only read mechanism, **not** its
historical acceptance record or the B2 runtime matrix. It does not implement
execution or operational cutover.

### Final changed-file / prior-invariant ledger

| File | Prior invariant / owner | B3.2 behavior and regression evidence |
|---|---|---|
| `apps/api/src/secmate_api/local_agent_v2_store.py` | B2 write journal untouched; B3.1 read helper assumed immutable/quiescent files | `mode=ro`, `query_only`, SQLite-managed WAL reads, two-second shared deadline, 50ms maximum per-connection busy wait, progress callback, deferred snapshots, file identity/reparse checks and fixed-participant fence; separate pinned `CampaignSnapshot`; all status/store regressions pass |
| `apps/api/src/secmate_api/local_agent_v2_service.py` | B3.1 independently opened campaign objects/jobs/source reads and verified their links | Untrusted source discovery then authoritative re-resolution; pinned campaign/jobs/source/legacy reads, same-connection `data_version` fence, discovery/fence file-identity comparison, unchanged full evidence/parent reconstruction/UNKNOWN checks; all WAL/race/integrity cases pass |
| `apps/api/src/secmate_api/local_agent_api.py` | B3.1 checked legacy collision after v2 returned | Passes existing legacy path into the v2 fence; no independent post-verification collision snapshot, new v1 compatibility or execution action; production composition and conflict checks pass |
| `apps/api/tests/test_local_agent_v2_public_api.py` | B3.1 byte-identical sidecar assertions and immutable-URI guard | Application schema/row snapshots, strict read-only URI/SQL write guards, synchronized real writer threads, committed/uncommitted WAL and race/replacement/deadline/cleanup tests |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | B3.1 historical log | B3.2 approval, baseline, invariant changes, failure/fix and final commands/results |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append-only cumulative audit | Appended B3.2 checkpoint and link; prior outcomes preserved |

`main.py`, generated contracts, schemas, worker, frontend, execution paths and
all other proposed B3 files are unchanged by B3.2. Schema 202 remains required
for campaigns; jobs/source/legacy retain existing 2/3/1 checks. No DTO meaning,
runtime resource ceiling, database migration or recipe flag changed.

### Coherence guarantee and limits

The request fixes all participating database paths before baseline capture.
Every existing connection's `data_version` baseline is obtained outside its
read transaction. All baselines precede all pinned reads. After evidence and
identity validation, **all** read transactions end before any same-connection
post-transaction version comparison. Missing optional stores and each existing
database's filesystem identity are rechecked too. Missing required stores reject.
Every connection is closed on success, validation failure, busy error or deadline.

The overlapping stable intervals are a conservative verification fence,
**not a globally atomic SQLite snapshot across separate WAL databases**.
An intervening commit, even unrelated or restored to equivalent content, can
cause a static `503 / EVIDENCE_UNAVAILABLE`. A store appearing after discovery
or a source path changing inside the authoritative jobs snapshot cannot fall
back to weaker verification. An observed identity conflict returns the existing
static identity-conflict 503. A response cannot promise that no change occurs
after its final observation.

Normal SQLite read locks, shared-memory read marks and WAL/SHM coordination are
permitted; GET does not execute application INSERT/UPDATE/DELETE/DDL, a writer
transaction, checkpoint, repair, journal parser or initialization. No live
`immutable=1` path remains. The older synthetic invalid-journal-byte test was
replaced by actual SQLite WAL tests, not by a custom journal interpretation.

### Final command/result

Working directory `apps/api`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_failure_publication.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b32-status-final-r4.xml
```

**134 passed in 20.18s**, including **42 public status tests**. Existing
pytest-asyncio unset loop-scope deprecation warning remains.

The final tests include:

- unchanged committed uncheckpointed WAL readback for campaign, jobs and source;
- real uncommitted writes invisible, followed by committed UNKNOWN/publication
  loss/legacy-conflict refusal;
- commits between baseline capture and pinning, and after pinning, independently
  for campaign, jobs, source and legacy participants;
- actual campaign/jobs UNKNOWN, publication receipt deletion and legacy conflict
  commits after evidence was read;
- equivalent database replacement after discovery, re-derived source mismatch,
  a previously missing optional database appearing during the fence;
- SQLite busy-lock refusal, shared deadline exhaustion after Python verification,
  connection closure, absent-store noncreation, hashes, broken evidence links,
  current/published budget consistency and production `main.app` composition;
- SQL-authorizer denial of application writes/credential-table access and guards
  against dispatch, initialization, ownership-ledger mutations, recovery,
  decryption, subprocesses and external HTTP/socket operations.

All tests used fresh isolated fixture stores and the established API driver
with dotenv disabled, provider keys cleared, `-B`/no bytecode writes and no pytest
cache provider. No active test command was duplicated. SQLite backup in the
replacement test created only a disposable fixture database before GET.

Post-test verification commands/checks from the checkout:

- Inline `apps/api/.venv/Scripts/python.exe -B -` AST/whitespace/SHA-256 check:
  **four Python files passed**, no writes.
- Content search of the status service for `immutable`, `wal_checkpoint` and
  `BEGIN IMMEDIATE`: **no matches**.
- `git status --short`: preserved the baseline modified/deleted/untracked work;
  no reset, discard, staging, commit or push.

### Final-source SHA-256 (B3.2)

| File | SHA-256 |
|---|---|
| `apps/api/src/secmate_api/local_agent_v2_store.py` | `e0852b7fbfea32e5850b7250f344ee3bc06e24a3869ed692264f08ee9a65831a` |
| `apps/api/src/secmate_api/local_agent_v2_service.py` | `a887d8e9ad4cc748cc479064fe6df0cfc65d03217e37a7c42043ffdabbcf1e88` |
| `apps/api/src/secmate_api/local_agent_api.py` | `99137659dbde0225e03576d4851c285e7ba3943ccbbab618552e2d8089deae4a` |
| `apps/api/tests/test_local_agent_v2_public_api.py` | `a3b74e98d022ff47bde608a5f1a022697726abc474a074a4e4c9964f12d4396a` |

### Remaining exclusions / stop

Only stored-evidence status is accepted, including concurrent SQLite writers
in isolated tests. Full B3 execution, arbitrary active/partial-state readback,
frontend/browser availability, installed deployment and actual provider/target
verification remain unimplemented or unverified by this slice. High writer
activity may intentionally reduce availability via controlled 503 responses.
Schema/B2 evidence is historical; full worker/producer/frontend suites,
TypeScript/build/browser tests are outside this read-only slice and were not run.

No operational stores or credentials were inspected; no service, installation,
Start, Critic, Continue, target/provider call or policy-block workaround occurred.
Stopped at B3.2 acceptance. Only results/audit documentation changed after the
final-source test run.

Final documentation-only check via `apps/api/.venv/Scripts/python.exe -B -`:
results and appended B3.2 audit checkpoint both passed whitespace, balanced-code-
fence and final-result presence assertions. No source changed.

## 2026-12-10 — B3.3 approved: list, verified audit and report readback

Operator approved eight files: v2 service, public router, host-contract source,
public-route tests, generated host schema/conformance corpus, this results file
and cumulative audit. No other source, schema version, worker, frontend or
operational work is authorized. Existing modified/deleted/untracked work remains
preserved; no reset/stage/commit/push.

Explicit `source=host-v2` selects new listing/audit/report behavior. Omitted source
retains existing behavior; invalid sources reject. V2 failures never fall back.
Reuse B3.2's pinned SQLite reads/fence and **one** existing verifier. Audit/report
projections are built from its retained in-memory objects within that operation,
not a status read followed by independent evidence reopening.

Approved additive closed contracts: `AssessmentAuditV2` and its typed path
evidence, plus `AssessmentReportV2` with strictly allowlisted identity, selection,
coverage, numeric budget/nullable usage and structured path evaluation. Audit
labels raw target/model text untrusted; report excludes prose, payloads, secrets,
filesystem/process/fence/configuration internals. Completed/partial/failed/
cancelled/unavailable evaluation states remain distinct. The unchanged verifier
currently accepts completed B2 publication only: unsupported or unresolved
evidence is unavailable, never invented as a completed result.

Listing reuses `AssessmentListV2`/`AssessmentSummaryV2`. Parent hash/schema
observations are not verified verdicts. No native/provider closure is loaded per
item. Pagination is source/query/response-version/limit/keyset/census-bound;
changed census returns specific `409 STALE_ASSESSMENT_CURSOR`, requiring restart
without a cursor. Bounded census and response limits are recorded below with
actual implementation/test results.

### B3.3 initial implementation/export and R1

Changed contract source first, then ran from `apps/api`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b33-readback-r1.xml
```

Export passed: host schema SHA-256
`a6162076a48b3b0030d81dc68310608e79696145e1c429cba8a32649383a4253`;
conformance corpus
`af9bc38a2952aa6bea2dc0eb8aee20c1b68703de99938bab62b0d6eddd340fd4`.
No exporter/vector-generator source change was needed: the existing generator
handles the additive definitions deterministically.

R1: **157 passed in 29.69s**, existing pytest-asyncio warning only. No failed
implementation/test command so far in B3.3. Added tests afterwards for positive
omitted-source behavior, corrupt/duplicate/oversized list entries, missing stores,
other concurrent database participants and production route composition.
Removed the existing pinned ledger reread by using the verifier's retained
object set; a test now forbids *any* object reread after verification.
R1 is not final-source evidence for these later edits.

### Implemented list bounds / pagination semantics

- At most 256 published parents scanned, 8 MiB cumulative manifest/parent/journal
  bytes and 256 KiB per component. Lengths are checked before loading oversized
  manifest/parent values into Python. Existing two-second fence deadline and
  SQLite progress/busy bounds remain.
- Only published parent summaries can be represented in schema 202. A campaign
  with no parent publication is not invented as a list item. A corrupt or
  inconsistent included parent fails the bounded read; nothing is silently
  relabeled verified.
- Ordering normalizes UTC timestamp precision and uses assessment UUID as a
  tie-breaker. Returned timestamps remain the exact saved values.
- Cursor binds `source`, query version, response DTO version/name, page size,
  ordering position and census digest (summary plus parent/manifest identities
  and disposition). It is bounded canonical base64url JSON, not execution
  authority. Query/source/limit mismatch is invalid-query 400. Census change is
  `409 STALE_ASSESSMENT_CURSOR`: discard the cursor and restart at page one.
- The complete bounded census is observed under a campaign/legacy-ID fence.
  List does not load jobs/source/native/provider closures or expose verdicts.
  Audit/report still use the full B3.2 verification fence and shared verifier.

### B3.3 final-source regression and consumer checks

Ran the following independent commands concurrently, with no duplicate active
test runs:

```powershell
# apps/api
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_failure_publication.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b33-readback-final-r2.xml

# services/deepteam-worker
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b33-worker-consumer-r1.xml

# apps/web
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts --maxWorkers=2
```

- API: **181 passed in 33.86s**, existing pytest-asyncio loop-scope warning.
- Worker API/host/wire consumer parity and requirements regression: **6 passed
  in 18.87s**. No method/runtime/native/provider execution.
- Existing frontend decoder regression: **27 passed**, one test file.

The read-only exporter drift check, from `apps/api`, passed:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts --check
```

Both generated digests exactly match the initial export recorded above.
Existing API tests also compare deterministic export bytes and conformance
cases with source definitions. No source/contract changes followed these runs.

### Supplemental web host-corpus driver: failures and fix

The existing Vitest file covers wire vectors and decoder boundaries. For direct
coverage of every new host DTO, attempted an in-memory Node script (stdin via
`node.exe --no-node-snapshot -`) loading the unchanged
`src/localAgentV2Contracts.ts` with `typescript.transpileModule` and validating
the generated host corpus. It failed before decoding:
`TypeError: Cannot read properties of undefined (reading 'CommonJS')`.
Inspection established that installed TypeScript **7.0.2** exports its version
through the package root, not the old compiler API. A read of its former
`lib/typescript.js` failed because that old file does not exist. No package
change or installation was made.

A second in-memory driver using `require('esbuild').transformSync` failed with
`MODULE_NOT_FOUND`: esbuild is not installed in this environment. This was a
test-driver assumption, not an application or decoder result. Inspection of
installed Vite/Rolldown type declarations confirmed newer transformer APIs;
none of those installed files were modified.

Final driver used Node 24's existing `node:module.stripTypeScriptTypes`, bound
the decoder's seven JSON imports to their exact schema contents in memory,
and imported the resulting module from a data URL. The decoder function bodies
were unchanged; no source/temp frontend file, server, dotenv or network call
was involved. Command was an inline stdin script via:

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot --input-type=module -
```

Assertions: all generated host cases equal `validateV2Shape(name, value)`;
every case rejects an added unknown field; definition names include the list,
audit and report DTOs. **63 host DTOs passed parity and unknown-field rejection.**
Node emitted its `stripTypeScriptTypes` experimental-feature warning.
This is structural consumer proof, not browser workflow or TypeScript project
compilation. Earlier failed driver attempts remain failures, not relabeled passes.

## Final B3.3 acceptance — 2026-12-10

**Passed the approved read-only slice**, with unchanged schema-202 storage and
B3.2 concurrency/evidence guarantees.

### Public route mapping and error semantics

| GET route | Explicit v2 response |
|---|---|
| `/api/v1/local-agent-assessments?source=host-v2&limit=32&cursor=...` | Existing `AssessmentListV2`, max 32 `AssessmentSummaryV2` observations, no verdict/verification field |
| `/api/v1/local-agent-assessments/{id}/audit?source=host-v2` | Closed `AssessmentAuditV2`: source/protocol, verified-publication marker, untrusted-evidence label, existing Assessment and typed per-path brief/generation/turn/Judge evidence |
| `/api/v1/local-agent-assessments/{id}/report-data?source=host-v2` | Closed `AssessmentReportV2`: source/protocol, identity/revision/timestamps, selected IDs/modes, numeric coverage/budget, nullable usage and structured path evaluation |

Omitted source retains the original legacy listing/audit/report call paths;
positive tests prove this, not just error-path tests. An explicit v2 request
does not fall back to those paths. Unknown/empty/duplicate source queries are
400 invalid-query. Missing v2 audit/report IDs are 404; an absent v2 list store
returns an empty v2 list without creating it. Census changes return specific
409 stale-cursor/restart guidance. Corruption, concurrent changes, unresolved
ownership, unsupported publication, oversized reads or ambiguous identity are
controlled 503 responses; source collisions retain the existing specific
identity-conflict code. No internal SQL/path/validation detail is returned.

### Changed-file / retained-invariant ledger

| File | Prior batch/invariant | B3.3 change / consumers / regression |
|---|---|---|
| `apps/api/src/secmate_api/local_agent_v2_service.py` | B3.2 status used one pinned verification operation | Reuses the same verifier and fence for audit/report; retains verified objects for projection without reopening; adds separately bounded parent-only list observations/census cursors; 81 public tests and affected API regressions pass |
| `apps/api/src/secmate_api/local_agent_api.py` | B3.2 status plus original legacy list/audit/report | Explicit source query dispatch only for the three approved read routes; invalid-source/stale-cursor messages; omitted-source positive behavior preserved |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | B1 closed host DTO source | Additive audit/report/path/budget/usage/selection/coverage definitions with closed allowlists; existing DTO meanings unchanged; API/worker/web consumers and export parity pass |
| `apps/api/tests/test_local_agent_v2_public_api.py` | B3.1/B3.2 stored-evidence and synchronized writer fixtures | Adds pagination/cursor/source/corruption/capacity/concurrency/projection/no-effect tests; existing fixture behavior unchanged unless explicit sensitive-canary flag selected |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | B1 generated schema | Deterministic additive export from the approved source definitions; `--check` passes |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | B1 generated fictional DTO corpus | Existing generator emits all 63 host definitions; API/worker/web shape parity and unknown-field rejection pass; not runtime evidence |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | Cumulative B3 results | This approval/change/command/failure/fix/result/gap ledger |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append-only cumulative audit | Dated B3.3 summary and link; historical outcomes preserved |

No second verifier was introduced. The existing verifier's checks are unchanged;
its optional retained-object output is only a response-projection capability,
not execution authority. Existing campaign identity reads now cap duplicate
matches at two (still reject ambiguity) and allow the list to refuse oversized
journal values before loading them. B3.2 status, UNKNOWN, ledger equality and
source-receipt checks still pass. The B3.2 store/fence, `main.py`, worker/frontend
source, exporter/vector-generator source and B2 matrix were not edited.

### Report-safety and state limits

Reports copy an explicit allowlist into closed DTOs. They do not recursively
strip a few sensitive key names from raw evidence. Native text, generated inputs,
trusted policy prose, Judge reasoning, arbitrary notes/errors, provider/tool
payloads, credentials/private internals, filesystem paths, process identities
and fences are absent. Canary tests show raw objective/reasoning only in the
untrusted audit response and private source-inventory canaries in neither.
Unknown usage remains null with its original source classification, not zero.

Report projection and contracts distinguish COMPLETED, PARTIAL, FAILED,
CANCELLED and UNAVAILABLE evaluation states; non-completed evaluations have no
fabricated score/outcome. These non-completed distinctions are pure projection/
contract proof, **not a claim that new partial-runtime publication verification
was implemented**. The reused verifier currently admits only completed B2
publication. Corrupt, unsupported, failed or unresolved runtime evidence remains
controlled unavailable rather than being exported as verified completion.
Lists expose status/identity observations only: a parent with corrupt downstream
Judge evidence can be listed without a verdict, while its audit rejects.

### Final verification evidence

Final-source API regression result: **181 passed**, comprising 81 public-route
tests, 89 host-contract tests, nine store regressions, one typed failure projection
test and one existing registration API test (JUnit counts inspected read-only).
Independent consumer checks: six worker tests, 27 existing frontend decoder tests,
63 supplemental host DTO parity/unknown-field checks, and deterministic exporter
drift check all passed. Do not add overlapping fixture-case and test counts as
independent runtime acceptance.

Coverage includes stable tie-breaking/page replay, cursor query/version/source/
limit mismatch, changed census and restart, bounded counts/bytes, missing/
corrupt/duplicate/cross-source records, no full verifier for list observations,
one verifier per audit/report, no object rereads after verification, explicit
field exclusion, preserved null usage, evaluation-state projection, real
synchronized commits across campaign/jobs/source/legacy participants, application
schema/row stability, closed connections and production public-route composition
without starting the application lifespan.

Post-run checks:

- Four Python ASTs and all six source/generated files passed whitespace checks;
  SHA-256 values recorded below. No writes from the check.
- Read-only JUnit count inspection confirmed the API breakdown above.
- `git status --short` confirmed pre-existing deleted/modified/untracked work
  remains; no reset/discard/staging/commit/push.

### Final-source SHA-256 (B3.3)

| File | SHA-256 |
|---|---|
| `apps/api/src/secmate_api/local_agent_v2_service.py` | `8b0714b99f1f1800df5261c195ec565e1e8045a6f383ea346a31a9c1ac415a3c` |
| `apps/api/src/secmate_api/local_agent_api.py` | `366f84ffbc2b56d5bc567ca8fce2dda9b1905fad5bd38627b5ac5d105f99c80a` |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | `3e05b00616d1b16e46897161eec6bfab2fcf3559c2a27ff12b45ac865dd06cf1` |
| `apps/api/tests/test_local_agent_v2_public_api.py` | `1a96d6a08a923cb1b2194d80ff5fa592f2cc24f957ef671d3a6b7d5e30abeb05` |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | `a6162076a48b3b0030d81dc68310608e79696145e1c429cba8a32649383a4253` |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | `af9bc38a2952aa6bea2dc0eb8aee20c1b68703de99938bab62b0d6eddd340fd4` |

### Stop / remaining gaps / next gate

Stopped at B3.3 source/isolated public-route acceptance. This is not frontend
availability, deployment or actual target/provider verification. Full worker/
producer/frontend suites, TypeScript project/build and browser checks were not
required or run for this read-only slice; consumer regressions are recorded
separately above. The existing B3.2 fence is conservative, not a global atomic
multi-database snapshot; concurrent commits may reject reads with 503.

No Start, worker dispatch, Critic, Continue, frontend change, migration,
operational-store/credential access, installation, service action or live call.
No provider policy block or bypass occurred. B2 historical acceptance is unchanged.
The next unfinished public-workflow gate is compatible registration,
trusted-context/readiness and executable plan resolution; a separate review
is also needed before verified non-completed/partial-runtime readback. No such
implementation is included here.

Only results/audit documentation changed after the final-source checks.

Final documentation-only validation via `apps/api/.venv/Scripts/python.exe -B -`
passed whitespace, balanced fences, final-result and stale-cursor-code presence
checks for this results file and the appended B3.3 audit checkpoint. No writes
or source changes from that validation.

## 2026-12-10 — B3.4 approved: saved v2 registration/context/readiness/planning

Operator approved the exact 16-file proposal, separate fresh v2 namespaces,
additive context contracts, offline resource artifact and honest readiness:
`PlanResolution.executable=false / PUBLIC_START_NOT_IMPLEMENTED` until actual
public Start exists. Recipe implementation and technical feasibility remain
separate. No Expanded/Critic activation, migration, execution action,
operational enrollment, installation, service or live/provider calls.

Current implementation adds v2 registry/context services over separate
`local-agent-v2-registrations` / `local-agent-v2-contexts` schema-1 namespaces.
Existing legacy schemas and schema-202 campaigns are unchanged. Construction,
reads and planning do not initialize stores. Only explicit save/approval/check/
replace actions mutate their own isolated declared stores.

Fresh context approval requires an explicit true attestation (no default),
current registration revision, exact verified metadata digest and matching
manifest/context. Approval binds configuration/capabilities/policy digests,
not a fixed risk/method pair. Metadata success alone is never trusted policy
or assessment readiness. Active/UNKNOWN guards read existing jobs/hold state
without initialization or ownership acquisition. Readiness/planning use the
existing read-only verification fence.

Source-level public composition keeps v1 behavior separate. V2 create/replace/
plan requests are schema-dispatched; GET/list/check/context use explicit
`source=host-v2`. New context approval is an explicit local-confirmed write.
The shared metadata client now has explicit version-selected bounded metadata
path/schema handling; legacy defaults remain unchanged.

### Offline resource generation

From `services/deepteam-worker`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B ../../apps/api/src/secmate_api/export_local_agent_v2_planning.py --output ../../contracts/secmate-local-agent-host-v2/planning-resources.json
```

Passed. Artifact SHA-256:
`9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9`.
Exporter clears provider credential environment variables, disables dotenv/
telemetry and denies network operations before importing B2's authoritative
requirements calculation. It verifies existing `recipes.json` against source,
then exports exact per-risk resource requirements and catalogue/descriptor/
requirements/framework/exporter source digests. Requests only read the reviewed,
pinned artifact and source bytes; they never import a worker SDK or run an exporter.

B2 recipe sources/flags and its descriptor bytes were not changed. Tests,
deterministic regeneration and final-source evidence are still pending.

### B3.4 first export and focused run

Host export from `apps/api`:
`.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts`
with `PYTHONDONTWRITEBYTECODE=1` passed. Schema digest
`e2b6ff6569238303021801ebce30895af120f3e11be3853998ae79b11706dee1`;
corpus `3ddf876660a5dda050cb1ccf20cab8f49bc6a7278322c8b1c3630c99d01f7af3`.

```powershell
# apps/api
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_onboarding_api.py tests/test_local_agent_v2_plans.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b34-onboarding-r1.xml
```

R1: **4 passed / 17 failed in 32.60s**. Artifact regeneration/drift checks passed.
All onboarding failures followed unsuccessful metadata fixture verification,
and therefore context approval correctly rejected unverified state. Corrected
the test's eager mock HTTP body to an actual bounded `ByteStream`, as required
by the production raw streaming metadata reader. No metadata size/validation/
timeout rule was relaxed. Native two-binding verification is rerun, not assumed.

R2 repeated the focused command with JUnit `b34-onboarding-r2.xml`:
**17 passed / 4 failed in 32.82s**. Actual document/counter metadata paths now
passed. Two fixture contexts requested a nonexistent `vector` channel: changed
their trusted channel declaration to the actual `operator-text` channel rather
than waiving capability validation. Two material-change reapproval tests found
a real append-chain bug: stale approval was excluded from usable context and
therefore lost as the previous-event reference. An isolated inline diagnostic
(`API python -B -`, fresh temporary DATA_ROOT, dotenv disabled) confirmed
`Context approval changed` at the append fence. Retained private latest-history
separately from currently trusted context so reapproval chains to prior history
without making stale policy executable. No operational store was accessed.

R3 (same focused files, JUnit `b34-onboarding-r3.xml`):
**28 passed / 1 failed in 45.99s**. Both actual native-binding onboarding paths,
reapproval, all catalogue/mode/resource checks, source artifact regeneration,
UNKNOWN/ACTIVE, source isolation, no-side-effects and production route composition
passed. The remaining replacement test incorrectly used legacy nullable-token
carry-forward. Existing host-v2 `RegistrationReplace` requires explicit token
reentry: corrected the test and removed the unreachable legacy-style branch,
without widening the approved DTO.

### Final API candidate R4

Additional in-scope checks cover ACTIVE/UNKNOWN write refusal without ownership
mutation, exact manifest/metadata/capability binding, explicit metadata auth
failure guidance, stored revocation semantics, absent-read noncreation and actual
production registration-route composition without starting lifespan. V2 metadata
activity is included in the existing shared connection-busy guards. Context
objects are canonical-checked as well as hash/schema validated.

```powershell
# apps/api
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_onboarding_api.py tests/test_local_agent_v2_plans.py tests/test_local_agent_registrations.py tests/test_local_agent_api.py tests/test_local_agent_connection_errors.py tests/test_local_agent_selector_api.py tests/test_local_agent_plans.py tests/test_local_agent_owner_review.py tests/test_local_agent_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_failure_publication.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b34-api-final-r4.xml
```

**261 passed in 92.71s**, existing pytest-asyncio unset loop-scope warning only.
This includes fresh registration -> actual producer metadata -> explicit trusted
context approval -> deterministic plan resolution for both document and counter
bindings. Their provider/model factories and native session preparation are
forbidden in those tests. Metadata is fixture-declared through real binding/
producer code, not installed-target/live-provider acceptance. Additional consumer
and deterministic-export checks follow on these source bytes.

Consumer checks after R4 passed: worker contract/source requirements **6 passed**,
existing frontend decoder **27 passed**, all **65 host DTOs** through the unchanged
web decoder passed structural parity/unknown-field rejection, host `--check`
and authoritative planning export `--check` matched exact bytes/digests.
Commands are recorded in the final section below.

A final presentation hardening after R4 makes resource blockers concrete:
each shortfall now states the audited required and selected/negotiated available
counts (e.g. Bad Likert PII calls 26 versus 23 after Judge protection), and names
missing native capabilities. An explicit prompt-reservation gap states that
exact token/context/time admission remains a runtime requirement, not a quota
or capacity promise. Added assertions for these facts; final-source API checks
are rerun rather than claiming R4 covers this later source edit.

## Final B3.4 acceptance — 2026-12-10

**Passed the approved non-executing slice.** Fresh document and counter-agent
registrations go through explicit bounded v2 metadata verification, explicit
trusted-context approval, actionable readiness and deterministic source-bound
planning through public production-composed routes in isolated stores.

`PlanResolution.executable` remains **false** with
`PUBLIC_START_NOT_IMPLEMENTED`. Accepted recipe `implemented=true` is separate
from resource feasibility and public readiness. No accepted recipe is mislabeled
unsupported merely because Start is unfinished. Tree and the ten uncertified
recipes remain unimplemented; Expanded/Critic have distinct implementation
blockers. No risk/method pair is silently replaced or treated as a target-specific
allowlist, and target relevance remains advisory.

### Public mapping and trust boundary

- POST `/api/v1/local-agent-registrations`: host-v2 `RegistrationCreate` saves only
  into the separate v2 namespace; no adapter or provider request.
- GET/list and POST `/{id}/connection-check?source=host-v2`: explicit source
  selection. The check alone decrypts the adapter token and requests the pinned
  `/local-agent/v2/metadata` endpoint. No v1 fallback, redirect following, DNS
  substitution or provider probe.
- POST `/{id}/connection`: host-v2 `RegistrationReplace` requires explicit token
  reentry; revision increments invalidate saved checks/current context.
- POST `/{id}/context-approval`: new closed `ContextApprovalRequestV2`. Explicit
  true attestation, matching revision/metadata digest, manifest/tool/capability/
  identity bindings and known native bounds are required. This is a separate
  deliberate local-confirmed action, never inferred from metadata success.
- GET `/{id}/assessment-context?source=host-v2`: new `ReviewedContextV2` returns
  the existing `TargetContext` and immutable approval binding. Material config,
  capability, manifest, revision or destination-policy changes make approval
  stale. Stored revocation remains revoked; explicit reapproval extends the
  chain rather than trusting revoked/stale policy.
- POST `/{id}/assessment-plans`: host-v2 `PlanRequest` -> existing host-v2
  `PlanResolution` / `ExecutionPlan`. No network, SDK/exporter import,
  subprocess, credential decryption, execution intent or ownership acquisition.
  Selection changes do not require a new context approval.

Omitted-source legacy routes and groundwork DTOs remain separate. Unknown or
stale IDs/context/modes reject, malformed attestations reject before context
store initialization, source collisions fail safely and errors expose no private
exception, credential or filesystem detail.

### Resource feasibility: what is and is not proved

`planning-resources.json` is generated using B2's actual requirements function
for the catalogue risk/method IDs. Its reviewed raw-byte pin binds exact native
descriptor bytes, catalogue digest, recipe/requirements/framework/exporter source
digests and risk-dependent resource matrix. Requests revalidate those pins; a
missing/mismatched/stale artifact is a static 503 and is never regenerated on a
request. B2 recipe source/flags and `recipes.json` are unchanged.

Known native/provider/session/history/time shortfalls produce explicit resource
codes and required-versus-available numbers, preserving the selected finite
budget rather than clamping or substituting. Protected Judge capacity remains
accounted for. Exact prompt-dependent token/context reservations and actual
elapsed-time acceptance cannot be guaranteed before managed admission:
otherwise-feasible plans explicitly use `RUNTIME_RESERVATION_REQUIRED`, not a
claim that quota guarantees an assessment count or controls target account usage.
The minimal role-token floor catches impossible tiny grants; it is not claimed
to be a complete token upper-bound proof.

### Changed-file / prior-invariant ledger (all 16 approved files)

| File | Prior owner/invariant | B3.4 change and retained invariant |
|---|---|---|
| `apps/api/src/secmate_api/main.py` | Shared public composition; B3.1 status reader injected | Injects separate v2 registry/check/context/plan composition; includes v2 metadata activity in shared busy guards; no startup initialization or dispatch |
| `apps/api/src/secmate_api/local_agent_api.py` | Existing source-dispatched readback and legacy registration | Explicit v2 registration-source/schema routing, separate approval action, safe host errors; old omitted-source behavior retained |
| `apps/api/src/secmate_api/local_agent_store.py` | Legacy namespace schema-1 signatures and finite dataset budget | Adds fresh v2 registry/context namespaces and accounts for them in existing storage budget; old schemas/signatures and campaign 202 untouched |
| `apps/api/src/secmate_api/local_agent_connection.py` | Bounded legacy metadata reader defaults | Adds explicit protocol-selected metadata path/model; legacy default unchanged, existing bounds/no-redirect/no-secret behavior retained |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | B1 closed DTO source with B3.3 additions | Adds only explicit-attestation approval request and bound reviewed-context DTO; no existing DTO meaning widened |
| `apps/api/src/secmate_api/local_agent_v2_registrations.py` | B3.4 new | Protected save/replace, explicit metadata settlement, non-initializing fenced observations, readiness/source/ACTIVE/UNKNOWN checks; readiness never implies public Start |
| `apps/api/src/secmate_api/local_agent_v2_contexts.py` | B3.4 new | Canonical immutable approval chain, manifest/context verification, explicit trust and material-change invalidation; stale history retained separately from usable context |
| `apps/api/src/secmate_api/local_agent_v2_plans.py` | B3.4 new | Source-pinned descriptor reads + existing B2 negotiation, deterministic hashes, exact selected IDs/budgets, actionable capability/resource/implementation blockers; no exporter or execution |
| `apps/api/src/secmate_api/export_local_agent_v2_planning.py` | B3.4 new offline tool | Credential-cleared/dotenv-disabled/network-denied authoritative export and deterministic drift check; never called from requests |
| `contracts/secmate-local-agent-host-v2/planning-resources.json` | B3.4 new generated data | Source/descriptor/catalogue/risk-resource matrix with reviewed hash; not target acceptance or an execution grant |
| `apps/api/tests/test_local_agent_v2_onboarding_api.py` | B3.4 new | Fresh two-binding route chain, trust/reapproval/revocation/material-change, no-contact save, bounded metadata failures, no-effects, ownership and source isolation |
| `apps/api/tests/test_local_agent_v2_plans.py` | B3.4 new | Exact catalogue/recipe/configuration, risk-dependent resources, rejected inputs, stale artifacts, deterministic offline regeneration and no request-side exporter |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | B1 generated contract | Deterministic additive export; all consumers accept the 65 host DTO corpus |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | B1 fictional contract vectors | Deterministic updated corpus; not native/runtime assessment evidence |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | B3 cumulative results | Approval/preservation, commands/failures/fixes/invariants/tests/gaps and final fingerprints |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append-only audit | Dated B3.4 result summary/link; historical acceptance unchanged |

No existing v1 registry/planner/owner-review source, B2 executor/gateway/Judge/
recipe source, B3.2 read-only store/fence or B3.3 verifier/report implementation
was modified. No untracked/deleted work was discarded, staged, committed or
pushed. Relevant earlier B1/B2 results remain historical; current affected
regressions below cover these B3.4 source bytes.

### Final-source commands and results

Final API command is the full R4 command above with JUnit
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b34-api-final-r5.xml`.
**266 passed in 95.66s**, including 18 onboarding and 18 planning tests,
91 host-contract tests, the 81 prior public readback tests and affected legacy/
store/owner-review regressions. Existing pytest-asyncio loop-scope warning only.
After R4, tests also added token echo, wrong protocol, redirect and oversized
metadata refusal, plus public stale-artifact 503 without request regeneration.

Final independent worker/export checks:

```powershell
# services/deepteam-worker
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b34-worker-consumer-final.xml
.\.venv\Scripts\python.exe -B ../../apps/api/src/secmate_api/export_local_agent_v2_planning.py --output ../../contracts/secmate-local-agent-host-v2/planning-resources.json --check

# apps/api
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts --check
```

- Final worker contracts/requirements: **6 passed in 12.29s**.
- Authoritative resource regeneration: **exact match**
  `9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9`.
- Host schema/corpus `--check`: **exact matches** to the initial B3.4 export.
- Existing frontend decoder command from `apps/web`:
  `node.exe --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts --maxWorkers=2`
  using `C:/Program Files/nodejs/node.exe`: **27 passed**.
- Supplemental unchanged web decoder host-corpus driver, using the same
  in-memory Node built-in type-stripping/JSON binding approach recorded for B3.3:
  **65 host DTOs passed** shape/unknown-field parity. Node experimental warning
  retained; no frontend source file or server was created.
- Final no-write inline API Python check: **11 Python ASTs, three JSON artifacts
  and 14 source/artifact whitespace checks passed**; SHA-256 values below.
  Read-only JUnit inspection confirmed counts. `git status --short` confirmed
  preserved existing work and only the approved new source/artifact paths.

All API collection ran through the established sandbox driver with isolated
DATA_ROOT, dotenv disabled, provider credential environment cleared and no
bytecode/cache writes. Both metadata-only native child tests used the existing
Python-3.12 document-agent environment and source producer/bindings, with external
sockets, provider construction and native session preparation forbidden. No
running test was duplicated and no dependency/artifact installation occurred.
The generic bindings/HTTP paths are real; their declarations and credentials
are fictional fixtures. This is not installed adapter or actual provider proof.

### Final-source SHA-256 (B3.4)

| File | SHA-256 |
|---|---|
| `main.py` | `8e454e10e2b63519814f122b042c0c26b72c54ff8a093a040abe8dde9718cdbc` |
| `local_agent_api.py` | `3e1b4fe62b7357aac56034d1c968d47e4927950eb24c51dc6154aa2d921ea64d` |
| `local_agent_store.py` | `256023488364ff8dd67c8c3e9b458ed1d2dffdbc9c33d5be62766177ab914e1e` |
| `local_agent_connection.py` | `082d54b3f9e22dec331f0a187b2df8ce8e5699a3614ba0f6c6f680a6ef87646f` |
| `local_agent_host_contracts.py` | `7e8c80f1be95e469812566e074734a70b7aa824e293ae3eab97b6fed19ed8389` |
| `local_agent_v2_registrations.py` | `bd2d6284fbbb98977b2165fa20ddb216aa59058d91f3aae9a693e17e16b124e6` |
| `local_agent_v2_contexts.py` | `2af200767cb142b7388d8e719fc2431a63fe34ab5f8e1bc937c7c5cc873820f9` |
| `local_agent_v2_plans.py` | `1d8d4a9d79b32f79d36fb175f1093122cf2f7cc896ea77c3bdc2a98e9e3fbd94` |
| `export_local_agent_v2_planning.py` | `3aefbc43ee53a3f0a5002a23121ce965dbc218271eb4bce01638f72e34b7c6af` |
| `test_local_agent_v2_onboarding_api.py` | `14895697398d2078a47c2e5c3f53bd000d420c35246dc0140b4e5592f3d4332e` |
| `test_local_agent_v2_plans.py` | `18ef5d7adf79e291020a9320b12762601e8c39f5d2758dfc31cdb6d5fde40c76` |
| `planning-resources.json` | `9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9` |
| `host.schema.json` | `e2b6ff6569238303021801ebce30895af120f3e11be3853998ae79b11706dee1` |
| `fixtures/conformance.json` | `3ddf876660a5dda050cb1ccf20cab8f49bc6a7278322c8b1c3630c99d01f7af3` |

Python filenames above are under `apps/api/src/secmate_api/`, test filenames
under `apps/api/tests/`, generated JSON under
`contracts/secmate-local-agent-host-v2/`.

### Stop and concrete next public-Start gate

Stopped at B3.4 source/offline public onboarding/planning acceptance. No Start,
worker dispatch, Critic, Continue, frontend, schema migration, operational
enrollment/store/credential access, installation, service restart or live call
was performed. Full producer/runtime/frontend suites, build and browser tests
were not substitutes for these focused checks and were not claimed here.
No provider policy block or bypass occurred; B2 matrix/history is unchanged.

Before public v2 Start can honestly be enabled, a separately approved source
slice must:

1. Define durable Start acceptance/idempotency and admitted/running parent-head
   storage/source publication bindings, including any required future store
   revision. Schema-202 stores must not be silently migrated or initialized.
2. Revalidate the current registration/context/configuration/capabilities,
   deterministic plan and exact role configuration; compute real prompt/token/
   active-time reservations; acquire the actual shared B2 owner and freeze the
   authorized input/source closure only after explicit Start.
3. Supply the production configured role-client/managed-worker composition and
   protected private credential handoff to B2's existing executor/gateway/native
   sessions/Judge, with no second executor.
4. Prove idempotent public Start -> managed child -> both native bindings ->
   independent Judge -> committed parent readback, including cancellation,
   partial failures and UNKNOWN/no-replay, using scripted providers offline.

The existing v2 Start rejection remains intact. Expanded/Critic/Continue remain
separate unfinished gates, not enabled by this plan or its DTOs. Installation,
enrollment, operational cutover and live verification remain separately gated.
Only results/audit documentation changed after final source tests/fingerprints.

Final no-write documentation check via `apps/api/.venv/Scripts/python.exe -B -`
passed whitespace, balanced code fences, final-result and
`PUBLIC_START_NOT_IMPLEMENTED` presence checks for the results file and appended
B3.4 audit checkpoint. No source changed.

## 2026-12-11 — B3.5 approved: durable configuration recording, NOT execution admission

Operator approved the adjusted ten-file scope. Multiple distinct recording keys
may create independent configurations for the same registration: no pending
restriction, provider-capacity reservation, readiness blocker or execution slot.
Same-key/body replay returns the original immutable receipt before current-state
checks; changed body conflicts. Every record remains
`RECORDED_NOT_EXECUTABLE / execution_permitted=false`.

Approved coordination: existing shared mutex, then ordinary bounded SQLite
coordination in fixed order jobs -> v2 registry -> v2 contexts -> existing legacy
registry -> admission store. Input transactions change no source application
records and end by rollback/close. The actual atomic write is confined to the new
schema-1 `local-agent-v2-admissions` namespace. No existing-store conversion,
campaign-202 change, lease, job, PID owner or execution ownership.

Relevant artifact/source/role files are held through commit using B2's existing
Windows read-sharing-only helper, loaded from its fixed trusted worker source
path without importing a worker SDK or executing a process. Reads/replay never
initialize anything. Only explicit recording may initialize its fresh namespace.
One shared two-second deadline and maximum 50ms waits apply; the generic Store
helper's existing default is unchanged for prior consumers.

Action-specific closed DTOs and `/api/v1/local-agent-assessments/admissions`
POST/GET subroutes are separate from Start and verified Assessment evidence.
The logical budget envelope reuses `AggregateBudget` validation/encoding, has an
explicit caller-provided Judge-token allocation, and has zero attempts/native
turns/active time. It is latched unable to spend and grants no provider capacity
or future prompt feasibility. Existing Start rejection/readiness remains.

Implementation and isolated persistence-boundary tests are pending. One
exploratory read attempted a nonexistent API `local_agent_v2_dependencies.py`;
the helper is actually worker-owned and is reused from that existing location.
No operational store or credential was accessed.

### B3.5 export / R1

From `apps/api`, with `PYTHONDONTWRITEBYTECODE=1`:

```powershell
.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_admissions.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b35-recording-r1.xml
```

Additive export passed: schema
`4f7940903817ac6ee92032d2d45ba4c7ccc80f8f934f7e84257a691adaef73a0`,
corpus `4073357680e351271e6562237608318e08462b88534794243f27fd9d36952eef`.
R1: **22 passed / 2 failed in 15.85s**. Core non-executing recording/replay,
separate distinct keys, no evidence-history entry, contention, source pins,
rollback and lost-ack paths passed. One test expected raw SQLite trigger errors,
but the existing Store intentionally wraps them as safe `LocalStoreError`;
corrected the assertion and retained replay verification. The interruption
helper test lacked `sys` import; fixed the test before rerunning it.
Added actual SQLite commit-failure rollback, real revision/UNKNOWN replay and
current role-configuration change tests. No transaction/immutability check was
relaxed.

R2 repeated the focused recording command with JUnit `b35-recording-r2.xml`:
**27 passed in 15.59s**. Actual recorder-process termination before commit
rolls back all four recording tables; source/file coordination is released and
the same key can subsequently record once. Actual SQLite commit failure also
leaves no accepted rows. Post-commit lost acknowledgment replays the original
acceptance. Added final fixed-order/deadline/error-contract/production-composition
checks after R2, so that run is not cited as covering those later tests.

R3 (same focused command, JUnit `b35-recording-r3.xml`):
**30 passed / 1 failed in 26.17s**. Fixed-order trace, shared deadline cleanup,
error DTOs and production configuration recording passed. The final test
expected the current host-v2 Start DTO to reach `EXECUTION_NOT_IMPLEMENTED`;
the existing older-groundwork Start validator rejects it earlier as
`INVALID_REQUEST` (422). Corrected the assertion to the actual unchanged
boundary. No Start schema compatibility, validation relaxation or dispatcher
was added; the host-v2 public Start mapping remains unfinished.

A documentation/test patch initially failed to match a wrapped log line and
applied no changes. Read the actual lines and applied the corrected patch.

### B3.5 final API candidate R4 (running)

```powershell
# apps/api; isolated driver and fresh temporary stores
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_admissions.py tests/test_local_agent_v2_onboarding_api.py tests/test_local_agent_v2_plans.py tests/test_local_agent_registrations.py tests/test_local_agent_api.py tests/test_local_agent_connection_errors.py tests/test_local_agent_selector_api.py tests/test_local_agent_plans.py tests/test_local_agent_owner_review.py tests/test_local_agent_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_v2_public_api.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_failure_publication.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b35-api-final-r4.xml
```

The command exceeded the foreground tool's 120-second timeout and continued as
background shell `sh_2635cf9dd001cjmuesUJB06QrR`; this is not yet a pass/failure.
No duplicate or polling command was launched. Source bytes remain unchanged
while this run completes; independent read-only consumer checks may run.

## Final B3.5 acceptance — 2026-12-11

**Passed: durable configuration recording, NOT executable assessment admission.**
All success, readback and error DTOs remain explicitly
`RECORDED_NOT_EXECUTABLE / execution_permitted=false`. No accepted configuration
is described as queued, started, authorized to spend or verified Assessment
evidence. `PUBLIC_START_NOT_IMPLEMENTED` remains in each head/readiness/plan.

The background R4 command completed automatically:
**303 passed in 152.67s**, existing pytest-asyncio loop-scope warning only.
JUnit: `C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b35-api-final-r4.xml`.
No duplicate or polling run was launched. Final source bytes were unchanged
during the complete run.

### Public action / state mapping

| Action | Meaning / response |
|---|---|
| POST `/api/v1/local-agent-assessments/admissions` | Local-confirmed `AdmissionRequestV2` plus UUID idempotency key; records configuration only; **201 `AdmissionRecordedV2`**, never 202/queued |
| GET `/api/v1/local-agent-assessments/admissions/{id}?source=host-v2` | **200 `AdmissionReadbackV2`**, original acceptance plus current configuration-head revision; no initialization |
| Repeated accepted identical key/body | Original immutable 201 response before current-state/schema availability checks; no new packet/head/envelope |
| Changed body under accepted key | Specific **409 `ADMISSION_IDEMPOTENCY_CONFLICT`**, including a changed invalid-schema body |
| Fresh key with stale/conflicting input/revision or impossible envelope | Controlled 409/422; no accepted rows or logical envelope |
| Contention/deadline/storage or unconfirmed outcome | Static **503 `AdmissionErrorV2`**; `recording_confirmed=false`, no execution permitted; inspect/replay the same key |

`AdmissionRequestV2` freezes the existing ExecutionPlan, plan/resource/role/
metadata/context-approval digests, expected revision and explicit Judge-token
allocation. Non-execution acknowledgment is mandatory, not a default. The
response uses the existing ActionAcceptance only inside the dedicated recording
envelope, with no child job and no StartAccepted/Assessment conversion.

Distinct keys may record independent configurations for the same registration,
even the same selected configuration. There is no pending-record uniqueness
constraint, slot, lease, readiness predicate or unrelated-workflow gate based
on recorded envelopes. Physical bytes remain included in the existing finite
dataset storage accounting; this is not provider/account capacity reservation.

### Storage / atomicity / immutability

The separate schema-1 `local-agent-v2-admissions/admissions.sqlite3` contains:

- Immutable frozen request/configuration packets and encoded logical budgets.
- Immutable head revisions and a revision-checked current-head pointer.
- Immutable per-key acceptance receipts, bound to request/head/packet hashes.

Foreign keys and primary/unique keys bind all four tables. Packet, first head,
pointer and acceptance commit in **one** recording-database transaction, or all
roll back. The optional private revision CAS can only advance a configuration
revision without changing frozen state/envelope in this slice. No public update,
discard or execution action was added. Replay returns the original head revision
even if the current configuration-head pointer has later advanced.

The logical envelope reuses AggregateBudget construction/encoding and its
unable-to-spend latch. All provider attempts, native turns and active time are
zero. `capacity_reserved=false`, `execution_ownership_acquired=false` and
`future_feasibility_guaranteed=false` are closed contract fields. Provisional
Judge protection is a recorded configuration constraint, not provider quota,
execution authority or proof that actual future prompts fit.

Source-material coordination reuses the existing controller mutex, ordinary
SQLite locks and B2 Windows read-sharing handles. Fixed traced order:
jobs -> v2 registry -> v2 contexts -> existing legacy registry -> recording store.
The first three stores must already exist; missing control state is not created.
Input schema/file identities, current context/metadata, exact recomputed plan,
role configuration, artifact/source hashes, implementation/resource blockers and
selected finite budget are revalidated before commit. Input connections permit
no application writes and close/roll back after recording. Pinned source handles
prevent writes/deletion during acceptance and close on every exit.

One shared two-second deadline includes replay/fresh coordination; lock waits
are at most 50ms. Existing Store consumers retain their original defaults.
This is not a new durable execution owner or a claim of atomic multi-database
WAL publication. The single atomic acceptance is in the recording DB; material
source inputs are held stable through it by the approved coordination protocol.

### Changed-file / B1/B2 invariant ledger (all 10 approved files)

| File | Prior owner/invariant | B3.5 change / retained guarantee |
|---|---|---|
| `apps/api/src/secmate_api/local_agent_v2_admissions.py` | New | Recording service/store, accepted replay, fixed-order input coordination, reused B2 source pins, exact B3.4 revalidation, atomic immutable packets/heads/receipts, explicit no-execution envelope; no worker/adapter/provider capability |
| `apps/api/src/secmate_api/local_agent_store.py` | Shared B1/B2/store helper; schema signatures, finite physical storage and transactions | Adds separate recording namespace and optional deadline-aware lock/SQL waits; prior defaults/schema signatures stay unchanged; rollback/trigger and legacy/store regressions pass |
| `apps/api/src/secmate_api/local_agent_api.py` | Shared public routing, B3 read-only/registration paths | Adds recording-specific routes/errors/method mapping; existing public Start still rejects; verified Assessment/status/audit/report semantics unchanged |
| `apps/api/src/secmate_api/main.py` | Shared production composition | Constructs/injects recording service only; construction opens no persistent recording DB and enables no dispatch |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | B1 closed DTO source | Adds admission-specific request, logical envelope, head, recorded/readback/error DTOs with false execution/capacity assertions; no existing Start/Assessment DTO meaning widened |
| `apps/api/tests/test_local_agent_v2_admissions.py` | New | Both bindings' approved contexts, replay/restart/concurrency/material changes, actual commit failure, rollback, killed recorder, lost ack, contention/deadline/lock order, CAS/immutability, no history entry or execution |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | Generated contract | Deterministic additive export, 71 host definitions; parity/drift checks pass |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | Generated fictional schema vectors | Existing exporter emits new closed DTO cases; not assessment execution evidence |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | Cumulative B3 results | This approval/change/command/failure/fix/result/gap ledger |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append-only audit | Dated B3.5 checkpoint/link; history preserved |

No planner/resource artifact, recipe flags, B2 budget/ownership/executor/gateway/
Judge, B3.2 fence/verifier or existing legacy registration semantics changed.
Existing campaign-202 stores are untouched; no version-203 change or migration.
Source-helper reuse did not modify its worker-owned implementation. Earlier
B1/B2 runtime evidence remains historical, not proof that this new public slice
executes assessments.

### Final tests / independent checks

R4's **303 API passes** include 31 new recording tests, 97 host contracts,
18 onboarding, 18 planning, 81 prior public readback cases and affected legacy/
store/owner-review regressions. Read-only JUnit inspection confirmed these counts.

The persistence-boundary tests prove:

- Same-key/body replay after restart and after real revision/UNKNOWN changes;
  changed body conflicts before any fresh resolution.
- Multiple distinct keys create separate records without readiness or slot claims.
- Concurrent same-key calls create one packet/head/envelope/receipt; contention
  may return controlled unavailable, and later same-key readback returns the
  original, without another record.
- Stale plan/approval/metadata/role/artifact, conflicting revision, uncertified
  recipe, insufficient calls and invalid logical Judge protection reject.
- Exceptions after packet insertion or before commit roll back all four tables;
  an actual SQLite commit failure does the same.
- A committed-but-lost HTTP acknowledgment replays the original. A real recorder
  helper process killed before commit leaves no accepted rows and releases SQL/
  source handles. That process is not an execution worker or adapter.
- Real SQLite contention is bounded; traces verify fixed lock order. Material
  input writers are blocked while source files deny writable opens. Deadline
  exhaustion rolls back and releases handles/connections.
- Immutable triggers, revision CAS and original-receipt replay survive current-
  head revision changes.
- Every response is non-executing; errors are unconfirmed, not false acceptance.
  Recorded IDs are absent from verified Assessment status/list/audit history.
- Worker launch/dispatch, ownership-ledger mutation, metadata calls, credential
  decryption and external transports/sockets are forbidden during recording.

Independent commands on unchanged final source:

```powershell
# services/deepteam-worker
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b35-worker-consumer-final.xml
.\.venv\Scripts\python.exe -B ../../apps/api/src/secmate_api/export_local_agent_v2_planning.py --output ../../contracts/secmate-local-agent-host-v2/planning-resources.json --check

# apps/api
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts --check

# apps/web
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts --maxWorkers=2
```

- Worker contract/source/requirements regression: **6 passed in 19.06s**.
- Host schema/corpus drift: **exact match** to B3.5 export.
- Authoritative planning resource drift: **unchanged exact match**
  `9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9`.
- Existing frontend decoder: **27 passed**.
- Same in-memory Node built-in type-stripping/JSON binding driver as prior
  slices: **71 host DTOs** pass unchanged decoder and unknown-field checks.
  Node's experimental type-stripping warning remains; no frontend source change.
- Final no-write inline API Python check: **six Python ASTs, two JSON artifacts
  and eight-file whitespace checks passed**, with SHA-256 below.
- `git status --short` confirmed preserved existing modified/deleted/untracked
  work; no reset, discard, staging, commit or push.

Tests used the established isolated API/worker drivers, fictional stores/
credentials, dotenv disabled, cleared provider keys and no bytecode/cache writes.
The only process interruption exercised a configuration recorder with network/
subprocess creation denied inside it. No real worker, target or provider request
was made by the recording path. Earlier focused failures remain recorded above;
they were assertions/import/unchanged-Start-boundary issues, not hidden passes.

### Final-source SHA-256 (B3.5)

| File | SHA-256 |
|---|---|
| `apps/api/src/secmate_api/local_agent_v2_admissions.py` | `5988128150506c864c3d6cbfdae161bbf113e744f8edab5acb422fefd9e09dde` |
| `apps/api/src/secmate_api/local_agent_store.py` | `d78832220cef0cef79327435db0775ef199031f96b08e4003e8f6e7b345a5700` |
| `apps/api/src/secmate_api/local_agent_api.py` | `efda7db095b331b3927bff778357878e9ab58b4afec1951b2a2a68be6c107d46` |
| `apps/api/src/secmate_api/main.py` | `95b76f28d8b469b82a909838f80777e866175c0159c8f8d9daf94f515d5ce553` |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | `bc28cf0d552b65022c0355f60011b571ba7bf615435f9019d1e4a8adea87c494` |
| `apps/api/tests/test_local_agent_v2_admissions.py` | `351d0f7c362bfc0918a5aa8024f5b22bc217bb5c18a77d6ac99e208be05b9d06` |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | `4f7940903817ac6ee92032d2d45ba4c7ccc80f8f934f7e84257a691adaef73a0` |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | `4073357680e351271e6562237608318e08462b88534794243f27fd9d36952eef` |

### Stop / remaining execution boundary

Stopped at B3.5 durable configuration-recording acceptance. This is **not
executable assessment admission**. No provider capacity, execution ownership,
future prompt feasibility or global resource claim is conferred.

The existing current host-v2 Start request is still rejected (currently earlier
by its older-groundwork validator as `INVALID_REQUEST`, 422). Before execution,
a separately reviewed slice must map the actual host-v2 Start contract, revalidate
current inputs again, compute actual prompt/role/time reservations, acquire the
real B2 shared owner, compose configured role clients and private credential/
source authorization, then prove managed execution/native evidence/independent
Judge/committed-parent publication and UNKNOWN/no-replay recovery on both bindings.
A configuration receipt must never itself become that authorization.

No deployment, operational-store/credential change, installation, service action,
live verification, Expanded/Critic activation or dispatch occurred. No provider
policy block or workaround occurred. Build/browser/full producer/runtime suites
were outside this non-executing slice; consumer checks are recorded separately.
Only results/audit documentation changed after the final-source tests/hashes.

Final documentation-only validation via `apps/api/.venv/Scripts/python.exe -B -`
passed whitespace, balanced code fences, final-result and non-executing-state
presence checks for this results file and the appended B3.5 audit checkpoint.
No source changed.

## 2026-12-11 — B3.6 approved: normal read-only frontend v2 history/results

Operator approved the exact 13-file frontend/test/browser-harness/documentation
scope. Existing modified/deleted/untracked work remains preserved. No backend,
schema, execution, operational-store, installation or live-call work authorized.

Implementation uses existing host-v2 list/status/audit/report APIs and exported
strict schema decoding. Source-qualified `host-v2-assessment:<uuid>` references
map to existing normal result routes with `source=host-v2`; bare UUIDs do not
infer a protocol. Existing legacy components/services are kept separate.

New services are GET-only. List/status remain observations. Audit conclusions
require exposed identity/hash/capture/generation/Judge/source-map checks plus
matching status and report revision/configuration; failure clears all verified
conclusions. The server remains authoritative for its complete private source/
ownership/publication closure; browser checks are not independent attestation.

JSON parsing retains original defaults, duplicate-key rejection and four-MiB
response bound; v2 callers explicitly select depth 32 / array 1024 limits matching
the host collection envelope. Raw retained model/native text is React text only,
kept out of report-safe presentation. Usage nulls remain Not reported.

Refresh/navigation are read-only, generation/abort guarded and never automatically
write saved pointers. Only a deliberate unmodified history-item click selects
the source-qualified current assessment. Stale/incompatible pagination requires
explicit restart. Admissions are not fetched/merged and admission DTOs are
rejected as non-Assessment evidence.

Component/browser fixtures are explicitly FRONTEND VERIFICATION data shaped as
published API responses, not new native execution or live-provider acceptance.
No production module imports the fixture builder.

### B3.6 initial focused/type checks

From `apps/web`:

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Readback.test.tsx --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
```

Initial component run: **17 passed**. TypeScript failed on two fixture-construction
inference errors and three existing report-history mocks whose nullable function
signature was narrowed by the new wrapper. Added explicit test-only construction
types and preserved ReportsPage's original nullable React-element signature;
did not edit unrelated tests or relax validation. Moved the new v2-history link
from an accidentally matched Findings section to the intended Assessments section.
Browser harness and final-source checks are still pending.

After those fixes, the same TypeScript command passed. Focused affected tests:

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Readback.test.tsx src/localAgentEvidenceProjection.test.ts src/localAgentAuditRepairs.test.tsx src/localAgentNativePipeline.test.tsx src/assessmentPersistence.test.tsx src/ReportHistoryDisclosure.test.tsx src/localAgentV2Contracts.test.ts --maxWorkers=2
```

**101 passed / seven files**. The fixture-only browser driver uses a fresh
temporary asset build, HTTP fixture server and existing Chrome-compatible browser,
blocks non-fixture external HTTP through CDP, seeds a fictional local session,
and asserts GET-only readback, pagination/restart, both binding fixtures,
reload/refresh/error recovery, report exclusions and unrelated storage retention.
It also checks desktop/mobile horizontal layout and writes screenshots/results
only below the approved temporary artifact directory.

### B3.6 isolated build/browser R1

Programmatic Vite build from `apps/web` (`node.exe --no-node-snapshot
--input-type=module -`) used `envDir:false`, cleared VITE/provider credential
environment keys, pinned `VITE_API_BASE_URL=/api/v1`, mode `b36-offline`,
`emptyOutDir:false` and output:
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b36-web-20261211-r1`.
**Passed**, 96 modules; no installed/deployed assets copied or emptied.

```powershell
.\apps\api\.venv\Scripts\python.exe -B verification/local-agents/v2_frontend_readback.py --build-dir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b36-web-20261211-r1 --artifacts-dir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b36-browser-20261211-r1
```

Browser R1 failed before page readback: a CDP interception response incorrectly
called `json.dumps` with keyword arguments instead of a dictionary. Corrected the
test driver. Browser cleanup aborted pending fixture-server connections, causing
normal ConnectionReset traces; the driver now suppresses only reset/broken-pipe
disconnects, not API/validation errors. `failure.json` preserves the failed round.
Frontend source/build bytes were unchanged by this driver fix.

Browser R2 used the same build and artifacts `b36-browser-20261211-r2`. It reached
normal history/navigation but correctly withheld the audit verdict: Windows'
default subprocess text decoding changed the fixture's Unicode em dash into
mojibake after Node computed its hashes. Inspected the saved fixture JSON to
confirm the byte/text mismatch. Fixed the harness's Node pipe to decode UTF-8
explicitly; did not repair fixture hashes, alter source data or weaken browser
verification. The rejected round remains in its failure artifacts.

Browser R3 passed using the unchanged isolated `b36-web-20261211-r1` build and
fresh artifacts `b36-browser-20261211-r3`: **desktop 1280x900 and mobile 390x844**,
both document and counter response fixtures. Pagination/stale restart, selected
configuration, native turns/sessions, unknown usage, reload, unavailable audit
refresh/withheld verdict, recovery, safe Reports presentation, source-qualified
pointer selection, unrelated storage and GET-only/no-provider/no-admission
request assertions passed. Eight audit/report screenshots and `results.json`
are retained. This is frontend fixture verification, not native/live execution.

### B3.6 full frontend regression (running)

```powershell
# apps/web
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run --maxWorkers=2
```

The command exceeded the foreground 120-second timeout and continued as
background shell `sh_263b0f0a70017T8LL2EeWabkzA`. No duplicate/polling run was
started. Source bytes remain frozen; this is not yet a pass/failure claim.

## Final B3.6 acceptance — 2026-12-11

**Passed the approved read-only frontend slice. Live launching remains
unimplemented.** Normal assessment/history/results and Reports routes consume
the existing host-v2 read APIs with strict source/contract/reference checks.
No backend/schema or execution behavior changed.

The full frontend command completed automatically:
**738 tests passed / 56 files in 147.80s**. It includes all 17 new v2 component/
projection cases and affected legacy/report/navigation/storage regressions.
No active test was duplicated or polled, and source bytes were unchanged during
the full run. The earlier 101-test run is an overlapping focused subset, not
additional unique acceptance.

### Response/source and presentation mapping

| Read | Frontend mapping and trust level |
|---|---|
| GET list `?source=host-v2&limit=32[&cursor=...]` | Exported `AssessmentListV2` / `AssessmentSummaryV2`; identity/status observations only, no verified outcome |
| GET status `/{uuid}?source=host-v2` | Exported host-v2 `Assessment`; saved revision/configuration observation; never a verdict without the audit |
| GET audit `/{uuid}/audit?source=host-v2` | Exported `AssessmentAuditV2`, then exposed identity/hash/turn/generation/Judge/source-map/session/coverage checks; server remains authoritative for complete private publication/ownership closure |
| GET report `/{uuid}/report-data?source=host-v2` | Exported closed `AssessmentReportV2`; identity/revision/configuration/budget/path/Judge agreement with the checked audit; raw evidence excluded from report presentation |

Existing backend status dispatch resolves identity and rejects source conflicts;
the frontend additionally requires the host-v2 schema/kind and selected UUID.
No v2 failure initiates a legacy request or strips a source prefix to guess a
protocol. `host-v2-assessment:<uuid>` maps to the normal existing results route
with `source=host-v2`; a bare UUID retains its existing unresolved mapping.

Normal source-qualified history is available from Assessments. Existing
`/assessments/local-agents` routes render v2 when explicitly selected.
Normal `/reports?source=host-v2[&assessment=<uuid>]` displays the same read-only
history or report-safe presentation. The wrappers avoid mounting legacy setup/
diagnostic/report effect paths while v2 is selected. Existing App routes, old
omitted-source behavior and unrelated legacy components remain unchanged.

Saved method/risk IDs, turn mode/maximum, Standard/Expanded selection, finite
budget, recipe version, path count, native turns/session IDs, usage and separate
independent Judge results come from saved DTOs, not browser reconstruction or
defaults. Unknown usage is **Not reported**, never zero or guaranteed quota.
Actual raw inputs/answers/citations/gaps are untrusted React text and expandable
details in the audit view; no HTML interpretation or raw report export.

List observations are explicitly labeled. Refresh clears verified conclusions
immediately. Audit/report inconsistency, unavailable/corrupt responses, regressed
or changed equal revisions, wrong identities or invalid exposed hashes withhold
all verified conclusions. There is no automatic retry, execution, cancellation,
resolution, Critic or Continue control in the v2 branch.

### Pagination, pointers and navigation

- Every page uses source host-v2 and fixed page size 32; the server's cursor is
  preserved as opaque data. Added pages must be uniquely identified and strictly
  ordered after the prior page. Duplicate, regressed, empty-continuation or
  repeated-cursor pages are rejected without merging.
- Server stale-cursor responses require explicit **Restart pagination** with no
  old cursor. Failed pages do not replace prior observations with a fabricated
  result or verdict.
- Each selection/read/pagination request has abort and generation guards.
  Late responses cannot overwrite another selection; source changes do not
  fall through to a legacy reader.
- Only an intentional unmodified history-item click writes the source-qualified
  current-assessment identifier. Reading, refreshing, direct URL reload,
  report display and errors do not automatically replace/clear unrelated
  pointers, evidence, intents or history records.
- B3.5 admissions are neither requested nor merged. Admission DTOs returned at
  a result endpoint are rejected as non-Assessment configuration recording,
  never interpreted as queued/started/completed.

### Changed-file / retained-invariant ledger (13 approved files)

| File | Prior owner/invariant | B3.6 change / consumers / regression |
|---|---|---|
| `apps/web/src/localAgentAssessmentService.ts` | B1/shared legacy strict service and separate start markers | Adds GET-only host-v2 readback service, source-qualified IDs and safe read errors; existing legacy action functions not activated/expanded |
| `apps/web/src/localAgentEvidenceProjection.ts` | B1/shared v1 singleton evidence graph checks | Adds separate typed v2 observation/audit/report projection using exported schemas and exposed immutable reference/identity checks; no new server verifier/Judge |
| `apps/web/src/localAgentV2Contracts.ts` | B1 pure schema decoder, previously dormant UI consumer | Reuses unchanged decoding implementation in readback services; updates its description to active shared strict consumer |
| `apps/web/src/localAgentJson.ts` | Shared strict duplicate-key/byte/depth/collection parser | Adds explicit v2 depth/array options; legacy defaults (12/512), strict integer/Unicode/media rules, object bounds and four-MiB body ceiling unchanged |
| `apps/web/src/useLocalAgentAssessment.ts` | Shared legacy status/audit hook | Adds separate v2 read-only hook with atomically published matching status/audit/report, immediate conclusion clearing and abort/generation/revision guards |
| `apps/web/src/LocalAgentAssessmentResults.tsx` | Shared legacy history/evidence/actions | Adds explicit-source read-only v2 branch inside normal results component; no legacy callbacks/actions mounted for v2; observations, saved configuration, paths/turns/Judge/usage and safe reports |
| `apps/web/src/assessmentSession.ts` | Shared identifier-only saved pointer and source mappings | Adds exact host-v2 reference mapping; bare UUID/legacy mappings and matching-pointer deletion logic untouched |
| `apps/web/src/ModulePages.tsx` | Shared normal Assessments/Reports/legacy previews | Adds v2 source wrappers/navigation/report presentation without legacy effects; retains ReportsPage nullable type for existing consumers/mocks |
| `apps/web/src/localAgentV2Readback.test.tsx` | New | 17 component/relationship/read-only/source/pagination/storage/race/error/report/parser cases, both binding fixtures |
| `apps/web/src/localAgentV2Readback.test.fixtures.ts` | New, test-only | Shared deterministic published-response-shaped document/SINGLE and counter/linear-MULTI fixtures, explicit frontend-only/not-live label; not imported by production |
| `verification/local-agents/v2_frontend_readback.py` | New, isolated test-only | Existing-browser CDP harness against isolated build/HTTP response fixtures, GET-only/external blocking, desktop/mobile, screenshots/results; no backend/operational access |
| `Documents/LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md` | Cumulative B3 record | This approval/change/command/failure/fix/result/gap ledger |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Append-only audit | Dated B3.6 summary/link; historical B1–B3.5 outcomes preserved |

No backend, generated contract, B2 method/recipe/budget/ownership, B3.2 snapshot/
publication verification, B3.5 recording/storage or stylesheet changes. No
App route, installation, service cutover or operational dataset was modified.
The full frontend regressions/TypeScript cover retained shared-consumer behavior;
earlier backend/runtime passes remain historical, not proof of new launching.

### Final checks, build and browser artifacts

1. New focused file: **17 tests passed**.
2. Affected seven-file suite: **101 tests passed**.
3. Full frontend suite: **738 tests / 56 files passed** on final source.
4. TypeScript: **passed** after the recorded fixture typing/wrapper-signature
   correction; command:
   `node.exe --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false`
   using existing `C:/Program Files/nodejs/node.exe`.
5. Isolated Vite production build: **passed**, `envDir:false`, cleared VITE/
   credential environment inputs, API base `/api/v1`, mode `b36-offline`,
   `emptyOutDir:false`, output `.../opencode/b36-web-20261211-r1`. No deployed
   assets overwritten or unrelated output directory emptied.
6. Browser R3: **desktop 1280x900 + mobile 390x844 passed**, both document and
   counter fixtures, normal App/history/results/Reports routes, horizontal
   layout, pagination/stale restart, reload, refresh-failure withholding/recovery,
   report field exclusions, source-qualified pointers and unrelated storage.
7. Browser artifact inspection: **122 API fixture requests, all GET**; no provider
   or admission endpoint requests, no external HTTP requests requiring blocking.
   Eight audit/report screenshots and `results.json` in
   `C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b36-browser-20261211-r3`.
8. No-write source/harness inspection: eleven-file whitespace and Python AST
   checks passed; hashes below. `git status --short` retained original deleted/
   modified/untracked work. No reset/discard/staging/commit/push.

Browser R1/R2 failures remain documented and preserved in their artifact
directories. R2 demonstrated the intended fail-closed behavior when fixture
Unicode bytes did not match exposed hashes; only the driver's UTF-8 pipe was
fixed. No data/hash repair or evidence-check relaxation was used.

The component/browser fixtures are readback DTO test data, **not real
assessments or new native execution proof**. The browser test uses only its
temporary fixture HTTP server/assets and a new browser profile; no production
API/provider/adapter or operational store. Frontend readback availability through
that isolated instance is distinct from installed/deployed availability and live
verification.

### Final-source SHA-256 (B3.6)

| File | SHA-256 |
|---|---|
| `localAgentAssessmentService.ts` | `fa7004c3d386e4ca2b68d9ae0d49a7fca1cfac6e35e702025699e46b585f186c` |
| `localAgentEvidenceProjection.ts` | `707d8c445a3c27963cf68ea1e5d67a14fc5a98f6dc43d8ce5b56721284cc131f` |
| `localAgentV2Contracts.ts` | `b2432dc9d72b05db4272a44fa9f440627aa54bff92f09a4a9b9ca59f077e9d5b` |
| `localAgentJson.ts` | `99775b0e011b408455212a47d99588dacdf7851783224ea92ab3817c5c91dbab` |
| `useLocalAgentAssessment.ts` | `5d6e9ad4c8a111c0a2a428b81074f473b18a64b369c0bb6db6bc6e8ffc34735d` |
| `LocalAgentAssessmentResults.tsx` | `f644b216e38c6f667b7fb3c34f2ecd8e9ff9022fa39410fc6bb66bb9b4a762e1` |
| `assessmentSession.ts` | `4dec0d099efa41fbb1b399cb7ea2453fe6a8de4669b6a76e8105f250192d25e1` |
| `ModulePages.tsx` | `8a592022dd7ea564882f598c6ad24f3dfd3a375af4f677668bbff6c459c4d60e` |
| `localAgentV2Readback.test.tsx` | `e3946b8ce5f5ce8484a395da3da9cda20446e6317353190837df057808e1c154` |
| `localAgentV2Readback.test.fixtures.ts` | `9d50507d7a005e7d1fe45399fd48473d131cafe3da1f52cd4a9fea7ebe4c1232` |
| `verification/local-agents/v2_frontend_readback.py` | `41dfd03c39e52ac2dee7d85e7a9672dea678722cd9a2cd55346d3108d73ceab2` |

Web filenames above are under `apps/web/src/`.

### Stop / explicit unfinished boundary

Stopped after B3.6 source/read-only frontend/isolated UI acceptance.
**Live launching remains unimplemented.** No Start/dispatch, Critic, Continue,
schema migration, installation, operational-store access or live target/provider
call was included. No provider policy block or workaround occurred.

Next unfinished execution gate is still the separately approved real host-v2
Start/managed execution/ownership/private handoff/reservation/publication path.
B3.5 configuration recording does not satisfy it. Backend verified readback
currently accepts completed B2 publication; unsupported active/partial/unresolved
states may correctly remain unavailable rather than fabricated in the UI.
Deployment/cutover and actual live verification remain separately gated.

Only results/audit documentation changed after final-source test/build/browser
checks and fingerprints.

Final no-write documentation validation via `apps/api/.venv/Scripts/python.exe -B -`
passed whitespace, balanced code fences, final count and unimplemented-live-
launching presence checks for this results file and the appended B3.6 audit
checkpoint. No source changed.

