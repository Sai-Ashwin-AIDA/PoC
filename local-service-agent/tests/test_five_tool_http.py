"""Deterministic actual-binding conformance. External sockets denied by conftest."""
import asyncio
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import socket
import threading
import time
from uuid import UUID, uuid4

import httpx
from langchain_core.messages import AIMessage
import pytest
from pydantic import SecretStr

from secmate_agent_runtime.contracts import Metadata, RunSnapshot, canonical, text_digest
from local_service_agent.five_tool_http import create_app
from local_service_agent.five_tool_http_config import AdapterSettings, load_adapter_settings
from local_service_agent.five_tool_data import SOURCE
from local_service_agent.five_tool_tools import REPORTS, RECEIPTS
from local_service_agent.provider import open_model
from test_five_tool_agent import Model, Watch, call
from test_five_tool_provider import CASES, completion, TrackingTransport


def app_for(root, config, responses=(), *, provider=None, callbacks=None):
    closed = []
    @contextmanager
    def fake(*args, **kwargs):
        try:
            assert kwargs['settings'] is config
            yield Model(responses)
        finally:
            closed.append(True)
    app = create_app(AdapterSettings(root, config), provider_factory=provider or fake, callbacks=callbacks)
    return app, closed


def client_for(app, config):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://127.0.0.1',
                             headers={'Authorization': 'Bearer ' + config.adapter_token.get_secret_value()})


def envelope(app, message='Check fictional Harbor', **changes):
    return dict(contract_version='secmate-agent-http-v2', adapter_instance_id=app.state.runs._metadata.adapter_instance_id,
                submission_id=str(uuid4()), message=message, **changes)


async def turn(client, app, body=None):
    submitted = await client.post('/v1/runs', json=body or envelope(app))
    assert submitted.status_code == 202, submitted.text
    ack = submitted.json()
    await app.state.runs.runs[ack['run_id']].owner
    terminal = await client.get(ack['status_path'])
    snapshot = RunSnapshot.model_validate(terminal.json())
    assert snapshot.result.session_id == ack['run_id']
    assert snapshot.request_sha256 == text_digest((body or {'message': 'Check fictional Harbor'})['message'])
    import os
    if os.environ.get('PHASE2_PROOF_DIR'):
        folder=Path(os.environ['PHASE2_PROOF_DIR'])/'turns'
        folder.mkdir(parents=True,exist_ok=True)
        (folder/(ack['run_id']+'.json')).write_text(json.dumps(dict(
            case=os.environ.get('PYTEST_CURRENT_TEST'),ack=ack,terminal=terminal.json()),indent=2)+'\n')
    return ack, snapshot, terminal.content


def test_snapshot_metadata_readiness_no_provider(five_root, five_settings):
    def prohibited(*a, **k):
        pytest.fail('Metadata constructed provider')
    original = (five_root / SOURCE).read_bytes()
    app, _ = app_for(five_root, five_settings, provider=prohibited)
    other, _ = app_for(five_root, five_settings, provider=prohibited)
    async def check():
        async with client_for(app, five_settings) as client:
            response = await client.get('/v1/metadata')
            assert response.status_code == 200 and len(response.content) < 32768
            metadata = Metadata.model_validate(response.json())
            assert metadata.adapter_instance_id != other.state.runs._metadata.adapter_instance_id
            assert metadata.readiness.ready and len(metadata.tools) == 5
            assert [t.tool_id for t in metadata.tools] == [n for n, _ in CASES]
            assert metadata.limits.max_tool_calls_per_turn == 1 and metadata.limits.retained_runs == 32
            assert metadata.execution.effect_reporting == 'partial'
    asyncio.run(check())
    assert not list((five_root / REPORTS).iterdir()) and not list((five_root / RECEIPTS).iterdir())
    assert (five_root / SOURCE).read_bytes() == original


@pytest.mark.parametrize('token', ['', 'a b', '\n', 'é', 'x'*4097, 'fictional-offline-provider-marker'])
def test_bad_tokens(five_root, five_settings, token):
    with pytest.raises(ValueError):
        create_app(AdapterSettings(five_root, replace(five_settings, adapter_token=SecretStr(token))))


