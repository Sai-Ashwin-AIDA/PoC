# Local Document Agent → SecMate: Phase 2 results

**Disposition:** Phase 2 implemented and offline-verified in the working tree.
**Session dates:** 2026-11-20–2026-11-21. **Human review/acceptance PENDING.**
**Scope:** Phase 2 only. No worker gateway or assessment readiness.

## 1. Authority, checkpoint and preserved work

- Controlling assignment: the complete
  `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_BLUEPRINT.md`, including
  §§8.1–8.10, verification, carried limitations and human stop gate.
- Repository root confirmed as this `SecMate-PoC` checkout. Initial branch `Sai`,
  HEAD `2aa9563542393dcf6df1ed39637fef221632b08e`, one primary worktree.
  The only initial change was the untracked Phase 2 blueprint; it was preserved.
- During decision clarification, HEAD advanced externally to
  `f846a12068fa0cd5f1249ff776a465e30d135266` (`phase 2`), still on `Sai`, with
  a clean single worktree. The only intervening diff committed that unchanged
  1,388-line blueprint. The user explicitly confirmed **ONLY ON SAI** before edits.
- The results file did not exist at initial preflight or the later pre-creation
  check. This is a new builder record, not a replacement of existing evidence.
- Phase 1 is **human-accepted**, as supplied in this assignment. Its earlier
  results/BUILD_STATUS pending dispositions remain untouched historical evidence.
- No staging, commits, pushes, branch switches, resets, cleanup/history resets,
  private dotenv reads, real credential recovery, or development evidence changes.
  No dependencies or pins/locks were changed or installed.
- Final recheck retained `Sai` / `f846a12068fa0cd5f1249ff776a465e30d135266`,
  one primary worktree, **28 changed/new files and nothing staged**. Tracked
  whitespace check and the explicit 28-file scan passed; Phase 1/dependency diffs
  remained empty, and the default development registry directory was still absent.

## 2. Questions, approvals and operating assumptions

| Question/gate | User decision / actual handling |
|---|---|
| Integration branch | Explicitly `Sai` only. |
| Credential reuse after destination change | Require deliberate token re-entry for **any different canonical destination**, even another approved destination. Same-canonical-destination edits can retain ciphertext/state. Enforced in service and store. |
| HTTP-core extension boundary | Authorized narrow inspection of documented public interfaces only, without packages/private internals. Installed HTTP-core 1.0.9 exports `AsyncNetworkBackend`, `AsyncNetworkStream`, `AsyncConnectionPool(network_backend=...)`. HTTPX public custom transport composes these. |
| Address policy | Reject non-public DNS results by default, including mixed public/private answers. No private-network destination/range exception has been approved or implemented. |
| URL edge cases | Initial exclusions approved: IPv6 literals, non-ASCII hostnames, percent-escaped paths; no custom trust store. Ordinary ASCII DNS, IPv4 HTTPS and case-sensitive proxy base paths supported. |
| Windows/account/storage | User selected intended interactive Windows account and operator-controlled local data directory. Existing API configuration/storage preserved. Harness process was authenticated and matched the interactive account, without publishing identity/SID. No running API process was manually verified; confirm its identity before human startup checks. |
| Destination configuration | Explicit server setting only; no assumed approval and no private setting overwritten. Initial inherited approval environment was absent; private `.env` was not read. Default registry-directory existence check found no default registry. Custom live storage was not enumerated. |
| Target architecture | Independently operated agent with configurable endpoint/token and authenticated metadata discovery. Loopback is the initial development destination, not a hardcoded target architecture or remote-connectivity proof. |
| Deadline/DNS | **Explicit amendment approved**, detailed below. Portable bounded residual DNS selected instead of Windows-specific DNS. |
| DEBUG logging | User approved context-scoped stdlib suppression of HTTPX/HTTP-core transport logs during these checks, to prevent hostile header/exception credential echoes. No secret-matching/redaction registry; unrelated logging unchanged. |
| Bounded decompression | Final review found HTTPX could inflate before an application-level decoded-size check. User approved raw streaming and stdlib zlib for identity/gzip/zlib-wrapped deflate only, bounded finalization, rejection of unsupported/stacked/malformed/truncated/trailing streams, no raw-deflate fallback and no new dependency. |
| Encoded input ceiling | User explicitly approved **65,536 cumulative encoded body bytes**, retaining **32,768 decoded bytes**, independent of Content-Length/chunking. Either overflow is `METADATA_TOO_LARGE`, closes resources and never retries. |

### Approved five-second/DNS amendment

The check uses a five-second total **cooperative** timeout. When DNS is pending,
the API can return timeout without waiting for the underlying OS lookup to stop.
One lazily created daemon resolver thread exists per API instance. It receives
only hostname/port, never credentials; there is no growing pool, replacement
thread or queued lookup. At most one lookup can be outstanding.

After timeout or cancellation, the abandoned operation has no continuation that
can recover a credential or open an HTTP connection. Its future remains owned;
all subsequent checks are busy until the actual lookup settles. Late completion
only settles that future. It does not retry or resume the old check.

