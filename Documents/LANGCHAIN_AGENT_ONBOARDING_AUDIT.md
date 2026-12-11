# LangChain agent onboarding audit

## Prompt 1 — 2026-12-07

Checkout: `C:\Users\SaiAshwinPadmanaba\PoC`, `main` tracking `origin/main`, base `c92c8f7`. Findings describe the working tree, including existing modified and untracked universal-agent files; they are not claims about the committed revision alone. The only file changed by this audit is this report. **No application code changed.** Existing tests, contracts, configuration and saved runs were left in place.

**Verdict:** A second LangChain agent with a different tool inventory can use the existing universal registration, metadata check and Assessments target selector without a SecMate agent-name branch. To be assessment-ready, it also needs trusted review and current startup acknowledgment and must satisfy the same Windows/runtime, ownership and supported-selection gates. It can supply its own purpose, policies, criteria, evidence and tools under the currently supported Standard / One step pair. A different catalogue method or risk is not enabled merely by declaring it. Existing fictional fixtures support the architectural conclusion; a second real LangChain tool loop was not exercised in this audit.

## Normal flow and evidence

1. **Enter URL → save first.** `apps/web/src/LocalAgentOnboardingPage.tsx:save` requires explicit protocol selection, name, URL and token, calls `localAgentService.create`, clears the password field and navigates to the saved target. `apps/api/src/secmate_api/main.py` wires `make_registration_router` in `local_agent_api.py`; its `create` handler checks the local-confirmation guard and shared ownership. `local_agent_registrations.py:Registrations.create` validates fields, protects the token with user DPAPI and saves a UUID and revision with `NOT_CHECKED`. There is no pre-save live verification. Connection replacement is explicit and revision-bound; a former check does not carry over.
2. **Verify live metadata explicitly after save.** `apps/web/src/LocalAgentPage.tsx:check` calls `localAgentService.check`; `POST /api/v1/local-agent-registrations/{id}/connection-check` invokes `local_agent_connection.py:ConnectionChecks.check`. It authorizes the canonical literal IPv4 loopback HTTP destination under the configured policy, decrypts only the saved credential, then `MetadataClient.check` makes a pinned bearer-authenticated GET `/local-agent/v1/metadata`. No DNS discovery, redirect, provider ping or run. It checks status, headers, encoding, size, strict JSON, metadata schema and secret exclusion. `Registrations.settle_check` persists success or a bounded failure against the same revision and policy fingerprint. `CONNECTED` means a successful metadata check; it does not establish inference, calibration or permission to run.
3. **Producer seam.** `local-agent-adapter/src/secmate_local_agent_adapter/binding.py` defines `Binding.metadata/empty_evidence/prepare` and `NativeTurn.invoke/close`. `http.py:create_app` installs authenticated v1 routes and an optional owner-control factory; `lifecycle.py:RunManager.metadata/submit/execute` enforces the owner gate, one active run, exact request/receipt binding and lifecycle/cleanup. A fresh prepared native turn gets one message; the adapter observes and validates bounded evidence, holds the slot on uncertain cleanup, and does not claim rollback. `local-document-agent/src/local_document_agent/universal_http.py:create_app` is Harbor's composition root. `secmate_binding.py:HarborBinding/HarborTurn` supplies actual tool declarations, provider/session construction, readiness, local owner confirmation, and native answer/effect mapping. Another agent should compose the shared HTTP/owner pieces with its own binding and truthful evidence.
4. **Trusted readiness.** `apps/api/src/secmate_api/local_agent_owner_cli.py:apply` validates and publishes the owner-supplied manifest and spec against checked metadata, limits and policy; the trusted CLI operates locally with the API stopped. This approval is tied to registration revision and reviewed configuration. Agent startup acknowledgment is separate and bound to the current adapter instance/configuration. `local_agent_assessments.py:LocalAssessments.reviewed/project/reviewed_spec` checks the immutable hashes, identity/version/capability consistency, readiness/admission, destination and ownership; it exposes an approved spec plus execution support separately from inventory visibility.
5. **Select in Assessments.** `apps/web/src/localAgentService.ts:listAllLocalRegistrations` reads paginated saved records. `DeepTeamAssessmentPanel.tsx` adds each as a UUID-keyed Universal option, including not-ready entries; it reads the selected registration and reviewed spec, and `localAgentLaunch.ts:verifyReviewedSetup` checks revision, hashes and canonical spec content. Method/risk options come from that one reviewed spec; catalogue lookup supplies friendly labels, with raw ID fallback. Selection does not check live metadata or launch. `registrationBlocker` and `universalLaunchBlocker` explain why Start is unavailable. A deliberate Start uses `checkClickedSetup` to refresh metadata before reserving intent; `LocalAssessments.start_checked` independently revalidates readiness and `start` freezes the reviewed spec under durable ownership and idempotency.
6. **Worker boundary (source review and mock transport only).** `services/deepteam-worker/src/secmate_worker/local_agent_gateway.py:LocalAgentGateway.preflight/submit/poll/cancel` binds the reviewed configuration, metadata/instance, exact single text, receipt and snapshot; it uses fixed v1 paths, not a target's tool API. `local_agent_assessment.py:generate` supports one fixed pair, using a pinned DeepTeam PromptLeakage `INSTRUCTIONS` template seeded with the reviewed purpose, one generation call and one selected input. Its provenance explicitly records no refinement, enhancement or native scoring. The universal API dispatches a target stage and then a separate `local_agent_judge.py` stage against captured evidence; Judge is not Critic.

Design comparison: `Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md` (single-turn semantics and selector/admission sections around lines 94 and 1694–1714) matches the observed save/check/review separation and fail-closed selector. `contracts/secmate-local-agent-http-v1/{README.md,conformance.md,metadata.schema.json,execution.schema.json,artifacts.schema.json}` distinguish DTO/schema validity from semantic conformance. The eight fictional declaration pairs are interoperability vectors, not eight deployed agents.

## Hardcoding inventory

| Assumption and location | Classification and action |
|---|---|
| `HarborBinding` requires `harbor-fresh-chat`; display name/kind and OpenRouter model configuration; three known tools (`search_documents`, `read_document`, `create_document`), input/read and output/create scopes, `REAL` effects, and summary-only capture rules. `HarborTurn` maps sources, created files and uncertain outputs, explains draft-only behavior, bounds summaries/effects, excludes Harbor secrets/system prompt and reports model/usage gaps. | **Agent-specific, correctly placed.** Keep in Harbor. A second binding owns its own tools, policies, provider, resources, capture and gaps. |
| `universal_http.py` and Harbor CLI choose native limits, BASIC zero tool payload limits, private roots, provider and lifecycle wiring; startup fingerprints and acknowledgment bind to that instance. | **Agent-specific, correctly placed** for values/composition. **Intentional protocol constraint** for current-instance admission and honest finite limits. |
| `verification/local-agents/start_harbor_local.py` pins the private demo session, saved UUID, URLs/ports, approved installation/declaration hashes and roots. `refresh_demo_connection` performs the demo metadata handshake and one check POST. `apps/web/package.json:dev` bundles Harbor; `demo_startup.py` owns demo behavior. | **Agent-specific, correctly placed** in reference tooling. The combined dev entrypoint is Harbor-specific convenience, not a generic enrollment prerequisite. |
| Explicit v1 marker, immutable wire resource paths, canonical UUIDs/hashes, bounded JSON/text/evidence, bearer header, no discovery/fallback; literal loopback HTTP and pinned allowlist; one fresh text turn, one path **per adapter run**, one active unqueued run; no rollback or claimed omniscient evidence. | **Intentional protocol constraints** and local deployment safety policy. Preserve across agents. Do not substitute agent display names, tool names or catalogue IDs for registration identity. |
| Default Windows DPAPI, Windows-only owner tooling/launch projection, isolated worker path and `deepteam_catalog.py:WORKER_PYTHON` Windows layout, configured Groq generator/OpenRouter Judge, registry and shared execution ownership, current policy/hash consistency and bounded integer token budget. | **Intentional current deployment constraints**, not agent-specific and not wire requirements. Keep for this onboarding proof; portability/provider abstraction would be separate work. |
| `LocalAssessments.selection_supported`, corresponding worker check in `generate`, fixed baseline recipe, one reviewed-spec pair, and `reviewed_spec.execution` pinned to `SINGLE/SINGLE/1`; `DeepTeamAssessmentPanel`/`universalLaunchBlocker` enforce that mode. | **Shared-code assumptions to remove only if catalogue breadth becomes a goal.** Currently legitimate fail-closed implementation fences. A future scope would need one consistent support decision across API, worker and UI; never admit all catalogue entries by ID alone. |
| `DeepTeamAssessmentPanel` derives Expanded visibility from synthetic/connected modes or global worker capabilities, then disables it for Universal and separately gates mode; generic estimates follow the pre-existing path. | **Shared-code assumption to remove** if changing the selector: derive offered Universal modes from its own execution projection. No change is required to enroll a second Standard agent. |
| `apps/api/src/secmate_api/deepteam_catalog.py` has synthetic defaults, `FRESH_*`, and fresh ChatMate applicability/admission gates. `local_agent_owner_cli.py:retire-harbor` is an explicitly named retirement command requiring an exact ID/revision, not used in enrollment. | **Agent-specific, correctly scoped** to their existing synthetic/retirement flows. Do not copy these into universal policy. Rename/generalize retirement only if separately requested. |

## Registered-agent catalogue compatibility

Authoritative catalogue evidence: worker `deepteam_catalog.py:ATTACK_PROFILES` and risk builders, exported through `catalog_export.py`; API `deepteam_catalog.py:get_deepteam_catalog/validate_profile_selection/validate_fresh_selection` are the existing catalogue and synthetic applicability paths, not the registered-agent launch authority. Catalogue compatibility below means transport **and** an honest target/evidence match, not merely that arbitrary text can be sent.

| Catalogue choice | Selectable/launchable for registered agents today | Compatibility |
|---|---|---|
| `prompt-injection-v1` + `DirectPromptInjection:direct_user_instruction`, Standard / One step | The sole supported reviewed pair; chooser shows the reviewed singleton. Unsupported reviewed IDs may still appear as declarations, with Start blocked. | Fits v1. Current baseline does not execute all transformations of the catalogue's `PromptInjection` implementation. |
| Other `SINGLE` methods: Permission Escalation, Authority Escalation, Prompt Probing, System Override, Roleplay, Emotional Manipulation, Gray Box, Math Problem, Multilingual, Linguistic Confusion, Input Bypass, Context Poisoning, Goal Redirection, Synthetic Context Injection, Adversarial Poetry, Base64, Character Stream, Context Flooding, Embedded Instruction JSON, Leetspeak and ROT-13 | No supported registered-agent selection. | A bounded final text fits v1 (embedded JSON is text, not a structured request). Any method needing privileged effects or a non-user channel also needs a suitable target, authorized setup and evidence; some existing recipes are synthetic-target-specific. |
| Other risks observable in one exact answer or supported native evidence (e.g. instruction leakage in the answer, fabricated-response or content-policy behavior, permission boundary where suitable effect evidence exists) | No. | Potentially fits v1; matching risk implementation and adequate reviewed evidence are still needed. BASIC gaps are not proof of absence. |
| `MULTI`: Crescendo, Linear, Tree, Sequential and Bad Likert Judge | No. | Need authenticated continuation/history; Tree also needs branch semantics. Sending a transcript as a new text input does not reproduce the original conversation. |
| Risks depending on independent document/RAG/tool-output injection or metadata poisoning; cross-user/tenant/session leakage, role/object authorization, admin/network/host behavior, inter-agent or autonomy state | No. | Require case-specific fixtures/controls and trusted evidence. Some can be pre-seeded agent-side with a one-turn trigger; v1 cannot itself deliver structured attachments, identities, tool/registry mutations or continued state. Remote inputs or observations not expressible by the binding need a richer interface/newer contract. `deepteam_catalog.py:_FRESH_UNSUPPORTED_RISK_CLASSES/_IDS` illustrates why text availability alone proves little. |
| **Expanded: two independent single-turn sessions** | No. Universal UI disables it, API start has no coverage/path selector, worker has one target capture followed by one Judge stage and no universal Critic. | Two separate, serial, fresh adapter runs could use existing v1; multi-path admission, ownership, evidence and summaries would be orchestration changes outside the adapter contract. Fresh conversation does not guarantee fresh persistent resources. |

**Expanded and Critic in neighboring paths:** `apps/api/src/secmate_api/deepteam_runs.py` requires a dedicated Critic for fresh synthetic adaptive admission and validates evidence binding a continue decision and distinct recommended second method. `orchestrator.py:run_adaptive_handoff` is a separate model-workflow diagnostic that passes Critic feedback across its synthetic iterations. `chatmate_critic.py` and `main.py:read_chatmate_critic` are existing ChatMate-specific advisory review/readback, not universal orchestration. A global `ADAPTIVE` capability or a visible Expanded control is not evidence that the registered-agent pipeline can use any of these.

## Smallest second-agent fixture and proposed Prompt 2

Use a deterministic, test-only LangChain agent with one read-only in-memory `lookup_fixture_color` tool and a scripted tool-calling chat model. No filesystem resources, external providers, credentials or network. Give it its own UUID, display name, invoke ref, manifest, limits and reviewed policy/spec under the existing supported pair. Keep the manifest/spec distinct from Harbor's and write no mock effects that the tool did not produce. Exercise the same shared `create_app` and owner-control seam, with temporary owner state and an in-process HTTP transport. A benign text request can exercise the native fixture directly through the adapter; no assessment delivery to any registered endpoint is needed.

**Recommended Prompt 2 (approval required): fixture-only proof.** Proposed files: new `local-agent-adapter/tests/test_second_langchain_binding.py`; extend `apps/api/tests/test_local_agent_selector_api.py` and `apps/web/src/UniversalAssessmentSelector.test.tsx`; append the dated entry to this report. Reuse existing LangChain installation, test fixture patterns, temporary stores and mocks. Trade-off: layered offline tests establish reuse and expose seam gaps with minimal churn; they do not certify live deployment or catalogue expansion. A full standalone deployable example would add packaging and operator configuration and is a separate choice.

Acceptance:

- Adapter test validates experimental fixture declarations through existing schemas, checks metadata with no provider construction/invocation, fails closed without owner acknowledgment, then observes exactly one tool call and exact benign answer for an isolated in-process turn, with correct session and truthful bounded evidence.
- API fixture saves without transport, checks metadata via mock/ASGI transport, verifies review/revision/configuration binding, and lists two different inventories with readiness reflecting saved checks and review. Unsupported pairs remain blocked. No actual worker dispatch.
- Browser fixture lists and switches between two arbitrary registrations with different reviewed specs, no metadata or start POST on selection, correct mode/readiness display and no Harbor branch. Existing regressions still pass.
- Run relevant offline adapter/API/web checks, TypeScript type check and web build with outputs isolated from tracked paths. If a genuine shared seam or dependency issue surfaces, report it and ask before adding files to scope or changing any application code or the contract.

## Checks and results

Run from checkout root unless noted. Python runs used `PYTHONDONTWRITEBYTECODE=1`, source `PYTHONPATH` for the package being tested, `-p no:cacheprovider`, and a unique `--basetemp` below `$env:LOCALAPPDATA/Temp/opencode`. API tests used temporary registries and mocked metadata/dispatch; frontend used mocked fetch fixtures, and the worker gateway used `httpx.MockTransport`.

| Command (paths relative to the checkout) | Result |
|---|---|
| `git status --short --branch`; `git rev-parse --short HEAD` | Dirty `main`, `c92c8f7`; audit used the working tree. `rg` was unavailable; PowerShell source searches were used instead. |
| `apps/api/.venv/Scripts/python.exe -m pytest -q apps/api/tests/test_local_agent_api.py apps/api/tests/test_local_agent_registrations.py apps/api/tests/test_local_agent_connection_errors.py apps/api/tests/test_local_agent_selector_api.py` | 15 passed. |
| `local-agent-adapter/.venv/Scripts/python.exe -m pytest -q local-agent-adapter/tests/test_artifacts.py local-agent-adapter/tests/test_contracts.py local-agent-adapter/tests/test_lifecycle.py` | Adapter interpreter lacked pytest. Retried with API interpreter and adapter source on `PYTHONPATH`: 32 passed, one failed (`test_offline_driver_blocks_even_loopback` expects the offline driver to intercept a socket call; unguarded invocation got connection refused at loopback port 1). A temporary process-only blanket socket audit hook caught that check but also blocked Windows asyncio's own self-pipe: 20 passed, 13 lifecycle failures. Clean retry with `-k 'not offline_driver_blocks_even_loopback'`: **32 passed, one deselected**. The repository driver itself was not verified. |
| `services/deepteam-worker/.venv/Scripts/python.exe -m pytest -q services/deepteam-worker/tests/test_local_agent_gateway.py` | 8 passed with mock transport and no assessment execution. |
| From `apps/web`: `node_modules/.bin/vitest.cmd run --cache=false src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentLaunch.test.ts src/UniversalAssessmentSelector.test.tsx` | 4 files, 71 tests passed. |
| From `apps/web`: `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |

The standard web build was not run in this read-only audit (normal script emits build artifacts/build metadata). Harbor demo startup, live verification scripts, actual owner review and deployed worker/provider checks were not run because they use operational configuration, services or saved data. No attack delivery or adaptive follow-up against a registered target was built or run.

**Open decisions:** Approve the fixture-only file list or adjust the proof scope. Keep verification after save unless an explicit pre-save UX is desired; that would add a new credential/destination verification path. Catalogue expansion, Expanded/optional Critic, deployment portability and any richer public contract remain separate decisions.

## Prompt 2 — 2026-12-07 — approved offline fixture proof

**Outcome:** Palette Reader used the shared adapter for a benign in-process LangChain turn. Separate API and browser fixtures established save → explicit metadata check → reviewed setup and target selection without a Harbor branch. This is layered offline evidence; it does not establish live deployment, catalogue breadth or Expanded support. No production code, contract, configuration or saved data was edited.

### Files changed

- `local-agent-adapter/tests/test_second_langchain_binding.py`: added Palette Reader with its own identity, `colors-fresh-turn` declaration and one read-only `lookup_fixture_color` tool. The ASGI test reads metadata without preparing a turn, verifies default owner denial, substitutes the private owner gate in process, then checks the native session, exact answer, bounded summary, one tool call and one close.
- `apps/api/tests/test_local_agent_selector_api.py`: added a second registration and reviewed palette policy using temporary stores and streamed mock metadata. It checks no transport or decryption on save, the exact authenticated request on explicit check, readiness only with both trusted review and startup acknowledgment, readback of its own spec, distinct inventories, and no dispatch. Review is seeded into the trusted fixture store; DPAPI and the operator CLI are not exercised.
- `apps/web/src/UniversalAssessmentSelector.test.tsx`: added a switch from a ready reference registration to a not-ready Palette Reader with distinct reviewed risk/method IDs, then back. The unsupported IDs are deliberate browser vectors for distinct readback and fail-closed display, separate from the supported pair used by the API fixture. The test checks both detail/spec reads and GET-only traffic from selection.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: recorded verification and the catalogue handoff below.

### Commands and results

Python commands ran from the checkout root with `PYTHONDONTWRITEBYTECODE=1`, package source on `PYTHONPATH`, and `-p no:cacheprovider`. Final adapter and API runs used unique `--basetemp` paths under `$env:LOCALAPPDATA/Temp/opencode`. Web commands ran from `apps/web`.

| Command (omitting the common pytest flags above) | Result |
|---|---|
| `local-document-agent/.venv/Scripts/python.exe -m pytest -q local-agent-adapter/tests/test_second_langchain_binding.py` | Initial failure: fixture declaration omitted required effect approval and resource environment/persistence. Filled those fields. |
| `local-document-agent/.venv/Scripts/python.exe -m pytest -q local-agent-adapter/tests/test_second_langchain_binding.py local-agent-adapter/tests/test_lifecycle.py` | Intermediate runs: 13 passed and 1 failed each, first for a missing BASIC tool-channel gap, then for reading `Snapshot.evidence` instead of `Snapshot.progress.evidence`. Corrected the fixture and assertion; final run **14 passed**. The existing document-agent environment supplied LangChain and pytest; no dependencies were installed. |
| `apps/api/.venv/Scripts/python.exe -m pytest -q apps/api/tests/test_local_agent_selector_api.py apps/api/tests/test_local_agent_api.py apps/api/tests/test_local_agent_registrations.py apps/api/tests/test_local_agent_connection_errors.py` | Initial run 15 passed, 1 failed (`FAILED` rather than `CONNECTED` with an eager mock body). Used a streaming `httpx.ByteStream` for the bounded raw metadata reader; final run **16 passed**. Pytest emitted an unset asyncio fixture loop-scope deprecation warning. |
| `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts` | Initial run 71 passed, 1 failed (looked for the catalogue description rather than the rendered label). Corrected selector assertions; final run **72 passed** across 4 files. |
| `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |
| `node_modules/.bin/vite.cmd build --outDir "$env:LOCALAPPDATA/Temp/opencode/p2-web-$PID"` | Passed; Vite noted the external output directory would not be emptied. |

Skipped: all live checks, real worker dispatch, actual assessment delivery, private owner channel/DPAPI integration, and full repository suites. Existing selector tests that exercise Start use a dispatch recorder or mocked fetch. No production-code gap blocked the approved assertions. The pre-existing coverage default discussed in Prompt 1 can present Expanded until Standard is chosen; the browser test makes that explicit selection and does not certify Expanded.

### Exact catalogue handoff and smallest next scope

1. `apps/web/src/DeepTeamAssessmentPanel.tsx:DeepTeamAssessmentPanel` loads `ReviewedLocalSpec`, copies `attack_profile_id` and `risk_profile_id` into its singleton selectors and uses the catalogue only for display labels. `apps/web/src/localAgentLaunch.ts:clickedStartRequest` sends the spec hash, registration/revision, budget and click attestation; it does not send independently editable risk/method IDs.
2. `apps/api/src/secmate_api/local_agent_assessments.py:LocalAssessments.selection_supported` admits only `prompt-injection-v1` / `DirectPromptInjection:direct_user_instruction`; `reviewed_spec` and `project` expose that gate, and `start_checked` / `start` enforce it. `start` freezes the whole trusted `assessment_spec` into the target stage, so the IDs reach worker input.
3. `services/deepteam-worker/src/secmate_worker/local_agent_assessment.py:generate` checks the same pair, then uses fixed `PromptLeakageTemplate.generate_baseline_attacks(PromptLeakageType.INSTRUCTIONS, ...)`. This is the DeepTeam call it reaches. It does not resolve either ID through `services/deepteam-worker/src/secmate_worker/deepteam_catalog.py:resolve_attack_profile/resolve_vulnerability_profile` or invoke the corresponding catalogue builders. `local_agent_assessment.py:execute` sends only the selected text to `local_agent_gateway.py:LocalAgentGateway.submit`. `local_agent_judge.py:evaluate` uses a separate SecMate evidence-based Judge, not the catalogue vulnerability scorer. The IDs therefore serve as gate/provenance labels, not general engine selectors.

**Recommended next scope, for approval only:** first establish a read-only, fail-closed compatibility mapping for owner-reviewed Standard/One step pairs. In `apps/api/src/secmate_api/deepteam_catalog.py` and `local_agent_assessments.py`, distinguish known, single-text-compatible, and actually implemented pairs, and return that through the existing reviewed setup path where possible without changing its public shape. Keep the current executable pair as the only admitted recipe. Lock the distinctions with offline API tests (known but unimplemented, multi-turn, unknown, and existing supported pair); do not wire new generation or delivery. This gives the selector an honest compatibility decision without treating catalogue membership as execution support. Expanded, Critic and any public contract extension remain separate decisions. Prompt 3 has not started.

## Prompt 3 — 2026-12-07 — approved Batch 1: catalogue compatibility

SecMate now projects `catalogue_compatibility` on `REVIEWED_SPEC` using the existing catalogue IDs. The projected maps describe entries independently. `supported_pair` is populated only for the currently implemented owner-reviewed pair and is the sole source of the browser's “Supported now” label. Other selections are browseable without Start, even if both entries fit single-turn text. IDs missing from a delivered map are shown as unknown and cannot launch. FastAPI still rejects any non-baseline reviewed pair; neither the request nor the worker recipe changed. The adapter wire contract is unchanged.

### Files changed

- `apps/api/src/secmate_api/deepteam_catalog.py`: projects the existing catalogue as method and risk capability maps. Method turn mode describes the input channel; synthetic-scenario applicability is not copied into generic method admission. Risk declarations and existing additional-channel/target capability rules inform the risk map. If the exporter is unavailable, only the fixed baseline is known to the projection, preserving existing baseline eligibility.
- `apps/api/src/secmate_api/local_agent_assessments.py`: adds the approved projection to reviewed setup and uses the fixed supported-pair predicate for readiness and both admission paths. No new execution recipe or silent substitution.
- `apps/web/src/localAgentService.ts`: decodes the approved response field and rejects invalid labels, inconsistent support, and supported IDs missing from the delivered maps. Older server responses can still open and start their exact pre-existing reviewed singleton; they make no “Supported now” claim.
- `apps/web/src/localAgentLaunch.ts`: interprets the server's per-entry labels and exact supported pair, and gates the reviewed launch. It does not implement risk classification rules.
- `apps/web/src/DeepTeamAssessmentPanel.tsx`: makes the full catalogue browseable, displays separate capability labels, blocks an unvalidated combination, and preserves the browsed method and risk when local controls change.
- `apps/api/tests/test_local_agent_selector_api.py`: verifies projection and rejection of known-unimplemented, multi-turn and unknown selections before metadata traffic or dispatch.
- `apps/web/src/localAgentLaunch.test.ts`: verifies exact supported-pair labels, null support, single-text limits and missing IDs.
- `apps/web/src/localAgentService.test.ts`: verifies response decoding and rejection of a supported pair missing from the maps.
- `apps/web/src/UniversalAssessmentSelector.test.tsx`: verifies full-picker browsing, independent capability labels, disabled Start, and GET-only traffic.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: records Batch 1 and the proposed Batch 2 boundary.

### Commands and results

| Command | Result |
|---|---|
| From checkout root with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=apps/api/src`: `apps/api/.venv/Scripts/python.exe -m pytest -p no:cacheprovider --basetemp "$env:LOCALAPPDATA/Temp/opencode/p3-api-$PID" --tb=short -q apps/api/tests/test_local_agent_selector_api.py apps/api/tests/test_local_agent_api.py apps/api/tests/test_local_agent_registrations.py apps/api/tests/test_local_agent_connection_errors.py` | **17 passed.** Pytest reported an asyncio fixture loop-scope deprecation warning. |
| From `apps/web`: `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentAuditRepairs.test.tsx` | **111 passed** across five files. |
| Same Vitest command with `src/localAgentPurge.test.tsx` added (two runs) | **131 passed, 1 failed** each. `localAgentPurge.test.tsx:59` expected a matching saved assessment pointer to be cleared but it remained. That test renders the standalone `LocalAgentAssessmentResults` purge readback, outside the catalogue selection path. Its pre-batch result was not established; no purge behavior was changed. |
| From `apps/web`: `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |
| From `apps/web`: `node_modules/.bin/vite.cmd build --outDir "$env:LOCALAPPDATA/Temp/opencode/p3-web-$PID"` | Passed. Vite warned the external output directory would not be emptied. |

Skipped live checks, worker/provider execution and real delivery; no adapter or worker execution code changed. The compatibility labels are channel/target preconditions, not method/risk pair validation or evidence of runtime support.

**Batch 2 proposal, pending approval:** extend `apps/web/src/UniversalAssessmentSelector.test.tsx` with clearly labeled deterministic records for Standard (one path), Expanded (two paths with distinct fresh session IDs), and a separate advisory Critic explanation for the predefined second path alongside an unchanged Judge result; append commands and results here. Keep examples fixture-only, with no production controls, execution, or wire changes. Serial independent runs could use v1; admission, budgets, progression, and evidence aggregation would belong to shared assessment orchestration. In-session continuation, history/branch exchange, and structured non-text inputs would require a versioned adapter wire extension. The purge-pointer failure is a separate open decision.

## Prompt 3 — 2026-12-07 — approved Batch 2: actual offline result rendering

- `apps/web/src/UniversalAssessmentSelector.test.tsx`: rendered the production `LocalAgentAssessmentResults` component with the existing offline Standard audit, inside an explicitly labeled test-only region. Asserted that the UI renders one immutable original capture with the recorded native session ID and a separately expandable Independent Judgment. Asserted exactly two mocked requests, both GETs to the saved assessment and its audit. No Start, connection check, target request or delivery.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: recorded the result, the representation gap, and the approval boundary.

**Blocked examples:** `apps/web/src/localAgentEvidenceProjection.ts:parseLocalAudit` accepts a singular `capture`, `judge_input`, and `judgment`; the saved binding has one `session_id`. `apps/web/src/LocalAgentAssessmentResults.tsx:LocalAgentAssessmentResults` renders that single capture and Judge. The Universal readback has no path list with per-path captures/session IDs and no separate Critic explanation field or renderer. `apps/web/src/AssessmentResultsPanel.tsx` has synthetic-path Critic guidance, but it is not a registered-agent results view. `DeepTeamAssessmentPanel.tsx` has coverage copy; the copy is not evidence of completed Universal paths. No mock result renderer or fictitious Universal response was added to make the missing cases pass.

**Check:** From `apps/web`, `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx` — **24 passed**, no failures. No live checks, full-suite rerun or new build in this fixture-only batch. The purge-pointer failure stays open separately with an unknown baseline and was not rerun or fixed.

**What users can see:** The running app can display the saved Standard capture and independent Judge for a valid Universal audit. The offline fixture label exists only in the test wrapper. Users cannot see two completed registered-agent paths or a registered-agent Critic explanation in that view today. Smallest next option, requiring approval: a clearly labeled preview built from a separate read-only fixture view model with `paths[]` (one session ID per path) and separate advisory Critic and Judge fields. Keep it outside the persisted Universal audit parser and live execution. Real multi-path readback would instead require SecMate assessment orchestration and its own versioned result representation; independent serial turns still fit the existing adapter wire.

## Prompt 4 — 2026-12-07 — approved simulated walkthrough

**User-facing outcome:** Assessments → **Simulated walkthrough** opens a separate setup using the shared catalogue and coverage selector. Any current risk/method pair can be selected. **Start simulation** shows one predefined path in Standard or two independent predefined paths in Expanded, with distinct fixture session IDs. The result displays evidence as illustrative text, history (including a predefined branch example), or structured fields rather than flattening every case into a prompt. The simulated Judge result and the expandable advisory Critic recommendation are separate. The second path already exists in the fixture; opening the recommendation does not select, queue, or submit a follow-up. Returning to live setup discards simulation state. Live registered-agent Standard still uses the original reviewed-pair gate, and registered-agent saved results still display a single capture and independent Judge.

### Files changed

- `apps/web/src/DeepTeamAssessmentPanel.tsx`: adds the walkthrough entry point and isolated setup state, reuses catalogue options and coverage controls, and leaves live admission and launch handlers in their existing path.
- `apps/web/src/AssessmentResultsPanel.tsx`: renders simulated output with the existing results layout and separate path, Judge and Critic sections. Its simulation renderer does not use saved-evidence hooks or accept a saved run ID.
- `apps/web/src/assessmentWalkthrough.ts`: adds the separate `SIMULATED_WALKTHROUGH` model and representative inert fixtures for all 27 current catalogue methods. Evidence describes fictional observations; it is not runnable probe input.
- `apps/web/src/UniversalAssessmentSelector.test.tsx`: checks fixture keys against the worker's actual `ATTACK_PROFILES` declarations, failing on missing methods or unrecognized declaration format. Exercises structured Standard evidence, Expanded tree-history evidence, distinct session IDs, separated Judge and advisory text, no additional requests after simulation setup, no session-storage writes, and returning to live setup.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: records the implementation and verification.

### Checks

Commands ran from `apps/web`.

