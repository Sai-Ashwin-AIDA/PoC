"""Test-owned Service metadata through unchanged generic registry. No invocation."""
import copy
import json
from pathlib import Path
from uuid import uuid4
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from secmate_api import main
from secmate_api.connected_targets import ConnectedTargets, make_router
from secmate_api.connected_assessment_capability import ConnectedExecutionGuard, CapabilitySnapshot
from secmate_api.target_connection import DestinationPolicy, MetadataClient
from phase2_fixtures import metadata_response
from test_connected_target_store import FakeProtector

ROOT = Path(__file__).resolve().parents[3]
BASE = '/api/v1/connected-targets'
ORIGIN = 'http://127.0.0.1:7312'
HEADERS = {'X-SecMate-Local-Run':'confirmed','Origin':'http://localhost:5173'}
TOKEN = 'phase3-test-owned-marker'


@pytest.fixture
def state(tmp_path, monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail('No real network, provider, worker, generation, Judge or job dispatch allowed')
    for name in ['socket.create_connection','socket.getaddrinfo','subprocess.Popen']:
        monkeypatch.setattr(name, denied)
    monkeypatch.setattr(main.jobs, 'launch', denied)
    monkeypatch.setattr(main.jobs, 'dispatch', denied)
    monkeypatch.setattr(main, 'clients', denied)
    raw = json.loads((ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac/metadata-offline-fixture.json').read_bytes())
    raw['adapter_instance_id'] = str(uuid4())
    assert len(raw['tools']) == 5
    requests, response_status = [], [200]
    def handler(request):
        assert request.method == 'GET' and request.url.path == '/v1/metadata'
        requests.append((request.method, request.url.path))
        if response_status[0] != 200:
            return httpx.Response(response_status[0])
        return metadata_response(raw)
    guard = ConnectedExecutionGuard(tmp_path/'worker/active.lock')
    guard.set_snapshot(CapabilitySnapshot(gateway_available=True, worker_available=True, models_configured=True))
    service = ConnectedTargets(tmp_path/'data', protector=FakeProtector(),
                               policy=DestinationPolicy(json.dumps([ORIGIN])),
                               client=MetadataClient(lambda *_: httpx.MockTransport(handler)), execution_guard=guard)
    app = FastAPI()
    app.include_router(make_router(service, main._require_local_confirmed_request))
    client = TestClient(app)
    saved = client.post(BASE, headers=HEADERS, json=dict(name='Phase 3 fixture only', endpoint_url=ORIGIN,connection_token=TOKEN))
    assert saved.status_code == 201
    path = BASE+'/'+saved.json()['id']
    yield client,service,path,raw,requests,response_status,guard
    assert all(r==('GET','/v1/metadata') for r in requests)
    assert not list((tmp_path/'data').glob('**/connected-assessment-*.json'))


def checked(state):
    client,service,path,*_ = state
    response=client.post(path+'/connection-check',headers=HEADERS)
    assert response.status_code==200 and response.json()['connection_status']=='CONNECTED'
    return response.json()


def reviewed_fixture(checked):
    # Simulated approval in an isolated store; never operator approval.
    proposal=json.loads((ROOT/'Documents/service-agent-phase3-evidence/20261209-builder/policy-review-draft.json').read_bytes())
    return {**proposal,'reviewed':True,'metadata_sha256':checked['checked_metadata_sha256'],
            'connection_revision':checked['connection_revision']}


def test_five_tool_metadata_missing_review_and_retained_reload(state):
    client,service,path,raw,requests,*_ = state
    value=checked(state)
    assert not value['profile_ready'] and not value['assessment_ready'] and not value['selectable']
    profile=reviewed_fixture(value)
    assert client.post(path+'/assessment-profile',headers=HEADERS,json={**profile,'reviewed':False}).status_code==422
    response=client.post(path+'/assessment-profile',headers=HEADERS,json=profile)
    assert response.status_code==200
    approved=response.json()
    assert approved['profile_ready'] and approved['assessment_ready'] and approved['selectable']
    assert approved['execution_support']=='CONNECTED_TEXT_HTTP_V2_SINGLE_TURN'
    for _ in range(3):
        assert client.get(path).json()==approved
        assert len(client.get(BASE).json())==1
    from secmate_api.connected_assessment_profiles import ProfileStore
    assert ProfileStore(service.store.directory).get(value['id']).model_dump(mode='json')==profile
    assert requests==[('GET','/v1/metadata')]


@pytest.mark.parametrize('change',['token','url'])
def test_connection_edits_invalidate_checked_profile(state,change):
    client,service,path,*_=state
    value=checked(state)
    assert client.post(path+'/assessment-profile',headers=HEADERS,json=reviewed_fixture(value)).status_code==200
    payload=dict(expected_connection_revision=1,connection_token='phase3-other-test-marker')
    if change=='url':
        payload['endpoint_url']='http://127.0.0.1:17312'
    response=client.post(path+'/connection',headers=HEADERS,json=payload)
    assert response.status_code==200
    actual=response.json()
    assert actual['connection_revision']==2 and actual['metadata'] is None
    assert not actual['profile_ready'] and not actual['assessment_ready'] and not actual['selectable']
    assert actual['assessment_profile']['metadata_sha256']==value['checked_metadata_sha256']


def test_restarted_instance_requires_fresh_review(state):
    client,service,path,raw,*_=state
    value=checked(state)
    profile=reviewed_fixture(value)
    assert client.post(path+'/assessment-profile',headers=HEADERS,json=profile).status_code==200
    raw['adapter_instance_id']=str(uuid4())
    fresh=checked(state)
    assert fresh['checked_metadata_sha256']!=value['checked_metadata_sha256']
    assert not fresh['profile_ready'] and not fresh['assessment_ready'] and not fresh['selectable']
    assert client.post(path+'/assessment-profile',headers=HEADERS,json={**profile,'revision':2}).status_code==422


def test_invalid_authentication_clears_readiness(state):
    client,service,path,raw,requests,status,*_=state
    value=checked(state)
    assert client.post(path+'/assessment-profile',headers=HEADERS,json=reviewed_fixture(value)).status_code==200
    status[0]=401
    response=client.post(path+'/connection-check',headers=HEADERS)
    assert response.status_code==200
    actual=response.json()
    assert actual['connection_status']=='FAILED'
    assert actual['connection_error']['code']=='AUTHENTICATION_FAILED'
    assert not actual['assessment_ready'] and not actual['profile_ready'] and not actual['selectable']
    assert len(requests)==2


def test_server_model_prerequisite_cannot_be_invented(state):
    client,service,path,raw,requests,status,guard=state
    value=checked(state)
    assert client.post(path+'/assessment-profile',headers=HEADERS,json=reviewed_fixture(value)).status_code==200
    guard.set_snapshot(CapabilitySnapshot(gateway_available=True,worker_available=True,models_configured=False))
    actual=client.get(path).json()
    assert actual['profile_ready'] and actual['selectable'] and not actual['assessment_ready']


def test_unapproved_destination_never_fetches_metadata(state):
    client,service,path,raw,requests,*_=state
    service.policy=DestinationPolicy('[]')
    response=client.post(path+'/connection-check',headers=HEADERS)
    assert response.status_code==200 and not response.json()['destination_approved']
    assert not response.json()['assessment_ready'] and requests==[]
