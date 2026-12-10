# Connected targets — Phase 2

This is save-first, metadata-only onboarding of independently operated agents.
It does not implement a worker gateway or enable assessments. The adapter wire
contract is `secmate-agent-http-v1`, independent of target OS or hosting location.

## Operator setup

Keep SecMate API loopback-only under the intended interactive **Windows account**.
Use an operator-controlled local `SECMATE_API_DATA_ROOT` with appropriate access
permissions. No ACL or service-identity changes are automatic. Preserve existing
API `.env`, provider settings, databases and evidence; do not copy the example
over an existing configuration.

The new registry is `<DATA_ROOT>/connected-targets/registry.sqlite3`, schema 1,
separate from run/job storage. It is created only on the first explicit save.
Missing/corrupt/unsupported existing storage fails closed; do not delete it to
make onboarding work. Recovery requires operator review. Capacity is 32 records;
there is no deletion/export/migration/eviction operation in this phase.

Privately add or deliberately update this **nonsecret** API setting:

```dotenv
SECMATE_TARGET_ALLOWED_DESTINATIONS=["http://127.0.0.1:7310"]
```

Blank/`[]` denies all. Malformed configuration also denies all. No actual private
configuration was changed by the implementation. Approval is read at controlled
API startup, not hot-reloaded. Do not restart an active job. The sample above is
the initial development destination, not an architectural localhost restriction.

For an independently deployed HTTPS adapter, first explicitly approve its exact
deployment/base URL and then add that exact canonical URL to the server setting.
No remote destination/deployment has been selected or tested live. Browser input
cannot grant approval. An unapproved HTTPS URL can be saved, but checking it fails
before DNS, recovery or traffic.

HTTPS uses certificate/hostname verification, ordinary ASCII DNS or IPv4, and
case-sensitive proxy paths (e.g. `/proxy/agent`). Private/reserved DNS results are
rejected, including mixed public/private results. Private-network HTTPS literals
also require a separately approved policy change; no private-range override is
implemented. HTTP requires an exact approved loopback **IPv4 literal**.
IPv6 literals, non-ASCII hosts, percent-escaped paths and custom trust-store
configuration are initial unsupported cases. Userinfo, query, fragments,
traversal, backslashes and ambiguous routing are rejected. Do not enter
`/v1/metadata` as the base URL: it is appended, not discovered or stripped.

## Start and verify deliberately

Start the **unchanged** document adapter separately using its existing app-local
instructions. The read-only inventory and service-request adapters use the same
registration flow on ports 7311 and 7312. Do not replace an existing listener or
provide a token in argv. From `apps/web`, use the existing command:

```powershell
npm run dev
```

This retains API `127.0.0.1:8000` and the existing Vite origins. No LAN bind/CORS
expansion is needed. The preview login is not backend authentication; mutations
reuse exact trusted-Origin validation and `X-SecMate-Local-Run: confirmed`.

1. Open Targets and verify both existing synthetic cards/details.
2. Choose **Onboard target**. Enter name, configurable adapter base URL,
   **connection token, not provider key**, and optional description.
3. Save: token input clears, safe saved detail opens, status **Not checked**.
   Saving performs no DNS, target operation or model request.
4. Explicitly **Check connection**. This performs one authenticated metadata GET.
   Confirm the exact contract and three capabilities. Configured readiness is
   separate from connectivity; live usability stays unverified and assessments
   remain unavailable. Metadata is self-reported, not attestation.
5. Refresh/navigate back: no automatic check. After a safe same-account API
   restart, explicit recheck recovers the stored credential.
6. Use **Change connection** deliberately. Blank token retains it only for the
   same canonical destination. Any destination change requires token re-entry.
   Every saved change increments revision and invalidates the old check.
   Unavailable credentials require deliberate replacement.

Never publish credential-bearing request dumps/HARs. Entry necessarily exists
transiently in browser/API memory and the create/change POST; it is not returned
or put in browser storage, URLs, history state, exports or process arguments.

## Security and portability limits

