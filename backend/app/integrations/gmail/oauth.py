"""Google OAuth 2.0 authentication, token encryption, refresh, and revocation."""

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from typing import List, Optional, Tuple

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import httpx

from app.core.config import Settings
from app.core.security import (
    create_signed_state,
    decrypt_secret,
    encrypt_secret,
    verify_signed_state,
)
from app.models.email_models import ConnectedEmailAccount
from app.repositories.email_repository import EmailRepository

logger = logging.getLogger(__name__)

GMAIL_SCOPES: List[str] = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]


class GmailAuthError(Exception):
    """Raised when Gmail OAuth configuration, token exchange, or refresh fails."""


@dataclass
class OAuthExchangeResult:
    email_address: str
    full_name: Optional[str]
    access_token: str
    refresh_token: Optional[str]
    token_expiry: Optional[datetime]
    scopes: List[str]


def _client_config(settings: Settings) -> dict:
    if not settings.gmail_oauth_configured:
        raise GmailAuthError(
            "Google OAuth credentials are not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env."
        )
    return {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
        }
    }


def _build_flow(settings: Settings, state: Optional[str] = None) -> Flow:
    flow = Flow.from_client_config(
        _client_config(settings),
        scopes=GMAIL_SCOPES,
        state=state,
    )
    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
    return flow


def generate_authorization_url(settings: Settings) -> Tuple[str, str]:
    """Generate Google OAuth consent URL with HMAC-signed CSRF state."""
    state = create_signed_state({"purpose": "gmail_oauth"}, settings, ttl_seconds=600)
    flow = _build_flow(settings, state=state)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return auth_url, state


def exchange_code_for_credentials(
    *, code: str, state: str, settings: Settings
) -> OAuthExchangeResult:
    """Validate state, exchange OAuth code for tokens, and fetch authenticated Gmail identity."""
    verify_signed_state(state, settings)
    flow = _build_flow(settings, state=state)
    try:
        flow.fetch_token(code=code)
    except Exception as exc:
        logger.warning("Failed to exchange OAuth authorization code: %s", type(exc).__name__)
        raise GmailAuthError("OAuth token exchange failed. Please try connecting again.") from exc

    creds = flow.credentials
    if not creds or not creds.token:
        raise GmailAuthError("Google did not return a valid access token.")

    email_address: Optional[str] = None
    full_name: Optional[str] = None
    try:
        oauth_service = build("oauth2", "v2", credentials=creds, cache_discovery=False)
        userinfo = oauth_service.userinfo().get().execute()
        email_address = userinfo.get("email")
        full_name = userinfo.get("name")
    except Exception:
        gmail_service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        profile = gmail_service.users().getProfile(userId="me").execute()
        email_address = profile.get("emailAddress")

    if not email_address:
        raise GmailAuthError("Could not determine authenticated Gmail email address.")

    expiry = creds.expiry
    if expiry is not None and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    granted_scopes = list(creds.scopes) if creds.scopes else list(GMAIL_SCOPES)
    return OAuthExchangeResult(
        email_address=email_address.lower(),
        full_name=full_name,
        access_token=creds.token,
        refresh_token=creds.refresh_token,
        token_expiry=expiry,
        scopes=granted_scopes,
    )


def get_valid_credentials(
    account: ConnectedEmailAccount,
    settings: Settings,
    repo: EmailRepository,
) -> Credentials:
    """Decrypt stored OAuth credentials and refresh automatically if expired."""
    if account.status == "disconnected":
        raise GmailAuthError("Gmail account is disconnected.")

    access_token = decrypt_secret(account.encrypted_access_token, settings)
    refresh_token = (
        decrypt_secret(account.encrypted_refresh_token, settings)
        if account.encrypted_refresh_token
        else None
    )
    if not access_token and not refresh_token:
        repo.mark_account_status(account, "reauth_required", "Missing stored OAuth tokens.")
        raise GmailAuthError("Stored OAuth credentials missing; please reconnect Gmail.")

    expiry_naive = (
        account.token_expiry.astimezone(timezone.utc).replace(tzinfo=None)
        if account.token_expiry
        else None
    )

    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=account.scopes_json or GMAIL_SCOPES,
        expiry=expiry_naive,
    )

    if creds.expired or not creds.token:
        if not creds.refresh_token:
            repo.mark_account_status(
                account,
                "reauth_required",
                "Access token expired and no refresh token is available.",
            )
            raise GmailAuthError("Session expired. Please reconnect your Gmail account.")
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            repo.mark_account_status(
                account,
                "reauth_required",
                "Google OAuth refresh token expired or was revoked.",
            )
            raise GmailAuthError(
                "Gmail refresh token expired or revoked. Please reconnect Gmail."
            ) from exc

        new_expiry = (
            creds.expiry.replace(tzinfo=timezone.utc)
            if creds.expiry and creds.expiry.tzinfo is None
            else creds.expiry
        )
        repo.update_account_tokens(
            account,
            encrypted_access_token=encrypt_secret(creds.token, settings),
            token_expiry=new_expiry,
        )

    return creds


def revoke_oauth_token(token: str) -> None:
    """Best-effort token revocation with Google OAuth endpoint."""
    if not token:
        return
    try:
        httpx.post(
            "https://oauth2.googleapis.com/revoke",
            params={"token": token},
            headers={"content-type": "application/x-www-form-urlencoded"},
            timeout=5.0,
        )
    except Exception as exc:
        logger.info("Non-fatal error revoking OAuth token: %s", type(exc).__name__)