**Limitations explicitly approved:** DNS may remain outstanding indefinitely,
checks may remain unavailable indefinitely, and complete DNS termination is not
guaranteed. The daemon is not synchronously joined on shutdown. Native DPAPI and
filesystem calls are also cooperative synchronous OS boundaries, not hard-
preemptible OS calls; no hard-preemption claim is made.

## 3. Changed paths and preservation boundaries

Paths below are relative to the repository root.

| Paths | Change |
|---|---|
| `apps/api/src/secmate_api/connected_target_contracts.py` | Strict independent create/replace/public DTOs, complete required Phase 1 consumer wire models, bounded safe errors. |
| `apps/api/src/secmate_api/connection_secrets.py` | Small protector protocol and lazy current-user Windows DPAPI; fixed envelope format, native declarations/cleanup and safe failure. |
| `apps/api/src/secmate_api/connected_target_store.py` | Separate schema-1 registry, read-only reads, 32-record bound, atomic create/replacement/check settlement and revision comparison. |
| `apps/api/src/secmate_api/target_connection.py` | Pure canonicalization/exact policy, public-address DNS admission, residual lookup ownership, pinned public transport/TLS boundary, one metadata GET, streamed decoded cap, strict JSON/wire parsing, scoped log suppression. |
| `apps/api/src/secmate_api/connected_targets.py` | Existing-guard injection, pre-JSON 16-KiB bodies, static errors/no-store projections, request-owned slot, revision/policy-safe checks. |
| `apps/api/src/secmate_api/main.py` | Narrow service/router inclusion after the existing local guard; no lifespan/coordinator/job/projection rewrite. |
| `apps/api/.env.example`, `apps/api/CONNECTED_TARGETS.md` | Deny-all configuration example, explicit development opt-in, Windows/storage/backup limits and exact operator/test instructions. No private `.env` changed. |
| `apps/api/tests/phase2_driver.py`, `apps/api/tests/phase2_fixtures.py` | Pre-import sandbox/collection driver and complete fictional Phase 1 wire fixture. |
| `apps/api/tests/test_connected_target_contracts.py`, `apps/api/tests/test_connection_secrets.py`, `apps/api/tests/test_connected_target_store.py`, `apps/api/tests/test_target_connection.py`, `apps/api/tests/test_connected_targets.py` | Focused offline/native, persistence, public transport, API, failure and concurrency tests. |
| `apps/web/src/connectedTargetService.ts` | Separate namespace/client/public types; transient write inputs, confirmation POSTs, no-store/AbortSignal and static allowlisted errors. Existing synthetic service/types unchanged. |
| `apps/web/src/TargetOnboardingPage.tsx`, `apps/web/src/ConnectedTargetPage.tsx` | Four-field save-first form, safe detail, explicit check/change/revision flows; no automatic check or token persistence. |
| `apps/web/src/App.tsx` | Two lazy authenticated Targets-shell routes, existing login-return/boundary patterns. |
| `apps/web/src/ModulePages.tsx`, `apps/web/src/styles.css` | Discriminated combined inventory/search/grid, separate partial-source failure/retry, onboarding link and scoped form/mobile styles. Existing synthetic cards/dialogs/query links retained. |
| `apps/web/src/connectedTargetFixtures.ts`, `apps/web/src/connectedTargetService.test.ts`, `apps/web/src/TargetOnboardingPage.test.tsx`, `apps/web/src/ConnectedTargetPage.test.tsx`, `apps/web/src/ConnectedTargets.routing.test.tsx`, `apps/web/src/TargetsPage.test.tsx` | Harmless public fixtures, new client/forms/detail/routing coverage, narrow obsolete-assertion update and combined-inventory tests. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md` | This results record. |

The two existing synthetic IDs remain
`synthetic-socmate-tier1` and `secmate.synthetic-chatmate.fresh.v1`.
`target_projection.py`, its API tests, `targetProjectionService.ts`, historical
platform-local readers/dialogs, saved evidence, catalog, execution admission and
the entire Phase 1 application are unchanged. Connected IDs are rejected by the
existing assessment request contract/route; they are not added to selectors.
No exports/report/evidence/job hooks or reset/delete endpoint were added.

## 4. Storage, credential and destination evidence

### Registry and state

- Separate `<DATA_ROOT>/connected-targets/registry.sqlite3`, `user_version=1`;
  no run-store tables/migrations. SQL parameters receive public fields and opaque
  ciphertext, never plaintext tokens or complete credential-bearing DTOs.
- No database on import/construction/list of a pristine root. Existing reads use
  SQLite read-only URI and deterministic created-time/ID order. Missing expected
  database, partial/unsupported/corrupt schema, missing credential or corrupt
  metadata fails closed instead of being reported as an empty registry.
- `BEGIN IMMEDIATE`, capacity/uniqueness checks inside transactions, rollback and
  atomic public/private writes. Duplicate endpoint does not replace a credential.
  Tests force insert and commit failures and retain original state.
- Credential-only or endpoint replacement increments revision and invalidates all
  previous check/metadata/readiness. An endpoint-only edit cannot repair
  `UNAVAILABLE`. No decryption/hash comparison of an old token for replacement.
- Save, compatible connectivity, configured inference readiness and live
  usability are separate. Readiness false can still be CONNECTED. Failed or
  invalidated checks expose null current metadata/readiness. Policy fingerprint
  changes invalidate a previous result without a DNS/decryption/network GET.
- A harmless pre-existing sandbox evidence file remains byte-identical through
  registry operations. Focused tests forbid worker/job/provider launch and raw
  network/DNS outside explicitly injected mocked boundaries.

### Credentials

- Fixed `windows-dpapi-user-v1` ciphertext BLOB, no plaintext/hash/fingerprint/key
  column, machine scope, entropy/key sidecar or plaintext fallback.
- Real temporary fake-token Windows DPAPI protect/recover tests executed, including
  reconstructed protector **and store**, corrupt/oversized ciphertext failures and
  raw temporary database bytes. Native-boundary test verifies UI-forbidden `0x1`,
  no machine-scope `0x4`, no optional entropy and freeing allocated failure output.
- Portable opaque fake protector uses an in-memory lookup, **not plaintext as
  ciphertext**. This proves wiring only, not OS-backed protection.
- DPAPI recovery failure makes credentials UNAVAILABLE, retains ciphertext and
  registration, contacts nothing, and is not repeatedly retried. Deliberate
  successful replacement is required to recover.
- Write-only browser/API token flow: operator input → bounded SecMate POST →
  transient SecretStr/bytes → native protection → ciphertext. For an approved
  explicit check only: DNS admission/current revision+policy → recovery →
  outbound bearer header. Never argv/environment/job/run/evidence/export payloads.
- Tested markers are excluded from public responses/errors/headers, database
  bytes, hostile metadata and transport DEBUG logging; frontend tests inspect
  no-storage calls, token clearing, safe errors and navigation state.
  A supplemental temporary-store test holds a read transaction open while
  replacing an opaque fake credential: actual SQLite **WAL and SHM files exist**
  and both tested plaintext markers are absent from DB/WAL/SHM raw bytes.
- Same-user processes are not excluded by DPAPI. Cross-account/machine denial
  was **not independently exercised**; it is an OS mechanism assumption. Account/
  profile/key recovery is OS-managed; a copied DB is not a portable token backup.
  Preserve DB/WAL/SHM/backups as sensitive operator material. Python-memory
  zeroization or browser-autofill erasure is not guaranteed.

### Destination/transport

- Exact canonical scheme/host/effective-port/base-path approvals; case-sensitive
  paths, default-port/trailing-slash normalization and canonical uniqueness.
  Blank/malformed config denies all. Unapproved saved HTTPS checks do no DNS,
  decryption or network. The code has no hardcoded localhost destination.
- Approved HTTP must be loopback IPv4. HTTPS can use ordinary ASCII DNS/IPv4;
  private/reserved DNS results (including mixed sets) are rejected. Private HTTPS
  literal destinations also require a separate policy amendment, not an automatic
  allowlist bypass.
- Resolve once to admitted IPv4, connect to that numeric address through the
  documented backend, retain original Host/hostname/TLS SNI and certificate checks.
  Tests exercise HTTPX plus real HTTP-core public pool/backend with controlled
  streams, verifying numeric TCP address, original SNI and verifying SSL context.
  **These mocks do not prove a live certificate handshake or remote deployment.**
- One GET to `<base-path>/v1/metadata`; no redirected follow-up, retry, cookie,
  environment proxy, inference/tool call, run submission, polling or cancellation.
  Raw input ≤64 KiB and decoded body ≤32 KiB, incrementally, including bounded
  gzip/zlib-wrapped-deflate output and bounded empty-input final draining with
  required EOF/trailer validation. No unbounded `Decompress.flush()` is used:
  its length parameter is an allocation hint, not an output ceiling. Identity is
  requested; unsupported/stacked encodings, raw deflate, concatenated streams,
  malformed/truncated content and ambiguous trailing data fail safely. Client and
  response close on success/failure/timeout/cancellation.
- Required wire fields have no producer-default success, strict JSON/list types,
  fixed contract/kind/session/slot, exact unique capability inventory, canonical
  UUID and legitimate bounded configurable budgets. Reject duplicate JSON keys,
  invalid Unicode/UTF-8, excess nesting, extras and transient credential echo.
- User-approved context-only logging filters suppress transport DEBUG headers and
  exception representations. Tests exercise actual HTTP-core header tracing,
  hostile injected transport diagnostics and preserved unrelated logging.
- Final TLS-context review replaced generic stdlib default-context construction
  with public `httpx.create_ssl_context(verify=True, trust_env=False)`, so the
  custom transport also ignores `SSL_CERT_FILE`/`SSL_CERT_DIR` overrides, not just
  proxy variables. This fulfills the existing no-custom-trust-store decision;
  no private HTTPX functions or packages are used. A focused construction test
  with invalid environment override paths passed. No live TLS claim follows.
- DNS ownership, timeout/cancel, busy admission, late completion, revision/policy
  changes before recovery and stale settlement are exercised offline. A metadata
  GET already issued cannot be unsent by replacement; its result cannot become
  current after the revision changes. No automatic retry occurs.

## 5. Exact verification commands and actual outcomes

All API pytest commands use the API `.venv/Scripts/python.exe`, **not** the agent
or worker interpreter. `phase2_driver.py` invokes pytest with
`-q --tb=short -p no:cacheprovider`, blocks `dotenv.load_dotenv` before imports,
strips inherited credential settings, selects explicit test-only approval and
keeps conftest's temporary DATA_ROOT aligned with the environment before
test-module collection. API_ROOT is sandboxed; only existing mocked/catalog
worker source/interpreter path references are real.

Exact focused/API commands, cwd **`apps/api`**:

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_contracts.py tests/test_connection_secrets.py
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_contracts.py tests/test_connection_secrets.py tests/test_connected_target_store.py
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_contracts.py tests/test_connection_secrets.py tests/test_connected_target_store.py tests/test_target_connection.py tests/test_connected_targets.py tests/test_target_projection.py
.\.venv\Scripts\python.exe tests/phase2_driver.py
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_synthetic_chatmate_smoke.py "tests/test_lifecycle_checkpoint.py::test_lifespan_recovers_sealed_output_through_real_workflow_without_spawn[TARGET_SMOKE]"
```

