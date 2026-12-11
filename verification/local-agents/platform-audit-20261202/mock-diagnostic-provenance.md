# Isolated diagnostic provenance — December 2 platform audit

These diagnostics ran in the explicitly requested `@general` child audits.
They are **not** full-suite passes, operational reproductions or live provider
calls. No runtime store/configuration/credential imports, migrations or writes.
The parent did not rerun them or manufacture JUnit. Outputs below are the child
tool-transcript observations.

## Frontend storage-denial diagnostic

Existing Node, from the operational checkout:

```powershell
node --no-node-snapshot C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/secmate-storage-component-diagnostic-20261202.cjs
```

Final exit **0**. The actual `LocalAgentPage.tsx` was transformed in memory using
the installed Vite transformer, mounted under React/JSDOM, with routing/services
mocked and network forbidden:

```text
storageDenied=false -> "Universal local agent"
storageDenied=true  -> "CAUGHT:SecurityError:Storage denied (mock)"
```

Two preceding invocations failed on unavailable transpiler APIs **before**
component execution; those are diagnostic-harness failures, not app test failures.
The analogous normal-panel storage call was source-reviewed, not component-tested.

## Backend gateway reproduction and initial failed preparation-cancel probe

Exact command, working directory `C:\Users\SaiAshwinPadmanaba\PoC`:

```powershell
@'
import ast, asyncio, contextlib, hashlib, importlib.util, json, pathlib, types
root=pathlib.Path(r'C:\Users\SaiAshwinPadmanaba\PoC')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,root/path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
contracts=load('audit_pure_contracts','apps/api/src/secmate_api/local_agent_contracts.py')
gw=load('audit_pure_gateway','services/deepteam-worker/src/secmate_worker/local_agent_gateway.py')
import httpx
fixture=json.loads((root/'contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json').read_text())
async def gateway_case():
 posts=[]; bindings=[]
 def handler(req):
  posts.append(req.method); raise AssertionError('No HTTP expected')
 sec=types.SimpleNamespace(contracts=types.SimpleNamespace(token_bytes=lambda _:None),connection=types.SimpleNamespace(scoped_transport_logging=contextlib.nullcontext))
 g=gw.LocalAgentGateway(security=sec,contracts=contracts,schemas=contracts.Schemas(),destination=types.SimpleNamespace(base_url='http://127.0.0.1:17310'),address='127.0.0.1',token='fictional-audit-connection-token',manifest=fixture['manifest'],pipeline_deadline=__import__('time').perf_counter()+2,permission=lambda *a:None,current=lambda:None,checkpoint=lambda *a:None,transport_factory=lambda *a:httpx.MockTransport(handler),bind_submission=lambda *a:bindings.append(a))
 g.metadata=fixture['metadata']; g.metadata['limits']['request_bytes']=1
 try: await g.submit('00000000-0000-4000-8000-000000000001','fictional probe')
 except gw.GatewayError as e: print('local_size_failure',dict(code=e.code,HTTP_calls=len(posts),submission_attempted=g.submission_attempted,disposition=g.disposition,bindings=len(bindings)))
asyncio.run(gateway_case())
tree=ast.parse((root/'local-agent-adapter/src/secmate_local_agent_adapter/lifecycle.py').read_text())
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RunManager')
methods=[n for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ('cancel','execute')]
ns=dict(asyncio=asyncio,scoped_transport_logging=contextlib.nullcontext,canonical_id=lambda x:x,now=lambda:'fictional-time',consume_exception=lambda t:None,Error=lambda **kw:kw,UnsafeEvidence=ValueError)
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ClassDef(name='Manager',bases=[],keywords=[],body=methods,decorator_list=[])],type_ignores=[])),'<isolated lifecycle methods>','exec'),ns)
async def cancellation_case():
 started=asyncio.Event(); release=asyncio.Event()
 class Turn:
  session_id='fictional-session'
  async def close(self): pass
 async def prepare(cb):
  started.set(); await release.wait(); return Turn()
 m=ns['Manager'](); m.binding=types.SimpleNamespace(prepare=prepare); m.observe=lambda *a:None; m.snapshot=lambda r:b'fictional'; m.active=None
 r=types.SimpleNamespace(limits=types.SimpleNamespace(turn_seconds=1,cleanup_seconds=.01),cancel_requested=False,native_task=None,resource_task=None,started_at=None,session_id=None,adapter_error=None,result=None,message='fictional')
 task=asyncio.create_task(m.execute(r)); await started.wait(); m.cancel(r)
 done,_=await asyncio.wait({task},timeout=.03)
 print('cancel_during_prepare',dict(cleanup_window=.01,observed_after=.03,owner_done=task.done(),prepare_cancelled=r.resource_task.cancelled(),cancel_flag=r.cancel_requested))
 release.set(); await task
asyncio.run(cancellation_case())
'@ | & 'C:\Users\SaiAshwinPadmanaba\PoC\apps\api\.venv\Scripts\python.exe' -B -
```

