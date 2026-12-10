# Connected-agent slices: cold-start builder handover standard

Every slice may be performed by a new builder with no chat memory. The previous
builder must leave the next builder an independently usable record of actual
state, evidence, boundaries and safe next actions. This standard defines that
record; it does not authorize a slice or override its specific hard gate.

## 1. Scope, phase identity and authority

For the third-agent Phase 1, the canonical results and continuous change log is
`Documents/phase1_result.md`. Create it before implementation; preserve existing
history and append a timestamped entry after every coherent edit batch, including
all affected files, reasons, checks, later repairs/reverts and actual outcomes.
Do not maintain a second competing Phase 1 results file. Later builders changing
Phase 1 artifacts must append there in addition to their own slice's record.
The Phase 1 manifest's `results_path` and the Phase 2 launch prompt must reference
this exact path. Never log private configuration or credentials. A log append
does not require recursively logging itself.

- Identify the project, completed slice and proposed next slice explicitly.
  Do not confuse third-agent phases with historical Document phases or HTTP
  protocol versions.
- Record the current human assignment and the files defining its scope. Clearly
  distinguish its instructions from historical observations, examples and plans.
- State which choices are implemented, which remain proposals, and which human
  approvals actually exist. Do not manufacture a policy review, exception or
  live-call authorization in a handoff document.
- Read the next slice's scope when assigned. A handoff can make work eligible;
  it does not itself authorize that next slice to run.
- New builders must not re-ask routine choices already settled in the assigned
  brief, redo completed work merely because chat history is absent, or silently
  treat an unresolved choice as approved.

## 2. Required handoff document layout

Use these headings in each actual next-slice handoff. Replace every placeholder
with actual facts; label planned/nonexistent files explicitly.

### A. Start here: gate and immediate next action

Include:

```text
Project:
Completed slice:
Next slice (not yet implemented):
As-of timestamp and timezone:
Gate decision:
Evidence supporting that decision:
Outstanding mandatory conditions:
Eligible for next-slice implementation: yes/no
Required new human authorization, if any:
First safe command/read for the incoming builder:
```

A block must appear at the top, not be buried under successful checks. Use the
slice's defined gate values. PASS_WITH_EXCEPTIONS_REQUESTED is not PASS and does
not authorize progression. Human exception disposition must be evidenced by an
actual instruction/approval, not merely asserted by the outgoing builder.

### B. Minimal complete project context

Explain the management objective, current agents, distinction between real
registrations and automated fixtures, and the role of the completed slice.
Describe what is already implemented versus still planned. Include the common
v2 contract/runtime/gateway constraints, deferred Attack Critic, and later
independent Judge requirement where applicable.

List essential reading in order with exact repository-relative or absolute
paths. Everything needed must exist in the repository/evidence bundle or be
identified as an external prerequisite. Never rely on an inaccessible chat,
unnamed terminal, attachment, unstated convention or “the earlier builder.”

### C. Verified checkout and protected work

Record root, branch, HEAD, worktree, interpreter paths/versions and the exact
baseline/status commands. Include:

- Starting changes that were already present.
- Files intentionally changed by this slice and why.
- Protected files/data/settings and how preservation was verified.
- Current staged/unstaged status and whether any commit exists. Follow the human
  instruction to leave changes uncommitted when applicable.
- Work done concurrently and any source changes after the final full test run.

HEAD alone is insufficient for an uncommitted/untracked package. Supply hashes
of the actual implementation and its lock/spec files, not just a commit ID.
Exclude private `.env`, keys/tokens and their hashes. Do not copy or hash secrets
into a purported reproducibility manifest.

### D. Actual implementation map and callable interfaces

Provide a compact path/role table and the real implemented interfaces:

- Entry points, constructors, factory signatures and arguments.
- Settings resolution and precedence, secret handling and snapshot ownership.
- Typed input/result/error shapes and representative safe examples.
- Actual tool IDs, schemas, bounds and effect/resource semantics.
- How standard callbacks are forwarded and which events are genuinely observed.
- Provider construction/closure, synchronous/async behavior, timeouts and
  cancellation/cleanup ownership. Identify unsupported semantics explicitly.
- File roots, exclusive-create rules, exact digest representations and partial
  effect behavior.
- Compatibility entry points and their differences. Do not describe a legacy
  three-tool/v1 helper as the new five-tool/v2 target.

Concrete signatures must come from the implementation. Do not hand the next
builder the original proposal as if all proposed functions were implemented.

### E. Verification and raw evidence

Include a table with:

```text
Check ID | evidence class | exact cwd | exact argv | exit | counts |
duration | log/JUnit/artifact path | remaining limitation
```

Evidence classes must distinguish unit, mocked-model, real SDK/mocked HTTP,
native filesystem/loopback, retained runtime records and newly authorized live
provider calls. A natural-language answer is not proof of actual tool use.

Preserve failed, interrupted and superseded attempts with their dispositions.
Record actual skipped tests and why. Link the full final component gate and its
source snapshot. Explain any later edits and affected rechecks. Do not label an
isolated pass as a complete green regression run.

