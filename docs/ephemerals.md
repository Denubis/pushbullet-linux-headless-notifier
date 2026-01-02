# Ephemerals

Ephemerals are short-lived messages sent directly to devices via WebSocket.
Unlike pushes, they're not stored long-term and arrive immediately.

## Receiving Ephemerals

Ephemerals arrive via WebSocket as `type="push"` messages:

```json
{
  "type": "push",
  "push": {
    "type": "mirror",
    "...": "..."
  }
}
```

See [websocket.md](websocket.md) for connection details.

## Sending Ephemerals

```text
POST /v2/ephemerals
Content-Type: application/json

{
  "type": "push",
  "push": { ... }
}
```

Response: `{}` on success.

## Ephemeral Types

### mirror (Notification Mirror)

Android notifications mirrored to other devices:

```json
{
  "type": "mirror",
  "source_user_iden": "ujpah72o0",
  "source_device_iden": "ujpah72o0sjAoRtnM0jc",
  "application_name": "Messages",
  "package_name": "com.google.android.apps.messaging",
  "notification_id": "123",
  "notification_tag": null,
  "title": "John Doe",
  "body": "Hey, what's up?",
  "icon": "base64-encoded-jpeg",
  "dismissable": true,
  "has_root": false,
  "client_version": 303
}
```

#### Python Type

```python
from dataclasses import dataclass

@dataclass
class NotificationMirror:
    type: Literal["mirror"]
    source_user_iden: str
    source_device_iden: str
    application_name: str
    package_name: str
    notification_id: str
    notification_tag: str | None
    title: str
    body: str
    icon: str | None          # Base64 JPEG
    dismissable: bool
    has_root: bool
    client_version: int
```

#### Handling

```python
import base64
import tempfile
import subprocess

def handle_mirror(mirror: dict):
    title = f"{mirror['application_name']}: {mirror['title']}"
    body = mirror.get("body", "")

    # Save icon to temp file for notify-send
    icon_path = None
    if mirror.get("icon"):
        icon_data = base64.b64decode(mirror["icon"])
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(icon_data)
            icon_path = f.name

    # Show notification
    cmd = ["notify-send", title, body]
    if icon_path:
        cmd.extend(["-i", icon_path])
    subprocess.run(cmd)
```

### dismissal (Notification Dismissed)

Indicates a notification was dismissed on a device:

```json
{
  "type": "dismissal",
  "source_user_iden": "ujpah72o0",
  "package_name": "com.google.android.apps.messaging",
  "notification_id": "123",
  "notification_tag": null
}
```

#### Sending Dismissal

To dismiss a notification on all devices (after user dismisses on desktop):

```python
async def dismiss_notification(
    source_user_iden: str,
    package_name: str,
    notification_id: str,
    notification_tag: str | None = None,
):
    await api_request(
        "POST",
        "/ephemerals",
        json={
            "type": "push",
            "push": {
                "type": "dismissal",
                "source_user_iden": source_user_iden,
                "package_name": package_name,
                "notification_id": notification_id,
                "notification_tag": notification_tag,
            },
        },
    )
```

### clip (Universal Clipboard)

Clipboard content shared between devices:

```json
{
  "type": "clip",
  "source_user_iden": "ujpah72o0",
  "source_device_iden": "ujpah72o0sjAoRtnM0jc",
  "body": "Copied text content"
}
```

**Note:** Universal copy/paste is not a priority for this project.

### messaging_extension_reply (SMS Reply)

Reply to SMS from desktop. See [sms.md](sms.md) for full details.

```json
{
  "type": "messaging_extension_reply",
  "package_name": "com.pushbullet.android",
  "source_user_iden": "ujpah72o0",
  "target_device_iden": "ujpah72o0sjAoRtnM0jc",
  "conversation_iden": "+15551234567",
  "message": "Reply text here"
}
```

## Encrypted Ephemerals

With E2E encryption, the inner `push` object is encrypted:

```json
{
  "type": "push",
  "push": {
    "encrypted": true,
    "ciphertext": "MXxx...base64..."
  }
}
```

Decrypt to get the actual ephemeral data.
See [encryption.md](encryption.md).

### Sending Encrypted Ephemeral

```python
async def send_encrypted_ephemeral(push_data: dict, crypto: Crypto):
    ciphertext = crypto.encrypt(push_data)
    await api_request(
        "POST",
        "/ephemerals",
        json={
            "type": "push",
            "push": {
                "encrypted": True,
                "ciphertext": ciphertext,
            },
        },
    )
```

## Complete Handler

```python
async def handle_ephemeral(push: dict):
    match push.get("type"):
        case "mirror":
            await show_notification(push)

        case "dismissal":
            await dismiss_local_notification(push)

        case "clip":
            pass  # Ignore clipboard sync

        case "messaging_extension_reply":
            pass  # Outgoing only, shouldn't receive

        case _:
            print(f"Unknown ephemeral type: {push.get('type')}")
```

## Related Documentation

- [websocket.md](websocket.md) - Receiving ephemerals
- [encryption.md](encryption.md) - Decrypting ciphertext
- [sms.md](sms.md) - SMS-specific ephemerals