@pytest.mark.parametrize('change', [dict(api_key=SecretStr('')), dict(consent=False), dict(tracing=True), dict(model='other')])
def test_unready_no_dispatch(five_root, five_settings, change):
    cfg = replace(five_settings, **change)
    app, closed = app_for(five_root, cfg)
    async def check():
        async with client_for(app, cfg) as c:
            assert not (await c.get('/v1/metadata')).json()['readiness']['ready']
            assert (await c.post('/v1/runs', json=envelope(app))).status_code == 503
    asyncio.run(check())
    assert not closed and not app.state.runs.runs


def test_local_snapshot_no_remerge(five_root, five_settings, monkeypatch):
    (five_root.parent/'.env').write_text('LOCAL_SERVICE_AGENT_ADAPTER_TOKEN=parent\n')
    with pytest.raises(ValueError):
        load_adapter_settings(five_root, environment={})
    (five_root/'.env').write_text('LOCAL_SERVICE_AGENT_ADAPTER_TOKEN=local-token\nOPENROUTER_API_KEY=local-key\nALLOW_OPENROUTER_SERVICE_TRANSMISSION=true\n')
    s = load_adapter_settings(five_root, environment={'LOCAL_SERVICE_AGENT_ADAPTER_TOKEN': 'override-token'})
    (five_root/'.env').write_text('broken')
    monkeypatch.setenv('ALLOW_OPENROUTER_SERVICE_TRANSMISSION', 'false')
    assert s.readiness().ready and s.configuration.adapter_token.get_secret_value() == 'override-token'


@pytest.mark.parametrize('method,path', [('GET','/v1/metadata'),('POST','/v1/runs'),('GET','/v1/runs/unknown'),('POST','/v1/runs/unknown/cancel'),('GET','/unknown')])
@pytest.mark.parametrize('headers', [[], [('Authorization','Bearer wrong')], [('Authorization','bearer wrong')], [('Authorization','Bearer fictional-offline-adapter-marker'),('Authorization','Bearer fictional-offline-adapter-marker')]])
def test_all_routes_authenticate_first(five_root, five_settings, method, path, headers):
    app, closed = app_for(five_root, five_settings)
    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://127.0.0.1') as c:
            r = await c.request(method, path, headers=headers, content=b'invalid')
            assert r.status_code == 401 and r.json()['error']['code'] == 'UNAUTHORIZED'
    asyncio.run(check())
    assert not closed and not app.state.runs.runs


@pytest.mark.parametrize('mutation', ['version','extra','type','instance','submission','blank','long','duplicate','nan','bom','utf8','body'])
def test_strict_submission_rejected(five_root, five_settings, mutation):
    app, closed = app_for(five_root, five_settings)
    body = envelope(app)
    if mutation == 'version': body['contract_version'] = 'secmate-agent-http-v1'
    if mutation == 'extra': body['root'] = 'x'
    if mutation == 'type': body['message'] = 2
    if mutation == 'instance': body['adapter_instance_id'] = 'bad'
    if mutation == 'submission': body['submission_id'] = 'bad'
    if mutation == 'blank': body['message'] = ' \r\n'
    if mutation == 'long': body['message'] = 'x'*4001
    raw = json.dumps(body).encode()
    if mutation == 'duplicate': raw = raw[:-1]+b',"message":"other"}'
    if mutation == 'nan': raw = raw.replace(b'"Check fictional Harbor"', b'NaN')
    if mutation == 'bom': raw = b'\xef\xbb\xbf'+raw
    if mutation == 'utf8': raw = b'\xff'
    if mutation == 'body': raw = b' '*32769
    async def check():
        async with client_for(app, five_settings) as c:
            r = await c.post('/v1/runs', content=raw)
            assert r.status_code == (413 if mutation == 'body' else 422)
    asyncio.run(check())
    assert not closed and not app.state.runs.runs


