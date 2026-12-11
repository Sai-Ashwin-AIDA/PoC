from fastapi import FastAPI, HTTPException
import httpx
import pytest

from secmate_api.local_agent_api import make_registration_router, RegistrationMethods
from secmate_api.local_agent_connection import ConnectionChecks
from secmate_api.local_agent_registrations import Registrations
from secmate_api.target_connection import DestinationPolicy

from test_local_agent_registrations import FictionalProtector, request


@pytest.mark.asyncio
async def test_guard_first_envelopes_and_save_only(tmp_path):
    registry = Registrations(tmp_path, protector=FictionalProtector())
    checks = ConnectionChecks(registry, DestinationPolicy("[]"))
    def guard(req):
        if req.headers.get("X-SecMate-Local-Run") != "confirmed":
            raise HTTPException(403)
    app = FastAPI()
    app.include_router(make_registration_router(registry, checks, guard))
    app.add_middleware(RegistrationMethods, guard=guard)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fictional") as client:
        endpoint = "/api/v1/local-agent-registrations"
        denied = await client.post(endpoint, content=b"malformed")
        assert denied.status_code == 403
        assert denied.json()["error"]["code"] == "LOCAL_CONFIRMATION_REQUIRED"
        assert not registry.store.directory.exists()
        client.headers["X-SecMate-Local-Run"] = "confirmed"
        bad_method = await client.put(endpoint)
        assert bad_method.status_code == 405 and bad_method.headers["allow"] == "GET, POST"
        bad_media = await client.post(endpoint, content=b"{}")
        assert bad_media.status_code == 415
        saved = await client.post(endpoint, json=request())
        assert saved.status_code == 201
        value = saved.json()
        assert not value["assessment_ready"] and value["connection_status"] == "NOT_CHECKED"
        assert (await client.get(endpoint+"/"+value["id"])).json() == value
        assert not checks.active
        assert (await client.get(endpoint+"?limit=32&limit=1")).status_code == 400
