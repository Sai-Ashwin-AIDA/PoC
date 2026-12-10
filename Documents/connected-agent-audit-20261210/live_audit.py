"""GET-only three-agent audit using existing protected credentials; no check persistence."""
import asyncio
import datetime as dt
import json
import logging
from pathlib import Path
import sqlite3
import sys
import httpx
from secmate_api.config import DATA_ROOT
from secmate_api.connected_target_store import RegistryStore
from secmate_api.connection_secrets import WindowsDPAPI
from secmate_api.target_connection import DestinationPolicy, MetadataClient, BoundedResolver, admit_address, CheckFailure
from record import HERE,ROOT,write

logging.disable(logging.CRITICAL)


def execution_snapshot():
    out=[]
    for p in sorted(DATA_ROOT.rglob('*.sqlite3')):
        if 'connected-targets' in p.parts:continue
        with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=1) as c:
            c.execute('BEGIN')
            tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            row=dict(path=str(p.relative_to(ROOT)).replace('\\','/'),counts={t:c.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables})
            if 'jobs' in tables:
                row['jobs']=[dict(job_id=v[0],run_id=v[1],state=v[2]) for v in c.execute('SELECT job_id,run_id,state FROM jobs ORDER BY job_id')]
                row['active_jobs']=[v for v in row['jobs'] if v['state'] in {'PREPARED','QUEUED','STARTING','RUNNING','RESULT_READY','PUBLISHING','RECONCILING','UNCERTAIN'}]
            if 'runs' in tables:
                fields={v[1] for v in c.execute('PRAGMA table_info(runs)')}
                if 'payload' in fields:
                    values=[]
                    for entry in c.execute('SELECT payload FROM runs'):
                        v=json.loads(entry[0]);values.append({k:v.get(k) for k in ['run_id','registration_id','target_name','status','final_status','judge_status','transport_disposition','capture_sha256']})
                    row['runs']=sorted(values,key=lambda v:str(v['run_id']))
            out.append(row)
    return out


async def main():
    name=sys.argv[1]
    assert not (HERE/(name+'.json')).exists()
    before=execution_snapshot()
    with httpx.Client(timeout=5,trust_env=False,follow_redirects=False) as c:
        response=c.get('http://127.0.0.1:8000/api/v1/connected-targets');assert response.status_code==200
        registrations=response.json()
        capability=c.get('http://127.0.0.1:8000/api/v1/connected-assessments/capabilities');assert capability.status_code==200
        supported=capability.json()
    origins={r['endpoint_url'] for r in registrations if r['destination_approved']}
    policy=DestinationPolicy(json.dumps(sorted(origins)))
    store=RegistryStore(DATA_ROOT);protector=WindowsDPAPI();client=MetadataClient();results=[]
    for port in [7310,7311,7312]:
        endpoint=f'http://127.0.0.1:{port}'
        row=next((r for r in registrations if r['endpoint_url']==endpoint),None)
        if row is None:
            results.append(dict(endpoint=endpoint,registered=False,reachable='not checked; no saved credential'))
            continue
        token=None
        try:
            material=store.read_check_material(row['id'])
            destination=policy.authorize(endpoint);assert destination is not None
            address=await admit_address(destination,BoundedResolver())
            token=protector.unprotect(material.ciphertext).decode('ascii')
            metadata=await client.check(destination,address,token)
            assert metadata.contract_version=='secmate-agent-http-v2'
            current=metadata.model_dump(mode='json')
            assert token not in json.dumps(current)
            write(HERE/f'metadata-{port}.json',current)
            result=dict(endpoint=endpoint,registration_id=row['id'],name=row['name'],registered=True,reachable=True,
                        live_metadata_contract=metadata.contract_version,agent_id=metadata.agent_id,
                        current_instance=metadata.adapter_instance_id,current_metadata_sha256=metadata.metadata_sha256,
                        tool_count=len(metadata.tools),tools=[v.tool_id for v in metadata.tools],local_inference_configuration_ready=metadata.readiness.ready,
                        saved_connection_status=row['connection_status'],connection_revision=row['connection_revision'],
                        profile_ready=row['profile_ready'],assessment_ready=row['assessment_ready'],selectable=row['selectable'],
                        saved_checked_digest=row['checked_metadata_sha256'],current_digest_matches_saved_check=row['checked_metadata_sha256']==metadata.metadata_sha256,
                        saved_profile_revision=(row.get('assessment_profile') or {}).get('revision'),
                        blocking_reason=row.get('readiness_reason'),metadata_only=True,stored_registration_updated=False)
        except CheckFailure as error:
            result=dict(endpoint=endpoint,registration_id=row['id'],registered=True,reachable=False,safe_error_code=error.code)
        finally:
            token=None
        results.append(result)
    after=execution_snapshot();assert before==after,'Concurrent execution-store change; no no-submission claim'
    baseline_pair=next(v for v in supported['pairs'] if v['attack_profile_id']=='base64-v1' and v['vulnerability_profile_id']=='DirectPromptInjection:direct_user_instruction')
    value=dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),agents=results,supported_baseline_pair=baseline_pair,
               execution_before=before,execution_after=after,no_execution_delta=True,metadata_gets_only=True,
               registry_checks_or_profiles_written=False,registrations_created_or_removed=0,provider_inference_requests=0,target_invocations=0,
               credential_handling='Existing current-user DPAPI recovery used only in memory by the same pinned metadata client. No token/ciphertext/value hashes retained; other adapters private files not read.')
    write(HERE/(name+'.json'),value)
    print(json.dumps(dict(agents=results,no_execution_delta=True,provider_inference_requests=0)))


if __name__=='__main__':asyncio.run(main())
