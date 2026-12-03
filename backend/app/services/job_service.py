"""Business orchestration for dynamic job discovery, deduplication, freshness, and preferences."""

import logging
import math
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.seed import seed_job_sources
from app.database.session import SessionLocal
from app.integrations.job_sources.base import (
    JobSearchQuery,
    JobSourceError,
    clear_job_api_cache,
)
from app.integrations.job_sources.registry import get_job_adapter_map
from app.models.base import utc_now
from app.models.job_models import JobListing, UserJobPreference
from app.repositories.job_repository import JobRepository
from app.schemas.job_schemas import (
    JobDiscoveryRunOut,
    JobListingDetailOut,
    JobListingSourceOut,
    JobListingSummaryOut,
    JobSearchTriggerRequest,
    JobSourceOut,
    JobSyncLogOut,
    PaginatedJobsOut,
    UserJobPreferenceOut,
    UserJobPreferenceUpdate,
)

logger = logging.getLogger(__name__)


def serialize_job_summary(job: JobListing) -> JobListingSummaryOut:
    return JobListingSummaryOut(
        id=job.id,
        title=job.title,
        company_name=job.company_name,
        location=job.location,
        work_mode=job.work_mode,
        employment_type=job.employment_type,
        experience_level=job.experience_level,
        salary_text=job.salary_text,
        original_url=job.original_url,
        primary_source_slug=job.primary_source.slug,
        primary_source_name=job.primary_source.name,
        source_count=len(job.source_records) or 1,
        skills=sorted({s.skill_name for s in job.skills}),
        published_at=job.published_at,
        first_discovered_at=job.first_discovered_at,
        last_verified_at=job.last_verified_at,
        availability_status=job.availability_status,
    )


def serialize_job_detail(job: JobListing) -> JobListingDetailOut:
    summary = serialize_job_summary(job)
    sources = [
        JobListingSourceOut(
            source_slug=sr.source.slug,
            source_name=sr.source.name,
            external_job_id=sr.external_job_id,
            original_url=sr.original_url,
            attribution_text=sr.source.attribution_text,
            last_seen_at=sr.last_seen_at,
        )
        for sr in job.source_records
    ]
    return JobListingDetailOut(
        **summary.model_dump(),
        description_text=job.description_text,
        description_html_sanitized=job.description_html_sanitized,
        source_updated_at=job.source_updated_at,
        expires_at=job.expires_at,
        sources=sources,
    )


def serialize_preferences(pref: UserJobPreference) -> UserJobPreferenceOut:
    return UserJobPreferenceOut(
        target_roles=pref.target_roles_json or [],
        preferred_skills=pref.preferred_skills_json or [],
        experience_level=pref.experience_level,
        preferred_locations=pref.preferred_locations_json or [],
        work_modes=pref.work_modes_json or [],
        employment_types=pref.employment_types_json or [],
        min_salary=pref.min_salary,
        salary_currency=pref.salary_currency,
        auto_sync_enabled=pref.auto_sync_enabled,
        updated_at=pref.updated_at,
    )


def run_job_discovery(
    db: Session,
    settings: Settings,
    request: JobSearchTriggerRequest,
    trigger_type: str = "on_demand",
) -> JobDiscoveryRunOut:
    """Fetch jobs across enabled external sources with fault isolation and deduplication."""
    if request.bypass_cache:
        clear_job_api_cache()

    sources_by_slug = seed_job_sources(db, settings)
    repo = JobRepository(db)
    adapters = get_job_adapter_map()

    selected_slugs = (
        [s.lower() for s in request.sources]
        if request.sources
        else list(adapters.keys())
    )

    sync_log = repo.create_job_sync_log(
        source_id=None,
        trigger_type=trigger_type,
        query_params={
            "keywords": request.keywords,
            "location": request.location,
            "employment_type": request.employment_type,
            "work_mode": request.work_mode,
            "sources": selected_slugs,
        },
    )

    total_fetched = 0
    total_new = 0
    total_deduped = 0
    source_results: List[Dict[str, Any]] = []
    errors: List[str] = []
    success_count = 0

    query = JobSearchQuery(
        keywords=request.keywords,
        location=request.location,
        employment_type=request.employment_type,
        work_mode=request.work_mode,
        page=1,
        limit=request.limit_per_source,
    )

    for slug in selected_slugs:
        adapter = adapters.get(slug)
        source_row = sources_by_slug.get(slug)
        if adapter is None or source_row is None or not source_row.is_enabled:
            continue

        if not adapter.is_configured(settings):
            source_row.availability_status = "unconfigured"
            db.commit()
            source_results.append(
                {
                    "source": slug,
                    "name": source_row.name,
                    "status": "unconfigured",
                    "fetched": 0,
                    "new": 0,
                    "deduplicated": 0,
                    "error": "API credentials not configured in .env",
                }
            )
            continue

        try:
            records = adapter.fetch_jobs(query, settings)
            fetched_cnt = len(records)
            new_cnt = 0
            dedup_cnt = 0
            for rec in records:
                _listing, is_new, was_dedup = repo.upsert_normalized_job(source_row, rec)
                if is_new:
                    new_cnt += 1
                if was_dedup:
                    dedup_cnt += 1

            source_row.availability_status = "available"
            source_row.last_synced_at = utc_now()
            source_row.last_error = None
            source_row.consecutive_failures = 0
            db.commit()

            total_fetched += fetched_cnt
            total_new += new_cnt
            total_deduped += dedup_cnt
            success_count += 1
            source_results.append(
                {
                    "source": slug,
                    "name": source_row.name,
                    "status": "completed",
                    "fetched": fetched_cnt,
                    "new": new_cnt,
                    "deduplicated": dedup_cnt,
                }
            )
        except (JobSourceError, Exception) as exc:
            db.rollback()
            err_msg = str(exc) or type(exc).__name__
            logger.warning("Job source %s failed during sync: %s", slug, err_msg)
            source_row.consecutive_failures += 1
            source_row.last_error = err_msg[:500]
            source_row.availability_status = (
                "unavailable" if source_row.consecutive_failures >= 3 else "degraded"
            )
            db.commit()
            errors.append(f"{slug}: {err_msg}")
            source_results.append(
                {
                    "source": slug,
                    "name": source_row.name,
                    "status": "failed",
                    "fetched": 0,
                    "new": 0,
                    "deduplicated": 0,
                    "error": err_msg,
                }
            )

    if success_count == 0 and errors:
        final_status = "failed"
    elif errors:
        final_status = "partial"
    else:
        final_status = "completed"

    finished_log = repo.finish_job_sync_log(
        sync_log,
        status=final_status,
        listings_fetched=total_fetched,
        listings_new=total_new,
        listings_deduplicated=total_deduped,
        error_summary="; ".join(errors[:5]) if errors else None,
    )
    return JobDiscoveryRunOut(
        status=final_status,
        listings_fetched=total_fetched,
        listings_new=total_new,
        listings_deduplicated=total_deduped,
        source_results=source_results,
        sync_log=JobSyncLogOut.model_validate(finished_log),
    )


