# End-to-End Encryption

Pushbullet uses client-side symmetric encryption. Keys never leave your devices.

## Overview

| Component | Algorithm/Value |
| --- | --- |
| Key derivation | PBKDF2-HMAC-SHA256 |
| Iterations | 30,000 |
| Salt | User's `iden` (from `/v2/users/me`) |
| Encryption | AES-256-GCM |
| IV size | 96 bits (12 bytes) |
| Tag size | 128 bits (16 bytes) |

## Key Derivation

```python
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def derive_key(password: str, user_iden: str) -> bytes:
    """Derive 256-bit encryption key from password and user iden."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,  # 256 bits
        salt=user_iden.encode("utf-8"),
        iterations=30000,
    )
    return kdf.derive(password.encode("utf-8"))
```

## Encrypted Message Format

Encrypted payloads are base64-encoded with this structure:

```text
┌─────────┬──────────┬────────────┬────────────┐
│ version │   tag    │     iv     │ ciphertext │
│ 1 byte  │ 16 bytes │  12 bytes  │  variable  │
└─────────┴──────────┴────────────┴────────────┘
```

- **version**: Always `"1"` (ASCII character, not byte value 1)
- **tag**: GCM authentication tag
- **iv**: Initialization vector
- **ciphertext**: Encrypted JSON data

## Decryption

```python
import base64
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def decrypt_message(ciphertext_b64: str, key: bytes) -> dict:
    """Decrypt a Pushbullet encrypted message."""
    raw = base64.b64decode(ciphertext_b64)

    # Parse components
    version = chr(raw[0])
    if version != "1":
        raise ValueError(f"Unknown encryption version: {version}")

    tag = raw[1:17]       # 16 bytes
    iv = raw[17:29]       # 12 bytes
    ciphertext = raw[29:]

    # AES-GCM expects tag appended to ciphertext
    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)

    return json.loads(plaintext.decode("utf-8"))
```

## Encryption (for sending)

```python
import os
import base64
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_message(data: dict, key: bytes) -> str:
    """Encrypt data for Pushbullet E2E."""
    plaintext = json.dumps(data).encode("utf-8")

    iv = os.urandom(12)  # 96-bit IV
    aesgcm = AESGCM(key)

    # AESGCM.encrypt returns ciphertext + tag
    encrypted = aesgcm.encrypt(iv, plaintext, None)

    # Split ciphertext and tag
    ciphertext = encrypted[:-16]
    tag = encrypted[-16:]

    # Assemble: version + tag + iv + ciphertext
    result = b"1" + tag + iv + ciphertext

    return base64.b64encode(result).decode("utf-8")
```

## Encrypted Ephemeral Format

When sending encrypted ephemerals, the structure changes:

### Unencrypted

```json
{
  "type": "push",
  "push": {
    "type": "mirror",
    "title": "Notification Title",
    "body": "Notification body"
  }
}
```

### Encrypted

```json
{
  "type": "push",
  "push": {
    "encrypted": true,
    "ciphertext": "MXxx...base64..."
  }
}
```

The entire inner `push` object (except `encrypted` and `ciphertext`) is encrypted.

## Complete Example

```python
import os
import base64
import json
from dataclasses import dataclass
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

@dataclass
class Crypto:
    key: bytes

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=user_iden.encode("utf-8"),
            iterations=30000,
        )
        key = kdf.derive(password.encode("utf-8"))
        return cls(key=key)

    def decrypt(self, ciphertext_b64: str) -> dict:
        raw = base64.b64decode(ciphertext_b64)

        version = chr(raw[0])
        if version != "1":
            raise ValueError(f"Unknown encryption version: {version}")

        tag = raw[1:17]
        iv = raw[17:29]
        ciphertext = raw[29:]

        aesgcm = AESGCM(self.key)
        plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)
        return json.loads(plaintext.decode("utf-8"))

    def encrypt(self, data: dict) -> str:
        plaintext = json.dumps(data).encode("utf-8")
        iv = os.urandom(12)

        aesgcm = AESGCM(self.key)
        encrypted = aesgcm.encrypt(iv, plaintext, None)

        ciphertext = encrypted[:-16]
        tag = encrypted[-16:]

        result = b"1" + tag + iv + ciphertext
        return base64.b64encode(result).decode("utf-8")
```

## Related Documentation

- [api-overview.md](api-overview.md) - Get `user_iden` from `/v2/users/me`
- [websocket.md](websocket.md) - Receiving encrypted messages
- [ephemerals.md](ephemerals.md) - Ephemeral message types to decrypt
