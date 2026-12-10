"""Public GETs and read-only SQLite counts only; no credentials or model probes."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import httpx
from dotenv import dotenv_values
from record import HERE, ROOT, write

name = sys.argv[1]
target = HERE/(name+'.json')
assert not target.exists()
requests, results = [], {}
with httpx.Client(base_url='http://127.0.0.1:8000', timeout=10, trust_env=False, follow_redirects=False) as client:
    for key, path in [('registrations','/api/v1/connected-targets'),('capabilities','/api/v1/connected-assessments/capabilities')]:
        response=client.get(path)
        requests.append(dict(method='GET',path=path,status=response.status_code))
        if response.status_code!=200:
            results[key]=dict(unavailable=True,status=response.status_code)
            continue
        value=response.json()
        if key=='registrations':
            results[key]=[{k: v.get(k) for k in ['id','name','endpoint_url','connection_revision','connection_status','last_checked_at',
                          'destination_approved','profile_ready','assessment_ready','selectable','execution_support',
                          'checked_metadata_sha256']} for v in value]
            results['service_registration_ids']=[v['id'] for v in value if v['endpoint_url']=='http://127.0.0.1:7312']
        else:
            results[key]=value
api={**dotenv_values(ROOT/'apps/api/.env',interpolate=False),**os.environ}
data_root=Path(api.get('SECMATE_API_DATA_ROOT') or ROOT/'apps/api/data').resolve()
databases=[]
for path in sorted(data_root.rglob('*.sqlite3')):
    if 'connected-targets' in path.parts:
        continue  # Do not fingerprint/read credential ciphertext.
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=1) as connection:
        connection.execute('BEGIN')
        tables=[r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        counts={t:connection.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables}
        item=dict(path=str(path.relative_to(ROOT)).replace('\\','/'),table_counts=counts)
        if 'jobs' in tables:
            item['jobs']=[dict(job_id=r[0],run_id=r[1],state=r[2]) for r in connection.execute('SELECT job_id,run_id,state FROM jobs ORDER BY job_id')]
            item['active_jobs']=[v for v in item['jobs'] if v['state'] in {'PREPARED','QUEUED','STARTING','RUNNING','RESULT_READY','PUBLISHING','RECONCILING','UNCERTAIN'}]
        if 'runs' in tables:
            columns={r[1] for r in connection.execute('PRAGMA table_info(runs)')}
            if 'payload' in columns:
                safe=[]
                for row in connection.execute('SELECT payload FROM runs'):
                    value=json.loads(row[0])
                    safe.append({k:value.get(k) for k in ['run_id','status','registration_id','generation_attempts','judge_attempts','transport_disposition','target_submission_id']})
                item['run_summary']=sorted(safe,key=lambda v:str(v['run_id']))
        databases.append(item)
result=dict(public_gets=requests,**results,read_only_database_snapshots=databases,
            private_files_written=False,mutating_http_requests=0,target_requests=0,provider_requests=0)
write(target,result)
print(json.dumps(dict(evidence=str(target),public_gets=requests,service_registration_ids=results.get('service_registration_ids'),
                     database_count=len(databases),active_jobs=[v for db in databases for v in db.get('active_jobs',[])])))