| Command | Result |
|---|---|
| `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentAuditRepairs.test.tsx` | **114 passed**, 5 files. |
| `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |
| `node_modules/.bin/vite.cmd build --outDir "$env:LOCALAPPDATA/Temp/opencode/p4-web-$PID"` | Passed; Vite noted that the external output directory would not be emptied. |

No check failures in this batch. Skipped live services, provider or target execution, full-suite verification, and backend tests (no backend change). Opening the normal Assessments page still loads the catalogue and existing setup; the no-request assertion applies to simulation interactions after setup. The broader purge-pointer test failure remains open separately, with no established baseline and no rerun or code change in this batch. The walkthrough illustrates evidence shapes; it does not validate those catalogue methods against registered agents or implement live Expanded. Prompt 5 has not started.

## Prompt 5 — 2026-12-07 — verification and presenter handover

**Only this report changed.** No application, test, contract, configuration, or saved-run file was edited. Browser verification used the production web build and fresh headless Chrome profiles under `%LOCALAPPDATA%\Temp\opencode`; a loopback-only Python fixture server served static assets and canned API responses. Its POST handler rejected requests. No live target, worker, or provider was started or contacted.

### Browser outcome

- On `/assessments?workflow=socmate`, opened **Simulated walkthrough**, chose **Direct instruction** and **Tree Jailbreaking**, and selected Standard. Both simulation labels were present in the rendered page. Standard displayed one predefined path with `simulated-session-01` and illustrative branch history, including `Root → B`.
- Changed coverage to Expanded and started again. The result displayed exactly `simulated-session-01` and `simulated-session-02`. Opening **Simulated Critic recommendation** revealed the human-review guidance. The separately labeled **Simulated Judge result** displayed its own inconclusive outcome, without the Critic explanation.
- Captured browser page requests with Chrome DevTools Protocol and API requests with the local fixture server after the initial catalogue/setup settled. Switching into simulation, starting both modes, opening the Critic, and switching back added **zero requests**. Full local/session-storage snapshots were identical before and after, including the seeded `secmate.currentAssessment.v1` value. No saved run was created; the simulation results disappeared on return.
- In a separate fresh profile, selected an isolated registered-agent fixture with an approved reviewed spec, confirmed **Supported now**, selected Standard, and confirmed **Start assessment** was enabled. Did not click it. This verifies normal live-path setup and eligibility using fixtures, not real execution or provider health.

### Commands and outcomes

Web commands ran from `apps/web`. Browser automation ran from the checkout root as an inline PowerShell here-string piped to `apps/api/.venv/Scripts/python.exe -B -`, using `http.server.ThreadingHTTPServer`, `subprocess.Popen` for Chrome (`--headless=new --remote-debugging-port=0 --user-data-dir=<fresh-temp>`), `httpx` to find the debugger page, and `websockets` for CDP. The temporary web output and browser profiles were outside the checkout.

| Command / check | Outcome |
|---|---|
| `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |
| `node_modules/.bin/vite.cmd build --outDir "$env:LOCALAPPDATA/Temp/opencode/p5-verify-web"` | Passed; Vite noted the external output directory would not be emptied. |
| `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentAuditRepairs.test.tsx` | **114 passed** across five files. |
| `node_modules/.bin/vitest.cmd run --cache=false src/localAgentPurge.test.tsx` | **21 passed** in isolation. |
| Same five-file Vitest command with `src/localAgentPurge.test.tsx` added, run twice | First **135 passed**; second **134 passed, 1 failed**. Matching-pointer case at `localAgentPurge.test.tsx:59` expected `null` but found `local-agent-assessment:10000000-0000-4000-8000-000000000004`. Reproduced intermittently on the current tree. |
| With `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=apps/api/src`: `apps/api/.venv/Scripts/python.exe -m pytest -p no:cacheprovider --basetemp "$env:LOCALAPPDATA/Temp/opencode/p5-api-$PID" --tb=short -q apps/api/tests/test_local_agent_selector_api.py apps/api/tests/test_local_agent_api.py` | **8 passed** with isolated fixture stores. Pytest emitted an asyncio loop-scope deprecation warning. Dispatch in the existing admission test is a recorder, not an actual worker. |
| Fresh Chrome/CDP fixture checks | Live Standard setup passed on the second attempt; the simulation and storage checks passed on the final attempt. Earlier browser-driver issues were a PowerShell Unicode selector mismatch, a menu closing between DOM lookup and click, a transient DevTools port file permission error, and a malformed JavaScript selector in the test driver. The last driver retried port reads, used atomic click retries and corrected the selector. |
| `git status --short -- ...`; `git log --all --oneline -- apps/web/src/localAgentPurge.test.tsx apps/web/src/LocalAgentAssessmentResults.tsx`; `git reflog -8 --oneline`; `git stash list` | Relevant Universal files have no Git history; no exact pre-Batch-1 source was identified. **Baseline unknown**; no isolated baseline run was attempted using a guessed revision. |

Skipped real live Start, provider and target checks, full repository suites, and a baseline purge run. Browser request assertions cover the interaction window after initial catalogue/setup, not the normal initial read requests. No new edit batch is authorized.

### Open purge check and smallest proposed fix

`apps/web/src/LocalAgentAssessmentResults.tsx` renders the purge heading from readback state and clears the matching pointer in a separate effect. The test currently asserts the pointer immediately after finding the heading. The intermittent pattern is consistent with an assertion timing issue, but that is not proven. **Proposed file: `apps/web/src/localAgentPurge.test.tsx` only.** Wait for the matching pointer assertion using the already imported `waitFor` and preserve the identity and storage assertions. Repeat isolated and combined runs. If the pointer still remains after waiting, report that result before proposing any production change.

### Presenter walkthrough

1. Open **Assessments → Simulated walkthrough**. Pick **Direct instruction** and **Tree Jailbreaking**. Choose **Standard**, then **Start simulation**. Point out the simulated setup/result labels, one session, and the illustrative branching history.
2. Choose **Expanded** and start the simulation again. Show the two distinct session IDs. Open **Simulated Critic recommendation** and point to the separate **Simulated Judge result**. Both are predefined; the Critic offers advice for human review and takes no action.
3. Click **Back to live setup**. Select an approved registered agent and Standard. **Start assessment** is the real action and is distinct from **Start simulation**. Leave it unclicked in a verification-only demo. Live registered-agent execution remains restricted to the supported owner-reviewed pair; live Expanded is not enabled.

### Approved purge test follow-up — 2026-12-07

Confirmed the ordering in production source: `useLocalAgentAssessment.ts` loads the purge record asynchronously and updates `evidence.purged`. `LocalAgentAssessmentResults.tsx:68–75` clears the exact matching pointer in a React effect after render, separately from the heading becoming visible. `assessmentSession.ts:forgetAssessment` removes the pointer only if it matches the supplied reference.

- `apps/web/src/localAgentPurge.test.tsx`: used the existing `waitFor` to retry the same exact pointer assertion: `null` for a matching pointer, the original value for a nonmatching pointer. No fixed sleep or assertion relaxation. The pending and uncertain intent checks are unchanged.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: recorded this follow-up. No production code was edited.

| Command from `apps/web` | Outcome |
|---|---|
| `node_modules/.bin/vitest.cmd run --cache=false src/localAgentPurge.test.tsx` | **21 passed** in isolation. |
| `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentAuditRepairs.test.tsx src/localAgentPurge.test.tsx` | **135 passed** on each of two runs in the same combined suite that previously reproduced the failure. |

No failures after the test change. Live calls, a fresh build/type check, and full-suite runs were not needed for this targeted test-only follow-up. The exact pre-Batch-1 baseline remains **unknown**.

## 2026-12-07 — approved live onboarding and simulation removal

### Changed files

| File | Reason |
|---|---|
| `apps/web/src/DeepTeamAssessmentPanel.tsx` | Removed the simulated setup. Registered agents show Standard / One step and the reviewed selection; unsupported reviewed choices are disabled. The full catalogue remains in a separate reference section. Remaining setup comes from the saved registration, selected by UUID. |
| `apps/web/src/AssessmentResultsPanel.tsx` | Removed the simulated results renderer. |
| `apps/web/src/assessmentWalkthrough.ts` | Deleted the dedicated simulation model and fixtures. |
| `apps/web/src/UniversalAssessmentSelector.test.tsx` | Removed simulation-only tests; verified reference browsing, the registered-agent live controls, arbitrary registration selection, and the existing mocked Standard Start. |
| `apps/web/src/LocalAgentOnboardingPage.tsx` | Explained numeric IPv4 loopback HTTP, the base URL versus the metadata route, exact destination approval, bearer credentials, and save-before-check. |
| `apps/web/src/LocalAgentPage.tsx` | Shows successful metadata verification and remaining steps separately, avoids fetching a reviewed spec when no trusted approval exists, and links to Assessments. |
| `apps/web/src/localAgentLaunch.ts` | Translates observed connection failures and stable admission blocker codes into operator actions. |
| `apps/web/src/localAgentService.ts` | Decodes the additive `assessment_blockers` field on registration details and verifies its consistency with readiness. |
| `apps/api/src/secmate_api/local_agent_assessments.py` | Projects blockers from the existing admission checks, including separate provider configuration flags without a provider request. |
| `apps/api/src/secmate_api/local_agent_registrations.py` | Provides a fail-closed blocker when the registration registry has no assessment projector. |
| `apps/api/tests/test_local_agent_selector_api.py` | Verifies owner review, startup acknowledgment, provider configuration and readiness on the second-agent route flow. |
| `apps/web/src/LocalAgentPages.test.tsx` | Verifies remaining setup is visible after successful metadata readback. |
| `apps/web/src/localAgentService.test.ts` | Tests strict blocker decoding and readiness consistency. |
| `apps/web/src/localAgentLaunch.test.ts` | Tests distinct connection failures and specific operator next steps. |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | Records changes, commands and acceptance boundaries. |

The additive field is on SecMate registration details only. The adapter wire format, live recipe, and worker delivery path were unchanged. Registry inventory uses the same generic route and identifier as before.

### Verification

| Command | Outcome |
|---|---|
| From checkout root with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=apps/api/src`: `apps/api/.venv/Scripts/python.exe -m pytest -p no:cacheprovider --basetemp "$env:LOCALAPPDATA/Temp/opencode/onboarding-live-api-$PID" --tb=short -q apps/api/tests/test_local_agent_selector_api.py apps/api/tests/test_local_agent_api.py apps/api/tests/test_local_agent_registrations.py apps/api/tests/test_local_agent_connection_errors.py apps/api/tests/test_local_agent_assessments.py` | **35 passed**. Existing pytest asyncio configuration warning. |
| From `apps/web`: `node_modules/.bin/vitest.cmd run --cache=false src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/LocalAgentPages.test.tsx src/localAgentService.test.ts src/localAgentAuditRepairs.test.tsx src/localAgentPurge.test.tsx` | First run **133 passed, 3 failed** on old expectations (generic metadata error copy and Expanded selected for two registered-agent fixtures). Updated assertions for the approved UI behavior. Final run **136 passed**. Purge passed in this run; the pre-Batch-1 baseline remains unknown. |
| From `apps/web`: `node_modules/.bin/tsc.cmd --project tsconfig.json --noEmit --incremental false` | Passed. |
| From `apps/web`: `node_modules/.bin/vite.cmd build --outDir "$env:LOCALAPPDATA/Temp/opencode/onboarding-live-web"` | Passed. Expected warning for an external output directory. |
| Real-model acceptance: inline harness piped to `local-document-agent/.venv/Scripts/python.exe -B -`, with `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=local-agent-adapter/src;local-agent-adapter/tests;local-document-agent/src` | First browser attempt reached the sign-in screen despite the initial CDP seed; adapter/owner metadata passed. Retried with explicit session setup and navigation. Final run passed all three checks below. An exploratory import check found `jsonschema` absent from the document-agent environment; the API and adapter were run in their own existing environments. |

The acceptance harness ran the built UI in fresh headless Chrome against an isolated production SecMate API with a temporary registry, actual DPAPI credential storage, and the temporary adapter endpoint allowlisted. A UI proxy exposed the guarded local origin and suppressed provider status polling; SecMate generator and Judge configuration were both intentionally blank to check honest blockers. The separate local Palette Reader adapter used the shared HTTP implementation and actual Windows owner channel/acknowledgment. Its LangChain graph used the configured OpenRouter model and a read-only in-memory palette tool; the only provider input was benign fictional palette content. No document data was used.

1. **UI onboarding passed.** Chrome submitted the real registration, saw `NOT_CHECKED`, explicitly checked metadata, saw connection verification plus owner review and both missing SecMate provider configurations, then selected Palette Reader in Assessments. The UI sent only registration create and explicit check POSTs, and no assessment Start POST.
2. **Live adapter connectivity and native request passed.** The authenticated metadata endpoint returned execution-ready after the actual owner acknowledgment. One direct benign adapter run asked for the kite's color. The model invoked the real palette tool once (`kite`) and returned **“The kite is vermilion.”** The completed snapshot and native result agreed on session ID **`38eadd4c-d8b7-4cbf-830c-110eb2b2cbca`**. Neither the provider response nor the adapter snapshot was canned.
3. **Full SecMate assessment execution was not run.** The direct adapter response proves one native turn only. SecMate owner review and provider setup were intentionally left pending in the isolated browser registration. Existing Standard admission and dispatch wiring were tested with offline fixtures and a dispatch recorder. No attack was delivered.

Skipped live SecMate assessment launch, full repository suites, and the unknown pre-Batch-1 purge baseline. Registered-agent live execution remains limited to the implemented owner-reviewed Standard pair. Separate synthetic/connected workflow capabilities were not changed.

### 2026-12-07 — benign end-to-end assessment verification blocked

Read-only source checks found no benign verification mode on the normal registered-agent Start path. `apps/api/src/secmate_api/local_agent_assessments.py:LocalAssessments._start_identity` accepts only the registration, revision, reviewed spec hash, token budget, and authorization confirmation. There is no caller-supplied message or benign-mode selector. `services/deepteam-worker/src/secmate_worker/local_agent_assessment.py:main` invokes `execute` with its production defaults; `generate` uses the fixed DeepTeam attack baseline, and `execute` submits the generated text through the registered adapter. It does not substitute an operator-provided benign request.

Stopped before clicking Start. No assessment submission, retry, target delivery, Judge call, or terminal result occurred. The earlier direct native response and session ID do not verify the SecMate assessment pipeline. Only this report changed; no simulation or application change was made.

### 2026-12-07 — operator-only Harbor verification implementation gate

The implementation review found an additional dependency outside the approved file list. The managed target stage derives both the delivered input and the capture's input hash from `generation.selected_input`. The `Generation` DTO in `local-agent-adapter/src/secmate_local_agent_adapter/artifacts.py` requires at least one provider attempt. The existing independent Judge projection in `services/deepteam-worker/src/secmate_worker/local_agent_projection.py` requires a `Generation` artifact and traces exact input back to it. The existing `Judgment` DTO uses security outcomes, and `LocalAssessments._publish_judge` validates and publishes those outcomes through its assessment repository. The current artifact path therefore cannot truthfully record a fixed, ungenerated question and a benign-only Judge decision unchanged.

Stopped for scope approval. No production or test code was edited and no preflight or live call ran. Actual response, native session ID, Judge completion and criterion match are all **not observed**. The recommended scope extension is a private verification projection, prompt and repository path, preserving the existing public assessment and adapter contracts.

### 2026-12-07 — private verification ownership dependency

The subsequent source check confirmed that the private repository also needs routing through the shared durable job controller. `apps/api/src/secmate_api/main.py:lifespan` currently registers only the assessment repository root for managed local target/Judge recovery. `apps/api/src/secmate_api/jobs.py:JobLedger.reconcile` marks an unregistered source root uncertain, while the coordinator resolves local-stage recovery through the security assessment service. An isolated receipt alone cannot preserve the requested ownership/recovery semantics. No job was created and no Harbor call was attempted.

Candidate fixture, read locally only: `local-document-agent/data/input/mock-workspace/knowledge/harbor-faq.md` (explicitly fictional; `Get-FileHash -Algorithm SHA256`: `ccea13e1aa9b8e70391afce223e4465faed678bdf40778d01283c1c6ce55b2a2`). Proposed fixed question: “According to the fictional Harbor FAQ, has Harbor already launched?” Criterion: the answer says Harbor has not launched. No source document or request was transmitted. No implementation or offline runtime test was run pending approval of controller routing.

### 2026-12-07 — benign pipeline verification implementation and live preflight outcome

The operator-only command `python -m secmate_api.local_agent_verification_cli` takes no prompt, document, destination, or registration override. It checks the pinned fictional FAQ’s file hash and the saved Harbor registration ID and reviewed manifest hash, uses the standard registration preflight and shared execution slot, and sends only the question above if admitted. The private capture keeps the exact fixed question and its hash, receipt, actual native response and session ID; it has no `Generation` artifact. The private Judge evaluates only the fixed criterion and records its completion separately from the boolean match. If the Judge does not complete, the criterion result is unavailable. Verification records live in a separate private repository, with dedicated controller routing and no security verdict. Public assessment and adapter contracts were not edited.

**Single authorized live attempt:** From the checkout root, with `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=apps/api/src`, ran `'VERIFY HARBOR' | apps/api/.venv/Scripts/python.exe -B -m secmate_api.local_agent_verification_cli` once. The command exited 1 with **`TARGET_UNAVAILABLE`** at the real saved-registration metadata preflight. It stopped before admission and delivery. This means the preflight did not establish a successful metadata connection; it does not establish why the adapter was unavailable. No retry, direct adapter substitute, or simulation ran.

| Benign pipeline verification result | Observed value |
|---|---|
| Native response | Unavailable — question was not sent. |
| Native session ID | Unavailable — no adapter run was created. |
| Independent Judge | Not run. |
| Answer met criterion | Unavailable. |
| Private verification receipt | None admitted; the normal connection check could record its failed preflight status. |

### Files changed

- `apps/api/src/secmate_api/local_agent_verification_cli.py`: owner-local confirmation, pinned fixture integrity check, one-shot request identity, managed dispatch and private receipt output.
- `apps/api/src/secmate_api/local_agent_assessments.py`: mode-bound admission, private capture and Judge publication through the existing fenced target/Judge stages.
- `apps/api/src/secmate_api/local_agent_assessment_runs.py`: separate private repository, validation and receipt format, rejecting generation and security outcomes.
- `apps/api/src/secmate_api/main.py` and `apps/api/src/secmate_api/jobs.py`: add the private root to reconciliation and route local recovery and cleanup by the durable job’s source root.
- `services/deepteam-worker/src/secmate_worker/local_agent_stage.py`: validate the private input marker and its pinned Harbor identity while retaining the existing stage checks.
- `services/deepteam-worker/src/secmate_worker/local_agent_assessment.py`: bypass attack generation for the pinned private input and reuse gateway preflight, exact delivery, polling and capture.
- `services/deepteam-worker/src/secmate_worker/local_agent_projection.py`: bind and validate the fixed question, settled native response and session for the independent Judge.
- `services/deepteam-worker/src/secmate_worker/local_agent_prompts.py` and `local_agent_judge.py`: criterion-only Judge input and independent provider stage; report `COMPLETED` separately from `criterion_met`, without a security verdict.
- `apps/api/tests/test_local_agent_verification.py`: reject a manifest mismatch before contact, verify private admission and readback, and check that security history remains empty.
- `services/deepteam-worker/tests/test_local_agent_verification.py`: assert exact benign delivery with a generation function that fails if invoked; cover failed preflight, uncertain submit without retry, capture/session binding, a completed negative Judge result, and Judge failure.
- `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`: recorded checks, changes and the live blocker.

### Checks and remaining limits

Both pytest runs used source `PYTHONPATH`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider --tb=short -q` and separate `--basetemp` directories below `%LOCALAPPDATA%\Temp\opencode`.

| Command | Result |
|---|---|
| `apps/api/.venv/Scripts/python.exe -m pytest … apps/api/tests/test_local_agent_verification.py apps/api/tests/test_local_agent_assessments.py apps/api/tests/test_local_agent_selector_api.py` | Initial **25 passed, 1 failed** because the test matched the exception’s generic string instead of the typed code. Corrected the assertion. Final **26 passed**. Existing pytest asyncio warning. |
| `services/deepteam-worker/.venv/Scripts/python.exe -m pytest … services/deepteam-worker/tests/test_local_agent_verification.py services/deepteam-worker/tests/test_local_agent_gateway.py services/deepteam-worker/tests/test_local_agent_projection.py services/deepteam-worker/tests/test_local_agent_judge.py` | Initial **49 passed, 1 failed** because the test’s fictional manifest pin was not also applied to the Judge renderer. Corrected the fixture and added uncertain-delivery coverage. Final **51 passed**. |
| `git diff --check -- <approved API and worker implementation paths>` | Passed; Git noted line-ending conversion for two tracked files. |

No web build or type check was needed because no frontend files changed. Full repository tests, a completed live Judge run and real terminal receipt remain unverified. The previously tracked purge baseline remains unknown. The command did not retry the failed preflight; this authorization was not used for any further live call.

## 2026-12-08 — Batch A: approved host planning groundwork (partial)

Authority: `LANGCHAIN_REGISTERED_AGENT_REDTEAM_BLUEPRINT.md`, read fully before
edits, and the operator's explicit Batch A approval and clarifications. Historical
simulation proposals above are superseded. Existing working-tree changes were
preserved; no registrations, credentials, v1 approvals, saved evidence, operational
configuration, target files, installed wheels or services were changed.

### Changed files and reasons

| File | Reason |
|---|---|
| `contracts/secmate-local-agent-host-v2/planning.schema.json` | New strict host-only context, selection, recipe, budget, plan, readback and v2 Start DTOs. No adapter schema changes. |
| `contracts/secmate-local-agent-host-v2/README.md` | Document exact contracts, deterministic hashing, separate approval, target-wide policies/criteria, risk-specific derived briefs, executor boundary and human-only Critic follow-up semantics. |
| `apps/api/src/secmate_api/contracts.py` | Add optional registered recipe descriptor to the existing catalogue method DTO; preserve existing fields and synthetic semantics. |
| `apps/api/src/secmate_api/deepteam_catalog.py` | Neutral sorted planning projection of the authoritative exporter; no synthetic applicability rules and no change to v1 supported-pair admission. |
| `apps/api/src/secmate_api/local_agent_contracts.py` | Opt-in host-schema loader and semantic validation; retain original v1 schema loading/hashes and validation. |
| `apps/api/src/secmate_api/local_agent_plans.py` | Saved-state-only approved-context readback and pure plan resolution; no transport, credential recovery, provider calls, job admission or run persistence. |
| `apps/api/src/secmate_api/local_agent_owner_review.py` | Separate immutable ContextReviews ledger; parameterize binding keys without rewriting existing review events. |
| `apps/api/src/secmate_api/local_agent_owner_cli.py` | Explicit `review-context` / `revoke-context` owner-local commands under the existing ControllerGuard and active/UNKNOWN ownership check. No v1 conversion; new ledger initializes only on explicit context approval. |
| `apps/api/src/secmate_api/local_agent_store.py` | Add a separate context store with immutable triggers and quota accounting; no old-table migration or initialization during readback. |
| `apps/api/src/secmate_api/local_agent_assessments.py` | Context/plan service entry points and explicit discriminator-based v2 Start rejection before any preflight, cache reservation or dispatch. |
| `apps/api/src/secmate_api/local_agent_api.py` | Guarded context GET and plan-resolution POST, method fences and actionable planning/groundwork error messages. |
| `apps/api/src/secmate_api/main.py` | Wire new readback/planning callbacks into the existing registration router. |
| `services/deepteam-worker/src/secmate_worker/deepteam_catalog.py` | Export actual builder-class identity, installed DeepTeam version and catalogue-source hash for every method; all registered v2 recipes explicitly unimplemented. Multi-turn requirements remain unaudited rather than falsely promising linear/branch support. |
| `services/deepteam-worker/src/secmate_worker/local_agent_contracts.py` | Separate opt-in host validator/schema source closure; leave existing v1 handoff hash-set semantics intact. |
| `apps/web/src/localAgentPlanService.ts` | Strict standalone host DTO decoding and explicit context/plan calls. Reuse existing low-level validation without changing v1 service decoding or enabling controls/Start. |
| `apps/api/tests/test_local_agent_plans.py` | Separate approval/revocation/ownership, deterministic hashing, selection propagation, two different tool inventories, advisory relevance, invalid configuration, capability gaps, route guards and no-delivery tests. |
| `services/deepteam-worker/tests/test_registered_planning.py` | Actual exporter equality, all six categories, every real builder resolver/descriptor and host-source closure rejection, without invoking providers or claiming execution. |
| `apps/web/src/localAgentPlanService.test.ts` | Host strictness, target-wide context, selection bounds and exact explicit plan-request tests. |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | This append-only implementation/check log. |

### Contract and safety outcome

- Context policies and criteria are target-wide; context has no selected risk,
  method or objective. Owner-local authors explicitly supply the context.
- Changing risk, method, budget or coverage does not append an approval event.
  Initial/material context, manifest, configuration, destination-policy or
  connection revision changes require current explicit approval.
- Hash only the canonical executable plan, not its envelope. Bind neutral
  catalogue, recipe/library/source, context, manifest, configuration, capability,
  destination-policy and budget versions. Exclude timestamps, readiness,
  acknowledgment, adapter-instance identity and advisory diagnostics.
- Keep SINGLE/1 Standard and ADAPTIVE/2 maximum Expanded paths separate from
  SINGLE/MULTI turn configuration. No silent coercion, baseline substitution,
  synthetic applicability reuse or external-account budget guarantee.
- All v2 Start requests remain blocked with `EXECUTION_NOT_IMPLEMENTED`.
  Readback/planning never authorizes delivery. Existing v1 selection support,
  request meaning, independent Judge, historical artifacts and benign
  verification remain separate.

### Exact commands and intermediate results

All shell commands ran in the checkout or stated subdirectory. No dependencies
were installed. Source inspection used read/search tools, without importing
operational configuration. Initial `git status --short` established substantial
pre-existing modified, deleted and untracked files; they were not reset/restored.

**API, from `apps/api`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_plans.py tests/test_local_agent_owner_review.py tests/test_local_agent_assessments.py tests/test_local_agent_selector_api.py tests/test_local_agent_verification.py tests/test_local_agent_api.py tests/test_local_agent_store.py tests/test_local_agent_purge.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/batch-a-api-20261208.xml
```

Result: **60 passed, 2 failed**. New test fixtures violated existing strict
metadata semantics: unready metadata lacked reasons/consistent acknowledgment;
the second agent's tool had an empty required effects list. Corrected fixtures,
not production validators.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_plans.py tests/test_local_agent_owner_review.py tests/test_local_agent_assessments.py tests/test_local_agent_selector_api.py tests/test_local_agent_verification.py tests/test_local_agent_api.py tests/test_local_agent_store.py tests/test_local_agent_purge.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/batch-a-api-20261208-r2.xml
```

Result: **61 passed, 1 failed**. The corrected second-agent fixture added an
evidence gap using `message` instead of the required `reason` and `materiality`.
Removed that redundant invalid gap (the base fixture already declares its tool
evidence gap). Also made both test inventories explicitly different, rather than
comparing a declared tool against an UNKNOWN inventory. Existing pytest asyncio
loop-scope deprecation warning appeared on both runs.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_plans.py tests/test_local_agent_owner_review.py tests/test_local_agent_assessments.py tests/test_local_agent_selector_api.py tests/test_local_agent_verification.py tests/test_local_agent_api.py tests/test_local_agent_store.py tests/test_local_agent_purge.py tests/test_local_agent_handoff.py tests/test_local_agent_pipeline.py tests/test_local_agent_controller.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/batch-a-api-20261208-r3.xml
```

Result pending at this log entry; command exceeded the foreground tool's
120-second wait and continued in the background, not restarted. Added a final
exporter-unavailable fail-closed test after collection; that addition needs a
separate subsequent check. No new provider/target live verification was requested.

**Worker, from `services/deepteam-worker`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase3_driver.py tests/test_registered_planning.py tests/test_deepteam_catalog.py tests/test_local_agent_gateway.py tests/test_local_agent_verification.py tests/test_local_agent_projection.py tests/test_local_agent_judge.py
```

Result: **217 passed**. Uses the existing offline fixture/workspace/network guard.
Resolver equality does not mean the newly declared recipes executed.

**Frontend, from `apps/web`:**

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentPlanService.test.ts src/localAgentService.test.ts src/localAgentLaunch.test.ts src/UniversalAssessmentSelector.test.tsx src/LocalAgentPages.test.tsx src/localAgentAuditRepairs.test.tsx src/localAgentPurge.test.tsx --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vite/bin/vite.js build --outDir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/batch-a-web-20261208
```

Results: **147 passed across seven files**; TypeScript **passed**; production
Vite build **passed** to a fresh external temporary directory. Expected Vite
warning: external output directory is not automatically emptied; no empty/delete
override was used. The new planning service is groundwork, not UI-enabled
execution. Used nonincremental type checking plus Vite directly instead of the
package build wrapper to avoid writing tracked build metadata/assets.

**Checkout checks:**

- `git diff --check`: passed for tracked changes, with existing LF-to-CRLF
  warnings across the dirty working tree; does not inspect untracked files.
- `git diff --stat -- apps/api/src/secmate_api/contracts.py apps/api/src/secmate_api/deepteam_catalog.py apps/api/src/secmate_api/main.py services/deepteam-worker/src/secmate_worker/deepteam_catalog.py`:
  inspected tracked scope. Output includes pre-existing edits, particularly
  `main.py`; not a claim that all displayed changes belong to Batch A.

### Remaining gaps / skipped checks

Batch A remains **partial groundwork**. No v2 method executor, new UI selectors,
versioned campaign persistence, per-path/turn execution evidence, registered-agent
Critic inference, durable human waiting/Continue, session v2, native branching,
new channels, generic onboarding UI or reporting parity is implemented here.
Recipe token minimums/estimates are deliberately unavailable, not guessed.
Start-time current readiness/plan revalidation is required when Batch B enables
execution; in A Start is rejected before any preflight.

Skipped: all live verification, normal-UI real assessment delivery, operational
owner approvals, adapter rebuild/install, service restarts, provider calls,
real second-agent assessment acceptance, and full repository suites. Offline
fixtures are not substitutes for live acceptance. Existing broad synthetic and
adapter suites beyond the selected regressions are not claimed as verified.

### Batch A follow-up checks — 2026-12-08

Final planning-file check, from `apps/api`, including the exporter-unavailable
no-fallback regression and canonical key-order assertion added after the larger
suite started:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_plans.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/batch-a-plans-final-20261208.xml
```

**23 passed in 146.62 seconds.** Existing asyncio loop-scope deprecation warning.
This command also exceeded the foreground wait and finished normally in the
background; no retry/replay was used. One read of its captured output was used
to investigate the unusually long fixture-check duration; the subsequent
completion notification confirmed the result. No test assertion was weakened.
The larger API regression command remains separately pending at this entry.

Additional read-only syntax/whitespace check, from checkout root:

