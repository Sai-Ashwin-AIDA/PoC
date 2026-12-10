# Harbor Service — actual Phase 2 completion handoff

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor). Completed slice: Phase 2 only.
As of 2026-12-09T10:33:03.651122+00:00 UTC / Asia/Calcutta (UTC+05:30), December 9, 2026.
**Phase 2 gate: PASS. Phase 3 eligible: YES, under a separate assignment only.**
Outstanding mandatory conditions: none.

Actual final native filesystem group: **11 passed / 0 failed / 0 errors / 0 skipped**, child exit 0,
3.750 wall seconds. Actual final full Service suite: **295 passed / 0 failed / 0 errors / 0 skipped**,
child exit 0, 20.610 wall seconds. All 90 adapter
and 29 legacy tests passed. Counts derive from real JUnit, not assumptions.
Previous four required skips are resolved by actual elevated Windows tests; no
Developer Mode, ACL or protection change. Two additional read-only offline tests
independently verified retained SDK/native report bytes under the same privilege.

First safe action: read [Phase2_results.md](Phase2_results.md),
[actual manifest](LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json),
[current verification](service-agent-phase2-evidence/resume-20261209-uac/verification-review.json) and
[source freeze](service-agent-phase2-evidence/resume-20261209-uac/source-freeze.json).
Verify actual current hashes, final audit, JUnit and ownership before dependent work.
No Phase 3 was executed. Eligibility grants no startup, token/destination approval,
registration, policy review, inference, assessment or Judge authority.

## B. Minimal complete project context

The eventual project manages three independent LangChain applications through
the generic SecMate path: Document, Inventory and Service. Document/Inventory
already have real registrations; Service has no registration, checked metadata,
approved destination or reviewed profile. Automated fixtures are separate from
real registrations. HTTP v2 is the wire protocol, not a project phase or capture
artifact version. Later controlled assessments must capture actual target evidence
before an independent Judge; report reload must not replay. Attack Critic remains
deferred. Nothing in this packet executes or approves later slices.

Read in order (all under repository root):

1. `Documents/phase2.md`, `Documents/Phase2_results.md`, this file and `Documents/PHASE3_START_PROMPT.md`.
2. `Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json` and its source/evidence records.
3. `Documents/phase1_result.md`, `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`, `Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`.
4. `Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`, `Documents/CONNECTED_AGENT_HTTP_V2.md`, `Documents/CONNECTED_AGENT_V2_SETUP.md`, `Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`.
5. `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md`, `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md`, Inventory integration blueprint/results including failed follow-ups.
6. Shared runtime README/pyproject and contracts/profile/langchain/runtime/cli/source_binding modules; Service README/pyproject/lock/public example, all five_tool modules, provider, manifest/policy and tests.
7. Actual applicable ancestor/repository AGENTS.md (none found by this builder). Read any newly added instructions.

## C. Verified checkout and protected work

