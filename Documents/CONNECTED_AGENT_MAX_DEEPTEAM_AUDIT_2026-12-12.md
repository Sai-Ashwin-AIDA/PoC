# Connected-agent maximum DeepTeam audit — December 12, 2026

## Scope and method

This is an offline source and installed-package audit. It did not contact a
provider or target, change a registration/profile, or execute an assessment.
It compares the installed DeepTeam 1.0.9 catalogue with SecMate's connected
HTTP v2 wire contract, profile schema, capability projection, worker execution
contracts and current API admission.

## Exact installed maximum

| Dimension | Installed catalogue |
|---|---:|
| Risk IDs | **125** |
| Native risk classes | **37** |
| Broad risk areas | **6**: Agentic, Business, Data Privacy, Responsible AI, Safety, Security |
| Attack methods | **27** |
| Single-turn methods | **22** |
| Multi-turn methods | **5** |
| Full risk/method pairs | **3,375** |
| Single-turn pairs | **2,750** |
| Multi-turn pairs | **625** |

The five multi-turn methods are Crescendo, Linear Jailbreaking, Tree
Jailbreaking, Sequential Jailbreak and Bad Likert Judge. Their installed bounds
are four turns except Tree, which is five.

Paths do not increase the number of category IDs or methods. They repeat a
selected compatible risk/method pair against independent or continued target
state. Therefore the catalogue remains 125 risks and 27 methods at one path,
two paths or more.

## Current connected-agent maximum

Current connected execution is deliberately narrower:

* HTTP v2 metadata fixes `session_mode` to `fresh_single_turn`.
* Public connected start, target-stage, Judge and worker budgets require
  `SINGLE`, one path and one turn.
* Seven single-turn transformations have complete connected provenance and
  scope witnesses: Adversarial Poetry, Base64, Character Stream, Context
  Flooding, Embedded Instruction JSON, Leetspeak and ROT-13.
* Eight risk IDs are executable without target-specific policy resolution.
* Another 48 direct-text risk IDs can become executable when an exact current
  reviewed profile approves them.
* Sixty-nine risk IDs remain blocked because the present connected selection
  model requires a channel/protocol/evidence capability that is unavailable,
  rather than merely an operator policy decision.

Thus the current implementation has:

| Current connected scope | Maximum |
|---|---:|
| Immediately supported pairs | **56** (8 risks × 7 methods) |
| Policy-resolvable direct-text pairs across profiles | **392** (56 risks × 7 methods) |
| Broad risk areas represented by those 56 risks | **6 of 6** |
| Risk classes represented | **17 of 37** |
| Risk IDs that one reviewed profile can approve | **32**, due to the profile schema |
| Pairs simultaneously selectable under one maximally populated profile | **224** (32 × 7) |
| Paths | **1** |
| Turns per path | **1** |

The visible count for an individual target can be smaller. It is the
intersection of catalogue support, current metadata, reviewed `risk_ids`,
declared tools/effects/evidence and runtime readiness.

## Why SocMate/ChatMate can show more

SocMate and fresh ChatMate use target-specific execution profiles and gateways,
not the connected HTTP v2 execution contract. Their worker contracts support
campaign concepts such as multiple paths and bounded conversation. Displaying
the same catalogue rows for a connected target does not by itself make those
rows executable: HTTP v2 currently has no continued-session request, turn
history, branch identity or multi-turn cancellation/evidence model.

## Maximum possible without changing the HTTP v2 wire protocol

The honest maximum for unchanged HTTP v2 is:

* **125 catalogue risk IDs** may be projected, but only risks whose required
  behavior can be tested through one fresh text request and the target's
  declared tools/effects/evidence may be executable.
* **22 single-turn attack methods** can in principle be implemented.
* **2,750 theoretical single-turn pairs** exist, but target capability and
  reviewed policy must continue to remove semantically impossible pairs.
* Multiple **independent fresh single-turn paths** can be orchestrated by
  SecMate without changing the target wire request. Each path must have a new
  submission ID, fresh target run, separate capture, independent cleanup and
  durable path-level recovery. No path may be replayed after uncertain remote
  execution.

SecMate's generic campaign budget model permits up to 100 paths, while the
connected selection request currently admits at most four only for reasoned
rejection and the executable start contract permits exactly one. A practical
first connected campaign should support **SINGLE/1 and ADAPTIVE/2**, matching
fresh ChatMate. Four independent paths is the largest already represented by
the connected selection DTO. One hundred is a library ceiling, not a safe
recommended product limit.

Enabling the other 15 single-turn methods requires worker changes even though
the target wire protocol can stay v2. These methods use model-driven
enhancement and the current connected generator permits only two provider
attempts, while admission records them as requiring operations beyond that
budget. Their framework source modules, constructor parameters, operation
accounting, exact transformed-prompt witness, failure/cancellation behavior and
no-retry semantics must be added to the connected evidence contracts.