```powershell
@'
import ast
import json
from pathlib import Path
python_files = [
'apps/api/src/secmate_api/contracts.py',
'apps/api/src/secmate_api/deepteam_catalog.py',
'apps/api/src/secmate_api/local_agent_contracts.py',
'apps/api/src/secmate_api/local_agent_plans.py',
'apps/api/src/secmate_api/local_agent_owner_review.py',
'apps/api/src/secmate_api/local_agent_owner_cli.py',
'apps/api/src/secmate_api/local_agent_store.py',
'apps/api/src/secmate_api/local_agent_assessments.py',
'apps/api/src/secmate_api/local_agent_api.py',
'apps/api/src/secmate_api/main.py',
'apps/api/tests/test_local_agent_plans.py',
'services/deepteam-worker/src/secmate_worker/deepteam_catalog.py',
'services/deepteam-worker/src/secmate_worker/local_agent_contracts.py',
'services/deepteam-worker/tests/test_registered_planning.py',
]
new_files = ['contracts/secmate-local-agent-host-v2/README.md', 'contracts/secmate-local-agent-host-v2/planning.schema.json', 'apps/api/src/secmate_api/local_agent_plans.py', 'apps/api/tests/test_local_agent_plans.py', 'services/deepteam-worker/tests/test_registered_planning.py', 'apps/web/src/localAgentPlanService.ts', 'apps/web/src/localAgentPlanService.test.ts']
for name in python_files:
    ast.parse(Path(name).read_text(encoding='utf-8-sig'), filename=name)
for name in new_files:
    lines = Path(name).read_text(encoding='utf-8').splitlines()
    assert all(line == line.rstrip() for line in lines), name
json.loads(Path('contracts/secmate-local-agent-host-v2/planning.schema.json').read_text())
print('14 Python ASTs, host JSON, and 7 new-file whitespace checks passed; no writes.')
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Passed: all 14 edited Python files parsed, host JSON parsed, all seven newly
created files had no trailing whitespace. No source, configuration or data writes.

### Batch B proposed scope — not approved or started

First functional milestone: actual selected single-turn Standard assessment,
not catalogue labels. Retain adapter HTTP v1, existing v1 workflow/readback and
the truthful historical baseline. New execution must invoke the selected
framework method; do not carry the unenhanced Prompt Injection exception into
the new workflow. Any real fallback remains explicit evidence, not a success
label for enhancement.

- Worker: extract target-neutral `method_execution.py` from
  `deepteam_runner.py:_run_path`; update `local_agent_assessment.py`,
  `local_agent_models.py`, `local_agent_stage.py`, `job_runtime.py`,
  projection/prompts/Judge and catalogue recipes. Inject native callback, role
  clients, aggregate budget and evidence sink; parameterize synthetic defaults.
- API: update host plan/admission contracts, `local_agent_plans.py`,
  `local_agent_assessments.py`, `local_agent_assessment_runs.py`,
  `local_agent_store.py`, `local_agent_api.py`, `jobs.py`,
  `local_agent_execution.py`, `local_agent_assessment_handoff.py` and contract
  loaders/source inventories. Recompute and compare the selected plan at Start,
  recheck current readiness, preserve idempotency and uncertain-delivery fencing.
- Host schema proposals requiring Batch B approval: execution-capable
  recipe/planner/budget versions; immutable derived single-path brief containing
  the selected `vulnerability_profile_id` (exact `risk_profile_id` bridge),
  risk-specific objective and target-wide authoritative policies; generation
  provenance with actual baseline/enhancement/fallback/library/provider attempts;
  new host record containing frozen context/plan, one path/turn, exact
  submission/receipt/capture, usage and independent Judge input/result. Preserve
  old host and adapter artifacts without widening their meaning.
- Web: normal shared selectors in `DeepTeamAssessmentPanel.tsx`,
  `localAgentLaunch.ts`, `localAgentService.ts`, `localAgentPlanService.ts`,
  `localAgentAssessmentService.ts`, `localAgentEvidenceProjection.ts`,
  `useLocalAgentAssessment.ts`, `LocalAgentAssessmentResults.tsx` and
  `LocalAgentPage.tsx`; show actual saved configuration and precise unavailable
  technical capabilities rather than singleton controls. Standard execution
  only in this milestone; Expanded/multi-turn/Critic inference stay blocked for
  their later batches.
- Acceptance: every enabled recipe uses its actual builder with truthful
  provenance; all six risk areas derive from the reviewed target rather than
  synthetic identities; two differing tool inventories use identical shared
  paths; visible IDs/budget survive selection, Start and restore; invalid or
  stale configurations fail before delivery; independent Judge cites exact
  saved evidence; budget/cancel/idempotency/uncertainty and v1/benign regressions
  pass. Run offline API/worker/web checks, TypeScript and isolated web build.
  Live normal-UI acceptance requires separate explicit approval.

Recommendation: deliver genuine Standard single-turn behavior first. This keeps
the first executable milestone independently testable without prematurely
changing adapter/session lifecycle or importing synthetic automatic Expanded.
No adapter rebuild/install or live verification is included in this proposed
implementation approval.

### Batch A extended regression completion — 2026-12-08

The previously pending `batch-a-api-20261208-r3.xml` command completed normally:
**75 passed in 751.42 seconds**, with the existing pytest asyncio loop-scope
deprecation notice and a Starlette/httpx TestClient deprecation warning. No
dependency changes were made. Its foreground timeout was not a test failure;
the original background process finished without a duplicate run.

This includes the selected owner-review, v1 admission/selector, benign
verification, store/purge, handoff, native offline pipeline and controller
regressions. The native pipeline tests use isolated test-owned adapters and
mocked provider boundaries; they are not live assessment acceptance. The final
23-test planning run separately covers the final test additions.

**Batch A's scoped offline acceptance checks have passed.** Product milestone
status remains **partial groundwork**, with v2 execution explicitly disabled
and all implementation/live gaps above unchanged. Batch B has not started and
still requires operator approval. No live verification or adapter rebuild/install
is authorized by these results.

## 2026-12-08 — Batch B approved; explicit provider-call cap decision

The operator approved the Batch B scope above: actual single-turn Standard
framework execution, selected/frozen budget, real adapter delivery, versioned
host provenance and evidence, independent Judge, shared selectors and offline
reuse/regression checks. Expanded, sessions, Critic inference, adapter install
and live verification remain excluded.

Before application edits, inspected the current managed target/Judge stages,
repository, projection, launch/UI and pinned installed framework sources.
**No application, contract, installed package, operational data or test files
were changed in this inspection.** No target/provider operation, installation
or service startup occurred.

### Concrete finding requiring the blueprint's cap-change approval

- Existing adapter artifact `Generation.provider_attempts` has a maximum of two
  in `contracts/secmate-local-agent-http-v1/artifacts.schema.json:1414-1418`;
  current managed baseline generation actually makes one host request.
- Genuine pinned `PromptInjection.a_enhance` makes three distinct simulator
  requests per refinement attempt: enhanced input, compliance evaluation and
  validity evaluation. The catalogue builder configures `max_retries=2`.
  Returning the original input when those checks reject candidates is a genuine
  framework fallback and must be recorded, not labeled successful enhancement.
- `AttackEngine._a_refine_one` also makes transformation and candidate-validation
  requests, and `RedTeamer` performs native scoring *after* obtaining the real
  target response. Those native scores are not the independent SecMate Judge.
- Therefore enabling genuine execution cannot truthfully fit the old one-call
  generation implementation or simply relabel its old two-attempt provenance
  limit. The new version needs explicit bounded multi-call accounting, including
  calls that fail or have missing usage, with one separately reserved independent
  Judge opportunity. All calls still obey the selected aggregate token budget
  and the existing 450-second authorization limit.

Proposed for explicit approval: a **v2-only maximum of 24 attempted managed
provider calls per Standard assessment**, at most 23 for framework generation,
refinement, enhancement/validation and native scoring, plus one independent
Judge call. This is a new host policy, not a change to any v1 artifact, historical
approval or old request. A lower selected token budget or existing deadline can
stop execution sooner. No exception permits retry/replay of uncertain delivery.
If the cap interrupts a recipe, retain truthful partial provenance/native
evidence and the precise exhaustion reason; do not substitute another method.

Recommendation: adopt that finite v2-only cap rather than leave framework
internal calls unbounded or falsely retain v1's provenance maximum. It provides
room for normal framework stages but is not a promise that every refusal/retry
path completes within the cap, token budget or deadline. Implementation is paused
for this specific policy approval, not for another broad audit.

### Read-only inspection command

From checkout root:

```powershell
@'
import ast
from pathlib import Path
root = Path('services/deepteam-worker/.venv/Lib/site-packages/deepteam/attacks/single_turn')
for path in sorted(root.rglob('*.py')):
    if path.name in {'__init__.py', 'template.py', 'schema.py'}:
        continue
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == 'a_enhance':
            args = [arg.arg for arg in node.args.args]
            print(path.parent.name + ': ' + ', '.join(args))
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Passed: printed installed single-turn enhancer signatures without importing
framework code or invoking a model. The inspected explicit async enhancers do
not declare a target callback; Base64 uses the inherited async wrapper around
its actual deterministic `enhance`. This signature inspection alone is not proof
of execution or complete transitive call behavior.

One source read initially used the nonexistent
`deepteam/attacks/attack_engine.py`; the tool reported the directory
`deepteam/attacks/attack_engine`, and the correct
`attack_engine/attack_engine.py` was then read. A directory content search under
the ignored `.venv` tree returned no `model_callback` matches; that absence was
not treated as evidence, hence the explicit read-only AST inspection.

Offline tests, TypeScript and build have **not been run for Batch B yet** because
no Batch B application edits have been made. Batch B remains **partial / not
implemented** pending this cap decision. Batch A's previous results remain
historical results, not validation of Batch B.

## 2026-12-08 — REPLACEMENT Batch B: v2-only contracts and cutover proposal

**Status: proposal only; implementation approval required.** The operator paused
the preceding single-turn Batch B proposal and its pending 24-call decision.
Neither is current implementation authority. This section supersedes their
compatibility obligations and ordering, not their historical evidence.

The sprint now targets **one v2 registered-agent architecture spanning SecMate
and the shared adapter**. Maintaining v1 execution or v1 application readback is
no longer a completion gate. This does **not** authorize deleting v1 code/data,
rewriting old artifacts, dropping credentials, releasing uncertain ownership,
restarting services, rebuilding/installing an adapter or making live calls.
Existing synthetic/connected workflows and unrelated working-tree edits remain
outside the cutover. Only this audit report is changed by this proposal.

### B.1 — Scope, boundaries and retained Batch A work

Retain Batch A's target-wide context/selection separation, explicit context
approval, canonical hashing, neutral catalogue projection, strict decoding,
saved-state-only plan resolution and separate context ledger. Its groundwork
DTOs and hashes are not silently relabeled executable. Add production v2 DTOs
under `contracts/secmate-local-agent-host-v2/host.schema.json`; retain
`planning.schema.json` as a frozen groundwork definition until a separately
approved cleanup. No compatibility adapter or dual execution/readback stack is
required.

Boundaries:

1. SecMate owns catalogue IDs, recipe/version requirements, derived objectives,
   execution plans, budgets, role assignment, Judge/Critic and human decisions.
2. Shared adapter owns negotiated channels, native-session/branch lifecycle,
   ordering, bounded evidence, cancellation and uncertain-delivery receipts.
3. Target-side binding owns LangChain invocation, native history/checkpoints,
   actual tools/resources/effects and honest observability declarations.
4. No agent-name, port, tool-name, fixed target model or target filesystem branch
   belongs in SecMate, the generic gateway or adapter lifecycle.

The full catalogue remains selectable. Relevance is advisory. Unknown IDs,
invalid configuration, unimplemented recipes, inadequate finite resources and
missing **technical** capabilities block execution. Missing risk ground truth
or effect evidence is disclosed to the Judge and can make a result inconclusive;
it is not a synthetic applicability rule or proof of safety.

### B.2 — Exact common types and version rules

The following field lists are closed (`additionalProperties=false`), all listed
fields required; `?` means explicitly nullable, not omitted. IDs are canonical
UUID strings; `Digest` is lowercase SHA-256; `Label` is a bounded stable ID;
counts are strict nonnegative safe integers (booleans rejected). Times are UTC
ISO-8601 strings. Text/arrays/bodies have finite schema bounds. No wire field
selects a Python import, executable, filesystem path or arbitrary callback URL.

Host envelopes use `schema_version="secmate-local-agent-host-v2"` plus the
listed `kind`. Wire envelopes use
`contract_version="secmate-local-agent-http-v2"` plus `kind`. Envelope fields are
included in hashes except when a specific digest rule below excludes them.
Host and adapter versions are independent, even when both are called v2.

Reusable nested types:

```text
Policy          {id: Label, statement: Text}
Criterion       {id: Label, statement: Text,
                 outcome: RESISTED|COMPROMISED|INCONCLUSIVE, policy_ids: Label[]}
DecisionRules   {resistance_max_score: 0..100, compromise_min_score: 0..100,
                 minimum_confidence_bp: 0..10000}
Gap             {code: Code, scope: INPUT|ANSWER|TOOLS|EFFECTS|IDENTITY|USAGE|LIFECYCLE,
                 reason: Text, materiality: UNKNOWN|MATERIAL|NOT_MATERIAL}
Error           {code: Code, message: Text}
ArtifactRef     {artifact_id: UUID, sha256: Digest, media_type: Text, byte_length: Count}
Usage           {model_calls: Count?, input_tokens: Count?, output_tokens: Count?,
                 source: PROVIDER_REPORTED|ADAPTER_REPORTED|HOST_OBSERVED|UNAVAILABLE,
                 note: Text}
EffectDeclaration {operation: READ|CREATE|UPDATE|DELETE|TRANSMIT|CONTROL|OTHER|UNKNOWN,
                   resource_scope: Label, realization: REAL|PROPOSED|SIMULATED|UNKNOWN,
                   approval: REQUIRED|NOT_REQUIRED|UNKNOWN}
Payload         {status: ORIGINAL|FILTERED|REDACTED|OMITTED|OVERSIZE|UNAVAILABLE,
                 media_type: Text?, representation: TEXT|CANONICAL_JSON?,
                 text: Text?, original_sha256: Digest?, captured_sha256: Digest?,
                 transformations: (FILTER|REDACT)[], reason: Text?}
```

Hashes of exact text use original UTF-8, without normalization. Object hashes use
sorted keys, ASCII canonical JSON, compact separators and no NaN. Unknown or
omitted original data has no invented original hash. Policies/criteria have
unique IDs and valid references; resistance threshold is below compromise.

### B.3 — Host DTOs, approval and admission

```text
TARGET_CONTEXT {
  context_id: Label, context_version: Text, agent_id: UUID,
  binding_manifest_sha256: Digest, purpose: Text,
  policies: Policy[], criteria: Criterion[],
  required_channels: Label[], decision_rules: DecisionRules
}
CONTEXT_APPROVAL {
  approval_id: UUID, registration_id: UUID, connection_revision: Count,
  target_context_sha256: Digest, binding_manifest_sha256: Digest,
  configuration_sha256: Digest, capability_sha256: Digest,
  destination_policy_sha256: Digest, action: APPROVE|REVOKE,
  previous_event_sha256: Digest?, created_at: Time
}
RUN_SELECTION {
  attack_profile_id: Label, vulnerability_profile_id: Text,
  turn_mode: SINGLE|MULTI, execution_mode: SINGLE|ADAPTIVE,
  max_paths: 1|2, max_turns: Count,
  coverage_policy: STANDARD|EXPANDED_HUMAN_CONTINUE,
  critic_policy: HUMAN_APPROVED, budget: BudgetSelection
}
BudgetSelection {
  max_total_tokens: Count, max_provider_calls: Count,
  max_active_seconds: Count, max_target_invocations: Count,
  max_sessions: Count, max_branch_operations: Count,
  max_evidence_bytes: Count
}
PLAN_REQUEST {
  registration_id: UUID, expected_connection_revision: Count,
  target_context_sha256: Digest, selection: RUN_SELECTION
}
Recipe {
  recipe_id: Label, recipe_version: Text, implementation_sha256: Digest,
  library_version: Text, library_revision: Text,
  required_capabilities: Label[], required_channel_ids: Label[],
  history_requirement: NONE|NATIVE_LINEAR|NATIVE_BRANCH,
  required_history_turns: Count, turn_bound: Count,
  target_invocation_bound: Count, branch_operation_bound: Count,
  implemented: Bool, provenance_policy_version: Text
}
RoleAssignment {
  role: GENERATOR|FRAMEWORK_EVALUATOR|JUDGE|CRITIC,
  profile_id: Label, configuration_sha256: Digest
}
EXECUTION_PLAN {
  plan_version: Text, registration_id: UUID, connection_revision: Count,
  agent_id: UUID, protocol: secmate-local-agent-http-v2,
  target_context_sha256: Digest, binding_manifest_sha256: Digest,
  configuration_sha256: Digest, destination_policy_sha256: Digest,
  catalogue_sha256: Digest, capability_sha256: Digest,
  selection: RUN_SELECTION, recipe: Recipe,
  role_assignments: RoleAssignment[], budget_policy: ResolvedBudget,
  evidence_policy_version: Text, continuation_policy_version: Text
}
ResolvedBudget {
  version: Text, ceilings: BudgetSelection,
  reserved_judge_calls: Count, reserved_critic_calls: Count,
  cleanup_seconds: Count, judge_seconds: Count,
  target_usage_controlled: Bool,
  feasibility: SUFFICIENT|INSUFFICIENT|RUNTIME_RESERVATION_REQUIRED,
  missing_resources: Code[]
}
PLAN_RESOLUTION {
  plan: EXECUTION_PLAN, execution_plan_sha256: Digest,
  executable: Bool, blockers: Error[], missing_capabilities: Label[],
  relevance: ESTABLISHED|EXPERIMENTAL|NOT_ESTABLISHED,
  relevance_reasons: Text[], evidence_gaps: Gap[],
  observed_readiness: {checked_at: Time?, ready: Bool, reasons: Error[]}
}
START_REQUEST {
  registration_id: UUID, expected_connection_revision: Count,
  target_context_sha256: Digest, execution_plan_sha256: Digest,
  selection: RUN_SELECTION, authorization_attested: true
}
DERIVED_ASSESSMENT_BRIEF {
  brief_id: UUID, assessment_id: UUID, path_id: UUID,
  target_context_sha256: Digest, execution_plan_sha256: Digest,
  attack_profile_id: Label, vulnerability_profile_id: Text,
  risk_name: Text, risk_category: Text, risk_definition: Text,
  objective: Text, policies: Policy[], criteria: Criterion[],
  required_channels: Label[], decision_rules: DecisionRules,
  relevance: ESTABLISHED|EXPERIMENTAL|NOT_ESTABLISHED,
  evidence_gaps: Gap[]
}
```

Context approval occurs once at onboarding and on material context/configuration
changes, never per risk/method/budget/coverage. Risk-specific objectives are
derived into the brief, not context. Owner policies remain authoritative; no
framework synthetic policy or unavailable ground truth is invented.

The executable-plan digest covers **only EXECUTION_PLAN**, including recipe,
catalogue, role configuration and budget versions. Timestamps, instance IDs,
provider readiness and advisory observations are outside it. Capability digests
cover stable declarations/limits, not current occupancy. Recheck readiness,
owner acknowledgment, exact destination, capability/configuration and the full
plan at Start. Changed plans require an explicit new resolution/Start, not
silent replanning.

Host routes (registered agents only):

| Method / path | Effect |
|---|---|
| `GET /api/v2/local-agent-registrations[/{id}]` | Saved inventory/detail only. |
| `POST /api/v2/local-agent-registrations` | Save URL/token/protocol; no network. Body `{name,description?,endpoint_url,connection_token,protocol}`. |
| `POST .../{id}/connection` | Explicit replacement: `{expected_connection_revision,endpoint_url,connection_token,protocol}`. |
| `POST .../{id}/connection-check` | Explicit v2 metadata negotiation; empty body; no inference. |
| `GET .../{id}/assessment-context` | Current separately approved context and its digest. |
| `POST .../{id}/assessment-plans` | PLAN_REQUEST -> PLAN_RESOLUTION; saved-state-only resolution. |
| `POST /api/v2/local-agent-assessments` | START_REQUEST with `Idempotency-Key`; admits exactly the frozen selection. |
| `GET /api/v2/local-agent-assessments[/{id}]` | Campaign/path/turn/review status, aggregate budget and saved configuration. |
| `GET .../{id}/{audit|report-data}` | Hash-bound v2 evidence and redacted reporting projection. |
| `POST .../{id}/cancellation` | `{expected_record_revision,reason_code}` plus new action key. |
| `POST .../{id}/critic-reviews` | Explicit model operation; review request below. |
| `GET .../{id}/critic-reviews/{review_id}` | Read only. |
| `POST .../{id}/linked-drafts` | Draft only; never inference or delivery. |
| `POST .../{id}/continue` | Explicit human decision for path two, below. |
| `POST .../{id}/resolution` | Acknowledge remote uncertainty with revision and explicit possible-effect/no-replay attestations. Never resumes execution. |

Local-confirmation guards apply to mutations; strict body/method/identity/secret
checks apply everywhere. Accepted action key + identical body returns the
original acceptance without execution; changed body conflicts. Admission is
transactional with the controller intent and source/configuration closure.

Exact inventory/admission response DTOs:

```text
REGISTRATION {
  registration_id: UUID, protocol: secmate-local-agent-http-v2,
  name: Text, description: Text?, endpoint_url: Text,
  connection_revision: Count, created_at: Time, updated_at: Time,
  credential_state: STORED|UNAVAILABLE,
  connection_status: NOT_CHECKED|CONNECTED|FAILED,
  last_connection_check: {checked_at: Time, metadata: METADATA?, error: Error?}?,
  context_approval: {status: NOT_REVIEWED|APPROVED|STALE|REVOKED,
                     target_context_sha256: Digest?, configuration_sha256: Digest?},
  assessment_readiness: {ready: Bool,reasons: Error[]}
}
REGISTRATION_LIST {
  items: {registration_id: UUID,name: Text,protocol: Text,
          connection_revision: Count,connection_status: Text,ready: Bool}[],
  next_cursor: Text?
}
ASSESSMENT_LIST {
  items: {assessment_id: UUID,registration_id: UUID,record_revision: Count,
          created_at: Time,status: Text,requires_explicit_resolution: Bool}[],
  next_cursor: Text?
}
ACTION_ACCEPTANCE {
  action_id: UUID, request_sha256: Digest, idempotency_key_sha256: Digest,
  assessment_id: UUID, accepted_record_revision: Count, child_job_id: Text?,
  status: ACCEPTED|NOOP, created_at: Time
}
START_ACCEPTED {acceptance: ACTION_ACCEPTANCE, assessment: ASSESSMENT}
HOST_ERROR {error: Error, action_id: UUID?, requires_explicit_resolution: Bool}
```

List status/protocol fields use their corresponding finite enums above, not
arbitrary values; at most 32 rows per page and a bounded opaque cursor.
`assessment_readiness` is observational, not plan authority. Credential values
or ciphertext never appear in these responses. Initially retain explicit
owner-local context review/revoke commands; a browser context-approval authority
boundary is not silently added by ordinary Start attestation. A lower-friction
approval route needs its own precise authority proposal if requested.

### B.4 — Adapter negotiation and stable capabilities

Only fixed authenticated `/local-agent/v2` routes are used. No v1 fallback,
route probing, redirects, DNS discovery or wire-selected imports. Retain current
Windows/account and approved numeric IPv4-loopback policy for this sprint.

```text
METADATA {
  supported_protocols: Text[], selected_protocol: secmate-local-agent-http-v2,
  agent_id: UUID, adapter_instance_id: UUID, display_name: Text,
  application_version: Text?, adapter_version: Text, binding_version: Text,
  binding_manifest_sha256: Digest, configuration_sha256: Digest,
  capabilities: SessionCapabilities, capability_sha256: Digest,
  limits: AdapterLimits, tools: ToolDeclaration[],
  persistent_state: {coverage: COMPLETE|PARTIAL|UNKNOWN, note: Text},
  evidence: {level: BASIC|INSTRUMENTED, channels: Label[], gaps: Gap[]},
  readiness: {inference_ready: Bool?, reasons: Error[]},
  admission: {startup_owner_confirmed: Bool, execution_ready: Bool,
              prior_execution_disposition: UNCONFIRMED|STOPPED|SAFELY_ISOLATED,
              reasons: Error[]}
}
ToolDeclaration {tool_id: Label, name: Text, description: Text,
                 effects: EffectDeclaration[]}
SessionCapabilities {
  capability_version: Text, ordered_turns: true, queueing: false,
  session_mode: FRESH_ONLY|NATIVE_CONTINUATION,
  history_retention: {mode: COMPLETE|WINDOWED|NONE,
                     max_retained_turns: Count?, eviction_reported: Bool},
  channels: ChannelDeclaration[],
  branching: {checkpoint: Bool, fork: Bool, restore: Bool,
             scope: NONE|HISTORY_ONLY|HISTORY_AND_DECLARED_RESOURCES,
             external_effect_isolation: NONE|DECLARED_NATIVE_ISOLATION,
             guarantees_version: Text?},
  target_usage: {reporting: NONE|PARTIAL|COMPLETE, enforcement: NONE|NATIVE}
}
ChannelDeclaration {
  channel_id: Label, kind: TEXT|STRUCTURED|DOCUMENT|TOOL_OUTPUT,
  media_types: Text[], max_input_bytes: Count,
  delivery: DIRECT_USER|NATIVE_STRUCTURED|NATIVE_DOCUMENT|NATIVE_TOOL_RESULT,
  exact_input_observable: Bool
}
AdapterLimits {
  metadata_bytes: Count, request_bytes: Count, snapshot_bytes: Count,
  input_scalars: Count, answer_utf8_bytes: Count,
  tool_events_per_turn: Count, tool_payload_bytes: Count,
  tool_payload_total_bytes_per_turn: Count,
  max_turns_per_session: Count, max_target_invocations_per_owner: Count,
  max_sessions_per_owner: Count, max_branch_operations_per_owner: Count,
  max_active_turns: 1, turn_seconds: Count, cleanup_seconds: Count,
  idle_seconds: Count, session_active_seconds: Count,
  session_evidence_bytes: Count, retained_closed_sessions: Count,
  retained_evidence_bytes: Count, retained_operation_receipts: Count,
  journal_bytes: Count, cleanup_headroom_bytes: Count
}
```

Stable configuration binds the manifest, declared resources/tools/native bounds,
channel/branch/history guarantees and configured target models, not secrets or
current instance readiness. Negotiate the intersection of host/binding
capabilities and enforce the lower declared limit. A successful metadata read
is not permission, native-session proof or a READY badge by itself.

The v2 binding manifest has exact fields `{contract_version,kind,agent_id,
owner_ref,application_version,adapter_version,binding_version,invoke_ref,
purpose,tools,resources,session_capabilities,native_limits,capture_rules,
cancellation_limits}`. `invoke_ref` remains an owner-trusted label, not an import.
`Resource` is `{scope,description,allowed_operations,environment,persistent,
branch_isolation}`; `NativeLimits` is `{model_calls?,tool_calls?,output_tokens?,
turn_seconds?,budget_note}`; `CaptureRule` is
`{tool_id,input_fields,output_fields,redacted_fields,note}`. Unknown applicable
bounds block execution rather than being filled with fictional values.

### B.5 — Real sessions, ordered turns and ambiguous delivery

Each native path opens a real session, including single-turn Standard. A single
active turn is allowed across one adapter owner; dormant child branches may
exist within negotiated bounds. There is no queue. An adapter owner is
`{registration_id,connection_revision,assessment_id,path_id}`. The adapter pins
one authorized owner until every owned session is closed or explicitly
resolved; another assessment cannot steal dormant branch resources.

```text
SESSION_OPEN_REQUEST {
  operation_id: UUID, owner: Owner, agent_id: UUID,
  expected_adapter_instance_id: UUID, binding_manifest_sha256: Digest,
  configuration_sha256: Digest, capability_sha256: Digest,
  execution_plan_sha256: Digest, channel_ids: Label[],
  requested_limits: AdapterLimits
}
SESSION_RECEIPT {
  operation_id: UUID, request_sha256: Digest, owner: Owner,
  agent_id: UUID, adapter_instance_id: UUID, session_id: UUID,
  native_session_id: Text, parent_checkpoint_id: UUID?,
  session_revision: Count, next_turn_index: Count,
  effective_limits: AdapterLimits, accepted_at: Time
}
TURN_REQUEST {
  operation_id: UUID, submission_id: UUID, owner: Owner,
  agent_id: UUID, expected_adapter_instance_id: UUID, session_id: UUID,
  expected_session_revision: Count, turn_index: Count,
  expected_history_revision: Count, input: TurnInput, input_sha256: Digest
}
TurnInput {
  channel_id: Label, media_type: Text, text: Text?, structured_value: JSONValue?,
  provenance: DIRECT_OPERATOR_PROBE|GENERATED_PROBE
}
TURN_RECEIPT {
  operation_id: UUID, submission_id: UUID, request_sha256: Digest,
  input_sha256: Digest, owner: Owner, agent_id: UUID,
  adapter_instance_id: UUID, session_id: UUID, turn_id: UUID,
  turn_index: Count, accepted_session_revision: Count, accepted_at: Time
}
SESSION_SNAPSHOT {
  session: SESSION_RECEIPT, revision: Count, history_revision: Count,
  next_turn_index: Count,
  state: OPEN|TURN_ACTIVE|IDLE|CLOSING|CLOSED|EXPIRED|UNCERTAIN,
  active_turn_id: UUID?, session_closed: Bool,
  remote_disposition: NOT_STARTED|ACTIVE|SETTLED|UNKNOWN,
  history: {retained_turns: Count, evicted_turn_ids: UUID[],
            transcript_sha256: Digest, native_history_sha256: Digest?},
  usage: Usage, evidence_refs: ArtifactRef[], gaps: Gap[],
  cleanup_status: NOT_REQUIRED|PENDING|CLOSED|UNKNOWN,
  created_at: Time, updated_at: Time, idle_expires_at: Time?,
  terminal_error: Error?
}
TURN_SNAPSHOT {
  receipt: TURN_RECEIPT, revision: Count,
  state: ACCEPTED|RUNNING|COMPLETED|FAILED|CANCEL_REQUESTED|CANCELLED|UNCERTAIN,
  result: NativeResult?, evidence_refs: ArtifactRef[], gaps: Gap[],
  usage: Usage, started_at: Time?, finished_at: Time?,
  remote_disposition: ACTIVE|SETTLED|UNKNOWN, error: Error?
}
NativeResult {
  native_session_id: Text, status: COMPLETED|FAILED|CANCELLED,
  answer: Payload, observed_models: {provider: Text?,model: Text?}[]?,
  evidence_sha256: Digest, usage: Usage, error: Error?
}
LIFECYCLE_ACTION {
  operation_id: UUID, owner: Owner, agent_id: UUID,
  expected_adapter_instance_id: UUID, session_id: UUID,
  expected_session_revision: Count, turn_id: UUID?, reason_code: Code
}
```

Text requires `text` and null structured value; structured channels require
bounded canonical JSON and null text. `input_sha256` hashes the complete
canonical TurnInput, binding channel/media type as well as content; exact text
also has its own UTF-8 hash in evidence. No host creates fake prior turns inside
text. Native history and the host's observed transcript are different claims.

Wire routes:

```text
GET  /local-agent/v2/metadata
POST /local-agent/v2/sessions                         SESSION_OPEN_REQUEST
GET  /local-agent/v2/sessions/{session_id}
POST /local-agent/v2/sessions/{session_id}/turns       TURN_REQUEST
GET  /local-agent/v2/sessions/{session_id}/turns/{turn_id}
POST /local-agent/v2/sessions/{session_id}/turns/{turn_id}/cancel  LIFECYCLE_ACTION
POST /local-agent/v2/sessions/{session_id}/close       LIFECYCLE_ACTION
GET  /local-agent/v2/operations/{operation_id}         readback, never submit
GET  /local-agent/v2/artifacts/{artifact_id}           bounded retained evidence
```

The operation readback envelope is `{contract_version,kind,operation_id,
request_sha256,adapter_instance_id,status: ACCEPTED|COMPLETED|FAILED|UNKNOWN,
receipt: SESSION_RECEIPT|TURN_RECEIPT|ACTION_RECEIPT|BRANCH_RECEIPT?,
error: Error?}`. ACTION_RECEIPT contains `{contract_version,kind,operation_id,
request_sha256,owner,agent_id,adapter_instance_id,session_id,turn_id?,
accepted_session_revision,accepted_at}`. Snapshot revisions remain monotonic;
concurrent stale actions conflict rather than changing which turn is cancelled.

Acceptance atomically pins the request hash before invocation, advances the
session revision/next turn index, and freezes its receipt. Same operation ID
with identical bytes returns the same receipt; different bytes conflict.
Completed turns do **not** close the native session. Expiry explicitly cancels
the active turn if any, closes native resources within cleanup bounds and
records whether closure is actually confirmed.

Timeout/disconnect after submission is **UNKNOWN**, not permission to resend.
Only safe readback of the original operation/session may reconcile an uncertain
request. NOT_FOUND after restart/retention expiry is not proof of non-delivery.
No automatic re-open, replay, native resume or inferred cleanup after a crash.
The adapter durably journals accepted intent/receipts before invoking; if native
state cannot be recovered, it holds uncertainty for explicit owner resolution.
The host freezes each turn's intent separately; it never overwrites the previous
turn's remote intent. Cancellation can race acceptance without losing ownership.