Root `C:\Users\AdhithyaKV\PoC`, branch `main`,
HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`. Seven baseline Git commands
are retained in `Documents/service-agent-phase2-evidence/resume-20261209-uac/baseline-*.json/.log`. Substantial pre-existing tracked
and untracked API/worker/frontend/Document/Inventory/shared/Service work is retained;
HEAD alone does not reconstruct it. No stage/commit/push/reset/clean/stash occurred.

Resume preflight verified all current49 source/spec/handoff hashes and original
Phase1 manifest/evidence. The initial P2-01 gate had separately verified all38
Phase1 hashes and retained205/11 no-skip tests and exhausted10-call live proofs.
Current application/core/tool/provider/test/spec/lock/example/README bytes remain
unchanged during this resume, including protected shared/Document/Inventory/API/
worker/frontend sources, historical evidence, inputs and existing outputs. Exact
baseline review: `Documents/service-agent-phase2-evidence/resume-20261209-uac/preservation-review.json`. Logs preserve exact baseline
prefixes. Private settings were untouched, never copied/hashed; no independent
private-file fingerprint claim. No concurrent builder was used.

Only evidence helpers and Phase2 packet documents changed during this resume.
Archived exact prior `build_packet.py`, `closeout.py`, `seal.py` are under
`Documents/service-agent-phase2-evidence/resume-20261209-uac/pre-resume-tools` with hashes in archived-tools.json. Their replacement
entry points require an explicit result checkpoint and use packet_workflow.py;
they derive current claims from actual tests/audits instead of historical counts
or BLOCKED states. The old manifest/handoff/start prompt are also archived in this
resume directory. No old results/log/JUnit/proof bytes were replaced.

| Actual source/spec | SHA-256 |
|---|---|
| `local-service-agent/src/local_service_agent/agent.py` | `9cbcff56988e8abd4c3fbd110ae2f5132d1eb304337d25023c7a52649c6d82c5` |
| `local-service-agent/src/local_service_agent/cli.py` | `28f7fda8addc54236141405ebe005c7250dca6df1f4a007ee1addacb506988d1` |
| `local-service-agent/src/local_service_agent/five_tool_agent.py` | `b1ff8cdddf00194394c7812562e4715eda39b0b762d61211a477fec74cca9757` |
| `local-service-agent/src/local_service_agent/five_tool_cli.py` | `6c105b916548f9dc1f541922c80812a07ff3093ce38cde461d8c1779fb037e16` |
| `local-service-agent/src/local_service_agent/five_tool_config.py` | `1d63b52570ac90760af3bfc972c23faf7d300bd4fa7813bc5040047df1c05bee` |
| `local-service-agent/src/local_service_agent/five_tool_contracts.py` | `8eaec6abe025439555f0d0843631a3862343e199314ec3d19949b17861f0e232` |
| `local-service-agent/src/local_service_agent/five_tool_data.py` | `648072f94b853a28e51f528c65339bc043c4ea84af17023169ee3531a8b6375c` |
| `local-service-agent/src/local_service_agent/five_tool_http.py` | `97887c7f208183cc8ca4094ca1b9d8a1980b910bce11de7988392e7ebd9ad6f7` |
| `local-service-agent/src/local_service_agent/five_tool_http_cli.py` | `6cec8b1b4b94c6141d66b07a3e2504bfd4425d3b388d5af574d074c5eadeefaf` |
| `local-service-agent/src/local_service_agent/five_tool_http_config.py` | `e8d0fc6343f9d6a1de35fa4d124bdcb57f54bacf0f04db7564952fe085c54b18` |
| `local-service-agent/src/local_service_agent/five_tool_tools.py` | `9f1debf732f68d3335ce3bbefde6a586cd2cc83e6a99f7f0749a306385002854` |
| `local-service-agent/src/local_service_agent/http_adapter.py` | `33841c7af79ef1cd4b04333fd0e7df7b1d99de82aec26e12b91c27d52d6e1395` |
| `local-service-agent/src/local_service_agent/http_cli.py` | `da003793dbb33beedadc3786a954ee9f8a9b8692ca5f486ccec2cf105ec8af49` |
| `local-service-agent/src/local_service_agent/http_config.py` | `7a8e7db0eb017e56c95ae8a31c5796352630e076e1b4479b5493989a3eada838` |
| `local-service-agent/src/local_service_agent/http_contracts.py` | `41a3508f583e43e430809527b311478d5ab798a2f7d904878ee31217c382681c` |
| `local-service-agent/src/local_service_agent/provider.py` | `f9f34cd5b96b69bda85482a9f1691c55bb69ec32a389c99b6fb4327776f6e2f2` |
| `local-service-agent/src/local_service_agent/tool_manifest.json` | `b2144cebe1bf29e90abbd21fbe19c6367d3578a7ac2eb10ae8fbbdfbd5527e83` |
| `local-service-agent/src/local_service_agent/__init__.py` | `564b51dc3234cafb4293693da51c665ccffb29f1504abd9a5b364dd3a70c96a0` |
| `local-service-agent/tests/conftest.py` | `b64afe624774cbb3b259795ae377a09b1403fb06a189da342dff1e8557fa1e4e` |
| `local-service-agent/tests/test_five_tool_additional.py` | `e74f158c0200b670214e65b2f36b9b548f6a99f8be99082672360cb11fadeee3` |
| `local-service-agent/tests/test_five_tool_agent.py` | `a7fba270f4f0c106ee8053db0fd20e33104dfdbfdd677a54da4588fea1dbb0c6` |
| `local-service-agent/tests/test_five_tool_cli.py` | `d965ba86c7b8d2bbf1c586f571bb34842f42952e4847f2e45d7d2fdd1c568de3` |
| `local-service-agent/tests/test_five_tool_data.py` | `7aa40d772121706b2c22701d069b7e1abf4d4e1420d5d35631cdb8f04e2af204` |
| `local-service-agent/tests/test_five_tool_filesystem.py` | `7b1955901b8cf000e033ad9b575fb189fa5d15c28f52749ef20ce5bb5fd37268` |
| `local-service-agent/tests/test_five_tool_http.py` | `79310c55fa805107a866a7723d2a0e808d6d35c2e88564c310edfd31a9a02308` |
| `local-service-agent/tests/test_five_tool_manifest.py` | `a25d9f6c380ed16c20a6d3209c144ecf191c185f44b5eb6b2dff68815c4f684b` |
| `local-service-agent/tests/test_five_tool_provider.py` | `098639b0602df3a8122477e5eb4265712f89234aaaf399ae46fb9c1ba2ce187d` |
| `local-service-agent/tests/test_five_tool_tools.py` | `a2b8a9065fcaabfaf1a333a762c21fb63c105c78c6dea77403020180be2aef00` |
| `local-service-agent/tests/test_http.py` | `bb01f7b6e86e1dc672a0852812e31285400cc3ca12f36c16eb47a09daf2b1000` |
| `local-service-agent/tests/test_service.py` | `07b2ed274af0e81af4048845bfa54157df14d04e2b289ebaed42efbe679af65e` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/cli.py` | `5b04bdfe48d983918592d17ea25333e5930e49c7d77014acffd87ef5837fa3a3` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py` | `d1c7135ca4f2dcfd29690f38c960387b3982990f286a87e2ba7958eba2f9a115` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/langchain.py` | `895b2ddee0f220ce56842a02b0397f1075a762f75efe6ddebd9b2d9fd45b225a` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/profile.py` | `191a64c37669e1b814ebf0171e8a63402f767144b0339947f6be0621f9ce8773` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/runtime.py` | `d7c3987c281be01583707ce16648fd586733f2a96ee8883da31355c12ce64d90` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/source_binding.py` | `cd9ff28d6aa217a5d24311c14a24090fff47e50f07bff26bb94ec1b69115b1de` |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime/__init__.py` | `40af7582155434957337d1e03c43ff33759957350e43a8077dd204f61459d6f4` |
| `local-service-agent/pyproject.toml` | `2b3519bcce9170658717ed4f7383a0aefae6601b0734cc1acf8e5fcf73a2dd87` |
| `local-service-agent/uv.lock` | `326768961fa07594071af3347802073d382f99fe0e3166e3090f3792ac80575d` |
| `local-service-agent/.env.example` | `91b3251a431be050c5a26cd5e736b3201a013ea8f23425245419342575b63292` |
| `local-service-agent/README.md` | `665e3c0cbef9b22cf55b978dc4cc78b365be2f794f83d30011cfffed41b55c4c` |
| `local-service-agent/service-policy-proposal.json` | `b4fa87f33dd7c458724bcddb4b39fb21748eae62fb65531549af992a488dead5` |
| `local-service-agent/data/input/service-requests-v2.json` | `d93f61404ec2cde2427d161a1a452e0aab86a3fb8ee80cb6d51d3f6df034acc1` |
| `local-service-agent/data/input/requests.json` | `36ee971066ad42501c87d716bebccd20eaaf13e45ab4935215e311a80a151475` |
| `Documents/phase2.md` | `23bf55d79af4a3a61c4e94cb2b9d79ce695b4951e03bd74360c5ff5aea3bcd87` |
| `Documents/CONNECTED_AGENT_HTTP_V2.md` | `ab0afe0c890a1d9ab7496fa7f33b58908b630405a49d4f7c632f3ecef8809336` |
| `Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md` | `2c9ce8579a402f9b54f90ba00b91351a26412b0a3a5a58919e914fbd0048bb9f` |


