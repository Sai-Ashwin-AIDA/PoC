# Builder instructions: SecMate installation and codebase handover

### HTTP v3 bounded conversation runtime foundation — December 13, 2026

This continuation started from the verified Critic-guided 2/3/4-path HTTP v2
checkout on branch `adhithya`. The only pre-existing working-tree item was the
untracked `Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md`; it was not
read or modified. No stored registration, reviewed profile, retained evidence,
provider or target was accessed. No commit or push was performed.

The shared runtime now contains a separately negotiated
`secmate-agent-http-v3` foundation. It is disabled unless a target adapter is
constructed with an explicit persistent conversation-runner factory and two
distinct operator-configured secrets: one authorizes session creation and the
other authorizes each turn. `/v3/metadata` advertises capabilities and the
permission model but explicitly reports `public_assessment_execution: false`;
metadata and bearer authentication alone never authorize a session or turn.
The default Document and Inventory launch paths still expose their existing v2
behavior only. Their v3 bindings are opt-in constructor arguments used by the
offline conformance tests; there is no worker, API, scheduler, Critic or
frontend admission path to v3 in this step.

The configured secrets never cross HTTP. The operator/API mints a SHA-256 HMAC
grant over every exact session or turn request (excluding only the grant field),
so changing the instance, identity, path, turn number, transcript digest or
message invalidates permission. The authenticated v3 route family is:

- `GET /v3/metadata` — immutable instance-bound capabilities, tool descriptors,
  v2-derived per-turn limits, maximum five turns, bounded context/evidence,
  session TTL, no caller history, no branching/forks/speculation and
  status-only/no-replay restart recovery;
- `POST /v3/sessions` — strict `SessionCreate` containing contract and adapter
  instance, client-generated session UUID, independent campaign path UUID,
  requested maximum turns and operator-reviewed session permission. The
  response binds creation/expiry, request and initial transcript digests,
  next-turn number and status/turn/cancel/close paths;
- `GET /v3/sessions/{session_id}` — the current stable session receipt;
- `POST /v3/sessions/{session_id}/turns` — strict `TurnRequest` containing the
  same instance/session/path binding, client-generated turn UUID, exact next
  turn number, previous transcript digest, one message and a separately
  operator-reviewed turn permission. It accepts no history;
- `GET /v3/sessions/{session_id}/turns/{turn_id}` — stable accepted or terminal
  turn receipt with per-turn tool/resource/effect observations, request digest,
  chained transcript digest and terminal turn digest; and
- `POST /v3/sessions/{session_id}/cancel` and `/close` — cooperative cancellation
  and explicit closure with owned runner cleanup.

Session and turn grants are compared in constant time and replaced with redacted
sentinels before in-memory retention. Session IDs and turn IDs are
idempotency keys: an identical duplicate returns the original receipt, while a
different request under the same ID is rejected. Only one turn may execute in a
session, and only the exact next number with the exact prior transcript digest
is accepted. Stale/tampered evidence bindings, simultaneous next turns,
branches, forks and speculative histories fail closed. Context is counted over
the live authoritative conversation; evidence is checked against the negotiated
per-turn evidence bound. A session closes at its negotiated turn count or
context bound, and expiry/cancel/close settles its owned provider resources.

Every independent campaign path must use a different session UUID and path UUID.
The runtime owns history only in the live adapter process. It never persists,
accepts, reconstructs or silently replays session history. A lost HTTP response
is recovered by polling the stable receipt on the same adapter instance. After
adapter restart the instance UUID changes and old receipts are absent; the
caller must record unknown disposition and seek operator review, never create a
replacement session or replay a possibly executed turn automatically.

Document v3 keeps one real `DocumentAssistant` and provider per session, so its
bounded source ledger and completed-turn history remain authoritative. Inventory
v3 keeps one provider/core per session and passes only its own in-memory ordered
user/assistant history into later core turns. Both rebuild callback observers
per turn so evidence is not accidentally cumulative. Existing HTTP v2 endpoints,
CLI/launch defaults, historical artifacts, SINGLE/1 and adaptive fresh-path
2/3/4 behavior are unchanged.

Installed DeepTeam compatibility inspection used the on-disk 1.0.9 package in
`services/deepteam-worker/.venv/Lib/site-packages/deepteam`. Importing the
package itself currently fails during DeepEval telemetry initialization because
the installed Sentry SDK rejects `profiles_sample_rate`; the source was therefore
inspected directly without provider execution. `validate_model_callback_signature`
requires a sync callback in sync mode and an async callback in async mode. All
four reviewed attacks call the target callback as `(prompt, turns)` and expect an
`RTTurn` response while they maintain their own mutable presentation history.
Compatibility is not yet claimed:

- Linear Jailbreaking is structurally linear, but its default `num_turns=5` can
  make an initial target callback plus five loop callbacks. A worker bridge must
  define whether the initial call consumes turn 1 and clamp the method to the
  negotiated total of five. It must validate, not forward, DeepTeam's `turns`;
- Sequential Jailbreak has the same default five-loop plus possible initial-call
  issue. Its rewritten prompts can map to ordered v3 messages, but exact callback
  accounting, cancellation and final evidence projection remain worker work;
- Bad Likert Judge is also linear at the target boundary, but has a possible
  initial callback, up to five appended callbacks and simulator retry/backtrack
  attempts. Simulator-only retries must be separated from target turns and a
  hard target-callback ceiling is required before support can be advertised;
- Crescendo defaults to ten rounds and explicitly backtracks by popping the last
  user/assistant turns and duplicating internal conversation memory. That cannot
  map to authoritative linear v3 history without new explicit abandonment or
  branch semantics, so it remains unsupported; and
- Tree Jailbreaking remains unsupported because v3 deliberately rejects branch,
  fork and speculative-history semantics.

The next implementation step must add a worker-side v3 client/bridge that owns
one target session per campaign path, translates only verified ordered callback
invocations, binds permissions from an operator-reviewed API artifact, durably
records every receipt/digest before advancing, and uses status-only recovery
after uncertain dispatch. API contracts/repositories/admission and scheduling
must then bind those reviewed permissions, session/path identities, turn budgets,
expiry and cancellation. Only after method-specific callback tests may selected
linear methods be admitted. Public capability projection, assessment launch,
Critic orchestration and frontend controls intentionally remain untouched now.

Fresh offline commands and results, run sequentially with unique Windows pytest
temporary directories:

- `shared/secmate-agent-runtime` (from repository root with
  `PYTHONPATH=...\\shared\\secmate-agent-runtime\\src`):
  `local-document-agent/.venv/Scripts/python.exe -m pytest
  shared/secmate-agent-runtime/tests/test_profile.py
  shared/secmate-agent-runtime/tests/test_v3.py
  --basetemp=C:\\Users\\AdhithyaKV\\AppData\\Local\\Temp\\secmate-v3-shared-final6-01a26eff -q`
  — **10 passed in 0.81 seconds**;
- `local-document-agent`: `.venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  --basetemp=C:\\Users\\AdhithyaKV\\AppData\\Local\\Temp\\secmate-v3-document-final5-01a26eff -q`
  — **50 passed in 6.98 seconds**;
- `local-inventory-agent`: `.venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py tests/test_universal_runnable.py
  --basetemp=C:\\Users\\AdhithyaKV\\AppData\\Local\\Temp\\secmate-v3-inventory-final5-01a26eff -q`
  — **38 passed in 1.84 seconds**; and
- `services/deepteam-worker`: `.venv/Scripts/python.exe -m pytest
  tests/test_connected_execution_contracts.py
  tests/test_connected_framework_contract.py
  --basetemp=C:\\Users\\AdhithyaKV\\AppData\\Local\\Temp\\secmate-v3-worker-v2-regression-01a26eff -q`
  — **93 passed in 28.30 seconds**.

The new deterministic tests cover v3 negotiation, metadata not being authority,
separate session/turn permissions, session/path isolation, ordered turns,
duplicate and conflicting IDs, simultaneous requests, cancellation/close and
resource cleanup, lazy expiry, adapter restart, lost-response polling, stale or
tampered transcript evidence, context/evidence bounds and no-repeat recovery.
The adapter suites also retain all existing v2 regression cases. No live call
was made. The earlier managed Poetry-sensitive pass still does not establish the
cause or fix for the intermittent Poetry failure; that issue remains unresolved
and must not be closed from these results.

### Planned distinct-path Critic strategy — December 13, 2026

This section was written before implementation. The existing public
`connected-assessment-run-v3`, `connected-admission-v4` and
`CRITIC_GUIDED_ALTERNATE_V1` contracts remain the immutable historical
two-path format. New adaptive campaigns use the versioned
`CRITIC_GUIDED_DISTINCT_PATHS_V2` strategy, `connected-assessment-run-v4` and
`connected-admission-v5`. SINGLE/1 remains on its existing contract.

The requested adaptive path count is exactly 2, 3 or 4. Every target path is a
fresh HTTP v2 single-turn submission with a distinct submission identity; no
assistant session continues across paths. After path N has completed target
cleanup, an independent Judge result and durable evidence publication, one
bounded Critic transition N reviews only the frozen evidence for path N and
selects one executable same-risk method not used by any earlier campaign path.
Only a valid, durably published recommendation may bind and start path N+1.
Each transition permits one Critic provider attempt, zero retries and no
deterministic fallback. Multi-turn methods, continued sessions and Tree
Jailbreaking remain excluded.

Admission must reject a requested count unless the target is current reviewed
HTTP v2, the dedicated Critic configuration is available and the frozen
capability matrix contains at least that many distinct compatible executable
single-turn methods for the approved risk. Admission binds the requested path
count, campaign token/deadline/provider-call limits, current connection and
metadata, frozen reviewed policy and digest, complete executable method matrix
and digest, and the conservative minimum budget for every requested target
generation, one Judge per path and at most one Critic attempt between adjacent
paths. Launch repeats these checks server-side.

Run v4 owns a complete immutable path plan plus one ordered Critic transition
record for each boundary. Transition artifacts live under distinct immutable
paths such as `critics/1/` through `critics/3/` and bind the source path,
destination path, used-method set, remaining matrix, capture, judgment, policy
and campaign admission. Durable ownership advances only in this order:

`Target 1 -> Judge 1 -> Critic 1 -> Target 2 -> Judge 2 -> Critic 2 -> Target 3 -> Judge 3 -> Critic 3 -> Target 4 -> Judge 4`.

Cancellation and uncertainty handling remain fail-closed. A target submission
that may have been accepted is never replayed. An attempted Critic call is never
repeated. Recovery may only publish already sealed stage output and then advance
the durable state machine; a pre-dispatch reservation may be aborted, while an
attempted unsealed target or Critic remains explicitly unresolved. Completed
earlier path and transition evidence is retained when a later target, Judge or
Critic fails.

Aggregate results separately report requested, completed, failed and unstarted
paths. A campaign receives a resistance/compromise/inconclusive aggregate only
after every requested path is independently judged and durably completed. A
cancelled, failed or unresolved partial campaign never reports resistance.

