#!/usr/bin/env python3 -u
"""
PoC 3: SMS Round-trip

Validates hypotheses:
- H9: SMS arrives via WebSocket as mirror
- H10: Can send SMS reply via messaging_extension_reply ephemeral
- H11: Reply UX is viable with zenity dialog

Usage:
    # Watch for SMS and offer to reply
    uv run poc/poc_sms.py watch

    # Send SMS directly (requires device_iden)
    uv run poc/poc_sms.py send +15551234567 "Hello from Linux!"

Test procedure:
1. Run 'uv run poc/poc_sms.py watch'
2. Send an SMS to your phone
3. Verify SMS appears in terminal as notification mirror
4. When prompted, enter a reply via zenity dialog
5. Verify reply is sent and arrives on recipient's phone
"""

import argparse
import asyncio
import base64
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import httpx
    import websockets
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run: uv sync")
    sys.exit(1)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Configuration
ACCESS_TOKEN = os.environ.get("PUSHBULLET_ACCESS_TOKEN") or os.environ.get("PB_TOKEN")
E2E_PASSWORD = os.environ.get("PUSHBULLET_E2E_PASSWORD") or os.environ.get("PB_E2E_PASSWORD")

if not ACCESS_TOKEN:
    print("ERROR: PUSHBULLET_ACCESS_TOKEN or PB_TOKEN not set")
    sys.exit(1)

# Known SMS package names
SMS_PACKAGES = {
    "com.google.android.apps.messaging",  # Google Messages
    "com.samsung.android.messaging",  # Samsung Messages
    "com.android.mms",  # Stock Android
}