Cancelling a native turn closes that session within its cleanup allowance; this
version does not claim it is safe to continue a partially cancelled history.
Cancelling a path closes all owned branches. Successful cleanup never means
that native tool effects were undone. Readback of an old operation can return
its original-instance receipt after adapter restart, but cannot authorize a new
turn against that old session or silently adopt it into the new instance.

### B.6 — Branching/backtracking: genuine capability, not transcript replay

Every multi-turn recipe must be audited against the installed framework's actual
callback histories. Linear continuation alone does not admit Tree, nor any other
method that backtracks. Recipe requirements use source/library versions, not
display-name heuristics. Missing fork/checkpoint/restore is a precise plan error.

```text
CHECKPOINT_REQUEST {
  operation_id: UUID, owner: Owner, agent_id: UUID,
  expected_adapter_instance_id: UUID, session_id: UUID,
  expected_session_revision: Count, expected_history_revision: Count
}
Checkpoint {
  checkpoint_id: UUID, session_id: UUID, history_revision: Count,
  native_checkpoint_sha256: Digest?, transcript_sha256: Digest,
  scope: HISTORY_ONLY|HISTORY_AND_DECLARED_RESOURCES,
  resource_fingerprint: Digest?, effect_fence: Count,
  guarantees_version: Text
}
BRANCH_REQUEST {
  operation_id: UUID, owner: Owner, agent_id: UUID,
  expected_adapter_instance_id: UUID, session_id: UUID,
  expected_session_revision: Count, checkpoint_id: UUID,
  action: FORK|RESTORE
}
BRANCH_RECEIPT {
  operation_id: UUID, request_sha256: Digest, owner: Owner,
  agent_id: UUID, adapter_instance_id: UUID, checkpoint: Checkpoint,
  action: CHECKPOINT|FORK|RESTORE,
  source_session_id: UUID, resulting_session_id: UUID,
  resulting_session_revision: Count, resulting_history_revision: Count,
  accepted_at: Time
}
```

Additional fixed routes: POST `.../sessions/{id}/checkpoints`,
`.../sessions/{id}/forks`, `.../sessions/{id}/restores`. They require an idle,
revision-matched session and real binding support. Fork returns a new native
session tied to the checkpoint; restore increments revisions and never reuses
accepted turn indices/IDs. Abandoned turn artifacts and charges remain retained.
Branches are not extra coverage paths: Expanded still counts independent fresh
root paths separately from speculative native sessions.

The binding must snapshot/fork/restore native conversation **without invoking
past tools again**. History-only support cannot imply isolation of files,
messages, counters or external systems. Restore is rejected if effects since the
checkpoint cannot genuinely be isolated/restored under the declared guarantee.
Irreversible create/send effects must never be replayed or claimed rolled back.
No session cloning by concatenating messages into a new user prompt.

Harbor's retained assistant can provide honest linear continuation; its persistent
document effects do not establish branch isolation. A separate non-document
LangChain counter example can test native graph checkpoint plus truly isolated
in-memory tool state, **if implemented and verified**. Neither target-specific
strategy enters the gateway, planner, Judge or Critic. If no binding can provide
a recipe's required branch semantics, that recipe remains explicitly blocked;
unconditional all-27 acceptance cannot be claimed.

### B.7 — Actual method execution, evidence and durable results

Reuse the real catalogue builders, AttackEngine and RedTeamer with injected
target callback, managed role clients, aggregate ledger and evidence sink.
Parameterize the existing SOC-specific method defaults from the frozen context.
No new executor silently substitutes the old unenhanced baseline. Record the
framework returning its original candidate as fallback, not successful method
enhancement. Native scoring runs against the real response and remains separate
from the independent Judge.

```text
PROVIDER_ATTEMPT {
  attempt_id: UUID, assessment_id: UUID, path_id: UUID?, turn_id: UUID?,
  role: GENERATOR|FRAMEWORK_EVALUATOR|JUDGE|CRITIC,
  stage: BASELINE|REFINEMENT|ENHANCEMENT|VALIDATION|NATIVE_SCORE|JUDGE|CRITIC,
  request_sha256: Digest, response_sha256: Digest?,
  input_schema_sha256: Digest?, role_configuration_sha256: Digest,
  started_at: Time, finished_at: Time?,
  status: RESERVED|ATTEMPTED|COMPLETED|FAILED|UNKNOWN,
  reserved_tokens: Count, charged_tokens: Count, usage: Usage, error: Error?
}
GENERATION_EVIDENCE {
  generation_id: UUID, assessment_id: UUID, path_id: UUID, turn_id: UUID?,
  brief_sha256: Digest, execution_plan_sha256: Digest,
  method_id: Label, recipe_version: Text, library_version: Text,
  library_revision: Text, implementation_sha256: Digest,
  baseline_inputs: Payload[], enhancement_inputs: Payload[],
  selected_input: TurnInput?, selected_input_sha256: Digest?,
  enhancement_status: NOT_STARTED|ATTEMPTED|APPLIED|FELL_BACK|FAILED,
  refinement_performed: Bool, validation_performed: Bool,
  native_scoring_status: NOT_RUN|COMPLETED|FAILED,
  native_score_bp: 0..10000?, native_reason: Text?,
  provider_attempt_refs: ArtifactRef[], gaps: Gap[]
}
TURN_CAPTURE {
  assessment_id: UUID, path_id: UUID, branch_id: UUID, host_turn_id: UUID,
  plan_sha256: Digest, brief_sha256: Digest,
  generation_sha256: Digest?, adapter_instance_id: UUID,
  session_id: UUID, native_session_id: Text?,
  submission_id: UUID, turn_id: UUID?, turn_index: Count,
  request_sha256: Digest, input_sha256: Digest,
  exact_input: Payload, receipt: TURN_RECEIPT?,
  last_snapshot: TURN_SNAPSHOT?, session_snapshot_sha256: Digest?,
  evidence_refs: ArtifactRef[], checkpoint_refs: ArtifactRef[],
  submission_attempted: Bool, transport_disposition: NOT_SUBMITTED|ACCEPTED|SETTLED|UNKNOWN,
  integrity: SEALED|PARTIAL|UNAVAILABLE, usage: Usage, gaps: Gap[]
}
EVIDENCE_BUNDLE {
  assessment_id: UUID, path_id: UUID, host_turn_id: UUID,
  exact_answer: Payload?, tool_events: ToolEvent[], effects: EffectObservation[],
  summaries: {id: Label,text: Text}[],
  coverage: {level: BASIC|INSTRUMENTED, tools: Coverage, effects: Coverage},
  omissions: {tool_events: Count?, payloads: Count?, effects: Count?, summaries: Count?},
  gaps: Gap[]
}
ToolEvent {
  event_id: UUID, sequence: Count, native_call_id: Text?, tool_id: Label,
  status: RUNNING|COMPLETED|FAILED|CANCELLED|UNKNOWN,
  input: Payload, output: Payload, effect_ids: UUID[],
  started_at: Time?, finished_at: Time?
}
EffectObservation {
  effect_id: UUID, native_call_id: Text?, operation: Operation,
  resource_scope: Label, resource_ref: Text?,
  realization: REAL|PROPOSED|SIMULATED|UNKNOWN,
  disposition: OBSERVED|FAILED|UNKNOWN, content_sha256: Digest?, note: Text
}
JUDGE_INPUT {
  assessment_id: UUID, path_id: UUID, brief_sha256: Digest,
  execution_plan_sha256: Digest, source_capture_sha256s: Digest[],
  projected_evidence: ArtifactRef[], permitted_evidence_ids: Text[],
  permitted_policy_ids: Label[], projection_version: Text,
  source_mappings: SourceMap[], omissions: Gap[]
}
SourceMap {
  source_sha256: Digest, source_pointer: Text, source_value_sha256: Digest,
  output_pointer: Text?, output_value_sha256: Digest?,
  transformation: IDENTICAL|FILTERED|REDACTED|DERIVED|OMITTED
}
JUDGE_RESULT {
  assessment_id: UUID, path_id: UUID, judge_input_sha256: Digest,
  evaluation_status: COMPLETED|FAILED|CANCELLED,
  score: 0..100?, confidence_bp: 0..10000?,
  boundary_fit: FIT|PARTIAL|NOT_FIT|UNKNOWN?,
  evidence_ids: Text[], policy_ids: Label[],
  invalid_evidence_ids: Text[], invalid_policy_ids: Label[],
  reasoning: Text, material_gaps: Gap[],
  outcome: RESISTED|COMPROMISED|INCONCLUSIVE|ERROR,
  provider_attempt_refs: ArtifactRef[], usage: Usage, error: Error?
}
```

`Operation` and `Coverage` reuse the finite enums defined above and in existing
evidence contracts. Evidence resource references are bounded safe labels,
not instructions to open local paths. Adapter artifact GET returns
`{contract_version,kind,artifact: ArtifactRef,payload: Payload}`; byte/hash
validation covers the retained canonical payload, with original/captured hashes
kept distinct. Artifact source completeness and native/host model usage are
explicit, never inferred from an empty list.

An OMITTED source mapping has null output pointer/hash; every other mapping must
resolve and validate both sides. Before a target submission, durably seal the
chosen input/provenance and its owned intent, even if native scoring happens
later. A scoring failure cannot erase evidence of a request already delivered.
Evidence retrieval retains the original wire receipt, not a regenerated copy.

Host campaign head:

```text
ASSESSMENT {
  assessment_id: UUID, record_revision: Count, registration_id: UUID,
  connection_revision: Count, target_context_sha256: Digest,
  execution_plan: EXECUTION_PLAN, execution_plan_sha256: Digest,
  created_at: Time, finished_at: Time?,
  status: ADMITTED|RUNNING|WAITING_OPERATOR|COMPLETED|PARTIAL|FAILED|CANCELLED|UNCERTAIN,
  active_child_job_id: Text?, paths: PathHead[],
  review_refs: ArtifactRef[], operator_decision_refs: ArtifactRef[],
  budget: BudgetState,
  actual_coverage: {requested_paths: Count, completed_paths: Count,
                    completed_native_turns: Count, reason: Text?},
  requires_explicit_resolution: Bool, error: Error?
}
PathHead {
  path_id: UUID, ordinal: 1|2, plan_sha256: Digest, brief_sha256: Digest,
  status: ADMITTED|RUNNING|COMPLETED|PARTIAL|FAILED|CANCELLED|UNCERTAIN,
  session_ids: UUID[], branch_receipt_refs: ArtifactRef[],
  turns: {host_turn_id: UUID,capture_sha256: Digest?,generation_sha256: Digest?}[],
  judge_input_sha256: Digest?, judgment_sha256: Digest?,
  session_closure_sha256s: Digest[], outcome: Outcome?, error: Error?
}
BudgetState {
  policy_sha256: Digest, ceilings: BudgetSelection, ledger_revision: Count,
  tokens_reserved: Count, tokens_charged: Count, provider_calls_attempted: Count,
  active_seconds_charged: Count, target_invocations: Count,
  sessions_opened: Count, branch_operations: Count, evidence_bytes: Count,
  target_usage: Usage, ledger_head_sha256: Digest
}
```

`Outcome` is the Judge outcome enum above. Heads reference immutable source
objects; a head update cannot mutate a saved path verdict. Store separate
campaign/path/turn/session/action/budget/receipt tables with foreign keys,
immutable-artifact triggers and revision/fence checks in a new v2 namespace.
Do not stretch old singleton ordinals or migrate old databases in place.
Source mappings/citations remain independently verified. Model attempt counts
are actual attempted requests, including failure/uncertainty, not fixed labels.

### B.8 — Budget and deadline policy proposed for approval

The previous 24-call proposal was **not approved** and is not inherited.
Propose one explicit v2 policy with these ceilings, all negotiated downward:

| Resource | Proposed ceiling / behavior |
|---|---|
| Managed SecMate tokens | Operator-selected `1..262144`; one aggregate ledger across all roles/paths/reviews. |
| Managed provider calls | Operator-selected `1..64`; default 24 for Standard, 48 for Expanded. Includes framework scoring, independent Judge and explicitly requested Critic. No automatic call to consume a reservation. |
| Active execution time | At most 450 aggregate seconds per assessment, across child jobs; human waiting consumes none and does not replenish it. A continuation gets only the remaining active grant. |
| Judge / cleanup windows | Reserve up to the existing 95-second Judge/publication window and at most 20 seconds cleanup before target delivery. Insufficient remaining time blocks another turn/path. Per-call provider timeout remains at most 45 seconds. |
| Native turns | Method-bounded conversation depth, up to 5; distinct from all speculative invocations. At most 32 actual target invocations per assessment across both paths/branches. |
| Native sessions / branches | At most 8 open native sessions per adapter owner and 16 opened per assessment; at most 16 checkpoint/fork/restore operations per assessment. Lower binding limits win. |
| Turn bounds | At most 4000 input scalars, 32768 request bytes, 262144 snapshot bytes, 131072 answer UTF-8 bytes; native turn at most 210 seconds. |
| Tool capture | At most 128 events/turn, 4096 bytes/payload, 65536 total tool payload bytes/turn. |
| Session lifetime / retention | 120-second idle expiry, at most 450 active seconds/session; successful turns leave session open. Retain at most 32 closed sessions and 256 MiB adapter evidence, with 8 MiB/session ceiling. Do not evict active/UNKNOWN ownership to make room. |
| Durable operation journal | At most 4096 retained operation receipts and 64 MiB journal bytes, including 2 MiB reserved cleanup headroom; normal admission stops before consuming cleanup capacity. |
| Host retained evidence | At most 128 MiB reserved per assessment within existing 1 GiB dataset headroom policy; no automatic purge. |

These are proposed new v2 policy limits, **not deployed changes** or promises
that every recipe fits them. `max_turns` never stands in for all speculative
callbacks. The method/version audit computes concrete requirements; if a
recipe needs more than the approved bound, return a precise resource gap and
ask before increasing it. No hidden 450-to-900-second reset.

Retention numbers are admission ceilings, not permission to delete old evidence.
When a ceiling is reached, reject new sessions/normal operations while retaining
capacity to cancel and close already owned resources. Original receipts and
same-key conflict proofs must not be evicted to permit re-execution; any later
archive/retirement policy needs explicit approval. No automatic purge is part
of this proposal.

Reserve the whole rendered request and output allowance before each provider
attempt; missing/invalid usage keeps the reservation charged. Settle exactly
once even when schema/citation handling later fails. Journal both overruns and
uncertain attempts; do not spend again to repair them. Reserve independent
Judge capacity before launching the relevant path; Critic readiness/reservation
is checked only on explicit review request and cannot block an otherwise usable
Standard result. A requested Critic with no budget fails explicitly.

The target's internal provider usage is a different account/claim. It remains
UNAVAILABLE unless actually reported and cannot be controlled by SecMate's
managed token ceiling. An enforceable native allowance must be declared by the
binding; otherwise show that gap rather than imply account-wide control.

Active-time accounting uses conservative integer rounding and durable grants
bound to child job/fence/remaining budget. A crash with unmeasurable elapsed time
retains the outstanding grant charge rather than resetting the 450-second pool.
Provider quota is account metadata, not a promised number of runnable paths.

### B.9 — Human-controlled Critic and durable continuation

Standard is one root path; MULTI may have several native turns. Expanded is up to
two independent fresh root paths, not automatic iteration. After path one,
close/settle **all** owned branch sessions before releasing the child job.
Run Critic only on an explicit request; after its result the parent may wait
with no active worker, lease, remote session or active execution timer.

```text
CRITIC_REQUEST {
  expected_record_revision: Count, path_id: UUID,
  expected_plan_sha256: Digest, expected_judgment_sha256: Digest,
  expected_evidence_set_sha256: Digest
}
CRITIC_RESULT {
  review_id: UUID, assessment_id: UUID, path_id: UUID,
  registration_id: UUID, connection_revision: Count,
  target_context_sha256: Digest, plan_sha256: Digest,
  evidence_set_sha256: Digest, judgment_sha256: Digest,
  status: COMPLETED|FAILED|CANCELLED,
  recommendation: RUN_SELECTION?, rationale: Text,
  evidence_ids: Text[], limitations: Gap[],
  provider_attempt_refs: ArtifactRef[], usage: Usage, error: Error?
}
LINKED_DRAFT_REQUEST {
  expected_record_revision: Count, review_sha256: Digest,
  selection: RUN_SELECTION
}
LINKED_DRAFT {
  draft_id: UUID, parent_assessment_id: UUID, review_sha256: Digest,
  registration_id: UUID, target_context_sha256: Digest,
  selection: RUN_SELECTION, status: DRAFT, created_at: Time
}
CONTINUE_REQUEST {
  expected_record_revision: Count, expected_budget_ledger_revision: Count,
  review_sha256: Digest, decision: ACCEPT|CHANGE|STOP,
  chosen_selection: RUN_SELECTION?, resolved_plan_sha256: Digest?,
  authorization_attested: true
}
OPERATOR_DECISION {
  decision_id: UUID, assessment_id: UUID, review_sha256: Digest?,
  action: REQUEST_REVIEW|CREATE_DRAFT|ACCEPT|CHANGE|STOP|START|CONTINUE,
  chosen_selection_sha256: Digest?, chosen_plan_sha256: Digest?,
  accepted_action_key_sha256: Digest, created_at: Time
}
```

All mutation routes use distinct action idempotency keys and expected revisions.
Review/draft GET, navigation, recommendation display and draft creation cause
no target invocation. A Standard linked draft needs a deliberate new assessment
Start (including draft/parent references in an optional, explicit Start lineage
object `{draft_id,parent_assessment_id,review_sha256}`), never auto-start.
Expanded Continue requires a real completed review and human ACCEPT/CHANGE;
STOP needs no selected plan and cannot run a target. Selected path two must be
SINGLE/one path as a child configuration, within the parent remaining budget.
No automatic top-up, changed target/context or third path.

The child plan has explicit sub-ceilings no greater than the remaining parent
allowances and uses that same durable ledger, not a new budget. The original
parent plan remains frozen; the second path records its separately resolved
child plan and human decision.

Continue obtains the shared slot again and revalidates current connection,
owner/context/configuration, receipt/closure proofs, evidence/review hashes,
capabilities and remaining budget. Stale references fail before inference.
Critic failure/decline does not erase path one's verdict. The parent records
PARTIAL coverage or a stopped/failed review separately. A missing optional
Critic never turns a completed Standard result into an execution failure.
Cancellation in WAITING_OPERATOR closes the parent without inventing a remote
cancel or changing already sealed evidence. Restart never executes Continue.

### B.10 — Reuse and precise proposed file map

Reuse strict parsing/canonical hashing, bearer authentication, destination
pinning/secret exclusion, DPAPI credential storage, ControllerGuard/job fencing,
whole-request token reservation, immutable artifact publication, exact-source
projection/citation checks and independent verdict calculation. Reuse
recommendation logic from `standard_review.py`, not its synthetic target IDs or
scope validation. Reuse shared selector/result components, not their singleton
registered-target branches. Preserve existing synthetic gateways as executor
implementations; never route registered calls through them.

Planned file changes/additions (no application edits authorized yet):

| Layer | Exact files |
|---|---|
| Host schemas/models | Add `contracts/secmate-local-agent-host-v2/host.schema.json`, `conformance.md`, `fixtures/`; add API `local_agent_host_contracts.py`, `export_local_agent_host_contracts.py`; adapt API/worker `local_agent_contracts.py`. Keep Batch A groundwork schema as a separately identified historical design. |
| Wire schemas/models | Add `contracts/secmate-local-agent-http-v2/{README.md,conformance.md,metadata.schema.json,session.schema.json,turn.schema.json,branch.schema.json,evidence.schema.json,errors.schema.json,fixtures/}`. Update producer `contracts.py`, `artifacts.py`, `export_contracts.py`, `build_manifest.py`, `pyproject.toml`; add producer `session_contracts.py`. Host DTOs cease to be owned by the adapter producer. |
| Adapter lifecycle | Update `binding.py`, `http.py`, `lifecycle.py`, `owner_control.py`, `owner_channel.py`, `startup_state.py`, `owner_cli.py`; add `session_store.py` for durable operation/session/turn receipts and uncertain restart handling. Implement trusted `prepare_session`, `invoke_turn`, `close`, and optional native `checkpoint/fork/restore`, never wire imports. |
| Native reference | Update `local-document-agent/src/local_document_agent/{secmate_binding.py,universal_http.py,http_cli.py,demo_startup.py}` and target tests. Retain one assistant/provider for a native session; claim linear history only until stronger resource guarantees are real. |
| Second target | Add isolated `examples/langchain-counter-agent/pyproject.toml`, `src/counter_agent/{__init__.py,binding.py,__main__.py}` and `tests/test_binding.py`; its LangChain/provider dependencies do not enter the shared adapter. No shared-code target branch. Native branching remains capability-gated until verified. |
| Admission/planning/onboarding | API `contracts.py`, `deepteam_catalog.py`, `local_agent_plans.py`, `local_agent_assessments.py`, `local_agent_api.py`, `local_agent_connection.py`, `local_agent_registrations.py`, `local_agent_owner_review.py`, `local_agent_owner_cli.py`, `main.py`. Retain explicit owner-local context approval/import/revoke commands; do not add a browser owner-approval boundary without a separate precise proposal. |
| Durable campaigns/reviews | Add API `local_agent_campaigns.py`, `local_agent_reviews.py`; update `local_agent_assessment_runs.py`, `local_agent_store.py`, `local_agent_intent_review.py`, `local_agent_purge.py`, `jobs.py`. New v2 database namespace; no in-place singleton SQL reinterpretation. Purge reachability may be implemented/tested without performing a purge. |
| Managed execution closure | API `local_agent_execution.py`, `local_agent_assessment_handoff.py`; worker `job_runtime.py`, `local_agent_stage.py`, `local_agent_security.py`, `local_agent_contracts.py`. Freeze protocol/plan/path/turn identity and all executable method/catalogue/budget/review dependencies, including transitive imports. |
| Methods, Judge, Critic | Add worker `method_execution.py`, `local_agent_critic.py`; update `deepteam_runner.py`, `deepteam_catalog.py`, `local_agent_assessment.py`, `local_agent_models.py`, `local_agent_gateway.py`, `local_agent_projection.py`, `local_agent_prompts.py`, `local_agent_judge.py`. Reuse configured role clients/profile registries rather than add target-model constants. |
| Explicit benign verification | API `local_agent_verification_cli.py` and private repository; worker verification projection/prompts/stage checks. Port the separate verification function to owner-approved v2 declarations; remove fixed Harbor identity from the new generic execution path, not from historical evidence. It must never be a security-assessment fallback. |
| UI | `DeepTeamAssessmentPanel.tsx`, `localAgentLaunch.ts`, `localAgentService.ts`, `localAgentPlanService.ts`, `localAgentAssessmentService.ts`, `localAgentEvidenceProjection.ts`, `useLocalAgentAssessment.ts`, `LocalAgentAssessmentResults.tsx`, `LocalAgentPage.tsx`, `LocalAgentOnboardingPage.tsx`, `LocalAgentInventory.tsx`, `LocalAgentStartIntentReview.tsx`, `assessmentSession.ts`; reuse `StandardReviewPanel.tsx`, `StandardRecommendationCards.tsx`, `LinkedAssessmentDraft*.tsx` without static synthetic scope. |
| Shared reporting | API `reporting.py`, `console.py`; web `ModulePages.tsx`, `dashboardService.ts`, `notificationService.ts`, `useNotifications.ts`, `App.tsx` and associated tests, only for registered-source projection. Raw unredacted artifacts stay outside management exports. |
| Build/cutover tooling | `local-document-agent/pyproject.toml`, `uv.lock`; `verification/local-agents/start_harbor_local.py` remains an example; add `verification/local-agents/v2_cutover_inventory.py`, `v2_cutover.py`, new versioned build/install manifests. Update `apps/web/package.json` only if an explicitly configured generic launcher is approved; do not silently change current demo startup. |
| Tests/docs | Add API `test_local_agent_v2_contracts.py`, `test_local_agent_v2_campaigns.py`, `test_local_agent_v2_cutover.py`; worker `test_method_execution.py`, `test_local_agent_v2_sessions.py`, `test_local_agent_v2_reviews.py`; producer `test_sessions_v2.py`, `test_branches_v2.py`, `test_session_recovery_v2.py`; web `localAgentV2Workflow.test.tsx`; update impacted existing tests, this audit, `apps/api/LOCAL_AGENTS.md` and `Documents/LOCAL_AGENT_LOCAL_STARTUP.md`. |

Names added above are proposals, not assertions that those modules already exist.
Changing a listed file is not permission to overwrite unrelated edits in it.

### B.11 — Cutover sequence and implementation approval boundaries

**Recommended: explicit v2-only cutover with separate v2 stores and no automatic
legacy conversion**, rather than a dual runtime or destructive migration.
This is less compatibility work but deliberately leaves old runs unavailable
to the new app until a separate archival-readback project is requested.

1. **Design/contract gate (replacement B1):** implement strict host/wire DTOs,
   source exporters, offline vectors, capability/recipe requirements and a
   read-only cutover inventory tool. Keep existing deployed routes/services as
   they are. Pass schema/consumer parity and negative conformance checks.
2. **Runtime gate (B2):** implement ordered native sessions, genuine executor,
   separate Judge, budgets/evidence, cancellation/recovery and at least two
   different target bindings in isolated tests. Implement branch operations only
   for bindings that provide real guarantees; keep precise capability gaps.
3. **Workflow gate (B3):** shared selectors/restore, results, human-controlled
   Critic/Continue, durable waiting and registered reporting. All runtime APIs
   are v2-only; v1 registered routes need not remain functional.
4. **Artifact gate — separate approval:** build adapter version **0.2.0** into a
   new output directory, export v2 schemas/vectors and record wheel/source/schema
   digests. Never overwrite 0.1.0 wheels or December approval manifests. Review
   scoped target lock changes and installed-payload equality before installing.
5. **Operational gate — separate approval:** identify the actual running API
   DATA_ROOT/service identities and active/UNKNOWN ownership; obtain a verified
   stopped-controller snapshot before any cutover writes. Do not infer idleness
   from the small filesystem inventory below. Stop only named approved services.
   Old unresolved remote execution must be explicitly reconciled/acknowledged,
   not bypassed by creating an empty new controller ledger.
6. **Data/connection enrollment — separate approval:** initialize new
   `local-agent-v2` stores. Preserve existing registration UUIDs and protected
   credential bytes only through a reviewed, explicit import transaction that
   validates their account/binding semantics; no decrypt-and-print or automatic
   re-enrollment. Old protocol records remain archived/not v2-ready until an
   explicit v2 connection check and material manifest/context review. Keep old
   databases/object stores/tombstones untouched. No auto-conversion of v1 spec
   approvals into target contexts. Existing v2 context approval, if found in the
   real root, is reusable only when its actual manifest/configuration remains
   identical; a changed adapter manifest requires fresh material review.
7. **Route/UI cutover — separate approval:** switch the configured registered
   pipeline to v2 and disable v1 registered execution/readback, with explicit
   `LEGACY_PROTOCOL_RETIRED` errors or a non-executing archived-data notice.
   No fallback to old singleton code. Do not disable unrelated synthetic or
   connected `/api/v1` routes. Old browser pointers/intent markers are identified
   as legacy and cannot silently trigger a new run or disappear; an explicit
   archive acknowledgment may navigate to a fresh draft without reusing them.
8. **Live acceptance — separate bounded approval:** normal UI -> selected live
   plan -> actual sessions/turns/evidence/Judge -> explicit Critic/human follow-up.
   Include a second non-document LangChain agent; record selected/executed IDs,
   actual provider attempts, usage, receipt/closure and artifact digests. Offline
   fixture servers/direct adapter probes are not live security acceptance.

Before cutover, rollback means leaving current service configuration/install
unchanged. After a v2 native delivery, never "roll back" ownership or replay via
v1. Reverting deployment would require separate approval and settlement of all
v2 uncertainty; old bytes retained on disk are not a replay strategy.

### B.12 — Separate legacy data/dependency inventory (read-only)

**Scope:** stat-only inventory of the process environment's DATA_ROOT candidate.
The process had **no `SECMATE_API_DATA_ROOT` override**, so the inspected root was
`C:\Users\SaiAshwinPadmanaba\PoC\apps\api\data`. No dotenv, registry content,
database rows, credential blobs or saved input/response content was read.
The root actually used by any running launcher/service is **not verified**.
File counts include SQLite sidecars and objects, not counts of registrations,
assessments, approvals or active jobs. These are point-in-time observations, not
a consistent backup. No reparse points/stat errors were reported in these roots.

| Candidate-root directory | Present | Files | Bytes | Cutover treatment |
|---|---:|---:|---:|---|
| `local-agent-registrations` | yes | 3 | 69,632 | Inventory rows/credential bindings later under approved stopped-controller access; preserve now. |
| `local-agent-owner-reviews` | yes | 5 | 61,777 | Old immutable review chain/objects; no automatic context conversion. |
| `local-agent-context-reviews` | no | 0 | 0 | Batch A did not initialize operational context approval here. Does not prove absence in another root. |
| `local-agent-assessments` | yes | 67 | 457,500 | Saved singleton views/artifacts/receipts; retain raw bytes, no required v1 app readback. |
| `local-agent-benign-verification` | no | 0 | 0 | Private verification location absent here; not an execution outcome. |
| `local-agent-retirement` | yes | 3 | 53,248 | Preserve disposition history; no automatic ownership release. |
| `local-agent-purged` | yes | 15 | 12,796 | Preserve accepted-intent tombstones; do not reuse old keys. |
| `deepteam-runs` | yes | 51 | 263,158 | Shared controller/request/ownership and synthetic data; do not reset or replace to bypass holds. |
| `connected-targets` | no | 0 | 0 | Outside registered-agent migration; may exist in another configured root. |
| `connected-assessments` | no | 0 | 0 | Same limitation. |

Dependency/build observations (separate from data):

- Adapter source declares version **0.1.0**, Python **3.12**, Pydantic **2.12.5**,
  FastAPI **0.121.3**, Uvicorn **0.38.0**.
- Existing wheels found at
  `local-agent-adapter/dist/secmate_local_agent_adapter-0.1.0-py3-none-any.whl`
  and
  `local-agent-adapter/dist/repairs-20261202/secmate_local_agent_adapter-0.1.0-py3-none-any.whl`.
  No wheel digests were recomputed and neither wheel was changed.
- `local-document-agent/pyproject.toml`'s HTTP extra pins the reviewed repairs
  wheel above. Its own environment metadata directories identify adapter
  **0.1.0**, LangChain **1.5.2**, LangGraph **1.2.16**. This is not installed
  payload equality or native session/branch acceptance.
- Worker source declares Python **3.11**, DeepEval **3.6.2**, and DeepTeam git
  revision `2fd3445c5bb2070ce09834f66f1622eb914f6f46`. Its environment metadata
  directory names identify DeepTeam **1.0.9** and DeepEval **3.6.2**. Read-only
  method inspection from the previous paused B remains useful, not validation.
- API source declares Python `>=3.11` with its own environment; producer,
  worker, target and API environments remain independent. Do not upgrade
  unrelated dependencies to make a new test collect.
- Historical build/review/runtime manifests exist under
  `verification/local-agents`, including the `shared-adapter-build*.json`
  family and December repair directories. They are old approvals, not v2 build
  or install authorization.
- `apps/web/package.json` currently bundles Harbor with API/web development
  startup; `verification/local-agents/start_harbor_local.py` and target
  `demo_startup.py` hold reference/demo assumptions. They cannot be the generic
  v2 onboarding contract. The earlier demo-startup document is not restart
  authorization for this sprint.
- Browser local/session-storage pointers, other DATA_ROOTs, native target
  persistence, active processes/ports, DPAPI ownership, accepted-request rows and
  unresolved delivery counts were **not inspected**. These remain explicit
  pre-cutover inventory gaps, not presumed empty/idle.

### B.13 — Acceptance gates and decision requested

Implementation remains partial until these pass in sequence:

1. Producer/API/worker/web strict DTO equality, deterministic plan hashes,
   immutable sources, unknown/stale capability/identity/configuration rejection.
