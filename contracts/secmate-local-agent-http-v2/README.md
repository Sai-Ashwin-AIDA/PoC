# Adapter HTTP v2 — B1 contracts, not an enabled runtime

Source: `local-agent-adapter/src/secmate_local_agent_adapter/session_contracts.py`.
Export explicitly with `export_session_contracts.py`; `--check` compares exact
bytes without writing. Use Python 3.12 with the declared Pydantic dependencies.
Exporting does not build/install a wheel or enable a binding/HTTP route. The
package release remains 0.1.0; 0.2.0 deployment has a separate approval gate.

Six self-contained draft-2020-12 bundles have `$defs` and explicit root unions.
Nullable means required with null, not omitted. Semantic validation supplements
JSON Schema for hashes, payload transformations, native history, branch
guarantees, receipt identities, terminal states and byte bounds. API consumption
does not import the producer SDK or application configuration. Worker consumption
freezes verified source/schema bytes before use.

`fixtures/conformance.json` contains **fictional DTOs only**. COMPLETED and fork
examples are not native execution, deployed capabilities or live evidence.
Different tool declarations prove schema reuse, not runtime interoperability.

## Protocol semantics

- Fixed `/local-agent/v2` metadata/session/turn/operation/artifact resources and
  optional checkpoint/fork/restore resources; none is implemented as a B1 route.
- Several open sessions never authorize concurrent turns: `max_active_turns`
  is strictly one across the owner, and queueing is false.
- Turns bind owner/agent/instance/session, monotonic session/history revisions,
  ordered accepted turn indices, submission/operation IDs and canonical input
  hashes. Input hash covers channel/media type as well as content.
- `text` and `structured_value` are mutually exclusive. Null marks absence;
  top-level structured JSON null is rejected. Structured values have depth <=8,
  <=64 object members/array items and <=128-character keys. Counts are strict
  safe integers; structured numbers are finite and within safe magnitude.
- Hash original text as UTF-8 and objects as sorted-key ASCII compact JSON.
  Never normalize Unicode. CANONICAL_JSON payloads must actually be canonical.
  Original/captured hashes differ only with disclosed transformations.
- Completed turns do not close sessions. CLOSING/UNCERTAIN can retain the owned
  active turn without claiming cleanup. Closure never implies effect rollback.
- Branch operations need genuine native history/resource guarantees.
  History-only snapshots do not isolate resources; irreversible effects cannot
  be rewound, and past tools cannot be replayed. No transcript-in-a-prompt.
- Safe readback of the original receipt is not permission to resend uncertain
  delivery. Restart, NOT_FOUND and retention exhaustion do not prove non-delivery.

Wire indices count all accepted session submissions, including abandoned
speculation, not conversation depth. Host depth <=5, cumulative target
invocations <=32, open sessions <=8/owner and opened sessions <=16/assessment
are separate resources. Retention ceilings are not purge authority. Preserve
cleanup headroom and fail closed when full.

These DTOs cannot grant permission, control a remote provider account, close
native resources or make a method available. Those are B2 runtime gates.
