# Issue #3: Create api.py REST client

## Description
Create a REST API client for Pushbullet with async httpx, supporting the endpoints we need.

## Background
PoC scripts currently have inline API calls. We need a reusable client with:
- GET /v2/users/me (get user info)
- GET /v2/devices (list devices)
- GET /v2/pushes (list pushes)
- POST /v2/pushes (send link/note)
- POST /v2/ephemerals (send SMS reply)

## TDD Approach

### Tests to Write First
```python
# tests/test_api.py
import pytest
from unittest.mock import Mock, AsyncMock
import httpx

from pushbullet_linux.api import APIClient


@pytest.mark.asyncio
async def test_get_user_info(monkeypatch):
    """Test fetching user info."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"iden": "user123", "email": "test@example.com"}
    mock_response.raise_for_status = Mock()

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get = AsyncMock(return_value=mock_response)

    monkeypatch.setattr("httpx.AsyncClient", Mock(return_value=mock_client))

    client = APIClient("o.test123")
    user = await client.get_user_info()

    assert user["iden"] == "user123"
    assert user["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_send_link(monkeypatch):
    """Test sending a link."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"iden": "push123", "type": "link"}
    mock_response.raise_for_status = Mock()

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

    monkeypatch.setattr("httpx.AsyncClient", Mock(return_value=mock_client))

    client = APIClient("o.test123")
    result = await client.send_link("https://example.com", title="Test")

    assert result["iden"] == "push123"


@pytest.mark.asyncio
async def test_api_handles_errors(monkeypatch):
    """Test API error handling."""
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get = AsyncMock(
        side_effect=httpx.HTTPStatusError("404", request=Mock(), response=Mock())
    )

    monkeypatch.setattr("httpx.AsyncClient", Mock(return_value=mock_client))

    client = APIClient("o.test123")
    with pytest.raises(httpx.HTTPStatusError):
        await client.get_user_info()
```

### Implementation
```python
# src/pushbullet_linux/api.py
"""Pushbullet REST API client."""

from typing import Optional

import httpx


class APIClient:
    """Async REST API client for Pushbullet."""

    BASE_URL = "https://api.pushbullet.com/v2"

    def __init__(self, access_token: str):
        """Initialize API client with access token."""
        self.access_token = access_token
        self.headers = {"Access-Token": access_token}

    async def _request(
        self, method: str, endpoint: str, params: Optional[dict] = None, json: Optional[dict] = None
    ) -> dict:
        """Make an API request."""
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method,
                f"{self.BASE_URL}{endpoint}",
                headers=self.headers,
                params=params,
                json=json,
            )
            response.raise_for_status()

            if response.status_code == 204 or not response.text:
                return {}
            return response.json()

    async def get_user_info(self) -> dict:
        """Fetch user information."""
        return await self._request("GET", "/users/me")

    async def get_devices(self) -> list[dict]:
        """Fetch list of devices."""
        data = await self._request("GET", "/devices")
        return data.get("devices", [])

    async def get_pushes(self, modified_after: Optional[float] = None) -> list[dict]:
        """Fetch pushes, optionally since a timestamp."""
        params = {"active": "true"}
        if modified_after:
            params["modified_after"] = str(modified_after)
        data = await self._request("GET", "/pushes", params=params)
        return data.get("pushes", [])

    async def send_link(self, url: str, title: Optional[str] = None, body: Optional[str] = None) -> dict:
        """Send a link push."""
        payload = {"type": "link", "url": url}
        if title:
            payload["title"] = title
        if body:
            payload["body"] = body
        return await self._request("POST", "/pushes", json=payload)

    async def send_ephemeral(self, push_data: dict) -> dict:
        """Send an ephemeral message (e.g., SMS reply)."""
        payload = {"type": "push", "push": push_data}
        return await self._request("POST", "/ephemerals", json=payload)
```

## Tasks
- [ ] Write test file `tests/test_api.py` with mock tests
- [ ] Run tests (should fail): `uv run pytest tests/test_api.py`
- [ ] Implement `src/pushbullet_linux/api.py`
- [ ] Run tests (should pass): `uv run pytest tests/test_api.py`
- [ ] Add type hints and docstrings

## Acceptance Criteria
- [ ] All tests pass with mocked httpx
- [ ] API client supports all needed endpoints
- [ ] Errors propagate correctly (raise_for_status)
- [ ] Module is importable: `from pushbullet_linux.api import APIClient`

## Dependencies
- Depends on: #1 (for package structure)

## Labels
`phase-1`, `tdd`, `api`