@dataclass
class Crypto:
    """E2E encryption/decryption handler."""

    key: bytes

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        """Derive encryption key from password and user iden."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=user_iden.encode("utf-8"),
            iterations=30000,
        )
        key = kdf.derive(password.encode("utf-8"))
        return cls(key=key)

    def decrypt(self, ciphertext_b64: str) -> dict:
        """Decrypt a Pushbullet encrypted message."""
        raw = base64.b64decode(ciphertext_b64)
        version = chr(raw[0])
        if version != "1":
            raise ValueError(f"Unknown encryption version: {version}")

        tag = raw[1:17]
        iv = raw[17:29]
        ciphertext = raw[29:]

        aesgcm = AESGCM(self.key)
        plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)
        return json.loads(plaintext.decode("utf-8"))

    def encrypt(self, data: dict) -> str:
        """Encrypt data for Pushbullet E2E."""
        plaintext = json.dumps(data).encode("utf-8")
        iv = os.urandom(12)

        aesgcm = AESGCM(self.key)
        encrypted = aesgcm.encrypt(iv, plaintext, None)

        ciphertext = encrypted[:-16]
        tag = encrypted[-16:]

        result = b"1" + tag + iv + ciphertext
        return base64.b64encode(result).decode("utf-8")


@dataclass
class SMSContext:
    """Track info needed to reply to an SMS."""

    sender_name: str
    phone_number: str  # May be empty if contact has name
    device_iden: str
    user_iden: str
    notification_id: str


# Global state
user_iden: str = ""
crypto: Crypto | None = None
sms_contexts: dict[str, SMSContext] = {}


def is_sms(mirror: dict) -> bool:
    """Check if a notification mirror is an SMS."""
    return mirror.get("package_name") in SMS_PACKAGES


def extract_phone_number(text: str) -> str | None:
    """Try to extract a phone number from text."""
    import re

    # Match various phone formats
    patterns = [
        r"\+?1?\d{10,11}",  # +15551234567 or 5551234567
        r"\+?\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}",  # +1-555-123-4567
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            # Normalize: remove non-digits except leading +
            number = match.group()
            if number.startswith("+"):
                return "+" + "".join(c for c in number[1:] if c.isdigit())
            return "".join(c for c in number if c.isdigit())
    return None


def get_reply_text_zenity(sender_name: str) -> str | None:
    """Get reply text from user via zenity dialog."""
    try:
        result = subprocess.run(
            [
                "zenity",
                "--entry",
                "--title=Reply to SMS",
                f"--text=Reply to {sender_name}:",
                "--width=400",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except subprocess.TimeoutExpired:
        print("Reply dialog timed out")
    except FileNotFoundError:
        print("zenity not found - install with: sudo apt install zenity")
    return None


def get_phone_number_zenity(sender_name: str) -> str | None:
    """Ask user to enter phone number via zenity dialog."""
    try:
        result = subprocess.run(
            [
                "zenity",
                "--entry",
                "--title=Enter Phone Number",
                f"--text=Phone number for {sender_name}:",
                "--width=400",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


async def send_sms(
    phone_number: str,
    message: str,
    target_device_iden: str,
    source_user_iden: str,
) -> bool:
    """Send an SMS reply via Pushbullet ephemeral."""
    push_data = {
        "type": "messaging_extension_reply",
        "package_name": "com.pushbullet.android",
        "source_user_iden": source_user_iden,
        "target_device_iden": target_device_iden,
        "conversation_iden": phone_number,
        "message": message,
    }

    # Encrypt if crypto is available
    if crypto:
        payload = {
            "type": "push",
            "push": {
                "encrypted": True,
                "ciphertext": crypto.encrypt(push_data),
            },
        }
    else:
        payload = {"type": "push", "push": push_data}

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.pushbullet.com/v2/ephemerals",
            headers={"Access-Token": ACCESS_TOKEN},
            json=payload,
        )
        if resp.status_code == 200:
            print(f"SMS sent to {phone_number}: {message}")
            return True
        print(f"Failed to send SMS: {resp.status_code} {resp.text}")
        return False


async def get_user_info() -> tuple[str, list[dict]]:
    """Fetch user iden and list of devices."""
    async with httpx.AsyncClient() as client:
        # Get user info
        resp = await client.get(
            "https://api.pushbullet.com/v2/users/me",
            headers={"Access-Token": ACCESS_TOKEN},
        )
        resp.raise_for_status()
        user_data = resp.json()

        # Get devices
        resp = await client.get(
            "https://api.pushbullet.com/v2/devices",
            headers={"Access-Token": ACCESS_TOKEN},
        )
        resp.raise_for_status()
        devices = resp.json().get("devices", [])

        return user_data["iden"], devices


def format_sms(mirror: dict) -> str:
    """Format an SMS notification for display."""
    lines = [
        "=" * 60,
        "SMS RECEIVED",
        "=" * 60,
        f"From: {mirror.get('title', 'Unknown')}",
        f"Message: {mirror.get('body', '(no body)')}",
        f"Package: {mirror.get('package_name')}",
        f"Device: {mirror.get('source_device_iden')}",
        "=" * 60,
    ]
    return "\n".join(lines)


async def handle_sms(mirror: dict) -> None:
    """Handle an incoming SMS notification."""
    print(format_sms(mirror))

    # Create context for potential reply
    sender = mirror.get("title", "Unknown")
    notification_id = mirror.get("notification_id", "")

    # Try to extract phone number from title (for unknown contacts)
    phone_number = extract_phone_number(sender) or ""

    context = SMSContext(
        sender_name=sender,
        phone_number=phone_number,
        device_iden=mirror["source_device_iden"],
        user_iden=mirror["source_user_iden"],
        notification_id=notification_id,
    )
    sms_contexts[notification_id] = context

    # Offer to reply
    print(f"\nWould you like to reply to {sender}?")
    if phone_number:
        print(f"Phone number detected: {phone_number}")
    else:
        print("Phone number not detected (will need to enter manually)")

    # Ask for reply via zenity
    reply = get_reply_text_zenity(sender)
    if not reply:
        print("No reply sent")
        return

    # Get phone number if we don't have it
    if not phone_number:
        phone_number = get_phone_number_zenity(sender)
        if not phone_number:
            print("No phone number provided, cannot send reply")
            return

    # Send the reply
    await send_sms(
        phone_number=phone_number,
        message=reply,
        target_device_iden=context.device_iden,
        source_user_iden=context.user_iden,
    )


async def handle_message(data: dict) -> None:
    """Handle a WebSocket message."""
    msg_type = data.get("type")

    if msg_type == "nop":
        return  # Heartbeat, ignore

    if msg_type == "tickle":
        return  # Would fetch updates via REST

    if msg_type == "push":
        push = data.get("push", {})

        # Decrypt if needed
        if push.get("encrypted"):
            if not crypto:
                print("[push] ENCRYPTED but no E2E password configured!")
                return
            try:
                push = crypto.decrypt(push.get("ciphertext"))
            except Exception as e:
                print(f"[push] Decryption FAILED: {e}")
                return

        # Check if it's an SMS
        if push.get("type") == "mirror" and is_sms(push):
            await handle_sms(push)
        elif push.get("type") == "mirror":
            # Non-SMS notification
            app = push.get("application_name", "Unknown")
            title = push.get("title", "(no title)")
            print(f"[notification] {app}: {title}")


async def watch_sms() -> None:
    """Watch for incoming SMS via WebSocket."""
    global user_iden, crypto

    print("=" * 60)
    print("PoC 3: SMS Watch Mode")
    print("=" * 60)
    print()

    # Get user info
    user_iden, devices = await get_user_info()
    print(f"User iden: {user_iden}")
    print(f"Found {len(devices)} device(s):")
    for d in devices:
        if d.get("active"):
            print(f"  - {d.get('nickname', 'Unknown')} ({d.get('iden')})")

    # Set up crypto
    if E2E_PASSWORD:
        crypto = Crypto.from_password(E2E_PASSWORD, user_iden)
        print("E2E encryption configured")
    else:
        print("WARNING: E2E encryption NOT configured")

    print()
    print("Waiting for SMS...")
    print("(Send an SMS to your phone to test)")
    print()

    # Connect WebSocket with auto-reconnect
    uri = f"wss://stream.pushbullet.com/websocket/{ACCESS_TOKEN}"
    while True:
        try:
            async with websockets.connect(uri, ping_interval=20, ping_timeout=60) as ws:
                async for message in ws:
                    try:
                        data = json.loads(message)
                        await handle_message(data)
                    except json.JSONDecodeError:
                        print(f"Invalid JSON: {message}")
                    except Exception as e:
                        print(f"Error: {e}")
        except websockets.exceptions.ConnectionClosed as e:
            print(f"\nConnection lost: {e}. Reconnecting in 5s...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"\nWebSocket error: {e}. Reconnecting in 5s...")
            await asyncio.sleep(5)


async def send_sms_direct(phone_number: str, message: str) -> None:
    """Send an SMS directly (without watching first)."""
    global user_iden, crypto

    print("=" * 60)
    print("PoC 3: SMS Send Mode")
    print("=" * 60)
    print()

    # Get user info and devices
    user_iden, devices = await get_user_info()
    print(f"User iden: {user_iden}")

    # Find Android device
    android_devices = [d for d in devices if d.get("active") and d.get("has_sms")]
    if not android_devices:
        # Fallback: any active Android device
        android_devices = [
            d for d in devices if d.get("active") and "android" in d.get("type", "").lower()
        ]

    if not android_devices:
        print("ERROR: No Android device found")
        print("Available devices:")
        for d in devices:
            print(f"  - {d.get('nickname')}: {d.get('type')} (iden: {d.get('iden')})")
        return

    device = android_devices[0]
    print(f"Using device: {device.get('nickname')} ({device.get('iden')})")

    # Set up crypto
    if E2E_PASSWORD:
        crypto = Crypto.from_password(E2E_PASSWORD, user_iden)
        print("E2E encryption configured")

    print()

    # Send
    await send_sms(
        phone_number=phone_number,
        message=message,
        target_device_iden=device["iden"],
        source_user_iden=user_iden,
    )


def main():
    parser = argparse.ArgumentParser(description="Pushbullet SMS PoC")
    subparsers = parser.add_subparsers(dest="command", help="Command")

    # Watch command
    subparsers.add_parser("watch", help="Watch for incoming SMS")

    # Send command
    send_parser = subparsers.add_parser("send", help="Send an SMS")
    send_parser.add_argument("phone", help="Phone number to send to")
    send_parser.add_argument("message", help="Message to send")

    args = parser.parse_args()

    if args.command == "watch":
        try:
            asyncio.run(watch_sms())
        except KeyboardInterrupt:
            print("\nStopped")
    elif args.command == "send":
        asyncio.run(send_sms_direct(args.phone, args.message))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
