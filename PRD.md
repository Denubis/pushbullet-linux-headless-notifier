# Pushbullet Linux Client - Product Requirements Document

## Overview

A native Python daemon for receiving Pushbullet notifications on Linux/GNOME desktops with E2E encryption support.

## Problem Statement

Pushbullet's official Linux support is limited to a Chrome extension or the abandoned Electron-based pb-for-desktop (last updated 2020, no E2E encryption). Users need a lightweight, native solution that:

- Runs as a system service without a browser
- Supports end-to-end encryption
- Uses native GNOME notifications
- Has minimal resource footprint

## Target User

Linux desktop users (Ubuntu/GNOME) who use Pushbullet on their Android phone and want notifications mirrored to their desktop.

## Use Cases

### UC1: Phone Notifications (Critical)

**As a** user
**I want** to see my phone notifications on my desktop
**So that** I don't miss important alerts while working

**Acceptance Criteria:**

- Notifications appear as native GNOME popups
- Title, body, and app icon are displayed
- Notifications auto-dismiss after timeout or can be manually dismissed
- Dismissing on desktop dismisses on phone (bidirectional sync)

### UC2: SMS (Useful)

**As a** user
**I want** to read and reply to SMS from my desktop
**So that** I can respond without picking up my phone

**Acceptance Criteria:**

- SMS notifications show sender and message preview
- Reply action opens input dialog
- Replies are sent through the phone

### UC3: Link Sharing (Useful)

**As a** user
**I want** to send links between my phone and desktop
**So that** I can easily transfer URLs

**Acceptance Criteria:**

- Links sent from phone appear as notifications with clickable URL
- CLI command to send current clipboard URL to phone
- Links open in default browser when clicked

## Technical Requirements

### Must Have

- Python 3.14+ (uv-managed)
- E2E encryption (AES-256-GCM with PBKDF2 key derivation)
- WebSocket connection for real-time notifications
- Native notifications via notify-send
- systemd user service for auto-start
- Configuration via .env file

### Should Have

- PyGObject/libnotify for notification action buttons
- Reconnection with exponential backoff
- Logging to journald
- Memory usage under 100MB

### Could Have

- Tray icon for status
- Global hotkey for sending clipboard
- Notification filtering by app

### Won't Have (This Version)

- Universal clipboard sync
- File transfer UI (CLI only)
- Multi-account support

## Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                    pushbullet-linux                         │
├─────────────────────────────────────────────────────────────┤
│  main.py                                                    │
│    └─► WebSocket client ──► Decrypt ──► Notification        │
│         (websockets)         (crypto)    (notify-send)      │
│                                                             │
│  CLI commands:                                              │
│    pb send-link <url>                                       │
│    pb send-note <text>                                      │
│    pb sms <number> <message>                                │
├─────────────────────────────────────────────────────────────┤
│  Config: ~/.env or .env                                     │
│    PB_TOKEN=xxx                                             │
│    PB_E2E_PASSWORD=xxx                                      │
├─────────────────────────────────────────────────────────────┤
│  systemd: ~/.config/systemd/user/pushbullet.service         │
└─────────────────────────────────────────────────────────────┘
```

## Success Metrics

1. Notifications appear within 2 seconds of phone event
2. Zero missed notifications during 24h soak test
3. Memory usage stays under 100MB steady state
4. WebSocket reconnects successfully after network changes

## Timeline

### Phase 1: PoC Validation (Complete)

- [x] WebSocket connection
- [x] E2E decryption
- [x] Notification mirroring
- [x] Native notifications (notify-send)

### Phase 2: Core Features

- [ ] Full daemon implementation
- [ ] SMS receive/reply
- [ ] Link send/receive
- [ ] systemd integration

### Phase 3: Polish

- [ ] Notification actions (with PyGObject)
- [ ] Dismissal sync
- [ ] Stability/soak testing

## Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Pushbullet API changes | Low | High | Pin to known-working behavior, monitor API |
| GNOME notification limits | Medium | Medium | Test thoroughly, use libnotify if needed |
| WebSocket instability | Medium | Medium | Implement robust reconnection logic |

## References

- [Pushbullet API docs](https://docs.pushbullet.com/)
- [docs/](docs/) - Local API documentation