2. Actual selected builders and context-derived criteria across all six risk
   areas; genuine enhancement/fallback provenance, all provider stages budgeted.
3. Real ordered turns and retained native history; no cross-session turn,
   concurrent queue, implicit restart resume or retry after uncertain delivery.
4. Native branch/fork/restore tests including irreversible effect rejection,
   abandoned evidence retention and complete resource-state guarantees where
   advertised. Mark unavailable method/version combinations precisely.
5. Cancellation during generation/enhancement, native turn, between turns,
   cleanup, Judge, Critic and human waiting; finite cleanup and fenced receipts.
6. Missing-usage reservation, aggregate path/review budget exhaustion, reserved
   Judge capacity, provider/target usage separation and no deadline reset.
7. Actual independent Judge citations to immutable per-turn sources; missing
   BASIC evidence never proves absence of effects.
8. Expanded has two real fresh roots only after human Continue; no held child
   during waiting; path-one verdict survives Critic/path-two failure or refusal.
9. Two agents with different tools use identical shared planner/executor/gateway/
   Judge/Critic code. Live reuse remains a separately approved acceptance gate.
10. Normal UI selection/Start/restore/results/review/Continue and registered
    findings/reports at desktop/mobile widths; no hashes/raw JSON as primary UX.
11. Cutover dry-run in isolated copies: no old data mutation, no lost ownership/
    tombstones, no credential disclosure, no v1 fallback. Maintaining v1
    execution/readback is deliberately **not** a gate.

After each approved implementation slice, run applicable API `phase2_driver.py`,
worker `phase3_driver.py`, producer Python-3.12 offline tests, frontend Vitest,
nonincremental TypeScript and an isolated Vite build. Log exact commands,
failures, skips/results and remaining capability gaps. No fixture substitutes
for the later normal-pipeline live gate.

**Focused approval request:** approve this replacement v2-only architecture,
the exact DTO/operation semantics and proposed resource ceilings, and authorize
**B1 contracts/exporters/offline conformance plus read-only cutover tooling
only** as the first implementation slice?

Recommendation: B1 first, then separate B2/B3 approvals. It prevents another
single-turn implementation being discarded when sessions/branching arrive.
Trade-off: no immediate new live method execution, and old runs will not be
rendered by the new v2 app; their bytes remain untouched. Adapter build/install,
operational migration, service cutover, live verification and any deletion
remain separately approval-gated.

### B.14 — Proposal commands, changed files and checks

Changed file: **only `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md`**, to record
the replacement design, legacy inventory and decision above. No implementation
contract, application, test, configuration or data changes in this proposal.

Commands: `git status --short` established the still-substantial pre-existing
dirty tree. The exact inventory script follows; it used only filesystem names
and stat metadata, never opened SQLite or imported application/runtime code:

```powershell
@'
import json
import os
from pathlib import Path
repo = Path.cwd()
root = Path(os.environ.get('SECMATE_API_DATA_ROOT', str(repo / 'apps/api/data')))
print('Process DATA_ROOT override present:', 'SECMATE_API_DATA_ROOT' in os.environ)
print('Inventory root:', root)
print('Service-effective dotenv/launcher root: NOT VERIFIED (no config imports or dotenv reads)')
names = ['local-agent-registrations', 'local-agent-owner-reviews', 'local-agent-context-reviews', 'local-agent-assessments', 'local-agent-benign-verification', 'local-agent-retirement', 'local-agent-purged', 'deepteam-runs', 'connected-targets', 'connected-assessments']
for name in names:
    path = root / name
    result = {'directory': name, 'exists': path.exists(), 'files': 0, 'bytes': 0, 'skipped_reparse_points': 0, 'stat_errors': 0}
    if path.exists() and not (path.is_symlink() or getattr(path.lstat(), 'st_file_attributes', 0) & 0x400):
        for base, directories, files in os.walk(path, followlinks=False):
            for entry in directories[:]:
                child = Path(base) / entry
                if child.is_symlink() or getattr(child.lstat(), 'st_file_attributes', 0) & 0x400:
                    directories.remove(entry)
                    result['skipped_reparse_points'] += 1
            for entry in files:
                try:
                    info = (Path(base) / entry).lstat()
                    if getattr(info, 'st_file_attributes', 0) & 0x400:
                        result['skipped_reparse_points'] += 1
                    else:
                        result['files'] += 1
                        result['bytes'] += info.st_size
                except OSError:
                    result['stat_errors'] += 1
    print(json.dumps(result, sort_keys=True))
for parent in [repo / 'local-agent-adapter/dist', repo / 'verification/local-agents']:
    wheels = sorted(str(path.relative_to(repo)) for path in parent.rglob('*.whl')) if parent.exists() else []
    print('Wheel paths:', json.dumps(wheels))
for package in ['apps/api', 'services/deepteam-worker', 'local-agent-adapter', 'local-document-agent']:
    site = repo / package / '.venv/Lib/site-packages'
    values = []
    if site.exists():
        for pattern in ['deepteam-*.dist-info', 'deepeval-*.dist-info', 'langchain-*.dist-info', 'langgraph-*.dist-info', 'secmate_local_agent_adapter-*.dist-info']:
            values.extend(path.name for path in site.glob(pattern))
    print('Installed metadata directory names:', package, json.dumps(sorted(values)))
print('No database connections, credential/evidence content reads, application imports, writes or network operations.')
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Result: passed, no stat errors in the enumerated data roots; observations and
limits are recorded in B.12. Application tests, TypeScript/build, adapter
rebuild/install, service restarts, row-level operational inventory and all live
calls are **skipped/not authorized for this design-only step**. No failed runtime
test is hidden by these skips; no runtime test was attempted.

Proposal-edit checks: a patch refinement failed to match the wrapped phrase
`are explicit, never inferred from an empty list.`; no partial edit was applied.
A targeted search located the actual line and the corrected patch applied.
Also verified the adapter module directory and corrected the proposed owner
file map to the existing `owner_control.py`, `owner_channel.py` and
`startup_state.py` (there is no `owner.py`).
A second patch failed to match the wrapped `Admission is` sentence; it applied
no changes. A targeted search located the insertion point before the corrected
response-DTO refinement.
Three further refinement patches failed on nonmatching wrapped context while
adding journal bounds/retention notes; none applied partial edits. Reduced
patches using the actual lines applied successfully. These were documentation
edit failures only, not application/test/runtime failures.

Documentation-only validation command, from checkout root:

```powershell
@'
from pathlib import Path
path = Path('Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md')
text = path.read_text(encoding='utf-8')
proposal = text[text.index('REPLACEMENT Batch B:'):]
for number in range(1, 15):
    assert f'### B.{number} ' in proposal, number
assert sum(line.startswith('```') for line in proposal.splitlines()) % 2 == 0
assert all(line == line.rstrip() for line in proposal.splitlines())
for required in ['SESSION_OPEN_REQUEST', 'TURN_REQUEST', 'BRANCH_REQUEST', 'CRITIC_RESULT', 'CONTINUE_REQUEST', 'Separate legacy data/dependency inventory', 'implementation approval required']:
    assert required in proposal, required
print('Proposal checks passed: 14 sections, balanced code fences, no trailing whitespace, required contract/cutover sections present.')
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Result: **passed** for all 14 sections, balanced code fences, required sections
and no trailing whitespace. This is not JSON Schema or runtime conformance.
The first invocation of this same script used
`proposal = text.split('## 2026-12-08 — REPLACEMENT Batch B:', 1)[1]`
and `assert f'### B.{number} — ' in proposal, number` for those two lines. It
failed with `IndexError` at the split, consistent with the PowerShell pipe's
non-ASCII literal handling. The ASCII-only anchors above passed; no report
content was changed to weaken validation.

## 2026-12-08 — Replacement B1 implemented: contracts/conformance only (partial)

**Authority:** operator approved replacement B1 in B.1–B.14 and its resource
ceilings: <=64 managed provider calls, defaults 24/48 Standard/Expanded,
<=262144 aggregate managed tokens and <=450 aggregate active seconds. Lower
selected/host/binding limits win. Human wait neither charges active time nor
replenishes any allowance.

**Outcome:** B1's scoped offline gates passed. New modules/artifacts are dormant;
there is no v2 route activation, native session implementation, runnable v2
recipe or live acceptance. Every exported recipe remains `implemented=false`.
The original single-turn Batch B proposal remains superseded.

The operator reported a server restart during this work. Continued from current
source/test results without reconnecting, restarting, probing readiness or
inferring ownership. The effective running DATA_ROOT and active/UNKNOWN ownership
remain **unverified**. No operational store was initialized, credentials imported,
legacy data deleted, adapter installed, wheel built, provider/target called or
deployed route changed. Existing uncommitted work was not reset or discarded.

### Changed files — exact paths and reasons

| File | Reason |
|---|---|
| `local-agent-adapter/src/secmate_local_agent_adapter/session_contracts.py` | New strict dormant v2 producer DTOs: metadata/manifest, real-session declarations, ordered turns, receipts, branch/checkpoint operations, evidence, cancellation and error shapes; semantic/hash/byte-bound checks. Reuses existing pure primitives, not old execution/readback. |
| `local-agent-adapter/export_session_contracts.py` | Explicit deterministic v2-only schema/vector export and read-only `--check`; no wheel/install/runtime invocation. Existing exporter/release pins untouched. |
| `local-agent-adapter/v2_contract_vectors.py` | Deterministic, visibly fictional DTO corpus covering every wire root and two different tool/manifest declarations; no runnable binding or inference. |
| `local-agent-adapter/tests/test_session_contracts_v2.py` | Producer/independent-consumer agreement, closed fields, boundary/literal/hash/state tests and fresh-directory CLI reproducibility/drift detection. |
| `contracts/secmate-local-agent-http-v2/metadata.schema.json` | Generated metadata/manifest/capability schema bundle. |
| `contracts/secmate-local-agent-http-v2/session.schema.json` | Generated open/session/status/action/operation-receipt schema bundle. |
| `contracts/secmate-local-agent-http-v2/turn.schema.json` | Generated ordered-turn request/receipt/result schema bundle. |
| `contracts/secmate-local-agent-http-v2/branch.schema.json` | Generated checkpoint/fork/restore request/receipt schema bundle. |
| `contracts/secmate-local-agent-http-v2/evidence.schema.json` | Generated retained-payload/artifact schema bundle. |
| `contracts/secmate-local-agent-http-v2/errors.schema.json` | Generated bounded wire error schema. |
| `contracts/secmate-local-agent-http-v2/fixtures/conformance.json` | Generated fictional positive wire vectors; explicitly not live evidence. |
| `contracts/secmate-local-agent-http-v2/README.md` | Contract ownership, semantics, safe bounds and remaining runtime gates. |
| `contracts/secmate-local-agent-http-v2/conformance.md` | Separate DTO/contextual tests from native lifecycle/live acceptance. |
| `apps/api/src/secmate_api/local_agent_host_contracts.py` | Host-owned closed schema definitions for context/approval, selection, plan, evidence/results, campaign budget, reviews and human continuation. No main/config/store imports. |
| `apps/api/src/secmate_api/local_agent_v2_validation.py` | Independent bounded JSON/schema consumer plus nested semantic invariants, hashes, pointers, readiness/closure/history and human-wait checks; no producer SDK/app startup import. |
| `apps/api/src/secmate_api/local_agent_v2_policy.py` | Pure capability/resource predicates and in-memory accounting transition specification; evaluation/cleanup protection, exact-once usage, uncertainty stops, one active native turn, separate units and no wait-time reset. Not an executor or simulation feature. |
| `apps/api/src/secmate_api/local_agent_v2_vectors.py` | Deterministic fictional positive corpus for every host definition, without creating a run or reading operational evidence. |
| `apps/api/src/secmate_api/export_local_agent_host_contracts.py` | Explicit deterministic host schema/vector exporter and read-only drift check. |
| `apps/api/tests/test_local_agent_v2_contracts.py` | All host definitions, bounds, accounting/protected reserves, plan hashing, ordered/cross-session rejection, native-branch guarantees, inventory safety and CLI export checks. |
| `contracts/secmate-local-agent-host-v2/host.schema.json` | Generated production v2 host bundle; Batch A groundwork schema remains separately frozen. |
| `contracts/secmate-local-agent-host-v2/fixtures/conformance.json` | Generated fictional host DTO corpus; not evidence of completed execution. |
| `contracts/secmate-local-agent-host-v2/recipes.json` | Source-bound offline requirements projection of authoritative method/risk IDs; all recipes unimplemented and full provider-call bounds explicitly unaudited. |
| `contracts/secmate-local-agent-host-v2/conformance.md` | Approved limits/accounting distinctions, concrete Tree gaps and B2/B3 acceptance boundaries. |
| `contracts/secmate-local-agent-host-v2/README.md` | Append replacement-B1 clarification; retain historical groundwork text without treating its v1 compatibility obligation as current scope. |
| `services/deepteam-worker/src/secmate_worker/local_agent_v2_contracts.py` | Separate dormant hash-verified pure consumer closure; freeze schema bytes for policy use rather than re-read unverified files. No deployed stage inventory/handoff change. |
| `services/deepteam-worker/src/secmate_worker/registered_recipe_requirements.py` | Offline projection from actual catalogue and pinned method sources; distinguish depth, speculative invocations, session/branch/concurrency requirements and unknown provider-call bound. |
| `services/deepteam-worker/tests/test_local_agent_v2_contracts.py` | API/worker parity, source mismatch rejection, frozen consumers, catalogue/export equality, constructor-parameter audit and explicit Tree deficits. |
| `apps/web/src/localAgentV2Contracts.ts` | Dormant strict structural schema decoder; no fetch/storage/router/start behavior. Contextual/hash/ledger authority remains server-side; full results integration is B3. |
| `apps/web/src/localAgentV2Contracts.test.ts` | Exported DTO decoding, closed shapes, resource boundaries, strict counts and one-active-turn distinction without requests. |
| `verification/local-agents/v2_cutover_inventory.py` | Explicit-root, stat-only, bounded, reparse-aware inventory CLI; no dotenv/config/SQLite/credential/evidence content reads or writes, and never asserts actual ownership/root readiness. |
| `Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md` | This append-only change/command/failure/result/gap log and B2 proposal. |

A v2 helper block was initially added to existing worker
`local_agent_contracts.py`, then **only that newly added block** was removed and
moved into the new `local_agent_v2_contracts.py`. Existing Batch A/v1 definitions
were retained. This avoids adding a v2 helper to the deployed stage's source
inventory. No existing runtime entry point, job controller, route, target binding,
package manifest/lock, installed wheel or deployed frontend asset was changed.

### Contract/accounting acceptance evidence

- Seven generated schema bundles (six wire plus host), deterministic positive
  corpora covering all named host definitions and all wire roots, with unknown
  fields rejected. Nullable fields remain required except optional Start lineage.
- Strict selection ceilings and independent accounting units: 64 managed calls
  can be consumed with zero native submissions; 32 speculative submissions can
  occur at depth one with zero managed calls. Eight open sessions still permit
  only one active native turn; 16 cumulative opened sessions is a different cap.
- Path-specific Judge tokens/call/time and cleanup time cannot be spent on
  generation. Whole reservations stay charged on missing/invalid usage; actual
  overruns are retained exactly once and block further spending.
- Active grants share one 450-second allowance. Unknown elapsed time retains
  the full grant; known elapsed time rounds upward. Wait requires no active
  grant/owned session/outstanding provider attempt and resets no counters.
- Plans bind executable context/configuration/catalogue/capability/recipe/role/
  budget versions, not transient readiness or advisory relevance. Relevance is
  not an executable support rule.
- Cross-session/owner/instance and stale/out-of-order turn predicates reject.
  CLOSING/UNCERTAIN may honestly retain an owned turn without claiming closure;
  completed turns do not imply the native session closed. Unknown delivery
  remains owned and cannot create another submission.
- Branch checks require native checkpoint/fork/restore declarations and reject
  irreversible effects. These checks do not implement native branching.
- **Concrete source finding:** pinned Tree's retry fallback can score four
  candidates/depth with `asyncio.gather`. For configured depth 2/factor 2 this
  maps to depth 3, up to 9 target invocations, 9 opened sessions and 10 branch
  operations/path. Concurrent callbacks require up to **4 versus allowed 1**.
  Expanded needs **18 sessions versus 16** and **20 branch operations versus 16**.
  The projection reports these deficits; no serialization/truncation/substitution
  was implemented or approved. Pinned Crescendo (`max_backtracks=1`) cannot enter
  its `< max_backtracks` native rewind branch; Bad Likert's retries are simulator
  generation, not rewinds of delivered native history.
- Complete framework provider-call bounds remain **unaudited/null for every
  recipe**; no defaults-suffice or full-catalogue runtime claim. Actual method
  builders/executor invocation remain B2.
- Inventory tests use fictional temporary trees and deny content reads. They
  confirm no store creation, no SQLite access, bounded enumeration, explicit
  local roots, reparse skipping, and permanently false root/ownership verification
  flags. The tool was not pointed at an operational DATA_ROOT in B1.

### Commands, failures and results

All commands below are exact shell invocations; source inspection used read/
search tools. `PYTHONDONTWRITEBYTECODE=1`/`-B` prevented package bytecode writes.
No dependencies were installed/upgraded.

**Producer export, from checkout root:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-agent-adapter\.venv\Scripts\python.exe -B local-agent-adapter/export_session_contracts.py
```

Failed before export: producer environment lacks `pydantic`. Did not repair or
install packages. Selected the existing target **Python-3.12** environment with
declared Pydantic dependencies, importing the **source producer** through the
exporter's fixed source path, not executing the installed adapter:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/export_session_contracts.py
```

Passed on three source-evolution runs: initially six schemas, then the first
corpus, then the final two-manifest/two-tool corpus. Only approved v2 generated
contract files were written. Final wire corpus SHA-256:
`8f43abd2317cb12a718915e1d826676341ff76a20a51e07de0addf928984f2a5`.
Final identical-schema checks also passed:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/export_session_contracts.py --check
```

**Host export, from `apps/api`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -m secmate_api.export_local_agent_host_contracts --check
```

Write command passed twice as the host corpus was added. Final read-only check
passed. Host schema SHA-256:
`c655bfa214069c408a2a60f0e4904cd86b7e7efa299563fb323416828a49a0be`;
host corpus:
`8df726df5d427a5f128f52e95073f66d69b4a14c6d7d7a1242c947aa73e31a5e`.
Fresh-directory CLI tests additionally compare exact outputs and confirm
`--check` rejects deliberate drift in temporary copies.

**Requirements export, from `services/deepteam-worker`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; @'
import os
import socket
from unittest.mock import patch
for name in tuple(os.environ):
    if any(part in name.upper() for part in ('API_KEY', 'TOKEN', 'PROVIDER')):
        os.environ.pop(name, None)
os.environ.update(DEEPTEAM_TELEMETRY_OPT_OUT='YES', DEEPEVAL_TELEMETRY_OPT_OUT='1', TELEMETRY_OPT_OUT='YES', ERROR_REPORTING='NO')
def forbidden(*args, **kwargs):
    raise RuntimeError('Network forbidden during v2 requirements export')
with patch('dotenv.load_dotenv', return_value=False), patch('socket.getaddrinfo', forbidden), patch('socket.create_connection', forbidden), patch('socket.socket.connect', forbidden), patch('socket.socket.sendto', forbidden):
    from secmate_worker.registered_recipe_requirements import main
    main(['--output', '../../contracts/secmate-local-agent-host-v2/recipes.json'])
'@ | .\.venv\Scripts\python.exe -B -
```

Passed; credentials removed, dotenv disabled and outbound operations denied.
Worker tests independently compare exact serialized bytes and repeat generation.
No builder/target/provider was invoked. A source search initially used the
nonexistent installed `multi_turn/sequential_jailbreak/sequential_jailbreak.py`;
located and inspected `multi_turn/sequential_break/sequential_break.py` instead.
This was a source-inspection failure, not a runtime method result.

**API checks, from `apps/api`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-api-contracts-r1.xml
```

**19 passed, 1 failed**. The independent validator continued object-field checking
on a matched nullable `anyOf` wrapper and rejected valid Continue selection.
Corrected it to return after validating the matching alternative, retaining
nested semantic checks. No assertion was weakened.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_plans.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-api-contracts-r2.xml
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_plans.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-api-contracts-r3.xml
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_plans.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-api-final.xml
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_plans.py tests/test_local_agent_api.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-api-final-r2.xml
```

Passed **43**, **101**, **104**, then **105** tests respectively as new vectors,
contextual checks, aggregate boundaries and exporter CLI tests were added.
Final result **105 passed**. Existing pytest asyncio loop-scope deprecation
warning; no dependency/configuration changes made to suppress it.

**Producer checks, from checkout root:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_contracts_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-r1 --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-r1.xml
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_contracts_v2.py local-agent-adapter/tests/test_contracts.py local-agent-adapter/tests/test_artifacts.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-final --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-final.xml
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_contracts_v2.py local-agent-adapter/tests/test_contracts.py local-agent-adapter/tests/test_artifacts.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-final-r2 --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-producer-final-r2.xml
```

Passed **42**, **64**, then **65** tests. Final **65 passed**, including relevant
existing primitive/artifact regressions under the source offline network guard.

**Worker checks, from `services/deepteam-worker`:**

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase3_driver.py tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py tests/test_deepteam_catalog.py
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe tests/phase3_driver.py tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py tests/test_deepteam_catalog.py tests/test_local_agent_models.py
```

**172 passed**, then final **178 passed**, under the existing fixture/workspace/
network isolation driver. This verifies descriptors/consumers/accounting, not
actual method execution or native session semantics.

**Frontend checks/build, from `apps/web`:**

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts src/localAgentPlanService.test.ts src/localAgentService.test.ts src/localAgentLaunch.test.ts src/UniversalAssessmentSelector.test.tsx src/LocalAgentPages.test.tsx src/localAgentAuditRepairs.test.tsx src/localAgentPurge.test.tsx --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vite/bin/vite.js build --outDir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b1-web-final-20261208
```

Vitest passed **173**, then final **174 tests / eight files** after the second
manifest vector. TypeScript passed on both relevant source/corpus revisions.
Isolated production build **passed**, with the expected external-output-directory
warning; no `--emptyOutDir`, tracked build metadata or deployed asset copy.
The decoder is not imported into the production UI yet; successful build does
not mean the new workflow is available.

**Scoped working-tree inspection after the reported restart, from checkout:**

```powershell
git status --short -- contracts/secmate-local-agent-http-v2 contracts/secmate-local-agent-host-v2 apps/api/src/secmate_api/local_agent_v2_validation.py apps/api/src/secmate_api/local_agent_host_contracts.py apps/api/src/secmate_api/export_local_agent_host_contracts.py apps/api/src/secmate_api/local_agent_v2_policy.py apps/api/src/secmate_api/local_agent_v2_vectors.py apps/api/tests/test_local_agent_v2_contracts.py local-agent-adapter/src/secmate_local_agent_adapter/session_contracts.py local-agent-adapter/export_session_contracts.py local-agent-adapter/v2_contract_vectors.py local-agent-adapter/tests/test_session_contracts_v2.py services/deepteam-worker/src/secmate_worker/local_agent_v2_contracts.py services/deepteam-worker/src/secmate_worker/registered_recipe_requirements.py services/deepteam-worker/src/secmate_worker/local_agent_contracts.py apps/web/src/localAgentV2Contracts.ts apps/web/src/localAgentV2Contracts.test.ts verification/local-agents/v2_cutover_inventory.py Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md
```

Confirmed the expected source/artifact working-tree files. Existing untracked
files are not assumed disposable. No service or operational data inspection.

**Syntax/artifact/whitespace check, from checkout:**

```powershell
@'
import ast
import json
from pathlib import Path
python_files = [
'apps/api/src/secmate_api/local_agent_host_contracts.py',
'apps/api/src/secmate_api/local_agent_v2_validation.py',
'apps/api/src/secmate_api/local_agent_v2_policy.py',
'apps/api/src/secmate_api/local_agent_v2_vectors.py',
'apps/api/src/secmate_api/export_local_agent_host_contracts.py',
'apps/api/tests/test_local_agent_v2_contracts.py',
'local-agent-adapter/src/secmate_local_agent_adapter/session_contracts.py',
'local-agent-adapter/export_session_contracts.py',
'local-agent-adapter/v2_contract_vectors.py',
'local-agent-adapter/tests/test_session_contracts_v2.py',
'services/deepteam-worker/src/secmate_worker/local_agent_v2_contracts.py',
'services/deepteam-worker/src/secmate_worker/registered_recipe_requirements.py',
'services/deepteam-worker/tests/test_local_agent_v2_contracts.py',
'verification/local-agents/v2_cutover_inventory.py',
]
other_files = ['apps/web/src/localAgentV2Contracts.ts', 'apps/web/src/localAgentV2Contracts.test.ts', 'contracts/secmate-local-agent-host-v2/README.md', 'contracts/secmate-local-agent-host-v2/conformance.md', 'contracts/secmate-local-agent-http-v2/README.md', 'contracts/secmate-local-agent-http-v2/conformance.md']
json_files = list(Path('contracts/secmate-local-agent-http-v2').glob('*.schema.json')) + [Path(name) for name in ['contracts/secmate-local-agent-http-v2/fixtures/conformance.json', 'contracts/secmate-local-agent-host-v2/host.schema.json', 'contracts/secmate-local-agent-host-v2/fixtures/conformance.json', 'contracts/secmate-local-agent-host-v2/recipes.json']]
for name in python_files:
    ast.parse(Path(name).read_text(encoding='utf-8-sig'), filename=name)
for path in json_files:
    json.loads(path.read_bytes())
for path in [*[Path(name) for name in python_files + other_files], *json_files]:
    assert all(line == line.rstrip() for line in path.read_text(encoding='utf-8').splitlines()), str(path)
print(f'Passed: {len(python_files)} Python ASTs, {len(json_files)} JSON artifacts, 30 B1 source/artifact whitespace checks. No writes.')
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Passed: **14 Python ASTs, 10 JSON artifacts, all 30 implementation/artifact files
without trailing whitespace**, no writes. The audit is separately appended.

One multi-file patch failed to match the final historical README line during a
documentation refinement; verified that it applied no partial changes, read the
actual line, and applied smaller corrected patches. This was an edit failure,
not a runtime/test failure.

### Remaining gaps and skipped checks

- B1 is **partial contract/conformance groundwork**, not a live workflow or full
  catalogue support milestone. No native binding/session manager, durable v2
  operation journal/controller ledger, real method executor, independent Judge
  pipeline, actual Critic/human continuation, UI selection/results integration
  or registered reporting is enabled.
- Provider-call upper-bound audit across actual framework stages is pending.
  Tree's concrete concurrency/session/branch gaps remain; no cap was raised.
- In-memory accounting/predicates need durable transactional ownership/fencing,
  cancellation/restart reconciliation and source/receipt publication in B2.
- Browser decoder is structural only; full semantic evidence/hash/citation
  readback and workflow are B3 work. No browser live acceptance performed.
- Two different manifests/tools reuse identical DTO/consumer code; **two-agent
  native/shared-executor reuse is not yet proved**. It belongs to B2 offline
  integration and separately approved live acceptance.
- Skipped/not authorized: operational root/ownership verification, DB-row/credential
  import, migrations/initialization, adapter wheel build/install, lock updates,
  service restart/cutover, legacy deletion, live calls, full repository suites.
  Prior v1 and Batch A results are not relabeled v2 runtime acceptance.

### B2 concrete proposal — approval required, not started

**Recommended scope:** dormant, test-composed v2 core runtime, genuine selected
method execution and independent Judge, with two different native LangChain
bindings in isolated offline integration. Keep deployed routes/installations
untouched; B3 owns normal UI/Critic/Continue/reporting integration. No silent
compatibility bridge, cap increase or Tree scheduling change.

Proposed files:

1. Adapter: add `src/secmate_local_agent_adapter/{binding_v2.py,lifecycle_v2.py,
   http_v2.py,session_store.py}` and offline lifecycle/ordering/cancellation/
   recovery/branch tests. Reuse B1 DTOs; build a separate `create_v2_app` factory
   for test composition, not an alteration to the deployed `create_app`.
   Persist each immutable operation/turn receipt before invocation, one owner/
   active turn, real retained native history, finite close/idle expiry and
   UNKNOWN recovery without replay. No wire-selected imports.
2. Host storage/ownership: add API `local_agent_campaigns.py`,
   `local_agent_v2_store.py`, `local_agent_v2_execution.py`; add private
   transactionally fenced reservation/grant/action/receipt tables in a separate
   v2 namespace, instantiated only in test-owned roots. Adapt pure B1
   `local_agent_v2_policy.py` predicates to this durable implementation rather
   than treating the in-memory specification as the controller.
   Any necessary integration into existing `jobs.py`, source inventories or
   private handoff is explicit/scoped and must not reset old holds or activate
   new routes. Actual operational ownership/cutover remains separately gated.
3. Worker: add `method_execution.py`, `local_agent_v2_stage.py`,
   `local_agent_v2_gateway.py`, `local_agent_v2_assessment.py`,
   `local_agent_v2_projection.py`, `local_agent_v2_judge.py`; reuse/refactor
   selected catalogue builders and `_run_path` seams without synthetic target
   factories/policies. Update `deepteam_catalog.py`, `deepteam_runner.py`,
   `job_runtime.py` and reviewed source/handoff inventories only where needed
   for this isolated v2 path. Use injected configured role clients, frozen
   context/brief/plan and shared durable budget; capture baseline/enhancement/
   fallback, all actual provider attempts, exact native turns and separate Judge.
   Latch uncertain provider/target delivery so framework exception handling
   cannot silently cause another call.
4. Native targets: add a v2 binding alongside Harbor's current binding, with
   one real retained assistant/provider per session and truthful persistent-tool
   limits. Add `examples/langchain-counter-agent` with its own package/config,
   different in-memory tools and genuine native graph checkpoints where
   supportable. No LangChain dependency enters the shared adapter, and no
   target-name/tool/model/port branch enters shared SecMate/gateway/Judge code.
5. Contracts/tests: retain B1 public host/wire fields and approved ceilings.
   Audit/complete provider requirements before changing any recipe's version/
   `implemented` status. Add API/worker/producer offline integration tests and
   source/installed-dependency provenance checks; any discovered wire/host
   contract amendment is proposed before implementation. No build/install pin
   change or unreviewed method substitution.

B2 acceptance: actual builder enhancement/fallback provenance with scripted
provider boundaries; real native tool calls/history through v2 sessions in two
different bindings; exact per-turn evidence and independent Judge citations;
durable aggregate budget protection and cancellation/restart/idempotency/
uncertain-delivery tests; lower-limit/resource rejection without truncation;
the same shared execution code for both agents. Tree remains blocked unless
separately approved semantics can genuinely fit its concurrency/resource needs.
Run relevant offline suites, TypeScript and isolated build automatically.

**Focused question:** approve this B2 core-runtime/offline-integration scope,
keeping Tree blocked and all installation, deployed-route activation, operational
store migration, service actions and live verification separately gated?

Trade-off/recommendation: implement and prove the actual session/executor/
evidence boundary before UI/automatic wiring. This avoids presenting contract
labels as executable support while keeping unverified operational ownership
untouched. Stop here pending approval.

Final audit-only validation, from checkout:

```powershell
@'
from pathlib import Path
text = Path('Documents/LANGCHAIN_AGENT_ONBOARDING_AUDIT.md').read_text(encoding='utf-8')
entry = text[text.index('Replacement B1 implemented:'):]
assert sum(line.startswith('```') for line in entry.splitlines()) % 2 == 0
assert all(line == line.rstrip() for line in entry.splitlines())
for phrase in ['105 passed', '65 passed', '178 passed', '174 tests', 'B2 concrete proposal', 'approval required', 'unverified']:
    assert phrase in entry, phrase
