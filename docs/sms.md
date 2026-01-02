# SMS / Texting

Send and receive SMS through your Android phone from desktop.

## How SMS Works in Pushbullet

SMS messages are **notification mirrors** from your phone's messaging app.
They arrive via WebSocket as ephemerals with `type="mirror"`.

To reply, you send an ephemeral with `type="messaging_extension_reply"`.

## Receiving SMS

SMS arrives as a notification mirror:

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
  "icon": "base64-jpeg-of-contact-photo",
  "dismissable": true
}
```

### Identifying SMS vs Other Notifications

Check the `package_name`:

```python
SMS_PACKAGES = {
    "com.google.android.apps.messaging",  # Google Messages
    "com.samsung.android.messaging",       # Samsung Messages
    "com.android.mms",                     # Stock Android
}

def is_sms(mirror: dict) -> bool:
    return mirror.get("package_name") in SMS_PACKAGES
```

### Extracting Conversation Info

```python
def parse_sms_notification(mirror: dict) -> dict:
    return {
        "sender": mirror.get("title"),      # Contact name or phone number
        "message": mirror.get("body"),
        "device_iden": mirror.get("source_device_iden"),
        "user_iden": mirror.get("source_user_iden"),
        # notification_id can help track conversation
        "notification_id": mirror.get("notification_id"),
    }
```

## Sending SMS Reply

### Ephemeral Method (Recommended)

Send via `messaging_extension_reply` ephemeral:

```text
POST /v2/ephemerals
Content-Type: application/json
```

```json
{
  "type": "push",
  "push": {
    "type": "messaging_extension_reply",
    "package_name": "com.pushbullet.android",
    "source_user_iden": "ujpah72o0",
    "target_device_iden": "ujpah72o0sjAoRtnM0jc",
    "conversation_iden": "+15551234567",
    "message": "I'm doing great, thanks!"
  }
}
```

| Field | Description |
| --- | --- |
| `package_name` | Always `"com.pushbullet.android"` |
| `source_user_iden` | Your user iden |
| `target_device_iden` | Phone's device iden (from mirror) |
| `conversation_iden` | Phone number to reply to |
| `message` | Your reply text |

### Python Implementation

```python
async def send_sms(
    phone_number: str,
    message: str,
    target_device_iden: str,
    source_user_iden: str,
    crypto: Crypto | None = None,
):
    push_data = {
        "type": "messaging_extension_reply",
        "package_name": "com.pushbullet.android",
        "source_user_iden": source_user_iden,
        "target_device_iden": target_device_iden,
        "conversation_iden": phone_number,
        "message": message,
    }

    if crypto:
        # Send encrypted
        ciphertext = crypto.encrypt(push_data)
        payload = {
            "type": "push",
            "push": {
                "encrypted": True,
                "ciphertext": ciphertext,
            },
        }
    else:
        payload = {"type": "push", "push": push_data}

    await api_request("POST", "/ephemerals", json=payload)
```

## REST API Method

Alternative using `/v2/texts` endpoint:

```text
POST /v2/texts
Content-Type: application/json
```

```json
{
  "data": {
    "addresses": ["+15551234567"],
    "message": "Hello from desktop!",
    "target_device_iden": "ujpah72o0sjAoRtnM0jc"
  }
}
```

### With MMS Image

```json
{
  "data": {
    "addresses": ["+15551234567"],
    "message": "Check out this photo!",
    "target_device_iden": "ujpah72o0sjAoRtnM0jc",
    "file_url": "https://..."
  }
}
```

**Note:** Messages queue for up to 1 hour if device is offline.

## Complete SMS Flow

```python
from dataclasses import dataclass

@dataclass
class SMSContext:
    """Track info needed to reply to an SMS."""
    sender_name: str
    phone_number: str  # Extracted from notification or need to ask user
    device_iden: str
    user_iden: str

# Storage for active conversations
sms_contexts: dict[str, SMSContext] = {}

def handle_sms_notification(mirror: dict) -> SMSContext | None:
    if not is_sms(mirror):
        return None

    # The phone number might be in title if contact unknown
    # Otherwise we need to track by notification_id
    context = SMSContext(
        sender_name=mirror.get("title", "Unknown"),
        phone_number="",  # May need user input or regex extraction
        device_iden=mirror["source_device_iden"],
        user_iden=mirror["source_user_iden"],
    )

    # Show notification with reply action
    notification_id = mirror.get("notification_id")
    sms_contexts[notification_id] = context

    return context

async def reply_to_sms(notification_id: str, message: str, crypto: Crypto):
    context = sms_contexts.get(notification_id)
    if not context:
        raise ValueError("No SMS context for this notification")

    if not context.phone_number:
        # Would need to prompt user for phone number
        raise ValueError("Phone number not known for this conversation")

    await send_sms(
        phone_number=context.phone_number,
        message=message,
        target_device_iden=context.device_iden,
        source_user_iden=context.user_iden,
        crypto=crypto,
    )
```

## Desktop Reply UX

Options for getting reply text from user:

### Option 1: Zenity Dialog

```python
import subprocess

def get_reply_text(sender_name: str) -> str | None:
    result = subprocess.run(
        [
            "zenity",
            "--entry",
            "--title=Reply to SMS",
            f"--text=Reply to {sender_name}:",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return result.stdout.strip()
    return None
```

### Option 2: Notification Action + Input

GNOME notifications support actions but not inline text input.
Would need a separate dialog or GTK window.

## Phone Number Extraction

The tricky part: notification mirrors don't always include the phone number.

- If contact is known: `title` = contact name (no number)
- If contact unknown: `title` might = phone number
- Group messages: complicated

Potential solutions:

1. Ask user to input phone number when replying
2. Parse phone number patterns from title/body
3. Store phone numbers from previous `/v2/texts` or `/v2/threads` (if available)

## Related Documentation

- [ephemerals.md](ephemerals.md) - Ephemeral message format
- [encryption.md](encryption.md) - Encrypting SMS replies
- [websocket.md](websocket.md) - Receiving notifications
