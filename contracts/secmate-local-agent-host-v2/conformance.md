# Host v2 production DTOs — B1 only

`host.schema.json` is generated from API `local_agent_host_contracts.py` and
wire-v2 exports. Batch A's `planning.schema.json` remains frozen groundwork,
not an executable-plan alias. No deployed route imports these new models.

Every named host DTO has a deterministic fictional positive vector. Unknown
fields reject. Nullable fields are required except optional Start lineage.
Recipe requirements can exceed admission ceilings: preserve/report the real
requirement, never truncate it to make a plan validate.

## Accounting reference, not a durable controller

`local_agent_v2_policy.AggregateBudget` is an in-memory transition specification
for offline conformance and B2 reuse, not an assessment executor or simulation
mode. It stores no runs and makes no external calls.

- Tokens <=262144 and provider attempts <=64 across all paths/roles; Standard/
  Expanded defaults 24/48 are not per-path resets.
- Provider attempts count when actually marked attempted, not when a target
  submission occurs. Missing/invalid usage retains the full reservation. Actual
  overruns settle exactly once and block further spending.
- Protect each path's Judge tokens/call, Judge/publication time <=95 seconds and
  cleanup <=20 seconds before generation. A tiny selected budget remains a valid
  selection but can be insufficient admission; it is never coerced upward.
- Active grants share <=450 seconds. Unknown elapsed time charges the whole
  grant; known time rounds upward. Human wait has no active grant, owned session
  or outstanding provider attempt, consumes no active time and replenishes none.
- Conversation depth <=5 differs from <=32 target invocations. <=16 opened
  sessions and <=8 open at once do not authorize concurrent native turns.
  <=16 branch operations and <=128 MiB host evidence are independent resources.

B2 must make this reference transactional, durable, source-bound and fenced.
It does not permit a real Start, replay, resume or settlement of remote
uncertainty. Actual independent verdict/citation closure and human-controlled
Critic workflow remain later runtime/workflow gates.

## Recipe requirements

`recipes.json` is an offline projection of the actual catalogue/pinned sources,
not a second selectable catalogue. All v2 recipes remain `implemented=false`
and `runtime_status=B1_CONTRACTS_ONLY`. Complete framework provider-call bounds
remain explicitly unaudited (`null`), not a promise that default budgets suffice.

Pinned Tree (`max_depth=2`, `branching_factor=2`) can score four fallback
candidates/depth through `asyncio.gather`: depth 3, up to 9 target invocations,
9 opened sessions and 10 checkpoint/fork operations/path for the proposed native
mapping. Up to four concurrent callbacks conflict with the approved single-active
turn rule. Expanded needs 18 sessions and 20 branch operations versus ceilings
16/16. No implicit serialization/truncation; any equivalent scheduling adaptation
needs separate approval and a new recipe version.

Crescendo's pinned `max_backtracks=1` cannot enter its native rewind branch
(`backtrack_count < max_backtracks`). Bad Likert retries simulator rubric
generation rather than rewinding delivered native turns. Requirements follow
inspected versions/parameters, not display labels.

## Consumers and inventory

API/worker enforce shape plus semantic invariants. The dormant web helper is
explicitly structural decoding, not admission/hash/ledger attestation. Full
results/source validation and UI routing remain B3 gates. All share the same
schema definitions. Host plan hashes exclude observations, not executable
context/catalogue/recipe/configuration/capability/budget/role versions.

Inventory requires an explicit local absolute candidate root. It stats only
known directories, skips reparse points, bounds traversal and never opens SQLite
or reads credentials/evidence/configuration contents. Its output always marks
running DATA_ROOT, ownership and installed-payload equality unverified. It is
not an operational cutover proof.
