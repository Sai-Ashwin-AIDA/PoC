"""Safe local prerequisite probe. Never emits settings values or secret hashes."""
import json
import os
from unittest.mock import patch
from dotenv import dotenv_values
from local_service_agent.five_tool_config import load_settings
from local_service_agent.five_tool_http_config import AdapterSettings
from record import ROOT, HERE, write


def denied(*args, **kwargs):
    raise AssertionError('Network forbidden during local configuration probe')


with patch('socket.socket.connect', denied), patch('socket.create_connection', denied):
    settings = load_settings(ROOT/'local-service-agent')
    adapter = AdapterSettings(ROOT/'local-service-agent', settings)
    token_valid = True
    try:
        adapter.require_token()
    except ValueError:
        token_valid = False
    ready = adapter.readiness()
    api = {**dotenv_values(ROOT/'apps/api/.env', interpolate=False), **os.environ}
    raw = api.get('SECMATE_TARGET_ALLOWED_DESTINATIONS', '')
    try:
        approved = json.loads(raw)
        approval_valid_json = isinstance(approved, list)
        service_origin_present = approval_valid_json and 'http://127.0.0.1:7312' in approved
    except (TypeError, ValueError):
        approval_valid_json, service_origin_present = False, False
    result = dict(adapter_token_present=bool(settings.adapter_token.get_secret_value()),
                  adapter_token_valid_and_different_from_provider=token_valid,
                  adapter_token_distinct_from_other_adapters='operator attestation required; other private configurations not read',
                  provider_key_present=bool(settings.api_key.get_secret_value()),
                  fixed_model_matches=settings.model=='nvidia/nemotron-3.5-super-vl:free',
                  consent_configured=settings.consent, tracing_disabled=not settings.tracing,
                  local_readiness=ready.model_dump(mode='json'),
                  api_destination_list_is_json_array=approval_valid_json,
                  service_origin_present_in_effective_file_configuration=service_origin_present,
                  running_api_approval='unverified; immutable startup policy may differ',
                  private_files_written=False,private_values_or_hashes_saved=False,
                  provider_constructions=0,provider_requests=0,target_runs=0)
    write(HERE/'configuration-prerequisites.json', result)
    print(json.dumps(result))