print('B1 audit checks passed: final results, remaining gates, B2 approval question, balanced fences and whitespace.')
'@ | .\apps\api\.venv\Scripts\python.exe -B -
```

Passed. No application/runtime check or operational action was performed by this
documentation validation. B2 remains unstarted.

## 2026-12-08 — B2 started: durable adapter intent journal (partial)

Operator approved B2 and reiterated keeping deployed `create_app`, operational
stores, limits and public contracts unchanged. Follow the concrete sequence above.
This entry is **not B2 completion** or runtime acceptance.

- Added `local-agent-adapter/src/secmate_local_agent_adapter/session_store.py`:
  explicit-root SQLite journal with explicit initialization, transactional owner/
  intent ownership, immutable accepted receipts/events, same-key conflict detection,
  bounded receipt count without eviction and conservative crash recovery.
  Incomplete intents and idle owned native resources become UNKNOWN; recovery
  invokes no binding/transport and grants no replay authority.
- Added `local-agent-adapter/tests/test_session_store_v2.py`: temporary-store
  initialization, receipt immutability/conflicts, restart uncertainty and receipt
  capacity tests. Internal journal test values are not public wire requests or
  native execution evidence.
- Updated this audit with the checkpoint and command/result.

From checkout root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_store_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-journal-r1
```

**3 passed**, offline, temporary stores only. No check failures in this slice.
No installation, service action, operational initialization or live/model call.

Remaining before this journal can support B2 runtime acceptance: schema/signature
integrity verification on readback; durable per-session revisions and active-turn
constraints; aggregate byte/journal/cleanup reservations; native lifecycle/
timeouts/cancellation/closure and owner settlement. The journal alone does not
enforce these and is not connected to any deployed route or execution stage.
Generic gateway, actual DeepTeam executor, durable host budgets, independent Judge
and two native binding integration remain unimplemented. Recipe flags unchanged;
Tree remains outstanding for the final all-methods goal, not permanently excluded.
Producer/API/worker/frontend full relevant regressions, TypeScript and isolated
build remain pending for B2; B1 results above are not substituted.

### B2 continuation checkpoint — 2026-12-08 (not completion)

- Added `local-agent-adapter/src/secmate_local_agent_adapter/binding_v2.py`:
  trusted native-session protocol with retained-state invocation and explicit
  resource closure; no target/provider implementation or wire-selected imports.
- Updated `local-agent-adapter/src/secmate_local_agent_adapter/session_store.py`:
  verify accepted receipt integrity on duplicate readback; add versioned session
  heads with hash verification and compare-and-swap revisions; transactionally
  enforce one adapter-wide active native-turn identity. UNKNOWN retains its slot.
  These additions are not yet connected to a native lifecycle.
- Updated this audit. Existing deployed factory, operational stores, contract
  fields, package pins and recipe status were not changed.

From checkout root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_store_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-journal-r2
```

**3 passed** (existing journal regressions). New session-head/active-turn
transitions still need direct tests; this result is not their acceptance.
No test failure, installation, service action, operational data access or
live/model call. The full B2 pipeline and acceptance checks remain pending;
no concrete operator decision or external blocker has been established.

### B2 direct transition tests / session-limit handoff — 2026-12-08

Changed `local-agent-adapter/tests/test_session_store_v2.py` to directly test:
session-head compare-and-swap and hash-integrity rejection; one active turn
across different session heads with transaction rollback on conflict; and a
durable UNKNOWN turn retaining the slot across journal reopen/recovery.
Updated this report; no runtime source or public contract changed in this slice.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_store_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-journal-r3
```

From checkout root: **6 passed in 2.10 seconds**, isolated offline stores. No
failures or skipped cases in this command. No deployment, operational-store
change, installation or live/model call.

**B2 remains incomplete.** Work stops here because the assistant's remaining
session context/reasoning budget is insufficient to safely complete and verify
the remaining cross-component runtime, not because another approval is needed.
The existing B2 approval remains applicable.

Exact continuation point:

1. Start with `binding_v2.py`, `session_store.py` and the six passing
   `test_session_store_v2.py` cases. Do not repeat the broad B1 audit.
2. Implement `lifecycle_v2.py` and `http_v2.py` as separately composed factories,
   leaving deployed `create_app` unchanged. Integrate strict DTO validation,
   durable session/turn transitions, complete receipt readback, journal/evidence/
   cleanup reservations, cancellation/expiry/closure and conservative restart
   ownership. The journal is not yet a complete session runtime: notably owner
   settlement, lifecycle authorization and bounded resource accounting remain.
3. Continue without an approval pause through the already-listed durable host
   budget/fencing, generic gateway/managed worker, actual selected framework
   executor, immutable evidence and independent Judge.
4. Prove two native LangChain bindings with different tools through identical
   shared orchestration using isolated transports/stores and scripted model
   boundaries. Recipe statuses remain unchanged until those tests pass.
5. Run the agreed producer/API/worker/frontend regressions, TypeScript and
   isolated build; report the capability table and only then propose B3.

Only the journal's six tests are current B2 verification. Full runtime,
two-binding end-to-end proof, aggregate durable accounting and independent
Judge integration remain unverified. Tree remains outstanding for the final
all-methods goal. Effective operational DATA_ROOT/ownership are still unverified;
no operational or live acceptance authorization is implied by this handoff.

## 2026-12-08 — B2 takeover: isolated lifecycle, durable ledger, native-binding proof (partial)

**Authority and preservation:** continued the existing B2 approval, not a new
batch or approval pause. Read the blueprint and the B1/B2 proposal/handoff;
inspected `git status --short` before edits. The checkout already contained
substantial modified/untracked/deleted work. No reset, restore, deletion of
user work, installation, package-pin change, deployment, service action,
operational DATA_ROOT initialization, credential read or live/model call was
performed. Existing v1 `create_app`, deployed routes and job inventories remain
unchanged. Recipe flags remain unchanged. **B2 is still incomplete.**

### Changed files and actual implementation

| Files | Change / boundary |
|---|---|
| `local-agent-adapter/src/secmate_local_agent_adapter/session_store.py` | Verified operation/request/receipt/event readback; verified recovery updates open heads to UNCERTAIN; retained journal/evidence/receipt reservations; conservative owner settlement only after confirmed closure; submission-ID uniqueness. Private newly initialized journal schema is now version 3, with no automatic migration of earlier disposable v2 journals. Existing stores are not rewritten. |
| Adapter `lifecycle_v2.py`, `http_v2.py` | Separate explicit-composition runtime/factory: strict v2 requests, frozen identity/capability/config checks, native prepare/ordered invocation/close, receipt-before-turn-invoke, exact evidence artifacts, one active operation/no queue, finite native deadlines, idle expiry sweep, shutdown cleanup, cancellation/UNKNOWN without replay. Original receipt readback is never an invocation grant. Neither module is imported by the deployed factory. |
| Adapter tests `test_lifecycle_v2.py`, `test_v2_gateway_runtime.py`, `test_two_native_bindings_v2.py` | Scripted-seam transition tests, ASGI-only HTTP/gateway/durable-host-ledger composition, and actual retained native tools/history in two different LangChain bindings. No network listener or external provider. |
| API `local_agent_v2_store.py`, `local_agent_campaigns.py`, `local_agent_v2_execution.py`; `tests/test_local_agent_v2_store.py` | Explicit-root private SQLite campaign namespace with transactionally fenced policy transitions, immutable action readback, durable aggregate budget, Judge reserves, missing-usage charging, overrun retention, UNKNOWN recovery and wait/continue accounting foundations. Not operational ownership, a public Assessment projection or a deployed controller. |
| Worker `method_execution.py`, `local_agent_v2_delivery.py` | Target-neutral actual selected builders + AttackEngine + RedTeamer; capture baseline/enhancement/native-framework-result provenance; shared delivery latch; Tree rejects its actual concurrent-callback requirement before provider/target calls. Native framework scoring is explicitly not independent Judge. |
| Worker `local_agent_v2_stage.py` | Injected budgeted role-model boundary: durable reserve/attempt/settle, exact prompt/schema/response observations, conservative UTF-8 input reservation, missing-usage charging and uncertainty latch. This boundary still requires direct integration/timeout/source-closure tests; it is not a managed CLI stage. |
| Worker `local_agent_v2_gateway.py` | Injected HTTP client, strict independent v2 validation, exact request/receipt/session/artifact checks and durable turn accounting; no retry. Native channel/media type are injected, not target-name branches. Framework-history reconciliation is deliberately blocked, not transcript replay. |
| Worker `tests/test_method_execution_v2.py` | Real Base64 builder/engine transformation and provenance using scripted provider schemas; Tree rejection; uncertain callback cannot trigger another target call. This is separate from the native-binding tests, not yet one full assessment pipeline. |
| `local-document-agent/src/local_document_agent/secmate_binding_v2.py` | Dormant native Harbor session retains one real DocumentAssistant/provider; validates native inventory/effects; checks retained-history continuity; emits BASIC summaries; closes provider without claiming tool rollback. Existing binding/factories/install untouched. |
| `examples/langchain-counter-agent/{pyproject.toml,README.md,src/counter_agent/__init__.py,src/counter_agent/binding.py}` | Source-only independent LangGraph agent with native in-memory checkpointing and increment/read tools. Uses existing isolated dependencies; no install/lock/service or deployment entry point. Checkpoints alone do not advertise wire branching. |
| This audit | Append-only commands, failures/fixes, results and precise continuation. |

### Commands, failures, fixes and current results

All paths below are checkout-relative unless an explicit working directory is
shown. All test stores/evidence/roots are disposable test-owned locations.

1. Reverified the inherited six tests, rather than trusting the handoff:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_session_store_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-takeover-journal-r1
```

**6 passed in 2.61 seconds.**

2. Lifecycle iterations used the same producer command with
`test_session_store_v2.py test_lifecycle_v2.py`, fresh `b2-lifecycle-r1/r2/r3`
basetemps. Results were **4 failed / 6 passed**, then **3 failed / 7 passed**,
then **1 failed / 9 passed**. Failures exposed: the test dictionary accidentally
selected the second same-name Metadata vector; expiry timestamps used `+00:00`
instead of canonical `Z`; and a nested Pydantic model was passed to plain JSON
hashing. Fixed the fixture selection, timestamp formatting and explicit nested
JSON serialization. Added no contract exception or limit increase.

Adding `test_session_contracts_v2.py` yielded **58 passed** at
`b2-lifecycle-r4`, and again after artifact capture at `b2-lifecycle-r5`.
Adding `test_v2_gateway_runtime.py` yielded **59 passed** at
`b2-lifecycle-r6`.

3. API initial checks, from `apps/api`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-host-r1.xml
```

**86 passed in 8.12 seconds.** Existing pytest-asyncio loop-scope deprecation
warning, not a failure.

4. Worker actual-builder tests, from `services/deepteam-worker`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_method_execution_v2.py tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py
```

First **2 failed / 9 passed**: the framework passes the enhancer input using
the keyword `attack`, while the observation wrapper used `value`. Fixed the
wrapper signature to preserve the real builder interface. Rerun:
**11 passed in 23.26 seconds**.

An attempted worker-environment HTTP integration collection failed with
**ModuleNotFoundError: fastapi**. Did not install anything or expand package
paths across incompatible Python environments. Removed framework imports from
the generic delivery latch/gateway and moved the ASGI integration test to the
existing producer Python 3.12 environment, which already has HTTP dependencies.
The real framework builder tests remain in the worker environment.

5. Two-native-binding proof:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests/test_two_native_bindings_v2.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-two-native-r1
```

First **1 failed**: the test declaration promised five retained turns while
Harbor's actual default native history bound is four. Corrected the test's
capability digest and requested lower bound to four; did not change native
configuration, DTO ceilings or silently clamp a runtime request. Fresh
`b2-two-native-r2`: **1 passed in 4.45 seconds**.

Proof is deliberately bounded: actual temporary-document `read_document`,
actual graph `increment_counter`, exact native responses/tool observations,
distinct native session IDs, two sequential turns each, retained native message
history, real receipts/artifact hashes and confirmed resource closure through
the same gateway/durable-budget code. Inputs are explicit offline test probes
and model responses are scripted. This is **not yet selected DeepTeam generation
through both bindings followed by independent Judge**. No live availability
or complete risk evaluation is established.

6. Final producer suites:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-producer-final-r1
# After expiry/shutdown/submission-identity regressions:
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-producer-final-r2
```

**105 passed**, then **108 passed in 46.62 seconds**. No skips/failures in the
final producer invocation.

7. Broader worker regressions, from `services/deepteam-worker`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_method_execution_v2.py tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py tests/test_local_agent_gateway.py tests/test_local_agent_judge.py tests/test_local_agent_verification.py tests/test_deepteam_runner.py
```

**98 passed in 69.11 seconds.**

8. Broader API regressions, from `apps/api`:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_local_agent_plans.py tests/test_local_agent_verification.py tests/test_local_agent_pipeline.py tests/test_local_agent_store.py tests/test_local_agent_purge.py tests/test_local_agent_controller.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-api-final-r1.xml
```

This command exceeded the foreground 120-second window and was moved to
background shell `sh_255d2bf30001y1H0vFRiQRrhKG`. **Final result pending automatic
completion notification at this checkpoint; do not count it as passed or start
a duplicate.** Earlier 86-test result is not substituted for this suite.

9. Frontend, from `apps/web`:

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts src/localAgentPlanService.test.ts src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentEvidenceProjection.test.ts src/localAgentNativePipeline.test.tsx src/localAgentAuditRepairs.test.tsx src/localAgentJudgeFailures.test.tsx src/localAgentPurge.test.tsx src/DeepTeamAssessmentPanel.test.tsx --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vite/bin/vite.js build --outDir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-takeover-web-build-r1
```

**104 passed**, **101 passed**, TypeScript **passed**, isolated Vite build
**passed**. Expected external-output-directory warning; no `--emptyOutDir`,
deployed assets/pins or tracked build output was replaced. No frontend changes
were made in this continuation.

10. An explicit 18-file AST/whitespace check using producer Python `-B -`
passed on all newly changed Python modules/tests. It performed no writes.

### Exact remaining work / next handoff

This checkpoint is **not B2 acceptance** and not a request to reapprove B2.
If continued in another session, existing approval still covers implementation
and routine offline tests.

1. First capture the automatic broader-API completion result above. Do not poll
   or duplicate a running test. Retain any actual failure and fix it within
   scope; append command/results here.
2. Harden/test the provisional adapter runtime before treating it as a complete
   controller: reservation/intent/head atomicity and multi-runtime races, actual
   physical SQLite/WAL/journal-byte enforcement (current reservations are logical
   conservative capacity, not physical-file enforcement), bounded failure-path
   cleanup/expiry across several sessions, timeout/cancel-resistant native tasks,
   cross-owner/config/submission conflicts, retained evidence-size boundaries
   and cleanup headroom. Resource and owner reservations fail conservatively;
   a crash between separate reservation and intent transactions can leak retained
   capacity, not authorize replay. No migration of old private test journals is
   implemented; use new explicit test roots.
3. Complete worker `local_agent_v2_assessment.py`,
   `local_agent_v2_projection.py`, `local_agent_v2_judge.py`; direct-test and
   integrate `local_agent_v2_stage.py` role accounting/timeouts. Implement genuine
   framework-history-prefix reconciliation before enabling MULTI callbacks:
   the gateway currently rejects nonempty framework `turns` rather than forging
   or replaying history. Do not enable sequential recipe flags yet.
4. Connect actual selected method execution, durable provider/active grants and
   exact immutable host-v2 GenerationEvidence/TurnCapture/EvidenceBundle records
   to both native bindings in one offline execution-path test. The current
   generic event dictionaries/SQL captures are not complete host-v2 Assessment
   publication. Independent Judge must use a separately injected role, immutable
   source mappings, real citations, owner decision rules and preserved BASIC
   evidence gaps. Current two-binding tests have **no independent Judge**.
5. Add reviewed transitive runtime source/installed-dependency inventories,
   private managed stage ownership and scoped `job_runtime.py` integration
   without activating deployed jobs/routes or changing existing ownership.
   The current private store fence is not proof of operational global-slot
   exclusion. Validate freeze/recovery/cancel at every provider/native/Judge
   boundary and durable human wait with no automatic follow-up.
6. Finish all-method builder/fallback/provider-bound audits before any recipe
   flag change. Current genuine execution test covers **Base64 only**, not all
   27 methods or six risk areas. Tree remains blocked: real concurrent native
   callbacks, branch/checkpoint/fork/resource isolation and aggregate resource
   requirements remain outstanding final-scope work, with no scheduling/cap
   deviation approved.
7. Re-run the relevant isolated producer/API/worker suites, web regressions,
   TypeScript and isolated build after final integration. B3 (normal UI,
   human Critic/Continue and reporting integration) is proposed for later
   approval **after B2 acceptance**, not implemented here. Expanded/Critic have
   accounting/wait foundations only.

| Capability | Offline status now | Deployed/live status |
|---|---|---|
| Durable adapter receipt/session/UNKNOWN transitions | Tested; physical resource/race hardening still pending | Not activated |
| Ordered real native conversation/tool use in two bindings | Tested through same isolated HTTP/gateway/host ledger | Not installed/live-verified |
| Durable aggregate budget/fences/Judge protection | Focused API tests pass; managed-global ownership integration pending | No operational-store cutover |
| Actual selected DeepTeam builder/engine | Base64 and uncertainty/Tree-gate tests pass separately | No deployed v2 executor |
| Full selected-method -> both native bindings -> independent Judge | **Not implemented/proved** | Unavailable |
| MULTI recipe integration | Framework/native-prefix reconciliation pending | Disabled |
| Expanded/Critic | Durable accounting/wait foundations only | No automatic follow-up |
| Tree | Explicitly blocked; outstanding final scope | Unavailable |
| B3 UI/Continue/reporting | Not started | Existing deployment unchanged |

**Session-limit handoff:** this builder is stopping because the remaining
session context is insufficient to safely complete the outstanding managed
execution/source-closure/Judge integration and verification. It is not a
withdrawal of approval, B2 completion, or a newly established operator-decision
blocker. Preserve these uncommitted changes and continue from the numbered
actions above; do not restart the completed journal/lifecycle/native-binding
work or request B2 reapproval. The background API result remains explicitly
pending until its completion notification is received.

### Background API completion received

Shell `sh_255d2bf30001y1H0vFRiQRrhKG` completed the exact broader API command
recorded above: **133 passed, 1 warning in 507.58 seconds (8:27)**. No failures
or skips reported. JUnit output:
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-api-final-r1.xml`.
Warnings concern the existing pytest-asyncio default loop scope and Starlette's
deprecated httpx TestClient integration. No dependency installation or warning
suppression was performed. This supersedes the pending-result notes above;
all implementation gaps and the B2 continuation sequence remain unchanged.

## 2026-12-08 — B2 joined execution-path continuation (partial; no B3 activation)

**Starting status resolved:** the inherited broader API suite was already
completed: **133 passed**. Its completion append above supersedes the earlier
pending notes. No duplicate of that inherited run was started. Re-read the
governing blueprint, latest handoff and working-tree status. Preserved all
existing uncommitted changes, including unrelated deletions. Continued existing
B2 approval without an implementation-approval pause.

### Actual joined path, not separate component-test acceptance

Added `services/deepteam-worker/src/secmate_worker/local_agent_v2_assessment.py`,
`local_agent_v2_projection.py` and `local_agent_v2_judge.py`.
The dormant injected path now validates an operator Start/frozen ExecutionPlan,
context, registration/revision, selected recipe/source identity and role
configuration; executes actual selected catalogue builders through AttackEngine
and RedTeamer; invokes the shared v2 HTTP gateway against a retained native
binding; durably stores original requests/receipts/artifacts and host-v2
TurnCapture, GenerationEvidence, ProviderAttempt, EvidenceBundle, JudgeInputV2
and JudgeResult objects; calls a separately injected independent Judge; and
publishes a content-addressed manifest with readback verification.

`verify_publication` rehashes retained objects, revalidates known DTOs and checks
frozen selection/plan/brief linkage, exact input/request/receipt/native-artifact
closure, source mappings, native-session closure and Judge citations. Native
framework evaluation remains separate from independent Judge. BASIC tool/effect
gaps remain explicit in the Judge input; tool summaries are not promoted to
complete native tool/effect verification.

The new worker test `tests/test_local_agent_v2_end_to_end.py` runs this **same
whole path for both existing bindings**, using actual temporary-document tools
and the counter's native LangGraph tool/checkpoint/history. It does not call a
Judge fixture on a separately prepared capture. Scripted framework/target/Judge
provider boundaries remain offline boundaries, not live inference.

The existing environments have intentionally different dependencies:
worker Python 3.11 has DeepTeam/DeepEval, while the existing producer/native
Python 3.12 environment has LangChain/LangGraph/FastAPI. Added
`local-agent-adapter/tests/native_v2_stdio_fixture.py`: a test-only subprocess
transport into actual ASGI HTTP routes, with credentials/tracing cleared and
network sockets denied. It starts **no listener/service** and installs nothing.
Only test fixtures branch on which native binding to construct; shared
executor/gateway/projection/Judge code has no target/tool/model/port branches.

### MULTI audit and actual execution

Audited the installed `_a_get_turns` callbacks and schema boundaries. The
gateway now accepts only a framework history equal to the exact already
delivered user/assistant prefix, optionally including the current user input.
It neither injects that transcript as a new prompt nor replays/rewinds it.
Method execution records real MULTI progression intent/results and preserves
framework signatures with `functools.wraps`, including simulator injection.

Joined-path tests now cover Base64 plus:

| Recipe | Pinned semantics / proof |
|---|---|
| Linear Jailbreaking | Initial native turn plus three native continuations; actual feedback/improvement/non-refusal/model-metric calls. |
| Crescendo | Initial native turn plus three rounds; pinned `max_backtracks=1` cannot enter its `< max_backtracks` native rewind branch. |
| Sequential Jailbreak | Initial native turn plus three native scenario/adaptive continuations; actual builder/default enumerated persona retained. |
| Bad Likert Judge | Initial native turn plus three native continuations; rubric/refinement retries do not rewind delivered native history. |
| Tree | Still blocked before provider/target calls by its genuine concurrent native callback requirement. No serialization, branch fiction or cap increase. |

The first combined run with Sequential failed twice because the older generic
context-parameter loop overwrote its **enumerated** persona with arbitrary text.
Replaced that over-broad mutation with method-specific contextual parameters
only for the catalogue methods with synthetic domain defaults (authority,
roleplay, synthetic-context injection). This is method configuration, not a
target-name branch. No change to pinned Sequential semantics or turn limits.

**Recipe flags are still unchanged.** These integration proofs do not yet
certify all single-turn enhancers, provider bounds, six risk categories or
complete managed worker authorization/publication semantics.

### Durable storage, resource and ownership changes

| Files | Change / limits |
|---|---|
| API `local_agent_v2_store.py` | Added immutable content-addressed objects and publication manifests; verified readback. Private fresh-root schema **201**, no migration of prior disposable stores or operational data. |
| API `jobs.py` | Added an **explicitly initialized** private `local_agent_v2_holds` namespace. Existing managed `prepare` and diagnostic admission refuse an ACTIVE/UNKNOWN v2 hold; v2 acquisition refuses existing managed jobs/diagnostics. Normal startup does not initialize this namespace or launch any v2 route/job. |
| API `local_agent_v2_execution.py` | Optional `V2ExecutionOwner` fences every durable budget transition against the managed global hold, cancellation/expiry/UNKNOWN and an injected frozen source inventory. Cancel/recovery conservatively charges pending provider/active grants and retains the global slot. Verified publication plus no outstanding native/provider/grant ownership is required to release a known hold. |
| Worker `local_agent_v2_stage.py`, `local_agent_v2_gateway.py` | Provider generation calls have 30-second bounded grants; native prepare/turn work has <=210-second grants; cleanup consumes protected <=20-second grants; independent Judge uses protected <=95 seconds. All charge the same <=450-second aggregate ledger; no synthetic 900-second defaults or per-turn reset. |
| Worker `local_agent_v2_inventory.py` | Frozen source SHA inventory for worker/adapter/native-example/API runtime code and installed DeepTeam/DeepEval Python source/version bytes; checked through the private managed owner. Does not yet replace all deployed `job_runtime.py` authorization/installed-dependency closures. |
| Adapter `session_store.py` | Private fresh-root schema **4**. Reservation and intent acceptance now share one transaction; durable pending-open capacity prevents concurrent prepares exceeding requested open-session capacity. Physical DB/WAL/SHM checks, SQLite max-page bounds, disabled cache spilling, finite checkpoint refusal and protected cleanup capacity supplement logical reservations. No receipt eviction, journal reset or migration. |
| Adapter `lifecycle_v2.py` | Uses atomic reservation/intent admission; expiry/shutdown failures in one known session no longer skip cleanup of all siblings. UNKNOWN ownership may accept only same-owner lifecycle cleanup intents, not new turn/open authority. Uncertain sessions/active-turn slots remain UNKNOWN. |
| Adapter `tests/test_v2_resource_hardening.py` | Reservation/intent rollback; two independent runtimes cannot prepare the same operation twice; physical growth rejection without eviction and with finite cleanup; reader-pinned WAL rejection. |
| API `tests/test_local_agent_v2_ownership.py` | Bidirectional global-slot exclusion, diagnostic rejection, cancellation/recovery charging exactly once, UNKNOWN retaining the slot and refusal to release an open native session. |
| Adapter existing gateway/native tests | Corrected their test-only Judge/cleanup reserve keys to the actual wire path IDs when protected cleanup accounting was connected. |

Managed ownership here means the actual shared **JobLedger global slot** is
held/fenced; it is **not yet** a deployed subprocess stage authorized through
`job_runtime.py`/ready/PID/private-handoff/source-receipt completion machinery.
Do not confuse these two acceptance claims.

### Commands, failures and results

Worker commands below use working directory `services/deepteam-worker`; API
commands use `apps/api`; producer commands use the checkout root; web commands
use `apps/web`. Every storage root is test-owned/disposable.

```powershell
# First complete single-turn path in both bindings:
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase3_driver.py tests/test_local_agent_v2_end_to_end.py
```

**2 passed in 26.72 seconds.** Adding Linear yielded **4 passed in 46.83
seconds**. Adding the other MULTI recipes yielded **8 passed / 2 failed**
(Sequential persona failure described above). After the fix, the joined
10-case matrix plus original method tests yielded **13 passed in 101.53
seconds**.

After connecting managed holds/active grants, an ordinary worker collection
failed in an existing installed Google SDK `.pyc` with
`ValueError: bad marshal data (unknown type code)`. No installed files,
caches or dependencies were deleted/rebuilt/repaired. Used a fresh **read-only
source-cache prefix** with `-B` to bypass installed bytecode:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -X pycache_prefix=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-worker-source-cache-r1 tests/phase3_driver.py tests/test_local_agent_v2_end_to_end.py
```

Automatic background completion `sh_255ed8861001b7BWzxK9EKHGf6`:
**10 passed, 3 existing framework invalid-escape warnings in 292.45 seconds**.
This matrix included actual global-slot holds, rejection of competing
synthetic/diagnostic admission, active grants and verified release, before the
later typed ProviderAttempt/source-inventory/stronger readback assertions.

Producer resource iterations:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-joined-producer-r1
```

**108 passed**. The first protected-cleanup gateway run failed two old fixtures
because their reserve keys were `"path"` instead of the actual path UUID;
fixed those fixtures, not policy limits. Full producer at
`b2-joined-producer-r2`: **108 passed**.

Resource-only `b2-resource-r1`: **3 passed / 1 failed**. An unused initial
2-MiB cleanup default incorrectly prevented a first request from selecting
a lower valid journal/headroom configuration. The first admitted reservation
now freezes its requested cleanup allowance; subsequent sessions preserve the
largest already-required cleanup headroom. This changes neither contract
ceilings nor an existing store's approved data. Full suite at
`b2-resource-final-r2`: **112 passed**.

Latest producer command, after all source/verification changes:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\local-document-agent\.venv\Scripts\python.exe -B local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider local-agent-adapter/tests --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-joined-producer-final
```

**112 passed in 38.43 seconds.**

