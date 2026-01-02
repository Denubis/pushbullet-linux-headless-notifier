#!/usr/bin/env python3 -u
"""
PoC 2: Native Notifications

Validates hypotheses:
- H6: notify-send displays notification acceptably
- H7: Notification actions work in GNOME
- H8: Dismissing on desktop dismisses on phone

Usage:
    uv run poc/poc_notify.py

This PoC tests:
1. Basic notification with icon
2. Notification with action buttons (if supported)
3. Using libnotify (gi.repository.Notify) for callbacks
"""

import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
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
    sys.exit(1)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Try to import GObject for proper notification handling
try:
    import gi

    gi.require_version("Notify", "0.7")
    from gi.repository import GLib, Notify

    HAS_LIBNOTIFY = True
except (ImportError, ValueError):
    HAS_LIBNOTIFY = False
    print("WARNING: PyGObject/libnotify not available, using notify-send fallback")


ACCESS_TOKEN = os.environ.get("PUSHBULLET_ACCESS_TOKEN") or os.environ.get("PB_TOKEN")
E2E_PASSWORD = os.environ.get("PUSHBULLET_E2E_PASSWORD") or os.environ.get("PB_E2E_PASSWORD")

if not ACCESS_TOKEN:
    print("ERROR: Access token not set")
    sys.exit(1)


class Crypto:
    def __init__(self, key: bytes):
        self.key = key

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=user_iden.encode("utf-8"),
            iterations=30000,
        )
        return cls(key=kdf.derive(password.encode("utf-8")))

    def decrypt(self, ciphertext_b64: str) -> dict:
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


async def get_user_iden() -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.pushbullet.com/v2/users/me",
            headers={"Access-Token": ACCESS_TOKEN},
        )
        resp.raise_for_status()
        return resp.json()["iden"]


