"""Gmail synchronization trigger, status, and history logs endpoints."""

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.repositories.email_repository import EmailRepository
from app.schemas.email_schemas import SyncLogOut, SyncTriggerResponse
from app.services.email_service import sync_gmail_account_sync

router = APIRouter(prefix="/sync", tags=["Synchronization"])


@router.post("/trigger", response_model=SyncTriggerResponse)
def trigger_sync(
    background_tasks: BackgroundTasks,
    full_sync: bool = Query(default=False, description="Force full window fetch instead of incremental history"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SyncTriggerResponse:
    """Trigger background Gmail email synchronization and classification."""
    repo = EmailRepository(db)
    account = repo.get_active_gmail_account()
    if account is None:
        raise HTTPException(
            status_code=400,
            detail="No active Gmail account connected. Connect Gmail in Settings first.",
        )

    recent_logs = repo.list_sync_logs(account_id=account.id, limit=1)
    if recent_logs and recent_logs[0].status == "running":
        return SyncTriggerResponse(
            status="already_running",
            sync_log_id=recent_logs[0].id,
            message="A Gmail synchronization job is already in progress.",
        )

    sync_type = "initial" if (full_sync or not account.history_id) else "incremental"
    sync_log = repo.create_sync_log(account_id=account.id, sync_type=sync_type)
    background_tasks.add_task(
        sync_gmail_account_sync,
        account.id,
        settings,
        sync_type,
        sync_log.id,
    )
    return SyncTriggerResponse(
        status="started",
        sync_log_id=sync_log.id,
        message=f"Started {sync_type} Gmail synchronization for {account.email_address}.",
    )


@router.get("/logs", response_model=List[SyncLogOut])
def get_sync_logs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[SyncLogOut]:
    """Return recent Gmail synchronization logs."""
    repo = EmailRepository(db)
    account = repo.get_active_gmail_account() or repo.get_latest_gmail_account()
    logs = repo.list_sync_logs(account_id=account.id if account else None, limit=limit)
    return [SyncLogOut.model_validate(log) for log in logs]