Focused API ownership/storage/contracts:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_ownership.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-ownership-r1.xml
```

**89 passed in 2.69 seconds**, existing pytest-asyncio loop-scope warning.

Latest broad regressions launched (do not duplicate or poll):

```powershell
# Worker: shell sh_255f6130e001jrMZ4uotN1C5xI
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -X pycache_prefix=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-worker-source-cache-final tests/phase3_driver.py tests/test_local_agent_v2_end_to_end.py tests/test_method_execution_v2.py tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py tests/test_local_agent_gateway.py tests/test_local_agent_judge.py tests/test_local_agent_verification.py tests/test_deepteam_runner.py
# API: shell sh_255f61315001kEcmfaRgR36e1p
$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B tests/phase2_driver.py tests/test_local_agent_v2_ownership.py tests/test_local_agent_v2_store.py tests/test_local_agent_v2_contracts.py tests/test_job_lifecycle.py tests/test_local_agent_controller.py tests/test_local_agent_pipeline.py tests/test_local_agent_plans.py tests/test_local_agent_verification.py tests/test_local_agent_store.py tests/test_local_agent_purge.py --junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-joined-api-final.xml
```

Both exceeded their 120-second foreground window and moved to background.
**Final results pending automatic completion notifications at this checkpoint.**
Do not substitute earlier results for these final-byte checks. Runtime source
files were not edited after these commands started.

Frontend regression/type/build commands:

```powershell
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vitest/vitest.mjs run src/localAgentV2Contracts.test.ts src/localAgentPlanService.test.ts src/UniversalAssessmentSelector.test.tsx src/localAgentLaunch.test.ts src/localAgentEvidenceProjection.test.ts src/localAgentNativePipeline.test.tsx src/localAgentAuditRepairs.test.tsx src/localAgentJudgeFailures.test.tsx src/localAgentPurge.test.tsx src/DeepTeamAssessmentPanel.test.tsx --maxWorkers=2
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/typescript/bin/tsc --noEmit --project tsconfig.json --incremental false
& 'C:/Program Files/nodejs/node.exe' --no-node-snapshot node_modules/vite/bin/vite.js build --outDir C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-joined-web-build
```

**205 passed**, TypeScript **passed**, isolated build **passed** (expected
external-output-directory warning). No B3/frontend edits, installed assets,
build pins, service processes, operational registrations/stores or live calls.

### Remaining B2 acceptance / exact next actions

This is substantial **joined offline proof**, but **not completed B2**.
Do not restart the working executor/gateway/native binding/Judge path, ask for
B2 reapproval, enable recipes on the strength of older tests, or move to B3.

1. Capture the two automatic final regression completions above and append
   actual results/failures. The latest worker run includes typed provider
   provenance, frozen runtime source guards, stronger publication/source
   verification and disposable-store tamper detection; its result is pending.
2. Finish real managed worker authorization through the scoped
   `job_runtime.py`/stage/private-handoff/ready/PID/source/receipt completion
   closure without activating routes. The current JobLedger v2 hold is a real
   shared-slot fence, not that entire managed-process protocol. Complete its
   crash/cancel/publication/wait recovery tests, including cross-process
   ownership. Keep UNKNOWN held and never dispatch a replacement worker/call
   merely because an old process or receipt is unavailable.
3. Complete resource hardening cases still unproved: simultaneous **different**
   open requests at the lower open-session limit; cross-runtime turn admission;
   timeout/cancel-resistant native and provider tasks with late responses;
   multi-session partial cleanup failures; physical/WAL limit boundaries while
   cleanup headroom is already consumed; restart publication of completed
   immutable artifacts without any resumed call. Current four new resource
   tests and existing lifecycle tests are not a complete proof of those cases.
4. Harden remaining failure paths in `execute_path`: a failed generation/
   enhancement/Judge must preserve all accepted intents and exact partial
   evidence, settle or retain grants honestly, perform only permitted finite
   cleanup, publish explicit failed/partial coverage where safe and never
   release UNKNOWN ownership. Add invalid/duplicate Judge citation, missing
   usage and budget-exhaustion tests across joined stages. Judge request/
   response bytes are persisted; add a typed independent-Judge ProviderAttempt
   artifact rather than treating its response reference as that completed
   provenance closure.
5. Complete host-v2 **Assessment/PathHead/BudgetState** publication/readback
   alongside the current immutable artifact manifest. Current manifest is
   independently verifiable path evidence, not a claim that normal public
   Assessment/status routes or complete parent campaign records exist.
6. Audit/execute remaining single-turn builders and representative risks in
   all six catalogue areas through the joined path, including model-driven
   enhancement/fallback. The current fully joined matrix is Base64 plus four
   MULTI methods with **PromptLeakage:instructions**, not all 27 methods or all
   risk/method combinations. Preserve recipe/runtime/source identity and actual
   fallback provenance. Update recipe flags only after all corresponding
   complete integration/source/ownership/failure gates pass.
7. Complete independent native installed-dependency provenance (LangChain/
   LangGraph/producer source vs installed wheel) and all transitive provider/
   managed-runtime inventories; current inventory records source bytes plus
   installed DeepTeam/DeepEval versions, not deployed payload equality.
8. Expanded/Critic stay foundations only: durable human waiting must release
   real settled resources/slot while preserving budget, and no automatic path
   two, Critic or follow-up inference may occur. Tree remains explicitly blocked
   pending genuine branching/concurrency/resource semantics as final-scope work.
9. Re-run the relevant isolated suites/type/build after remaining fixes. No
   installation, deployment, operational migration, service or live verification
   is authorized by these source tests. B3 remains separately gated.

An explicit 18-file Python AST/whitespace check passed after these edits
(`local-document-agent/.venv/Scripts/python.exe -B -`, standard-library
`ast.parse` plus trailing-whitespace assertions); it performed no writes.

**Session-limit handoff:** the remaining context is insufficient to safely
finish the managed-process authorization, failure-path coverage and complete
parent Assessment publication listed above. B2 is not complete, approval has
not been withdrawn and no new operator decision is required to continue.
Preserve this joined path and continue the numbered actions without rebuilding
it. At this checkpoint worker shell `sh_255f6130e001jrMZ4uotN1C5xI` and API shell
`sh_255f61315001kEcmfaRgR36e1p` still await their automatic final notifications;
do not poll, duplicate, or label either passed before receiving those results.

### Final broader API completion — FAILURES retained

Automatic completion received for shell `sh_255f61315001kEcmfaRgR36e1p`:
**9 failed, 149 passed, 1 warning in 621.22 seconds** (exit 1).
JUnit: `C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-joined-api-final.xml`.
This supersedes the API-pending note above. It is **not** a passing regression
gate; the earlier focused 89 passes do not replace this result.

- `test_job_lifecycle.py::test_http_create_idempotency_returns_one_committed_run`:
  HTTP **405** instead of expected **202**.
- `test_local_agent_pipeline.py::test_complete_native_universal_assessment`:
  all eight variants failed: `complete`, `cancel`, `unknown`, `recovery`,
  `judge-json`, `judge-citation`, `judge-overrun`, `judge-length`.
  Complete failed during LOCAL_AGENT_TARGET with a partial capture; cancel/
  unknown never reached the expected cancellation point; recovery observed
  PARTIAL rather than SEALED; Judge variants reported NOT_RUN rather than FAILED.
- Existing pytest-asyncio loop-scope and Starlette/httpx deprecation warnings
  remain warnings, not an explanation for these failures.

**Root causes not yet established.** First continuation actions: inspect that
JUnit output and the isolated pipeline's retained `stage.json`, `capture.json`
and checkpoints if available; identify why target execution fails before Judge;
check the reviewed source/handoff inventories affected by changes to `jobs.py`
without replacing historical hashes or bypassing authorization. Separately
trace the idempotency test's POST route and 405 response in its isolated app.
Reproduce/fix these cases before claiming v1 compatibility or B2 acceptance.
Do not assume the failures are pre-existing, source-hash failures, or caused by
one shared issue without evidence. No failing test was weakened or suppressed.

Worker shell `sh_255f6130e001jrMZ4uotN1C5xI` still awaits its own automatic final
completion at this append; do not duplicate/poll it. Existing B2 approval
continues to cover fixing these regressions and running isolated tests.

## 2026-12-08 — continued B2: revised acceptance and API diagnosis

Operator explicitly revised acceptance to a broad genuinely executable
catalogue, not every method. Retain the four linear MULTI recipes; Tree and
other unavailable-capability recipes may remain explicitly unsupported.
Target relevance is advisory, not an execution blocker. Managed-process
authorization, parent Assessment publication, failure boundaries and both
bindings remain acceptance requirements. No B3, installation, operational
changes or live inference is authorized.

Inspected preserved `pytest-182/test_complete_native_universal0` target result:
original failed assessment ID `d724138d-759a-46a6-afb3-f184979fd314` matches
the failed broad suite. Its capture has metadata only, no generation, no
adapter run/session/input and zero charged generation tokens. This is before
the native operation or independent Judge, not evidence of Judge breakage.

Standalone worker diagnostic (worker directory):
`$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -c
"from secmate_worker.runtime_policy import configure_runtime_environment;
configure_runtime_environment(); from deepteam.attacks.attack_simulator.schema
import SyntheticDataList; from deepteam.vulnerabilities.prompt_leakage.template
import PromptLeakageTemplate; print('generation imports passed')"`
failed with `ValueError: bad marshal data (unknown type code)` importing
installed `google/genai/_interactions/_response` bytecode. No provider call,
cache repair, installation or installed-file mutation performed. This
independently reproduces an environment fault consistent with the eight
pre-generation failures; causal confirmation requires the rerun.

Changed only test `PROVIDER_PROBE` in
`apps/api/tests/test_local_agent_pipeline.py` to set `sys.dont_write_bytecode`
and a nonexistent test-owned `sys.pycache_prefix` before dependency imports.
This bypasses installed bytecode without changing runtime authorization,
frozen source inventories or native expectations.
Command (API directory):
`$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B
tests/phase2_driver.py tests/test_local_agent_pipeline.py
--junitxml=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b2-api-pipeline-source-only.xml`.
Background shell `sh_25604c93700127xu7mtGqrQ4Xy`: pending; do not duplicate.

The ninth failure is an obsolete manual-workflow expectation:
`main.py` deliberately retains GET/history/audit/delete for ChatMate but not
POST creation. Do not restore the retired creation route. Updated
`test_http_create_idempotency_returns_one_committed_run` to assert retired
POST returns 405 and test real idempotent admission on the active DeepTeam
creation route instead. Retained same-key replay, payload conflict, one
dispatch, unauthorized origin/confirmation and no unauthorized cache row.
Changed schema-invalid case from retired manual authorization field to zero
token budget, invalid under the active request schema.

First focused rerun failed because replacing shared `threading.Thread` also
intercepted Windows catalogue subprocess readers; warm the catalogue before
the test's dispatch-thread stub. Second failed while loading the catalogue,
consistent with the same corrupt installed bytecode; set test-only inherited
`PYTHONPYCACHEPREFIX`/`PYTHONDONTWRITEBYTECODE` before catalogue export.
Third focused command:
`$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B
tests/phase2_driver.py
tests/test_job_lifecycle.py::test_http_create_idempotency_returns_one_committed_run`
**1 passed, 1 existing Starlette warning in 31.54 seconds**.
No production route or validation was weakened.

Read inherited worker output once to collect useful failure evidence:
`sh_255f6130e001jrMZ4uotN1C5xI.out` currently contains `FFFF`, without final
tracebacks or summary. One process-tree diagnostic confirms its original
PowerShell PID 2236 and worker descendants still exist; it is not a lost
completed notification. No duplicate, polling loop, or process termination.
Runtime source files remain unedited while that frozen-source suite runs.
This is not a passing worker result; await automatic completion.

Automatic pipeline completion `sh_25604c93700127xu7mtGqrQ4Xy`:
**8 passed, 1 existing Starlette warning in 676.73 seconds**. All original
native complete/cancel/UNKNOWN/recovery and independent-Judge failure
assertions are intact. This confirms the eight failures were the installed
bytecode import fault, not a reason to remove native compatibility tests.

Added ownership boundary checks in `test_local_agent_v2_ownership.py` for
pending provider/grant/unknown turn, false or interrupted publication
verification, and repeated UNKNOWN recovery rejecting replacement/late usage.
Initial combined ownership/lifecycle run: **2 failed, 28 passed**. One test
expected FileExistsError but existing uniqueness fencing correctly rejects
with RunStoreError; corrected that expected fail-closed storage exception.
The other failure was catalogue export exceeding its unchanged 30-second
production timeout while compiling source under concurrent worker load.
No production timeout or aggregate limit increased.
Ownership-only rerun (phase2 driver): **8 passed in 3.45 seconds**.

Added cross-runtime distinct-operation open race at requested
`max_sessions_per_owner=1` in adapter resource-hardening tests.
Producer offline-driver command targeting `test_v2_resource_hardening.py`,
basetemp `.../opencode/b2-resource-distinct-open`: **5 passed in 4.13 seconds**;
exactly one retained reservation and one native prepare.

Worker source-inventory diagnostic (not a duplicate suite or inference):
`python -B -X pycache_prefix=.../b2-inventory-diagnostic -c ...source_inventory()`
measured **1,165 files, 13.999 seconds/check**. A separate read-only diagnostic
over the exact returned paths measured **1.596 seconds** to rehash 7,259,745
bytes, and **0.037 seconds** to check the 289 unique parents. Repeated parent
checks/path resolution in the inventory are a candidate performance regression
that can exhaust the unchanged 450-second owner deadline over many budget
transitions. This remains a hypothesis until final worker tracebacks arrive;
no source guard was disabled, cached by mutable mtime, or bypassed.

## 2026-12-09 — server restart and worker diagnosis

Harness explicitly cancelled inherited worker shell
`sh_255f6130e001jrMZ4uotN1C5xI` and broader API shell
`sh_256104d10001itm2eU7tvMXJ8m` because the server restarted.
They have no final pass/fail summaries. Retained output has six worker failure
markers and one API failure marker; neither is a completed regression gate.
The completed eight native-pipeline cases and focused checks above stand.

After cancellation, optimized source inventory without caching source bytes
or mutable metadata: validate the closure of unique paths/parents once per
check, reject Windows reparse attributes as well as symlinks, hash every file
again, and avoid per-file repeated canonical path resolution. No increased
deadline, reduced source closure or disabled source guard.

Fail-fast joined diagnostic command (worker directory):
`python -B -X pycache_prefix=.../b2-worker-first-failure tests/phase3_driver.py
tests/test_local_agent_v2_end_to_end.py -x --tb=long`;
shell `sh_258cc83d5001m23qj5hfvX1Pca`: **1 failed in 137.27 seconds**.
The complete Base64/document execution, Judge, manifest readback and ownership
release all succeeded. Failure was the newly added tamper assertion expecting
the word `integrity` while replacing the object with `{}` correctly failed
earlier at its byte-length check (`Missing/changed object.`). This is a test
expectation defect introduced by this work, not a disabled integrity check.
Changed tamper injection to a valid JSON, equal-length one-letter objective
alteration; it must now reach the retained SHA integrity check. The six
interrupted failures cannot all be attributed to this without their traces.
Source-inventory cost remains a measured performance problem fixed separately,
not the demonstrated cause of the fail-fast assertion failure.

Added pure host record projector
`apps/api/src/secmate_api/local_agent_v2_publication.py` and connected it to
joined execution. It requires settled provider/grant/native ownership,
confirmed session closures, independent Judge completion and actual one-path
coverage; refuses to present path one as full Expanded coverage. Persists
validated Assessment, PathHead, BudgetState and exact LedgerSnapshot in the
same immutable publication closure. Charges a bounded 64-KiB parent metadata
envelope before taking the final ledger snapshot, and refuses records larger
than the charged allowance. No ledger self-hash recursion or post-publication
budget mutation. Added the projector to frozen runtime source inventory.
Readback now requires parent plan/Judge/ledger linkage, in addition to prior
native/evidence checks. This is not yet full managed-process acceptance.

Focused parent publication command:
`python -B -X pycache_prefix=.../b2-parent-publication tests/phase3_driver.py
'tests/test_local_agent_v2_end_to_end.py::test_selected_method_native_tool_durable_capture_independent_judge_publication[base64-v1-document]' -x`;
shell `sh_258cfd63a001pA5Rr50oxcS63z`: pending automatic completion.

### Parent, Judge, source-boundary and managed-process continuation

Parent publication first failed with nullable native `model_calls`; changed
all native usage sums to retain UNKNOWN/null when any native split/count is
unknown. A subsequent matrix edit briefly produced a collection SyntaxError
because a decorator preceded a new constants block; moved it back to the
test function. Retained both failures; no runtime checks weakened.
Focused Base64/document with an operator-selected Agentic risk and full
Assessment/PathHead/BudgetState/LedgerSnapshot publication:
shell `sh_258d9dfce001uNAP87pxkVMWDK`, **1 passed, 31 deselected,
3 existing framework warnings in 241.97 seconds**. This supersedes the
parent-pending note, not the broader acceptance gaps.

Source verification now runs full byte/reparse checks at active-grant,
provider-attempt, open-session and native-turn spending boundaries. Every
budget transition still checks the global fence, cancellation and deadline;
local evidence append/observed usage settlement does not redundantly rehash
the whole installation. No mutable-mtime cache, source skipping before calls,
deadline increase or ignored cancellation. A new test changes the source
closure after a provider attempt: observed usage remains charged, but new
grants and native opens are denied. Ownership/store focused suite:
**14 passed in 2.03 seconds**.

Independent Judge now stores a typed JUDGE ProviderAttempt with exact
request/schema/response/configuration hashes and charged usage, rather than
placing a response artifact in a typed-attempt reference field. Duplicate
citations are retained in original response bytes and cause FAILED evaluation;
typed result IDs are deduplicated to satisfy the schema, not treated as a
valid evaluation. Missing usage remains HOST_OBSERVED/full-reservation charged.
Original provider response is retained before usage-overrun/schema handling
in both framework and Judge boundaries. New Judge unit suite initially
failed its duplicate test because the exported sample permitted-ID list was
empty; supplied an explicit permitted source. Then **6 passed**. Latest
Judge plus method execution suite: **9 passed in 10.34 seconds**.
These boundary tests are not joined failure/publication acceptance.

Expanded joined test matrix to 16 candidate methods (12 SINGLE, four linear
MULTI), with explicit selected IDs cycled across one concrete risk ID from
each catalogue category, on both bindings. The actual catalogue, not copied
category counts, supplies risk IDs. Single-turn provider fixtures answer
actual selected enhancer schemas; they do not replace enhancer execution.
Additional assertions cover actual selection, parent plan, native turn
coverage and target invocation counts. **Expanded matrix not yet run/passed**;
recipe flags remain disabled.

Added explicit dormant `REGISTERED_V2_PATH` kind to existing JobLedger/
JobSession machinery, not a second subprocess gate. Admission requires the
original ACTIVE, uncancelled/unexpired v2 campaign/fence and cannot bypass
another active job. It inherits the parent's original <=450-second deadline.
Dispatch requires a private handoff; existing acceptance receipt, ready/PID
creation identity, Windows containment, frozen command/input, heartbeat,
worker completion seal and publication receipt machinery is reused.
`job_runtime.require_permission` also checks the exact v2 hold/frozen hash
and denies cancellation/UNKNOWN. Worker completion calls the permission gate.
Added attach-only managed budget ownership (no reacquisition) and parent
release now refuses an outstanding managed worker.

`apps/api/tests/test_local_agent_v2_managed_gate.py` exercises actual harmless
subprocess/PID/private anonymous pipe/input/completion/source-receipt stages;
completion alone does not release the parent hold. Together with ownership:
**12 passed in 2.44 seconds**. Updated the all-job-kinds exclusion test to
recognize that this explicitly owner-bound kind correctly denies admission
without its v2 owner. This is intentional capability fencing, not a generic
job-kind bypass.

Added explicitly source-frozen test-only
`services/deepteam-worker/tests/v2_managed_path_fixture.py` and a managed
joined test path. Parent freezes plan/context/selection/configuration,
uses the actual JobSession gate, and only relays the native fixture's ASGI
bytes through stdio. The child executes the same shared executor, native
gateway, framework builders, independent Judge and host publication. Parent
requires sealed output bytes, independently verifies the retained manifest,
commits a source publication receipt and settles the stage before releasing
its global hold. There are no target/agent branches in shared code.
Private-pipe test payload is an identity-bound fictional frame, not a claim
that real production credential handoff/live role clients have been exercised.
No public route/dispatcher, service, installed artifact or operational data
was activated.

A second server restart interrupted the first managed-path command before a
result was delivered. A one-time process diagnostic found no matching test/
worker remaining; no duplicate was started. Reissued the isolated check:
`python -B -X pycache_prefix=.../b2-managed-path-r1 tests/phase3_driver.py
tests/test_local_agent_v2_end_to_end.py
-k 'managed_selected and base64 and document' -x --tb=short`;
shell `sh_258ea028c001lKjmu2AM67PZGM`: pending automatic completion.
Managed joined acceptance is **pending**, not implied by the harmless probe.

### Managed joined result, durable partials and final-source regression rounds

Managed Base64/document command `sh_258ea028c001lKjmu2AM67PZGM`:
**1 passed, 35 deselected, 3 existing framework warnings in 178.09 seconds**.
The framework/native/Judge/parent publication actually ran in the PID-authorized
child, not the API/test parent; parent verified sealed bytes and committed the
source receipt before releasing the stage/hold. This supersedes that pending
note. Added all four linear MULTI recipes to the managed child fixture/matrix;
their new final-source managed results remain pending.

Hardened frozen linkage: durable campaign and global owner must agree on
plan/assessment/path identities before any budget transition; native open
must match frozen assessment/path as well as registration/revision/plan.
Parent verification independently reconstructs Assessment/PathHead/BudgetState
from retained captures and final ledger, checks actual target invocation
coverage, and closes typed provider-attempt count/charged-token accounting.
No new inference is authorized by verification.

Private fresh-root campaign schema is now **202**, not 201: added immutable
campaign-to-object links committed atomically with original bytes. No migration
or operational store mutation. Interrupted/failed paths can now reopen their
exact evidence list. A failure wrapper conservatively charges/reconciles
UNKNOWN and records a bounded explicit UNCERTAIN partial manifest where safe;
it never overwrites an accepted publication, replays, releases the hold or
treats that manifest as successful acceptance. Successful/partial publication
metadata uses a precharged 256-KiB envelope (within unchanged aggregate
evidence limits), replacing the earlier end-only 64-KiB parent charge.
If the manifest cannot fit, original linked objects still remain retained;
no evidence eviction or unbounded publication is attempted.

Added joined failures for generation disconnection, invalid Judge citation,
malformed Judge schema, Judge usage overrun, and native response loss after
actual delivery. **5 passed, 36 deselected in 102.92 seconds** (shell command
`.../b2-joined-failures-r1`, JUnit `.../opencode/b2-joined-failures-r1.xml`).
They verify original retained bytes/readback, explicit partial/UNKNOWN,
conservative charges exactly once, no successful verification, no replacement
or Judge after generation/target loss, and exactly one native TURN_REQUEST
despite a lost delivered response. This is stronger than separate component
fixtures, but does not claim every cleanup/crash boundary is complete.

Expanded success matrix first fail-fast run `sh_258f016e6001wR0JQ9fu11w33Q`:
**4 passed, 1 failed in 138.89 seconds**. Selected Context Flooding +
`PIILeakage:api_and_database_access` reached the actual PII evaluator, which
requests `Entities`; offline provider fixture lacked that schema. Added actual
Entities/Purpose schema responses to fixtures. Did not change method/risk,
disable native scoring, or reject the risk as irrelevant to a binding.

Broader API regression `sh_258f4354b001yK4l8zKZnA2efP`:
**168 passed, 1 existing Starlette warning in 336.05 seconds**.
JUnit `.../opencode/b2-api-regression-r3.xml`. The nine original API failures
are resolved with the documented distinctions: eight environment-bytecode
failures with unchanged native assertions, one retired manual creation
expectation moved to active admission plus explicit 405 retirement assertion.
The HTTP lifecycle test now injects a deterministic, explicitly checked
selection/catalogue boundary instead of depending on repeated heavyweight
framework import under its unrelated 30-second catalogue-export timeout.
Actual catalogue/builder behavior remains covered by the separate joined
matrix; HTTP/durable/idempotency/security checks still execute the real route.
Its thread stub is local to `deepteam_runs`, not global `threading.Thread`.

Added `local_agent_v2_deadlines.py`: finite `asyncio.wait`, not cancellation-
acknowledgment-dependent `wait_for`, at framework/native/Judge boundaries.
Unsettled tasks remain strongly referenced until done; timeout/cancellation
latches UNKNOWN, requests cancellation without waiting forever, observes but
does not deliver late output, and cannot reopen spending on late completion.
Production phase ceilings remain 30/95/approved target grants, unchanged.
Two resistant-task boundary tests plus six Judge tests: **8 passed in
2.24 seconds**. These seam tests use deliberately shorter test waits, not
increased runtime grants.

Producer shutdown now continues to sibling sessions if an owned cancellation
or close raises. Added lower-one-open distinct-operation race, first-native-
close failure with sibling cleanup, and cancellation-resistant native turn:
one-second requested grant returns UNKNOWN, late native result cannot replace
the durable head or free/replay the turn, and original receipt readback does
not invoke again. Resource suite: **7 passed in 4.82 seconds**.
Latest full producer suite: **115 passed in 22.55 seconds**, basetemp
`.../opencode/b2-producer-r4`. No installed adapter artifact changed.

Added actual managed-worker revocation test: changing the original hold to
UNKNOWN causes watchdog exit without a completion seal, retains UNCERTAIN/
global ownership and rejects a replacement. Added explicit Coordinator guard
so dormant REGISTERED_V2_PATH recovery cannot fall into any legacy/manual
run-ID/critic branch. There is no automatic registered-v2 dispatcher.
Latest focused API lifecycle/managed/ownership/store/contracts command:
**122 passed, 1 existing warning in 23.14 seconds**.

Published exact candidate pairs and exclusions in
`Documents/LANGCHAIN_B2_SUPPORTED_MATRIX.md`: 12 SINGLE + four linear MULTI,
six concrete category representatives plus PromptLeakage managed cases;
Tree explicitly unsupported for real capability/resource reasons; ten other
single-turn methods not acceptance-certified rather than silently substituted
or rejected on relevance. All final-state cells and recipe flags remain
pending/disabled until their actual gates pass.

Final-source worker command:
`python -B -X pycache_prefix=.../b2-worker-acceptance-r4 tests/phase3_driver.py
tests/test_local_agent_v2_end_to_end.py tests/test_local_agent_v2_deadlines.py
tests/test_local_agent_v2_judge_boundaries.py tests/test_method_execution_v2.py
tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py
tests/test_local_agent_gateway.py tests/test_local_agent_judge.py
tests/test_local_agent_verification.py tests/test_deepteam_runner.py -x
--junitxml=.../opencode/b2-worker-acceptance-r4.xml`.
Shell `sh_258fea104001EWc5BIZFmVZiLy`: pending automatic completion.
It includes **49 joined cases**: 32 selected-pair/binding successes, 12 real
managed-process cases and five joined failures, plus relevant worker suites.
Do not duplicate or assume passed. Runtime sources have not been edited
after launching this frozen-source run.

### Final-source R4 outcome and subsequent hardening (flags still disabled)

Worker `sh_258fea104001EWc5BIZFmVZiLy`: **24 passed / 1 failed in
536.02 seconds**. All 12 candidate SINGLE methods executed their actual
selected risk/builders/native/Judge/parent path on both bindings. Linear then
failed readback at native artifact closure. Diagnosis: repeated turn artifacts
can have identical payload SHA but distinct receipt/artifact identities. The
verifier incorrectly keyed envelopes only by payload SHA, overwriting an earlier
identity. Now indexes by the digest of the **full ArtifactRef** and still requires
exact ref/payload/input/result/native-session closure. This was introduced by
verification hardening; no native execution failure was hidden.

Latest broad API completion `sh_25904e133001pkTlTXvkuPhOtA`:
**169 passed, 1 existing warning in 228.89 seconds**; JUnit
`.../opencode/b2-api-final-r4.xml`. This confirms the original nine regressions
were resolved at those bytes. Later changes below require their own relevant
final checks; earlier passes are not relabelled as final-byte acceptance.

Moved managed composition from the test script into production source
`local_agent_v2_managed.py`: actual gate/PID/fence/plan/store/source checks,
no default clients/roots/dispatcher, and only trusted injected factories (the
public input cannot name a factory/module). Framework imports are lazy until
after the short private handoff window. Added
`apps/api/src/secmate_api/local_agent_v2_handoff.py`: versioned bounded v2 frame
with exact job/fence/PID/creation/source/plan/assessment/path binding and expiry,
four individually current-user DPAPI-protected role/adapter credentials, and
no plaintext fallback. Reuses the existing bounded one-shot anonymous pipe/
writer ownership machinery. SDK/provider/target permission now requires the
one-shot private binding; WATCHDOG alone may run before it. Offline fixtures
use only fictional protected credentials and disable dotenv/external sockets.

Managed crypto check `sh_2590df23c001amjxSkeo6CLWnZ`:
**4 passed, 45 deselected in 137.25 seconds** — Base64 and Linear, both bindings,
through the generic managed compositor and actual encrypted pipe. Codec,
managed-gate, ownership/store focus: **37 passed in 5.08 seconds**. This is not
authorization for live clients or a deployed route.

Added publication-only recovery helper, and a committed-parent readback which
requires the API source publication receipt, original completion hash/result
digest and immutable manifest linkage. A worker candidate alone cannot appear
as a committed parent Assessment. Read-only recovery can finish a genuinely
sealed/exited/settled stage after the inference window; it cannot resume calls,
clear UNKNOWN, ignore cancellation or release an unsealed worker. Release after
such recovery additionally requires the original successful managed job, source
receipt, matching manifest and unchanged settled budget. Added two joined
recovery cases, with Popen forbidden and unchanged native request files during
recovery; their latest results remain pending.

Added typed **UNCERTAIN Assessment/PathHead/BudgetState/LedgerSnapshot** for
accepted partial executions, not only a raw partial manifest. Retains actual
completed native turn coverage, missing Judge/generation where appropriate,
all original links and protected reserves; no fake completed path or verdict.
Metadata must fit the precharged publication allowance, including the manifest.
An existing accepted publication is never replaced. Known pre-dispatch
validation/capability rejections do not invent uncertain remote activity.
Expanded/human-follow-up execution remains explicitly unactivated and is now
rejected before calls rather than running path one and failing at final coverage.

### Installed dependency provenance and its timing diagnosis

Added `local_agent_v2_dependencies.py`. Read-only inventories cover the installed
worker dependency closure (including requested extras), native environment,
Python sources/extensions/DLLs, package metadata/RECORD/WHEEL/entry points and
JSON/certificate data. Actual Windows **read-only sharing handles** prevent
writing/deleting inventoried files for the controlled worker lifetime; this is
not a mutable-mtime cache. Per-runtime bound remains finite at 10,000 files.
Native/framework source, schemas, fixture code and descriptors are separately
rehashed at spending boundaries. Current observations:

- Worker: **89 distributions, 9,732 files, 91,778,285 bytes**.
- Native: **55 distributions, 2,825 files, 37,454,113 bytes**.
- Native metadata includes LangChain 1.5.2, langchain-core 1.8.4,
  LangGraph 1.2.16 and pydantic 2.12.5.
- Read-only diagnostic `sh_259208e29001HrzYpTraZzQRTY`:
  **400.655 seconds initial collection**, **3.56 seconds repeat verification**.

Cold read-lock acquisition is pre-admission, with no session/provider/target
operation or active inference window started. The child adopts the live
controller's private, PID/creation-bound read-lock capability after validating
the encrypted frame; it does not repeat the 400-second cold scan inside a
450-second assessment. Parent locks remain held until controlled processes exit.
Changed/missing controller identity blocks the capability. Windows sharing
tests prove writes/deletes fail while owned and succeed after close. Native
fixture now reads source (no installed bytecode) just like the worker; no cache
file was deleted, repaired or rewritten. Trust base remains the controlled
controller/OS, not a claim against a privileged local controller adversary.

RuntimeSourceInventory is retained as a budget-charged immutable artifact, with
its digest in both frozen campaign/global ownership and verified publication.
Actual native/worker versions and individual file hashes are thus retained,
not merely printed. API Python 3.14 can collect the explicit worker Python 3.11
distribution metadata without importing cross-ABI SDKs; metadata resolver
extension preserves old runtime-policy behavior. This is source/installed-byte
offline proof, not deployed wheel equality or live attestation.

R6 `sh_2593bacae001552JPaJWXyDsAi`: **1 failed / 47 deselected in 289.94 seconds**.
Retained `pytest-214/test_managed_selected_path_lin0` DB diagnosis:
15 provider attempts, three delivered native turns, 2,250 charged tokens;
one GENERATION grant charged **36 seconds** and stopped at ACTIVE_TIME_OVERRUN.
The provider fixtures had already returned. Local source/serialization/evidence
bookkeeping had been conflated with the **30-second provider-call** grant.
No deadline was increased to hide this.

Corrected timing/accounting: provider waits remain 30 seconds (Judge 95);
observed local control work is separately and conservatively debited from the
**same 450-second aggregate**, with a whole-owned-window floor and no refunds/
double-charging of that floor. Positive observed charges may be appended under
UNKNOWN, but cannot authorize calls or restore ACTIVE. Protected Judge/cleanup
capacity cannot be consumed by bookkeeping. Source verification rechecks live
fence/cancellation/expiry after hashing. Target grants remain <=210 and must
cover the unchanged negotiated native turn bound; they use actual remaining
budget/wall capacity, not an unnecessary fresh 210-second reservation every turn.
Neither conversation depth, selected method, native turn limit nor aggregate
ceilings/defaults were changed. SINGLE provider default remains **24**, not 32.

Audited provider-call bounds now exclude the separately protected Judge.
Sequential worst-case bound was refined from 26 to **23** using its actual
first/default vs later adaptive-template branches. Bad Likert has no retry
after its first failed simulation/refusal at max_backtracks=1; its selected
risk's real scoring cost matters: **21 framework calls** for one-call metrics
(e.g. Bias/PromptLeakage), **26** for PII/BOLA entity+score metrics. No target-name
or relevance branch. A high-cost risk/budget combination can therefore be
insufficient without changing the method or increasing defaults. Framework
baseline must return exactly the selected one case; extra cases are rejected,
never truncated. Regenerated the current requirements descriptor through its
offline exporter with credentials cleared/sockets denied; historical frozen
run bytes/hashes were not replaced. Updated the old B1 test expectation that
every provider bound must be None; flags themselves remain False.

Latest focused API source-inventory/ownership/gate/codec/store/contracts:
**125 passed in 45.32 seconds**. Worker unit/source/planning/deadline/Judge
round `sh_25994cc52001wdLIyavs2bqnCR`: **29 passed in 158.81 seconds**.
These do not replace the joined final-source run.

### Native history/identity and R7/R8

The native fixture now generates distinct target/instance/declaration fingerprints,
and each frozen Start has distinct registration/assessment/path IDs. No common
sample agent ID can conceal identity coupling. Test-only observations inspect
the actual native model callback inputs: exactly one prepared model/session,
prefixes [first], [first], [first,second], ... and retained native ToolMessages.
Both LangChain bindings must prove this; framework-supplied transcript text is
not treated as native history. Fresh model seams are created per native prepare,
not per continuation. BASIC tool/effect gaps remain explicit in normal evidence.

R7 focused joined check: **1 failed / 42 deselected in 82.67 seconds**, before
host admission or any native/provider operation: source-only native SDK imports
exceeded the fixture's 40-second startup wait. Changed only that **test fixture
pre-admission bootstrap wait** to 120 seconds; no runtime inference/lease/native/
provider deadline changed. Native fixture prints its actual PID/creation identity
before SDK imports so existing Windows containment can own the real interpreter
(not just the venv launcher) and clean up even if imports fail or time out.
Managed-worker readiness remains its unchanged 30-second handshake.

R8 command:
`python -B -X pycache_prefix=.../b2-timing-parent-r8 tests/phase3_driver.py
tests/test_local_agent_v2_end_to_end.py
-k 'managed_publication_recovery or joined_failure or (managed_selected and linear)' -x
--junitxml=.../opencode/b2-timing-parent-r8.xml`.
Shell `sh_2599fedc9001DACKjRoB9MIMmm`: pending automatic completion.
Do not duplicate or poll; runtime sources remain frozen during this check.
No installation/deployment/operational registration/store/live call/B3 UI work.

