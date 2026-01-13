#!/bin/bash
# Script to create GitHub issues from markdown files
# Usage: ./create-issues.sh
# Requires: gh CLI authenticated (run `gh auth login` first)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Creating GitHub issues..."
echo

# Issue #1
echo "Creating Issue #1: Extract Crypto Module..."
gh issue create \
  --title "Extract Crypto class into src/pushbullet_linux/crypto.py" \
  --body-file "$SCRIPT_DIR/01-extract-crypto-module.md" \
  --label "phase-1,refactoring,tdd"

# Issue #2
echo "Creating Issue #2: Create Config Module..."
gh issue create \
  --title "Create config.py with .env validation" \
  --body-file "$SCRIPT_DIR/02-create-config-module.md" \
  --label "phase-1,tdd,config"

# Issue #3
echo "Creating Issue #3: Create API Client..."
gh issue create \
  --title "Create api.py REST client" \
  --body-file "$SCRIPT_DIR/03-create-api-client.md" \
  --label "phase-1,tdd,api"

# Issue #4
echo "Creating Issue #4: Create Notifications Module..."
gh issue create \
  --title "Create notifications.py abstraction" \
  --body-file "$SCRIPT_DIR/04-create-notifications-module.md" \
  --label "phase-1,tdd,notifications"

# Issue #5
echo "Creating Issue #5: GitHub Actions and Debian Packaging..."
gh issue create \
  --title "GitHub Actions CI/CD and Debian Packaging Setup" \
  --body-file "$SCRIPT_DIR/05-github-actions-debian-packaging.md" \
  --label "phase-3,packaging,infrastructure,documentation"

echo
echo "✓ All issues created successfully!"
echo "View them at: https://github.com/Denubis/pushbullet-linux-headless-notifier/issues"