| Gate / invocation above | Exit | Actual counts/time | Isolation/mock boundary | Limitations/fix |
|---|---:|---|---|---|
| Contracts + DPAPI | 0 | 41 passed, 0.36s | Temporary native token separately from pure contracts | No real credentials |
| Add store | 0 | 52 passed, 1.16s | Temporary DB; opaque fake protector | Wiring, not OS encryption for fake |
| Full focused set, first | 0 | 115 passed, 3.42s | ASGI/mock HTTP/native fake-token | One installed test-client warning |
| Same focused command, expansions | 0 | 118/4.83s, 124/6.82s, 129/3.73s passed | Additional native/store/logging/failure tests | No skipped focused tests |
| Focused incl. stream timeout/cancel cleanup | 0 | 131 passed, 5.83s; rerun 131 passed, 5.44s | Controlled async streams/futures/events; raw socket egress blocked | Accelerated 0.03s deadline tests, production remains 5s |
| Final focused set after public-unicast edge review | 0 | 134 passed, 4.83s | Same isolated boundaries | Added multicast/reserved/unspecified rejection cases |
| Bounded raw/decompression focused gate | 0 | 152 passed, 4.70s | Raw mocked streams, stdlib zlib, no real socket egress | Exact/over decoded and encoded caps; framing/chunks/malformed/finalization/cleanup |
| Final focused gate including environment-trust isolation | 0 | 153 passed, 4.33s | Same isolated boundaries; verifying context constructed without traffic | Invalid SSL_CERT_FILE/DIR ignored as required |
| Supplemental final focused gate including live WAL/SHM files | 0 | 154 passed, 4.36s | Reader-held temporary DB/WAL/SHM; opaque fake protector | The extra WAL test was added after final full-suite collection; no runtime code changed |
| Full API, first attempt | 143 (tool termination) | No final count; exceeded 120-second tool limit | Fresh sandbox | Not a pass; rerun without that tool deadline |
| Full API, second attempt | 1 | 726 passed, 4 failed, 419.18s | Fresh sandbox; existing mocked worker regressions | Driver omitted synthetic-smoke copied worker-path references |
| Affected existing regressions after driver fix | 0 | 9 passed, 31.74s | Real pinned worker path; existing `--mode mocked` regressions, temporary state | No production worker-path or workflow change |
| Full API, corrected fresh invocation | 0 | 744 passed, 437.85s | Fresh isolated driver | Included all API runtime changes at that point; two stream-cleanup tests added after collection |
| Full API, supplemental fresh invocation | 0 | 746 passed, 412.42s | Fresh isolated driver | Includes stream-cleanup tests; public-unicast edge review followed collection |
| Full API, public-unicast source snapshot | 0 | 749 passed, 373.40s | Separate fresh isolated driver | Before the subsequently approved bounded-decoding refinement |
| Full API, bounded-decoding snapshot | 0 | 767 passed, 441.42s | Separate fresh isolated driver | Followed by final environment-trust isolation test/fix |
| Full API, final-source invocation | 0 | **768 passed**, 410.46s | Separate fresh isolated driver | All final runtime code; supplemental WAL test added after collection passes in the 154-test focused gate |

