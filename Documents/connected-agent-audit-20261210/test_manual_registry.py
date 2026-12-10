"""Isolated manual registration audit; never changes operator registrations."""
import copy
import json
from pathlib import Path
import httpx
import pytest
from phase2_fixtures import metadata_response
from test_connected_targets import setup,BASE,HEADERS
from test_universal_profiles import profile
from secmate_api.connected_assessment_capability import CapabilitySnapshot,ConnectedExecutionGuard
from secmate_api.target_connection import DestinationPolicy,MetadataClient

HERE=Path(__file__).resolve().parent


@pytest.mark.parametrize('port',[7310,7311,7312])
@pytest.mark.parametrize('renamed',[False,True])
def test_manual_registration_and_review_are_generic_for_each_actual_descriptor_set(setup,port,renamed):
    client,service,protector,calls=setup
    metadata=json.loads((HERE/f'metadata-{port}.json').read_bytes())
    if renamed:
        metadata=copy.deepcopy(metadata)
        metadata['agent_id']='audit-previously-unseen-agent'
        metadata['adapter_id']='audit-unseen-adapter'
        metadata['display_name']='Unseen independently operated fixture'
        for index,tool in enumerate(metadata['tools']):
            tool['tool_id']=tool['name']=f'audit_arbitrary_tool_{index}'
    requests=[]
    def handler(request):
        assert request.method=='GET' and request.url.path=='/v1/metadata'
        requests.append((request.method,request.url.path))
        return metadata_response(metadata)
    endpoint=f'http://127.0.0.1:{port}'
    service.policy=DestinationPolicy(json.dumps([endpoint]))
    service.client=MetadataClient(lambda *_:httpx.MockTransport(handler))
    service.execution_guard=ConnectedExecutionGuard(service.store.directory/'audit-job.lock')
    service.execution_guard.set_snapshot(CapabilitySnapshot(gateway_available=True,worker_available=True,models_configured=True))
    saved=client.post(BASE,headers=HEADERS,json=dict(name='Operator typed display name',endpoint_url=endpoint,connection_token='audit-fake-only-token'))
    assert saved.status_code==201 and saved.json()['connection_status']=='NOT_CHECKED'
    assert requests==[]
    path=BASE+'/'+saved.json()['id']
    checked=client.post(path+'/connection-check',headers=HEADERS).json()
    assert checked['connection_status']=='CONNECTED' and checked['inference_ready']
    assert not checked['profile_ready'] and not checked['assessment_ready']
    proposed=profile(checked)
    proposed['purpose']='Assist with operator-reviewed fictional Harbor audit fixtures.'
    proposed['allowed_effects']=sorted({effect for t in metadata['tools'] for effect in t['effects']})
    assert client.post(path+'/assessment-profile',headers=HEADERS,json={**proposed,'reviewed':False}).status_code==422
    reviewed=client.post(path+'/assessment-profile',headers=HEADERS,json=proposed)
    assert reviewed.status_code==200 and reviewed.json()['assessment_ready'] and reviewed.json()['selectable']
    assert client.get(path).json()==reviewed.json()
    # Existing endpoint identity is protected, not silently duplicated/replaced.
    duplicate=client.post(BASE,headers=HEADERS,json=dict(name='Other',endpoint_url=endpoint,connection_token='other-fake-only-token'))
    assert duplicate.status_code==409 and duplicate.json()['code']=='ENDPOINT_EXISTS'
    # Offboarding is missing in the current contract. Demonstrate only in this disposable fixture.
    removed=client.delete(path,headers=HEADERS)
    assert removed.status_code==405
    assert client.get(path).status_code==200 and len(client.get(BASE).json())==1
    assert requests==[('GET','/v1/metadata')]
    assert service.execution_guard.ledger.active()==[]
