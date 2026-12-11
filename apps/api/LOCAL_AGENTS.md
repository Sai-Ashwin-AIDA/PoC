# Universal local agents — implementation/operator handover

Authority: `Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md`,
current authorized live-HTTP compatibility/explicit-purge SHA-256 (2026-12-02)
`dea8d707a18114821d05a63ab2099b947a1b64271dc1dc00e24f47b10fa0342e`.
Actual evidence/limitations:
`Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_IMPLEMENTATION_RESULTS.md`.
Phase 2.5 remains ON HOLD.

### Explicit management-demo exception (operator direction, 2026-12-03)

The operator explicitly rejected production-style startup/approval ceremonies
for this internal local PoC. `npm run dev` now starts API/UI/Harbor together,
Vite in `local-demo` mode and Harbor with explicit `--local-demo`.
That Harbor mode uses the operator-authorized automatic startup policy and
refreshes the exact existing demo registration's connection; it requires no
interactive owner acknowledgment. Its record is labeled
`local-demo-startup-policy`, not a human CLI acknowledgment. This supersedes
the manual-startup requirement **only for this explicit local-demo mode**.
Ordinary CLI startup retains the strict default described below.

In local-demo UI mode, the deliberate Start click can review a known accepted
prior terminal intent without another approval click. Backend settled/readiness
proof is still required, and old markers remain. Uncertain/unaccepted starts,
active/UNKNOWN jobs, private writers, evidence validation and truthful results
are not bypassed. No model call occurs on startup. Existing saved token/review
records stay internal and unchanged; do not add new credential-entry steps.
See `Documents/LOCAL_AGENT_LOCAL_STARTUP.md`.

**This is not deployment/startup permission.** Separate historical demo
authorizations/operations are recorded in the results ledger. The current Judge
fixes are offline-only; stale service identities and old startup acknowledgments
are not current readiness. Follow the ledger's explicit scoped dispositions.

## Boundaries

- Agent HTTP: exactly `/local-agent/v1/metadata`, `/runs`, `/runs/{run_id}`,
  `/runs/{run_id}/cancel` under that prefix; authenticated, no discovery/fallback.
- SecMate API: separate `/api/v1/local-agent-registrations` and
  `/api/v1/local-agent-assessments`; explicit protocol
  `secmate-local-agent-http-v1`. No owner-approval/credential-read/delete endpoint.
- Normal assessment target selector merges saved universal pages with existing
  demo/legacy inventory. The read-only
  `GET /api/v1/local-agent-registrations/{id}/assessment-spec` exposes only the
  current valid trusted public spec/revision/hash and support descriptor. It
  never checks the target, decrypts a token, approves an owner or starts work.
  Unsupported modes are left visible but blocked, not silently converted.
  Inventory/spec errors never fall back to a legacy API. Run/progress/cancel/
  results/restore stay explicitly universal; uncertain start markers block
  resubmission and are not proof of backend UNKNOWN resolution.
- A deliberate **Start assessment** click is the per-run authorization action in
  both universal launchers; there is no extra approval checkbox. Only that click
  constructs `authorization_attested:true`. Trusted review/startup acknowledgment,
  exact current spec/revision/readiness, modes, budget and ownership still gate it.
  Recovery and pending-intent blockers are explained separately; no marker clearing.
  “Estimated AI requests per assessment: 2” means generation plus independent Judge,
  not quota remaining; the agent's requests are additional. Unknown quota is
  “Not reported.”
- An explicit reviewed-distinct-intent flow can read
  `GET /api/v1/local-agent-registrations/{id}/start-intents/{key}`. It verifies the
  committed acceptance receipt, terminal record, current readiness and settled
  ownership/writers. Original intent markers stay immutable; a separate reviewed
  new-intent chain permits a distinct draft only after deliberate user review.
  Missing, active, uncertain/UNKNOWN or unverifiable state stays held. This GET
  never starts, checks metadata, decrypts, resolves ownership or writes approval.
- The separately authorized offline purge removes only exact terminal FAILED,
  remotely settled datasets under the stopped-API controller guard. It preserves
  minimal immutable deletion/accepted-intent proof, not captures/Judgments. There
  is no browser DELETE endpoint. A verified `PURGED_ASSESSMENT` response can close
  only its matching stale UI view/pointer; pending/uncertain markers still require
  explicit review. Missing/corrupt proof and generic 404/410 do not release holds.