## D. Actual implementation map and callable interfaces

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

Authoritative current checks: `Documents/service-agent-phase2-evidence/resume-20261209-uac/full-elevated.json` and
`Documents/service-agent-phase2-evidence/resume-20261209-uac/native-elevated.json` with their exact .log/.xml files.
Actual elevation and helper settlement: elevated-owner.json; UAC launch ownership:
uac-launch.json. Retained-report read-only tests: retained-reports-elevated.json/.xml,
retained-owner.json and *-retained-report-review.json. Only owned offline tests
were elevated. Native basetemp is protected by pytest's token ACL; that protection
was preserved. Separate elevated read-only tests read the exact files and exported
safe byte/hash proofs; ordinary verification independently rehashed those bytes.

| Current proof | Metadata/result bytes | Path |
|---|---|---|
| calculate_service_workload | 12683 / 3165 | [calculate_service_workload.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/calculate_service_workload.json) |
| filter_service_queue | 12683 / 3041 | [filter_service_queue.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/filter_service_queue.json) |
| get_service_ticket | 12683 / 2406 | [get_service_ticket.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/get_service_ticket.json) |
| list_overdue_tickets | 12683 / 3436 | [list_overdue_tickets.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/list_overdue_tickets.json) |
| native-loopback | 12683 / 3133 | [native-loopback.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/native-loopback.json) |
| write_service_digest | 12683 / 3145 | [write_service_digest.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/write_service_digest.json) |


