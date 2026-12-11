# Universal local-agent HTTP v1

Authority: `Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md`.
Schemas are exported from the producer's strict DTOs by
`local-agent-adapter/export_contracts.py`; semantic invariants require conformance
tests, not JSON Schema alone.

Implementation is in progress. The export includes Judge/projection structures,
but full semantic graph/projection conformance is not yet demonstrated. The eight
fictional declaration pairs are execution-disabled interoperability vectors, not
eight deployed bindings. Do not use schema presence as conformance certification.

Routes: GET `/local-agent/v1/metadata`, POST `/local-agent/v1/runs`,
GET `/local-agent/v1/runs/{run_id}`, POST
`/local-agent/v1/runs/{run_id}/cancel`. No legacy fallback/discovery.

All IDs are canonical hyphenated UUIDs; exact text hashing is UTF-8 without
normalization; artifact hashing uses sorted compact ASCII-escaped JSON.
