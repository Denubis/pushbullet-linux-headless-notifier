# Issue #4: Create notifications.py abstraction

## Description
Create a notifications module that wraps `notify-send` for desktop notifications with proper error handling.

## Background
PoC scripts call `subprocess.run(["notify-send", ...])` directly. We need a reusable abstraction with:
- Consistent interface
- Error handling when notify-send is missing
- Proper urgency levels and timeouts

## TDD Approach

### Tests to Write First
```python
# tests/test_notifications.py
from unittest.mock import Mock, patch
import subprocess

from pushbullet_linux.notifications import NotificationManager


def test_show_notification_calls_notify_send():
    """Test that show_notification calls notify-send with correct args."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(returncode=0)

        notifier = NotificationManager()
        notifier.show_notification("Test Title", "Test body")

        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "notify-send" in args
        assert "Test Title" in args
        assert "Test body" in args


def test_notification_handles_missing_notify_send():
    """Test graceful fallback when notify-send is missing."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = FileNotFoundError("notify-send not found")

        notifier = NotificationManager()
        # Should not raise, just log or ignore
        notifier.show_notification("Test", "Body")


def test_notification_with_urgency():
    """Test notification with urgency level."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(returncode=0)

        notifier = NotificationManager()
        notifier.show_notification("Test", "Body", urgency="critical", timeout=10000)

        args = mock_run.call_args[0][0]
        assert "-u" in args
        assert "critical" in args
        assert "-t" in args
        assert "10000" in args


def test_notification_with_icon():
    """Test notification with custom icon."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(returncode=0)

        notifier = NotificationManager()
        notifier.show_notification("Test", "Body", icon_path="/path/to/icon.png")

        args = mock_run.call_args[0][0]
        assert "-i" in args
        assert "/path/to/icon.png" in args
```

### Implementation
```python
# src/pushbullet_linux/notifications.py
"""Desktop notification management using notify-send."""

import logging
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationManager:
    """Manages desktop notifications via notify-send."""

    def __init__(self):
        """Initialize notification manager."""
        self._notify_send_available = self._check_notify_send()

    def _check_notify_send(self) -> bool:
        """Check if notify-send is available."""
        try:
            subprocess.run(
                ["notify-send", "--version"],
                capture_output=True,
                check=True,
                timeout=2,
            )
            return True
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            logger.warning("notify-send not available, notifications will be logged only")
            return False

    def show_notification(
        self,
        title: str,
        body: str,
        urgency: str = "normal",
        timeout: int = 10000,
        icon_path: Optional[str] = None,
    ) -> None:
        """Show a desktop notification.

        Args:
            title: Notification title
            body: Notification body
            urgency: Urgency level: "low", "normal", "critical"
            timeout: Display timeout in milliseconds
            icon_path: Optional path to icon file
        """
        if not self._notify_send_available:
            logger.info(f"[NOTIFICATION] {title}: {body}")
            return

        cmd = ["notify-send", "-u", urgency, "-t", str(timeout)]

        if icon_path:
            cmd.extend(["-i", icon_path])

        cmd.extend([title, body])

        try:
            subprocess.run(cmd, check=False, timeout=5)
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            logger.warning(f"Failed to show notification: {e}")
            logger.info(f"[NOTIFICATION] {title}: {body}")
```

## Tasks
- [ ] Write test file `tests/test_notifications.py` with all tests above
- [ ] Run tests (should fail): `uv run pytest tests/test_notifications.py`
- [ ] Implement `src/pushbullet_linux/notifications.py`
- [ ] Run tests (should pass): `uv run pytest tests/test_notifications.py`
- [ ] Add docstrings and type hints

## Acceptance Criteria
- [ ] All tests pass with mocked subprocess
- [ ] Graceful fallback when notify-send is missing
- [ ] Supports urgency levels and timeouts
- [ ] Supports custom icons
- [ ] Module is importable: `from pushbullet_linux.notifications import NotificationManager`

## Dependencies
- Depends on: #1 (for package structure)

## Labels
`phase-1`, `tdd`, `notifications`
