"""Gmail OAuth 2.0 connection, callback, status, and disconnect endpoints."""

from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import SecurityError, decrypt_secret, encrypt_secret
from app.database.session import get_db
from app.integrations.gmail.oauth import (
    GmailAuthError,
    exchange_code_for_credentials,
    generate_authorization_url,
    revoke_oauth_token,
)
from app.repositories.email_repository import EmailRepository
from app.schemas.email_schemas import GmailAccountStatusOut
from app.services.email_service import get_gmail_status, sync_gmail_account_sync

router = APIRouter(prefix="/auth/gmail", tags=["Gmail OAuth"])


@router.get("/status", response_model=GmailAccountStatusOut)
def gmail_connection_status(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GmailAccountStatusOut:
    """Return current Gmail connection and OAuth configuration status."""
    return get_gmail_status(db, settings)


@router.get("/connect")
def gmail_oauth_connect(
    redirect: bool = Query(default=False),
    settings: Settings = Depends(get_settings),
):
    """Generate Google OAuth 2.0 consent URL for read-only Gmail access."""
    try:
        auth_url, _state = generate_authorization_url(settings)
    except GmailAuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if redirect:
        return RedirectResponse(url=auth_url)
    return {"auth_url": auth_url}


@router.get("/callback")
def gmail_oauth_callback(
    background_tasks: BackgroundTasks,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Handle Google OAuth callback, persist encrypted tokens, and kick off initial sync."""
    base_redirect = f"{settings.FRONTEND_URL.rstrip('/')}/settings"
    if error:
        params = urlencode({"gmail": "error", "reason": error})
        return RedirectResponse(url=f"{base_redirect}?{params}")

    if not code or not state:
        params = urlencode({"gmail": "error", "reason": "Missing authorization code or state"})
        return RedirectResponse(url=f"{base_redirect}?{params}")

    try:
        result = exchange_code_for_credentials(code=code, state=state, settings=settings)
    except (GmailAuthError, SecurityError) as exc:
        params = urlencode({"gmail": "error", "reason": str(exc)})
        return RedirectResponse(url=f"{base_redirect}?{params}")

    repo = EmailRepository(db)
    user = repo.get_or_create_user(email=result.email_address, full_name=result.full_name)
    account = repo.upsert_gmail_account(
        user_id=user.id,
        email_address=result.email_address,
        encrypted_access_token=encrypt_secret(result.access_token, settings),
        encrypted_refresh_token=(
            encrypt_secret(result.refresh_token, settings) if result.refresh_token else None
        ),
        token_expiry=result.token_expiry,
        scopes=result.scopes,
    )
    repo.add_audit_record(
        user_id=user.id,
        entity_type="connected_email_account",
        entity_id=account.id,
        action="gmail_connected",
        metadata={"email_address": account.email_address},
    )

    sync_log = repo.create_sync_log(account_id=account.id, sync_type="initial")
    background_tasks.add_task(
        sync_gmail_account_sync,
        account.id,
        settings,
        "initial",
        sync_log.id,
    )

    params = urlencode({"gmail": "connected", "email": account.email_address})
    return RedirectResponse(url=f"{base_redirect}?{params}")


@router.post("/disconnect", response_model=GmailAccountStatusOut)
def gmail_disconnect(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GmailAccountStatusOut:
    """Revoke tokens best-effort and disconnect the active Gmail account."""
    repo = EmailRepository(db)
    account = repo.get_active_gmail_account()
    if account is None:
        raise HTTPException(status_code=404, detail="No connected Gmail account found.")

    try:
        if account.encrypted_access_token:
            revoke_oauth_token(decrypt_secret(account.encrypted_access_token, settings))
    except SecurityError:
        pass

    repo.disconnect_account(account)
    repo.add_audit_record(
        user_id=account.user_id,
        entity_type="connected_email_account",
        entity_id=account.id,
        action="gmail_disconnected",
        metadata={"email_address": account.email_address},
    )
    return get_gmail_status(db, settings)

