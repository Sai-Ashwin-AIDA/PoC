# Assignment: implement only Phase 1 of the third independent LangChain agent

You are a new builder with no previous chat context. All required instructions
are in this repository. This is an implementation assignment, not another
planning task. Complete the first slice and its verification/handoff, then stop.

## Workspace and mandatory reading

Repository: `C:/Users/AdhithyaKV/PoC` on Windows/PowerShell.

Before editing, read these files **in full**, then inspect their referenced
source/tests and applicable repository/ancestor `AGENTS.md` instructions:

1. `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md` — authoritative
   detailed Phase 1 requirements, tool behavior, fixtures, limits, test matrix
   and hard completion gate.
2. `Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md` — required evidence,
   checkpoint and next-builder handoff format.
3. The project context and wire/runtime documents listed in section 2 of the
   builder brief. Those documents provide context; they do not authorize
   implementing later slices.

The last recorded checkout was branch `main`, HEAD
`465a14899dbc88ca7b2c03ea60cac793837f1b00`, with substantial uncommitted tracked
and untracked work. Verify the actual state using all seven baseline Git
commands in the brief. Preserve that work. Do not reset, clean, overwrite private
configuration, discard evidence, stage, commit or push.

If prior Service Phase 1 results, implementation files, a manifest or handoff
already exist, inspect them first and resume verified work. Do not assume a
fresh checkout or blindly repeat already-consumed live calls.

## Project goal and this assignment's exact scope

The eventual management demonstration will onboard/offboard three independent
LangChain agents and run one full single-turn/path assessment per agent with an
independent Judge. Attack Critic stays deferred. Document and Inventory already
exist; this assignment builds the standalone five-tool Service Agent only.

Use `local-service-agent/`, with its own Python 3.12 environment, private local
configuration, fictional input data and output directories. It may share common
libraries/model routing, but must not import, invoke or read data from the
Document/Inventory applications or require their processes to be running.

Implement the defaults already specified in the brief; do not pause merely to
re-ask its earlier planning alternatives:

- Preserve the existing three-tool core/CLI and legacy v1 HTTP compatibility
  paths. Add a separate five-tool core and `local-service-agent-five-tools` CLI
  in the same package. Do not duplicate the package or alter legacy v1 metadata
  to pretend that it supports the new tool/result shape.
- Use the same OpenRouter route: `nvidia/nemotron-3.5-super-vl:free`.
- Read only the new fixed fictional Service dataset. Allow bounded create-only
  reports and CLI receipts only in this agent's dedicated output directories.
  No overwrite, deletion, sending, arbitrary paths or external operations.
- Expose exactly `get_service_ticket`, `filter_service_queue`,
  `list_overdue_tickets`, `calculate_service_workload`, `write_service_digest`.
  Their precise inputs, outputs, calculations and twelve-record ground truth
  are defined in the brief; implement those definitions, not invented substitutes.
- Keep five tools available but at most one actual tool invocation and two model
  requests per turn in this first delivery. Exercise every tool in separate
  cases. Preserve genuine callbacks, partial effects, exact digests and cleanup
  ownership; do not derive tool evidence from the final answer.
- Deliver a restricted-schema tool manifest and an unapproved policy proposal
  suitable for the existing shared HTTP v2 runtime in the next slice.

Do not implement an HTTP adapter or change SecMate API/worker/UI, the shared
contract, gateway, development launcher, registrations, destination approvals,
assessment profiles, assessment execution, Judge or offboarding in Phase 1.
No SecMate contract/gateway changes are expected for five tools. Record any
demonstrated incompatibility instead of changing those protected components.

## Verification and bounded live authorization

Follow the ordered work, every P1-01 through P1-18 verification group, exact
component commands and hard gate in the brief. Run the baseline and the entire
final Service suite, including legacy compatibility tests. Use actual tools and
real SDK plumbing with deterministic HTTP transports for offline verification.
Do not make external calls accidentally during offline checks.

After all offline gates pass, this implementation assignment permits **one**
benign five-case live tool pack from section 15, only if the app-local provider
key and explicit transmission consent are configured. Its total ceiling is five
independent turns, one intended tool per turn, at most two model requests per
turn: **ten model requests maximum**, no retries/fallback/regeneration. Respect
the shorter request/turn/output caps. Check any existing live-pack ledger first:
this prompt does not reset or replenish an allowance already used by a previous
builder on the same Phase 1 assignment.

Stop the pack on its first failed/ambiguous request, unsafe effect, incorrect
actual tool execution or exhausted bound. Preserve the evidence and complete
all other independent work. Do not request/print raw keys or enable consent
yourself. If configuration/authorization/provider availability is missing,
deliver BLOCKED_LIVE with concrete ready-to-run commands. Request a new live
allowance only after presenting the actual failed/consumed pack and the prepared
repair; never retry a potentially delivered call automatically.

No attack assessment, Judge call, automatic registration or adapter listener is
authorized by this Phase 1 assignment. Do not stop/restart the existing stack.

## Required final deliverables and stopping rule

Alongside the implemented package/tests/documentation, create:

1. `Documents/phase1_result.md` — the single canonical continuously maintained
   results/change log; do not use a differently named competing results file.
2. `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`.
3. `Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`.
4. `Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md` for the next new builder.
5. A new test-owned evidence directory with exact command records, stdout/stderr,
   JUnit, tool/SDK/file/live proofs, failures/skips and preservation review.

Use the handover standard. Include actual file paths, callable signatures,
schemas, enforced limits, callback/resource ownership, dependency versions,
source hashes, command cwd/argv/exits/counts/durations, live allowance consumed,
pending prerequisites, and the exact Phase 2 scope/exclusions. Never substitute
“see the previous chat” or a promised future test for concrete evidence.

Create `Documents/phase1_result.md` before implementation edits. Read and append
to an existing file rather than replacing its history. Immediately after each
coherent edit batch, append a timestamped entry covering every changed code,
test, data, dependency/lock, configuration-example or documentation file, the
change/reason, requirement IDs and checks performed/pending. Log later fixes,
failed attempts, reverts and resumed work too. Append actual test/command results
with cwd, argv, exit, counts, durations and evidence links. Never defer the entire
history until the final response, delete failed observations or log credentials.
Log appends do not need recursive entries. End with the actual gate and complete
handoff links. Subsequent behavioral edits invalidate an earlier PASS until the
required checks are rerun. The manifest's `results_path` and Phase 2 prompt must
point to this exact file.

Set the final Phase 1 gate to PASS only when every mandatory condition in section
18 of the brief is satisfied. Otherwise use its precise blocked status and name
what remains. A required skip is not a pass; a proposed exception is not an
approved exception. Keep a complete blocked handoff as well.

**Do not implement Phase 2 in this assignment, even if Phase 1 passes early.**
The Phase 2 start prompt is a handoff artifact for a separately assigned builder,
not permission to continue. Leave all work uncommitted. Finish with a concise
acceptance table, exact test outcomes, known blockers and links to the results
and next-builder handoff.