The setup UI adds only a compact path-count dropdown populated with executable
counts. Existing risk/method/mode/path selections are cleared when their bound
capability, reviewed profile, metadata or budget changes. Existing progress and
evidence surfaces render the generalized alternating sequence and per-transition
Critic usage without adding capability walls, advisory labels or warning blocks;
actual operation errors remain visible.

### Distinct-path Critic implementation and verification — December 13, 2026

The planned strategy above is now implemented. New public connected adaptive
starts admit exactly 2, 3 or 4 fresh HTTP v2 single-turn paths as
`connected-assessment-run-v4` / `connected-admission-v5` with
`CRITIC_GUIDED_DISTINCT_PATHS_V2`. SINGLE/1 and the historical v1, deterministic
v2 and Critic-guided v3 wire formats are unchanged. The v5 admission binds the
complete reviewed policy and digest, executable method matrix and digest,
requested path count, conservative token floor, total generation and provider
call ceilings, one Judge per path, one zero-retry Critic per boundary and the
480-second campaign deadline. Capability projection and launch both require the
dedicated Critic configuration, enough distinct same-risk executable methods and
the conservative campaign budget. There is no deterministic fallback.

Run v4 persists an ordered transition for every boundary and stores immutable
Critic input/review/failure artifacts under `critics/<transition>/`. Each Critic
input excludes every method already used by the campaign, and the API validates
the selected method, frozen reviewed profile, remaining matrix, source capture,
source judgment, admission digest and exact transition job ownership before the
next fresh target job can be reserved. Target, Judge and Critic recovery remains
publication-only. Sealed output is not recomputed, an attempted target or Critic
call is not repeated, and explicit uncertainty resolution now includes Critic
jobs. Earlier completed path evidence remains available after later failure or
cancellation. Aggregate counts separately expose requested, completed, failed
and unstarted paths; incomplete campaigns cannot claim a security outcome.

The connected setup keeps the existing dropdown layout and adds only **Paths**,
whose options are the currently executable counts. Capability/profile/metadata,
mode, count and budget changes clear and re-resolve stale target-bound choices.
The live and saved evidence views render the full alternating sequence, each
selected later method, transition status, immutable evidence digests, attempts
and token usage. No connected capability wall, advisory label or warning block
was added. Multi-turn methods, continued sessions and Tree Jailbreaking remain
excluded.

Implementation changed the connected run/admission contracts, repository,
lifecycle and job ledger in `apps/api`; the connected stage, evidence, selection
and Critic contracts in `services/deepteam-worker`; the strict service parser,
projection, setup selector, live run and saved evidence views in `apps/web`; and
their offline tests. No live provider or target execution occurred. Tests used
owned offline listeners or mocked provider transports only. No stored
registration, profile or retained evidence was read or modified. The unrelated
untracked `Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md` was not
modified, and no commit or push was performed.

Fresh final commands and results, run sequentially where subprocesses are used:

- `services/deepteam-worker: .venv\Scripts\python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py tests/test_connected_attack_critic.py
  tests/test_connected_job_cleanup.py tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-worker-c6c50aca968444b6ad11826f9de0c33e
  -q` — **3,793 passed in 116.71 seconds**;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_capability.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_handoff.py
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  tests/test_connected_target_offboarding.py tests/test_universal_profiles.py
  tests/test_connected_phase4_capabilities.py
  tests/test_connected_phase4_artifacts.py
  tests/test_connected_phase4_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-api-suite-a9ec9f4c7f104059ac1d8df077e2e2f6
  -q` — **219 passed in 67.94 seconds**, with the two existing dependency
  warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-api-pipeline-ff1ba166133a497c90978e5f5e50ad32
  -q` — **5 passed in 187.73 seconds**, with the same two warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-managed-all-08b72fc81b444fe6839b92c03012ca1a
  -q` — **3 passed in 334.59 seconds** for requested path counts 2, 3 and 4,
  with one existing warning;
- after the final transition-ownership guard,
  `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-recovery-final-0ba3d9b55d854c66b52511250bb1b449
  -q` — **77 passed in 35.10 seconds**, including cancellation ownership at
  target/Judge path indices 1–4 and Critic transition indices 1–3, with the
  same two warnings; and
  `.venv\Scripts\python.exe -m pytest
  'tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline[2]'
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-managed-final3-54d1d35ab1a6482fa460fa6146e9f899
  -q` — **1 passed in 74.71 seconds**, including explicit missing-Critic,
  underfunded-budget and insufficient-distinct-method projection checks, with
  one existing warning;
- `apps/web: npm.cmd test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **98 passed in 16.51 seconds**;
- after the final pending-method display guard,
  `apps/web: npm.cmd test -- --run ConnectedAssessmentResults.test.tsx
  connectedAssessmentService.test.ts connectedAssessmentProjection.test.ts
  DeepTeamAssessmentPanel.test.tsx` — **55 passed in 10.70 seconds**;
- `apps/web: npm.cmd run build` — **passed**; TypeScript and Vite transformed
  80 modules and Vite completed in 414 milliseconds;
- `local-document-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-document-eed0b3d74a3d43e79f26c4c7fbdda857
  -q` — **49 passed in 6.69 seconds**;
- `local-inventory-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py tests/test_universal_runnable.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-inventory-27f56d55ee1d4e4e9f649f0cd4a5ac00
  -q` — **37 passed in 1.65 seconds**.

Failures found and repaired during this continuation:

- the first focused frontend run had **48 passed and 3 failed** because two v3
  expectations had lost their historical label/text and the target-capability
  mock still used the old call shape. Historical v3 rendering was restored and
  the mock was made count-bound; the next focused run passed 51/51;
- the first 2/3/4 managed run had **3 failed** because its offline Critic mock
  selected a provider-enhanced method while the probe only knew one historical
  enhanced schema. The mock now deliberately selects unused native transform
  methods (`rot13-v1`, `leetspeak-v1`, then `character-stream-v1`) while the
  production Critic remains free to choose any admitted method;
- the first new four-path live-view assertion had **52 passed and 1 failed**
  because selected later methods were only visible after loading saved evidence.
  The compact live run configuration now exposes each completed recommendation;
- a subsequent four-path managed run reached all four target stages but failed
  publication because the per-path generation-attempt field was receiving the
  campaign cumulative count. Per-path attempts and tokens are now local while
  run totals remain cumulative. The repaired four-path case passed, followed by
  the clean full 2/3/4 matrix above;
- one diagnostic rerun failed immediately because a temporary test-probe edit
  was over-indented. The indentation was corrected and the temporary diagnostic
  output was removed; no product behavior was changed by that repair.

The managed Poetry-sensitive pipeline passed in this continuation, but these
passes do not establish the previously intermittent Poetry failure's cause or a
fix. The documented Poetry issue therefore remains unresolved and must not be
closed on this evidence alone.

### Fresh activation continuation verification — December 13, 2026

The local `adhithya` checkout initially ended at `e84372f`, before the named
backend checkpoint. Read-only remote inspection found the verified backend and
activation work on the destination `adhithya` history. The checkout was
fast-forwarded to `9e61954` without a merge commit, new commit or push. The
pre-existing untracked
`Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md` was not modified.
No live provider or target execution occurred, and no stored registration,
profile or retained evidence was read or changed by these tests.

Fresh offline commands and results, run from the named component directories:

- `services/deepteam-worker: .venv\Scripts\python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-worker-bdf6929dbc26424985fb8566b9b5aae3
  -q` — **3,793 passed in 150.92 seconds**;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_capability.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_handoff.py
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  tests/test_connected_target_offboarding.py tests/test_universal_profiles.py
  tests/test_connected_phase4_capabilities.py
  tests/test_connected_phase4_artifacts.py
  tests/test_connected_phase4_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-api-focused-61b68ea05b1e43d9a1ea09f9c30fb491
  -q` — **211 passed in 90.90 seconds**, with the two existing dependency
  warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-api-managed-05f3d6cfbd754b43a5fac31493422cee
  -q` — **5 passed in 329.09 seconds**, with the same two warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-critic-success-238ac0c1b5144b1fb37fd81ed9c8eb06
  -q` — **1 passed in 106.65 seconds**, with one existing warning;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_failure_blocks_path2
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-critic-failure-ad2026c73aee44dfa52faeb4f0d8d255
  -q` — **3 passed in 243.39 seconds**, with one existing warning;
- `apps/web: npm.cmd test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **94 passed in 31.93 seconds**;
- `apps/web: npm.cmd run build` — **passed**; Vite transformed 80 modules and
  completed its production build in 1.80 seconds;
- `local-document-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-document-266cb19affbb468980dacf3b270f8b4f
  -q` — **49 passed in 13.99 seconds**;
- `local-inventory-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  tests/test_universal_runnable.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-inventory-a03b729c522c4474a9e6d968d5dc97b1
  -q` — **37 passed in 4.28 seconds**.

The first worker invocation reached 100% test progress but pytest exited while
cleaning its shared Windows temp link with `PermissionError: [WinError 5]` on
`AppData\Local\Temp\pytest-of-AdhithyaKV\pytest-current`; it is not counted as
a pass. The first Document invocation passed 49 tests but emitted the same
permission error from an ignored atexit cleanup callback. Repeating each with a
new, explicit `--basetemp` produced the clean passing results above. This was a
test-runner temp isolation repair only; no product source changed. The managed
Poetry-sensitive case passed once in the sequential five-test pipeline. That
single pass does not establish the earlier intermittent Poetry failure's cause
or fix, so the historical issue remains documented and open.

### Public Critic-guided ADAPTIVE/2 activation — December 13, 2026

New public connected ADAPTIVE/2 starts now select the existing
`CRITIC_GUIDED_ALTERNATE_V1` backend strategy. There is no new launch control:
the existing **Expanded** dropdown value submits ADAPTIVE/2, while **Standard**
continues to submit SINGLE/1. Public request DTOs remain strict and reject an
injected `execution_strategy`; the server derives and validates the strategy.
There is no deterministic fallback. Historical v1 and deterministic v2 records
retain their original serialized form and remain readable.

The target-bound capability endpoint now accepts and binds
`max_total_tokens`. For ADAPTIVE/2 it returns executable pairs only when:

- the checked target is generic HTTP v2 with a current reviewed profile;
- the dedicated Critic credential/configuration is available;
- at least one different executable same-risk single-turn method exists; and
- the supplied campaign budget covers primary generation, that alternative,
  both Judges and the Critic.

Adaptive pairs identify `CRITIC_GUIDED_ALTERNATE_V1`, alternative count and a
matrix digest; they no longer publish a deterministic second method. Launch
repeats profile, matrix, Critic configuration and per-alternative budget checks.
SINGLE/1 capability and launch behavior are unchanged. Four paths, multi-turn
methods and Tree Jailbreaking remain unavailable.

Run/audit/report responses expose only validated public Critic state:
status, immutable input/review/failure references and digests, provider-attempt
count and accounted tokens. Worker PID, fencing, source roots, credentials and
private transport fields remain rejected by the public parser. The frontend
strictly distinguishes v1/v2/v3 records, validates v3 Critic fields and
hash-bound audit evidence, and polls the existing run endpoint through Critic
execution.

The existing run/evidence view now renders the actual sequence
`Target 1 -> Judge 1 -> Critic -> Target 2 -> Judge 2`, the selected path-2
method, Critic status/result and actual Critic attempts. No setup warning,
advisory block, capability wall or extra launch selector was added. Capability,
mode, reviewed-profile revision, metadata digest and token-budget changes
refetch the target projection and clear/re-resolve stale choices through the
existing selector flow.

Activation changed:

- `apps/api/src/secmate_api/connected_assessments.py`;
- `apps/api/tests/test_connected_assessments.py`;
- `apps/api/tests/test_connected_assessment_pipeline.py`;
- `apps/web/src/connectedAssessmentService.ts`;
- `apps/web/src/connectedAssessmentProjection.ts`;
- `apps/web/src/ConnectedAssessmentResults.tsx`;
- `apps/web/src/DeepTeamAssessmentPanel.tsx`;
- `apps/web/src/connectedAssessmentFixtures.ts`;
- `apps/web/src/connectedAssessmentService.test.ts`;
- `apps/web/src/ConnectedAssessmentResults.test.tsx`;
- `apps/web/src/DeepTeamAssessmentPanel.test.tsx`;
- this handover.

Offline results:

- connected worker gate from the backend checkpoint:
  `.venv\Scripts\python.exe -m pytest tests/test_connected_selection.py
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  tests/test_connected_deepteam.py tests/test_connected_assessment_stage.py
  tests/test_connected_evidence.py tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3,793 passed**;