State reproducible fixture inputs and expected facts. Keep real user prompts,
credentials, request Authorization headers and private raw provider errors out
of the handoff. Use bounded allowlisted error categories/identifiers rather than
copying arbitrary upstream exception text.

### F. Live-call and execution ownership ledger

Record, without secrets:

- The exact authorized pack/scope and where authorization came from.
- Whether it was attempted, case-by-case outcomes, actual request counts and
  bounds consumed/remaining. Unknown usage must remain unknown.
- Any ambiguous delivery, active owned work, unsettled cleanup or explicit
  resolution requirement. Give verified process/job identities only where needed.
- What the incoming builder may verify from saved evidence without another call.
- What would require a fresh human allowance or new explicit submission.

A new builder/chat does not reset a consumed allowance, turn an uncertain call
into a definitive rejection, or authorize replay of a run. Do not restart agents
or controllers to clear unresolved ownership. Do not stop other existing user
processes to demonstrate independence.

### G. Exact next-slice implementation boundary

List permitted paths/actions and prohibited changes for the next slice. State
its prerequisites and expected acceptance outputs. Keep target-specific adapter
configuration/binding separate from generic SecMate platform work.

For the third agent's Phase 2, the scope is its thin shared-v2 adapter binding
and conformance tests. No Service-specific SecMate gateway/validator branch,
common protocol extension, UI onboarding, assessment submission or offboarding
is implied. If an incompatibility is demonstrated, document its exact fields and
test before requesting a protected-scope change.

If the implementation drifts from a handoff assumption, the next builder records
the discrepancy and verifies the relevant earlier gate before dependent work.

### H. Ready-to-run and resume commands

Give exact working directories and commands for installation, offline tests,
CLI/help, manifest inspection and the first next-slice check. State expected
outputs and known prerequisites, without embedding secret values.

List existing result/evidence paths, expected owned output locations and which
files must not be overwritten. Do not leave an unexplained placeholder in a
command claimed to have been run successfully.

### I. Copy-paste next-builder prompt and stopping rule

Create a separate start-prompt file for the next fresh builder. It must contain:

1. Repository/OS context and a statement that no prior chat is required.
2. The exact assigned slice only, full reading order and current handoff paths.
3. Verification of the predecessor's actual PASS gate/evidence/source snapshot.
4. The next slice's allowed work, exclusions and unchanged contract/gateway rule.
5. Its test/handoff deliverables and mandatory stopping point.
6. An instruction to block next-slice implementation when the predecessor gate
   is not PASS. Identify the exact predecessor work to resume; perform that work
   only when the new assignment authorizes it, rather than silently expanding
   into another slice or bypassing its tests.

Writing that prompt is documentation. It does not grant fresh live-call budget,
approve a new profile, or assign the outgoing builder the next slice.

## 3. Machine-readable implementation manifest

Each completed/blocked slice must also produce a small JSON manifest. For Phase
1 use `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`.

Include these facts in a valid JSON object; the names may be extended for the
slice, but not replaced with prose-only summaries:

```text
schema_version
project
completed_slice
as_of_utc
repository_root
branch
head
gate_decision
next_slice_eligible
results_path
next_handoff_path
next_start_prompt_path
implementation_files: [{path, sha256, role}]
spec_and_lock_files: [{path, sha256}]
toolchain: {python_executable, python_version, dependency_report_path}
checks: [{id, evidence_class, cwd, argv, exit, counts, seconds, log_path, junit_path}]
live_pack: {authorization_reference, attempted, cases, calls_used, calls_cap, remaining_allowance}
protected_file_review_path
owned_work_still_active
blockers
next_safe_actions
```

Use actual paths/hashes/counts. Use null/explicit unavailable status where a value
cannot be established; do not invent an exit or duration. Keep potentially large
or sensitive test output in linked safe evidence, not inline in the manifest.
Store only safe toolchain/dependency information. No private config values,
credential ciphertext, bearer strings or secret hashes belong in this file.

The incoming builder verifies the manifest against the filesystem and evidence.
A self-declared PASS field alone is not proof. Unexpected implementation-source
drift requires a documented review and affected/full gate rechecks before the
next slice begins. Pure documentation changes should be identified separately
so they do not trigger unnecessary expensive test repetition.

## 4. Handover acceptance checklist

Before ending any slice:

- Required implementation and tests are complete, or the exact block is stated.
- The slice-specific hard gate is filled with actual evidence.
- Results, raw logs/JUnit, source manifest, handoff and next prompt exist.
- All referenced paths are checked; proposed outputs are not represented as
  existing evidence.
- Private settings/history and existing unrelated work are preserved.
- Active work, uncertain effects and consumed live allowances are explicit.
- The next builder has exact scope, instructions and a safe first action.
- No next-slice implementation was started prematurely.

The outgoing builder's final reply links the results and handoff, gives the gate
decision and exact remaining blockers, and states that the work remains
uncommitted when requested. A complete blocked handoff is preferable to a
misleading success claim or an undocumented partial implementation.
