# cryptography Library

Cryptographic primitives for Python. Used for Pushbullet E2E encryption.

## Installation

```bash
uv add cryptography
```

## PBKDF2 Key Derivation

Derive encryption key from password:

```python
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def derive_key(password: str, salt: str) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,              # 256 bits
        salt=salt.encode(),
        iterations=30000,       # Pushbullet uses 30,000
    )
    return kdf.derive(password.encode())

# Usage
key = derive_key("my-password", "user_iden")
```

### Parameters

| Parameter | Pushbullet Value | Description |
| --- | --- | --- |
| `algorithm` | SHA256 | Hash function |
| `length` | 32 | Output key size in bytes (256 bits) |
| `salt` | user_iden | Salt from `/v2/users/me` |
| `iterations` | 30000 | Work factor |

## AES-GCM Encryption

### Decryption

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def decrypt(key: bytes, iv: bytes, ciphertext: bytes, tag: bytes) -> bytes:
    aesgcm = AESGCM(key)
    # AESGCM expects tag appended to ciphertext
    return aesgcm.decrypt(iv, ciphertext + tag, None)

# Usage
plaintext = decrypt(key, iv, ciphertext, tag)
```

### Encryption

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt(key: bytes, plaintext: bytes) -> tuple[bytes, bytes, bytes]:
    iv = os.urandom(12)  # 96-bit IV
    aesgcm = AESGCM(key)
    encrypted = aesgcm.encrypt(iv, plaintext, None)
    # Returns ciphertext + tag
    ciphertext = encrypted[:-16]
    tag = encrypted[-16:]
    return iv, ciphertext, tag

# Usage
iv, ciphertext, tag = encrypt(key, b"Hello world")
```

### Parameters

| Parameter | Value | Description |
| --- | --- | --- |
| Key size | 256 bits (32 bytes) | From PBKDF2 |
| IV size | 96 bits (12 bytes) | Random per message |
| Tag size | 128 bits (16 bytes) | Authentication tag |

## Pushbullet Message Format

Encrypted messages are base64-encoded with structure:

```
┌─────────┬──────────┬────────────┬────────────┐
│ version │   tag    │     iv     │ ciphertext │
│ 1 byte  │ 16 bytes │  12 bytes  │  variable  │
└─────────┴──────────┴────────────┴────────────┘
```

### Complete Decrypt Implementation

```python
import base64
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def decrypt_pushbullet_message(ciphertext_b64: str, key: bytes) -> dict:
    raw = base64.b64decode(ciphertext_b64)

    # Parse components
    version = chr(raw[0])
    if version != "1":
        raise ValueError(f"Unknown version: {version}")

    tag = raw[1:17]        # 16 bytes
    iv = raw[17:29]        # 12 bytes
    ciphertext = raw[29:]  # Rest

    # Decrypt
    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)

    return json.loads(plaintext.decode())
```

### Complete Encrypt Implementation

```python
import base64
import json
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_pushbullet_message(data: dict, key: bytes) -> str:
    plaintext = json.dumps(data).encode()
    iv = os.urandom(12)

    aesgcm = AESGCM(key)
    encrypted = aesgcm.encrypt(iv, plaintext, None)

    ciphertext = encrypted[:-16]
    tag = encrypted[-16:]

    # Assemble: version + tag + iv + ciphertext
    result = b"1" + tag + iv + ciphertext

    return base64.b64encode(result).decode()
```

## Error Handling

```python
from cryptography.exceptions import InvalidTag

try:
    plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)
except InvalidTag:
    print("Decryption failed - wrong key or corrupted data")
```

## Related Documentation

- [encryption.md](encryption.md) - Pushbullet E2E encryption spec
- [Official docs](https://cryptography.io/)