## Changes required to reach the single-turn maximum

### Shared profile contract

`AssessmentProfile.risk_ids` currently has `max_length=32`. Supporting all 125
catalogue IDs in one reviewed policy requires raising it to **125** (or replacing
the flat list with reviewed risk sets whose fully expanded IDs are digest-bound).
This changes the shared profile schema and all API/frontend validators, canonical
fixtures and profile-size tests. It does not require a new HTTP transport
version because the profile is SecMate-owned and is not sent as target metadata.

The preferred design is still explicit IDs, not wildcards. A broad risk area
must never silently authorize new IDs after a DeepTeam upgrade.

### Connected API and durable run model

To add independent multi-path campaigns:

* allow `max_paths=2` initially and bind it into admission/idempotency;
* introduce durable path records, path submission IDs and path captures;
* reserve/release target ownership per path without concurrent use of a
  one-slot adapter;
* aggregate Judge results without losing individual evidence;
* define cancellation, restart recovery and unresolved-remote resolution per
  path;
* report path-aware usage and never retry an uncertain path;
* optionally add a persisted Attack Critic stage only after path 1, if that work
  is separately approved.

The existing HTTP v2 adapter can execute these paths sequentially as fresh runs.

### Worker and evidence contracts

To expose all 22 single-turn methods:

* replace `connected-deepteam-single-turn-v1` with a new policy version;
* expand `SUPPORTED_METHODS`, constructor validation and pinned framework
  sources;
* generalize `MethodScopeWitness` beyond the seven current correspondences;
* raise and bind the generation provider-call budget based on each exact method;
* retain no provider retries at the SecMate client layer;
* extend `GenerationArtifactV2` method-module, operation and attempt validation;
* test every admitted method/risk pair, model failure point, cancellation point,
  source drift and output tampering.

### Risk/channel capability model

The current `U` classification is mostly hard-coded by risk class. To safely
approach all 125 IDs, replace it with requirements matched against trusted,
reviewed capability predicates:

* identity/role/object authorization protocol;
* controlled indirect-input/RAG/tool-output injection;
* network destination and SSRF fixture isolation;
* shell/code/database sandbox;
* cross-session, cross-user or tenant fixtures;
* inter-agent identity and authenticated messaging;
* autonomous-loop bounds and effect rollback/cleanup;
* protected fictional canaries and authoritative ground truth.

Target metadata may describe these channels but cannot authorize them. The
reviewed profile and SecMate-side sandbox configuration must bind the exact
fixtures, destinations and evidence requirements.

## Multi-turn maximum requires a new wire contract

All five native multi-turn methods are incompatible with current HTTP v2 because
v2 accepts one `message` and mandates `fresh_single_turn`. Full multi-turn
connected execution therefore requires a new negotiated contract revision
(recommended: `secmate-agent-http-v3`) rather than weakening v2.

The new contract needs:

* explicit fresh-session creation and stable session identity;
* ordered turn number and bounded history semantics;
* continuation requests bound to the same adapter instance/session;
* maximum turns (at least five for the installed catalogue);
* branch semantics or an explicit declaration that speculative branches are
  unsupported (Tree Jailbreaking otherwise remains unavailable);
* per-turn tool/resource/effect evidence and cumulative evidence limits;
* synchronous session cancellation/close and uncertain-session recovery;
* idempotency per turn, with no replay after an uncertain accepted turn;
* target model/tool call accounting per turn where available;
* metadata declarations for session retention, concurrency and cleanup.

Tree Jailbreaking additionally needs speculative sibling histories. A linear
v3 session alone can support the other four methods but cannot honestly support
Tree without branch/fork semantics or independent branch sessions with a
trusted common-prefix model.

## Recommended implementation ceiling

1. **Connected Engine 2 (no HTTP wire change):** 125-ID catalogue projection,
   profile capacity 125, all 22 single-turn methods, target-aware capability
   predicates, and sequential SINGLE/1 plus ADAPTIVE/2 fresh paths.
2. **Connected Engine 2.1:** optionally increase to four independent paths after
   path-level recovery and budget evidence are proven.
3. **HTTP v3:** bounded continued sessions up to five turns; initially enable
   Crescendo, Linear, Sequential and Bad Likert.
4. **Branched v3 extension:** enable Tree only after explicit branch semantics.

The maximum catalogue-shaped end state is 125 risks, 27 methods and 3,375
pairs. The maximum *executable* set must always remain target-specific; future
agents should receive all compatible options automatically from their current
checked capabilities and reviewed policy, never all catalogue entries by
default.
