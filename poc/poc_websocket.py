#!/usr/bin/env python3 -u
"""
PoC 1: WebSocket + E2E Decryption

Validates hypotheses:
- H1: WebSocket connects and stays alive
- H2: E2E decryption works with Python cryptography lib
- H4: Notification mirrors arrive via WebSocket
- H5: Mirror contains title, body, app name, icon

Usage:
    uv run poc/poc_websocket.py

Test procedure:
1. Run this script
2. Trigger a notification on your phone
3. Verify decrypted content appears in terminal

Expected output:
- "Connected to WebSocket" message
- "nop" heartbeats every ~30 seconds
- Decrypted notification mirrors when you trigger phone notifications
"""

import asyncio
import base64
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import httpx
    import websockets
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run: uv add websockets httpx cryptography python-dotenv")
    sys.exit(1)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # dotenv is optional if env vars are set directly


# Configuration (support multiple env var names)
ACCESS_TOKEN = os.environ.get("PUSHBULLET_ACCESS_TOKEN") or os.environ.get("PB_TOKEN")
E2E_PASSWORD = os.environ.get("PUSHBULLET_E2E_PASSWORD") or os.environ.get("PB_E2E_PASSWORD")

if not ACCESS_TOKEN:
    print("ERROR: PUSHBULLET_ACCESS_TOKEN not set in environment or .env")
    sys.exit(1)

if not E2E_PASSWORD:
    print("WARNING: PUSHBULLET_E2E_PASSWORD not set - encrypted messages will fail")


@dataclass
class Crypto:
    """E2E encryption/decryption handler."""

    key: bytes

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        """Derive encryption key from password and user iden."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256 bits
            salt=user_iden.encode("utf-8"),
            iterations=30000,
        )
        key = kdf.derive(password.encode("utf-8"))
        return cls(key=key)

    def decrypt(self, ciphertext_b64: str) -> dict:
        """Decrypt a Pushbullet encrypted message."""
        raw = base64.b64decode(ciphertext_b64)

        # Parse components
        version = chr(raw[0])
        if version != "1":
            raise ValueError(f"Unknown encryption version: {version}")

        tag = raw[1:17]  # 16 bytes
        iv = raw[17:29]  # 12 bytes
        ciphertext = raw[29:]

        # AES-GCM expects tag appended to ciphertext
        aesgcm = AESGCM(self.key)
        plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)

        return json.loads(plaintext.decode("utf-8"))


async def get_user_iden() -> str:
    """Fetch user info to get iden for encryption salt."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.pushbullet.com/v2/users/me",
            headers={"Access-Token": ACCESS_TOKEN},
        )
        resp.raise_for_status()
        data = resp.json()
        print(f"Logged in as: {data.get('name')} ({data.get('email')})")
        return data["iden"]


def format_mirror(push: dict) -> str:
    """Format a notification mirror for display."""
    lines = [
        "=" * 60,
        "NOTIFICATION MIRROR",
        "=" * 60,
        f"App: {push.get('application_name', 'Unknown')}",
        f"Package: {push.get('package_name', 'Unknown')}",
        f"Title: {push.get('title', '(no title)')}",
        f"Body: {push.get('body', '(no body)')}",
        f"Dismissable: {push.get('dismissable', False)}",
    ]

    if push.get("icon"):
        icon_size = len(push["icon"])
        lines.append(f"Icon: {icon_size} bytes (base64)")

    lines.append("=" * 60)
    return "\n".join(lines)


def format_push(push: dict) -> str:
    """Format any push type for display."""
    push_type = push.get("type", "unknown")

    if push_type == "mirror":
        return format_mirror(push)
    elif push_type == "dismissal":
        return f"[DISMISSAL] {push.get('package_name')} #{push.get('notification_id')}"
    elif push_type == "clip":
        return f"[CLIPBOARD] {push.get('body', '')[:50]}..."
    else:
        return f"[{push_type.upper()}] {json.dumps(push, indent=2)}"


async def handle_message(data: dict, crypto: Crypto | None) -> None:
    """Handle a WebSocket message."""
    msg_type = data.get("type")

    if msg_type == "nop":
        print("[nop] heartbeat")
        return

    if msg_type == "tickle":
        subtype = data.get("subtype")
        print(f"[tickle] subtype={subtype} - would fetch updates via REST")
        return

    if msg_type == "push":
        push = data.get("push", {})

        # Check if encrypted
        if push.get("encrypted"):
            if not crypto:
                print("[push] ENCRYPTED but no E2E password configured!")
                return

            try:
                ciphertext = push.get("ciphertext")
                decrypted = crypto.decrypt(ciphertext)
                print("[push] Decrypted successfully!")
                print(format_push(decrypted))
            except Exception as e:
                print(f"[push] Decryption FAILED: {e}")
                return
        else:
            print("[push] Unencrypted:")
            print(format_push(push))
        return

    print(f"[{msg_type}] Unknown message type: {json.dumps(data)}")


async def connect_websocket(crypto: Crypto | None) -> None:
    """Connect to Pushbullet WebSocket and listen for messages."""
    uri = f"wss://stream.pushbullet.com/websocket/{ACCESS_TOKEN}"

    print("Connecting to WebSocket...")

    async with websockets.connect(uri, ping_interval=20, ping_timeout=60) as ws:
        print("Connected to WebSocket! Waiting for messages...")
        print("(Trigger a notification on your phone to test)")
        print()

        async for message in ws:
            try:
                data = json.loads(message)
                await handle_message(data, crypto)
            except json.JSONDecodeError:
                print(f"Invalid JSON: {message}")
            except Exception as e:
                print(f"Error handling message: {e}")


async def main() -> None:
    """Main entry point."""
    print("=" * 60)
    print("PoC 1: WebSocket + E2E Decryption")
    print("=" * 60)
    print()

    # Get user iden for encryption
    user_iden = await get_user_iden()
    print(f"User iden: {user_iden}")

    # Set up crypto if password provided
    crypto = None
    if E2E_PASSWORD:
        crypto = Crypto.from_password(E2E_PASSWORD, user_iden)
        print("E2E encryption configured")
    else:
        print("E2E encryption NOT configured (no password)")

    print()

    # Connect and listen
    try:
        await connect_websocket(crypto)
    except KeyboardInterrupt:
        print("\nDisconnected")


if __name__ == "__main__":
    asyncio.run(main())
