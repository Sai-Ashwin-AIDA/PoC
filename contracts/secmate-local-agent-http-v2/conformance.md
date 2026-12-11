# B1 wire conformance

Verify producer strict DTOs, deterministic exports and independent API/worker
consumption. Negative tests cover unknown/missing fields, booleans as counts,
unknown enums, unsafe numbers/Unicode/nonfinite JSON, duplicate keys, hash
mismatch, false history/branch/closure claims and byte bounds.

Pure contextual tests cover stale/out-of-order indices/revisions, cross-owner/
agent/instance/session requests, active-owner conflicts, channel/media mismatch
and irreversible branch effect rejection. They do not open native sessions.

Schema validation does not establish that a binding retains history, forks
state, isolates resources, enforces usage or closes resources. Durable receipts,
ordering/cancellation races, native checkpoint semantics and crash/restart
uncertainty remain B2 acceptance gates. Fixtures are not live security acceptance.

Use source producer tests under `tests/offline_driver.py` and an existing
Python-3.12 environment with declared dependencies. No incidental dependency
installation/upgrade. Exporters' `--check` compares exact working-tree artifacts
without writing; deterministic byte comparisons do not attest installed payloads.