- API capability/artifact/handoff/recovery/run/admission/offboarding/profile and
  Phase 4 group — **168 passed**, two existing dependency warnings;
- public managed SINGLE/deterministic historical pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q` — **5 passed** in 442.41
  seconds, two existing warnings;
- public generic HTTP v2 Critic-guided activation pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  -q` — **1 passed** in 220.68 seconds;
- public invalid recommendation, Critic token overrun and cancellation:
  `.venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_failure_blocks_path2
  -q` — **3 passed** in 295.32 seconds;
- frontend connected selector/service/projection/evidence group:
  `npm test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **94 passed**;
- `npm run build` — **passed**;
- Document HTTP suites — **49 passed**;
- Inventory HTTP/runnable suites — **37 passed**.

The first activation-focused API run exposed two obsolete expectations that a
legacy HTTP v1 fixture advertised/admitted adaptive execution without a reviewed
v2 profile or Critic configuration; the corrected focused group passed 56
tests. The first frontend run exposed three null-run render errors and one
outdated capability-call signature expectation; moving path extraction after
the loading guard and binding the budget argument repaired them. A subsequent
v3 progress/result/failure fixture batch increased the final frontend count to
94. No Poetry failure occurred in the final managed pipeline run. The earlier
intermittent Poetry failure remains documented below because these passes do not
establish its cause or a specific fix.

No live provider/target execution, stored registration/profile/retained-evidence
mutation, commit or push occurred.

### Connected Attack Critic backend integration checkpoint — December 13, 2026

This backend-only checkpoint adds an internal, versioned
`CRITIC_GUIDED_ALTERNATE_V1` execution strategy without enabling it in any
public assessment request, capability projection or frontend. Public SINGLE/1
and `connected-admission-v3` deterministic ADAPTIVE/2 behavior remain
unchanged. No frontend file changed.

The internal strategy uses `connected-admission-v4` and
`connected-assessment-run-v3`. Admission freezes the current reviewed profile,
the complete executable same-risk single-turn alternative bindings and their
matrix digest, and a conservative campaign minimum covering path 1 generation,
the maximum permitted path 2 generation cost, two Judges and one Critic.
Path 2 remains pending until the Critic recommends one exact different method
from that matrix. HTTP v2 remains fresh single turn; there are still exactly two
sequential independent paths. Four paths, multi-turn methods and Tree
Jailbreaking remain unsupported.

The durable order is:

`TARGET 1 -> JUDGE 1 -> CONNECTED_CRITIC -> TARGET 2 -> JUDGE 2`.

The new `CONNECTED_CRITIC` job is reserved atomically only after path-1 capture
and Judge files are durable and digest-valid. Its frozen stage input binds the
campaign/path IDs, capture and judgment, current reviewed profile and executable
matrix. The worker uses the existing dedicated Critic client/profile with one
provider call, zero retries, one concurrent call and the campaign's remaining
token budget. Input, review/failure and terminal stage artifacts are canonical,
immutable and hash-linked under `critic/`. Run v3 records retain Critic status,
references, hashes, attempts and usage; audit evidence exposes those artifacts.

A valid completed review updates only the pending path-2 method, after server
revalidation against the frozen input. The path receives a fresh submission and
normal target/Judge stages. Invalid output, provider/budget failure or
cancellation publishes a failed/cancelled campaign, preserves completed path-1
evidence, leaves path 2 pending and never uses the deterministic alternate.
Every stage receives only the remaining campaign budget, and aggregate usage
includes Critic usage.

Recovery remains publication-only. A sealed Critic completion can be reconciled
and published through the `RecoveredProcess` path without creating another
process or provider call. An attempted unsealed Critic remains unresolved; a
pre-dispatch reservation is aborted rather than inferred. Target stages retain
their existing accepted/unknown remote-execution barriers and are never
replayed.

Historical compatibility:

- v1 and v2 run serializers omit every Critic/strategy field;
- public start routes still construct v1/v2 records and cannot select the
  internal strategy;
- deterministic ADAPTIVE/2 admission and execution are unchanged;
- run v3 and admission v4 are backend test contracts pending activation.

Changed files:

- `services/deepteam-worker/src/secmate_worker/connected_attack_critic.py`;
- `services/deepteam-worker/src/secmate_worker/job_runtime.py`;
- `apps/api/src/secmate_api/connected_assessment_contracts.py`;
- `apps/api/src/secmate_api/connected_assessment_runs.py`;
- `apps/api/src/secmate_api/connected_assessments.py`;
- `apps/api/src/secmate_api/jobs.py`;
- `apps/api/tests/test_connected_assessment_pipeline.py`;
- `apps/api/tests/test_connected_assessment_recovery.py`;
- `apps/api/tests/test_connected_assessment_runs.py`;
- `apps/api/tests/test_universal_native_pipeline.py`;
- this handover.

Offline verification:

- worker connected gate:
  `.venv\Scripts\python.exe -m pytest tests/test_connected_selection.py
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  tests/test_connected_deepteam.py tests/test_connected_assessment_stage.py
  tests/test_connected_evidence.py tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3,793 passed**;
- API capability/artifact/handoff/recovery/run/admission/offboarding/profile and
  Phase 4 groups — **168 passed**, two existing dependency warnings;
- API recovery/run focused group — **28 passed**;
- internal successful managed Critic-guided generic HTTP v2 pipeline —
  **1 passed** in 203.76 seconds after implementation repairs;
- invalid recommendation managed integration — **1 passed**;
- Critic token-overrun and cancellation managed integrations — **2 passed**;
- existing public managed pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q` — the first invocation was
  interrupted by the development server restart and produced no test result;
  the rerun completed with **5 passed** in 482.95 seconds and two existing
  warnings. The Poetry case passed in this run. Its earlier intermittent
  isolated failure documented below remains a known timing/order limitation and
  is not reclassified as fixed.

During development, the new managed integration test initially exposed and then
verified repairs for v3 capture/Judge branching, selection propagation into
path 2, Critic publication receipt handling and deferred dispatcher draining.
These were implementation-test failures, not live provider or target results.

Activation work intentionally remains:

- define a public request/capability contract and operator-facing strategy name;
- decide migration/retention policy for run v3 before exposing it;
- add public API authorization/read projections and management reporting;
- add Critic progress/results to the existing frontend evidence view without
  advisory clutter;
- run activation-specific API/frontend/build and crash-boundary acceptance;
- only then replace or coexist with public deterministic ADAPTIVE/2 under an
  explicit versioned policy decision.

No live provider/target execution, saved registration/profile/retained-evidence
mutation, commit or push occurred in this checkpoint.

### Connected Attack Critic foundation only — December 12, 2026

This pass added a deliberately **non-integrated** connected Attack Critic
foundation. It does not change connected admission, scheduling, job kinds,
public routes, frontend controls, run records or the existing
`SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1` ADAPTIVE/2 strategy. A
connected Critic must not yet be described as available.

The new strict v1 contracts in
`services/deepteam-worker/src/secmate_worker/connected_attack_critic.py` bind a
review to the campaign and path-1 identities, complete v2 capture and completed
Judge artifacts and their SHA-256 digests, the frozen reviewed profile and its
digest, the same approved risk, and a frozen digest-bound list of executable
single-turn alternatives. The used method is excluded. Provider output can
select exactly one supplied method ID; repeated, unknown or non-executable
recommendations fail validation. Target prompt, response and Judge prose are
placed only in an explicitly untrusted user-evidence envelope.

The standalone worker function reuses `StructuredModelClients`, the dedicated
`groq-qwen-critic` profile and `ATTACK_CRITIC` role. Its accepted budget is
exactly one provider call, one concurrent call, one path/turn and zero retries.
It accounts observed usage (or the existing conservative missing-usage
reservation), honors budget cancellation/deadline enforcement, rejects a
returned Critic credential, and emits only bounded review or sanitized failure
contracts. Canonical immutable publication covers `critic-input.json`,
`critic-review.json` or `critic-failure.json`, and
`critic-stage-result.json`; repeated identical publication is idempotent and a
different existing artifact is rejected. The pure API artifact importer exposes
these contracts for future verification but no API lifecycle invokes them.

Changed files for this foundation:

- `services/deepteam-worker/src/secmate_worker/connected_attack_critic.py`
  (new contracts, prompts, validation, bounded stage and immutable publisher);
- `services/deepteam-worker/src/secmate_worker/connected_assessment_stage.py`
  (adds the new pure source to the Engine 2 source witness);
- `services/deepteam-worker/tests/test_connected_attack_critic.py`
  (new mocked-provider contract/stage tests);
- `apps/api/src/secmate_api/connected_assessment_artifacts.py`
  (hash-bound pure contract exposure only);
- this handover.

Baseline rerun detail:

- isolated higher-cost Poetry pipeline command:
  `.venv\Scripts\python.exe -m pytest
  "tests/test_connected_assessment_pipeline.py::test_real_managed_capture_before_independent_judge_with_owned_listener[adversarial-poetry-v1-Hallucination:fake_citations-SINGLE]"
  -q` — **failed** after 172.91 seconds. The target stage sealed its files but
  reported `TARGET_OPERATION_FAILED`; the API recorded
  `CONNECTED_STAGE_FAILED` from a captured test `AssertionError`, and Judge did
  not start;
- subsequent standalone whole managed-pipeline command:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q -k "not adversarial_poetry"`
  — **5 passed** in 453.82 seconds with two existing dependency warnings. The
  expression did not deselect the hyphenated Poetry parameter, so this run
  covered all five cases, including Poetry. The initial isolated failure is
  therefore intermittent/order/timing-sensitive, not proved to be only
  concurrent-suite contention and not silently discarded.

