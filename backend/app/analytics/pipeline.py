"""Database-backed Phase 7 analytics pipelines computed with SQLAlchemy and NumPy/Pandas."""

from collections import Counter, defaultdict
from datetime import timezone
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.application_models import APPLICATION_STATUSES, Application, RecruitmentEvent
from app.models.base import utc_now
from app.models.email_models import Email, EmailClassificationResult, UserClassificationCorrection
from app.models.job_models import JobListing, JobListingSource, JobSource
from app.models.matching_models import JobMatchingResult
from app.models.schedule_models import Assessment, Interview, Notification, Reminder
from app.repositories.job_repository import JobRepository
from app.schemas.analytics_schemas import (
    AnalyticsOverviewOut,
    CategoryCountItem,
    EmailTimeSeriesPoint,
    FunnelStageItem,
    ResponseLatencyMetrics,
    ScheduleAdherenceMetrics,
    SkillGapItem,
    SourceEffectivenessItem,
)
from app.services.schedule_service import resolve_timezone_name


def _as_utc(dt: Any) -> Any:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def compute_analytics_overview(db: Session, days: int = 30) -> AnalyticsOverviewOut:
    """Compute real database-backed email, recruitment funnel, latency, source, skill-gap, and schedule metrics."""
    user = JobRepository(db).get_or_create_default_user()
    user_tz = resolve_timezone_name(user.timezone)

    # 1. Email Intelligence Metrics
    emails = list(
        db.execute(
            select(Email)
            .options(
                joinedload(Email.classification_results).joinedload(
                    EmailClassificationResult.primary_category
                ),
                joinedload(Email.corrections).joinedload(UserClassificationCorrection.corrected_category),
            )
            .order_by(Email.received_at.asc())
        )
        .unique()
        .scalars()
        .all()
    )

    total_emails = len(emails)
    unread_emails = sum(1 for e in emails if not e.is_read)
    uncertain_emails = 0
    corrected_emails = 0
    cat_counts: Counter[str] = Counter()
    cat_names: Dict[str, str] = {}
    daily_buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "recruitment": 0})

    for email in emails:
        day_key = _as_utc(email.received_at).date().isoformat()
        daily_buckets[day_key]["total"] += 1

        effective_slug = "others"
        effective_name = "Others"
        is_recruitment = False

        if email.corrections:
            corrected_emails += 1
            latest_corr = email.corrections[0]
            if latest_corr.corrected_category:
                effective_slug = latest_corr.corrected_category.slug
                effective_name = latest_corr.corrected_category.name
            if effective_slug == "recruitment" or "recruitment" in (
                latest_corr.corrected_labels_json or []
            ):
                is_recruitment = True
        else:
            active_clf = next((c for c in email.classification_results if c.is_active), None)
            if active_clf:
                if active_clf.is_uncertain:
                    uncertain_emails += 1
                if active_clf.primary_category:
                    effective_slug = active_clf.primary_category.slug
                    effective_name = active_clf.primary_category.name
                if effective_slug == "recruitment" or any(
                    lbl.get("slug") == "recruitment"
                    for lbl in (active_clf.predicted_labels_json or [])
                ):
                    is_recruitment = True

        cat_counts[effective_slug] += 1
        cat_names[effective_slug] = effective_name
        if is_recruitment:
            daily_buckets[day_key]["recruitment"] += 1

    email_time_series = [
        EmailTimeSeriesPoint(
            date=day,
            total_emails=vals["total"],
            recruitment_emails=vals["recruitment"],
        )
        for day, vals in sorted(daily_buckets.items())[-days:]
    ]
    category_breakdown = [
        CategoryCountItem(slug=slug, name=cat_names.get(slug, slug.title()), count=count)
        for slug, count in cat_counts.most_common()
    ]

    email_summary = {
        "total_emails": total_emails,
        "unread_emails": unread_emails,
        "uncertain_emails": uncertain_emails,
        "corrected_emails": corrected_emails,
        "recruitment_emails": cat_counts.get("recruitment", 0),
        "uncertainty_rate_pct": round((uncertain_emails / total_emails) * 100, 1)
        if total_emails
        else 0.0,
        "correction_rate_pct": round((corrected_emails / total_emails) * 100, 1)
        if total_emails
        else 0.0,
    }

    # 2. Application Lifecycle Funnel & Response Latency
    applications = list(
        db.execute(
            select(Application)
            .options(joinedload(Application.events))
            .where(Application.user_id == user.id)
        )
        .unique()
        .scalars()
        .all()
    )
    app_total = len(applications)
    status_counts: Dict[str, int] = {status: 0 for status in APPLICATION_STATUSES}
    for app in applications:
        status_counts[app.status] = status_counts.get(app.status, 0) + 1

    # Cumulative stage progression funnel
    def _reached(app: Application, statuses: set[str]) -> bool:
        if app.status in statuses:
            return True
        return any(
            ev.event_type in statuses or ev.title in statuses for ev in app.events
        )

    funnel_defs = [
        (
            "Tracked",
            app_total,
        ),
        (
            "Applied",
            sum(
                1
                for a in applications
                if a.status != "Saved" or a.applied_at is not None
            ),
        ),
        (
            "Progressed (Ack/Shortlisted)",
            sum(
                1
                for a in applications
                if _reached(
                    a,
                    {
                        "Application Acknowledged",
                        "Shortlisted",
                        "Assessment Pending",
                        "Assessment Completed",
                        "Interview Scheduled",
                        "Interview Completed",
                        "Offer Received",
                        "application_acknowledged",
                        "shortlisted",
                    },
                )
            ),
        ),
        (
            "Assessment Stage",
            sum(
                1
                for a in applications
                if _reached(
                    a,
                    {
                        "Assessment Pending",
                        "Assessment Completed",
                        "Interview Scheduled",
                        "Interview Completed",
                        "Offer Received",
                        "assessment_invited",
                        "assessment_scheduled",
                    },
                )
            ),
        ),
        (
            "Interview Stage",
            sum(
                1
                for a in applications
                if a.current_round > 0
                or _reached(
                    a,
                    {
                        "Interview Scheduled",
                        "Interview Completed",
                        "Offer Received",
                        "interview_scheduled",
                    },
                )
            ),
        ),
        (
            "Offer Received",
            status_counts.get("Offer Received", 0),
        ),
    ]
    conversion_funnel = [
        FunnelStageItem(
            stage=label,
            count=cnt,
            percentage_of_total=round((cnt / app_total) * 100, 1) if app_total else 0.0,
        )
        for label, cnt in funnel_defs
    ]

    # Measure first external recruitment response latency from applied_at (or created_at)
    response_hours: List[float] = []
    response_event_types = {
        "application_acknowledged",
        "shortlisted",
        "assessment_invited",
        "interview_scheduled",
        "offer_received",
        "rejected",
    }
    for app in applications:
        start_ts = _as_utc(app.applied_at or app.created_at)
        resp_events = [
            _as_utc(ev.event_at)
            for ev in app.events
            if ev.source_email_id is not None and ev.event_type in response_event_types
        ]
        if start_ts and resp_events:
            earliest = min(resp_events)
            delta_h = (earliest - start_ts).total_seconds() / 3600.0
            if delta_h >= 0:
                response_hours.append(delta_h)

    if response_hours:
        arr = np.array(response_hours, dtype=float)
        latency = ResponseLatencyMetrics(
            measured_applications=len(response_hours),
            avg_first_response_hours=round(float(np.mean(arr)), 2),
            median_first_response_hours=round(float(np.median(arr)), 2),
            min_first_response_hours=round(float(np.min(arr)), 2),
            max_first_response_hours=round(float(np.max(arr)), 2),
        )
    else:
        latency = ResponseLatencyMetrics(measured_applications=0)

    # 3. Job Source Effectiveness & Skill Gap Trends
    sources = list(db.execute(select(JobSource).order_by(JobSource.name.asc())).scalars().all())
    listing_sources = list(
        db.execute(
            select(JobListingSource).options(joinedload(JobListingSource.job_listing))
        )
        .scalars()
        .all()
    )
    matches = list(
        db.execute(
            select(JobMatchingResult).where(JobMatchingResult.user_id == user.id)
        )
        .scalars()
        .all()
    )
    match_by_job_id = {m.job_listing_id: m.overall_score for m in matches}
    app_job_counts = Counter(a.job_listing_id for a in applications if a.job_listing_id)

    source_effectiveness: List[SourceEffectivenessItem] = []
    for src in sources:
        src_links = [ls for ls in listing_sources if ls.source_id == src.id and ls.job_listing]
        unique_jobs = {ls.job_listing_id: ls.job_listing for ls in src_links}
        active_cnt = sum(1 for j in unique_jobs.values() if j.availability_status == "active")
        scores = [
            match_by_job_id[jid] for jid in unique_jobs.keys() if jid in match_by_job_id
        ]
        linked_apps = sum(app_job_counts.get(jid, 0) for jid in unique_jobs.keys())
        source_effectiveness.append(
            SourceEffectivenessItem(
                source_slug=src.slug,
                source_name=src.name,
                total_listings=len(unique_jobs),
                active_listings=active_cnt,
                avg_match_score=round(sum(scores) / len(scores), 1) if scores else None,
                linked_applications=linked_apps,
            )
        )

    missing_counter: Counter[str] = Counter()
    matched_counter: Counter[str] = Counter()
    for m in matches:
        for sk in m.missing_required_skills_json or []:
            missing_counter[str(sk)] += 1
        for sk in m.matched_skills_json or []:
            matched_counter[str(sk)] += 1

    all_skills = set(missing_counter.keys()) | set(matched_counter.keys())
    top_skill_gaps = [
        SkillGapItem(
            skill=skill,
            missing_count=missing_counter.get(skill, 0),
            matched_count=matched_counter.get(skill, 0),
        )
        for skill in sorted(
            all_skills,
            key=lambda s: (missing_counter.get(s, 0), matched_counter.get(s, 0)),
            reverse=True,
        )[:12]
    ]

    # 4. Schedule Adherence & Reminder Reliability
    assessments = list(
        db.execute(select(Assessment).where(Assessment.user_id == user.id)).scalars().all()
    )
    interviews = list(
        db.execute(select(Interview).where(Interview.user_id == user.id)).scalars().all()
    )
    reminders = list(
        db.execute(select(Reminder).where(Reminder.user_id == user.id)).scalars().all()
    )
    unread_notifs = sum(
        1
        for _ in db.execute(
            select(Notification.id).where(
                Notification.user_id == user.id, Notification.is_read.is_(False)
            )
        ).all()
    )

    schedule_metrics = ScheduleAdherenceMetrics(
        total_assessments=len(assessments),
        completed_assessments=sum(1 for a in assessments if a.status == "completed"),
        overdue_assessments=sum(1 for a in assessments if a.status == "overdue"),
        total_interviews=len(interviews),
        completed_interviews=sum(1 for i in interviews if i.status == "completed"),
        rescheduled_interviews=sum(1 for i in interviews if i.reschedule_count > 0),
        cancelled_interviews=sum(1 for i in interviews if i.status == "cancelled"),
        overdue_interviews=sum(1 for i in interviews if i.status == "overdue"),
        pending_reminders=sum(1 for r in reminders if r.status == "pending"),
        sent_reminders=sum(1 for r in reminders if r.status == "sent"),
        unread_notifications=unread_notifs,
    )

    return AnalyticsOverviewOut(
        generated_at=utc_now(),
        user_timezone=user_tz,
        email_summary=email_summary,
        email_time_series=email_time_series,
        category_breakdown=category_breakdown,
        application_total=app_total,
        application_status_counts=status_counts,
        conversion_funnel=conversion_funnel,
        response_latency=latency,
        source_effectiveness=source_effectiveness,
        top_skill_gaps=top_skill_gaps,
        schedule_metrics=schedule_metrics,
    )

