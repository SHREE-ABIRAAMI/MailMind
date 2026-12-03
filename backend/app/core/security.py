"""Security utilities: token encryption at rest and HMAC-signed OAuth state."""

import base64
import hashlib
import hmac
import json
import time
from typing import Any, Dict

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings


class SecurityError(Exception):
    """Raised when encryption, decryption, or signature verification fails."""


def _get_fernet(settings: Settings) -> Fernet:
    raw_key = settings.TOKEN_ENCRYPTION_KEY.strip()
    if raw_key:
        try:
            return Fernet(raw_key.encode("utf-8"))
        except Exception as exc:
            raise SecurityError("Invalid TOKEN_ENCRYPTION_KEY format; must be a Fernet key.") from exc

    if settings.APP_ENV.lower() == "production":
        raise SecurityError("TOKEN_ENCRYPTION_KEY must be set in production.")

    digest = hashlib.sha256(settings.APP_SECRET_KEY.encode("utf-8")).digest()
    derived = base64.urlsafe_b64encode(digest)
    return Fernet(derived)


def encrypt_secret(plaintext: str, settings: Settings) -> str:
    """Encrypt a sensitive token string for database persistence."""
    if not plaintext:
        return ""
    fernet = _get_fernet(settings)
    return fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str, settings: Settings) -> str:
    """Decrypt a stored token string."""
    if not ciphertext:
        return ""
    fernet = _get_fernet(settings)
    try:
        return fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise SecurityError("Failed to decrypt stored credential.") from exc


def create_signed_state(payload: Dict[str, Any], settings: Settings, ttl_seconds: int = 600) -> str:
    """Create an HMAC-signed, time-bounded OAuth state token."""
    body = {**payload, "exp": int(time.time()) + ttl_seconds}
    encoded_body = base64.urlsafe_b64encode(
        json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).decode("ascii")
    sig = hmac.new(
        settings.APP_SECRET_KEY.encode("utf-8"),
        encoded_body.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{encoded_body}.{sig}"


def verify_signed_state(token: str, settings: Settings) -> Dict[str, Any]:
    """Verify HMAC signature and expiry of an OAuth state token."""
    if "." not in token:
        raise SecurityError("Malformed OAuth state parameter.")
    encoded_body, provided_sig = token.rsplit(".", 1)
    expected_sig = hmac.new(
        settings.APP_SECRET_KEY.encode("utf-8"),
        encoded_body.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise SecurityError("Invalid OAuth state signature.")
    try:
        data = json.loads(base64.urlsafe_b64decode(encoded_body.encode("ascii")).decode("utf-8"))
    except Exception as exc:
        raise SecurityError("Corrupted OAuth state payload.") from exc
    if int(data.get("exp", 0)) < int(time.time()):
        raise SecurityError("Expired OAuth state token. Please restart Gmail connection.")
    return data

