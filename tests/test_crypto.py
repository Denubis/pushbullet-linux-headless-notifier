"""Tests for E2E encryption/decryption."""

from pushbullet_linux.crypto import Crypto


class TestKeyDerivation:
    """Test PBKDF2 key derivation."""

    def test_derive_key_returns_32_bytes(self):
        """Test that derived key is 32 bytes (256 bits)."""
        crypto = Crypto.from_password("password", "user123")
        assert len(crypto.key) == 32

    def test_derive_key_deterministic(self):
        """Test that same password/user produces same key."""
        crypto1 = Crypto.from_password("password", "user123")
        crypto2 = Crypto.from_password("password", "user123")
        assert crypto1.key == crypto2.key


class TestEncryptDecrypt:
    """Test AES-GCM encryption/decryption."""

    def test_round_trip(self):
        """Test that encrypt -> decrypt returns original data."""
        crypto = Crypto.from_password("test-password", "test-user")
        original = {"type": "mirror", "title": "Test", "body": "Hello"}

        encrypted = crypto.encrypt(original)
        decrypted = crypto.decrypt(encrypted)

        assert decrypted == original

    def test_wrong_key_fails(self):
        """Test that decryption fails with wrong key."""
        crypto1 = Crypto.from_password("password1", "user")
        crypto2 = Crypto.from_password("password2", "user")
        data = {"test": "data"}

        encrypted = crypto1.encrypt(data)

        try:
            crypto2.decrypt(encrypted)
            assert False, "Should have raised exception"
        except Exception:
            pass  # Expected - wrong key should fail decryption
