import httpx
import httpcore
import pytest

from secmate_api.local_agent_connection import MetadataClient
from secmate_api.local_agent_contracts import Schemas
from secmate_api.target_connection import CheckFailure, DestinationPolicy


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,code", [
    (httpx.ConnectError, "CONNECTION_UNREACHABLE"),
    (httpx.ReadError, "CONNECTION_UNREACHABLE"),
    (httpx.ConnectTimeout, "CONNECTION_TIMEOUT"),
    (httpcore.ConnectError, "CONNECTION_UNREACHABLE"),
    (httpcore.ReadError, "CONNECTION_UNREACHABLE"),
    (httpcore.ConnectTimeout, "CONNECTION_TIMEOUT"),
])
async def test_metadata_transport_failure_is_not_invalid_metadata(failure, code):
    attempts = []
    async def respond(request):
        attempts.append((request.method, request.url.path))
        raise failure("Fictional private transport detail must not escape")
    client = MetadataClient(Schemas(), transport_factory=lambda *_: httpx.MockTransport(respond))
    destination = DestinationPolicy('["http://127.0.0.1:17310"]').authorize("http://127.0.0.1:17310")
    with pytest.raises(CheckFailure) as caught:
        await client.check(destination, "127.0.0.1", "fictional-token")
    assert caught.value.code == code
    assert attempts == [("GET", "/local-agent/v1/metadata")]
