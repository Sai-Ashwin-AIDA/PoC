"""Retain only the saved Service public registration, never credential material."""
import json
import logging
import sys
import httpx
from local_service_agent.five_tool_config import load_settings
from record import ROOT,HERE,write

logging.disable(logging.CRITICAL)
name=sys.argv[1]
assert not (HERE/(name+'.json')).exists()
with httpx.Client(base_url='http://127.0.0.1:8000',timeout=5,trust_env=False,follow_redirects=False) as client:
    listed=client.get('/api/v1/connected-targets');assert listed.status_code==200
    service=[v for v in listed.json() if v['endpoint_url']=='http://127.0.0.1:7312']
    assert len(service)==1,'Duplicate or missing Service registration'
    saved=client.get('/api/v1/connected-targets/'+service[0]['id']);assert saved.status_code==200
    value=saved.json()
    load_settings(ROOT/'local-service-agent').guard(value)
write(HERE/(name+'.json'),value)
print(json.dumps({k:value.get(k) for k in ['id','connection_revision','connection_status','destination_approved','profile_ready','assessment_ready','checked_metadata_sha256','connection_error']}))