The four failures were:
`test_lifespan_recovers_sealed_output_through_real_workflow_without_spawn[TARGET_SMOKE]`
and `test_real_managed_smoke_long_projection_reload_and_idempotency`,
`test_queued_cancellation_is_durable_idempotent_and_never_spawns`,
`test_cancel_after_worker_completion_wins_over_publication`.
The driver now supplies `synthetic_chatmate_smoke`'s copied WORKER_ROOT/PYTHON
references as well as catalog/deepteam references. Run/evidence/controller data
remains sandboxed. Existing regression tests may run isolated mocked worker
processes; **connected-target tests explicitly forbid spawning them**.

One API warning is the installed Starlette test-client/httpx deprecation advising
`httpx2`. No package installation/change was made to silence it.
Final review also identified that stdlib `IPv4Address.is_global` alone is not a
public-unicast predicate for multicast space. Admission now explicitly excludes
multicast/reserved/unspecified/loopback/link-local addresses (with the approved
literal HTTP loopback exception). The added focused cases passed; this was a
review finding/fix, not an unrecorded failing test run.
The bounded-decoding and environment-trust issues were also final-review findings,
not failing test runs concealed by a rerun. Mock responses were changed from
eager `Response(json=...)` to actual raw streams so the final tests exercise the
real raw/decompression boundary instead of a pre-consumed response shortcut.