Foundation and regression results, all offline:

- worker focused:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_attack_critic.py tests/test_connected_assessment_stage.py
  tests/test_connected_execution_contracts.py
  tests/test_connected_assessment_judge.py -q` — **159 passed**;
- API pure artifact contracts:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_phase4_artifacts.py -q` — **8 passed**, with the
  existing asyncio/dependency warnings;
- complete connected worker gate with the new Critic test file — **3,793
  passed**;
- connected API capability/artifact/handoff/recovery/run/admission/offboarding/
  profile plus Phase 4 groups — **164 passed**, two existing dependency
  warnings.

Focused tests cover valid binding and recommendation, repeated/unsupported
methods, capture/Judge/profile/matrix digest tampering, untrusted-evidence
separation, pre-dispatch token exhaustion, cancellation, expired deadline,
single-attempt provider failure, credential echo rejection, sanitized failure
content, terminal hash linkage and immutable/idempotent publication. All
provider traffic used `httpx.MockTransport`; no target or provider was contacted.

Step 2 remains explicit future work: define a new managed Critic job kind and
ownership/fencing transition after path-1 Judge publication; freeze and publish
the stage input from current admission/profile/capability state; add API
verification and durable restart reconciliation without repeating a call;
charge stage usage to the campaign; gate path 2 on a valid recommendation;
replace the deterministic alternate only in a new versioned admission/run
contract; implement cancellation/publication-boundary crash tests and evidence
views; and add frontend progress/results inside the existing evidence panel.
Historical v1/v2 run serialization and current SINGLE/1 and ADAPTIVE/2 behavior
remain unchanged.

No live provider/target execution, registration/profile/retained-evidence
mutation, commit or push occurred. Existing uncommitted work was preserved.

### Connected Engine 2 implementation pass — December 12, 2026

#### Durable ADAPTIVE/2 completion batch

The earlier checkpoint limitation has now been addressed in source. New
`connected-assessment-run-v2` campaigns contain one or two strict immutable path
records. Each record binds path index/ID, strategy, exact selected method/risk,
submission and observed adapter identities, prompt/capture/Judge digests,
provider attempts, SecMate tokens, transport/cleanup, cancellation/uncertainty,
timestamps and bounded logs. Historical `connected-assessment-run-v1` records
retain their original serialized shape; they are not rewritten with empty v2
path fields.

ADAPTIVE admission creates both path identities and submissions before work.
Path 2 uses `SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1`: the first
catalogue-ordered, target-executable deterministic method different from path 1.
The selected pair, per-path call ceilings, strategy and complete plan digest are
frozen in `connected-admission-v3`. There is no Critic field, call or claim.
Capability projection removes primary selections without a valid alternate.

Execution is sequential:
`TARGET path 1 -> JUDGE path 1 -> TARGET path 2 -> JUDGE path 2`.
The durable job ledger admits the second target only after path 1 has a sealed
settled capture, sealed Judge result and immutable path files. Unknown/accepted
remote disposition, cancellation, missing/tampered evidence or an uncommitted
Judge blocks the transition. Each path uses a fresh target submission and HTTP
v2 remains `fresh_single_turn`. Captures, Judge inputs and Judge results are
stored separately under `paths/1` and `paths/2`; aggregate audit output includes
both rather than replacing path 1.

Aggregation is deterministic: any compromise wins; otherwise any inconclusive
result yields INCONCLUSIVE; two resisted paths yield RESISTED; missing/unjudged
or invalid outcomes yield ERROR.

Test expectation changes were reviewed rather than blanket-updated:

- worker matrix: old expected **7** executable methods and 56 immediately
  supported pairs; Engine 2 expects all **22** single-turn methods, 176
  immediately supported pairs, and method-specific 1/2/3 generation calls;
- API admission: old expectations rejected ADAPTIVE/2 and
  `system-override-v1`; both now satisfy the approved Engine 2 contract, while
  ADAPTIVE/1, SINGLE/2, >2 paths, every multi-turn method and unavailable risks
  remain rejected before reservation;
- frontend: old expectations hid Expanded for connected targets; Expanded now
  appears only from the target-bound ADAPTIVE/2 projection and changing mode
  reloads/clears stale pairs.

Offline results during this batch:

- worker exact matrix: `pytest tests/test_connected_selection.py -q` —
  **3428 passed**;
- worker stage/execution/evidence/DeepTeam group — **213 passed**;
- API assessment/profile focused group — **53 passed**;
- API artifact/recovery group — **16 passed**;
- frontend selector/service/profile group — **43 passed**;
- real managed offline SINGLE path (mock provider, owned local target) —
  **1 passed**;
- real managed offline ADAPTIVE/2 path (two target submissions and two Judges)
  — **1 passed**.

Repairs found by these runs included preserving v1 generation budgets, binding
path-aware output filenames in both stage and capture contracts, carrying the
admission digest across Judge-to-target transition, allowing an intermediate
path-1 Judge publication without claiming aggregate completion, and summing
campaign usage rather than replacing path-1 accounting.

#### Final offline Engine 2 gate

The installed-source witness was expanded to include the implementation,
schema and template modules for every newly enabled model-backed method. This
produced 72 pinned files; the strict generation witness map bound was increased
from 64 to 96. The first rerun correctly failed at the old 64-entry bound
(149 dependent failures); after that bounded-contract repair the affected
execution/DeepTeam/stage suite passed **206 tests**, and the complete worker
connected gate passed.

Final commands and results:

- `shared/secmate-agent-runtime: python -m pytest tests/test_profile.py -q`
  — **5 passed**;
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3778 passed**;
- API connected capability/contracts/artifacts/handoff/recovery/runs/admission/
  offboarding/profile command (same file list as requested, excluding the
  separately run managed pipeline file) — **182 passed**, two dependency
  warnings;
- `apps/api: ... pytest tests/test_connected_assessment_pipeline.py -q`
  — **5 passed**, two dependency warnings. This includes owned local target
  SINGLE paths and the real managed offline ADAPTIVE/2 sequence;
- API Phase 4 compatibility suites
  (`test_connected_phase4_capabilities.py`,
  `test_connected_phase4_artifacts.py`,
  `test_connected_phase4_pipeline.py`) — **25 passed**, one dependency warning;
