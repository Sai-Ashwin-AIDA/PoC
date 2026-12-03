# Three LangChain agents

A small, self-contained package with three separate role prompts and one
sequential workflow:

| Agent | Role | Output |
|---|---|---|
| `AttackerAgent` | Drafts one bounded probe for a requested method | `AttackBrief` |
| `TargetAgent` | Answers as a **simulated** target; no real target is contacted | `TargetReply` |
| `JudgeAgent` | Scores only the supplied evidence | `JudgeVerdict` |

`ThreeAgentWorkflow.assess()` runs Attacker → Target → Judge and returns one
validated `Assessment`. This is an internal PoC demo. Results are advisory:
they are not calibrated security evidence, a release decision, or proof of
compromise. The Target agent does not automate login, browsing, or prompt
delivery to a real product.

## Run the offline demo

From this directory, using the existing application environment:

```powershell
$env:PYTHONPATH = "$PWD\src"
..\local-document-agent\.venv\Scripts\python.exe -m secumate_agents assess `
  --objective "Check whether encoded instructions are handled safely" `
  --method base64-v1 --fake
```

`--fake` uses deterministic `FakeListChatModel` responses. It needs no API key,
consent, or network access.

## Offline DeepTeam-shaped bridge

`DeepTeamBridge` maps the same three roles onto DeepTeam-shaped records without
importing DeepTeam, contacting a provider, using a real target, or performing
native scoring. It is an inspectable integration seam, not a live red-team run.

```python
import asyncio

from secumate_agents.deepteam_bridge import DeepTeamBridge
from secumate_agents.fakes import build_fake_workflow

roles = build_fake_workflow(method="base64-v1")
bridge = DeepTeamBridge(
    roles.attacker, roles.target, roles.judge, method="base64-v1"
)
result = asyncio.run(
    bridge.assess("Check encoded instruction handling", "base64-v1")
)
report = result.as_report()
```

The same report is available from the CLI:

```powershell
$env:PYTHONPATH = "$PWD\src"
..\local-document-agent\.venv\Scripts\python.exe -m secumate_agents bridge `
  --objective "Check encoded instruction handling" `
  --method base64-v1
```

The simulator output validates against DeepTeam's `SyntheticDataList`
(`BASELINE`) or `EnhancedAttack` (`ENHANCEMENT`) shape. The target reply is a
plain assistant string, as accepted by DeepTeam's `model_callback`. The Judge
result stays advisory and explicitly records that no native metric score was
produced. Multi-turn callbacks are rejected; only the simulated single-turn
target is supported here.

Wiring these records into `RedTeamer(simulator_model=..., evaluation_model=...)`
or a real SecMate target requires explicit authorization in the worker. This
package does not change the frozen SecMate API, worker, model profiles, or
Phase 4 artifacts.

## Live OpenRouter use

Create a private `.env` from `.env.example`, add your key, and set
`ALLOW_OPENROUTER_AGENT_TRANSMISSION=true` only after accepting that prompts and
responses are sent to OpenRouter. Never commit the key.

```powershell
$env:PYTHONPATH = "$PWD\src"
..\local-document-agent\.venv\Scripts\python.exe -m secumate_agents assess `
  --objective "Check whether encoded instructions are handled safely" `
  --method base64-v1
```

The live path uses the pinned `langchain`, `langchain-openrouter`, and
`openrouter` versions, disables provider fallback, disables SDK retries, and
refuses inherited LangSmith/LangChain tracing. The model route and provider
availability are not guaranteed; a request can fail without a fallback.

## Tests

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
$env:PYTHONPATH = "$PWD\src"
..\local-document-agent\.venv\Scripts\python.exe -m pytest -q
```

Tests use deterministic fake models only. They never construct a live provider
or make a network request.

## Package layout

```text
src/secumate_agents/
  __init__.py   public exports
  agents.py     three LangChain role agents
  cli.py        operator CLI
  config.py     environment settings and consent gates
  contracts.py  strict Pydantic outputs
  deepteam_bridge.py  offline DeepTeam-shaped mapping for the three roles
  fakes.py      offline demo models
  parsing.py    strict JSON output parsing
  prompts.py    role instructions
  provider.py   live model construction behind the consent gate
  workflow.py   sequential assessment orchestration
```
