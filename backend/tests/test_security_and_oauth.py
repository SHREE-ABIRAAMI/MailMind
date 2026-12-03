"""Tests for Fernet token encryption, OAuth state signing, and Gmail OAuth endpoints."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from app.core.config import Settings
from app.core.security import (
    SecurityError,
    create_signed_state,
    decrypt_secret,
    encrypt_secret,
    verify_signed_state,
)
from app.integrations.gmail.oauth import OAuthExchangeResult
from app.repositories.email_repository import EmailRepository


def test_fernet_roundtrip_and_tamper_rejection(test_settings: Settings) -> None:
    secret = "ya29.test-access-token-value"
    encrypted = encrypt_secret(secret, test_settings)
    assert encrypted != secret
    assert decrypt_secret(encrypted, test_settings) == secret

    with pytest.raises(SecurityError):
        decrypt_secret(encrypted + "corrupted", test_settings)


def test_production_requires_explicit_encryption_key() -> None:
    prod_settings = Settings(APP_ENV="production", TOKEN_ENCRYPTION_KEY="")
    with pytest.raises(SecurityError):
        encrypt_secret("secret", prod_settings)


def test_signed_state_roundtrip_and_expiry(test_settings: Settings) -> None:
    state = create_signed_state({"purpose": "gmail_oauth"}, test_settings, ttl_seconds=60)
    payload = verify_signed_state(state, test_settings)
    assert payload["purpose"] == "gmail_oauth"

    with pytest.raises(SecurityError):
        verify_signed_state(state + "tamper", test_settings)

    expired = create_signed_state({"purpose": "gmail_oauth"}, test_settings, ttl_seconds=-10)
    with pytest.raises(SecurityError):
        verify_signed_state(expired, test_settings)


def test_gmail_connect_and_status_endpoints(client, test_settings: Settings) -> None:
    status_resp = client.get("/api/v1/auth/gmail/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["connected"] is False
    assert status_resp.json()["oauth_configured"] is True

    connect_resp = client.get("/api/v1/auth/gmail/connect")
    assert connect_resp.status_code == 200
    assert "accounts.google.com" in connect_resp.json()["auth_url"]


def test_gmail_connect_fails_cleanly_when_unconfigured(client, db_session) -> None:
    unconfigured = Settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="")
    client.app.dependency_overrides[
        __import__("app.core.config", fromlist=["get_settings"]).get_settings
    ] = lambda: unconfigured

    resp = client.get("/api/v1/auth/gmail/connect")
    assert resp.status_code == 400
    assert "GOOGLE_CLIENT_ID" in resp.json()["detail"]


def test_gmail_callback_persists_encrypted_tokens_and_disconnects(
    client, db_session, test_settings: Settings
) -> None:
    mock_result = OAuthExchangeResult(
        email_address="candidate@gmail.com",
        full_name="Test Candidate",
        access_token="access-123",
        refresh_token="refresh-456",
        token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )

    with patch(
        "app.api.v1.auth_gmail.exchange_code_for_credentials",
        return_value=mock_result,
    ), patch("app.api.v1.auth_gmail.sync_gmail_account_sync"):
        cb_resp = client.get(
            "/api/v1/auth/gmail/callback",
            params={"code": "auth-code", "state": "signed-state"},
            follow_redirects=False,
        )

    assert cb_resp.status_code == 307
    assert "gmail=connected" in cb_resp.headers["location"]

    repo = EmailRepository(db_session)
    account = repo.get_active_gmail_account()
    assert account is not None
    assert account.email_address == "candidate@gmail.com"
    assert account.encrypted_access_token != "access-123"
    assert decrypt_secret(account.encrypted_access_token, test_settings) == "access-123"
    assert decrypt_secret(account.encrypted_refresh_token or "", test_settings) == "refresh-456"

    with patch("app.api.v1.auth_gmail.revoke_oauth_token"):
        disc_resp = client.post("/api/v1/auth/gmail/disconnect")
    assert disc_resp.status_code == 200
    assert disc_resp.json()["status"] == "disconnected"
    assert disc_resp.json()["connected"] is False

