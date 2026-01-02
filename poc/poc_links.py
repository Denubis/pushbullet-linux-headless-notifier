#!/usr/bin/env python3 -u
"""
PoC 4: Link Sharing

Validates hypotheses:
- H12: Receive link pushes from phone
- H13: Send link to phone via POST /v2/pushes
- H14: Link sharing UX works

Usage:
    # Watch for incoming links
    uv run poc/poc_links.py watch

    # Send a link to all devices
    uv run poc/poc_links.py send https://example.com

    # Send a link with title
    uv run poc/poc_links.py send https://example.com --title "Check this out"

    # List recent pushes
    uv run poc/poc_links.py list

Test procedure:
1. Run 'uv run poc/poc_links.py watch'
2. Share a link to Pushbullet from your phone browser
3. Verify link appears in terminal
4. Test sending: 'uv run poc/poc_links.py send https://example.com'
5. Verify link appears on phone
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import httpx
    import websockets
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

if not ACCESS_TOKEN:
    print("ERROR: PUSHBULLET_ACCESS_TOKEN or PB_TOKEN not set")
    sys.exit(1)

# Track last modified for incremental sync
last_modified: float = 0


async def api_request(
    method: str,
    endpoint: str,
    params: dict | None = None,
    json_data: dict | None = None,
) -> dict:
    """Make an API request to Pushbullet."""
    async with httpx.AsyncClient() as client:
        resp = await client.request(
            method,
            f"https://api.pushbullet.com/v2{endpoint}",
            headers={"Access-Token": ACCESS_TOKEN},
            params=params,
            json=json_data,
        )
        resp.raise_for_status()
        if resp.status_code == 204 or not resp.text:
            return {}
        return resp.json()


async def get_pushes(modified_after: float | None = None) -> list[dict]:
    """Fetch pushes, optionally since a timestamp."""
    params = {"active": "true"}
    if modified_after:
        params["modified_after"] = str(modified_after)

    data = await api_request("GET", "/pushes", params=params)
    return data.get("pushes", [])


async def send_link(
    url: str,
    title: str | None = None,
    body: str | None = None,
    device_iden: str | None = None,
) -> dict:
    """Send a link push."""
    payload = {"type": "link", "url": url}
    if title:
        payload["title"] = title
    if body:
        payload["body"] = body
    if device_iden:
        payload["device_iden"] = device_iden

    return await api_request("POST", "/pushes", json_data=payload)


async def send_note(
    body: str,
    title: str | None = None,
    device_iden: str | None = None,
) -> dict:
    """Send a note push."""
    payload = {"type": "note", "body": body}
    if title:
        payload["title"] = title
    if device_iden:
        payload["device_iden"] = device_iden

    return await api_request("POST", "/pushes", json_data=payload)


def format_push(push: dict) -> str:
    """Format a push for display."""
    push_type = push.get("type", "unknown")
    created = datetime.fromtimestamp(push.get("created", 0))
    time_str = created.strftime("%H:%M:%S")

    if push_type == "link":
        title = push.get("title", "(no title)")
        url = push.get("url", "")
        body = push.get("body", "")
        lines = [
            f"[{time_str}] LINK: {title}",
            f"         URL: {url}",
        ]
        if body:
            lines.append(f"         {body}")
        return "\n".join(lines)

    elif push_type == "note":
        title = push.get("title", "(no title)")
        body = push.get("body", "")
        return f"[{time_str}] NOTE: {title}\n         {body}"

    elif push_type == "file":
        file_name = push.get("file_name", "unknown")
        file_url = push.get("file_url", "")
        return f"[{time_str}] FILE: {file_name}\n         {file_url}"

    else:
        return f"[{time_str}] {push_type.upper()}: {json.dumps(push)}"


def show_notification(push: dict) -> None:
    """Show a desktop notification for a push."""
    push_type = push.get("type", "unknown")

    if push_type == "link":
        title = push.get("title", "Link Received")
        url = push.get("url", "")
        subprocess.run(
            ["notify-send", "-u", "normal", "-t", "10000", title, url],
            check=False,
        )
    elif push_type == "note":
        title = push.get("title", "Note")
        body = push.get("body", "")
        subprocess.run(
            ["notify-send", "-u", "normal", "-t", "10000", title, body],
            check=False,
        )
    elif push_type == "file":
        file_name = push.get("file_name", "File")
        subprocess.run(
            ["notify-send", "-u", "normal", "-t", "10000", "File Received", file_name],
            check=False,
        )


async def handle_tickle(subtype: str) -> None:
    """Handle a tickle message by fetching new pushes."""
    global last_modified

    if subtype != "push":
        return

    pushes = await get_pushes(modified_after=last_modified)
    if not pushes:
        return

    print(f"\n--- New pushes ({len(pushes)}) ---")
    for push in reversed(pushes):  # Show oldest first
        print(format_push(push))
        show_notification(push)

        # Update last_modified
        modified = push.get("modified", 0)
        if modified > last_modified:
            last_modified = modified


async def watch_links() -> None:
    """Watch for incoming pushes via WebSocket."""
    global last_modified

    print("=" * 60)
    print("PoC 4: Link Watch Mode")
    print("=" * 60)
    print()

    # Get initial pushes to set last_modified
    pushes = await get_pushes()
    if pushes:
        last_modified = max(p.get("modified", 0) for p in pushes)
        print(f"Found {len(pushes)} existing pushes")
        print("Showing last 5:")
        for push in pushes[:5]:
            print(format_push(push))

    print()
    print("Waiting for new pushes...")
    print("(Share a link from your phone to test)")
    print()

    # Connect WebSocket with auto-reconnect
    uri = f"wss://stream.pushbullet.com/websocket/{ACCESS_TOKEN}"
    while True:
        try:
            async with websockets.connect(uri, ping_interval=20, ping_timeout=60) as ws:
                async for message in ws:
                    try:
                        data = json.loads(message)
                        msg_type = data.get("type")

                        if msg_type == "tickle":
                            await handle_tickle(data.get("subtype", ""))
                        elif msg_type == "nop":
                            pass  # Heartbeat
                        else:
                            print(f"[{msg_type}] {data}")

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


async def send_link_command(url: str, title: str | None, body: str | None) -> None:
    """Send a link and confirm."""
    print("=" * 60)
    print("PoC 4: Send Link")
    print("=" * 60)
    print()

    result = await send_link(url, title=title, body=body)
    print("Link sent successfully!")
    print(f"  URL: {url}")
    if title:
        print(f"  Title: {title}")
    if body:
        print(f"  Body: {body}")
    print(f"  Push iden: {result.get('iden')}")


async def list_pushes_command(limit: int) -> None:
    """List recent pushes."""
    print("=" * 60)
    print("Recent Pushes")
    print("=" * 60)
    print()

    pushes = await get_pushes()
    for push in pushes[:limit]:
        print(format_push(push))
        print()


def main():
    parser = argparse.ArgumentParser(description="Pushbullet Link Sharing PoC")
    subparsers = parser.add_subparsers(dest="command", help="Command")

    # Watch command
    subparsers.add_parser("watch", help="Watch for incoming pushes")

    # Send command
    send_parser = subparsers.add_parser("send", help="Send a link")
    send_parser.add_argument("url", help="URL to send")
    send_parser.add_argument("--title", "-t", help="Link title")
    send_parser.add_argument("--body", "-b", help="Link description")

    # List command
    list_parser = subparsers.add_parser("list", help="List recent pushes")
    list_parser.add_argument("--limit", "-n", type=int, default=10, help="Number of pushes")

    args = parser.parse_args()

    if args.command == "watch":
        try:
            asyncio.run(watch_links())
        except KeyboardInterrupt:
            print("\nStopped")
    elif args.command == "send":
        asyncio.run(send_link_command(args.url, args.title, args.body))
    elif args.command == "list":
        asyncio.run(list_pushes_command(args.limit))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