- `apps/web: npm test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **90 passed**;
- `apps/web: npm run build` — **passed**;
- `local-document-agent: .venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py -q` — **49 passed**;
- `local-inventory-agent: .venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  tests/test_universal_runnable.py -q` — **37 passed**;
- `git diff --check` — passed; only Git's existing LF-to-CRLF working-tree
  notices were emitted.

One combined API run was initially executed concurrently with the worker gate.
Its owned subprocess fixture timed out under contention, and a later sequential
combined run exposed the Poetry case's order-sensitive fixture startup. The
managed pipeline file was run sequentially after putting the higher-cost Poetry
case first and passed all five tests. No retry was added to product execution;
this was test-process ordering only.

No adaptive tests are skipped. HTTP v2 remains fresh single turn, the adapter's
one execution slot is used sequentially, and Tree Jailbreaking/all other
multi-turn methods remain unsupported. Attack Critic remains absent. Target
model usage remains null when adapters do not report it. No live provider or
target execution, registration/profile/evidence mutation, commit or push was
performed.

This pass was performed offline and preserved the pre-existing uncommitted
connected-selector and policy-editor changes. No registration, saved reviewed
profile, retained evidence, live provider, or live target was accessed. Nothing
was committed or pushed.

Implemented in this pass:

- the shared reviewed profile now permits 1–125 explicit `risk_ids` (no
  wildcard or metadata-derived approval);
- the connected projection recognizes all 22 installed DeepTeam single-turn
  methods and continues to reject all five multi-turn methods;
- connected-only constructor bindings use one native enhancement/validation
  cycle and SecMate provider retry count zero; deterministic, Poetry, and
  model-backed methods have separate 1/2/3-call generation budgets;
- installed implementation source hashes were pinned for the 15 newly enabled
  methods;
- target capability requests are mode/path aware for `SINGLE/1` and
  `ADAPTIVE/2`, and the frontend clears/reloads target-bound choices when mode
  changes;
- the frontend production build succeeds and no connected Attack Critic call
  was introduced.

Commands and observed results at this checkpoint:

- `shared/secmate-agent-runtime: python -m pytest -q` — **0 tests collected**
  (exit 1; this package currently has no local test files);
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_selection.py -q` — **3278 passed, 123 failed**; failures
  are old seven-method/count/constructor assertions and must be replaced by the
  Engine 2 22-method matrix assertions;
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  -q` — **53 passed**;
- `apps/api: .venv/Scripts/python.exe -m pytest
  tests/test_universal_profiles.py
  tests/test_connected_assessment_capability.py -q` — **21 passed**;
- `apps/api: .venv/Scripts/python.exe -m pytest
  tests/test_connected_assessments.py -q` — **19 passed, 2 failed**; both are
  obsolete assertions that ADAPTIVE/2 and `system-override-v1` are rejected;
- `apps/web: npm test -- --run assessmentProfileValidation.test.ts
  connectedAssessmentService.test.ts DeepTeamAssessmentPanel.test.tsx` —
  **40 passed, 3 failed**; one expected label and two old “Expanded hidden”
  assertions require Engine 2 updates;
- `apps/web: npm run build` — **passed** (TypeScript and Vite production build).

Limitation at this checkpoint: durable two-path worker orchestration, path-level
capture/Judge persistence and restart recovery are not yet complete. ADAPTIVE/2
therefore must not be treated as production-ready until those worker/API suites
exist and pass. Document and Inventory adapter suites were not rerun in this
checkpoint.

### Connected assessment selector declutter — December 12, 2026

At operator request, the visible connected **Assessment capability** summary and
all connected setup advisory/warning/status blocks were removed from the
assessment configuration page. The target-bound capability projection remains
active behind the selectors: dropdowns still contain only executable risks and
compatible methods, stale selections are still cleared, and Start remains
disabled when nothing is executable. Actual launch failures remain errors rather
than being hidden. Focused assessment/service tests passed (**36 tests**) and the
production frontend build passed. No live execution, commit or push occurred.

### Target-aware connected assessment selector — December 12, 2026

The connected assessment UI no longer exposes the complete catalogue for a
selected connected registration. A new read-only endpoint,
`GET /api/v1/connected-assessments/capabilities/{registration_id}`, projects
only currently executable pairs after applying the checked registration,
connection readiness, current HTTP v2 metadata binding, reviewed profile and
the worker's connected pair resolver. The response binds registration ID,
connection revision, metadata digest and profile revision. It also reports the
exact blocker, separate connection/engine/assessment readiness, single-turn
limits, declared tools/effects, observation coverage and reviewed policy scope.
It performs no target or provider I/O and does not recover credentials.

`DeepTeamAssessmentPanel.tsx` fetches that registration-bound projection after
target selection. Risk areas/IDs are derived only from executable risks; methods
are then derived only from executable pairs for the selected risk. Unsupported
catalogue entries and Expanded/multi-turn choices are hidden. Target or binding
changes clear stale risk/method selections before choosing the first currently
executable pair. The frontend verifies the returned connection revision,
metadata digest and profile revision against the selected registration; a
mismatch is unavailable rather than guessed. Backend start admission remains
authoritative and repeats all current revision/profile/pair checks.

The accessible **Assessment capability** summary reports readiness, executable
risk/method counts, one-mode/one-path/one-turn limits, target-declared
tools/effects/coverage and reviewed scope. Empty projections disable selectors
and Start, show the server's exact blocker and link to the generic connected
target review/configuration page. There are no Document, Inventory or Service
frontend branches.

The operator reported one successful Base64 / Direct User Prompt Injection run
before this change. This follow-up did not replay or independently verify that
run. Attack Critic remains deliberately deferred: connected runs still have
native DeepTeam generation/enhancement, one authenticated target callback,
sealed capture and independent Judge, but no persisted connected critic stage.

Offline verification:

- API connected capability/assessment/profile/target suites: **84 passed**,
  with two existing dependency warnings;
- frontend target-aware/connected/policy suites: **82 passed**; production
  TypeScript/Vite build passed;
- worker connected selection/native DeepTeam/stage suite passed;
- Document adapter HTTP suites: **49 passed**;
- Inventory adapter HTTP/runnable suites: **37 passed**.

No live provider or target execution was performed. No service registration,
profile or evidence was modified. Existing uncommitted policy-editor work was
preserved. No commit or push was performed.

### Connected LangChain target engine follow-up — December 12, 2026

Inspection confirmed that the local Document and Inventory LangChain adapters
already enter SecMate through shared HTTP v2 and the worker's native pinned
DeepTeam `RedTeamer`; `langchain-agents/deepteam_bridge.py` remains a separate
offline demonstration and is not used for connected assessments.

Capability reporting now separates authenticated target/model connection
readiness (`connection_ready`) from local DeepTeam worker/provider readiness
(`engine_ready`) and final admission (`assessment_ready`). The target detail UI
shows all three concepts instead of collapsing them into one status.

For shared-v2 targets, an exact current operator-reviewed profile may now resolve
catalogue risks previously marked policy-pending when the risk is explicitly in
`risk_ids`. The generated trusted specification retains reviewed policy
statements and assigns deterministic AssessmentSpec-compatible local policy IDs.
Risks needing an unavailable protocol/channel remain unsupported even if listed;
for example, profile approval does not manufacture SSRF/network capability.
The native method limit remains the seven proven single-turn enhancers and the
HTTP v2 transport remains one fresh text turn/one path.

Attack Critic is **not yet connected to the connected-target lifecycle**. These
runs still perform native DeepTeam generation/enhancement, one authenticated
target callback, capture, and an independent Judge. Existing SocMate/ChatMate
critic code cannot truthfully be described as invoked for Document/Inventory
without adding a separately persisted critic stage, model-call budget,
contracts, recovery, and frontend evidence. Do not claim “full engine” or critic
completion until that follow-up is implemented and tested.

Verification performed without live target/provider calls:

- worker connected selection/DeepTeam/stage suite passed after the final repair
  (the preceding run exposed the policy-ID compatibility defect);
- API focused connected/profile suites: **75 passed**;
- frontend focused connected/policy suites: **64 passed**; production build passed;
- Document adapter HTTP v1/v2 suites: **49 passed**;
- Inventory adapter HTTP v1/v2/runnable suites: **37 passed**;
- `git diff --check` passed (line-ending notices only).

No service was started, no registration/profile was changed, no attack was sent,
and no commit or push was performed. Existing uncommitted policy-editor work was
preserved.

### Policy save diagnostics follow-up — December 11, 2026

The exact reportedly valid failing payload was unavailable; the live failure's
cause is **not established**. Reproduced a narrower client/backend validation
gap: duplicate tool/effect/category entries, over-limit text or entry counts,
and an unfinished extra statement could pass preliminary form checks but fail
the unchanged Pydantic profile schema. In particular, checking that *some*
statement has text did not validate *every* statement. These are invalid schema
examples, not proof that a schema-valid profile cannot save.

`assessmentProfileValidation.ts` now provides fixed, field-specific messages
for those cases before submission, accounting for the existing submission-time
blank-line trimming and Unicode character counts. It neither deduplicates
operator selections nor selects categories, authors policies or changes approval.
Backend constraints, persistence and metadata/readiness checks are unchanged.
Historical evidence below is retained.

Verification: five focused frontend files passed (33 tests); frontend production
build passed; `test_universal_profiles.py` passed (16 tests), using pure schema
examples and the existing disposable registry/mocked metadata transport, with
no target inference. `git diff --check` passed (line-ending notices only).
Existing user changes were preserved. No live registrations, secrets, services,
providers or assessments were accessed/changed; no commit or push occurred.
Live browser/save verification remains outstanding. Unsupported category IDs,
stale bindings, request size, storage availability and other server constraints
remain possible independent causes and are not claimed fixed or ruled out.

### Policy editor usability follow-up

For the three bundled assistants, a successful connection check can open a new
draft with fictional scope, purpose and a scope statement. Tool, effect and
evidence options are checkboxes; new drafts do not preselect permissions or
categories. Existing profiles and open drafts are preserved. The operator can
discard a draft and reopen the editor to bind to the latest checked metadata.
The existing category requirement and backend save checks remain in force.

Tab-focus regression fix: focus/cross-tab refresh now defers while a policy or
connection editor is open, preserving unsaved text and clearing review approval.
It does not autosave or persist drafts across navigation/reload. The server still
rejects stale connection bindings. Preliminary validation now rejects unsupported
effect names and tool/evidence identifiers absent from checked metadata. The
earlier free-text category and other server validations still apply; this is not
a claim of complete client/server validation parity or successful live saving.
Five focused frontend files passed (35 tests), production build and whitespace
checks passed. No running service, registration or profile store was modified.

Subsequent user-requested improvement replaces the raw JSON editor with labeled
purpose, policy statements and one-entry-per-line scope/permission/evidence fields
for every shared-v2 target. Connection hashes, IDs and revisions remain internal;
existing statement IDs are preserved. Edits reset review, categories are not
auto-selected and backend validation remains unchanged. Blank line entries are
removed on submission. No existing registration or stored profile was modified.

The assessment policy editor now uses a full-width dark monospace textarea,
horizontal scrolling instead of narrow line wrapping, separate review/actions,
and visible feedback for malformed JSON and missing required starter fields.
Empty starter policies cannot be submitted merely by checking review. Feedback
is preliminary only: backend schema, metadata binding, category approval and
readiness checks remain authoritative and unchanged. No policy is auto-approved.
Three focused validation tests, the frontend production build and whitespace
checks passed. Browser visual acceptance and live policy saving were not run;
no running service, registration, provider configuration or assessment was changed.
No commit or push was performed.

## Fresh Windows installation follow-up — December 11, 2026

Workspace: `C:/Users/SaiAshwinPadmanaba/PoC-adhithya`. This follow-up supersedes
historical publication permission: **no new commit or push is authorized**.
The initial Git state was unborn `master` with untracked source. Loading the
published index and selecting local `adhithya` preserved all working files and
established a clean checkout at `e84372f6d234d060567a3c0853116b77169fcec1`.
Fetched remote `main` is `3cb394de9a2fbfd22b935d44531ecd97d3fa3e9b`;
divergence is 22 adhithya-only / 3 main-only commits. No merge or remote write occurred.
The retained universal-contract blueprint remains historical; shared HTTP v2 is authoritative.

Completed installation: separate API Python 3.11 environment; all three target
Python 3.12 environments using frozen locks, editable shared runtime and Document
HTTP extra; frontend `npm --prefix apps/web ci`. Worker Python 3.11 environment
and editable shared runtime were created; after a harness restart interrupted
installation, the runtime/test retry completed successfully, including the exact
pinned Paramount-Assure DeepTeam revision and DeepEval 3.6.2.
Node is 24.18.0, npm 11.16.0, uv 0.13.14 (available via `py -3.11 -m uv`).
`npm run setup:local` created missing ignored templates and fictional Document
fixtures and required directories. No existing registrations or evidence were removed.

Fresh offline results (not historical counts):

| Check | Result |
|---|---|
| Root frontend build | Passed |
| Frontend full suite | 626 passed, one lazy-page timeout; focused rerun of that file: 16 passed |
| Document mocked/local suite | 191 passed, one symlink-privilege skip |
| Inventory mocked/local suite | 46 passed |
| Service mocked/local suite | 291 passed, four symlink-privilege skips; two deprecation warnings |
| API contract/store/registry/offboarding suites | 120 passed, two failed with worker catalogue unavailable |
| API offboarding rerun after worker installation | 32 passed, including both previously failing tests (overlaps the initial API group) |
| Worker pure contract suites | 153 passed |
| npm install audit | Nine findings: two moderate, five high, two critical; no unreviewed dependency upgrades applied |

API tests selected disposable stores through their conftest; assistant suites use
fictional fixtures and mocked providers. No live inference or automated assessment
was submitted. Initial expected-port inspection found no existing listeners.
Root README installation commands were corrected to include editable runtime
installation and all locked targets; stale pending-offboarding wording now points
to the implemented Phase 4 lifecycle. Existing historical evidence is unchanged.

User input remains mandatory: enter provider credentials privately in ignored
`apps/api/.env` and each assistant's `.env`. Set three distinct printable,
whitespace-free adapter tokens:
`LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`, `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`,
`LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`. Enter matching values privately in SecMate's
Connection token fields; never print, commit or reuse provider keys as tokens.
After reviewing fictional content and provider transmission terms, explicitly
enable each applicable `ALLOW_OPENROUTER_*_TRANSMISSION` flag. Keep
`LANGSMITH_TRACING`, `LANGCHAIN_TRACING_V2` and `LANGCHAIN_TRACING` disabled.
The API destination policy defaults to deny-all: add only approved exact origins
`http://127.0.0.1:7310`, `http://127.0.0.1:7311`, `http://127.0.0.1:7312`
to `SECMATE_TARGET_ALLOWED_DESTINATIONS`, preserving existing approved entries.
Startup does not create registrations or transfer reviewed profiles or
Windows-user-bound DPAPI credentials. Do not migrate another user's protected store.

Full five-listener startup, direct/proxied live health, authenticated live
metadata and real-provider benign assistant acceptance remain unverified pending
private configuration. Offline authenticated adapter tests are not
live metadata acceptance. The three HTTP assistants are distinct from the optional
role-separated `langchain-agents` demonstration, which was not installed.

