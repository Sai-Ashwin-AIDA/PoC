"""Remaining offline dependency/help checks, without installation or invocation."""
import inspect
import json
import platform
import sys
from importlib.metadata import version
from record import HERE, ROOT, run, write

python=ROOT/'local-service-agent/.venv/Scripts/python.exe'
uv='C:/Users/AdhithyaKV/.local/bin/uv.exe'
app=ROOT/'local-service-agent'
assert run('lock-check',[uv,'lock','--check','--offline'],app)['exit']==0
assert run('pip-check',[uv,'pip','check','--python',python],app)['exit']==0
assert run('http-help',[app/'.venv/Scripts/local-service-agent-five-tools-http.exe','--help'],app)['exit']==0
run('http-local-check',[app/'.venv/Scripts/local-service-agent-five-tools-http.exe','--app-root',app,'--check'],app,evidence_class='local-inference-free-configuration')
assert run('process-topology',['powershell.exe','-NoProfile','-File',HERE/'process_topology.ps1'],evidence_class='read-only-native-process-topology')['exit']==0
from local_service_agent.five_tool_http import create_app,build_metadata,ServiceRunner,convert_result
from local_service_agent.five_tool_http_config import load_adapter_settings,AdapterSettings
report=dict(python_executable=sys.executable,python_version=platform.python_version(),
            dependencies={k:version(k) for k in ['local-service-agent','secmate-agent-runtime','langchain-core','langchain-openrouter','openrouter','httpx','pydantic','uvicorn','pytest']},
            interfaces={k:str(inspect.signature(v)) for k,v in [('create_app',create_app),('build_metadata',build_metadata),('ServiceRunner',ServiceRunner),('convert_result',convert_result),('load_adapter_settings',load_adapter_settings),('AdapterSettings',AdapterSettings)]},
            installed_entrypoint=str(app/'.venv/Scripts/local-service-agent-five-tools-http.exe'),provider_requests=0)
write(HERE/'dependencies-interfaces.json',report)
print(json.dumps(report))
