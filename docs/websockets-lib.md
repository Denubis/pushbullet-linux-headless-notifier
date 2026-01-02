# websockets Library

Python WebSocket client/server library.

## Installation

```bash
uv add websockets
```

## Basic Connection

```python
import asyncio
import websockets

async def main():
    uri = "wss://example.com/ws"
    async with websockets.connect(uri) as ws:
        await ws.send("Hello")
        response = await ws.recv()
        print(response)

asyncio.run(main())
```

## Connection Parameters

```python
async with websockets.connect(
    uri,
    ping_interval=20,    # Send ping every 20 seconds
    ping_timeout=60,     # Wait 60 seconds for pong
    close_timeout=10,    # Closing handshake timeout
    open_timeout=10,     # Connection timeout
) as ws:
    ...
```

### Keepalive Settings

| Parameter | Default | Description |
| --- | --- | --- |
| `ping_interval` | 20 | Seconds between keepalive pings |
| `ping_timeout` | 20 | Seconds to wait for pong response |

If `ping_timeout` expires without response, connection is considered dead.

## Receiving Messages

### Simple receive

```python
message = await ws.recv()  # Returns str or bytes
```

### Async iteration

```python
async for message in ws:
    print(message)
```

### With timeout

```python
import asyncio

try:
    message = await asyncio.wait_for(ws.recv(), timeout=5.0)
except asyncio.TimeoutError:
    print("No message received")
```

## Sending Messages

```python
# String (sends text frame)
await ws.send("Hello")

# Bytes (sends binary frame)
await ws.send(b"\x00\x01\x02")

# JSON
import json
await ws.send(json.dumps({"type": "ping"}))
```

## Automatic Reconnection

```python
async def connect_with_reconnect(uri: str):
    async for ws in websockets.connect(uri):
        try:
            async for message in ws:
                await handle(message)
        except websockets.ConnectionClosed:
            continue  # Reconnects automatically
```

This pattern:

- Retries on network errors, timeouts, 5xx responses
- Raises immediately on 4xx errors (auth failure, etc.)

## Manual Reconnection

```python
async def connect_with_backoff(uri: str):
    delay = 1
    max_delay = 60

    while True:
        try:
            async with websockets.connect(uri) as ws:
                delay = 1  # Reset on success
                async for message in ws:
                    await handle(message)
        except websockets.ConnectionClosed as e:
            print(f"Disconnected: {e.code} {e.reason}")
        except Exception as e:
            print(f"Error: {e}")

        await asyncio.sleep(delay)
        delay = min(delay * 2, max_delay)
```

## Exception Handling

```python
from websockets.exceptions import (
    ConnectionClosed,
    ConnectionClosedOK,      # Normal close (1000)
    ConnectionClosedError,   # Abnormal close
    InvalidStatusCode,       # HTTP error during handshake
)

try:
    async with websockets.connect(uri) as ws:
        ...
except ConnectionClosedOK:
    print("Server closed connection normally")
except ConnectionClosedError as e:
    print(f"Connection lost: {e.code} {e.reason}")
except InvalidStatusCode as e:
    print(f"HTTP error: {e.status_code}")
```

## Close Codes

| Code | Meaning |
| --- | --- |
| 1000 | Normal closure |
| 1001 | Going away |
| 1002 | Protocol error |
| 1003 | Unsupported data |
| 1006 | Abnormal closure (no close frame) |
| 1011 | Internal error |

## Connection Properties

```python
ws.latency       # Round-trip time (seconds)
ws.state         # Connection state
ws.close_code    # Close code (after close)
ws.close_reason  # Close reason (after close)
```

## Pushbullet-Specific Usage

```python
import websockets
import json

async def connect_pushbullet(token: str):
    uri = f"wss://stream.pushbullet.com/websocket/{token}"

    async with websockets.connect(
        uri,
        ping_interval=20,
        ping_timeout=60,
    ) as ws:
        async for message in ws:
            data = json.loads(message)
            match data.get("type"):
                case "nop":
                    pass  # Heartbeat
                case "tickle":
                    await handle_tickle(data)
                case "push":
                    await handle_push(data)
```

## Related Documentation

- [websocket.md](websocket.md) - Pushbullet WebSocket API
- [Official docs](https://websockets.readthedocs.io/)
