import pytest
from pydantic import ValidationError

from secmate_api.connected_target_contracts import CreateTarget, ReplaceConnection
from secmate_api.target_connection import DestinationPolicy, normalize_base_url


def test_create_secret_and_replace_examples():
    request = CreateTarget(name=" Harbor ", endpoint_url="http://127.0.0.1:7310", connection_token="fake-private-token")
    assert request.name == "Harbor"
    assert "fake-private-token" not in repr(request)
    assert "fake-private-token" not in request.model_dump_json()
    assert ReplaceConnection(expected_connection_revision=1, connection_token="replacement").connection_token


@pytest.mark.parametrize("changes", [
    {"name": ""}, {"name": " "}, {"name": "x" * 101}, {"name": "\ud800"},
    {"connection_token": ""}, {"connection_token": None}, {"connection_token": 1},
    {"connection_token": "a b"}, {"connection_token": "x" * 4097},
    {"connection_token": "\ud800"}, {"endpoint_url": "x" * 2049},
    {"extra": "marker"}, {"description": "x" * 1001},
])
def test_invalid_create(changes):
    with pytest.raises(ValidationError):
        CreateTarget.model_validate(dict(name="Harbor", endpoint_url="https://agent.example.invalid",
                                        connection_token="private-marker") | changes)


@pytest.mark.parametrize("body", [
    {"expected_connection_revision": "1", "endpoint_url": "https://host"},
    {"expected_connection_revision": True, "endpoint_url": "https://host"},
    {"expected_connection_revision": 1}, {"expected_connection_revision": 1, "connection_token": None},
    {"expected_connection_revision": 1, "connection_token": ""},
    {"expected_connection_revision": 1, "endpoint_url": None},
])
def test_invalid_replacement(body):
    with pytest.raises(ValidationError):
        ReplaceConnection.model_validate(body)


@pytest.mark.parametrize("raw,expected", [
    ("HTTP://127.0.0.1:7310/", "http://127.0.0.1:7310"),
    ("https://AGENT.example.invalid:443/Adapter/", "https://agent.example.invalid/Adapter"),
    ("https://1.1.1.1/proxy/agent", "https://1.1.1.1/proxy/agent"),
])
def test_canonical(raw, expected):
    assert normalize_base_url(raw) == expected


@pytest.mark.parametrize("raw", [
    "//host", "http://127.0.0.1:7310@elsewhere.example.invalid", "https://host?x=1",
    "https://host#", "https://host/../x", "https://host/%2e", "https://host/a//b",
    "https://host\\other", "https://host:99999", "https://host:", "https://[::1]",
    "https://é.example", "https://127.1", "https://host/\n", "https://host/./x",
])
def test_rejected_urls(raw):
    with pytest.raises(ValueError):
        normalize_base_url(raw)


def test_exact_policy_and_fail_closed():
    policy = DestinationPolicy('["http://127.0.0.1:7310/", "https://host/Adapter"]')
    assert policy.authorize("http://127.0.0.1:7310")
    assert policy.authorize("https://host/Adapter")
    for url in ("http://127.0.0.1:7311", "https://host/adapter", "https://host/Adapter-other"):
        assert not policy.authorize(url)
    for setting in ("", "{bad", '"https://host"', '["http://remote.invalid"]'):
        assert not DestinationPolicy(setting).authorize("http://127.0.0.1:7310")