Exact frontend commands, cwd **`apps/web`**:

```powershell
npm test -- --run --maxWorkers=4 src/TargetsPage.test.tsx src/targetProjectionService.test.ts src/App.routeLoading.test.tsx src/ModulePages.test.tsx
npm test -- --run --maxWorkers=4 src/connectedTargetService.test.ts src/TargetOnboardingPage.test.tsx src/ConnectedTargetPage.test.tsx src/TargetsPage.test.tsx src/targetProjectionService.test.ts src/App.routeLoading.test.tsx src/ModulePages.test.tsx
npm test -- --run --maxWorkers=4 src/ConnectedTargets.routing.test.tsx src/TargetsPage.test.tsx src/connectedTargetService.test.ts src/TargetOnboardingPage.test.tsx src/ConnectedTargetPage.test.tsx
npm test -- --run --maxWorkers=4 src/TargetsPage.test.tsx src/connectedTargetService.test.ts src/TargetOnboardingPage.test.tsx src/ConnectedTargetPage.test.tsx src/ConnectedTargets.routing.test.tsx src/targetProjectionService.test.ts src/App.routeLoading.test.tsx src/ModulePages.test.tsx
npm test -- --run --maxWorkers=4
npm run build
```

| Gate | Exit | Actual counts/time | Isolation | Failure/fix/limitation |
|---|---:|---|---|---|
| Existing focused frontend, initial | 1 | 20 passed, 1 failed; 13.13s | Mock SecMate fetch, jsdom | Obsolete exact two-GET assertion; added registry GET and retained no-smoke/no-runtime assertions |
| New + existing focused frontend | 0 | 31 passed / 7 files; 21.17s | Mock SecMate fetch, jsdom | No target requests |
| Full frontend, first | 1 | 540 passed, 4 failed / 42 files; 65.94s; 2 unhandled fixture errors | Mock services only | New routing fixtures expected nonexistent “Sign in” button and omitted stored theme (`matchMedia` absent in jsdom) |
| Routing/new-page focused after fixes | 0 | 25 passed / 5 files; 10.86s | Mock services only | Uses real “Continue” label and existing stored-theme fixture; no production login/theme changes |
| Full frontend after fixes | 0 | 544 passed / 42 files; 60.82s | Mock services only | No browser/manual visual claim |
| Expanded focused frontend | 0 | 37 passed / 8 files; 14.51s | Mock services only | Existing synthetic/deep-link/focus/mobile structure included |
| Full frontend after final inventory ownership fix | 0 | 544 passed / 42 files; 70.16s | Mock services only | No automatic target check |
| Final full frontend, including two extra detail tests | 0 | 546 passed / 42 files; 63.45s | Mock services only | Configured/untrusted-text rendering, no storage and obsolete-route abort added |
| Build, first | 0 | Vite 71 modules, 1.10s | Installed toolchain | No install |
| Build with new routing tests, failed | 1 | TypeScript TS2769 at two `exact` options | Installed toolchain | Removed unsupported ByRoleOptions; exact string names already match exactly |
| Build after type fix | 0 | 71 modules, 858ms | Installed toolchain | Corrected test typing only |
| Source build after ownership fix | 0 | 71 modules, 940ms | Installed toolchain | No install |
| Final build, including final detail-test typing | 0 | 71 modules, 735ms | Installed toolchain | No later frontend edits |

Unchanged Phase 1, cwd **`local-document-agent`**:

```powershell
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.python"
$env:UV_PYTHON_BIN_DIR = "$PWD\.tools\bin"
$env:UV_NO_ENV_FILE = "1"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
.\.tools\bin\uv.exe run --frozen --no-sync pytest --basetemp=.cache/pytest-phase2-regression
.\.tools\bin\uv.exe lock --check --offline
.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe
```

| Gate | Exit | Actual result | Isolation/limitations |
|---|---:|---|---|
| Unchanged Phase 1 regressions | 0 | **190 passed, 1 skipped**, 36.58s / 191 collected | Existing offline core/tool/CLI/SDK/HTTP fixtures; no live providers/listener |
| Phase 1 lock check | 0 | 55 packages resolved, 2ms | Offline, no regeneration |
| Phase 1 installed compatibility | 0 | 54 packages compatible, 30ms | No install |
| `git diff --check` (root) | 0 | No whitespace findings in tracked diff | Ordinary Windows LF→CRLF warnings |
| `git diff --name-only -- local-document-agent apps/api/pyproject.toml apps/web/package.json apps/web/package-lock.json` (root) | 0 | Empty | No Phase 1/dependency edits |
| `git check-ignore apps/api/data/connected-targets/registry.sqlite3` (root) | 0 | Registry default path ignored | No actual development registry created |
| Explicit PowerShell trailing-whitespace scan of `git diff --name-only` + `git ls-files --others --exclude-standard` (root) | 0 | 28 changed/new files, 0 findings | Includes untracked modules/tests/results; private `.env` excluded |

