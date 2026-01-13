# GitHub Issues for TDD Roadmap

This directory contains issue templates for the Pushbullet Linux client development roadmap.

## Quick Start

### Option 1: Create All Issues at Once (Recommended)

```bash
# Authenticate with GitHub first
gh auth login

# Run the script to create all issues
.github/ISSUES/create-issues.sh
```

### Option 2: Create Issues Manually

If you prefer to review each issue before creating:

```bash
# Create Issue #1
gh issue create \
  --title "Extract Crypto class into src/pushbullet_linux/crypto.py" \
  --body-file .github/ISSUES/01-extract-crypto-module.md \
  --label "phase-1,refactoring,tdd"

# Create Issue #2
gh issue create \
  --title "Create config.py with .env validation" \
  --body-file .github/ISSUES/02-create-config-module.md \
  --label "phase-1,tdd,config"

# ... and so on
```

### Option 3: Copy-Paste to GitHub Web UI

1. Go to https://github.com/Denubis/pushbullet-linux-headless-notifier/issues/new
2. Copy title from the `# Issue #N:` line
3. Copy the markdown content from the file
4. Add labels manually
5. Submit

## Issue Overview

| # | Title | Phase | Labels |
|---|-------|-------|--------|
| 1 | Extract Crypto Module | Phase 1 | `phase-1`, `refactoring`, `tdd` |
| 2 | Create Config Module | Phase 1 | `phase-1`, `tdd`, `config` |
| 3 | Create API Client | Phase 1 | `phase-1`, `tdd`, `api` |
| 4 | Create Notifications Module | Phase 1 | `phase-1`, `tdd`, `notifications` |
| 5 | GitHub Actions & Debian Packaging | Phase 3 | `phase-3`, `packaging`, `infrastructure` |

## Development Phases

### Phase 1: Core Refactoring (Issues #1-4)
Extract PoC code into reusable modules with TDD approach. Each issue includes:
- Tests to write first
- Implementation guidance
- Acceptance criteria

**Start with Issue #1** - it's the foundation for the package structure.

### Phase 2: Feature Completeness (Issues #6-9)
Not yet created - will include:
- WebSocket client integration
- Main daemon implementation
- SMS handling
- Link sharing

### Phase 3: Systemd & Packaging (Issue #5, #10-12)
Infrastructure for deployment:
- systemd user service
- Debian packaging
- GitHub Actions CI/CD

### Phase 4: Alpha Release (Issues #13-15)
Not yet created - will include:
- Stability testing
- Integration tests
- Documentation

## Notes

- Issues are ordered by dependency (later issues may depend on earlier ones)
- Each issue follows TDD: write tests first, then implement
- PoC scripts remain functional during refactoring
- Debian packaging is documented in Issue #5 but implemented in Phase 3

## Already Implemented

✅ PoC scripts working:
- poc/poc_websocket.py
- poc/poc_sms.py
- poc/poc_links.py
- tests/test_crypto.py

## Next Steps

1. Create these issues in GitHub
2. Start with Issue #1 (Crypto module extraction)
3. Follow TDD approach for each issue
4. Keep PoCs running while refactoring
