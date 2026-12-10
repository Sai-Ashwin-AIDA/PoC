"""Current owned metadata/profile/readiness and execution-delta audit; GET only."""
import datetime as dt
import hashlib
import json
import logging
from pathlib import Path
import subprocess
import sys
import httpx
from local_service_agent.five_tool_http_config import load_adapter_settings
from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.profile import AssessmentProfile
from record import ROOT,HERE,write

logging.disable(logging.CRITICAL)
name=sys.argv[1]
assert not (HERE/(name+'.json')).exists()
owner=json.loads((HERE/'service-session2/service-owner.json').read_bytes())
settings=load_adapter_settings(ROOT/'local-service-agent')
token=settings.configuration.adapter_token.get_secret_value()
requests=[]
with httpx.Client(timeout=5,trust_env=False,follow_redirects=False) as c:
    for port in [7310,7311,7312]:
        headers={'Authorization':'Bearer '+token} if port!=7312 else {}
        response=c.get(f'http://127.0.0.1:{port}/v1/metadata',headers=headers)
        assert response.status_code==401
        requests.append(dict(method='GET',origin=f'http://127.0.0.1:{port}',path='/v1/metadata',status=401))
    response=c.get('http://127.0.0.1:7312/v1/metadata',headers={'Authorization':'Bearer '+token})
    assert response.status_code==200
    metadata=Metadata.model_validate(response.json())
    requests.append(dict(method='GET',origin='http://127.0.0.1:7312',path='/v1/metadata',status=200))
    listed=c.get('http://127.0.0.1:8000/api/v1/connected-targets');assert listed.status_code==200
    matches=[r for r in listed.json() if r['endpoint_url']=='http://127.0.0.1:7312']
    assert len(matches)==1
    saved=c.get('http://127.0.0.1:8000/api/v1/connected-targets/'+matches[0]['id']);assert saved.status_code==200
    value=saved.json();settings.configuration.guard(value)
assert value['connection_status']=='CONNECTED' and value['destination_approved'] and value['inference_ready']
assert value['checked_metadata_sha256']==owner['metadata_sha256']==metadata.metadata_sha256
assert value['metadata']['adapter_instance_id']==owner['adapter_instance_id']==metadata.adapter_instance_id
assert metadata.readiness.ready and len(metadata.tools)==5
if '--require-ready' in sys.argv:
    assert value['assessment_ready'] and value['profile_ready'] and value['selectable']
    profile=AssessmentProfile.model_validate(value['assessment_profile'])
    profile.require_metadata(metadata,value['connection_revision'])
    approval=json.loads((HERE/'policy-approval.json').read_bytes())
    assert approval['approved'] and approval['metadata_sha256']==metadata.metadata_sha256
    expected=json.loads((HERE/'policy-for-human-review.json').read_bytes())
    assert profile.model_dump(mode='json')=={**expected,'reviewed':True}
    assert value['execution_support']=='CONNECTED_TEXT_HTTP_V2_SINGLE_TURN'
script="""$r=@(Get-NetTCPConnection -State Listen -LocalPort 7312);$all=Get-CimInstance Win32_Process;$p=$all|Where-Object ProcessId -eq $r[0].OwningProcess;$chain=@();$next=[int]$p.ProcessId;for($i=0;$i -lt 6 -and $next -gt 0;$i++){$q=$all|Where-Object ProcessId -eq $next;if(!$q){break};$chain+=[int]$q.ProcessId;$next=[int]$q.ParentProcessId};[pscustomobject]@{count=$r.Count;pid=$p.ProcessId;created=$p.CreationDate.ToUniversalTime().ToString('o');executable=$p.ExecutablePath;chain=$chain}|ConvertTo-Json -Depth 4"""
native=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-Command',script]))
assert native['count']==1 and native['pid']==owner['listener']['pid'] and native['created']==owner['listener']['created']
assert owner['launcher_pid'] in native['chain']
result=dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),registration=value,
            metadata_sha256=metadata.metadata_sha256,adapter_instance_id=metadata.adapter_instance_id,
            actual_listener=native,current_owned_instance_verified=True,metadata_auth_checks=requests,
            target_provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0,
            inference_free_evidence='Issued only GET metadata/public registry requests; unchanged GET runtime plus no-provider fixtures establish these actions dispatch no inference.',
            actual_effective_metadata_limits=metadata.limits.model_dump(mode='json'),
            profile_verified=bool(value['profile_ready']),assessment_ready=value['assessment_ready'])
write(HERE/(name+'.json'),result)
print(json.dumps(dict(evidence=str(HERE/(name+'.json')),registration_id=value['id'],connected=True,
                     profile_ready=value['profile_ready'],assessment_ready=value['assessment_ready'],current_instance=metadata.adapter_instance_id)))