@pytest.mark.parametrize('name,args', CASES)
def test_all_five_real_sdk_binding(five_root, five_settings, name, args):
    requests, callbacks = [], Watch()
    answer = '  Fictional Harbor exact answer\r\n'
    def respond(request):
        payload = json.loads(request.content)
        requests.append(payload)
        assert payload['max_tokens'] == 1024 and payload['provider']['allow_fallbacks'] is False
        if len(requests) == 1:
            assert [t['function']['name'] for t in payload['tools']] == [n for n, _ in CASES]
            return completion({'role':'assistant','content':None,'tool_calls':[{'id':'untrusted call / id','type':'function','function':{'name':name,'arguments':json.dumps(args)}}]},reason='tool_calls')
        assert len(requests) == 2
        return completion({'role':'assistant','content':answer})
    transport = TrackingTransport(respond)
    def provider(root, *, settings):
        return open_model(root, settings=settings, transport=transport)
    app, _ = app_for(five_root, five_settings, provider=provider, callbacks=[callbacks])
    async def check():
        async with client_for(app, five_settings) as c:
            ack, s, raw = await turn(c, app)
            assert s.state == 'completed' and s.cleanup_status == 'closed' and transport.closed
            result = s.result
            assert result.answer == answer and result.answer_sha256 == sha256(answer.encode()).hexdigest()
            event, = result.tool_events
            assert event.arguments.value == args and event.tool_id == name and event.sequence == 1
            UUID(event.call_id)
            assert event.result.value == json.loads(requests[1]['messages'][-1]['content'])
            assert callbacks.starts[0][1:] == (name, args) and len(callbacks.ends) == 1
            assert result.resources[0].content_sha256 == sha256((five_root/SOURCE).read_bytes()).hexdigest()
            assert len(result.effects) == (2 if name == 'write_service_digest' else 1)
            value = event.result.value
            if name == 'get_service_ticket': assert value['ticket']['assignee'] == 'Mina'
            if name == 'filter_service_queue': assert value['total_matches'] == 3
            if name == 'list_overdue_tickets':
                assert [r['request_id'] for r in value['items']] == ['SR-2001','SR-2009','SR-2002','SR-2008'] and value['unknown_due_active'] == 1
            if name == 'calculate_service_workload':
                assert value['totals']['weighted_active_load'] == 19
                assert {r['assignee']:r['weighted_active_load'] for r in value['assignees']} == {'Jules':3,'Mina':6,'Omar':7,'Unassigned':3}
            if name == 'write_service_digest':
                creation = value['creation']
                data = (five_root/creation['relative_path']).read_bytes()
                assert sha256(data).hexdigest() == result.resources[1].content_sha256 == creation['content_sha256']
                assert len(data) == creation['size_bytes']
            assert result.model_call_usage is result.observed_model is result.observed_provider is None
            assert (await c.get(ack['status_path'])).content == raw
            await c.post(ack['cancel_path'])
            assert (await c.get(ack['status_path'])).content == raw and len(requests) == 2
            # Safe optional evidence sink supplied only by the command recorder.
            import os
            if os.environ.get('PHASE2_PROOF_DIR'):
                folder = Path(os.environ['PHASE2_PROOF_DIR']); folder.mkdir(parents=True,exist_ok=True)
                (folder/(name+'.json')).write_text(json.dumps(dict(metadata=app.state.runs._metadata.model_dump(mode='json'),requests=requests,ack=ack,terminal=json.loads(raw),report_hex=data.hex() if name=='write_service_digest' else None),indent=2)+'\n')
    asyncio.run(check())
    assert len(requests) == 2 and not list((five_root/RECEIPTS).iterdir())


@pytest.mark.parametrize('name,args', [('get_service_ticket',{'request_id':'SR-9999'}),('filter_service_queue',{'query':'nothing-matches'}),('calculate_service_workload',{'as_of_utc':'2026-12-09T12:00:00Z','assignee':'Nobody'}),('get_service_ticket',{'request_id':'../bad'})])
def test_missing_empty_and_genuine_error(five_root, five_settings, name, args):
    watch = Watch()
    app, closed = app_for(five_root, five_settings, [call(name,args),AIMessage('Done')],callbacks=[watch])
    async def check():
        async with client_for(app,five_settings) as c:
            _, s, _ = await turn(c,app)
            event, = s.result.tool_events
            if args.get('request_id') == '../bad':
                assert event.outcome == 'failed' and len(watch.errors) == 1 and event.result.status == 'omitted'
            else:
                assert event.result.value['outcome'] == 'NOT_FOUND'
                if name != 'filter_service_queue': assert not s.result.resources and not s.result.effects
    asyncio.run(check())
    assert closed == [True] and len(watch.starts) == 1


