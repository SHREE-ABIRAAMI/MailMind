"""Export utilities producing real database-backed CSV and JSON analytics reports."""

import csv
import io
from typing import Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.analytics.pipeline import compute_analytics_overview
from app.models.application_models import Application
from app.models.matching_models import JobMatchingResult
from app.models.schedule_models import Assessment, Interview
from app.repositories.job_repository import JobRepository


def export_analytics_json(db: Session) -> str:
    """Serialize the complete Phase 7 analytics overview to formatted JSON."""
    overview = compute_analytics_overview(db)
    return overview.model_dump_json(indent=2)


def export_analytics_csv(db: Session, dataset: str) -> Tuple[str, str]:
    """Generate CSV export text and suggested filename for the requested dataset."""
    user = JobRepository(db).get_or_create_default_user()
    buf = io.StringIO()
    writer = csv.writer(buf)

    if dataset == "applications":
        writer.writerow(
            [
                "application_id",
                "company_name",
                "role_title",
                "status",
                "current_round",
                "source_type",
                "external_job_ref",
                "applied_at_utc",
                "created_at_utc",
            ]
        )
        rows = list(
            db.execute(
                select(Application)
                .where(Application.user_id == user.id)
                .order_by(Application.updated_at.desc())
            )
            .scalars()
            .all()
        )
        for app in rows:
            writer.writerow(
                [
                    app.id,
                    app.company_name,
                    app.role_title,
                    app.status,
                    app.current_round,
                    app.source_type,
                    app.external_job_ref or "",
                    app.applied_at.isoformat() if app.applied_at else "",
                    app.created_at.isoformat(),
                ]
            )
        return buf.getvalue(), "mailmind_applications_report.csv"

    if dataset == "jobs":
        writer.writerow(
            [
                "job_listing_id",
                "company_name",
                "title",
                "work_mode",
                "availability_status",
                "overall_match_score",
                "matched_skills",
                "missing_required_skills",
                "original_url",
            ]
        )
        rows = list(
            db.execute(
                select(JobMatchingResult)
                .options(joinedload(JobMatchingResult.job_listing))
                .where(JobMatchingResult.user_id == user.id)
                .order_by(JobMatchingResult.overall_score.desc())
            )
            .scalars()
            .all()
        )
        for m in rows:
            job = m.job_listing
            if not job:
                continue
            writer.writerow(
                [
                    job.id,
                    job.company_name,
                    job.title,
                    job.work_mode,
                    job.availability_status,
                    round(m.overall_score, 2),
                    "; ".join(m.matched_skills_json or []),
                    "; ".join(m.missing_required_skills_json or []),
                    job.original_url,
                ]
            )
        return buf.getvalue(), "mailmind_job_matches_report.csv"

    if dataset == "schedule":
        writer.writerow(
            [
                "item_kind",
                "id",
                "company_name",
                "role_title",
                "title",
                "status",
                "round_or_platform",
                "scheduled_or_deadline_utc",
                "reschedule_count",
            ]
        )
        interviews = list(
            db.execute(
                select(Interview)
                .options(joinedload(Interview.application))
                .where(Interview.user_id == user.id)
                .order_by(Interview.scheduled_at.asc().nulls_last())
            )
            .scalars()
            .all()
        )
        for iv in interviews:
            writer.writerow(
                [
                    "interview",
                    iv.id,
                    iv.application.company_name if iv.application else "",
                    iv.application.role_title if iv.application else "",
                    iv.title,
                    iv.status,
                    f"Round {iv.round_number}",
                    iv.scheduled_at.isoformat() if iv.scheduled_at else "",
                    iv.reschedule_count,
                ]
            )
        assessments = list(
            db.execute(
                select(Assessment)
                .options(joinedload(Assessment.application))
                .where(Assessment.user_id == user.id)
                .order_by(Assessment.deadline_at.asc().nulls_last())
            )
            .scalars()
            .all()
        )
        for a in assessments:
            writer.writerow(
                [
                    "assessment",
                    a.id,
                    a.application.company_name if a.application else "",
                    a.application.role_title if a.application else "",
                    a.title,
                    a.status,
                    a.platform or a.assessment_type,
                    a.deadline_at.isoformat() if a.deadline_at else "",
                    0,
                ]
            )
        return buf.getvalue(), "mailmind_schedule_report.csv"

    raise ValueError(
        f"Unsupported CSV export dataset '{dataset}'. Choose applications, jobs, or schedule."
    )