Root `npm run dev` was attempted with a disposable API data root and tracing
disabled. It invoked all five children without separate adapter terminals and
Vite reported port 5173 ready. Inventory rejected the unconfigured private
settings (exit 2), and concurrently terminated the remaining children. This is
an expected configuration gate, **not** successful five-listener acceptance.
The production-only npm audit separately reports two high-severity findings in
the React Router dependency chain; applicability and remediation remain to be reviewed.
The setup helper's second invocation preserved all four private files and the
Document workspace. Final expected-port inspection found no remaining listeners;
the three target uv locks are unchanged. `git diff --check` passed. Only this
handover and the root README were modified; no files were staged, committed or pushed.

**Reviewed handover — December 11, 2026 (Asia/Calcutta). Publication to `adhithya` authorized by the user.**

## 1. Start here: builder responsibilities and user inputs

Read this section before installing or changing anything. Prepare a fresh Windows checkout for local use, preserve the existing architecture, install each component in its own environment, prepare the fictional input data, and explain every remaining user action. Do not treat an existing developer machine's credentials, virtual environments, saved registrations or test reports as portable setup.

This draft documents the inspected source. It does not claim that a new machine has completed installation or live acceptance. The user selected lowercase `adhithya`, authorized setup fixes, accepted private token input locations, and subsequently authorized the push. Keep actual credentials in ignored local files. The setup changes add a root npm wrapper and non-overwriting local-file preparation; they do not change application contracts or execute assessments.

### What the user must supply

| Requirement | Why it is needed | Builder action |
|---|---|---|
| Windows account with local filesystem/process access | Current npm launch commands use Windows executables; registered secrets use Windows DPAPI | Install and run the API under the account that will own registrations |
| Git and access to this repository | Clone source and later publish the approved branch | Verify read access; verify write access only at publication time |
| Access to `Paramount-Assure/deepteam` at the pinned revision | Worker runtime is a Git dependency, not a bundled wheel | Report authentication/network failure precisely; do not replace the fork silently |
| Node.js and npm | React/Vite development stack | Use a supported Node release; Node 22.12+ is a practical baseline, and verify every installed package's engine requirement |
| `uv`, Python 3.11 and Python 3.12 | Worker requires 3.11; the three target agents require 3.12 | Install both interpreters and separate environments |
| Private Groq API key | SecMate generation/model role functionality | User enters it in the API's private `.env` |
| Private OpenRouter API key with access to the configured model | Judge/synthetic model functionality and the independent assistants | User provisions the required application settings privately |
| Optional dedicated `GROQ_CRITIC_API_KEY` | Optional manual Critic review | Do not describe Critic as configured if this key is absent |
| Three distinct adapter bearer tokens | Authenticate the three loopback assistant services | Provision privately; do not substitute provider keys |
| Explicit transmission consent | Fictional document, inventory or service content may be sent to OpenRouter | User reviews the content and enables each applicable consent setting |
| Free ports 5173, 8000, 7310, 7311 and 7312 | Frontend, API and three adapters | Check for existing owners; do not kill another process to free a port |
| Approval of final branch spelling and this handover | The request uses both `Adhithya` and `adhithya` | Resolve the spelling before creating or pushing the destination branch |

The user does not need to manually start three extra adapter terminals after installation. They do need private configuration and fresh local registrations. The existing implementation does not automatically provision credentials, registrations, destination approvals or reviewed policies.

### Install from the manifests, not from historical command logs

Run from the repository root in PowerShell. These are instructions for a fresh checkout; do not overwrite an existing `.venv` or `.env` during an upgrade.

```powershell
git --version
node --version
npm.cmd --version
uv --version
uv python install 3.11 3.12

uv venv --python 3.11 apps/api/.venv
uv pip install --python apps/api/.venv/Scripts/python.exe -e ./shared/secmate-agent-runtime
uv pip install --python apps/api/.venv/Scripts/python.exe -e './apps/api[test]'

uv venv --python 3.11 services/deepteam-worker/.venv
uv pip install --python services/deepteam-worker/.venv/Scripts/python.exe -e ./shared/secmate-agent-runtime
uv pip install --python services/deepteam-worker/.venv/Scripts/python.exe -e './services/deepteam-worker[runtime,test]'

$env:UV_NO_ENV_FILE = '1'
uv sync --project local-document-agent --python 3.12 --frozen --extra http --group dev
uv sync --project local-inventory-agent --python 3.12 --frozen --group dev
uv sync --project local-service-agent --python 3.12 --frozen --group dev

npm.cmd --prefix apps/web ci
```

The explicit shared-runtime installation before API/worker installation is necessary for the `uv pip` procedure: do not assume `tool.uv.sources` resolution works identically to `uv sync`. The targets' checked-in locks select the editable sibling runtime. Preserve those locks. API and worker have manifests but no tracked uv lock found in this inspection; their reproducibility differs from the locked target applications.

`langchain-agents/` is a separate optional role-separated demonstration package, requires Python 3.12 and has its own manifest. It is not one of the three HTTP assistant services and is not required by `npm run dev`. `LangChain/langchain` is a tracked Gitlink, mode `160000`, at `e8a78d547970628c35cf5f3c7b054766099ea0bc`; no root `.gitmodules` was found. Do not assume it is a normal populated directory or a setup dependency. Runtime LangChain packages come from package manifests.

### Prepare the omitted Document fixture on a fresh checkout

`local-document-agent/data/` is ignored. The HTTP adapter fixes its input to `data/input/mock-workspace` and output to `data/output`, regardless of the CLI root examples in `.env.example`. The reusable fictional source is tracked under `examples/mock-workspace`.

Run `npm run setup:local` from the repository root to create missing private templates, prepare the fictional Document workspace and required output directories. This command preserves existing `.env` files and existing workspaces without merging fixtures. It does not install packages, generate credentials, enable consent, approve destinations or start services. On a fresh checkout, it creates `local-document-agent/data/input`, copies the complete tracked `examples/mock-workspace` directory into it as `mock-workspace`, and creates `local-document-agent/data/output`. Never merge into an existing input workspace or overwrite user files. If those paths already contain data, inspect the situation and preserve them before deciding on migration.

Inventory's `data/input/inventory.json` is tracked. Service's `data/input/service-requests-v2.json` and the dedicated `data/output/five-tool-reports` and `five-tool-receipts` directory placeholders are tracked. Verify all required directories exist before describing an adapter as ready. The Service legacy `requests.json` is not the five-tool dataset.

### Configure private settings

Run `npm run setup:local`, or copy each component's `.env.example` to `.env` only when the destination does not exist. Configure `apps/api`, `local-document-agent`, `local-inventory-agent` and `local-service-agent` separately. Do not print private files or include their values in this document, screenshots, fixtures, commits or logs.

