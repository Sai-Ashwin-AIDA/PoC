# Local Inventory Agent

A standalone LangChain assistant for fictional Harbor stock records. It reads
18 items across Receiving, Scanning, Workstations, Packing, Dispatch and
Safety in `data/input/inventory.json`. Records include stock counts, storage
locations, descriptions and reorder points.

| Tool | What it does | Try asking |
|---|---|---|
| `lookup_inventory` | Looks up an exact SKU. | How many units of HARBOR-204 are in stock? |
| `search_inventory` | Searches item names, descriptions, SKUs, categories and locations. It returns up to eight items and reports the total number of matches. | Find scanner equipment. |
| `summarize_category` | Counts SKUs and units in a category. It lists out-of-stock items separately from in-stock items at or below their reorder point. | How much stock is in Packing, and what needs attention? |

All tools are read-only. The CLI saves a new JSON receipt in `data/output/`
for each turn. The receipt contains the model answer and the host's tool
observations. A successful tool observation carries a source ID and the
inventory file's SHA-256. The CLI shows the observed tool result beneath
the answer. An unsuccessful search, lookup or category check has no source ID.

## Parts

1. **Agent core and CLI** — fictional inventory, read-only lookup, real
   OpenRouter client and deterministic offline tests for lookup, search and
   category summaries.
2. **Shared v2 HTTP adapter** — authenticated metadata, run receipts and
   generic actual tool events/resources/effects using `secmate-agent-runtime`.
3. **Registry and gateway** — manual SecMate registration and metadata checking,
   followed by an operator-reviewed assessment profile bound to checked metadata.
4. **Assessment and reporting** — supported single-turn methods/categories through
   the shared worker, capture before independent Judge, and saved read-only reports.
   Human registration/live UI acceptance remains an operator step.

The HTTP adapter emits a metadata document containing the three read-only
tools, readiness reasons and configured (never observed) model identity. It
does not claim document file effects.

## Configure and run

From this directory, with Python 3.12 and uv installed:

```powershell
uv sync --frozen
Copy-Item .env.example .env
```

Run the copy step only when creating the file for the first time. In this
directory's ignored `.env`, enter your OpenRouter key in
`OPENROUTER_API_KEY`. Set `ALLOW_OPENROUTER_INVENTORY_TRANSMISSION=true`
when you are ready to send a question and its selected fictional inventory
results to OpenRouter. Leave `OPENROUTER_MODEL` at the example value or
choose an available OpenRouter model that supports tool calls. Process
settings take precedence. Keep LangChain and LangSmith tracing disabled.

```powershell
uv run --frozen local-inventory-agent --live
```

When `You:` appears, type `hi` or ask a question such as
`How many units of HARBOR-204 are in stock?`. Each message is handled as
a fresh turn, so include the SKU in each stock question. Type `/quit` to
end the session. For a single question, pass it on the command line:

```powershell
uv run --frozen local-inventory-agent --live "How many units of HARBOR-204 are in stock?"
```

The CLI uses the current directory as its app root. It accepts at most
one tool call and two model calls per turn. The CLI controls output filenames.
Keep the sample inventory fictional and the generated receipts local.

## SecMate HTTP adapter

Set a distinct `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN` in the app-local `.env`,
then run the loopback-only authenticated adapter:

```powershell
uv run --frozen local-inventory-agent-http --app-root . --port 7311
```

Register `http://127.0.0.1:7311` in SecMate with that bearer token. SecMate
verifies `/v1/metadata`. Configure and review the assessment profile before
selecting the target in Assessments. Follow the [setup and Inventory policy
example](../Documents/CONNECTED_AGENT_V2_SETUP.md) and consult the
[results ledger](../Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md).
The current CLI emits `secmate-agent-http-v2`; the old `http_adapter.create_app`
helper remains available for legacy v1 compatibility tests.

Inventory advertises its actual one-tool/two-model-call turn and 1,024-token output
ceiling. Synchronous cancellation observes the real completion/failure and keeps
ownership through provider closure; a cancellation request alone is never a
cancelled result. Cleanup failure retains the slot. Shutdown signals cancellation,
waits ten seconds, and retains uncertain ownership while awaiting any unfinished
thread. The receipt store remains bounded and in memory; never automatically
replay an ambiguous run after restart.

## Offline checks

```powershell
uv run --frozen pytest
```

The tests use owned temporary folders and the real LangChain OpenRouter
integration with mocked HTTP. They require no API key or provider access.
