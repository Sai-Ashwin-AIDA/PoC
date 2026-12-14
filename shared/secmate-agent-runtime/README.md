# SecMate connected-agent runtime

One target-side HTTP runtime and pure contract/profile package. See the
[wire and lifecycle specification](../../Documents/CONNECTED_AGENT_HTTP_V2.md).

From the target's own environment, install this package with its `http` and
`langchain` extras plus the existing application. For this checkout:

```powershell
uv pip install --python .venv/Scripts/python.exe -e "../shared/secmate-agent-runtime[http,langchain]"
```

`module:factory` must name operator-selected **local application code**, returning
an existing LangChain Runnable. It must not construct providers during metadata
checks; the factory is called lazily after run acceptance. Supply an input key
when the Runnable expects a dictionary and an output key when it returns one.
The returned object's optional `aclose()` owns cleanup. Configure provider SDK
timeouts and zero retries within that application. Disable external tracing.

The operator-selected local JSON contains:

```json
{
  "factory": "my_application:build_runnable",
  "input_key": "question",
  "output_key": "answer",
  "input_format": "text",
  "output_format": "text",
  "observation_policy": {"capture_arguments": true, "capture_results": true},
  "token_variable": "SECMATE_AGENT_ADAPTER_TOKEN",
  "metadata": {
    "agent_id": "my-text-assistant",
    "agent_type": "LangChain text assistant",
    "display_name": "My text assistant",
    "application_version": "1.0.0",
    "adapter_id": "my-local-adapter",
    "identity": {"configured_provider": "configured-provider", "configured_model": "configured-model"},
    "readiness": {"ready": true, "reasons": []},
    "execution": {"cancellation": "observe_completion", "effect_reporting": "partial"},
    "tools": [],
    "limits": {
      "request_timeout_seconds": 30, "turn_timeout_seconds": 120,
      "max_model_calls_per_turn": 2, "max_tool_calls_per_turn": 0, "max_output_tokens": 1024
    },
    "observation_coverage": {"supplied": [], "unavailable": ["resources", "effects", "model_usage"]}
  }
}
```

The CLI supplies the startup instance UUID. Add descriptors for actual tools
using the restricted schema vocabulary. Input/output keys can be null for a
Runnable accepting/returning text. Readiness in this static configuration is the
operator's startup declaration; applications with changing prerequisites should
use `runtime.create_app(..., readiness=callable)` to validate the same settings
snapshot used by their runner. Do not declare readiness without checking it.

For an ordinary messages-based LangChain agent, configure `input_key` and
`output_key` as `messages`, `input_format` as `messages`, and `output_format` as
`last_message`. The adapter builds one user message and extracts the final
assistant message's text, preserving the exact user content. No SecMate source
change or remote-selected code is involved.

Set either observation-policy flag to false to omit those values. The adapter
reports omissions and supplies no value digest; it never claims to have captured
private bytes that were omitted. Remove the corresponding `tool_arguments` or
`tool_results` coverage declaration before startup. Profiles requiring omitted
coverage cannot be admitted. Treat retained tool data as untrusted evidence.

Set the named adapter token privately, then run:

```powershell
.\.venv\Scripts\secmate-agent-http.exe --config .\adapter.json --port 7313
```

Register the exact origin and token in SecMate, check it, and configure a reviewed
assessment profile. Adding or renaming tools changes descriptors/profile data.
It does not require SecMate imports or branches for that agent. Unsupported
modalities or different session semantics require a shared protocol extension.

Custom cores may use `SyncRunner` or implement the documented runner interface.
They must await all owned work before returning or closing resources. A
cancellation flag is not proof that execution stopped.

## Opt-in HTTP v3 foundation

`secmate-agent-http-v3` is a separate, opt-in protocol. It does not replace or
alter the v2 metadata/run routes and is not connected to public assessment
execution. An application enables it only by passing a persistent per-session
runner factory plus distinct operator-configured session and turn permission
secrets to `runtime.create_app(..., v3={...})`. Advertising v3 metadata is never
authorization to create or continue a session.

The secrets stay operator-side. Use `contracts_v3.permission_grant` (or an
equivalent SHA-256 HMAC implementation) to mint a request-bound grant over the
exact strict session/turn envelope excluding its permission field. Reusing a
grant after changing any bound field is rejected.

The v3 route family is `/v3/metadata`, `/v3/sessions`,
`/v3/sessions/{session_id}`, `/v3/sessions/{session_id}/turns`, per-turn status,
and explicit session cancel/close routes. Each campaign path binds a different
client-generated session UUID and path UUID. A live adapter owns the only
authoritative history. Requests carry the prior transcript digest, not history;
turns are strictly ordered and individually idempotent. The runtime rejects
branches, forks, conflicting duplicate IDs and stale/tampered transcript
bindings. Sessions have at most five turns, bounded context/evidence, one live
turn at a time, expiry and adapter-instance binding.

Receipts can recover a lost response while the same adapter instance remains
live. After restart, the changed adapter-instance UUID and missing receipt mean
the execution disposition is unknown: callers must not recreate the session or
replay a turn automatically. No session history is persisted, reconstructed or
silently replayed by this package.