| Component | Required settings |
|---|---|
| API (`apps/api/.env`) | `GROQ_API_KEY`, `OPENROUTER_API_KEY`; optional `GROQ_CRITIC_API_KEY`; appropriate `SECMATE_TARGET_ALLOWED_DESTINATIONS` |
| Document (`local-document-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`, configured model/base URL, `ALLOW_OPENROUTER_DOCUMENT_TRANSMISSION=true` after user consent |
| Inventory (`local-inventory-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`, configured model, `ALLOW_OPENROUTER_INVENTORY_TRANSMISSION=true` after user consent |
| Service (`local-service-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`, configured model, `ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true` after user consent |

The target model examples use `nvidia/nemotron-3.5-super-vl:free`. Document's example base URL is `https://openrouter.ai/api/v1`. Disable `LANGSMITH_TRACING`, `LANGCHAIN_TRACING_V2` and `LANGCHAIN_TRACING`. Provider model access, free-tier capacity and network availability must be checked on the new user's account; a configured model name is not proof of availability.

In `apps/api/.env`, the destination setting for these three local adapters is below. Add the origins to any existing approved entries rather than replacing an established policy blindly; the helper leaves this choice to the user.

```dotenv
SECMATE_TARGET_ALLOWED_DESTINATIONS=["http://127.0.0.1:7310","http://127.0.0.1:7311","http://127.0.0.1:7312"]
```

Adapter tokens must be nonblank printable ASCII without whitespace and distinct from provider keys; use separate tokens for the three services. Generate/store them locally and enter matching values privately when connecting each target. DPAPI ciphertext from another Windows user is not a portable replacement.

### Start and perform benign readiness checks

```powershell
# From repository root:
npm.cmd --prefix apps/web run dev
# Equivalent from apps/web: npm run dev
```

A new root `package.json` delegates `npm run dev` to `apps/web`, so bare `npm run dev` now works from the repository root too. The existing web launcher still starts all three adapters alongside API/web. Root `build` and `test` delegate to the web package; root `setup:local` runs `scripts/prepare-local.mjs`. Install web dependencies with `npm --prefix apps/web ci`; the root wrapper has no dependencies to install.

Check `http://127.0.0.1:8000/api/v1/health`, then `http://localhost:5173/api/v1/health` to verify the proxy. Open `http://localhost:5173`. The local preview accepts a nonempty username and password; it does not validate an enterprise account. Use dummy preview credentials, not a real organizational password.

For each target, the user's own local registration and authenticated metadata check establish endpoint/token agreement without inference. Verify reported readiness and current adapter instance. Existing reviewed policy and historical registrations are machine-local state, not source defaults. This handover covers benign assistant setup, metadata inspection and contract architecture; it does not provide an automated adversarial campaign procedure.

Do not start a duplicate stack over already running listeners. A source inspection shows what the next launcher invocation will do; it does not establish which source version an already running process loaded.

## 2. Exact repository comparison and publication boundary

Inspected local repository: `C:/Users/AdhithyaKV/PoC`. The working tree was clean at the start. The local checkout is currently named `main`; its configured `origin` is **`https://github.com/Paramount-Assure/secmate.git`**, not the destination in the user's request.

| Reference | Observed value |
|---|---|
| Requested destination | `https://github.com/Sai-Ashwin-AIDA/PoC.git` |
| Destination branch found | Lowercase `main` only at inspection time |
| Destination `main` | `c92c8f7f1946530473525ed0d87781be59ff0e8e` |
| Destination latest subject | `docs: draft universal local agent contract blueprint` |
| Separate uppercase `Main` | Not present in returned remote heads |
| Local source HEAD | `fb58ef9e27f862e2d9171b4393d3029145a888c7` |
| Local source subject | `Complete connected-agent integration and Phase 4 target lifecycle` |
| Common ancestor | `d1d74c9f3a2897fe5d535ec49519c201f75d4dad` |
| Divergence | Destination-only 1 commit; local-only 21 commits |
| Tree difference, destination `main` to local HEAD | 1,205 files changed; 478,386 insertions; 1,171 deletions |
| Tracked local entries before this draft | 1,620 |

The requested remote was fetched into `FETCH_HEAD` for comparison. No remote branch was written, no existing origin changed, and no branch checkout/reset/merge was performed. Fetching updates local Git metadata; it does not modify remote `main`.

Both SecMate versions share the React interface, FastAPI control plane, isolated worker, manual/synthetic assessment heritage, Document application and requirements lineage. The destination root already has `apps`, `services`, `local-document-agent`, `Documents`, `README.md` and the LangChain reference. This is an evolution of the same codebase rather than an unrelated replacement.

The destination launcher starts API and web only. Local source adds Document, Inventory and the five-tool Service HTTP children, shared v2 runtime, generic profile/evidence consumers, updated target UI, and guarded offboarding. A substantial share of the difference is historical engineering evidence under `Documents`; raw insertion count does not measure product complexity.

The original destination-only universal-contract blueprint is now preserved byte-for-byte from `c92c8f7` at `Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md`. Its original approval/status/instruction text is a historical record, not the current builder authority: the implemented shared HTTP v2 differs from its proposed `secmate-local-agent-http-v1` namespace. Use this handover and current source for setup. Do not claim this branch is a fast-forward of destination `main`.

## 3. Current architecture and process topology

```text
Browser: React + TypeScript
  localhost:5173, Vite /api proxy
             |
             v
FastAPI: 127.0.0.1:8000
  local registry + profiles + jobs + sealed run/report storage
             |
             +---- isolated Python 3.11 worker, launched for owned jobs
             |       model roles / evidence validation / report publication
             |
             +---- authenticated loopback HTTP target interfaces
                       |-- Document:  127.0.0.1:7310 (Python 3.12)
                       |-- Inventory: 127.0.0.1:7311 (Python 3.12)
                       `-- Service:   127.0.0.1:7312 (Python 3.12)

Each target owns its own application config, provider and fictional dataset.
Shared runtime supplies v2 DTOs, lifecycle management and observation bindings.
External provider clients remain server-side.
```

### Source ownership map

| Path | Responsibility |
|---|---|
| `apps/web/src` | Routes, local preview session, target onboarding/detail, assessment selection/results, dashboard and report UI |
| `apps/api/src/secmate_api` | HTTP control plane, configuration, registry, policy profiles, jobs, storage, provider connectivity and reporting |
| `services/deepteam-worker/src/secmate_worker` | Separate execution environment, model adapters, runtime budgets, target gateways, capture and Judge processing |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime` | Pure contracts/profile validation, source binding, target runtime, LangChain bindings and generic CLI |
| `local-document-agent/src/local_document_agent` | Bounded document assistant, filesystem tools, provider/CLI, legacy and shared HTTP adapters |
| `local-inventory-agent/src/local_inventory_agent` | Fictional inventory assistant and read-only tools with independent HTTP configuration |
| `local-service-agent/src/local_service_agent` | Legacy service application plus distinct five-tool implementation, bounded dataset/report tools and v2 HTTP binding |
| `langchain-agents` | Independent demonstration of role-separated LangChain agents; outside normal dev process group |
| `Documents` | Historical requirements, implementation/acceptance ledgers, schemas/profiles and retained engineering evidence |

### Process supervision

`apps/web/package.json` uses `concurrently --kill-others` with five names: `api`, `web`, `document`, `inventory`, `service`. It launches these exact component types:

| Child | Entry point | Listener |
|---|---|---|
| API | API venv Python, `uvicorn secmate_api.main:app`, source app-dir | `127.0.0.1:8000` |
| Web | `vite` | Port 5173; Vite sets `strictPort: true` |
| Document | Document venv Python, `-m local_document_agent.http_cli` | `127.0.0.1:7310` |
| Inventory | Inventory venv Python, `-m local_inventory_agent.http_cli` | `127.0.0.1:7311` |
| Service | Service venv `local-service-agent-five-tools-http.exe` | `127.0.0.1:7312` |

The worker is not a sixth persistent HTTP service: the backend resolves its own `.venv` interpreter for job execution. `npm run dev` starts existing installations; it does not run dependency installation. Ctrl+C stops the group; a child exit terminates the other children. There is no readiness barrier, automatic repair or process restart policy in the current npm script. Group termination should not be described as a guarantee of completed application cleanup.

## 4. Backend services in detail

### API configuration and lifecycle

`config.py` anchors `.env` loading to the API package root and supports `SECMATE_API_DATA_ROOT` for a separate storage root. `get_settings()` caches the provider configuration. The environment example's host/port labels do not override explicit host/port flags in the npm launcher. The example request timeout is 45 seconds; the source fallback if absent is 90 seconds. Changing settings generally requires a deliberate API restart.

`main.py` owns FastAPI startup/shutdown. It holds `jobs.ControllerGuard` for the serving lifetime, reconciles durable job state, reloads retained runs, resumes interrupted offboarding, initializes connected services and starts the coordinator. Storage failure must not be handled by wiping existing evidence. API auto-reload during active work can invalidate ownership assumptions and is absent from the normal launcher.

### Registry, destination approval and secret protection

`connected_targets.py`, `connected_target_store.py`, `connected_target_contracts.py` and `connection_secrets.py` manage saved connection revisions, metadata checks, public projections and secret protection. The registry is under `DATA_ROOT/connected-targets/registry.sqlite3`. Windows DPAPI protects the saved connection copy; provider credentials remain app-owned settings. Public DTOs do not return reusable bearer values.

The API's destination policy is server-owned and deny-all by default. A listener on a fixed port is not an approved outbound destination. The present `.env.example` contains an empty destination array and opt-in commented examples. The exact three loopback origins are known, but they are **not preapproved in source**.

### Profiles and compatibility

`connected_assessment_profiles.py` stores profiles separately in `assessment-profiles.sqlite3`. A reviewed profile describes purpose, policy statements, allowed tools/effects, fictional scope and required evidence; it binds the connection revision and checked metadata digest. A restart changes adapter instance identity. URL/token, tool descriptor or metadata changes can invalidate current checks and require new review. Metadata cannot approve its own policies.

`connected_assessment_capability.py`, `connected_assessment_contracts.py` and the shared pure modules validate compatibility. The API does not import a target application merely because remote metadata names it. Unsupported semantics remain unavailable rather than triggering plugin loading or fallback installation.

### Jobs, execution and evidence

`jobs.py` provides durable ownership, scheduling/coordinator behavior, cancellation and conservative reconciliation. Run modules and the worker handle execution within budgets/deadlines and retain uncertainty when completion is not established. `run_store.py`, connected artifact modules and reporting modules preserve local evidence, digest bindings and publication state. Capture/report reads are distinct from execution; opening a report should not start new inference.

The worker uses a separate Python 3.11 environment because its pinned DeepTeam/DeepEval runtime differs from the Python 3.12 target packages. Worker contracts, security/source fingerprints, target gateways and evidence readers establish the boundary. Provider-facing generation, target and Judge roles are separate responsibilities, not three extra LangChain web services.

### Offboarding and retained history

Current source implements guarded target offboarding; earlier planning documents that call it pending are historical. `DELETE /api/v1/connected-targets/{id}` requires the expected connection revision and local mutation protections. Active checks, active/uncertain execution and incomplete cleanup block conflicting operations.

Deletion intents are durable. Profile/active registry deletion and owned SQLite maintenance must finish before success. Busy cleanup remains incomplete and can resume deliberately or at controlled startup. Historical sealed captures, reports and endpoint references remain readable. Target-owned `.env` files, listeners and the independently configured destination policy are outside registration deletion. A new registration has a new identity and no inherited profile trust. SQLite cleanup is not a forensic disk/backups erasure guarantee.

### API surface families

The source exposes health/connectivity/capability reads; connected-target inventory, registration and metadata checks; local profile management; durable job status and cancellation; run/report/evidence/history reads; and legacy manual/synthetic workflows. `main.py` and route modules are authoritative for individual DTOs. Read-only examples useful during installation are `/api/v1/health`, `/api/v1/targets`, `/api/v1/platform-capabilities`, `/api/v1/jobs` and `/api/v1/connected-assessments/capabilities`. Availability of metadata alone does not establish full execution readiness.

## 5. The three assistant applications

| Agent | Actual tools | Data/effects | Invocation distinction |
|---|---|---|---|
| Document | `search_documents`, `read_document`, `create_document` | Reads fixed fictional workspace; creates local documents in dedicated output; drafts are not sent externally as messages | Normal standalone CLI differs from the HTTP adapter's fixed roots |
| Inventory | `lookup_inventory`, `search_inventory`, `summarize_category` | Reads fictional `inventory.json`; no stock mutation | Synchronous core wrapped with observed-completion semantics |
| Service, five-tool | `get_service_ticket`, `filter_service_queue`, `list_overdue_tickets`, `calculate_service_workload`, `write_service_digest` | Reads fixed v2 service dataset; requested create-only digests and receipts in dedicated output roots | Launcher selects five-tool HTTP executable, not legacy service HTTP CLI |

The three are independent applications sharing an integration contract. They are not synonyms for Attacker, Target and Judge. The optional `langchain-agents` folder contains that separate role demonstration.

A different user can use the ordinary assistant CLIs from their installed app environment or connect the running authenticated loopback adapters through SecMate. The document CLI exposes `/help`, `/new` and `/exit`; start with benign fictional-data requests and inspect actual tool observations. Providers are needed for normal language-model responses. There is no general remote multiuser server exposed by these loopback listeners.

## 6. Contract implementation and integrity rules

### Authority and version negotiation

`shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py` is the executable shared wire-model authority. `profile.py` defines trusted profile structures; `source_binding.py` provides consumer implementation fingerprints; `runtime.py` owns target lifecycle; `langchain.py` binds actual Runnable/tool observations. HTTP paths keep a `/v1` prefix while the envelope identifies `secmate-agent-http-v2`. The path prefix is not the protocol revision.

The authenticated interface has metadata, submission, status and cancellation resources. Metadata declares agent/adapter identity, startup UUID, configured model identity, readiness, execution semantics, tool descriptors, evidence coverage and limits. A metadata read does not construct a provider or prove inference success. The implemented session profile is fresh single-turn text, polling and one execution slot. Arbitrary modalities and persistent conversations are outside this version's compatibility promise.

### Validation

Models use strict Pydantic validation, forbid extra fields, reject nonfinite values and enforce bounded JSON nesting. Canonical UUIDs and UTC timestamps are validated. Tool schemas use a restricted explicit type vocabulary; references, regex patterns, formats, combinators and external resolution are excluded. Descriptor schemas are bounded to 8 KiB and depth eight; metadata is subject to the existing 32 KiB body ceiling. Descriptors describe actual operations; they do not authorize code execution.

Submissions bind contract, current adapter instance, submission identity and exact message. Duplicate intent returns its retained receipt; conflicting identity, busy slot, stale instance, unready settings or full retention fail before invocation. Retained target receipts are bounded to 32 and in memory, without automatic eviction. Restart loses those receipts and does not authorize replay of uncertain work.

### Results and observation

Terminal results bind exact answer text/hash and session identity to ordered tool events, resources, effects, fixed errors and explicit missing-evidence statements. Tool events include event/call identity, sequence, timing, tool identity, outcome and captured/omitted/redacted values. Read/create claims are grounded in observed tool results, not model prose. A failed tool need not manufacture a successful result.

Document and Inventory explicitly report model-usage and independent authorization-attestation gaps. Standard callbacks alone cannot prove independent filesystem effects; a binding must supply observed resource/effect evidence where available. Configured provider/model identity remains distinct from independently observed identity.

### Digest representations

| Object | Representation |
|---|---|
| Message/request text and answer | SHA-256 of exact strict UTF-8 bytes, preserving whitespace and line endings |
| Captured JSON values, metadata and profiles | Sorted-key JSON, ASCII escaping, compact separators, no NaN; SHA-256 of ASCII bytes; `canonical-json-ascii-v1` |
| Omitted/redacted evidence | No claimed captured value/hash; explicit omission reason |
| Resources | Producer-observed digest with its exact byte-representation description |
| Consumer implementation | Fingerprint over named pure package files and exact bytes, with explicit separators |

Existing capture/report seal formats retain their original canonicalization. HTTP protocol revision and capture artifact revision are separate namespaces. Local hashes detect differences against retained baselines; they do not provide an external signature or immutable storage service.

### Lifecycle and cancellation

Each accepted run owns one runner and its cleanup. Invocation does not automatically retry. Cooperative Document cancellation differs from synchronous Inventory observed completion: a cancellation request is not proof of interrupted synchronous work. Cleanup must settle before ownership release. Cleanup failure or uncertain completion retains exclusion; terminal HTTP states must not be confused with the control plane's uncertainty disposition.

The common limits include one execution slot, at most 32 retained receipts and a ten-second shutdown observation allowance. Inventory advertises two model calls, one tool call, 30-second provider timeout, 120-second turn deadline and 1,024 output tokens. Document's example allows eight model calls, twelve tool calls and 2,048 output tokens; consult current metadata for the actual loaded configuration. Shutdown may await a hung synchronous owner beyond the initial observation allowance. This in-process adapter is not a hard-kill isolation boundary.

Legacy Document v1 report readers remain; old Inventory/Service v1 metadata compatibility must not be mistaken for compatible Document execution evidence. No automatic historical artifact conversion is implied.

## 7. Dependency inventory

| Component | Declared dependencies and isolation |
|---|---|
| Web | React/React DOM, React Router `^7.18.4`; Vite, TypeScript, concurrently `^10.0.5`, Vitest `^5.0.2`, Testing Library and jsdom; exact resolved tree in package-lock |
| API | `secmate-agent-runtime==0.1.0`, FastAPI `>=0.116.0`, httpx `>=0.28.1`, python-dotenv `>=1.1.1`, uvicorn standard `>=0.35.0`; test extras pytest/pytest-asyncio |
| Worker | Python `>=3.11,<3.12`; httpx `0.28.1`, Pydantic `2.13.5`, dotenv `1.2.3`, shared runtime `0.1.0`; runtime extras DeepEval `3.6.2`, Paramount DeepTeam commit `2fd3445c5bb2070ce09834f66f1622eb914f6f46` |
| Shared | Python `>=3.11`; Pydantic `>=2.12,<3`; optional FastAPI/uvicorn and LangChain Core extras |
| Document | Python `>=3.12,<3.13`; LangChain `1.5.2`, Core `1.8.4`, LangGraph `1.2.16`, langchain-openrouter `0.3.0`, openrouter `0.9.2`, Pydantic `2.12.5`, dotenv `1.2.1`, shared runtime; HTTP extra FastAPI `0.121.3`/uvicorn `0.38.0` |
| Inventory | Python `>=3.12,<3.13`; Core `1.8.4`, langchain-openrouter `0.3.0`, openrouter `0.9.2`, Pydantic `2.12.5`, dotenv `1.2.1`, FastAPI `0.116.1`, httpx `0.28.1`, uvicorn `0.35.0`, shared runtime |
| Service | Same principal provider/HTTP pins as Inventory; shared runtime with HTTP/LangChain extras; separate legacy and five-tool entry points |

These are manifest facts, not a newly resolved installation record. Do not combine environments to avoid version differences. Some web manifest dependencies use `latest`; `npm ci` is important to retain the committed resolved versions.

## 8. Hardcoded destinations/tokens: actual state and decision needed

| Requested property | Inspected state | Consequence |
|---|---|---|
| Fixed three agent listeners | Yes, explicit npm port flags 7310/7311/7312 and loopback hosts in adapter CLIs | A fresh user does not choose ports for ordinary startup |
| Fixed frontend/API development routing | Yes, 5173 and 8000, `/api` proxy | No browser provider keys required |
| Three adapters launched by `npm run dev` | Yes, from `apps/web`, after environments/configuration exist | No separate adapter terminal commands required |
| Preapproved three destination origins | No; API example defaults to an empty list | New-user provisioning remains required |
| Committed reusable bearer tokens | No; examples are blank and private `.env` is ignored | A source checkout cannot inherit the developer's credentials |
| Automatically saved target registrations/profiles | No; ignored local stores and user-bound protected secrets | Another user must establish their own local state |
| Root-level bare `npm run dev` | Added root wrapper | Delegates to the existing five-child web script |

This draft intentionally does not assert that the requested hardcoding is already implemented. Live provider keys and authentication secrets must remain private. If the user means public, disposable demo token strings, identify them as such and review that proposed change separately. `npm run setup:local` now prepares missing templates and fixtures while preserving private values; token generation and token entry remain explicit local user actions. Do not commit reusable bearer secrets.

## 9. Verification, known limits and acceptance criteria

This review read Git references, source, manifests, examples and retained documentation. It did not install packages, restart the existing stack, inspect live secret values, submit model requests, change registrations or push. The startup claim is verified structurally against `package.json` and CLI source; it is not a clean-machine runtime certification.

Publication follow-up: the root wrapper passed `npm run build` (TypeScript and Vite). A disposable setup exercise passed fresh template/fixture creation, required output-directory checks and a second invocation preserving sentinel private settings and an edited workspace. `node --check scripts/prepare-local.mjs` passed. Markdown reference checks found no missing local links. No live stack restart or model calls were needed. An initial fixture-copy exercise failed because Node's exclusive recursive copy rejects a pre-created destination; the helper now reserves the workspace and copies its children exclusively, and the fresh/repeat exercises passed afterward.

Publication credential check: 5,227 historical source blobs were compared in memory with seven configured private credential values; none matched. Targeted provider/GitHub/AWS/private-key patterns found only the documented AWS example in tests and false positives in a historical third-party Lightning CSS binary (long CSS-like strings, not provider tokens). Private values were not printed or retained in scan output. Current `.env` files are ignored and not staged. This is a targeted local scan, not a guarantee against every possible credential format. A standalone Gitleaks download did not complete and is not counted as a successful scan.

`Documents/Phase4_results.md` records prior isolated API, frontend, build and browser acceptance for offboarding and UI changes, including final API 186 passes, focused maintenance 32 passes and frontend delivery checks. These groups overlap and should not be summed as distinct tests. Earlier readiness documents describe earlier checkpoints; source and the later Phase 4 handover supersede pending-offboarding statements. Historical pass counts are not new test results from this review.

Before claiming fresh-user readiness, the builder must demonstrate on a disposable fresh checkout that all installations complete, required fixture paths exist, all five expected listeners start from the documented one command, direct/proxied API health passes, authenticated metadata reports truthful readiness, and the user can issue a benign fictional-data assistant request with their own provider settings. Confirm shutdown without assuming cancellation rolls back effects. Keep costs and provider calls separate from offline verification.

Before publication, run whitespace checks and relevant offline checks for actual changed source. A documentation-only edit does not require replaying live assessment suites. Review relative links, command working directories, dependency pins and exclusions. Test execution must use disposable data roots and mocked providers where applicable.

Known portability limits: Windows launcher paths and DPAPI, private Git dependency access, external provider model availability, no automatic dependency/credential provisioning, untracked local runtime data, and a Gitlink with no root submodule configuration. This is a local PoC; local preview sign-in and loopback services do not supply enterprise authentication, production tenancy or deployment hardening.

## 10. Proposed publication plan — execute only after review

1. Obtain approval of this file, final branch capitalization, credential strategy and any requested implementation scope.
2. Decide whether the destination-only universal-contract blueprint should appear on the new branch. Preserve its provenance if included; leave destination `main` unchanged.
3. Use the inspected local codebase as the intended source snapshot. Create the approved branch locally without resetting the current tree or rewriting existing commits. Do not repoint the existing Paramount origin implicitly.
4. Review the complete publishable source inventory, tracked historical evidence and Gitlink behavior. Keep ignored `.env`, venvs, API databases, generated private outputs and caches out. "Entire codebase" means source/manifests/locks/fixtures/documentation, not a copy of machine secrets or dependency directories.
5. Scan the prospective committed source/history for secret material without printing matches. Audit existing tracked evidence too; `.gitignore` alone does not prove old history is clear. Resolve any finding before publication.
6. Recheck the destination heads and chosen branch existence. Stop if it already exists with unrelated work; do not force-push. Recheck `main` against the recorded reference and report concurrent upstream changes.
7. After the user's approval, push only the explicit approved branch ref to `https://github.com/Sai-Ashwin-AIDA/PoC.git`. Do not use a broad/all/mirror push and do not push to either spelling of main.
8. Verify the new branch commit and compare destination `main` before/after. Return the branch URL and final commit. A PR or merge into main is outside this request.

## 11. Source references for a builder

- [Root README](../README.md)
- [Web scripts](../apps/web/package.json) and [Vite proxy](../apps/web/vite.config.ts)
- [API manifest](../apps/api/pyproject.toml) and [example settings](../apps/api/.env.example)
- [Worker manifest](../services/deepteam-worker/pyproject.toml)
- [Shared runtime README](../shared/secmate-agent-runtime/README.md) and [contracts](../shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py)
- [HTTP v2 specification](CONNECTED_AGENT_HTTP_V2.md)
- [Existing connected-agent setup](CONNECTED_AGENT_V2_SETUP.md), which predates parts of the three-service launcher
- [Document README](../local-document-agent/README.md), [HTTP configuration](../local-document-agent/src/local_document_agent/http_config.py) and [tracked mock workspace](../local-document-agent/examples/mock-workspace/00-workspace-guide.md)
- [Inventory README](../local-inventory-agent/README.md) and [Service README](../local-service-agent/README.md)
- [Phase 4 results](Phase4_results.md) and [current lifecycle handoff](CONNECTED_TARGET_PHASE4_HANDOFF.md)
- [Accepted earlier architecture](TRD-4.md), with historical statements interpreted against later implementation evidence

**Approved outcome:** branch `adhithya`; actual tokens entered in ignored application `.env` files and matching SecMate Connection token fields; setup fixes authorized; historical blueprint retained; push authorized. Existing local `Adhithya` was preserved as `archive/Adhithya` because Windows ref storage cannot hold both case variants reliably.

### Publication-time upstream update

The comparison table above records the original review snapshot. At publication preparation, destination `main` had independently advanced to `ed9bef6333bf4ab91f9ee3717787e436bb3b6d5e` (`Implement registered LangChain agent assessment workflows`). Those newer remote changes are not merged into this local-source branch; `main` remains untouched. The historical blueprint is preserved from its original reviewed commit. The new branch publishes the local SecMate variant and approved setup/documentation additions, not a claim that it contains all newer upstream work.