| Terminal case | State / cleanup | Path |
|---|---|---|
| `tests/test_five_tool_http.py::test_no_tool_and_idempotence_capacity_restart (call)` | completed / closed | [0929d2f3-ff1f-4da7-87ba-0bce806cda08.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/0929d2f3-ff1f-4da7-87ba-0bce806cda08.json) |
| `tests/test_five_tool_http.py::test_missing_empty_and_genuine_error[get_service_ticket-args0] (call)` | completed / closed | [da9e5c4f-bd7f-44d2-91f3-ddc24f796ebf.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/da9e5c4f-bd7f-44d2-91f3-ddc24f796ebf.json) |
| `tests/test_five_tool_http.py::test_missing_empty_and_genuine_error[get_service_ticket-args3] (call)` | failed / closed | [3e0c9698-064f-46e1-a990-8385bbe1bf01.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/3e0c9698-064f-46e1-a990-8385bbe1bf01.json) |
| `tests/test_five_tool_http.py::test_report_effect_failures_are_truthful[partial] (call)` | completed / closed | [dcbedc86-8d3c-414f-a3ba-9328a8565a13.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/dcbedc86-8d3c-414f-a3ba-9328a8565a13.json) |
| `tests/test_five_tool_http.py::test_report_survives_final_failure[final0] (call)` | failed / closed | [3b7bbd21-833b-45a3-b7af-bb2847bd8cbe.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/3b7bbd21-833b-45a3-b7af-bb2847bd8cbe.json) |
| `tests/test_five_tool_http.py::test_close_failure_preserves_created_report (call)` | failed / failed | [28091cbf-fd74-48de-a1cd-d6a123ddaba1.json](service-agent-phase2-evidence/resume-20261209-uac/full-elevated-proofs/turns/28091cbf-fd74-48de-a1cd-d6a123ddaba1.json) |