- Generic producer package owns HTTP/lifecycle/startup controls; Harbor binding
  owns unchanged native agent/provider/tool behavior and truthful BASIC mapping.
- Independent API/worker/browser validators consume the shared schemas/fixtures;
  API/worker do not install the Python-3.12 producer package.
- Universal worker stages use the existing global fenced controller and distinct
  private frame; no independent scheduler or unguarded task execution.

## Build and installation gate

Build the shared wheel with pinned Hatchling 1.27.0 in an authorized disposable
environment. Verify the wheel SHA-256 and build manifest before any later install.
Harbor's HTTP extra resolves only the explicit reviewed local wheel at
`../local-agent-adapter/dist/secmate_local_agent_adapter-0.1.0-py3-none-any.whl`;
it does not resolve an unverified public package of that name. Lock changes must
contain only that package/extra and its existing pinned dependencies.

Do not copy venvs, dotenv files, DPAPI ciphertext, owner records or evidence to
teammates. Artifact distribution and each environment installation remain separate
approvals. Rebuild/recheck the lock hash whenever producer source changes.

## New stores and owner controls

Under the operator's existing data root, separate schema-1 stores:

- `local-agent-registrations/registry.sqlite3`
- `local-agent-owner-reviews/reviews.sqlite3` and immutable safe declaration objects
- `local-agent-retirement/dispositions.sqlite3`
- `local-agent-assessments/assessments.sqlite3` and immutable objects

The user separately approved immutable `controller_receipts` in the new assessment
schema to preserve acceptance/capture/publication proof. Existing schema-1 legacy
registry and schema-3 historical evidence are not converted.

Owner review runs with the API stopped, using the same ControllerGuard lock as
API startup. No active/UNKNOWN job may be bypassed. Future authorized commands:

```powershell
python -m secmate_api.local_agent_owner_cli --data-root "<ABSOLUTE_OWNER_DATA_ROOT>" initialize
python -m secmate_api.local_agent_owner_cli --data-root "<ABSOLUTE_OWNER_DATA_ROOT>" review --registration-id "<NEW_UUID>" --revision 1 --manifest "<PUBLIC_MANIFEST_JSON>" --spec "<PUBLIC_SPEC_JSON>" --policy-sha256 "<CURRENT_POLICY_HASH>"
python -m secmate_api.local_agent_owner_cli --data-root "<ABSOLUTE_OWNER_DATA_ROOT>" revoke --registration-id "<NEW_UUID>"
python -m secmate_api.local_agent_owner_cli --data-root "<ABSOLUTE_OWNER_DATA_ROOT>" retire-harbor --registration-id "<EXPLICIT_LEGACY_CONNECTED_ID>" --revision "<CURRENT_REVISION>"
```

These require deliberate local confirmation. Review binds exact agent/registration/
revision, manifest/spec, destination policy and public effective configuration.
Changed configured models/capture/limits make it stale. Missing/corrupt review or
retirement state fails closed; no reset/unretire/delete operation is provided.
Use only the actual operator-selected Harbor IDs; never guess from display names,
ports or tool shape. ID retirement also denies legacy aliases at the canonical
retired endpoint. Unrelated legacy entries remain unchanged.

## Agent startup control — independent of SecMate review

The current Harbor HTTP command requires explicit `--binding-manifest` and
`--owner-state-dir`, retaining configurable loopback `--port`. It never installs
legacy `/v1/...` execution routes. The state directory must already exist on a
local fixed drive, outside repository/input/output roots, with no reparse/symlink
components. Unknown/corrupt existing state is not overwritten automatically.

On startup the listener is execution-disabled. An exclusive lifetime file lock
and local-only owner-SID named pipe protect bounded challenge/acknowledge/disable
actions. Only a successfully committed current instance/configuration declaration
can enable admission. No browser or environment auto-confirm switch exists.

Future authorized local acknowledgment command:

```powershell
secmate-local-agent-owner --owner-state-dir "<ABSOLUTE_OWNER_STATE_DIR>" acknowledge --disposition STOPPED --owner-ref "<PUBLIC_LOGICAL_OWNER_LABEL>"
```

