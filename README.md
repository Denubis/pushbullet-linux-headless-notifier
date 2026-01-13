# Pushbullet Linux Client

Native Python daemon for receiving Pushbullet notifications on Linux/GNOME desktops with end-to-end encryption support.

## Overview

A lightweight alternative to Pushbullet's Chrome extension for Linux users. Connects via WebSocket to receive real-time notifications from your phone, with full support for Pushbullet's E2E encryption.

## Features

- **Notification Mirroring** - Receive Android notifications on your desktop with app icons
- **SMS** - View and reply to text messages from your desktop
- **Link Sharing** - Send and receive links between devices
- **E2E Encryption** - AES-256-GCM encryption with PBKDF2 key derivation
- **Native Notifications** - Uses GNOME's notification system via notify-send

## Requirements

- Python 3.14+
- Linux with GNOME (or any desktop supporting notify-send)
- [uv](https://docs.astral.sh/uv/) package manager
- Pushbullet account with access token

## Installation

```bash
git clone <repo-url>
cd pushbullet
uv sync
```

For advanced notification features (action buttons), install PyGObject:

```bash
sudo apt install libgirepository-2.0-dev
uv add PyGObject
```

## Configuration

Create a `.env` file in the project root:

```bash
PB_TOKEN=your_pushbullet_access_token
PB_E2E_PASSWORD=your_encryption_password
```

Get your access token from [Pushbullet Settings](https://www.pushbullet.com/#settings).

## Usage

Run the WebSocket notification watcher:

```bash
uv run python poc/poc_websocket.py
```

Run tests:

```bash
uv run pytest
```

## Documentation

See [docs/](docs/) for detailed API documentation and implementation guides.

## Development

```bash
# Install dev dependencies
uv sync

# Run linter
uv run ruff check .

# Run tests
uv run pytest
```
