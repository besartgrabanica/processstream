import asyncio
import json
from unittest.mock import patch

import httpx
import pytest

from bpmn_assistant.services import nexus_client

_SCOPE_ID = "11111111-1111-1111-1111-111111111111"


class _FakeResponse:
    def __init__(self, status_code, json_body=None, text=""):
        self.status_code = status_code
        self._json_body = json_body
        self.text = text

    def json(self):
        return self._json_body


class _FakeAsyncClient:
    """Stands in for httpx.AsyncClient — explicit, minimal, avoids relying
    on unittest.mock's magic-method auto-wiring for `async with`."""

    def __init__(self, response=None, error=None):
        self._response = response
        self._error = error
        self.post_calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def post(self, url, **kwargs):
        self.post_calls.append((url, kwargs))
        if self._error is not None:
            raise self._error
        return self._response


@pytest.fixture(autouse=True)
def nexus_env(monkeypatch):
    # load_dotenv(override=True) inside upload_diagram would otherwise
    # clobber these with whatever's in the real .env on disk.
    monkeypatch.setattr(nexus_client, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("NEXUS_API_URL", "http://nexus.test")
    monkeypatch.setenv("NEXUS_API_KEY", "test-key")
    monkeypatch.setenv("NEXUS_TARGET_SCOPE_TYPE", "department")
    monkeypatch.setenv("NEXUS_TARGET_SCOPE_ID", _SCOPE_ID)


def test_upload_diagram_success_sends_expected_payload():
    fake_client = _FakeAsyncClient(response=_FakeResponse(200, json_body={"id": "doc-123"}))
    with patch("bpmn_assistant.services.nexus_client.httpx.AsyncClient", return_value=fake_client):
        result = asyncio.run(nexus_client.upload_diagram("My Diagram", "<xml/>", "user@example.com"))

    assert result == {"id": "doc-123"}
    assert len(fake_client.post_calls) == 1
    url, kwargs = fake_client.post_calls[0]
    assert url == "http://nexus.test/api/documents"
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"

    metadata = json.loads(kwargs["data"]["metadata"])
    assert metadata["title"] == "My Diagram"
    assert metadata["doc_type"] == "bpmn_diagram"
    assert metadata["tags"] == ["processstream"]
    assert metadata["acting_user"] == "user@example.com"
    assert metadata["department_id"] == _SCOPE_ID

    filename, content, mime = kwargs["files"]["file"]
    assert filename == "My Diagram.bpmn"
    assert content == b"<xml/>"
    assert mime == "application/xml"


def test_upload_diagram_http_error_status_raises_nexus_sync_error():
    fake_client = _FakeAsyncClient(response=_FakeResponse(403, text="Forbidden"))
    with patch("bpmn_assistant.services.nexus_client.httpx.AsyncClient", return_value=fake_client):
        with pytest.raises(nexus_client.NexusSyncError):
            asyncio.run(nexus_client.upload_diagram("X", "<xml/>", "user@example.com"))


def test_upload_diagram_connection_error_raises_nexus_sync_error():
    fake_client = _FakeAsyncClient(error=httpx.ConnectError("boom"))
    with patch("bpmn_assistant.services.nexus_client.httpx.AsyncClient", return_value=fake_client):
        with pytest.raises(nexus_client.NexusSyncError):
            asyncio.run(nexus_client.upload_diagram("X", "<xml/>", "user@example.com"))


def test_upload_diagram_unconfigured_raises_without_network_call(monkeypatch):
    monkeypatch.delenv("NEXUS_API_KEY", raising=False)
    with pytest.raises(nexus_client.NexusSyncError, match="not configured"):
        asyncio.run(nexus_client.upload_diagram("X", "<xml/>", "user@example.com"))


def test_upload_diagram_invalid_scope_type_raises_nexus_sync_error(monkeypatch):
    monkeypatch.setenv("NEXUS_TARGET_SCOPE_TYPE", "not-a-real-scope")
    with pytest.raises(nexus_client.NexusSyncError, match="Invalid NEXUS_TARGET_SCOPE_TYPE"):
        asyncio.run(nexus_client.upload_diagram("X", "<xml/>", "user@example.com"))