def scheduled_job_sync_task(settings: Settings) -> None:
    """Periodic background job sync using user's stored preferences."""
    db = SessionLocal()
    try:
        repo = JobRepository(db)
        user = repo.get_or_create_default_user()
        pref = repo.get_or_create_preferences(user.id)
        if not pref.auto_sync_enabled:
            return
        keywords = pref.target_roles_json[0] if pref.target_roles_json else ""
        location = pref.preferred_locations_json[0] if pref.preferred_locations_json else ""
        run_job_discovery(
            db,
            settings,
            JobSearchTriggerRequest(
                keywords=keywords,
                location=location,
                limit_per_source=20,
            ),
            trigger_type="scheduled",
        )
    finally:
        db.close()


def verify_job_listing_freshness(db: Session, job_id: str) -> JobListingDetailOut:
    """Verify original job URL availability via HTTP HEAD/GET without guessing expiration."""
    repo = JobRepository(db)
    job = repo.get_job_by_id(job_id)
    if job is None:
        raise ValueError("Job listing not found.")

    now = utc_now()
    if job.expires_at and (
        job.expires_at.replace(tzinfo=now.tzinfo) if job.expires_at.tzinfo is None else job.expires_at
    ) < now:
        job.availability_status = "expired"
        job.last_verified_at = now
        db.commit()
        return serialize_job_detail(repo.get_job_by_id(job_id) or job)

    try:
        with httpx.Client(
            timeout=10.0,
            follow_redirects=True,
            headers={"User-Agent": "MailMind-FreshnessCheck/1.0"},
        ) as client:
            resp = client.head(job.original_url)
            if resp.status_code == 405:
                resp = client.get(job.original_url)

        if resp.status_code in (404, 410):
            job.availability_status = "expired"
        elif resp.status_code < 400:
            job.availability_status = "active"
        else:
            job.availability_status = "unverified"
        job.last_verified_at = now
    except httpx.HTTPError:
        job.availability_status = "unverified"
        job.last_verified_at = now

    db.commit()
    refreshed = repo.get_job_by_id(job_id)
    assert refreshed is not None
    return serialize_job_detail(refreshed)


def list_paginated_jobs(
    db: Session,
    *,
    search: Optional[str] = None,
    location: Optional[str] = None,
    work_mode: Optional[str] = None,
    employment_type: Optional[str] = None,
    source: Optional[str] = None,
    availability_status: Optional[str] = None,
    skill: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedJobsOut:
    repo = JobRepository(db)
    rows, total = repo.list_jobs(
        search=search,
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        source_slug=source,
        availability_status=availability_status,
        skill=skill,
        page=page,
        page_size=page_size,
    )
    items = [serialize_job_summary(job) for job in rows]
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedJobsOut(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_job_sources_status(db: Session, settings: Settings) -> List[JobSourceOut]:
    sources = seed_job_sources(db, settings)
    return [JobSourceOut.model_validate(src) for src in sources.values()]


def get_user_preferences(db: Session) -> UserJobPreferenceOut:
    repo = JobRepository(db)
    user = repo.get_or_create_default_user()
    pref = repo.get_or_create_preferences(user.id)
    return serialize_preferences(pref)


def save_user_preferences(
    db: Session, payload: UserJobPreferenceUpdate
) -> UserJobPreferenceOut:
    repo = JobRepository(db)
    user = repo.get_or_create_default_user()
    pref = repo.update_preferences(
        user.id,
        target_roles=payload.target_roles,
        preferred_skills=payload.preferred_skills,
        experience_level=payload.experience_level,
        preferred_locations=payload.preferred_locations,
        work_modes=payload.work_modes,
        employment_types=payload.employment_types,
        min_salary=payload.min_salary,
        salary_currency=payload.salary_currency,
        auto_sync_enabled=payload.auto_sync_enabled,
    )
    return serialize_preferences(pref)