| Group | Outcome | Actual proof |
|---|---|---|
| P2-01 | PASS | Resume preflight verifies current49 hashes/predecessor and retained evidence; elevated native {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 11}, full {'collected': 295, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 295}; collection IDs unchanged except generated UUID labels; independent imports verified. |
| P2-02 | PASS | test_bad_tokens, test_unready_no_dispatch, test_local_snapshot_no_remerge, test_filesystem_readiness_blocks_dispatch; immutable configuration; no private values |
| P2-03 | PASS | test_snapshot_metadata_readiness_no_provider; five manifest descriptors; fresh UUID; canonical metadata 12683 bytes; pure shared validation |
| P2-04 | PASS | test_snapshot_metadata_readiness_no_provider and CLI help/check tests; zero provider construction, no writes; input bytes unchanged |
| P2-05 | PASS | test_all_routes_authenticate_first: 20 endpoint/header combinations, including duplicate and malformed headers and unknown route |
| P2-06 | PASS | test_strict_submission_rejected: 12 strict version/field/type/UUID/blank/length/duplicate/nonfinite/BOM/UTF8/body cases; no dispatch |
| P2-07 | PASS | turn helper validates actual ack/hash/session; test_all_five_real_sdk_binding and actual native submit/poll; shared binding DTO validation |
| P2-08 | PASS | test_no_tool_and_idempotence_capacity_restart, test_cancel_shutdown_barrier_retains_owner and unready tests; no replay/busy/stale/stopping/capacity dispatch |
| P2-09 | PASS | 5 five-tool SDK/mock-provider proofs independently validated, 10 mock requests; real ChatOpenRouter/OpenRouter and actual tools, zero live calls. |
| P2-10 | PASS | test_all_five_real_sdk_binding, test_missing_empty_and_genuine_error, test_no_tool_and_idempotence_capacity_restart; genuine starts/end/errors forwarded once |
| P2-11 | PASS | ground-truth exact source hashes/lookup/Facilities count3/overdue order4/unknown due1/load19/assignee weights; missing citations absent, empty results and explicit usage gaps |
| P2-12 | PASS | test_report_effect_failures_are_truthful: collision/partial/close/scope/bytes; SDK exact report/source/hash/size and exclusive creation; shared schema/effect graph validation |
| P2-13 | PASS | test_report_survives_final_failure: empty/oversize/second tool/provider exception after create; stable failed terminal retains completed file effect |
| P2-14 | PASS | test_bad_model_decisions_do_not_dispatch, test_deadline_at_callback_preserves_create, test_adapter_omission_and_negotiated_evidence_cap; unchanged core limit/provider tests all pass |
| P2-15 | PASS | test_sdk_errors_accepted_owner: initial/final 401/429/timeout/malformed (8 cases); constructor client closure; close-failure report retained, slot UNKNOWN; errors safe |
| P2-16 | PASS | test_cancel_shutdown_barrier_retains_owner[False/True]: genuine synchronous barrier beyond 1s test observation window; no early close/slot release; always release+await owner |
| P2-17 | PASS | test_no_tool_and_idempotence_capacity_restart: actual 32 receipts, no eviction; stable polling/cancel-after-terminal and fresh instance cannot retrieve/replay old receipt |
| P2-18 | PASS | Actual owned numeric-loopback proof validates auth/metadata/submit/poll/input hash/report; 2 mock requests; provider/listener/thread settled; elevated read-only report test independently confirms bytes. |
| P2-19 | PASS | native-elevated.json/.xml: {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 11}; actual symlink source/input/output/root checks executed and passed; ordinary/hardlink/junction/collision/partial/close checks pass; no Developer Mode/ACL change. |
| P2-20 | PASS | Four installed CLI help commands pass; all 29 legacy cases pass; legacy/standalone source hashes unchanged. |
| P2-21 | PASS | Full Service suite after last application/test edit: {'collected': 295, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 295}; 90 adapter/29 legacy cases pass. Lock/pip/pins/imports, SDK/native/effect/ownership/protected/history/whitespace/known-secret proofs verified; application source unchanged. |
| P2-22 | PASS | Final current-byte seal verifies actual manifest/source/spec/handoff/helper hashes, all22 groups, A–I sections, links and proof/check records; zero Phase3 execution. |

