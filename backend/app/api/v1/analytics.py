"""Phase 7 REST endpoints for recruitment analytics, CSV/JSON exports, and system readiness."""

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.analytics.exporter import export_analytics_csv, export_analytics_json
from app.analytics.pipeline import compute_analytics_overview
from app.core.config import Settings, get_settings
from app.database.session import engine, get_db
from app.ml.recruitment_classifier.train import RECRUITMENT_BUNDLE_PATH
from app.models.base import utc_now
from app.models.email_models import ConnectedEmailAccount
from app.models.job_models import JobSource
from app.schemas.analytics_schemas import AnalyticsOverviewOut, SystemReadinessOut

router = APIRouter(tags=["Analytics & System"])


@router.get("/analytics/overview", response_model=AnalyticsOverviewOut)
def get_analytics_overview(
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewOut:
    """Return real database-backed analytics across emails, applications, job sources, skills, and schedule."""
    return compute_analytics_overview(db, days=days)


@router.get("/analytics/export")
def export_analytics(
    dataset: Literal["applications", "jobs", "schedule", "summary"] = Query(default="summary"),
    format: Literal["csv", "json"] = Query(default="json"),
    db: Session = Depends(get_db),
) -> Response:
    """Export real analytics reports in structured JSON or CSV format."""
    if format == "json" or dataset == "summary":
        payload = export_analytics_json(db)
        return Response(
            content=payload,
            media_type="application/json",
            headers={
                "Content-Disposition": 'attachment; filename="mailmind_analytics_summary.json"'
            },
        )
    try:
        csv_text, filename = export_analytics_csv(db, dataset)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/system/status", response_model=SystemReadinessOut)
def system_readiness_status(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SystemReadinessOut:
    """Return non-sensitive production readiness diagnostics across DB, ML, OAuth, and scheduler."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    gmail_connected = bool(
        db.execute(
            select(ConnectedEmailAccount.id).where(ConnectedEmailAccount.status == "connected")
        ).first()
    )
    enabled_sources = int(
        db.execute(
            select(func.count(JobSource.id)).where(JobSource.is_enabled.is_(True))
        ).scalar()
        or 0
    )

    scheduler = getattr(request.app.state, "scheduler", None)
    active_jobs = [job.id for job in scheduler.get_jobs()] if scheduler else []

    return SystemReadinessOut(
        status="ok" if db_ok else "degraded",
        phase=7,
        app_env=settings.APP_ENV,
        database_ok=db_ok,
        database_dialect=engine.dialect.name,
        gmail_oauth_configured=settings.gmail_oauth_configured,
        gmail_connected=gmail_connected,
        email_classifier_ready=Path(settings.EMAIL_CLASSIFIER_ARTIFACT_PATH).exists(),
        recruitment_classifier_ready=Path(RECRUITMENT_BUNDLE_PATH).exists(),
        enabled_job_sources=enabled_sources,
        active_scheduler_jobs=active_jobs,
        checked_at=utc_now(),
    )

