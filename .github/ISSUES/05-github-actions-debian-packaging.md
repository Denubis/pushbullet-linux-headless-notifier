# Issue #5: GitHub Actions CI/CD and Debian Packaging Setup

## Description
Document and implement GitHub Actions workflows for:
1. Running tests on every push/PR
2. Building .deb packages on releases
3. Debian package structure for systemd service integration

This is a documentation and setup issue - creates the infrastructure for future releases.

## Part 1: Debian Package Structure

### Required Files

#### debian/control
```
Source: pushbullet-linux
Section: utils
Priority: optional
Maintainer: Your Name <your.email@example.com>
Build-Depends: debhelper-compat (= 13),
               dh-python,
               python3-all,
               python3-setuptools,
               python3-pip
Standards-Version: 4.6.0
Homepage: https://github.com/Denubis/pushbullet-linux-headless-notifier

Package: pushbullet-linux
Architecture: all
Depends: ${python3:Depends},
         ${misc:Depends},
         python3-websockets,
         python3-httpx,
         python3-cryptography,
         python3-dotenv,
         libnotify-bin
Description: Native Pushbullet client for Linux with E2E encryption
 A lightweight Python daemon for receiving Pushbullet notifications on
 Linux/GNOME desktops with end-to-end encryption support.
 .
 Features:
  - Notification mirroring from Android
  - SMS receive and reply
  - Link sharing between devices
  - AES-256-GCM end-to-end encryption
```

#### debian/rules
```makefile
#!/usr/bin/make -f

export PYBUILD_NAME=pushbullet-linux

%:
	dh $@ --with python3 --buildsystem=pybuild

override_dh_auto_install:
	dh_auto_install
	# Install systemd user service
	mkdir -p debian/pushbullet-linux/usr/lib/systemd/user
	install -m 644 systemd/pushbullet.service debian/pushbullet-linux/usr/lib/systemd/user/
```

#### debian/changelog
```
pushbullet-linux (0.1.0-1) unstable; urgency=medium

  * Initial release
  * WebSocket notification mirroring
  * E2E encryption support
  * SMS receive/reply
  * Link sharing

 -- Your Name <your.email@example.com>  Mon, 13 Jan 2026 00:00:00 +0000
```

#### debian/install
```
# Optional: install additional files
# .env.example etc/pushbullet-linux/
```

#### debian/pushbullet.service (systemd user service)
```ini
[Unit]
Description=Pushbullet Linux Notification Daemon
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 -m pushbullet_linux daemon
Restart=on-failure
RestartSec=10
Environment="PYTHONUNBUFFERED=1"

# Load config from user's home
EnvironmentFile=-%h/.config/pushbullet-linux/config.env

[Install]
WantedBy=default.target
```

Alternative location: `systemd/pushbullet.service` (referenced in debian/rules)

### Building Locally
```bash
# Install build dependencies
sudo apt-get install debhelper dh-python python3-all python3-setuptools devscripts

# Build package (from repo root)
dpkg-buildpackage -us -uc -b

# Result: ../pushbullet-linux_0.1.0-1_all.deb
```

### Installing
```bash
sudo dpkg -i pushbullet-linux_0.1.0-1_all.deb
sudo apt-get install -f  # Fix dependencies if needed

# User setup
mkdir -p ~/.config/pushbullet-linux
cat > ~/.config/pushbullet-linux/config.env << EOF
PB_TOKEN=your_token_here
PB_E2E_PASSWORD=your_password_here
EOF

# Enable and start service
systemctl --user enable pushbullet.service
systemctl --user start pushbullet.service

# Check status
systemctl --user status pushbullet.service
journalctl --user -u pushbullet.service -f
```

## Part 2: GitHub Actions Workflows

### .github/workflows/test.yml
```yaml
name: Tests

on:
  push:
    branches: [ main, claude/* ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.14"]

    steps:
    - uses: actions/checkout@v4

    - name: Install uv
      uses: astral-sh/setup-uv@v4
      with:
        version: "latest"

    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v5
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: uv sync

    - name: Run tests
      run: uv run pytest -v

    - name: Run linter
      run: uv run ruff check .
```

### .github/workflows/build-deb.yml
```yaml
name: Build Debian Package

on:
  release:
    types: [created]
  push:
    tags:
      - 'v*'

jobs:
  build-deb:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v4

    - name: Install build dependencies
      run: |
        sudo apt-get update
        sudo apt-get install -y debhelper dh-python python3-all python3-setuptools devscripts

    - name: Update version in debian/changelog
      run: |
        VERSION=${GITHUB_REF#refs/tags/v}
        dch -v "${VERSION}-1" "Release ${VERSION}" --distribution unstable

    - name: Build package
      run: dpkg-buildpackage -us -uc -b

    - name: Get package filename
      id: package
      run: |
        PKG=$(ls ../pushbullet-linux_*.deb)
        echo "filename=$(basename $PKG)" >> $GITHUB_OUTPUT
        echo "filepath=$PKG" >> $GITHUB_OUTPUT

    - name: Upload to release
      uses: actions/upload-release-asset@v1
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      with:
        upload_url: ${{ github.event.release.upload_url }}
        asset_path: ${{ steps.package.outputs.filepath }}
        asset_name: ${{ steps.package.outputs.filename }}
        asset_content_type: application/vnd.debian.binary-package
```

### Alternative: Using Python Package GitHub Action

For simpler automation, use the [Python Package GitHub Action](https://github.com/marketplace/actions/python-package-github-action):

```yaml
name: Build Package

on:
  release:
    types: [created]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - uses: hmajid2301/python-package-github-action@v1
      with:
        python-version: '3.14'
        package-type: 'deb'  # Creates .deb with FPM
```

## Part 3: pyproject.toml Updates

Add entry point for command-line usage:

```toml
[project.scripts]
pushbullet = "pushbullet_linux.__main__:main"

[project]
# ... existing fields ...
```

## Tasks
- [ ] Create `debian/` directory structure
- [ ] Write `debian/control` with dependencies
- [ ] Write `debian/rules` with dh_installsystemd
- [ ] Write `debian/changelog` (initial entry)
- [ ] Create `systemd/pushbullet.service` user service file
- [ ] Create `.github/workflows/test.yml` for CI
- [ ] Create `.github/workflows/build-deb.yml` for releases
- [ ] Test local build: `dpkg-buildpackage -us -uc -b`
- [ ] Document installation process in README.md
- [ ] Update pyproject.toml with entry point

## Acceptance Criteria
- [ ] Can build .deb locally with `dpkg-buildpackage`
- [ ] Package installs systemd service to `/usr/lib/systemd/user/`
- [ ] After install, user can: `systemctl --user enable pushbullet.service`
- [ ] GitHub Actions runs tests on every push
- [ ] GitHub Actions builds .deb on releases
- [ ] .deb is attached to GitHub release automatically

## Documentation References
- [Debian Wiki - systemd Packaging](https://wiki.debian.org/Teams/pkg-systemd/Packaging)
- [dh_installsystemd manpage](https://manpages.debian.org/testing/debhelper/dh_installsystemd.1.en.html)
- [Python Packaging Guide - GitHub Actions](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)
- [Johal.in - Python Dh Sequences](https://johal.in/debian-debhelper-python-dh-sequences-for-package-building-automation/)

## Labels
`phase-3`, `packaging`, `infrastructure`, `documentation`

## Notes
- This issue documents the packaging approach - implementation happens in Phase 3
- Debian packaging chosen over Flatpak because systemd services are required
- User service (not system service) to run per-user, accessing per-user config
