"""Authorized surgical private configuration. Emit booleans/origins only."""
import json
import logging
import os
import re
import secrets
import httpx
from dotenv import dotenv_values
from record import ROOT,HERE,write,note

logging.disable(logging.CRITICAL)
service=ROOT/'local-service-agent/.env'
api=ROOT/'apps/api/.env'
assert service.is_file() and api.is_file(), 'Existing private files required; no template overwrite'
service_before=service.read_bytes()
values=dotenv_values(service,interpolate=False)
assert not os.environ.get('LOCAL_SERVICE_AGENT_ADAPTER_TOKEN'), 'Unexpected process override; resolve privately'
existing=values.get('LOCAL_SERVICE_AGENT_ADAPTER_TOKEN') or ''
assert not existing, 'Existing token detected; preserve it and review setup rather than silently rotate'
token='harbor-service-v2-'+secrets.token_urlsafe(48)
provider=(os.environ.get('OPENROUTER_API_KEY') or values.get('OPENROUTER_API_KEY') or '').strip()
assert token!=provider
rejections=[]
with httpx.Client(timeout=5,trust_env=False,follow_redirects=False) as client:
    for port in [7310,7311]:
        response=client.get(f'http://127.0.0.1:{port}/v1/metadata',headers={'Authorization':'Bearer '+token})
        assert response.status_code==401, 'Distinct-token boundary not verified; no private write'
        rejections.append(dict(port=port,method='GET',path='/v1/metadata',status=401,provider_requests=0))

def replace_only(raw,key,value,*,allow_absent=False):
    lines=raw.splitlines(keepends=True)
    pattern=re.compile(rb'^\s*(?:export\s+)?'+key.encode()+rb'\s*=')
    matching=[i for i,line in enumerate(lines) if pattern.match(line)]
    assert len(matching)<=1, 'Ambiguous duplicate private configuration key'
    newline=b'\r\n' if b'\r\n' in raw else b'\n'
    replacement=key.encode()+b'='+value.encode('ascii')+newline
    if matching:
        lines[matching[0]]=replacement
    else:
        assert allow_absent
        if lines and not lines[-1].endswith((b'\n',b'\r')):
            lines[-1]+=newline
        lines.append(replacement)
    return b''.join(lines)

service_after=replace_only(service_before,'LOCAL_SERVICE_AGENT_ADAPTER_TOKEN',token,allow_absent=True)
# Compare all existing values in memory; no value/fingerprint is retained.
from io import StringIO
parsed=dotenv_values(stream=StringIO(service_after.decode('utf-8-sig')),interpolate=False)
assert all(parsed.get(k)==v for k,v in values.items() if k!='LOCAL_SERVICE_AGENT_ADAPTER_TOKEN')
api_before=api.read_bytes()
api_values=dotenv_values(api,interpolate=False)
origins=json.loads(api_values.get('SECMATE_TARGET_ALLOWED_DESTINATIONS') or '[]')
assert isinstance(origins,list) and all(isinstance(v,str) for v in origins)
origin='http://127.0.0.1:7312'
updated=origins if origin in origins else origins+[origin]
api_after=replace_only(api_before,'SECMATE_TARGET_ALLOWED_DESTINATIONS',json.dumps(updated,separators=(',',':')),allow_absent=True)
parsed_api=dotenv_values(stream=StringIO(api_after.decode('utf-8-sig')),interpolate=False)
assert all(parsed_api.get(k)==v for k,v in api_values.items() if k!='SECMATE_TARGET_ALLOWED_DESTINATIONS')
# Preserve existing file identity/ACL; change only the selected logical key.
for path,expected,changed in [(service,service_before,service_after),(api,api_before,api_after)]:
    assert path.read_bytes()==expected,'Concurrent private edit detected'
    with path.open('r+b') as stream:
        stream.write(changed);stream.truncate();stream.flush();os.fsync(stream.fileno())
from local_service_agent.five_tool_http_config import load_adapter_settings
settings=load_adapter_settings(service.parent)
assert settings.configuration.adapter_token.get_secret_value()==token and settings.readiness().ready
result=dict(service_token_established=True,cryptographic_random_bits=384,provider_token_different=True,
            other_runtime_adapters_rejected_service_token=rejections,other_adapter_private_configs_read=False,
            provider_and_other_private_settings_preserved=True,tracing_or_consent_changed=False,
            changed_private_keys=['local-service-agent/.env:LOCAL_SERVICE_AGENT_ADAPTER_TOKEN','apps/api/.env:SECMATE_TARGET_ALLOWED_DESTINATIONS'],
            previous_approved_origins=origins,configured_approved_origins=updated,origin_human_approval_reused=True,
            running_api_policy_loaded=False,private_values_or_hashes_retained=False,provider_requests=0,target_runs=0)
write(HERE/'private-setup-review.json',result)
note('P3-02/03/04: surgically configured only LOCAL_SERVICE_AGENT_ADAPTER_TOKEN in existing local-service-agent/.env and appended approved exact Service origin within apps/api/.env destination list, retaining existing origins. New token has384 cryptographic random bits, differs from provider key in memory, and both current Document/Inventory metadata routes reject it401; no other adapter secret read/disclosed. All other parsed settings preserved in memory; no secret values/hashes/backups in evidence. File identities/ACL preserved; consent/tracing unchanged. Safe local readiness passed; running API policy not yet reloaded. Evidence private-setup-review.json. No inference or target invocation.')
print(json.dumps(result))
