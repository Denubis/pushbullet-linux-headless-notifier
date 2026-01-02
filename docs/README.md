# Pushbullet API Documentation

This folder contains reference documentation for the Pushbullet API and libraries used.

## Pushbullet API Reference

| Document | Purpose |
| --- | --- |
| [api-overview.md](api-overview.md) | Base URL, authentication, rate limits, errors |
| [websocket.md](websocket.md) | Real-time streaming via WebSocket |
| [encryption.md](encryption.md) | E2E encryption: PBKDF2 + AES-256-GCM |
| [ephemerals.md](ephemerals.md) | Notification mirrors, dismissals, clipboard |
| [pushes.md](pushes.md) | Push types: note, link, file |
| [sms.md](sms.md) | SMS/texting via ephemerals and REST |
| [files.md](files.md) | File upload flow |

## Python Library Reference

| Document | Purpose |
| --- | --- |
| [websockets-lib.md](websockets-lib.md) | WebSocket client for real-time streaming |
| [httpx-lib.md](httpx-lib.md) | Async HTTP client for REST API |
| [cryptography-lib.md](cryptography-lib.md) | PBKDF2 + AES-GCM for E2E encryption |
| [libnotify.md](libnotify.md) | Desktop notifications (PyGObject/notify-send) |

## Data Flow Overview

### Receiving Phone Notifications

```text
Phone App
    │
    ▼
Pushbullet Server
    │
    ▼ (WebSocket: wss://stream.pushbullet.com/websocket/{token})
    │
┌───┴───┐
│ type? │
└───┬───┘
    │
    ├─► "nop" ─────────► Heartbeat, ignore
    │
    ├─► "tickle" ──────► Fetch updated pushes via REST
    │                    See [pushes.md](pushes.md)
    │
    └─► "push" ────────► Ephemeral message (mirror/dismissal/sms)
                         See [ephemerals.md](ephemerals.md)
                         │
                         ▼
                    ┌─────────┐
                    │encrypted│ ─► Decrypt first
                    │   ?     │    See [encryption.md](encryption.md)
                    └────┬────┘
                         │
                         ▼
                    Show notification
```

### Sending a Link to Phone

```text
Desktop CLI
    │
    ▼
POST /v2/pushes
{
  "type": "link",
  "title": "Check this out",
  "url": "https://example.com",
  "device_iden": "..." (optional, omit to broadcast)
}
    │
    ▼
Phone receives push notification
```

See [pushes.md](pushes.md) for full details.

### Sending SMS Reply

```text
Receive SMS notification (ephemeral mirror)
    │
    ▼
User types reply
    │
    ▼
POST /v2/ephemerals
{
  "type": "push",
  "push": {
    "type": "messaging_extension_reply",
    "package_name": "com.pushbullet.android",
    "source_user_iden": "...",
    "target_device_iden": "...",
    "conversation_iden": "+1234567890",
    "message": "Reply text here"
  }
}
    │
    ▼
Phone sends SMS
```

See [sms.md](sms.md) for full details.

## Encryption Flow

All encrypted messages follow this flow:

```text
Encrypted payload (base64)
    │
    ▼
Decode base64
    │
    ▼
Parse: version (1 byte) + tag (16 bytes) + iv (12 bytes) + ciphertext
    │
    ▼
Derive key: PBKDF2(password, user_iden, 30000, SHA256) → 256 bits
    │
    ▼
Decrypt: AES-256-GCM(key, iv, ciphertext, tag)
    │
    ▼
Parse JSON from plaintext
```

See [encryption.md](encryption.md) for implementation details.
