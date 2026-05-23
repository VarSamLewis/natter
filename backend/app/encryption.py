"""
Symmetric encryption for API keys stored in the database.

Uses Fernet (AES-128-CBC + HMAC-SHA256) from the cryptography package.
The encryption key is read from ENCRYPTION_KEY in .env.

If no key is configured, keys are stored as plaintext with a warning.
This allows the app to run without encryption configured while making
it obvious the feature needs to be set up.
"""

import base64
import logging

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings

logger = logging.getLogger(__name__)


def _get_fernet() -> Fernet | None:
    key = settings.encryption_key.strip()
    if not key:
        return None
    try:
        return Fernet(key.encode())
    except Exception as exc:
        logger.error("Invalid ENCRYPTION_KEY — keys will be stored plaintext: %s", exc)
        return None


def encrypt_key(plaintext: str) -> str:
    """Encrypt an API key string for DB storage. Returns ciphertext or plaintext if no key configured."""
    if not plaintext:
        return ""
    fernet = _get_fernet()
    if fernet is None:
        logger.warning("ENCRYPTION_KEY not set — storing API key as plaintext.")
        return plaintext
    return fernet.encrypt(plaintext.encode()).decode()


def decrypt_key(stored: str) -> str:
    """Decrypt a stored API key. Returns plaintext or the stored value if no key configured."""
    if not stored:
        return ""
    fernet = _get_fernet()
    if fernet is None:
        return stored
    try:
        return fernet.decrypt(stored.encode()).decode()
    except InvalidToken:
        logger.error("Failed to decrypt API key — token invalid or key mismatch.")
        return ""