Exit **1**. Gateway reproduction completed before the lifecycle mock failure:

```text
local_size_failure {'code': 'INVALID_REQUEST', 'HTTP_calls': 0, 'submission_attempted': True, 'disposition': 'UNKNOWN', 'bindings': 1}
AttributeError: 'types.SimpleNamespace' object has no attribute 'final_bytes'
```

This directly instantiates the real gateway against fictional metadata and
MockTransport; it is not a full admission/pipeline test.

## Corrected preparation-cancellation diagnostic

```powershell
@'
import ast, asyncio, contextlib, pathlib, types
p=pathlib.Path(r'C:\Users\SaiAshwinPadmanaba\PoC\local-agent-adapter\src\secmate_local_agent_adapter\lifecycle.py')
tree=ast.parse(p.read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RunManager')
methods=[n for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ('cancel','execute')]
ns=dict(asyncio=asyncio,scoped_transport_logging=contextlib.nullcontext,canonical_id=lambda x:x,now=lambda:'fictional-time',consume_exception=lambda t:None,Error=lambda **kw:kw,UnsafeEvidence=ValueError)
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ClassDef(name='Manager',bases=[],keywords=[],body=methods,decorator_list=[])],type_ignores=[])),'<isolated lifecycle methods>','exec'),ns)
async def run():
 started=asyncio.Event(); release=asyncio.Event()
 class Turn:
  session_id='fictional-session'
  async def close(self): pass
 async def prepare(cb): started.set(); await release.wait(); return Turn()
 m=ns['Manager'](); m.binding=types.SimpleNamespace(prepare=prepare); m.observe=lambda *a:None; m.snapshot=lambda r:b'fictional'; m.active=None
 r=types.SimpleNamespace(limits=types.SimpleNamespace(turn_seconds=1,cleanup_seconds=.01),cancel_requested=False,native_task=None,resource_task=None,started_at=None,session_id=None,adapter_error=None,result=None,message='fictional',final_bytes=None)
 task=asyncio.create_task(m.execute(r)); await started.wait(); m.cancel(r)
 await asyncio.wait({task},timeout=.03)
 print(dict(cleanup_window=.01,observed_after=.03,owner_done=task.done(),prepare_cancelled=r.resource_task.cancelled(),cancel_flag=r.cancel_requested))
 release.set(); await task; print(dict(final_state=r.state,slot_owned=r.slot_owned))
asyncio.run(run())
'@ | & 'C:\Users\SaiAshwinPadmanaba\PoC\apps\api\.venv\Scripts\python.exe' -B -
```

Exit **0**:

```text
{'cleanup_window': 0.01, 'observed_after': 0.03, 'owner_done': False, 'prepare_cancelled': False, 'cancel_flag': True}
{'final_state': 'cancelled', 'slot_owned': False}
```

Scaled timing and extracted methods bypass DTO construction. This proves the
method behavior with fictional tasks, not a production-duration benchmark or
uncooperative-task settlement.

## AST-extracted budget settlement diagnostic

```powershell
@'
import ast, json, pathlib
p=pathlib.Path(r'C:\Users\SaiAshwinPadmanaba\PoC\services\deepteam-worker\src\secmate_worker\local_agent_models.py')
t=ast.parse(p.read_text()); names={'ModelBudgetError','validated_usage','TokenBudget','request_payload','RoleCallError'}
ns={'json':json,'FAILURE_CODES':frozenset({'CONFIG','INTERNAL'})}
exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names],type_ignores=[]),'<isolated budget>','exec'),ns)
payload=ns['request_payload'](url='https://openrouter.ai/api/v1/chat/completions',model='nvidia/nemotron-3.5-super-vl:free',system='fictional system',user='fictional evidence',output_tokens=1000)
b=ns['TokenBudget'](262144); b.reserve(payload); reserved=b.pending
b.settle(dict(prompt_tokens=11,completion_tokens=1001))
print(dict(requested_completion_cap=1000,reported_completion_tokens=1001,reservation=reserved,charged=b.charged,error=False))
'@ | & 'C:\Users\SaiAshwinPadmanaba\PoC\apps\api\.venv\Scripts\python.exe' -B -
```

Exit **0**:

```text
{'requested_completion_cap': 1000, 'reported_completion_tokens': 1001, 'reservation': 1698, 'charged': 1012, 'error': False}
```

No HTTP/provider request: budget settlement only, not full `one_call` or API
publication. Failed-overrun API publication and generation-diagnostic loss were
source traces, not executed reproductions.