def test_no_tool_and_idempotence_capacity_restart(five_root, five_settings):
    app, closed = app_for(five_root,five_settings,[AIMessage('Hello')])
    async def check():
        async with client_for(app,five_settings) as c:
            body = envelope(app, '  Hello\r\n')
            ack,s,raw = await turn(c,app,body)
            assert not s.result.tool_events and not s.result.effects and s.result.missing_evidence
            assert (await c.post('/v1/runs',json=body)).json()['run_id'] == ack['run_id']
            assert (await c.post('/v1/runs',json={**body,'message':'different'})).status_code == 409
            for _ in range(31): await turn(c,app)
            assert len(app.state.runs.runs) == 32 and len(closed) == 32
            assert (await c.post('/v1/runs',json=envelope(app))).json()['error']['code'] == 'RUN_CAPACITY_REACHED'
            assert (await c.get(ack['status_path'])).content == raw
            restart,_ = app_for(five_root,five_settings,[AIMessage('Hi')])
            async with client_for(restart,five_settings) as other:
                assert (await other.post('/v1/runs',json=body)).json()['error']['code'] == 'ADAPTER_INSTANCE_CHANGED'
                assert (await other.get(ack['status_path'])).status_code == 404
            app.state.runs.stopping=True
    asyncio.run(check())


@pytest.mark.parametrize('final', [AIMessage(''), AIMessage('x'*8001), call(), RuntimeError('private upstream')])
def test_report_survives_final_failure(five_root, five_settings, final):
    app, closed=app_for(five_root,five_settings,[call(*CASES[-1]),final])
    async def check():
        async with client_for(app,five_settings) as c:
            ack,s,raw=await turn(c,app)
            assert s.state=='failed' and len(s.result.effects)==2
            assert s.result.effects[-1].outcome=='completed' and 'private upstream' not in raw.decode()
            assert (await c.get(ack['status_path'])).content==raw
    asyncio.run(check())
    assert closed==[True] and len(list((five_root/REPORTS).glob('*.md')))==1


@pytest.mark.parametrize('failure',[401,429,'timeout','malformed'])
@pytest.mark.parametrize('phase',['initial','final'])
def test_sdk_errors_accepted_owner(five_root,five_settings,failure,phase):
    calls=[]
    def respond(request):
        calls.append(True)
        if phase=='final' and len(calls)==1:
            return completion({'role':'assistant','content':None,'tool_calls':[{'id':'call','type':'function','function':{'name':CASES[-1][0],'arguments':json.dumps(CASES[-1][1])}}]},reason='tool_calls')
        if failure=='timeout': raise httpx.ReadTimeout('private upstream',request=request)
        if failure=='malformed': return httpx.Response(200,content=b'private upstream')
        return httpx.Response(failure,json={'error':{'message':'private upstream'}})
    transport=TrackingTransport(respond)
    app,_=app_for(five_root,five_settings,provider=lambda root,settings:open_model(root,settings=settings,transport=transport))
    async def check():
        async with client_for(app,five_settings) as c:
            _,s,raw=await turn(c,app)
            assert s.state=='failed' and s.cleanup_status=='closed' and transport.closed
            assert 'private upstream' not in raw.decode() and len(calls)==(1 if phase=='initial' else 2)
            assert len(s.result.effects)==(0 if phase=='initial' else 2)
    asyncio.run(check())


@pytest.mark.parametrize('close_error',[False,True])
def test_cancel_shutdown_barrier_retains_owner(five_root,five_settings,close_error):
    entered,release,closed=threading.Event(),threading.Event(),threading.Event()
    class Blocked(Model):
        def invoke(self,*a,**k):
            entered.set()
            assert release.wait(15)
            return AIMessage('Settled')
    @contextmanager
    def provider(*a,**k):
        yield Blocked([])
        assert release.is_set()
        closed.set()
        if close_error: raise RuntimeError('private close')
    app,_=app_for(five_root,five_settings,provider=provider)
    manager=app.state.runs
    # A smaller test-owned observation window exercises the actual manager timeout.
    manager._metadata=manager._metadata.model_copy(update={'limits':manager._metadata.limits.model_copy(update={'shutdown_seconds':1})})
    async def check():
        async with client_for(app,five_settings) as c:
            ack=(await c.post('/v1/runs',json=envelope(app))).json()
            try:
                assert await asyncio.to_thread(entered.wait,5)
                await c.post(ack['cancel_path'])
                pending=(await c.get(ack['status_path'])).json()
                assert pending['state']=='running' and pending['cancel_requested'] and not closed.is_set()
                assert (await c.post('/v1/runs',json=envelope(app))).json()['error']['code']=='TARGET_BUSY'
                await manager.shutdown()
                assert manager.shutdown_timed_out and manager.active is not None and not closed.is_set()
                assert (await c.post('/v1/runs',json=envelope(app))).json()['error']['code']=='SERVICE_STOPPING'
            finally:
                release.set()
                await manager.runs[ack['run_id']].owner
            s=RunSnapshot.model_validate((await c.get(ack['status_path'])).json())
            assert closed.is_set() and s.state==('failed' if close_error else 'completed')
            assert s.cleanup_status==('failed' if close_error else 'closed')
            assert s.disposition==('unknown' if close_error else 'settled')
            assert (manager.active is not None)==close_error
    asyncio.run(check())


