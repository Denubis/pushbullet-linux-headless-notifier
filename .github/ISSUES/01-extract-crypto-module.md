# Issue #1: Extract Crypto class into src/pushbullet_linux/crypto.py

## Description
Extract the E2E encryption/decryption logic from PoC scripts into a reusable module in the main package structure.

## Background
Currently, the crypto implementation is duplicated across:
- `poc/poc_websocket.py` (lines 67-103)
- `poc/poc_sms.py` (lines 71-117)
- `tests/test_crypto.py` (standalone functions)

We need a single source of truth in `src/pushbullet_linux/crypto.py`.

## Tasks
- [ ] Create `src/pushbullet_linux/` directory structure
- [ ] Create `src/pushbullet_linux/__init__.py`
- [ ] Extract `Crypto` class into `src/pushbullet_linux/crypto.py`
- [ ] Update `tests/test_crypto.py` to import from new module
- [ ] Ensure all tests pass: `uv run pytest tests/test_crypto.py`
- [ ] Add module docstrings and type hints

## Implementation Details

### Module Structure
```python
# src/pushbullet_linux/crypto.py
"""E2E encryption/decryption for Pushbullet."""

import base64
import json
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


@dataclass
class Crypto:
    """E2E encryption/decryption handler using AES-256-GCM."""

    key: bytes

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        """Derive encryption key from password and user iden using PBKDF2."""
        ...

    def decrypt(self, ciphertext_b64: str) -> dict:
        """Decrypt a Pushbullet encrypted message."""
        ...

    def encrypt(self, data: dict) -> str:
        """Encrypt data for Pushbullet E2E."""
        ...
```

### Tests to Keep
Only test what we use:
- ✅ `test_derive_key_returns_32_bytes`
- ✅ `test_derive_key_deterministic`
- ✅ `test_round_trip` (encrypt + decrypt)
- ✅ `test_wrong_key_fails`
- ❌ Remove `test_different_password_different_key` (not needed)
- ❌ Remove `test_different_salt_different_key` (not needed)
- ❌ Remove `test_encrypted_format_starts_with_version` (internal detail)
- ❌ Remove `test_unicode_content` (covered by round_trip with unicode)

## Acceptance Criteria
- [ ] `from pushbullet_linux.crypto import Crypto` works
- [ ] All kept tests pass
- [ ] No PoC files modified yet (they can continue using their own implementations)
- [ ] Code has docstrings and type hints

## Labels
`phase-1`, `refactoring`, `tdd`
