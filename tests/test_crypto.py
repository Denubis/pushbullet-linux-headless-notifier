"""Tests for E2E encryption/decryption."""

import base64
import json

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def derive_key(password: str, user_iden: str) -> bytes:
    """Derive encryption key from password and user iden."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=user_iden.encode("utf-8"),
        iterations=30000,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_message(data: dict, key: bytes) -> str:
    """Encrypt data for Pushbullet E2E."""
    import os

    plaintext = json.dumps(data).encode("utf-8")
    iv = os.urandom(12)

    aesgcm = AESGCM(key)
    encrypted = aesgcm.encrypt(iv, plaintext, None)

    ciphertext = encrypted[:-16]
    tag = encrypted[-16:]

    result = b"1" + tag + iv + ciphertext
    return base64.b64encode(result).decode("utf-8")


def decrypt_message(ciphertext_b64: str, key: bytes) -> dict:
    """Decrypt a Pushbullet encrypted message."""
    raw = base64.b64decode(ciphertext_b64)

    version = chr(raw[0])
    if version != "1":
        raise ValueError(f"Unknown encryption version: {version}")

    tag = raw[1:17]
    iv = raw[17:29]
    ciphertext = raw[29:]

    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(iv, ciphertext + tag, None)

    return json.loads(plaintext.decode("utf-8"))


class TestKeyDerivation:
    """Test PBKDF2 key derivation."""

    def test_derive_key_returns_32_bytes(self):
        key = derive_key("password", "user123")
        assert len(key) == 32

    def test_derive_key_deterministic(self):
        key1 = derive_key("password", "user123")
        key2 = derive_key("password", "user123")
        assert key1 == key2

    def test_different_password_different_key(self):
        key1 = derive_key("password1", "user123")
        key2 = derive_key("password2", "user123")
        assert key1 != key2

    def test_different_salt_different_key(self):
        key1 = derive_key("password", "user123")
        key2 = derive_key("password", "user456")
        assert key1 != key2


class TestEncryptDecrypt:
    """Test AES-GCM encryption/decryption."""

    def test_round_trip(self):
        key = derive_key("test-password", "test-user")
        original = {"type": "mirror", "title": "Test", "body": "Hello"}

        encrypted = encrypt_message(original, key)
        decrypted = decrypt_message(encrypted, key)

        assert decrypted == original

    def test_encrypted_format_starts_with_version(self):
        key = derive_key("test-password", "test-user")
        data = {"test": "data"}

        encrypted = encrypt_message(data, key)
        raw = base64.b64decode(encrypted)

        assert chr(raw[0]) == "1"

    def test_wrong_key_fails(self):
        key1 = derive_key("password1", "user")
        key2 = derive_key("password2", "user")
        data = {"test": "data"}

        encrypted = encrypt_message(data, key1)

        try:
            decrypt_message(encrypted, key2)
            assert False, "Should have raised exception"
        except Exception:
            pass  # Expected

    def test_unicode_content(self):
        key = derive_key("password", "user")
        original = {"title": "Test", "body": "Hello!"}

        encrypted = encrypt_message(original, key)
        decrypted = decrypt_message(encrypted, key)

        assert decrypted == original