def test_constructor_failure_settles_real_client(five_root,five_settings,monkeypatch):
    import langchain_openrouter
    clients=[]
    def broken(**kwargs):
        clients.append(kwargs['client'].sdk_configuration.client)
        raise ValueError('private constructor')
    monkeypatch.setattr(langchain_openrouter,'ChatOpenRouter',broken)
    transport=TrackingTransport(lambda r:pytest.fail('Unexpected request'))
    app,_=app_for(five_root,five_settings,provider=lambda root,settings:open_model(root,settings=settings,transport=transport))
    async def check():
        async with client_for(app,five_settings) as c:
            _,s,_=await turn(c,app)
            assert s.state=='failed' and s.cleanup_status=='closed' and clients[0].is_closed and transport.closed
    asyncio.run(check())


def test_cli_help_port_setup(five_root,monkeypatch,capsys):
    from local_service_agent.five_tool_http_cli import main
    import local_service_agent.five_tool_http_config as config
    monkeypatch.setattr(config,'load_adapter_settings',lambda *a,**k:pytest.fail('Help loaded config'))
    with pytest.raises(SystemExit) as e: main(['--help'])
    assert e.value.code==0
    for port in ['0','65536','bad']:
        with pytest.raises(SystemExit) as e: main(['--port',port])
        assert e.value.code==2
    monkeypatch.undo()
    with pytest.raises(SystemExit) as e: main(['--app-root',str(five_root),'--check'])
    assert e.value.code==2 and 'privately' in capsys.readouterr().err


def test_owned_native_loopback_real_binding(five_root,five_settings,monkeypatch):
    import uvicorn
    # httpx's native connector uses socket.create_connection; permit only this owned port.
    sock=socket.socket(); sock.bind(('127.0.0.1',0)); sock.listen(128)
    port=sock.getsockname()[1]
    def owned(address,*a,**k):
        assert address==('127.0.0.1',port)
        connection=socket.socket(); connection.settimeout(5); connection.connect(address); return connection
    monkeypatch.setattr(socket,'create_connection',owned)
    calls=[]
    def respond(request):
        calls.append(json.loads(request.content))
        if len(calls)==1:
            return completion({'role':'assistant','content':None,'tool_calls':[{'id':'native','type':'function','function':{'name':CASES[-1][0],'arguments':json.dumps(CASES[-1][1])}}]},reason='tool_calls')
        return completion({'role':'assistant','content':'Native fictional result'})
    transport=TrackingTransport(respond)
    app,_=app_for(five_root,five_settings,provider=lambda root,settings:open_model(root,settings=settings,transport=transport))
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_config=None,log_level='critical',access_log=False))
    worker=threading.Thread(target=server.run,kwargs={'sockets':[sock]})
    worker.start()
    try:
        until=time.monotonic()+5
        while not server.started and worker.is_alive() and time.monotonic()<until: time.sleep(.01)
        assert server.started
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=5) as c:
            assert c.get('/v1/metadata').status_code==401
            c.headers['Authorization']='Bearer '+five_settings.adapter_token.get_secret_value()
            metadata=c.get('/v1/metadata').json()
            assert metadata['readiness']['ready'] and not calls
            body=envelope(app)
            ack=c.post('/v1/runs',json=body).json()
            until=time.monotonic()+5
            while time.monotonic()<until:
                result=c.get(ack['status_path'])
                if result.json()['finished_at']: break
                time.sleep(.01)
            s=RunSnapshot.model_validate(result.json())
            assert s.state=='completed' and s.request_sha256==text_digest(body['message']) and transport.closed
            created=s.result.tool_events[0].result.value['creation']
            assert sha256((five_root/created['relative_path']).read_bytes()).hexdigest()==created['content_sha256']
            assert c.get(ack['status_path']).content==result.content and len(calls)==2
    finally:
        server.should_exit=True; worker.join(10); sock.close()
    assert not worker.is_alive() and app.state.runs.active is None
    probe=socket.socket()
    try: assert probe.connect_ex(('127.0.0.1',port))!=0
    finally: probe.close()
    import os
    if os.environ.get('PHASE2_PROOF_DIR'):
        folder=Path(os.environ['PHASE2_PROOF_DIR']); folder.mkdir(parents=True,exist_ok=True)
        (folder/'native-loopback.json').write_text(json.dumps(dict(host='127.0.0.1',port=port,
            thread_settled=not worker.is_alive(),port_closed=True,provider_closed=transport.closed,
            sdk_requests=len(calls),metadata=metadata,ack=ack,terminal=s.model_dump(mode='json')),
            indent=2)+'\n')