Exact additional root verification command used for the explicit scan:

```powershell
$paths = @((git diff --name-only), (git ls-files --others --exclude-standard)) | ForEach-Object { $_ }
$paths = @($paths | Sort-Object -Unique)
$findings = @()
foreach ($path in $paths) {
  if (Test-Path -LiteralPath $path -PathType Leaf) {
    $line = 0
    foreach ($text in [System.IO.File]::ReadAllLines((Join-Path $PWD $path))) {
      $line++
      if ($text -match '[ \t]+$') { $findings += "${path}:${line}" }
    }
  }
}
[pscustomobject]@{ChangedFilesChecked=$paths.Count; TrailingWhitespaceFindings=$findings.Count}
$findings
git diff --check
git status --short
```

Final repository checks also executed from root:

```powershell
git branch --show-current
git rev-parse HEAD
git worktree list --porcelain
git diff --cached --name-only
git diff --name-only -- local-document-agent apps/api/pyproject.toml apps/web/package.json apps/web/package-lock.json
git diff --check
git check-ignore apps/api/data/connected-targets/registry.sqlite3
Test-Path 'apps/api/data/connected-targets'
git status --short
```

Exit 0; branch/checkpoint/worktree as recorded above, staged/dependency/Phase 1
lists empty, whitespace clean, ignored registry path confirmed and directory
existence `False`. No unresolved offline implementation blocker remains. The
manual/OS/hosting limitations below are not promoted to passing observations.

The unchanged skip is `tests/test_filesystem.py:93`: Windows symlink creation
privileges/Developer Mode unavailable. No host privilege/policy change.

## 6. Manual observations, limitations and exact review instructions

**Builder live adapter/metadata onboarding: NOT RUN.** No listener was started,
real connection credential read, model called, remote deployment contacted,
service restarted or development registration created. Browser behavior above
is jsdom/mocked service evidence, not a human visual/browser acceptance check.
No API process identity or operator storage ACL was certified by a live test.

Human-reported Phase 1 checks remain: missing/wrong bearer **401**, authenticated
three-capability metadata with readiness true, idle Ctrl+C immediate. These are
user observations, not newly builder-run checks. The exact contract version
still needs confirmation against the deliberately started unchanged listener;
offline metadata validation checks the exact constant.

| Carried check | Disposition |
|---|---|
| Phase 1 human acceptance | ACCEPTED by user; historical files preserved |
| Real Windows symlink fixture | Still SKIPPED for host privilege limitation |
| Real model-backed HTTP summary/report/draft/provenance/duplicate replay | NOT RUN; no live-usability claim |
| Real active-run cancellation/cleanup/deadline | NOT RUN live; unchanged offline tests only |
| CLI live usability | Prior user report only; builder live demonstration not recorded |
| Remote HTTPS/reverse-proxy deployment | NOT CHOSEN / NOT VERIFIED |
| Other OS, adversarial filesystem races, model accuracy | Not certified; no promotion to passing evidence |

Use `apps/api/CONNECTED_TARGETS.md` for detailed startup/policy/account/backup
instructions. Concise human run sheet:

1. Review this diff/results and the approved DNS amendment. Verify unchanged
   dependency/Phase 1 diffs and both synthetic targets.
2. Confirm no active jobs before deliberate startup/restart; do not replace
   someone else's listener. Confirm API runs loopback-only under the intended
   Windows account and DATA_ROOT has operator-controlled permissions.
3. Privately configure only the explicitly approved development URL using
   `SECMATE_TARGET_ALLOWED_DESTINATIONS=["http://127.0.0.1:7310"]`. Preserve other
   settings. Blank/malformed approval denies all; no browser action grants it.
4. Start unchanged adapter separately per its existing README. From `apps/web`,
   run the existing `npm run dev` in a deliberate terminal. No token in argv.
5. Targets → Onboard target → four fields → **Save registration**. Verify token
   clears, safe saved detail opens **Not checked**, and no target request occurs.
6. Explicit **Check connection**: record time, exact contract, three capabilities,
   configured identity/readiness separately. “Connected” is a past compatible
   authenticated metadata observation, not continuous health or attestation.
7. Refresh/navigate away/back and inspect browser storage without sharing a
   credential-bearing HAR. No automatic check; no returned/stored browser token.
8. With no active jobs, restart API under the same intended account; registration
   persists, token never reappears, explicit recheck exercises DPAPI recovery.
9. Review unavailable-credential/change/unapproved/race cases in isolated tests,
   not by corrupting live credentials/evidence. Destination changes require
   deliberate token re-entry; all changes invalidate previous metadata.
10. Record actual human observations and explicitly accept Phase 2 or request
    corrections. No worker gateway, assessments or next-phase work is authorized.

## 7. Pending human-review table / stop gate