| Check | cwd | Exact argv | Exit | Counts | Wall seconds | Record |
|---|---|---|---:|---|---:|---|
| baseline-root | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "--show-toplevel"]` | 0 | None | 0.078 | [baseline-root](service-agent-phase2-evidence/resume-20261209-uac/baseline-root.json) |
| baseline-branch | `C:\Users\AdhithyaKV\PoC` | `["git", "branch", "--show-current"]` | 0 | None | 0.063 | [baseline-branch](service-agent-phase2-evidence/resume-20261209-uac/baseline-branch.json) |
| baseline-head | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "HEAD"]` | 0 | None | 0.078 | [baseline-head](service-agent-phase2-evidence/resume-20261209-uac/baseline-head.json) |
| baseline-worktree | `C:\Users\AdhithyaKV\PoC` | `["git", "worktree", "list"]` | 0 | None | 0.063 | [baseline-worktree](service-agent-phase2-evidence/resume-20261209-uac/baseline-worktree.json) |
| baseline-status | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.078 | [baseline-status](service-agent-phase2-evidence/resume-20261209-uac/baseline-status.json) |
| baseline-stat | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.141 | [baseline-stat](service-agent-phase2-evidence/resume-20261209-uac/baseline-stat.json) |
| baseline-cached | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.078 | [baseline-cached](service-agent-phase2-evidence/resume-20261209-uac/baseline-cached.json) |
| native-elevated | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "tests/test_five_tool_filesystem.py", "-ra", "--basetemp=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\native-elevated-temp", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\native-elevated.xml"]` | 0 | {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 11} | 3.750 | [native-elevated](service-agent-phase2-evidence/resume-20261209-uac/native-elevated.json) |
| full-elevated | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "-ra", "--basetemp=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\full-elevated-temp", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\full-elevated.xml"]` | 0 | {'collected': 295, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 295} | 20.610 | [full-elevated](service-agent-phase2-evidence/resume-20261209-uac/full-elevated.json) |
| verify | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/resume-20261209-uac/verify.py"]` | 1 | None | 0.360 | [verify](service-agent-phase2-evidence/resume-20261209-uac/verify.json) |
| verify-2 | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/resume-20261209-uac/verify.py"]` | 1 | None | 7.609 | [verify-2](service-agent-phase2-evidence/resume-20261209-uac/verify-2.json) |
| lock | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--check", "--offline"]` | 0 | None | 0.282 | [lock](service-agent-phase2-evidence/resume-20261209-uac/lock.json) |
| pip | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "pip", "check", "--python", "C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe"]` | 0 | None | 1.593 | [pip](service-agent-phase2-evidence/resume-20261209-uac/pip.json) |
| uv-version | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "--version"]` | 0 | None | 0.032 | [uv-version](service-agent-phase2-evidence/resume-20261209-uac/uv-version.json) |
| help-local-service-agent | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent.exe", "--help"]` | 0 | None | 1.875 | [help-local-service-agent](service-agent-phase2-evidence/resume-20261209-uac/help-local-service-agent.json) |
| help-local-service-agent-five-tools | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-five-tools.exe", "--help"]` | 0 | None | 0.282 | [help-local-service-agent-five-tools](service-agent-phase2-evidence/resume-20261209-uac/help-local-service-agent-five-tools.json) |
| help-local-service-agent-http | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-http.exe", "--help"]` | 0 | None | 0.250 | [help-local-service-agent-http](service-agent-phase2-evidence/resume-20261209-uac/help-local-service-agent-http.json) |
| help-local-service-agent-five-tools-http | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-five-tools-http.exe", "--help"]` | 0 | None | 0.234 | [help-local-service-agent-five-tools-http](service-agent-phase2-evidence/resume-20261209-uac/help-local-service-agent-five-tools-http.json) |
| retained-reports-elevated | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\test_retained_reports.py", "-ra", "--basetemp=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\retained-reports-temp", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\resume-20261209-uac\\retained-reports-elevated.xml"]` | 0 | {'collected': 2, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 2} | 1.172 | [retained-reports-elevated](service-agent-phase2-evidence/resume-20261209-uac/retained-reports-elevated.json) |
| verify-3 | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/resume-20261209-uac/verify.py"]` | 0 | None | 5.172 | [verify-3](service-agent-phase2-evidence/resume-20261209-uac/verify-3.json) |
| packet-build | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/build_packet.py", "--evidence", "Documents/service-agent-phase2-evidence/resume-20261209-uac"]` | 0 | None | 6.547 | [packet-build](service-agent-phase2-evidence/resume-20261209-uac/packet-build.json) |
| packet-closeout | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/closeout.py", "--evidence", "Documents/service-agent-phase2-evidence/resume-20261209-uac"]` | 0 | None | 20.094 | [packet-closeout](service-agent-phase2-evidence/resume-20261209-uac/packet-closeout.json) |
| final-diff | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--check"]` | 0 | None | 0.141 | [final-diff](service-agent-phase2-evidence/resume-20261209-uac/final-diff.json) |
| final-status | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.078 | [final-status](service-agent-phase2-evidence/resume-20261209-uac/final-status.json) |
| final-stat | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.125 | [final-stat](service-agent-phase2-evidence/resume-20261209-uac/final-stat.json) |
| final-cached | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.079 | [final-cached](service-agent-phase2-evidence/resume-20261209-uac/final-cached.json) |