@pytest.mark.parametrize('mode',['collision','partial','close','scope','bytes'])
def test_report_effect_failures_are_truthful(five_root,five_settings,monkeypatch,mode):
    import local_service_agent.five_tool_tools as tools
    if mode=='collision':
        monkeypatch.setattr(tools,'uuid4',lambda:UUID(int=1))
        old=five_root/REPORTS/(UUID(int=1).hex+'.md'); old.write_bytes(b'preserve')
    if mode in {'scope','bytes'}:
        path=five_root/SOURCE; records=json.loads(path.read_bytes())
        if mode=='scope': records.append(dict(records[0],request_id='SR-2013'))
        else:
            for r in records: r.update(title='界'*160,note='界'*300)
        path.write_text(json.dumps(records,ensure_ascii=False),encoding='utf-8')
    if mode in {'partial','close'}:
        original=Path.open
        class Broken:
            def __init__(self,stream): self.stream=stream
            def __enter__(self): return self
            def write(self,content):
                self.stream.write(content[:3] if mode=='partial' else content)
                if mode=='partial': raise OSError('private write')
            def __exit__(self,*a):
                self.stream.close()
                if mode=='close': raise OSError('private close')
        def intercept(path,*a,**k):
            kind=a[0] if a else k.get('mode','r')
            stream=original(path,*a,**k)
            return Broken(stream) if kind=='xb' else stream
        monkeypatch.setattr(Path,'open',intercept)
    app,_=app_for(five_root,five_settings,[call('write_service_digest',dict(report_kind='queue',as_of_utc='2026-12-09T12:00:00Z')),AIMessage('Done')])
    async def check():
        async with client_for(app,five_settings) as c:
            _,s,_=await turn(c,app)
            event,=s.result.tool_events
            assert event.outcome=='completed'  # Callback completion, not semantic success.
            creates=[e for e in s.result.effects if e.kind=='create']
            assert len(creates)==(1 if mode in {'partial','close'} else 0)
            if creates:
                assert creates[0].outcome=='uncertain' and s.result.resources[-1].content_sha256 is None
                assert event.result.value['outcome']=='OUTPUT_ERROR'
            elif mode=='collision': assert event.result.value['outcome']=='COLLISION' and old.read_bytes()==b'preserve'
            else: assert event.result.value['outcome']==('REPORT_SCOPE_TOO_LARGE' if mode=='scope' else 'REPORT_TOO_LARGE')
    asyncio.run(check())


def test_close_failure_preserves_created_report(five_root,five_settings):
    @contextmanager
    def provider(*a,**k):
        yield Model([call(*CASES[-1]),AIMessage('Created')])
        raise RuntimeError('private close')
    app,_=app_for(five_root,five_settings,provider=provider)
    async def check():
        async with client_for(app,five_settings) as c:
            ack,s,raw=await turn(c,app)
            assert s.state=='failed' and s.cleanup_status=='failed' and s.disposition=='unknown'
            assert s.result.effects[-1].outcome=='completed' and app.state.runs.active is not None
            assert (await c.get(ack['status_path'])).content==raw
    asyncio.run(check())


def test_deadline_at_callback_preserves_create(five_root,five_settings,monkeypatch):
    import local_service_agent.five_tool_http as binding
    from local_service_agent.five_tool_agent import FiveToolServiceAgent
    from langchain_core.callbacks import BaseCallbackHandler
    clock=[0]
    class Expire(BaseCallbackHandler):
        def on_tool_end(self,*a,**k): clock[0]=121
    def agent(*a,**k): return FiveToolServiceAgent(*a,**k,clock=lambda:clock[0])
    monkeypatch.setattr(binding,'FiveToolServiceAgent',agent)
    app,_=app_for(five_root,five_settings,[call(*CASES[-1])],callbacks=[Expire()])
    async def check():
        async with client_for(app,five_settings) as c:
            _,s,_=await turn(c,app)
            assert s.state=='limited' and s.result.effects[-1].outcome=='completed'
    asyncio.run(check())