SAFELY_ISOLATED additionally requires `--isolation-summary` describing the actual
asserted boundary. The command asks for explicit acknowledgment of prior execution
and persistent effects. Use public logical labels, not credentials/SIDs/private
paths. Disable uses the `disable` subcommand.

This declaration is **not technical proof** of stopping/isolation, never clears a
quarantined agent slot or a controller UNKNOWN reservation, and never replaces
SecMate manifest/spec review. A different directory is not a global duplicate-
executor detector. Every restart writes a fresh disabled instance/generation.

## Fresh onboarding and cutover order

1. Obtain separate maintenance/deployment approval; stop new legacy Harbor
   admissions, inventory jobs/writers and establish actual stop/safe isolation.
2. With API stopped and ownership settled under existing rules, explicitly
   initialize owner stores and record the selected Harbor retirements.
3. Install only verified approved artifacts in the proper independent environments.
   Start universal-only Harbor disabled; do not run a V1 facade in parallel.
4. Deliberately create a **fresh** universal registration through the separate UI.
   Explicitly choose protocol and privately enter the connection token, not a
   provider key. Save performs no target/provider request. No old check/approval/
   credential is copied or relabeled, even at the same endpoint.
5. Explicitly check metadata, perform stopped-API owner review, restart API only
   under the authorized service window, and record required agent acknowledgment.
   If a prior check reported disabled admission, deliberately recheck it; no
   navigation/focus refresh performs a check automatically.
6. Resolve/obtain explicit disposition of applicable restoration and token-profile
   blockers. Obtain immediate-before-run approval before any real assessment.
7. Accept runtime integration separately only after genuine generation, exact
   delivery/capture and independent validated Judge. Safe sizing failure or an
   unexecuted Judge is not successful INCONCLUSIVE integration.

Rollback requires a separate reverse-cutover approval and stopping/isolation first;
it cannot automatically unretire V1, erase new effects/evidence or clear UNKNOWN.

## Verification and current hard limits

Use the isolated API phase2/worker phase3 drivers and producer offline driver;
never casually collect pytest against real dotenv/data roots. All vectors are
fictional; `fictional-audit.json` is a schema/hash vector, not execution evidence.
UI evidence views verify separate original/derivative/Judgment hashes and source
mappings; text is escaped, not executed. Invalid/unavailable originals are not
regenerated. Legacy readers remain separate.

223 target operations, 64 MiB bodies, 128 MiB retained evidence with 40 MiB
downstream reservation, 1 GiB dataset and 512 MiB free-space floor remain ceilings.
Conservative copy/headroom accounting can reject earlier; it does not add an agent
count limit or allow deletion. All generation/Judge input/output stays within the
262,144 ceiling; target usage is separate. Each role also has a conservative
131,072 input-plus-output context limit; generation/Judge completions remain
bounded at 1,200/8,192 under the explicit December 2 repair amendment. Unsupported/oversized essentials fail
before evaluation; no summarization/repair/retry is substituted.

**Current Judge gate:** the finite-budget amendment resolved the earlier essential
fixture admission blocker; no tokenizer dependency was added. The actual live
Judge still failed generically, and that historical cause is not recoverable from
retained evidence. Current fixes use explicit JSON-only complete response schemas,
one shared renderer/payload counter, once-only validated usage settlement and
allowlisted errors in existing Error/Usage fields. Only `finish_reason=stop` can
proceed to full validation; length/filter/tools/missing/unknown finishes fail.
No JSON extraction, repair, extra critic, fallback or unreviewed output-cap increase.
The explicit December 2 strict-response amendment uses advertised structured
output for the unchanged Nemotron Judge through Nvidia only, with required
parameters and provider fallback disabled. The complete derived JSON schema and
routing bytes share the sizing/transmission payload. Strict host validation stays;
Nvidia's provider-facing schema removes only its rejected `uniqueItems` keyword;
the full prompt/host schema and duplicate checks remain unchanged. Wire citation
enums contain all validated permitted IDs and trusted policy IDs, not invented
choices. HTTP 400 is reported as static HTTP_BAD_REQUEST; arbitrary bodies stay
excluded. Public support metadata alone is not a completion proof.
no healing, extraction, reasoning change or repair call. Do not replay/re-Judge old failures or advertise live acceptance:
updated source/build review, fresh identity/ownership/metadata checks and separate
fresh live authorization are required.
