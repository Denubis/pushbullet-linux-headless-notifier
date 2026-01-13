# Issue #2: Create config.py with .env validation

## Description
Create a configuration module that loads and validates environment variables from `.env` file.

## Background
Currently, each PoC script loads config variables independently:
```python
ACCESS_TOKEN = os.environ.get("PUSHBULLET_ACCESS_TOKEN") or os.environ.get("PB_TOKEN")
E2E_PASSWORD = os.environ.get("PUSHBULLET_E2E_PASSWORD") or os.environ.get("PB_E2E_PASSWORD")
```

We need centralized config with validation.

## TDD Approach

### Tests to Write First
```python
# tests/test_config.py

def test_config_loads_env_vars(monkeypatch):
    """Test loading config from environment."""
    monkeypatch.setenv("PB_TOKEN", "o.test123")
    monkeypatch.setenv("PB_E2E_PASSWORD", "password")

    config = Config.from_env()
    assert config.access_token == "o.test123"
    assert config.e2e_password == "password"

def test_config_raises_on_missing_token(monkeypatch):
    """Test that missing access token raises error."""
    monkeypatch.delenv("PB_TOKEN", raising=False)
    monkeypatch.delenv("PUSHBULLET_ACCESS_TOKEN", raising=False)

    with pytest.raises(ValueError, match="access token"):
        Config.from_env()

def test_config_supports_both_var_names(monkeypatch):
    """Test that both PB_* and PUSHBULLET_* variable names work."""
    monkeypatch.setenv("PUSHBULLET_ACCESS_TOKEN", "o.test456")
    config = Config.from_env()
    assert config.access_token == "o.test456"

def test_config_e2e_password_optional(monkeypatch):
    """Test that E2E password is optional."""
    monkeypatch.setenv("PB_TOKEN", "o.test123")
    monkeypatch.delenv("PB_E2E_PASSWORD", raising=False)

    config = Config.from_env()
    assert config.access_token == "o.test123"
    assert config.e2e_password is None
```

### Implementation
```python
# src/pushbullet_linux/config.py
"""Configuration loading and validation."""

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class Config:
    """Application configuration."""

    access_token: str
    e2e_password: Optional[str] = None

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables.

        Supports both PB_* and PUSHBULLET_* prefixes.
        Raises ValueError if access token is not set.
        """
        load_dotenv()

        access_token = os.environ.get("PB_TOKEN") or os.environ.get("PUSHBULLET_ACCESS_TOKEN")
        if not access_token:
            raise ValueError(
                "Access token not found. Set PB_TOKEN or PUSHBULLET_ACCESS_TOKEN in .env"
            )

        e2e_password = os.environ.get("PB_E2E_PASSWORD") or os.environ.get("PUSHBULLET_E2E_PASSWORD")

        return cls(access_token=access_token, e2e_password=e2e_password)
```

## Tasks
- [ ] Write test file `tests/test_config.py` with all tests above
- [ ] Run tests (should fail): `uv run pytest tests/test_config.py`
- [ ] Implement `src/pushbullet_linux/config.py`
- [ ] Run tests (should pass): `uv run pytest tests/test_config.py`
- [ ] Add docstrings and type hints

## Acceptance Criteria
- [ ] All tests pass
- [ ] Config validates access token is present
- [ ] Config supports both variable name formats
- [ ] E2E password is optional
- [ ] Module is importable: `from pushbullet_linux.config import Config`

## Dependencies
- Depends on: #1 (for package structure)

## Labels
`phase-1`, `tdd`, `config`