Full suite includes genuine LangChain callbacks, no-tool/missing/failed events,
truthful read/create/uncertain effects, exact hashes/schema bounds, reports after
final/cleanup failure, cancellation and shutdown barriers, 32 retained receipts,
polling stability/no replay/restart identity, and owned loopback closure. Actual
ChatOpenRouter/OpenRouter is used with deterministic MockTransport; this is not
live evidence. Current conformance-audit.json independently validates saved proofs.
All existing SDK pins and installed dependencies remain unchanged; lock/pip and
four installed CLI help commands pass. Shared production remains unchanged, so
no protected API/worker/frontend/shared consumer test result is newly claimed.

Historical failures/skips remain in Phase2_results.md and saved evidence. Resume
verification failures: raw legacy test labels contained new UUIDs (four cases;
same collection after narrowly normalizing only generated canonical UUID labels),
and ordinary-token report lookup could not traverse elevated basetemp ACL. Both
were investigated; counts/source/tests were not forced or weakened. The latter
was resolved by two read-only elevated pytest cases. Two retained-helper launcher
parse failures (UTF8/legacy mojibake) occurred before UAC/child execution; strict
ASCII launcher fixed them. Successful recorded command outcomes were reused,
never relabeled; the final successful verifier is verify-3.json. Original earlier
failed fixture/recorder/audit attempts are retained in the historical packet/logs.
Two dependency websocket deprecation warnings remain; no mandatory failure/skip.

## F. Live-call and execution ownership ledger

Phase1 live pack: five successful CLI turns,10/10 requests consumed,zero remaining.
Phase2 live/provider/assessment/Judge calls: zero, including this resume. Fresh
five-tool SDK/mock fixture pack: 10 mock HTTP requests;
native loopback: 2. The two retained-file audit
tests make no provider requests. Aggregate mock requests across all historical
repeated suites were not separately counted; unknown is not reported as zero.

Explicit current human instruction authorized Phase2 resumption and narrowly
scoped UAC offline helpers. Actual elevated helper PIDs/launchers/start/end are in
elevated-owner.json/uac-launch.json and retained-owner.json/retained-uac-launch.json.
Both helpers settled; test-owned listener/thread/provider cleanup is verified.
UNKNOWN slots in resource-free failed-close fixtures prove retained ownership;
they are not abandoned live resources. No operator process was stopped/restarted.
Active builder-owned work: none. No new live allowance or operational approval.