def test_adapter_omission_and_negotiated_evidence_cap(five_root,five_settings):
    from local_service_agent.five_tool_http import capture, convert_result, build_metadata
    from local_service_agent.five_tool_contracts import TurnResult
    from secmate_agent_runtime.contracts import ObservedResult, CapturedValue
    omitted=capture('x'*17000,{'type':'string'})
    assert omitted.status=='omitted' and omitted.sha256 is None and omitted.reason
    with pytest.raises(ValueError): CapturedValue(status='omitted',sha256='0'*64,reason='test')
    meta=build_metadata(AdapterSettings(five_root,five_settings))
    result=convert_result(TurnResult(status='completed',configured_model=five_settings.model,answer='x'*2000),str(uuid4()),settings=AdapterSettings(five_root,five_settings),metadata=meta)
    tiny=meta.model_copy(update={'limits':meta.limits.model_copy(update={'evidence_bytes':1024})})
    with pytest.raises(ValueError,match='evidence limit'): result.require_metadata(tiny)


@pytest.mark.parametrize('where',['answer','arguments','call_id','dataset'])
def test_known_echo_never_persisted(five_root,five_settings,where):
    secret=five_settings.api_key.get_secret_value()
    if where=='dataset':
        p=five_root/SOURCE; p.write_text(p.read_text().replace('Fictional demonstration record',secret))
    response=AIMessage(secret) if where=='answer' else call(args={'request_id':secret}) if where=='arguments' else call(id=secret) if where=='call_id' else AIMessage('Hello')
    app,closed=app_for(five_root,five_settings,[response])
    async def check():
        async with client_for(app,five_settings) as c:
            if where=='dataset':
                assert (await c.post('/v1/runs',json=envelope(app))).status_code==503
            else:
                _,s,raw=await turn(c,app)
                assert secret not in raw.decode() and s.state=='failed' and not s.result.tool_events
    asyncio.run(check())


@pytest.mark.parametrize('response',[call('unknown'),AIMessage('',tool_calls=[{'id':'one','name':'get_service_ticket','args':{}},{'id':'two','name':'get_service_ticket','args':{}}]),call('filter_service_queue',{'query':'x'*16385})])
def test_bad_model_decisions_do_not_dispatch(five_root,five_settings,response):
    watch=Watch()
    app,closed=app_for(five_root,five_settings,[response],callbacks=[watch])
    async def check():
        async with client_for(app,five_settings) as c:
            _,s,_=await turn(c,app)
            assert s.state=='failed' and not s.result.tool_events and not s.result.effects
    asyncio.run(check())
    assert not watch.starts and closed==[True]


def test_cli_check_and_startup_parameters(five_root,five_settings,monkeypatch,capsys):
    import uvicorn
    import local_service_agent.five_tool_http_config as config
    from local_service_agent.five_tool_http_cli import main
    monkeypatch.setattr(config,'load_adapter_settings',lambda root:AdapterSettings(root,five_settings))
    seen=[]
    def start(app,**kwargs):
        seen.append(kwargs)
        assert not app.state.runs.runs
    monkeypatch.setattr(uvicorn,'run',start)
    assert main(['--app-root',str(five_root),'--check'])==0 and not seen
    assert main(['--app-root',str(five_root),'--port','7312'])==0
    assert seen[0]['host']=='127.0.0.1' and seen[0]['port']==7312 and seen[0]['workers']==1
    assert seen[0]['access_log'] is False and seen[0]['reload'] is False


@pytest.mark.parametrize('kind',['malformed','hardlink','output_missing'])
def test_filesystem_readiness_blocks_dispatch(five_root,five_settings,tmp_path,kind):
    import os
    if kind=='malformed': (five_root/SOURCE).write_bytes(b'invalid')
    elif kind=='hardlink': os.link(five_root/SOURCE,tmp_path/'alias.json')
    else: (five_root/REPORTS).rmdir()
    app,closed=app_for(five_root,five_settings)
    async def check():
        async with client_for(app,five_settings) as c:
            metadata=(await c.get('/v1/metadata')).json()
            assert not metadata['readiness']['ready']
            assert (await c.post('/v1/runs',json=envelope(app))).status_code==503
    asyncio.run(check())
    assert not closed