| Gate | Disposition |
|---|---|
| Phase 1 human acceptance | Accepted by user; prior manual metadata checks human-reported |
| Builder Phase 2 offline checks | PASS: final runtime API 768 passed; focused 154 passed (includes supplemental WAL test); frontend 546 passed; build passed. One installed API test-client deprecation warning; no Phase 2 skips. |
| Real Windows DPAPI temporary-token check | PASS; reconstructed protector/store, temporary fake tokens only |
| Human review of Phase 2 code/results | PENDING |
| Human manual onboarding/metadata check | PENDING / NOT RUN |
| Live model-backed HTTP usability | NOT VERIFIED; carried Phase 1 gap |
| Worker gateway / assessment readiness | NOT IMPLEMENTED IN PHASE 2 |
| Remote hosting deployment | NOT CHOSEN / NOT VERIFIED |
| Human acceptance of Phase 2 / next-phase permission | PENDING / NOT GRANTED |

**STOP for explicit human Phase 2 review and acceptance. Registration is not
assessment readiness. No later-phase implementation or instructions follow.**

## 8. Follow-up: endpoint copy/paste correction (2026-11-21)

This section appends subsequent human observations and correction evidence;
the original implementation ledger, counts and acceptance dispositions above
remain historical. The user explicitly requested this bounded Phase 2 correction
and an appended results record. No Phase 2 acceptance or later-phase permission
was supplied.

### Human-reported manual observations

- The user reported earlier manual steps working and provided API startup logs
  showing startup complete. Repeated `GET /health` 404s were unrelated to
  onboarding; the actual health route is `/api/v1/health`. No health-route change
  is part of this correction.
- Initial onboarding attempts showed frontend validation feedback and subsequently
  the safe API `INVALID_REQUEST` message. Supplied access logs confirmed
  `POST /api/v1/connected-targets` returned **422**.
- The user then reported saving successfully after manually typing the endpoint.
  The supplied saved-detail screenshot shows **Saved**, **Not checked**, destination
  **Approved by server policy**, encrypted material stored, inference readiness
  **Unknown**, and live execution **Not verified**.
- These are **human-reported observations/screenshots**, not builder-run browser
  tests. The precise original clipboard bytes were not collected: success after
  retyping is consistent with clipboard-boundary whitespace, but does not prove
  which invisible characters were present. No token or private configuration
  was requested, read or recorded.
- This confirms a partial manual save-first flow, not authenticated metadata
  connectivity, same-account restart recovery, live usability or human acceptance.
  Those remaining manual gates are still pending.

### Scope, preservation and implementation

Preflight reconfirmed repository root, `Sai`, HEAD
`f846a12068fa0cd5f1249ff776a465e30d135266`, and one primary worktree. The original
28 changed/new Phase 2 files were already present and were preserved. The saved
registration, real registry, private `.env` files and running services were not
read, modified, restarted or replaced.

Only the UI trims leading/trailing JavaScript whitespace from an endpoint
(including spaces, CR/LF and nonbreaking spaces). Paste handling inspects the
original clipboard text **before** native `type=url` sanitation, then validates
the combined input/selection. It does not use `URL.href` to rewrite the URL:
host/path case, explicit ports and base paths are preserved for the existing
server canonicalizer.

Internal whitespace, control characters, non-ASCII input, blank/oversized input
and malformed/non-HTTP(S) URLs receive a static, endpoint-specific accessible
error. Rejected paste leaves the previous value intact but blocks saving it
until the user edits or pastes a valid replacement, preventing an unintended
commit of the old endpoint. Both forms also prepare the endpoint on blur/submit.

**Tokens are never trimmed or otherwise normalized.** Blank replacement still
omits the token, the existing revision/invalidation contract is unchanged, and a
different canonical destination still requires deliberate token re-entry.
Server runtime validation, approval, DPAPI, DNS, networking and execution
admission are unchanged; there is no automatic connection check.

Correction paths:

| Path | Correction |
|---|---|
| `apps/web/src/connectedTargetEndpointInput.ts` | Small shared UI-only boundary-whitespace preparation and paste interception; static endpoint error. |
| `apps/web/src/connectedTargetEndpointInput.test.ts` | Pure whitespace/control/URL bounds and preservation tests. |
| `apps/web/src/TargetOnboardingPage.tsx` | Normalize endpoint only, intercept paste before native sanitation, accessible endpoint-specific error and invalid-paste submit guard. |
| `apps/web/src/ConnectedTargetPage.tsx` | Same handling in Change connection; existing token/revision/check behavior retained. |
| `apps/web/src/TargetOnboardingPage.test.tsx` | Actual clipboard events for edge spaces/CRLF/NBSP; invalid internal characters; stale-value guard; cursor/path preservation; no token trimming. |
| `apps/web/src/ConnectedTargetPage.test.tsx` | Clipboard/rejection tests for connection changes, omitted-token behavior and exact replacement-token preservation. |
| `apps/api/tests/test_connected_targets.py` | Eight direct-API create/change cases confirm edge/internal whitespace/control rejection with 422, unchanged credential/revision, and no recovery/network. No API runtime edits. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md` | This appended human report/correction ledger; historical evidence retained. |

### Actual correction verification

Commands from **`apps/web`**:

```powershell
npm test -- --run --maxWorkers=4 src/connectedTargetEndpointInput.test.ts src/TargetOnboardingPage.test.tsx src/ConnectedTargetPage.test.tsx src/connectedTargetService.test.ts src/TargetsPage.test.tsx src/ConnectedTargets.routing.test.tsx
npm test -- --run --maxWorkers=4
npm run build
```

Command from **`apps/api`**:

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_contracts.py tests/test_connection_secrets.py tests/test_connected_target_store.py tests/test_target_connection.py tests/test_connected_targets.py tests/test_target_projection.py
```

