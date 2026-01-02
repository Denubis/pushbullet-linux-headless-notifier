# CLAUDE.md - Project Guidelines

## Project Overview

Native Pushbullet client for Linux with E2E encryption support. Receives phone notifications, SMS, and links on GNOME desktop.

## Quick Start

```bash
# Install dependencies
uv sync

# Run the notification daemon
uv run python -m pushbullet_linux

# Run PoC scripts
uv run poc/poc_websocket.py
uv run poc/poc_notify.py
```

## Project Structure

```text
pushbullet/
├── .env                 # Credentials (gitignored)
├── docs/                # API and library documentation
├── poc/                 # Proof-of-concept scripts
│   ├── poc_websocket.py # WebSocket + E2E decryption
│   └── poc_notify.py    # Native notifications
└── src/pushbullet_linux/
    ├── __init__.py
    ├── __main__.py      # Entry point
    ├── config.py        # Settings from .env
    ├── crypto.py        # E2E encryption
    ├── websocket.py     # WebSocket client
    ├── notifications.py # Desktop notifications
    ├── api.py           # REST API client
    ├── sms.py           # SMS handling
    └── links.py         # Link send/receive
```

## Configuration

Environment variables in `.env`:

```bash
PB_TOKEN=o.xxxxxxxxxxxxx          # Access token from pushbullet.com
PB_E2E_PASSWORD=your-password     # E2E encryption password
```

## Key Technical Decisions

### Notifications

- Use `notify-send -u critical -t 10000` for visible popups that auto-clear
- PyGObject/libnotify is optional (requires system package `libgirepository-2.0-dev`)
- Fallback to notify-send works for basic notifications

### E2E Encryption

- PBKDF2 with SHA256, 30,000 iterations, user_iden as salt
- AES-256-GCM with 96-bit IV, 128-bit tag
- Message format: `"1" + tag + iv + ciphertext` (base64 encoded)

### WebSocket

- Connect to `wss://stream.pushbullet.com/websocket/{token}`
- Use `ping_interval=20, ping_timeout=60` for keepalive
- Implement exponential backoff for reconnection

## Code Patterns

### Async HTTP Request

```python
async with httpx.AsyncClient() as client:
    resp = await client.get(
        "https://api.pushbullet.com/v2/users/me",
        headers={"Access-Token": token},
    )
    resp.raise_for_status()
    return resp.json()
```

### Decrypting Messages

```python
if push.get("encrypted"):
    push = crypto.decrypt(push["ciphertext"])
```

### Showing Notifications

```python
subprocess.run([
    "notify-send", "-u", "critical", "-t", "10000",
    title, body, "-i", icon_path
])
```

## Testing

### Manual Testing

1. Run `uv run poc/poc_websocket.py`
2. Trigger notification on phone
3. Verify decrypted output in terminal

### Test Notification

In Pushbullet app: Settings > Notification Mirroring > Test Notification

## Common Issues

### Notifications go to silent tray

Add `-u critical` flag to notify-send

### WebSocket disconnects

Check `ping_interval` and `ping_timeout` settings. Pushbullet closes idle connections.

### E2E decryption fails

Verify password matches phone app. Check that user_iden is correct salt.

## Documentation

- [docs/README.md](docs/README.md) - Documentation index
- [docs/encryption.md](docs/encryption.md) - E2E encryption details
- [docs/websocket.md](docs/websocket.md) - WebSocket protocol
- [docs/ephemerals.md](docs/ephemerals.md) - Notification mirror format

## Dependencies

```toml
websockets    # WebSocket client
httpx         # Async HTTP client
cryptography  # PBKDF2 + AES-GCM
python-dotenv # .env loading
```

Optional (requires system package):

```bash
sudo apt install libgirepository-2.0-dev
uv add PyGObject
```
