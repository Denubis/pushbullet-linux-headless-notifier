"""E2E encryption/decryption for Pushbullet.

Implements AES-256-GCM encryption with PBKDF2 key derivation,
compatible with Pushbullet's E2E encryption protocol.
"""

import base64
import json
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


@dataclass
class Crypto:
    """E2E encryption/decryption handler using AES-256-GCM.

    Attributes:
        key: 32-byte AES-256 encryption key derived from password
    """

    key: bytes

    @classmethod
    def from_password(cls, password: str, user_iden: str) -> "Crypto":
        """Derive encryption key from password and user iden using PBKDF2.

        Args:
            password: User's E2E encryption password
            user_iden: Pushbullet user identifier (used as salt)

        Returns:
            Crypto instance with derived key

        Example:
            >>> crypto = Crypto.from_password("my-password", "user123")
            >>> crypto.key
            b'\\x8c\\xf3...'  # 32 bytes
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256 bits
            salt=user_iden.encode("utf-8"),
            iterations=30000,
        )
        key = kdf.derive(password.encode("utf-8"))
        return cls(key=key)

    def decrypt(self, ciphertext_b64: str) -> dict:
        """Decrypt a Pushbullet encrypted message.

        Args:
            ciphertext_b64: Base64-encoded encrypted message from Pushbullet

        Returns:
            Decrypted message as dictionary

        Raises:
            ValueError: If encryption version is not supported
            cryptography.exceptions.InvalidTag: If decryption fails (wrong key)

        Example:
            >>> encrypted = "MXRhZ2l2Y2lwaGVydGV4dA=="
            >>> crypto.decrypt(encrypted)
            {"type": "mirror", "title": "Test"}
        """
        raw = base64.b64decode(ciphertext_b64)

        # Parse message format: version (1 byte) + tag (16 bytes) + iv (12 bytes) + ciphertext
        version = chr(raw[0])
        if version != "1":
            raise ValueError(f"Unknown encryption version: {version}")

        tag = raw[1:17]  # 16 bytes
        iv = raw[17:29]  # 12 bytes
        ciphertext = raw[29:]

        # AES-GCM expects tag appended to ciphertext
        aesgcm = AESGCM(self.key)
        plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)

        return json.loads(plaintext.decode("utf-8"))

    def encrypt(self, data: dict) -> str:
        """Encrypt data for Pushbullet E2E.

        Args:
            data: Dictionary to encrypt

        Returns:
            Base64-encoded encrypted message

        Example:
            >>> data = {"type": "mirror", "title": "Test"}
            >>> crypto.encrypt(data)
            "MXRhZ2l2Y2lwaGVydGV4dA=="
        """
        plaintext = json.dumps(data).encode("utf-8")
        iv = os.urandom(12)  # 96-bit IV for GCM

        aesgcm = AESGCM(self.key)
        encrypted = aesgcm.encrypt(iv, plaintext, None)

        # Split ciphertext and tag
        ciphertext = encrypted[:-16]
        tag = encrypted[-16:]

        # Format: version + tag + iv + ciphertext
        result = b"1" + tag + iv + ciphertext
        return base64.b64encode(result).decode("utf-8")
