# API Overview

## Base URL

```text
https://api.pushbullet.com/v2
```

## Authentication

All requests require an access token in the header:

```text
Access-Token: <your_access_token>
```

Get your token from: <https://www.pushbullet.com/#settings/account>

### Python Example

```python
import httpx

HEADERS = {"Access-Token": os.environ["PUSHBULLET_ACCESS_TOKEN"]}

async def get_user() -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.pushbullet.com/v2/users/me",
            headers=HEADERS,
        )
        resp.raise_for_status()
        return resp.json()
```

## User Info

Get current user (needed for `user_iden` used in encryption salt):

```text
GET /v2/users/me
```

### Response

```json
{
  "iden": "ujpah72o0",
  "email": "user@example.com",
  "name": "User Name",
  "image_url": "https://...",
  "max_upload_size": 26214400,
  "created": 1381092887.398433,
  "modified": 1441054560.741007
}
```

### Python Types

```python
from dataclasses import dataclass

@dataclass
class User:
    iden: str           # Used as salt for E2E encryption
    email: str
    name: str
    image_url: str
    max_upload_size: int
    created: float
    modified: float
```

## Rate Limits

Response headers indicate limits:

```text
X-Ratelimit-Limit: 500
X-Ratelimit-Remaining: 498
X-Ratelimit-Reset: 1609459200
```

Free accounts: 500 pushes/month.

## Error Handling

### HTTP Status Codes

| Code | Meaning |
| --- | --- |
| 200 | Success |
| 400 | Bad request (check params) |
| 401 | Invalid access token |
| 403 | Forbidden |
| 404 | Not found |
| 429 | Rate limited |
| 5xx | Server error |

### Error Response Format

```json
{
  "error": {
    "type": "invalid_request",
    "message": "Description of what went wrong",
    "param": "field_name"
  }
}
```

### Python Error Handling

```python
import httpx

class PushbulletError(Exception):
    def __init__(self, error_type: str, message: str, param: str | None = None):
        self.error_type = error_type
        self.param = param
        super().__init__(message)

async def api_request(method: str, endpoint: str, **kwargs) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.request(
            method,
            f"https://api.pushbullet.com/v2{endpoint}",
            headers=HEADERS,
            **kwargs,
        )
        data = resp.json()
        if "error" in data:
            err = data["error"]
            raise PushbulletError(err["type"], err["message"], err.get("param"))
        resp.raise_for_status()
        return data
```

## Pagination

List endpoints support pagination:

```text
GET /v2/pushes?limit=10&cursor=abc123
```

| Param | Description |
| --- | --- |
| `limit` | Max items to return (default varies) |
| `cursor` | Cursor from previous response for next page |

### Response with Pagination

```json
{
  "pushes": [...],
  "cursor": "next_page_cursor"
}
```

## Sync Pattern

To get only changed objects since last sync:

```text
GET /v2/pushes?modified_after=1441054560.741007
```

Store the `modified` timestamp from your last sync and use it for subsequent requests.

## Related Documentation

- [websocket.md](websocket.md) - Real-time streaming
- [encryption.md](encryption.md) - E2E encryption
- [pushes.md](pushes.md) - Push operations
