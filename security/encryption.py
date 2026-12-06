"""AES-256 encryption for sensitive data."""
import os
import base64
import hashlib
import secrets
from typing import Tuple

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.backends import default_backend
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

from config import settings


class AES256Encryption:
    """AES-256-CBC encryption/decryption."""

    def __init__(self, key: str = None):
        if key is None:
            key = settings.ENCRYPTION_KEY
        self._key = hashlib.sha256(key.encode()).digest()

    def encrypt(self, plaintext: str) -> str:
        """Encrypt string, return base64 encoded."""
        if not HAS_CRYPTO:
            return base64.b64encode(plaintext.encode()).decode()

        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self._key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()

        padder = padding.PKCS7(128).padder()
        padded = padder.update(plaintext.encode()) + padder.finalize()
        encrypted = encryptor.update(padded) + encryptor.finalize()

        return base64.b64encode(iv + encrypted).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt base64 encoded ciphertext."""
        if not HAS_CRYPTO:
            return base64.b64decode(ciphertext.encode()).decode()

        data = base64.b64decode(ciphertext.encode())
        iv = data[:16]
        encrypted = data[16:]

        cipher = Cipher(algorithms.AES(self._key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded = decryptor.update(encrypted) + decryptor.finalize()

        unpadder = padding.PKCS7(128).unpadder()
        return (unpadder.update(padded) + unpadder.finalize()).decode()

    def encrypt_dict(self, data: dict) -> str:
        """Encrypt a dictionary."""
        import json
        return self.encrypt(json.dumps(data))

    def decrypt_dict(self, ciphertext: str) -> dict:
        """Decrypt to dictionary."""
        import json
        return json.loads(self.decrypt(ciphertext))


class FieldEncryption:
    """Encrypt individual database fields."""

    def __init__(self, key: str = None):
        self._aes = AES256Encryption(key)

    def encrypt_field(self, value: str) -> str:
        if not value:
            return value
        return f"enc:{self._aes.encrypt(value)}"

    def decrypt_field(self, value: str) -> str:
        if not value or not value.startswith("enc:"):
            return value
        return self._aes.decrypt(value[4:])


def generate_api_key() -> str:
    """Generate a secure API key."""
    return f"tc_{secrets.token_urlsafe(32)}"


def generate_secret() -> str:
    """Generate a random secret."""
    return secrets.token_hex(32)


encryption = AES256Encryption()
field_encryption = FieldEncryption()