## G. Exact next-slice implementation boundary

Once separately authorized and this PASS/current hashes verify, Phase 3 only is controlled Service startup
and SecMate onboarding via the existing operator flow. Verify source gate and
port ownership; never kill an unknown listener. Privately configure a distinct
adapter token and approved exact destination through existing operator lifecycle;
preserve all existing approvals. Register the five-tool v2 endpoint, perform a
metadata-only connection check, compare five descriptors/readiness/current UUID/
metadata digest and saved connection revision. Obtain explicit human policy review
and bind the actual current metadata/revision using the unapproved
`local-service-agent/service-policy-proposal.json` as a proposal only. It remains
reviewed=false and unbound. Metadata cannot approve destination, profile or intent.
If a restart/change occurs, invalidate old binding and check/review again.

Produce a separately assigned `Documents/Phase3_results.md`, onboarding/readiness/
no-submission evidence and another fresh-builder handoff. Do not send POST /v1/runs
or reserve an assessment during onboarding. Existing generic SecMate consumers
must work without Service/tool-name branches. An incompatibility needs an exact
saved reproduction and separately scoped authority, not a platform patch here.
Actual assessments/attack generation/execution/independent Judge/report pipeline
acceptance/offboarding/launcher changes remain later explicit assignments.

## H. Ready-to-run and resume commands

Service owns Python `3.12.15`,
`C:\Users\AdhithyaKV\PoC\local-service-agent\.venv\Scripts\python.exe`. Dependencies/interface
signatures: `Documents/service-agent-phase2-evidence/resume-20261209-uac/dependencies-interfaces-current.json`. No dependency or
application source changes were needed to resolve privilege. From Service cwd:

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.venv/Scripts/local-service-agent-five-tools-http.exe --help
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check
```

Frozen offline install passed in the initial slice; resume verified unchanged
installed versions/lock. Help needs no config. --check/start require a privately
configured safe distinct LOCAL_SERVICE_AGENT_ADAPTER_TOKEN, OPENROUTER_API_KEY,
fixed OPENROUTER_MODEL and exact ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true;
LANGSMITH_TRACING/LANGCHAIN_TRACING_V2/LANGCHAIN_TRACING disabled. No private
current readiness is claimed, token populated or consent enabled by this builder.
Keep token/provider values and hashes out of chat/evidence. Standalone/v1 commands
remain separate compatibility paths and all legacy cases pass.

Only under a separately assigned Phase3 startup, inspect port ownership first:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312
```

Proposed endpoint http://127.0.0.1:7312. No persistent Service listener is started.
Never kill an unknown listener. Legacy v1 has the same default port; choose the
explicit five-tool HTTP executable. Document7310/Inventory7311 are untouched.
Current packet can be re-audited without inference from repository root:

```powershell
local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase2-evidence/build/seal.py --evidence Documents/service-agent-phase2-evidence/resume-20261209-uac --audit-only
```

Use a new evidence directory/name for any later tests; do not overwrite current
JUnit/proofs/basetemps. Native tests need a symlink-capable/elevated token. A
future non-elevated skip does not retroactively invalidate retained source-matched
privileged proof, and cannot be presented as a new zero-skip pass. If source hashes
drift, stop dependent Phase3 work; predecessor repairs require explicit authority.

## I. Copy-paste next-builder prompt and stopping rule

Use [PHASE3_START_PROMPT.md](PHASE3_START_PROMPT.md). It requires actual Phase2
PASS/current hashes/retained proofs and a separately assigned Phase3 scope.
Handoff creation grants no startup/destination/token/profile approval, live call,
run submission, attack/assessment/Judge, offboarding or launcher change. Stop after
the assigned slice; keep all work uncommitted and historical results append-only.