async def send_dismissal(source_user_iden: str, package_name: str, notification_id: str):
    """Send dismissal to Pushbullet to dismiss on phone."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.pushbullet.com/v2/ephemerals",
            headers={"Access-Token": ACCESS_TOKEN},
            json={
                "type": "push",
                "push": {
                    "type": "dismissal",
                    "source_user_iden": source_user_iden,
                    "package_name": package_name,
                    "notification_id": notification_id,
                    "notification_tag": None,
                },
            },
        )
        if resp.status_code == 200:
            print(f"[dismissal] Sent dismissal for {package_name} #{notification_id}")
        else:
            print(f"[dismissal] Failed: {resp.status_code} {resp.text}")


def save_icon_to_temp(icon_b64: str) -> str | None:
    """Save base64 icon to temp file, return path."""
    if not icon_b64:
        return None
    try:
        icon_data = base64.b64decode(icon_b64)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(icon_data)
            return f.name
    except Exception as e:
        print(f"Failed to save icon: {e}")
        return None


def show_notification_simple(title: str, body: str, icon_path: str | None = None):
    """Show notification using notify-send (simple, no callbacks)."""
    # Use critical urgency to ensure popup, but add timeout so it auto-clears
    # -t is timeout in milliseconds (10000 = 10 seconds)
    cmd = ["notify-send", "-u", "critical", "-t", "10000", title, body]
    if icon_path:
        cmd.extend(["-i", icon_path])
    subprocess.run(cmd)
    print(f"[notify-send] Showed: {title}")


class NotificationManager:
    """Manage notifications with libnotify for action support."""

    def __init__(self):
        self.loop = None
        self.notifications = {}  # id -> (notification, mirror_data)

        if HAS_LIBNOTIFY:
            Notify.init("Pushbullet")
            print("[libnotify] Initialized")

    def show_notification(self, mirror: dict):
        """Show a notification for a mirror."""
        app_name = mirror.get("application_name", "Unknown")
        title = mirror.get("title", "")
        body = mirror.get("body", "")
        icon_b64 = mirror.get("icon")

        # Create display title
        display_title = f"{app_name}: {title}" if title else app_name

        # Save icon
        icon_path = save_icon_to_temp(icon_b64)

        if HAS_LIBNOTIFY:
            self._show_with_libnotify(display_title, body, icon_path, mirror)
        else:
            show_notification_simple(display_title, body, icon_path)

    def _show_with_libnotify(self, title: str, body: str, icon_path: str | None, mirror: dict):
        """Show notification with libnotify (supports actions)."""
        notification = Notify.Notification.new(title, body, icon_path or "dialog-information")

        # Store for later reference
        notif_id = mirror.get("notification_id", str(id(notification)))
        self.notifications[notif_id] = (notification, mirror)

        # Add dismiss action if dismissable
        if mirror.get("dismissable", False):
            notification.add_action(
                "dismiss",
                "Dismiss",
                self._on_dismiss_action,
                mirror,
            )

        notification.connect("closed", self._on_closed, mirror)

        notification.show()
        print(f"[libnotify] Showed: {title} (dismissable={mirror.get('dismissable', False)})")

    def _on_dismiss_action(self, notification, action, mirror):
        """Called when user clicks Dismiss action."""
        print(f"[action] Dismiss clicked for {mirror.get('package_name')}")
        asyncio.run(
            send_dismissal(
                mirror.get("source_user_iden", ""),
                mirror.get("package_name", ""),
                mirror.get("notification_id", ""),
            )
        )

    def _on_closed(self, notification, mirror):
        """Called when notification is closed."""
        reason = notification.get_closed_reason()
        print(f"[closed] Notification closed, reason={reason}")
        # reason 2 = dismissed by user
        # We could auto-dismiss on phone here too


async def handle_message(data: dict, crypto: Crypto | None, notif_mgr: NotificationManager):
    """Handle WebSocket message."""
    msg_type = data.get("type")

    if msg_type == "nop":
        print("[nop]")
        return

    if msg_type == "tickle":
        print(f"[tickle] {data.get('subtype')}")
        return

    if msg_type == "push":
        push = data.get("push", {})

        if push.get("encrypted"):
            if not crypto:
                print("[push] Encrypted but no password!")
                return
            try:
                push = crypto.decrypt(push.get("ciphertext"))
            except Exception as e:
                print(f"[push] Decryption failed: {e}")
                return

        push_type = push.get("type")

        if push_type == "mirror":
            print(f"[mirror] {push.get('application_name')}: {push.get('title')}")
            notif_mgr.show_notification(push)

        elif push_type == "dismissal":
            print(f"[dismissal] {push.get('package_name')} #{push.get('notification_id')}")

        else:
            print(f"[push] type={push_type}")


async def connect_and_listen(crypto: Crypto | None, notif_mgr: NotificationManager):
    """Connect to WebSocket and show notifications."""
    uri = f"wss://stream.pushbullet.com/websocket/{ACCESS_TOKEN}"

    print("Connecting to WebSocket...")
    async with websockets.connect(uri, ping_interval=20, ping_timeout=60) as ws:
        print("Connected! Trigger notifications on your phone...")
        print()

        async for message in ws:
            try:
                data = json.loads(message)
                await handle_message(data, crypto, notif_mgr)
            except Exception as e:
                print(f"Error: {e}")


async def main():
    print("=" * 60)
    print("PoC 2: Native Notifications")
    print("=" * 60)
    print()

    # Get user iden
    user_iden = await get_user_iden()
    print(f"User: {user_iden}")

    # Set up crypto
    crypto = None
    if E2E_PASSWORD:
        crypto = Crypto.from_password(E2E_PASSWORD, user_iden)
        print("E2E encryption configured")

    # Set up notification manager
    notif_mgr = NotificationManager()

    print()

    # If using libnotify, we need to run GLib main loop alongside asyncio
    if HAS_LIBNOTIFY:
        # Run GLib main loop in background for action callbacks
        import threading

        def run_glib():
            loop = GLib.MainLoop()
            loop.run()

        glib_thread = threading.Thread(target=run_glib, daemon=True)
        glib_thread.start()

    try:
        await connect_and_listen(crypto, notif_mgr)
    except KeyboardInterrupt:
        print("\nDisconnected")


if __name__ == "__main__":
    asyncio.run(main())
