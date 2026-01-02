# WebSocket Streaming

Real-time event stream for receiving notifications, pushes, and device updates.

## Connection

```text
wss://stream.pushbullet.com/websocket/<access_token>
```

No additional headers needed - token is in the URL.

### Python Connection

```python
import websockets
import json

async def connect_stream(token: str):
    uri = f"wss://stream.pushbullet.com/websocket/{token}"
    async with websockets.connect(uri) as ws:
        async for message in ws:
            data = json.loads(message)
            await handle_message(data)
```

## Message Types

All messages are JSON with a `type` field:

```python
@dataclass
class StreamMessage:
    type: Literal["nop", "tickle", "push"]
```

### nop (Heartbeat)

Sent every ~30 seconds to keep connection alive:

```json
{"type": "nop"}
```

**Action:** Ignore, but use for connection health monitoring.

### tickle (Sync Notification)

Indicates server-side data changed - fetch updates via REST:

```json
{
  "type": "tickle",
  "subtype": "push"
}
```

| Subtype | Meaning | Action |
| --- | --- | --- |
| `push` | New/updated push | `GET /v2/pushes?modified_after=...` |
| `device` | Device list changed | `GET /v2/devices` |

**Note:** Standard pushes (note, link, file) arrive as tickles, not direct messages.
You must fetch them via REST. See [pushes.md](pushes.md).

### push (Ephemeral)

Direct delivery of ephemeral messages - notification mirrors, dismissals, SMS:

```json
{
  "type": "push",
  "push": {
    "type": "mirror",
    "...": "..."
  }
}
```

See [ephemerals.md](ephemerals.md) for push subtypes.

## Encrypted Messages

If E2E encryption is enabled, the `push` field will have:

```json
{
  "type": "push",
  "push": {
    "encrypted": true,
    "ciphertext": "base64-encoded-encrypted-data"
  }
}
```

Decrypt `ciphertext` to get the actual push data.
See [encryption.md](encryption.md).

### Python Handling

```python
async def handle_message(data: dict):
    match data["type"]:
        case "nop":
            pass  # Heartbeat, ignore

        case "tickle":
            subtype = data.get("subtype")
            if subtype == "push":
                await sync_pushes()
            elif subtype == "device":
                await sync_devices()

        case "push":
            push = data["push"]
            if push.get("encrypted"):
                push = decrypt_push(push["ciphertext"])
            await handle_ephemeral(push)
```

## Reconnection Strategy

WebSocket connections can drop. Implement exponential backoff:

```python
import asyncio

async def connect_with_retry(token: str):
    delay = 1
    max_delay = 60

    while True:
        try:
            await connect_stream(token)
        except websockets.ConnectionClosed:
            pass
        except Exception as e:
            print(f"Connection error: {e}")

        await asyncio.sleep(delay)
        delay = min(delay * 2, max_delay)
```

## Connection Health

Track `nop` messages to detect stale connections:

```python
import time

last_nop = time.time()

async def handle_message(data: dict):
    global last_nop
    if data["type"] == "nop":
        last_nop = time.time()
    # ...

async def health_check():
    while True:
        await asyncio.sleep(60)
        if time.time() - last_nop > 120:  # No nop in 2 minutes
            raise ConnectionError("WebSocket stale, reconnecting")
```

## Related Documentation

- [ephemerals.md](ephemerals.md) - Push message types (mirrors, dismissals)
- [encryption.md](encryption.md) - Decrypting ciphertext
- [pushes.md](pushes.md) - Fetching pushes after tickle
