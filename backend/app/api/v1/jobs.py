"""Phase 2 REST endpoints for dynamic job discovery, sources, freshness, and preferences."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.repositories.job_repository import JobRepository
from app.schemas.job_schemas import (
    JobDiscoveryRunOut,
    JobListingDetailOut,
    JobSearchTriggerRequest,
    JobSourceOut,
    JobSyncLogOut,
    PaginatedJobsOut,
    UserJobPreferenceOut,
    UserJobPreferenceUpdate,
)
from app.services.job_service import (
    get_job_sources_status,
    get_user_preferences,
    list_paginated_jobs,
    run_job_discovery,
    save_user_preferences,
    serialize_job_detail,
    verify_job_listing_freshness,
)

router = APIRouter(prefix="/jobs", tags=["Job Discovery"])


class ToggleSourceRequest(BaseModel):
    is_enabled: bool


@router.get("", response_model=PaginatedJobsOut)
def list_discovered_jobs(
    search: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    employment_type: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default=None),
    availability_status: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedJobsOut:
    """List persisted, deduplicated job listings with search and filters."""
    return list_paginated_jobs(
        db,
        search=search,
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        source=source,
        availability_status=availability_status,
        skill=skill,
        page=page,
        page_size=page_size,
    )


@router.post("/discover", response_model=JobDiscoveryRunOut)
def discover_jobs_on_demand(
    payload: JobSearchTriggerRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JobDiscoveryRunOut:
    """Fetch fresh job listings dynamically from external job APIs and deduplicate."""
    return run_job_discovery(db, settings, payload, trigger_type="on_demand")


@router.get("/sources", response_model=List[JobSourceOut])
def list_job_sources(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> List[JobSourceOut]:
    """List all external job sources and their availability status."""
    return get_job_sources_status(db, settings)


@router.patch("/sources/{slug}", response_model=JobSourceOut)
def toggle_job_source(
    slug: str,
    payload: ToggleSourceRequest,
    db: Session = Depends(get_db),
) -> JobSourceOut:
    """Enable or disable a specific external job source."""
    repo = JobRepository(db)
    src = repo.get_source_by_slug(slug)
    if src is None:
        raise HTTPException(status_code=404, detail="Job source not found.")
    src.is_enabled = payload.is_enabled
    db.commit()
    db.refresh(src)
    return JobSourceOut.model_validate(src)


@router.get("/sync/logs", response_model=List[JobSyncLogOut])
def list_job_sync_logs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[JobSyncLogOut]:
    """Return recent external job discovery sync runs."""
    repo = JobRepository(db)
    return [JobSyncLogOut.model_validate(log) for log in repo.list_job_sync_logs(limit=limit)]


@router.get("/preferences", response_model=UserJobPreferenceOut)
def read_job_preferences(db: Session = Depends(get_db)) -> UserJobPreferenceOut:
    """Retrieve the user's configured job discovery preferences."""
    return get_user_preferences(db)


@router.put("/preferences", response_model=UserJobPreferenceOut)
def update_job_preferences(
    payload: UserJobPreferenceUpdate,
    db: Session = Depends(get_db),
) -> UserJobPreferenceOut:
    """Save configurable user job discovery preferences."""
    return save_user_preferences(db, payload)


@router.get("/{job_id}", response_model=JobListingDetailOut)
def get_job_detail(job_id: str, db: Session = Depends(get_db)) -> JobListingDetailOut:
    """Return complete job listing details including all source links and freshness metadata."""
    repo = JobRepository(db)
    job = repo.get_job_by_id(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job listing not found.")
    return serialize_job_detail(job)


@router.post("/{job_id}/verify", response_model=JobListingDetailOut)
def verify_job_freshness(job_id: str, db: Session = Depends(get_db)) -> JobListingDetailOut:
    """Verify whether a job listing URL is still live or expired (404/410)."""
    try:
        return verify_job_listing_freshness(db, job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