Credentials are BLOBs protected by current-user Windows DPAPI, UI forbidden,
without machine scope, custom entropy/key files or plaintext fallback.
Reads need no decryption; writes/checks on non-Windows fail safely when protection
or recovery is needed. Same-account recovery is tested with temporary fake tokens;
another account/machine is not a portable backup. DPAPI does not protect against
malicious processes running as that user. Treat DB/WAL/SHM/encrypted backups as
sensitive. Do not claim guaranteed Python-memory zeroization.

Networking uses HTTPX's public transport interface and HTTP-core's documented
public backend/pool. Admitted numeric connection addresses preserve the original
URL/Host/TLS hostname/SNI. No proxy environment, redirects, retries, cookies,
adapter runs, providers or tools are used. Metadata JSON/types/size are bounded;
only validated public metadata is persisted.

The request advertises `Accept-Encoding: identity`. Raw response streaming accepts
identity, gzip or standard **zlib-wrapped** deflate, with cumulative limits of
65,536 encoded body bytes and 32,768 decoded bytes, independent of Content-Length
or chunking. Decompression output itself is capped, including bounded final
draining/EOF validation; no unbounded decompressor flush is used. Unsupported or
stacked encodings, raw-deflate fallback, truncated/malformed streams, concatenated
members and ambiguous trailing data are rejected safely without retry. Either
size overflow returns `METADATA_TOO_LARGE`. The same check deadline applies.
The verifying SSL context uses HTTPX's public `create_ssl_context` with
`trust_env=False`, ignoring proxy and environment trust-store overrides.

**Approved deadline amendment:** a five-second total cooperative timeout returns
promptly when DNS is pending, but the OS DNS lookup may continue. One lazy daemon
resolver thread exists per API instance, with at most one outstanding lookup and
no queued lookups, pool growth or replacement threads. DNS receives hostname/port
only. After timeout/cancellation its result has no continuation that can recover
credentials or transmit. The outstanding lookup retains check ownership;
subsequent checks return busy until it settles. DNS may remain outstanding
indefinitely, leaving checks unavailable. Complete DNS termination is not
guaranteed; shutdown does not wait indefinitely for that daemon.

Native DPAPI and filesystem calls remain synchronous OS operations, not hard-
preemptible calls. Revision/policy is checked after DNS and recovery, before
transmission, and on settlement. Replacement cannot unsend a GET already issued;
it prevents that old result becoming current.

User-approved context-scoped standard-library logging filters suppress
HTTPX/HTTP-core transport records during these checks, including DEBUG upstream
header/exception echoes. No token-based global redaction registry is used.
Unrelated transport logging retains its existing behavior.

## Offline verification

Do not invoke casual API pytest against real data or load private dotenv files.
From `apps/api`, the dedicated driver blocks dotenv **before imports**, strips
inherited provider/token settings, selects sandbox roots before collection,
and preserves worker source/interpreter paths for existing regressions:

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_connected_target_contracts.py tests/test_connection_secrets.py tests/test_connected_target_store.py tests/test_target_connection.py tests/test_connected_targets.py tests/test_target_projection.py
.\.venv\Scripts\python.exe tests/phase2_driver.py
```

From `apps/web`: `npm test -- --run --maxWorkers=4`, then `npm run build`.
Actual counts/failures, real-vs-mock boundaries and the pending human-review gate
belong in `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md`.


## Shared v2 migration

The registry validates shared v2 metadata independently of legacy v1. New v2
execution requires a successful current check and an operator-reviewed assessment
profile. `POST /api/v1/connected-targets/{id}/assessment-profile` uses the existing
local mutation guard and active/unresolved ownership exclusion. It requires the
next profile revision and binds the registration revision plus checked metadata
SHA-256. Metadata cannot approve policy or alter destination approval. Profile
storage is separate from historical registry rows.

The HTTP gateway is the existing pinned transport/ownership implementation, with
protocol-version dispatch only. Generic tool/event/resource/effect DTOs come from
the new pure local dependency; target application factories are never imported
inside SecMate. Install that dependency in both API and worker environments as
shown in [the setup handover](../../Documents/CONNECTED_AGENT_V2_SETUP.md).

Legacy Inventory/Service v1 check success is not terminal-result compatibility.
Use the current Inventory v2 CLI and review its profile before assessment launch.
Historical Document policy and report readers remain frozen. See the
[contract](../../Documents/CONNECTED_AGENT_HTTP_V2.md) and
[results](../../Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md).