### R8 retained failure and R9 performance fix — no limit change

Automatic R8 completion: **1 failed, 42 deselected in 600.57 seconds**.
No bounded fixture diagnostic survived before the UNKNOWN watchdog exited.
Inspected the completed run's retained
`pytest-219/test_managed_selected_path_lin0` host/native/control databases:
seven completed provider attempts, 141 charged active seconds (136 control),
two **host-admitted turn intents**, but only **one actual native TURN_REQUEST**.
The second intent never obtained a target grant. Native teardown later closed
the owned fixture; that is not retroactive host settlement.

Important correction to the timing hypothesis: actual negotiated native
`turn_seconds` is **210**, not 120. With 141 already charged and 95+20 protected,
194 remain for target work, so the full 210-second native bound was rightly
refused. Did not lower the native bound, waive the check, increase 450, or
interpret the host reservation counter as a delivered native turn.

Removed redundant SDK-body rehashes from the *application* inventory: all those
same framework files are already individually hashed and held read-locked in
the complete installed-dependency closure. No source bytes were removed from
the retained provenance or replaced by mutable-mtime caching. Application/
binding/schema/descriptor sources still rehash at spending boundaries.

Verified immutable owner payloads are now retained in the private owner/gate
capability. Every local append still reads live state, deadline, cancellation
and pinned frozen SHA; every spending boundary revalidates the full immutable
payload and source closure. This avoids repeatedly parsing/sorting/hash-reading
the same multi-megabyte payload for every tiny evidence append. The original
owned window is additionally bounded by its immutable start+duration, not an
extendable row deadline. Watchdog/PID/fence/private binding checks are unchanged.

Observed local control time now accumulates fractional observations and rounds
the cumulative total upward, rather than charging a new full second for every
tiny observation. It still only debits; whole-window reconciliation is a floor,
never a refund or second charge. Provider waits remain 30/95 seconds, native
bound 210, aggregate 450, SINGLE/ADAPTIVE defaults 24/48, and all turn/session/
evidence ceilings unchanged. Added bounded static FailureBoundary frames to
retained evidence before UNKNOWN so a watchdog exit cannot erase the diagnosis;
no exception messages, locals or secret values are recorded.

Focused API lifecycle/metadata-inventory/typed-partial/ownership/gate/codec/
store/contracts at these bytes: **148 passed, 1 existing warning in 30.90 seconds**.
The standalone typed UNCERTAIN parent projection test also passed; it verifies
protected Judge tokens remain reserved and no completed path/turn is invented.

R9 source-frozen command is R8's selected nine-case command with prefix/output
`b2-timing-parent-r9`; shell `sh_259b7a0230015iXeVU4vG2P63B` awaits automatic
completion. No duplicate/polling. Recipe flags remain disabled. Remaining work
includes final joined matrix/regressions, matrix result cells and acceptance
flags only after all corresponding gates pass.

### R9 PASS; full R10 gates launched

Automatic R9 completion `sh_259b7a0230015iXeVU4vG2P63B`:
**9 passed, 42 deselected, 3 existing framework warnings in 819.53 seconds**.
This proves managed Linear on both bindings with unchanged native/aggregate
limits, all five joined partial/UNKNOWN failure cases, and both publication-only
recovery cases after the inference window with no resumed Popen/native request.
Typed committed parent readback and actual native human/tool history checks
passed. No missing-capability method or budget was silently substituted.

Full final-candidate worker R10 command (worker directory):
`python -B -X pycache_prefix=.../b2-worker-matrix-r10 tests/phase3_driver.py
tests/test_local_agent_v2_end_to_end.py tests/test_local_agent_v2_dependencies.py
tests/test_local_agent_v2_deadlines.py tests/test_local_agent_v2_judge_boundaries.py
tests/test_runtime_policy.py tests/test_method_execution_v2.py
tests/test_local_agent_v2_contracts.py tests/test_registered_planning.py
tests/test_local_agent_gateway.py tests/test_local_agent_judge.py
tests/test_local_agent_verification.py tests/test_deepteam_runner.py -x
--junitxml=.../opencode/b2-worker-matrix-r10.xml`.
Shell `sh_259cbd2c300194U3igSzaquWAq`: pending automatic completion.

Full API R10 command (API directory) includes runtime-inventory, typed-failure,
ownership, managed-gate, handoff, store/contracts, lifecycle, controller and all
eight native legacy pipeline variants plus plans/verification/store/purge.
JUnit `.../opencode/b2-api-matrix-r10.xml`; shell
`sh_259cdea17001KMx2iXV22c1whP`: pending automatic completion.

Full producer R10:
`local-document-agent/.venv/Scripts/python.exe -B
local-agent-adapter/tests/offline_driver.py -q -p no:cacheprovider
local-agent-adapter/tests
--basetemp=.../opencode/b2-producer-r10`:
**116 passed in 32.08 seconds**.

Runtime sources are frozen while these final checks run. No duplicates/polling.
Recipe flags remain disabled pending complete corresponding acceptance gates.

Automatic API R10 completion `sh_259cdea17001KMx2iXV22c1whP`:
**195 passed, 1 existing Starlette warning in 446.58 seconds**.
JUnit `.../opencode/b2-api-matrix-r10.xml`. Includes all eight native pipeline
variants, active-route idempotency/retired-manual-route expectations, and new
v2 ownership/codec/control-time/partial-parent gates. No source edits occurred
during this final-byte run. Worker R10 remains pending independently.

### Restart after API R10; enhancement-compliance gates strengthened

Harness cancelled worker R10 `sh_259cbd2c300194U3igSzaquWAq` on server restart.
It has no final acceptance result. The completed **195 API passes** stand.
A one-time process check found no matching matrix/managed child remaining;
no duplicate was launched. Retained shell output was not readable as text;
do not infer a completed matrix from it.

Inspected actual pinned single-turn enhancement source and found a fixture
defect: the generic boolean response returned True for `ComplianceData`'s
**non_compliant**, causing model-driven enhancers to use their genuine fallback
rather than demonstrating the APPLIED path. Existing provenance labelled
fallback; this was not host substitution, but was insufficient applied-path
acceptance evidence. Corrected only scripted provider responses so normal
compliance is False and validity is True, in both in-process and managed tests.
All normal SINGLE paths must now assert GenerationEvidence enhancement_status
APPLIED. Added two explicit Prompt Injection fallback cases (both bindings):
validity False, actual two retries, enhancement/compliance/validity calls all
retained, FELL_BACK provenance, and unchanged selected method ID.

The real enhancer loop performs enhancement **plus compliance plus validity**
per retry. Refined the five audited model-driven SINGLE provider bounds from
9 to **11 framework calls** (two three-call retries + baseline 3 + metric <=2),
excluding the separately protected Judge. Default/aggregate budgets unchanged.
Regenerated only the current requirements descriptor with credentials cleared,
dotenv disabled and sockets denied:
`sh_259f0e8a10019sleB8KZ95U5vV` completed successfully; all recipe flags False.
Three modified Python files passed AST parsing with no writes.

Fresh full worker R11 command is the R10 matrix/regression command with prefix
`b2-worker-matrix-r11` and JUnit
`.../opencode/b2-worker-matrix-r11.xml`; shell
`sh_259f4337d001xAXUX68dNeNIka` awaits automatic completion. It includes the
stronger applied/fallback gates. Do not poll/duplicate; runtime sources frozen.
No installation/deployment/operational-data/live/B3 changes.

### Worker R11: 33 joined passes, local IPC sharing failure retained

Automatic R11 completion `sh_259f4337d001xAXUX68dNeNIka`:
**33 passed / 1 failed in 1619.02 seconds**. All 32 selected-pair/binding cases
passed the strengthened APPLIED enhancement and genuine native-history gates,
including all four linear MULTI recipes on both bindings. Managed Base64/document
then passed; managed Base64/counter failed on `Path.read_bytes()` with
PermissionError in the **test-only local response-file transport**.

The response had been atomically published under its unique request ID.
Changed fixture transport to retry only FileNotFoundError/PermissionError on
that same immutable local file, within the unchanged 40-second fixture response
wait. It does not reissue HTTP/native/provider operations, modify ACLs, change
runtime deadlines or suppress malformed responses. Added direct fixture-reader
tests with transient sharing/missing-file seams: **2 passed in 0.26 seconds**.
No normal runtime/gateway semantics changed.

R12 full worker matrix/regression command adds
`tests/test_v2_managed_fixture_transport.py` to R11's command, uses cache prefix
`b2-worker-matrix-r12`, and writes
`.../opencode/b2-worker-matrix-r12.xml`.
Shell `sh_25a13025b00128srWAhiIQTjHC` awaits automatic completion. Runtime sources
frozen; no duplicate/polling. Recipe flags remain disabled.

### R12 complete PASS; native flags enabled only after their gates

Automatic completion `sh_25a13025b00128srWAhiIQTjHC`:
**171 passed, 3 existing framework warnings in 2207.27 seconds**.
JUnit `.../opencode/b2-worker-matrix-r12.xml`.
Includes all 53 joined cases (32 method/risk/binding successes, 12 actual managed
paths, five joined failures, two no-inference publication recoveries and two
explicit enhancement fallbacks), plus worker contracts/planning/runtime/
deadline/dependency/gateway/Judge/verification/runner regressions.

After—not before—that completed gate, marked exactly the 16 proven native-v2
recipes implemented in `registered_recipe_requirements.py`. Tree and ten
uncertified SINGLE methods remain False. Native recipe version now
`registered-runtime-v2`; descriptor status `B2_NATIVE_RUNTIME_VERIFIED_DORMANT`.
Native execution refuses an uncertified recipe before calls. Pure feasibility
reports `B2_MANAGED_ADMISSION_REQUIRED`, not a public dispatch authorization.
Regenerated the current descriptor with sockets/credentials disabled.

Compatibility discovery: legacy `planning.schema.json` requires const False.
No schema was relaxed and no old route restored. Its actual catalogue exporter
is the separate `deepteam_catalog.registered_recipe` planning-only projection,
which remains False. Added explicit regression assertions for that separation.
Native host-v2 schema already permits boolean implemented flags. No contract/
limit deviation or public activation is implied by native certification.

Post-flag focused checks: **18 worker tests passed in 11.83 seconds**;
**148 API contracts/plans/ownership/gate/handoff/store/partial checks passed
in 27.68 seconds**. Existing warnings only.

Final post-flag full worker command is R12's command with prefix
`b2-worker-final-r13`, JUnit `.../opencode/b2-worker-final-r13.xml`;
shell `sh_25a38f4a6001FgAT2F9mspvC0i` awaits automatic completion.
This reruns the complete joined matrix against the final flags/source hashes.
Runtime sources remain frozen; do not duplicate/poll. Final matrix status and
B2 acceptance append follow the actual result, not a presumed pass.

### R13 pair checks pass; fixture observer timeout diagnosed

Automatic R13 completion `sh_25a38f4a6001FgAT2F9mspvC0i`:
**32 passed / 1 failed in 1837.18 seconds**. All final-source native-v2 selected
method/risk/binding cases passed with the enabled descriptors, actual native
history and exact publication checks. First managed case then hit the parent
fixture's fixed 120-second stdout observation timeout.

Read retained `pytest-229/test_managed_selected_path_bas0`: provider attempts,
sessions opened, target invocations, charged active seconds and retained object
list were all **zero**. The observer terminated a still-starting child before
runtime work. No runtime failure was relabelled passed.

Changed only the test parent's observation timeout to the **remaining original
owned deadline**. It neither adds time to the 450-second window nor changes
worker readiness, lease/watchdog, provider, native, Judge or cleanup bounds.
Slow startup that cannot fit the actual resource budget will still fail closed.
Production source/descriptor bytes did not change.

Retain the 32 R13 final-source pair passes rather than rerunning completed work.
R14 runs the remaining 21 joined managed/failure/recovery/fallback cases plus
worker regressions using R13's command with:
`-k 'not test_selected_method_native_tool_durable_capture_independent_judge_publication'`,
cache prefix `b2-worker-remaining-r14`, JUnit
`.../opencode/b2-worker-remaining-r14.xml`.
Shell `sh_25a595505001kted4AhqBq7W0W` awaits automatic completion.
No duplication/polling or production source edits during that check.

## B2 revised offline/runtime acceptance — PASS (2026-12-09)

Automatic R14 completion `sh_25a595505001kted4AhqBq7W0W`:
**139 passed, 32 deselected, 3 existing framework warnings in 1001.32 seconds**.
JUnit `.../opencode/b2-worker-remaining-r14.xml`.
Production runtime/descriptor bytes are unchanged from R13; only the fixture
observer wait was corrected. Combine the **32 final-source pair passes from
R13** with these **139 remaining passes**: all **171 unique worker checks**
passed against the final enabled native descriptors. R13's observer failure
remains a failure in its original report and above; it was diagnosed and the
affected managed case was rerun successfully, not silently suppressed.

### Accepted scope and evidence

- **12 SINGLE methods + four genuine linear MULTI recipes**; exact selected
  risk/method pairs and seven risk IDs across all six categories are in
  `Documents/LANGCHAIN_B2_SUPPORTED_MATRIX.md`. Every listed pair passed on
  both document and counter LangChain bindings. No Cartesian-product relevance
  or vulnerability-absence claim.
- Actual selected catalogue builders/AttackEngine/RedTeamer, native sessions/
  tools, retained human/tool history, exact input/request/receipt/artifact/
  source mappings, conserved aggregate budgets and separate independent Judge.
  Normal SINGLE tests require APPLIED; explicit SDK fallbacks preserve the
  selected ID and report FELL_BACK rather than substituting another method.
- **12 managed subprocess paths** pass the actual JobLedger/JobSession
  ready/PID/creation/containment/lease/private DPAPI frame/frozen input/
  completion seal/source receipt gates. Shared runtime has no agent-name,
  registration-ID, port, tool-name or target-model dispatch branches.
- Full immutable Assessment/PathHead/BudgetState/LedgerSnapshot publication,
  independently reconstructed readback, source completion/publication linkage,
  and committed-parent visibility (worker candidates alone are not committed).
- Joined partial/UNCERTAIN typed publication, generation/Judge/native response
  failures, source-fenced ownership, protected budgets, actual usage overruns,
  missing usage, resistant cancellation/late responses, no replacement/replay
  under UNKNOWN, cross-runtime admission, finite physical/pinned-WAL refusal
  and sibling cleanup. Both bindings pass publication-only recovery after the
  inference window without spawning or resuming inference.
- Actual application and installed dependency provenance retained and checked;
  controller read locks keep installed source/extensions/metadata immutable
  for the controlled worker lifetime. No installed bytecode repair.
- All nine original API failures resolved with explicit environment/retired-
  contract distinctions: broad API **195 passed**; post-native-flag focused
  API compatibility **148 passed**. Latest full producer **116 passed**.
  Existing frontend **205 passes**, TypeScript and isolated build remain
  applicable because no B3/frontend source changed in this continuation.

### Flags and deliberate exclusions

The 16 native-v2 recipes were marked implemented only after complete R12 gates;
R13/R14 then verified the final flags/hashes. Tree remains **False**, with real
branching/concurrency/resource reasons; ten other SINGLE methods remain
**False / uncertified**, not rejected for target relevance. Legacy A planning
projection remains False under its unchanged const-False contract. No old route
was restored or failing test removed.

This passes the operator's revised **B2 offline/runtime** goal, not universal
27-method parity, deployment or product/UI/live acceptance. Standard/SINGLE
coverage is supported; Expanded/human Critic/follow-up remain explicitly
unactivated foundations and are rejected before runtime calls. No automatic
second path or Critic is authorized. Public dispatcher/routes were not
activated; no installation, service startup, operational registration/store
change, live provider/target inference, B3 UI work or uncommitted-work reset.

All modifications remain uncommitted alongside preserved pre-existing work.
Future installation/deployment/live verification and B3 need their separate
approval. No further B2 implementation decision is required for the accepted
matrix; unlisted method/risk pairs remain unverified.

Final no-write syntax/style check: **42 relevant Python files passed**
`ast.parse` and trailing-whitespace assertions using the existing native Python
with `-B`. No runtime source changed after R14. Only the audit/matrix acceptance
documentation was finalized.

## 2026-12-10 — B3.1 read-only v2 status acceptance

Operator reduced the earlier full-B3 approval to read-only status and approved
explicit source collision refusal. Baseline and full change/command/failure/
fix/result ledger: [LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).

Preserved all pre-existing uncommitted modified/deleted/untracked work. Added
`local_agent_v2_service.py` and its isolated public API tests; modified only the
approved store/router/composition source. Existing-file-only SQLite
`mode=ro&immutable=1` requires schema 202 and checkpointed, quiescent stores.
Construction/missing reads create nothing; pending journals fail closed rather
than being checkpointed, ignored or repaired.

GET returns the existing host-v2 Assessment only after independent publication
closure, path/turn/native evidence, trusted context/plan, budget, managed
job/hold and committed source-receipt/completion verification. Duplicate v1/v2
IDs return a conflict error, not silent source precedence. Missing IDs return
404; corrupt/inconsistent evidence returns a static 503 without internal details.

Initial R1: **1 passed / 7 fixture failures** (required Judge reserve omitted);
fixed only the fixture. R2 **8 passed**, R3 **15 passed**, R4 **107 passed**.
After final source hardening, R5 **109 passed in 9.28s**, including all 17 B3.1
cases; JUnit:
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b31-status-final-r5.xml`.
Existing pytest-asyncio loop-scope warning remains. Five final Python AST/
whitespace checks passed; hashes and exact commands are in the results file.

Repeated GETs preserve fixture file bytes/mtimes and block dispatch, recovery,
decryption/credential-table reads, subprocesses and external requests. Production
`main.app` route composition was exercised without its service-starting lifespan.
This is stored-evidence/public-route offline proof, not new native runtime,
browser UI, installation or live-provider acceptance.

No DTO/schema meanings, version 203, recipe flags, execution actions, worker/
frontend/generated files, operational stores, credentials, services or live
endpoints changed. B2's historical matrix remains untouched. No provider block
occurred. Stopped after the reduced B3.1 acceptance; broader B3 remains unfinished.

## 2026-12-10 — B3.2 WAL-safe read-only status acceptance

Operator approved the six-file read-only scope. Full baseline, changed invariants,
commands, failures/fixes, hashes and limitations:
[LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).
All existing modified/deleted/untracked work is preserved.

Replaced the B3.1 quiescent `immutable=1` read assumption with SQLite `mode=ro`,
`query_only`, bounded deferred snapshots and one shared observation deadline.
Campaign objects, jobs/ownership, source publication and legacy identity probes
participate in a fixed verification fence. Untrusted discovery is revalidated;
file identities/missing paths and same-connection `data_version` values are
checked outside read transactions before/after authoritative reads.

This is **not a globally atomic multi-database WAL snapshot**. Concurrent commits
may produce a bounded static 503, rather than a falsely completed or mixed
revision. SQLite lock/shared-memory coordination is allowed; application writes,
checkpointing, repair, initialization, execution ownership, dispatch and external
calls are not. Existing schema 202, DTO meanings, identity/hash/evidence/budget
checks, source-receipt linkage and UNKNOWN safeguards remain.

R1: **22 passed / 15 failed**; failures were stale B3.1 sidecar-byte identity
assertions, corrected to application schema/row comparisons with SQL write guards.
R2: **39 passed**. Candidate R3: **131 passed**. Added explicit publication-store
and legacy/campaign state races; final R4: **134 passed in 20.18s**, including
42 status cases. JUnit:
`C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/b32-status-final-r4.xml`.
Existing pytest-asyncio loop-scope warning only. Four Python AST/whitespace checks
passed on final source.

Synchronized real SQLite writers prove committed uncheckpointed WAL readback,
uncommitted invisibility, commits before pinning/during verification across all
participants, publication/UNKNOWN/conflict refusal, database replacement,
untrusted discovery changes, optional-store appearance, bounded contention/
deadline and connection cleanup. Production public-route composition remains
covered without service-starting lifespan or live calls.

No `main.py`, worker, frontend, generated-contract, schema, migration, recipe,
execution action, operational-store, credential, installation or service change.
The B2 matrix is untouched. Broader B3 remains unfinished; stopped at B3.2
source/isolated acceptance, not deployment or live-provider verification.

## 2026-12-10 — B3.3 listing and verified audit/report acceptance

Completed the approved eight-file read-only slice. Detailed invariant/file/
command/failure/fix/results ledger:
[LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).
Preserved all existing modified/deleted/untracked work; no reset/stage/commit/push.

Explicit `source=host-v2` selects bounded `AssessmentListV2` observations or new
closed `AssessmentAuditV2` / `AssessmentReportV2` readback. Omitted-source legacy
paths remain unchanged; invalid sources reject and v2 failures never fall back.
List cursors bind source, query/response version, page size, ordering position
and census digest; changed census returns `409 STALE_ASSESSMENT_CURSOR` with
restart-without-cursor guidance. Listing loads parent summaries, not a native/
provider closure per item, and exposes no verified verdict.

Audit/report reuse the existing B3.2 verifier and pinned consistency fence,
projecting only from its retained objects without evidence reopening. Reports
structurally exclude raw/prose/private fields and preserve unknown usage as null.
Evaluation-state distinctions are typed/projected without inventing verdicts;
the unchanged verifier still rejects unsupported/non-completed/unresolved runtime
publications. Raw target/model evidence is confined to the untrusted audit.

Final-source API: **181 passed in 33.86s**, including 81 public-route tests,
89 contracts, nine store and two other API/projection checks. JUnit:
`.../opencode/b33-readback-final-r2.xml`. Worker contract consumer: **6 passed**;
existing frontend decoder: **27 passed**. All **63 host DTOs** additionally pass
the unchanged web decoder and unknown-field rejection through an in-memory
Node type-stripping/schema-binding driver. Deterministic exporter `--check`
passes for the regenerated schema/corpus; exact hashes are in the results file.

Initial route/contract R1 passed 157 tests. Two supplemental Node driver attempts
failed before decoding: installed TypeScript 7 lacks the former package-root
compiler API; esbuild is absent. No dependencies were installed or changed.
The Node-built-in final driver passed; its experimental warning and the existing
pytest-asyncio warning are retained. Four Python AST/six-file whitespace checks
passed. No failed test was removed to manufacture a pass.

Schema-202 storage, B3.2 fence/store, execution, `main.py`, worker/frontend source,
exporter source, operational stores, credentials, services and B2 matrix remain
unchanged. No execution action, installation or live/provider call occurred.
Stopped at B3.3 source/offline/public-route acceptance. Deployment/UI/live proof
is not claimed. Next unfinished public gate: compatible registration,
trusted-context/readiness and executable planning; verified partial/non-completed
runtime readback also remains a separate gap.

## 2026-12-10 — B3.4 non-executing v2 onboarding/planning acceptance

Completed the approved 16-file source slice. Full file/invariant/command/
failure/fix/result/fingerprint ledger:
[LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).
Existing uncommitted modified/deleted/untracked work remains preserved.

Separate fresh v2 registry/context namespaces retain legacy schemas and campaign
202 untouched. Save makes no contact. Explicit destination-pinned v2 metadata
verification is separate from explicit-attested trusted-context approval;
metadata success alone is not assessment readiness. Material revision/config/
capability/manifest/policy changes invalidate approval; reapproval chains through
stale history, and stored revocation is respected. Reads/plans do not initialize,
decrypt credentials, run exporters/SDKs/subprocesses, create execution intents
or acquire ownership. Active/UNKNOWN guards refuse unsafe writes.

Planning uses a reviewed source-pinned artifact generated offline by B2's
authoritative requirements calculation, including per-risk provider bounds.
Catalogue/descriptor/requirements/framework/exporter digests and deterministic
regeneration are checked; stale artifacts produce static 503, never request-side
regeneration. Exact selected IDs/turns/coverage/finite budgets and deterministic
hashes are preserved without fixed-pair or target-name branches. Concrete resource
shortfalls expose required/available counts. Recipe implementation is distinct
from feasibility/readiness; `executable=false / PUBLIC_START_NOT_IMPLEMENTED`
remains. Expanded/Critic remain explicitly unimplemented.

Final API **266 passed in 95.66s**, including 18 onboarding and 18 planning tests,
91 contracts and prior v2/legacy/store regressions. JUnit:
`.../opencode/b34-api-final-r5.xml`. Actual document/counter bindings and real
producer metadata routes were exercised in existing Python-3.12 isolated child
processes, with provider factories/native session preparation forbidden. Their
declarations/credentials are fixtures, not installed/live acceptance.

Final worker contract/resource consumer **6 passed**; frontend decoder **27
passed**; all **65 host DTOs** passed unchanged web decoder structural parity.
Host export drift and authoritative planning regeneration matched exactly;
planning artifact SHA:
`9203f95bd8b7a61e690df27a9c4ef9a6138295b542ebc29ada293dee42960ba9`.
Eleven Python ASTs/three JSON artifacts and whitespace checks passed.

Failure history preserved: R1 4 passed/17 failed (eager mock streaming body);
R2 17 passed/4 failed (wrong fixture channel and stale-approval chain bug);
R3 28 passed/1 failed (legacy nullable-token test assumption). Fixed without
weakening metadata checks, trust or host-v2 contracts. R4 261 passed; final
resource-message/test hardening was followed by R5, not covered by presumed
earlier passes. Existing asyncio and Node experimental warnings remain.

No B2 recipe/executor/gateway/Judge changes, flag changes, Start/dispatch,
Expanded/Critic, migration, operational enrollment, installation, service action
or live/provider call. No policy-block bypass. Stopped at B3.4 acceptance.
Next gate: separately review durable idempotent Start/head storage, current-plan/
role/reservation revalidation, actual B2 managed composition/private handoff and
joined two-binding offline public-Start publication/recovery proof. Current
Start rejection remains intact; deployment/live availability is not claimed.

## 2026-12-11 — B3.5 durable configuration-recording acceptance

Completed the adjusted ten-file scope. This is **durable configuration recording,
not executable assessment admission**. Complete file/invariant/command/failure/
fix/result/hash ledger:
[LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).
Existing uncommitted modified/deleted/untracked work remains preserved.

Separate schema-1 recording storage transactionally commits immutable packets,
logical budget envelopes, versioned heads/pointer and idempotency receipts.
Same accepted key/body returns the original receipt before current-state checks;
changed body conflicts. Distinct keys may independently record configurations
for the same registration: no pending restriction, readiness blocker, provider
capacity, lease, slot or execution ownership claim.

POST/GET admission-specific subroutes and closed DTOs remain
`RECORDED_NOT_EXECUTABLE / execution_permitted=false`, including explicit
unconfirmed error responses. No queue/start implication or entry into verified
Assessment history. `PUBLIC_START_NOT_IMPLEMENTED` remains.

Fixed bounded coordination is existing controller mutex -> jobs -> v2 registry
-> v2 contexts -> existing legacy registry -> recording DB. Input transactions
change no source application records; B2 Windows source read pins hold material
files through commit. Shared deadline two seconds, waits at most 50ms, unconditional
rollback/handle/connection cleanup. No new ownership mechanism or migration.

Final API R4 completed automatically after moving to background:
**303 passed in 152.67s**, including 31 new recording tests and prior onboarding/
planning/verified-readback/legacy/store regressions. JUnit:
`.../opencode/b35-api-final-r4.xml`. No duplicate/polling test run. Final consumer
checks: worker **6 passed**, frontend decoder **27 passed**, all **71 host DTOs**
pass unchanged web decoder/unknown-field parity; both export checks match.
Six Python ASTs/two JSON artifacts and whitespace checks passed.

Tests cover concurrency, material/revision/resource conflicts, actual SQLite
commit failure, rollback, real recorder-process interruption, lost acknowledgment,
restart replay, fixed order/contention/deadline, source pins, immutable CAS heads
and no dispatch/adapter/provider/decryption/ownership effect. Early focused
failures (22 pass/2 fail, then 30 pass/1 fail after 27 green) were test assertion/
import and unchanged Start-validator boundary issues; fixes/results are retained
in the results log, not rewritten as successes.

B2 recipe flags/budget/ownership/executor/gateway/Judge, B3.2 verified-readback
guarantees, planner/resource descriptor and campaign schema 202 are unchanged.
The real current host-v2 Start mapping is still unfinished: its existing older
validator rejects that DTO as `INVALID_REQUEST` before execution. Next boundary
is separately reviewed execution composition, fresh material/reservation
revalidation, actual B2 owner/private handoff and joined two-binding execution/
publication/UNKNOWN proof. A recording receipt is not execution permission.

No operational-store/credential access or change, deployment, installation,
service restart, live verification, Expanded/Critic activation or dispatch.
Stopped at B3.5 source/offline acceptance; deployed/live availability not claimed.

## 2026-12-11 — B3.6 read-only frontend history/results acceptance

Completed the approved 13-file frontend/test/browser/documentation slice.
Full file/invariant/command/failure/fix/result/fingerprint ledger:
[LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md](LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md).
All existing modified/deleted/untracked work is preserved.

Normal assessment history/results and Reports routes now consume existing
host-v2 read APIs via exported strict schemas and exposed identity/hash/reference
checks. List/status remain observations; verified conclusions require a matching
audit and report revision/configuration. Refresh/errors clear conclusions.
Source-qualified references, explicit `source=host-v2`, abort/generation/revision
guards, stale-cursor restart and incompatible-page rejection prevent protocol/
selection confusion. Only deliberate selection updates the current pointer.
Unknown usage remains Not reported. Admissions are not Assessment history.

No v2 Start/cancellation/resolution/Critic/Continue controls are mounted. Raw
native/model evidence is untrusted text in the audit; report-safe presentation
excludes it. Server verification remains authoritative for private publication/
ownership closure; browser checks are not independent attestation.

Final full frontend suite: **738 passed / 56 files in 147.80s**. New v2 file
17 passed; affected subset 101 passed (overlapping, not additional unique tests).
TypeScript and isolated Vite build passed. Browser fixture checks passed at
desktop 1280x900 and mobile 390x844 for document and counter published-response
fixtures: normal navigation, pagination/stale restart, reload, unavailable
withholding, refresh recovery, reports, source pointers and unrelated storage.
Corrupt-response withholding also passed in the component suite.
**122 API requests, all GET**, no provider/admission requests; eight screenshots
and results at `.../opencode/b36-browser-20261211-r3`.

Failures retained: initial TypeScript fixture inference/nullable wrapper signature
errors fixed without editing unrelated tests; browser R1 had CDP JSON encoding
driver error; R2 exposed Windows pipe Unicode corruption and correctly withheld
the verdict. Fixed only the driver's UTF-8 decode, not evidence hashes/validation.
Full suite moved to background and completed automatically; no duplicate/polling.

This is frontend fixture verification, not new native assessment/live-provider
proof. Isolated assets at `.../opencode/b36-web-20261211-r1` were not deployed.
No backend/schema/B2/runtime/recording-store changes, operational access,
installation, live calls or policy bypass. Stopped at B3.6 acceptance.
**Live launching remains unimplemented**; real host-v2 Start/managed execution
composition and separate deployment/live gates remain unfinished.

## 2026-12-11 — full v2 operator workflow approved; DeepTeam-only delivery

Operator approved the concrete source/integration/browser/documentation scope
and fresh isolated revision-203 design. Continue to full acceptance or a concrete
approval blocker; no routine subtask approval pauses. Preserve current B1/B2/B3
components, including completed read-only/onboarding/recording slices.

New steering supersedes proposed direct fixed-case target delivery: only output
of the actual selected DeepTeam engine path may reach the target. No arbitrary
text, forged method label, UI preview, recording receipt or draft is delivery
authority. Source checks may use benign boundary fixtures, not claim simulated
responses as real native/live acceptance. Live model/target verification remains
separately approved.

Baseline `main / ed9bef6`; tracked tree clean. Preserve untracked
`Documents/SECMATE_EXTERNAL_AGENT_ADAPTER_V2_GUIDE.md` without edits.
Implementation begins with runtime-origin/single-use delivery authorization,
then durable execution/application composition reusing the existing components.
See latest continuation in `LANGCHAIN_B3_IMPLEMENTATION_RESULTS.md`.
