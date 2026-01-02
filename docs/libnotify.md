# Libnotify (Notify 0.7)

Desktop notifications via DBus following FreeDesktop.org spec.

## Installation

```bash
# System packages (required for PyGObject)
sudo apt install libgirepository-2.0-dev gir1.2-notify-0.7

# Python package
uv add PyGObject
```

## Initialization

```python
import gi
gi.require_version('Notify', '0.7')
from gi.repository import Notify

# Must call before creating notifications
Notify.init("Pushbullet")
```

## Creating Notifications

```python
notification = Notify.Notification.new(
    summary="Title",           # Required
    body="Message body",       # Optional
    icon="dialog-information"  # Icon name or file path
)
notification.show()
```

## Urgency Levels

```python
from gi.repository import Notify

notification.set_urgency(Notify.Urgency.LOW)      # Silent/tray only
notification.set_urgency(Notify.Urgency.NORMAL)   # Standard popup
notification.set_urgency(Notify.Urgency.CRITICAL) # Always visible, stays until dismissed
```

## Timeout

```python
# Milliseconds
notification.set_timeout(5000)  # 5 seconds

# Special values
notification.set_timeout(Notify.EXPIRES_DEFAULT)  # Server decides
notification.set_timeout(Notify.EXPIRES_NEVER)    # Never auto-dismiss
```

## Action Buttons

```python
def on_action(notification, action_id, user_data):
    print(f"Action clicked: {action_id}")

notification.add_action(
    "action-id",     # Unique identifier
    "Button Label",  # Display text
    on_action,       # Callback function
    None             # Optional user data
)

# Clear all actions
notification.clear_actions()
```

## Close Signal

```python
def on_closed(notification):
    reason = notification.get_closed_reason()
    # reason values:
    # 1 = expired
    # 2 = dismissed by user
    # 3 = closed by call to close()
    # 4 = undefined/reserved
    print(f"Closed with reason: {reason}")

notification.connect("closed", on_closed)
```

## Programmatic Close

```python
notification.close()
```

## Update Existing Notification

```python
notification.update("New Title", "New Body", "new-icon")
notification.show()  # Must call show() again
```

## Complete Example

```python
import gi
gi.require_version('Notify', '0.7')
from gi.repository import Notify, GLib

Notify.init("Pushbullet")

def on_dismiss(notification, action, user_data):
    print("User dismissed notification")
    # Could sync dismissal to phone here

def on_closed(notification):
    reason = notification.get_closed_reason()
    print(f"Notification closed, reason={reason}")

notification = Notify.Notification.new(
    "Messages: John",
    "Hey, are you free later?",
    "dialog-information"
)
notification.set_urgency(Notify.Urgency.CRITICAL)
notification.set_timeout(10000)  # 10 seconds
notification.add_action("dismiss", "Dismiss", on_dismiss, None)
notification.connect("closed", on_closed)
notification.show()

# Run GLib main loop for callbacks to work
loop = GLib.MainLoop()
loop.run()
```

## Fallback: notify-send

When PyGObject isn't available, use command-line:

```bash
# Basic
notify-send "Title" "Body"

# With urgency (low, normal, critical)
notify-send -u critical "Title" "Body"

# With timeout (milliseconds)
notify-send -t 5000 "Title" "Body"

# With icon
notify-send -i /path/to/icon.png "Title" "Body"

# Combined
notify-send -u critical -t 10000 -i icon.png "Title" "Body"
```

## Related Documentation

- [ephemerals.md](ephemerals.md) - Notification mirror format
- [FreeDesktop Notification Spec](https://specifications.freedesktop.org/notification-spec/)