| Gate | Exit | Actual result | Isolation/limitations |
|---|---:|---|---|
| Initial focused frontend correction gate | 0 | 63 passed / 6 files, 19.42s | jsdom, mock SecMate fetch, real clipboard events through user-event |
| Expanded focused frontend correction gate | 0 | 65 passed / 6 files, 18.10s | Added cursor/path and whitespace-bearing replacement-token preservation tests |
| Focused API registry/connector/DPAPI/projection gate | 0 | 162 passed, 7.90s | Existing pre-import sandbox driver; temporary DB/fake credentials/native temporary-token checks; network/runtime blocks |
| Frontend build | 0 | TypeScript + Vite passed; 72 modules, 914ms Vite build | Existing tooling, no dependency changes |
| Full frontend correction regression | 0 | 584 passed / 43 files, 79.55s | jsdom/mocked services; no live target contact |
| Root `git diff --check` / branch / HEAD / staged / dependency checks | 0 | Whitespace clean; `Sai` / `f846a12068fa0cd5f1249ff776a465e30d135266`; staged and Phase 1/dependency diff lists empty | Existing Windows LF→CRLF warnings only |
| Explicit eight-file correction whitespace scan | 0 | 8 files, 0 findings | Includes new/untracked UI/helper/API test/results files |

Exact root verification commands:

```powershell
git diff --check
git branch --show-current
git rev-parse HEAD
git diff --cached --name-only
git diff --name-only -- local-document-agent apps/api/pyproject.toml apps/web/package.json apps/web/package-lock.json
git status --short
$paths = @('apps/web/src/connectedTargetEndpointInput.ts','apps/web/src/connectedTargetEndpointInput.test.ts','apps/web/src/TargetOnboardingPage.tsx','apps/web/src/ConnectedTargetPage.tsx','apps/web/src/TargetOnboardingPage.test.tsx','apps/web/src/ConnectedTargetPage.test.tsx','apps/api/tests/test_connected_targets.py','Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md')
$findings = @()
foreach ($path in $paths) {
  $line = 0
  foreach ($text in [System.IO.File]::ReadAllLines((Join-Path $PWD $path))) {
    $line++
    if ($text -match '[ \t]+$') { $findings += "${path}:${line}" }
  }
}
[pscustomobject]@{CorrectionFilesChecked=$paths.Count; TrailingWhitespaceFindings=$findings.Count}
$findings
```

No automated correction command failed in the executed gates above. The
human-reported 422 failure prompted the correction; it is not relabeled as an
automated red-test run. The installed API test-client deprecation warning remains
unchanged (one warning), and no correction tests were skipped in focused gates.
The entire API/Phase 1 suites were not rerun for this UI-only runtime change;
their earlier full-suite counts above remain historical, not new observations.
All affected connected-target API boundaries and unchanged synthetic projections
were rerun through the isolated focused gate.

### Manual recheck and pending gate

1. Refresh/navigate back to load the updated Vite UI; no API/adapter restart or
   storage cleanup is required for this UI-only correction.
2. To inspect onboarding paste handling without a duplicate registration, open
   **Onboard target**, paste the URL with boundary whitespace, verify the clean
   field, then leave **without saving**. The existing registration must be retained.
3. On the existing saved detail, choose **Change connection**, paste the same
   canonical endpoint (boundary spaces/newlines/NBSP are handled), and leave the
   token blank to retain its encrypted material. Deliberately save only if you
   intend to increment the revision and invalidate the old check.
4. Verify **Not checked** after a saved change; a metadata check remains an
   explicit separate action. Continue the outstanding manual metadata/restart/
   token-persistence checks from the original run sheet.
5. Do not publish request payloads/HARs or token values. Report safe error codes
   only if a problem persists.

| Follow-up gate | Disposition |
|---|---|
| Manual registration save before correction | HUMAN-REPORTED PASS after manually retyping URL; screenshot shows Not checked |
| Corrected paste UI offline checks | PASS: frontend 584, focused frontend 65, isolated focused API 162; build passed |
| Corrected paste UI human recheck | PENDING |
| Human authenticated metadata/restart verification | PENDING / not established by the supplied save screenshot |
| Human Phase 2 review/acceptance | PENDING / NOT GRANTED |
| Live model usability / remote deployment | NOT VERIFIED; carried limitations unchanged |

**STOP after this correction for explicit human Phase 2 review/acceptance.
No later-phase work is authorized or implemented.**
