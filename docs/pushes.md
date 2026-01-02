# Pushes

Pushes are persistent messages (notes, links, files) sent between devices.
Unlike ephemerals, pushes are stored and can be retrieved later.

## Receiving Pushes

Pushes arrive via WebSocket as `tickle` messages, not direct delivery:

```json
{"type": "tickle", "subtype": "push"}
```

When you receive a tickle, fetch new pushes via REST:

```text
GET /v2/pushes?modified_after=<last_modified_timestamp>
```

See [websocket.md](websocket.md) for tickle handling.

## Push Types

### note

Plain text message:

```json
{
  "iden": "ujpah72o0sjAoRtnM0jc",
  "type": "note",
  "title": "Note Title",
  "body": "Note content here",
  "created": 1441054560.741007,
  "modified": 1441054560.741007,
  "active": true,
  "dismissed": false,
  "sender_iden": "ujpah72o0",
  "sender_email": "user@example.com",
  "sender_name": "User Name",
  "receiver_iden": "ujpah72o0",
  "receiver_email": "user@example.com"
}
```

### link

URL with optional title and body:

```json
{
  "iden": "ujpah72o0sjAoRtnM0jc",
  "type": "link",
  "title": "Check this out",
  "body": "Description of the link",
  "url": "https://example.com",
  "created": 1441054560.741007,
  "modified": 1441054560.741007,
  "active": true,
  "dismissed": false,
  "...": "..."
}
```

### file

File attachment:

```json
{
  "iden": "ujpah72o0sjAoRtnM0jc",
  "type": "file",
  "file_name": "document.pdf",
  "file_type": "application/pdf",
  "file_url": "https://dl.pushbulletusercontent.com/...",
  "image_url": "https://...",
  "image_width": 100,
  "image_height": 100,
  "created": 1441054560.741007,
  "...": "..."
}
```

## Python Types

```python
from dataclasses import dataclass
from typing import Literal

@dataclass
class PushBase:
    iden: str
    type: str
    created: float
    modified: float
    active: bool
    dismissed: bool
    sender_iden: str | None = None
    sender_email: str | None = None
    sender_name: str | None = None
    receiver_iden: str | None = None
    receiver_email: str | None = None

@dataclass
class NotePush(PushBase):
    type: Literal["note"]
    title: str | None = None
    body: str | None = None

@dataclass
class LinkPush(PushBase):
    type: Literal["link"]
    url: str
    title: str | None = None
    body: str | None = None

@dataclass
class FilePush(PushBase):
    type: Literal["file"]
    file_name: str
    file_type: str
    file_url: str
    image_url: str | None = None
    image_width: int | None = None
    image_height: int | None = None
```

## Listing Pushes

```text
GET /v2/pushes
GET /v2/pushes?modified_after=1441054560.741007
GET /v2/pushes?limit=10&cursor=...
```

### Response

```json
{
  "pushes": [
    {"type": "link", "...": "..."},
    {"type": "note", "...": "..."}
  ],
  "cursor": "next_page_cursor"
}
```

### Python

```python
async def get_pushes(modified_after: float | None = None) -> list[dict]:
    params = {}
    if modified_after:
        params["modified_after"] = modified_after

    resp = await api_request("GET", "/pushes", params=params)
    return resp.get("pushes", [])
```

## Sending Pushes

```text
POST /v2/pushes
Content-Type: application/json
```

### Send Link to All Devices

```json
{
  "type": "link",
  "title": "Check this out",
  "url": "https://example.com",
  "body": "Optional description"
}
```

### Send Link to Specific Device

```json
{
  "type": "link",
  "title": "Check this out",
  "url": "https://example.com",
  "device_iden": "ujpah72o0sjAoRtnM0jc"
}
```

### Send Note

```json
{
  "type": "note",
  "title": "Reminder",
  "body": "Don't forget to..."
}
```

### Python

```python
async def send_link(
    url: str,
    title: str | None = None,
    body: str | None = None,
    device_iden: str | None = None,
) -> dict:
    payload = {"type": "link", "url": url}
    if title:
        payload["title"] = title
    if body:
        payload["body"] = body
    if device_iden:
        payload["device_iden"] = device_iden

    return await api_request("POST", "/pushes", json=payload)

async def send_note(
    body: str,
    title: str | None = None,
    device_iden: str | None = None,
) -> dict:
    payload = {"type": "note", "body": body}
    if title:
        payload["title"] = title
    if device_iden:
        payload["device_iden"] = device_iden

    return await api_request("POST", "/pushes", json=payload)
```

## Dismissing Pushes

Mark a push as dismissed (won't show as unread):

```text
POST /v2/pushes/{iden}
Content-Type: application/json

{"dismissed": true}
```

## Deleting Pushes

```text
DELETE /v2/pushes/{iden}
```

Or delete all:

```text
DELETE /v2/pushes
```

## Handling Received Pushes

```python
async def handle_push(push: dict):
    match push.get("type"):
        case "link":
            url = push.get("url")
            title = push.get("title", "Link")
            subprocess.run(["notify-send", title, url])
            # Optionally open in browser
            # subprocess.run(["xdg-open", url])

        case "note":
            title = push.get("title", "Note")
            body = push.get("body", "")
            subprocess.run(["notify-send", title, body])

        case "file":
            file_name = push.get("file_name")
            file_url = push.get("file_url")
            subprocess.run(["notify-send", "File Received", file_name])
            # Download: httpx.get(file_url)
```

## Related Documentation

- [websocket.md](websocket.md) - Tickle handling for push updates
- [files.md](files.md) - Uploading files for file pushes
- [api-overview.md](api-overview.md) - Pagination and sync patterns
