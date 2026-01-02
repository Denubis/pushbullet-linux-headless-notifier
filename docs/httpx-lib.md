# httpx Library

Modern async HTTP client for Python.

## Installation

```bash
uv add httpx
```

## Basic Usage

### Async Client

```python
import httpx

async with httpx.AsyncClient() as client:
    resp = await client.get("https://api.example.com/data")
    print(resp.json())
```

### Sync Client (for scripts)

```python
import httpx

resp = httpx.get("https://api.example.com/data")
print(resp.json())
```

## Request Methods

All async methods require `await`:

```python
await client.get(url)
await client.post(url, json=data)
await client.put(url, json=data)
await client.patch(url, json=data)
await client.delete(url)
await client.options(url)
await client.head(url)
```

## Headers

```python
headers = {"Access-Token": "your-token"}

async with httpx.AsyncClient(headers=headers) as client:
    resp = await client.get(url)

# Or per-request
resp = await client.get(url, headers={"X-Custom": "value"})
```

## JSON Body

```python
data = {"type": "push", "push": {"type": "note"}}

resp = await client.post(url, json=data)
```

## Form Data

```python
resp = await client.post(url, data={"key": "value"})
```

## Query Parameters

```python
resp = await client.get(url, params={"limit": 10, "cursor": "abc"})
```

## File Upload

```python
files = {"file": ("filename.txt", open("file.txt", "rb"), "text/plain")}
resp = await client.post(url, files=files)
```

## Response Handling

```python
resp = await client.get(url)

resp.status_code      # 200, 404, etc.
resp.headers          # Response headers
resp.text             # Response as string
resp.json()           # Parse JSON
resp.content          # Raw bytes
resp.raise_for_status()  # Raise HTTPError if 4xx/5xx
```

## Error Handling

```python
import httpx

try:
    resp = await client.get(url)
    resp.raise_for_status()
except httpx.HTTPStatusError as e:
    print(f"HTTP error: {e.response.status_code}")
except httpx.RequestError as e:
    print(f"Request failed: {e}")
```

## Timeouts

```python
# Global timeout
async with httpx.AsyncClient(timeout=30.0) as client:
    ...

# Per-request timeout
resp = await client.get(url, timeout=10.0)

# Granular timeout
timeout = httpx.Timeout(
    connect=5.0,
    read=10.0,
    write=10.0,
    pool=5.0
)
async with httpx.AsyncClient(timeout=timeout) as client:
    ...
```

## Reusing Client

Create one client for multiple requests (connection pooling):

```python
# Good - single client
client = httpx.AsyncClient(headers={"Access-Token": token})
try:
    resp1 = await client.get(url1)
    resp2 = await client.get(url2)
finally:
    await client.aclose()

# Bad - new client per request
async with httpx.AsyncClient() as client:
    resp = await client.get(url)
async with httpx.AsyncClient() as client:  # Wasteful!
    resp = await client.get(url2)
```

## Pushbullet API Example

```python
import httpx

ACCESS_TOKEN = "o.xxx"
BASE_URL = "https://api.pushbullet.com/v2"

async def get_user() -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{BASE_URL}/users/me",
            headers={"Access-Token": ACCESS_TOKEN},
        )
        resp.raise_for_status()
        return resp.json()

async def send_push(push_type: str, **kwargs) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/pushes",
            headers={"Access-Token": ACCESS_TOKEN},
            json={"type": push_type, **kwargs},
        )
        resp.raise_for_status()
        return resp.json()

# Usage
user = await get_user()
await send_push("link", url="https://example.com", title="Check this")
```

## Related Documentation

- [api-overview.md](api-overview.md) - Pushbullet REST API
- [Official docs](https://www.python-httpx.org/)
