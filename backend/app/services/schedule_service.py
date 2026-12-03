"""Business orchestration for assessments, interviews, timezone conversion, reminders, and notifications."""

from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import dateparser
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.database.session import SessionLocal
from app.models.application_models import Application, EmailApplicationAssociation
from app.models.base import utc_now
from app.models.extraction_models import ExtractionRecord
from app.models.schedule_models import (
    ASSESSMENT_STATUSES,
    INTERVIEW_STATUSES,
    Assessment,
    Interview,
    Notification,
    Reminder,
)
from app.repositories.application_repository import ApplicationRepository
from app.repositories.job_repository import JobRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.schemas.schedule_schemas import (
    AssessmentCreateRequest,
    AssessmentOut,
    AssessmentUpdateRequest,
    InterviewCancelRequest,
    InterviewCreateRequest,
    InterviewOut,
    InterviewRescheduleRequest,
    InterviewUpdateRequest,
    NotificationFeedOut,
    NotificationOut,
    ReminderCreateRequest,
    ReminderDispatchResponse,
    ReminderOut,
    ScheduleOverviewOut,
    ScheduleSyncResponse,
    TimezoneSettingOut,
)

logger = logging.getLogger(__name__)

_TZ_ALIASES: Dict[str, str] = {
    "IST": "Asia/Kolkata",
    "UTC": "UTC",
    "GMT": "UTC",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "CET": "Europe/Berlin",
    "CEST": "Europe/Berlin",
    "BST": "Europe/London",
    "SGT": "Asia/Singapore",
}

SUPPORTED_TIMEZONES: List[str] = [
    "UTC",
    "Asia/Kolkata",
    "America/New_York",
    "America/Chicago",
    "America/Los_Angeles",
    "Europe/London",
    "Europe/Berlin",
    "Asia/Singapore",
    "Asia/Tokyo",
    "Australia/Sydney",
]


def resolve_timezone_name(tz_input: Optional[str]) -> str:
    """Resolve abbreviation or IANA timezone name into a valid ZoneInfo identifier."""
    candidate = (tz_input or "UTC").strip()
    mapped = _TZ_ALIASES.get(candidate.upper(), candidate)
    try:
        ZoneInfo(mapped)
        return mapped
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unsupported or invalid timezone: '{tz_input}'.") from exc


def normalize_to_utc(dt: datetime, fallback_tz: str = "UTC") -> datetime:
    """Ensure a datetime is timezone-aware in UTC, applying fallback_tz only when naive."""
    if dt.tzinfo is None:
        tz_name = resolve_timezone_name(fallback_tz)
        return dt.replace(tzinfo=ZoneInfo(tz_name)).astimezone(timezone.utc)
    return dt.astimezone(timezone.utc)


def format_in_user_timezone(dt: Optional[datetime], user_tz: str) -> Optional[str]:
    """Format a datetime into the user's configured IANA timezone ISO-8601 string."""
    if dt is None:
        return None
    utc_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    zone = ZoneInfo(resolve_timezone_name(user_tz))
    return utc_dt.astimezone(zone).isoformat()


def _parse_iso_or_text_datetime(raw: Any, tz_hint: Optional[str] = None) -> Optional[datetime]:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return normalize_to_utc(raw, tz_hint or "UTC")
    text = str(raw).strip()
    if not text:
        return None
    try:
        parsed_iso = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return normalize_to_utc(parsed_iso, tz_hint or "UTC")
    except ValueError:
        pass
    parsed = dateparser.parse(text)
    if parsed is None:
        return None
    return normalize_to_utc(parsed, tz_hint or "UTC")


def _infer_platform_from_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower()
    known = {
        "hackerrank": "HackerRank",
        "codility": "Codility",
        "codesignal": "CodeSignal",
        "mettl": "Mercer Mettl",
        "testgorilla": "TestGorilla",
        "hackerearth": "HackerEarth",
        "qualified": "Qualified",
    }
    for key, label in known.items():
        if key in host:
            return label
    return host or None


def serialize_assessment(item: Assessment, user_tz: str) -> AssessmentOut:
    app = item.application
    return AssessmentOut(
        id=item.id,
        application_id=item.application_id,
        company_name=app.company_name if app else "Unknown Company",
        role_title=app.role_title if app else "Unknown Role",
        source_email_id=item.source_email_id,
        extraction_record_id=item.extraction_record_id,
        title=item.title,
        assessment_type=item.assessment_type,
        platform=item.platform,
        assessment_link=item.assessment_link,
        deadline_at=item.deadline_at,
        deadline_at_local=format_in_user_timezone(item.deadline_at, user_tz),
        user_timezone=user_tz,
        source_timezone=item.source_timezone,
        duration_minutes=item.duration_minutes,
        status=item.status,
        completed_at=item.completed_at,
        notes=item.notes,
        metadata=item.metadata_json or {},
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def serialize_interview(item: Interview, user_tz: str) -> InterviewOut:
    app = item.application
    return InterviewOut(
        id=item.id,
        application_id=item.application_id,
        company_name=app.company_name if app else "Unknown Company",
        role_title=app.role_title if app else "Unknown Role",
        source_email_id=item.source_email_id,
        extraction_record_id=item.extraction_record_id,
        round_number=item.round_number,
        interview_type=item.interview_type,
        title=item.title,
        scheduled_at=item.scheduled_at,
        end_at=item.end_at,
        scheduled_at_local=format_in_user_timezone(item.scheduled_at, user_tz),
        end_at_local=format_in_user_timezone(item.end_at, user_tz),
        user_timezone=user_tz,
        duration_minutes=item.duration_minutes,
        source_timezone=item.source_timezone,
        meeting_link=item.meeting_link,
        location_or_mode=item.location_or_mode,
        interviewer_name=item.interviewer_name,
        interviewer_email=item.interviewer_email,
        status=item.status,
        reschedule_count=item.reschedule_count,
        previous_scheduled_at=item.previous_scheduled_at,
        cancellation_reason=item.cancellation_reason,
        notes=item.notes,
        metadata=item.metadata_json or {},
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def serialize_reminder(item: Reminder, user_tz: str) -> ReminderOut:
    app = item.application
    return ReminderOut(
        id=item.id,
        application_id=item.application_id,
        assessment_id=item.assessment_id,
        interview_id=item.interview_id,
        company_name=app.company_name if app else None,
        role_title=app.role_title if app else None,
        reminder_type=item.reminder_type,
        title=item.title,
        message=item.message,
        trigger_at=item.trigger_at,
        trigger_at_local=format_in_user_timezone(item.trigger_at, user_tz) or "",
        user_timezone=user_tz,
        offset_minutes=item.offset_minutes,
        status=item.status,
        sent_at=item.sent_at,
        dedupe_key=item.dedupe_key,
        created_at=item.created_at,
    )


def serialize_notification(item: Notification, user_tz: str) -> NotificationOut:
    return NotificationOut(
        id=item.id,
        reminder_id=item.reminder_id,
        application_id=item.application_id,
        assessment_id=item.assessment_id,
        interview_id=item.interview_id,
        notification_type=item.notification_type,
        severity=item.severity,
        title=item.title,
        message=item.message,
        is_read=item.is_read,
        read_at=item.read_at,
        action_url=item.action_url,
        created_at=item.created_at,
        created_at_local=format_in_user_timezone(item.created_at, user_tz) or "",
    )


def _schedule_default_assessment_reminders(
    sched_repo: ScheduleRepository,
    assessment: Assessment,
    company_name: str,
    role_title: str,
) -> int:
    """Create duplicate-safe 24h and 6h reminders for an active future assessment."""
    if not assessment.deadline_at or assessment.status not in ("scheduled",):
        return 0
    deadline = normalize_to_utc(assessment.deadline_at)
    now = utc_now()
    if deadline <= now:
        return 0

    epoch = int(deadline.timestamp())
    specs = [
        ("assessment_24h", 1440, f"Assessment deadline in 24h: {company_name}"),
        ("assessment_6h", 360, f"Assessment deadline in 6h: {company_name}"),
    ]
    created = 0
    for rtype, offset_mins, heading in specs:
        trigger = deadline - timedelta(minutes=offset_mins)
        if trigger <= now:
            continue
        rem = sched_repo.create_reminder_if_absent(
            user_id=assessment.user_id,
            application_id=assessment.application_id,
            assessment_id=assessment.id,
            reminder_type=rtype,
            title=heading,
            message=f"{assessment.title} for {role_title} at {company_name} is due before {deadline.strftime('%Y-%m-%d %H:%M UTC')}.",
            trigger_at=trigger,
            offset_minutes=offset_mins,
            status="pending",
            dedupe_key=f"assessment:{assessment.id}:{rtype}:{epoch}",
        )
        if rem is not None:
            created += 1

    # Fallback imminent reminder if deadline is <6h away and no reminders were scheduled
    if created == 0:
        existing_24 = sched_repo.get_reminder_by_dedupe_key(
            f"assessment:{assessment.id}:assessment_24h:{epoch}"
        )
        existing_6 = sched_repo.get_reminder_by_dedupe_key(
            f"assessment:{assessment.id}:assessment_6h:{epoch}"
        )
        if not existing_24 and not existing_6:
            rem = sched_repo.create_reminder_if_absent(
                user_id=assessment.user_id,
                application_id=assessment.application_id,
                assessment_id=assessment.id,
                reminder_type="assessment_6h",
                title=f"Upcoming Assessment Due Soon: {company_name}",
                message=f"{assessment.title} for {role_title} is due soon.",
                trigger_at=now,
                offset_minutes=0,
                status="pending",
                dedupe_key=f"assessment:{assessment.id}:imminent:{epoch}",
            )
            if rem is not None:
                created += 1
    return created


def _schedule_default_interview_reminders(
    sched_repo: ScheduleRepository,
    interview: Interview,
    company_name: str,
    role_title: str,
) -> int:
    """Create duplicate-safe 24h and 1h reminders for an active upcoming interview."""
    if not interview.scheduled_at or interview.status not in ("scheduled", "rescheduled"):
        return 0
    sched = normalize_to_utc(interview.scheduled_at)
    now = utc_now()
    if sched <= now:
        return 0

    epoch = int(sched.timestamp())
    specs = [
        ("interview_24h", 1440, f"Interview tomorrow ({company_name})"),
        ("interview_1h", 60, f"Interview in 1 hour ({company_name})"),
    ]
    created = 0
    for rtype, offset_mins, heading in specs:
        trigger = sched - timedelta(minutes=offset_mins)
        if trigger <= now:
            continue
        rem = sched_repo.create_reminder_if_absent(
            user_id=interview.user_id,
            application_id=interview.application_id,
            interview_id=interview.id,
            reminder_type=rtype,
            title=heading,
            message=f"Round {interview.round_number} ({interview.title}) for {role_title} at {company_name}.",
            trigger_at=trigger,
            offset_minutes=offset_mins,
            status="pending",
            dedupe_key=f"interview:{interview.id}:{rtype}:{epoch}",
        )
        if rem is not None:
            created += 1

    if created == 0:
        has_any = any(
            sched_repo.get_reminder_by_dedupe_key(f"interview:{interview.id}:{k}:{epoch}")
            for k in ("interview_24h", "interview_1h", "imminent")
        )
        if not has_any:
            rem = sched_repo.create_reminder_if_absent(
                user_id=interview.user_id,
                application_id=interview.application_id,
                interview_id=interview.id,
                reminder_type="interview_1h",
                title=f"Imminent Interview ({company_name})",
                message=f"Round {interview.round_number} ({interview.title}) starts shortly.",
                trigger_at=now,
                offset_minutes=0,
                status="pending",
                dedupe_key=f"interview:{interview.id}:imminent:{epoch}",
            )
            if rem is not None:
                created += 1
    return created


def sync_extraction_to_schedule(
    db: Session,
    application: Application,
    extraction: ExtractionRecord,
) -> Dict[str, int]:
    """Project an extracted recruitment email onto assessments, interviews, and reminders idempotently."""
    sched_repo = ScheduleRepository(db)
    counts = {
        "assessments_created": 0,
        "interviews_created": 0,
        "interviews_rescheduled": 0,
        "interviews_cancelled": 0,
        "reminders_created": 0,
    }

    fields = dict(extraction.extracted_fields_json or {})
    if extraction.corrected_fields_json:
        fields.update(extraction.corrected_fields_json)

    intent = extraction.recruitment_intent
    tz_hint = fields.get("timezone")

    if intent == "assessment_invitation":
        existing = sched_repo.get_assessment_by_app_email(application.id, extraction.email_id)
        if existing is None:
            deadline = _parse_iso_or_text_datetime(fields.get("assessment_deadline"), tz_hint)
            link = fields.get("assessment_link")
            platform = _infer_platform_from_url(link)
            title = f"{platform} Assessment" if platform else "Online Recruitment Assessment"
            assessment = sched_repo.create_assessment(
                user_id=application.user_id,
                application_id=application.id,
                source_email_id=extraction.email_id,
                extraction_record_id=extraction.id,
                title=title,
                assessment_type="coding_test",
                platform=platform,
                assessment_link=link,
                deadline_at=deadline,
                source_timezone=tz_hint,
                status="scheduled" if (not deadline or deadline >= utc_now()) else "overdue",
                notes=str(fields.get("required_next_action") or ""),
                metadata_json={"intent": intent},
            )
            counts["assessments_created"] += 1
            counts["reminders_created"] += _schedule_default_assessment_reminders(
                sched_repo, assessment, application.company_name, application.role_title
            )
        return counts

    if intent in (
        "technical_interview_invitation",
        "hr_interview_invitation",
        "next_round_notification",
    ):
        existing = sched_repo.get_interview_by_app_email(application.id, extraction.email_id)
        if existing is None:
            dt_utc = _parse_iso_or_text_datetime(fields.get("interview_datetime_utc"), tz_hint)
            if dt_utc is None and fields.get("interview_date"):
                combined = f"{fields.get('interview_date')} {fields.get('interview_time') or '10:00'}"
                dt_utc = _parse_iso_or_text_datetime(combined, tz_hint)

            interview_type = (
                "hr"
                if intent == "hr_interview_invitation"
                else "technical"
                if intent == "technical_interview_invitation"
                else "panel"
            )
            title = (
                "HR Screening Interview"
                if intent == "hr_interview_invitation"
                else "Technical Interview"
                if intent == "technical_interview_invitation"
                else "Next Round Interview"
            )
            recruiter = fields.get("recruiter_contact") or {}
            round_num = max(1, application.current_round or 1)
            end_at = dt_utc + timedelta(minutes=60) if dt_utc else None
            interview = sched_repo.create_interview(
                user_id=application.user_id,
                application_id=application.id,
                source_email_id=extraction.email_id,
                extraction_record_id=extraction.id,
                round_number=round_num,
                interview_type=interview_type,
                title=title,
                scheduled_at=dt_utc,
                end_at=end_at,
                duration_minutes=60,
                source_timezone=tz_hint,
                meeting_link=fields.get("meeting_link"),
                location_or_mode="video" if fields.get("meeting_link") else "phone",
                interviewer_name=recruiter.get("name"),
                interviewer_email=recruiter.get("email"),
                status="scheduled" if (not dt_utc or dt_utc >= utc_now()) else "overdue",
                notes=str(fields.get("required_next_action") or ""),
                metadata_json={"intent": intent},
            )
            counts["interviews_created"] += 1
            counts["reminders_created"] += _schedule_default_interview_reminders(
                sched_repo, interview, application.company_name, application.role_title
            )
        return counts

    if intent == "interview_rescheduling":
        target = sched_repo.get_latest_open_interview_for_application(application.id)
        if target is None:
            return counts
        meta = dict(target.metadata_json or {})
        applied_ids = list(meta.get("applied_reschedule_email_ids") or [])
        if extraction.email_id in applied_ids:
            return counts

        new_dt = _parse_iso_or_text_datetime(fields.get("interview_datetime_utc"), tz_hint)
        if new_dt is None and fields.get("interview_date"):
            combined = f"{fields.get('interview_date')} {fields.get('interview_time') or '10:00'}"
            new_dt = _parse_iso_or_text_datetime(combined, tz_hint)

        if new_dt is not None:
            sched_repo.cancel_pending_reminders_for_interview(target.id)
            target.previous_scheduled_at = target.scheduled_at
            target.scheduled_at = new_dt
            target.end_at = new_dt + timedelta(minutes=target.duration_minutes)
            target.reschedule_count += 1
            target.status = "rescheduled"
            if fields.get("meeting_link"):
                target.meeting_link = fields.get("meeting_link")
            applied_ids.append(extraction.email_id)
            meta["applied_reschedule_email_ids"] = applied_ids
            target.metadata_json = meta

            counts["interviews_rescheduled"] += 1
            counts["reminders_created"] += _schedule_default_interview_reminders(
                sched_repo, target, application.company_name, application.role_title
            )
            sched_repo.create_notification_if_absent(
                user_id=target.user_id,
                application_id=target.application_id,
                interview_id=target.id,
                notification_type="schedule_rescheduled",
                severity="warning",
                title=f"Interview Rescheduled: {application.company_name}",
                message=f"Round {target.round_number} ({target.title}) moved to {new_dt.strftime('%Y-%m-%d %H:%M UTC')}.",
                action_url="/schedule",
                dedupe_key=f"notif:resched:{target.id}:{extraction.email_id}",
            )
        return counts

    if intent == "interview_cancellation":
        target = sched_repo.get_latest_open_interview_for_application(application.id)
        if target is None:
            return counts
        meta = dict(target.metadata_json or {})
        if meta.get("cancelled_by_email_id") == extraction.email_id:
            return counts
        sched_repo.cancel_pending_reminders_for_interview(target.id)
        target.status = "cancelled"
        target.cancellation_reason = "Cancelled via recruitment email."
        meta["cancelled_by_email_id"] = extraction.email_id
        target.metadata_json = meta
        counts["interviews_cancelled"] += 1
        sched_repo.create_notification_if_absent(
            user_id=target.user_id,
            application_id=target.application_id,
            interview_id=target.id,
            notification_type="schedule_cancelled",
            severity="warning",
            title=f"Interview Cancelled: {application.company_name}",
            message=f"Round {target.round_number} ({target.title}) was cancelled per email notice.",
            action_url="/schedule",
            dedupe_key=f"notif:cancel:{target.id}:{extraction.email_id}",
        )
    return counts


def sync_all_extractions_to_schedule(db: Session) -> ScheduleSyncResponse:
    """Sync all auto-linked or user-confirmed recruitment extractions into Phase 6 schedule tables."""
    app_repo = ApplicationRepository(db)
    ext_rows = list(
        db.execute(
            select(ExtractionRecord)
            .join(
                EmailApplicationAssociation,
                EmailApplicationAssociation.email_id == ExtractionRecord.email_id,
            )
            .options(joinedload(ExtractionRecord.email))
            .where(
                EmailApplicationAssociation.confirmation_status.in_(("auto_linked", "confirmed")),
                EmailApplicationAssociation.application_id.isnot(None),
            )
            .order_by(ExtractionRecord.created_at.asc())
        )
        .scalars()
        .all()
    )

    totals = {
        "extractions_scanned": 0,
        "assessments_created": 0,
        "interviews_created": 0,
        "interviews_rescheduled": 0,
        "interviews_cancelled": 0,
        "reminders_created": 0,
    }

    for ext in ext_rows:
        assoc = app_repo.get_association_by_email_id(ext.email_id)
        if not assoc or not assoc.application_id:
            continue
        app = app_repo.get_by_id(assoc.application_id)
        if app is None:
            continue
        totals["extractions_scanned"] += 1
        res = sync_extraction_to_schedule(db, app, ext)
        for k, v in res.items():
            totals[k] += v

    db.commit()
    return ScheduleSyncResponse(**totals)


def get_user_timezone_setting(db: Session) -> TimezoneSettingOut:
    user = JobRepository(db).get_or_create_default_user()
    tz = resolve_timezone_name(user.timezone)
    return TimezoneSettingOut(
        timezone=tz,
        current_local_time=format_in_user_timezone(utc_now(), tz) or "",
        supported_timezones=SUPPORTED_TIMEZONES,
    )


def update_user_timezone_setting(db: Session, tz_name: str) -> TimezoneSettingOut:
    resolved = resolve_timezone_name(tz_name)
    user = JobRepository(db).get_or_create_default_user()
    user.timezone = resolved
    db.commit()
    return TimezoneSettingOut(
        timezone=resolved,
        current_local_time=format_in_user_timezone(utc_now(), resolved) or "",
        supported_timezones=SUPPORTED_TIMEZONES,
    )


def create_manual_assessment(db: Session, payload: AssessmentCreateRequest) -> AssessmentOut:
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    sched_repo = ScheduleRepository(db)
    user = job_repo.get_or_create_default_user()
    app = app_repo.get_by_id(payload.application_id)
    if app is None:
        raise ValueError("Application not found.")

    deadline_utc = (
        normalize_to_utc(payload.deadline_at, payload.source_timezone or user.timezone)
        if payload.deadline_at
        else None
    )
    status = "scheduled"
    if deadline_utc and deadline_utc < utc_now():
        status = "overdue"

    item = sched_repo.create_assessment(
        user_id=user.id,
        application_id=app.id,
        title=payload.title.strip(),
        assessment_type=payload.assessment_type,
        platform=payload.platform or _infer_platform_from_url(payload.assessment_link),
        assessment_link=payload.assessment_link,
        deadline_at=deadline_utc,
        source_timezone=payload.source_timezone or user.timezone,
        duration_minutes=payload.duration_minutes,
        status=status,
        notes=payload.notes,
        metadata_json={"manual": True},
    )
    _schedule_default_assessment_reminders(sched_repo, item, app.company_name, app.role_title)
    app_repo.add_event(
        application_id=app.id,
        event_type="assessment_scheduled",
        title=f"Assessment Scheduled: {item.title}",
        event_at=deadline_utc or utc_now(),
        notes=payload.notes or None,
    )
    if app.status in ("Saved", "Applied", "Application Acknowledged", "Shortlisted"):
        app.status = "Assessment Pending"

    db.commit()
    return serialize_assessment(sched_repo.get_assessment_by_id(item.id) or item, user.timezone)


def update_assessment_details(
    db: Session, assessment_id: str, payload: AssessmentUpdateRequest
) -> AssessmentOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    item = sched_repo.get_assessment_by_id(assessment_id)
    if item is None:
        raise ValueError("Assessment not found.")

    if payload.status is not None and payload.status not in ASSESSMENT_STATUSES:
        raise ValueError(f"Unsupported assessment status '{payload.status}'.")

    if payload.title is not None:
        item.title = payload.title.strip()
    if payload.assessment_type is not None:
        item.assessment_type = payload.assessment_type
    if payload.platform is not None:
        item.platform = payload.platform.strip() or None
    if payload.assessment_link is not None:
        item.assessment_link = payload.assessment_link.strip() or None
    if payload.source_timezone is not None:
        item.source_timezone = resolve_timezone_name(payload.source_timezone)
    if payload.duration_minutes is not None:
        item.duration_minutes = payload.duration_minutes
    if payload.notes is not None:
        item.notes = payload.notes

    if payload.deadline_at is not None:
        item.deadline_at = normalize_to_utc(
            payload.deadline_at, item.source_timezone or user.timezone
        )
        sched_repo.cancel_pending_reminders_for_assessment(item.id)
        if item.status not in ("completed", "cancelled", "skipped"):
            item.status = "scheduled" if item.deadline_at >= utc_now() else "overdue"
            app = item.application
            _schedule_default_assessment_reminders(
                sched_repo,
                item,
                app.company_name if app else "Company",
                app.role_title if app else "Role",
            )

    if payload.status is not None:
        item.status = payload.status
        if payload.status == "completed":
            item.completed_at = utc_now()
            sched_repo.cancel_pending_reminders_for_assessment(item.id)
        elif payload.status in ("cancelled", "skipped"):
            sched_repo.cancel_pending_reminders_for_assessment(item.id)

    db.commit()
    return serialize_assessment(sched_repo.get_assessment_by_id(item.id) or item, user.timezone)


def mark_assessment_completed(db: Session, assessment_id: str) -> AssessmentOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    app_repo = ApplicationRepository(db)
    item = sched_repo.get_assessment_by_id(assessment_id)
    if item is None:
        raise ValueError("Assessment not found.")
    item.status = "completed"
    item.completed_at = utc_now()
    sched_repo.cancel_pending_reminders_for_assessment(item.id)
    if item.application:
        if item.application.status == "Assessment Pending":
            item.application.status = "Assessment Completed"
        app_repo.add_event(
            application_id=item.application_id,
            event_type="assessment_completed",
            title=f"Assessment Completed: {item.title}",
        )
    db.commit()
    return serialize_assessment(sched_repo.get_assessment_by_id(item.id) or item, user.timezone)


def cancel_assessment(db: Session, assessment_id: str) -> AssessmentOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    item = sched_repo.get_assessment_by_id(assessment_id)
    if item is None:
        raise ValueError("Assessment not found.")
    item.status = "cancelled"
    sched_repo.cancel_pending_reminders_for_assessment(item.id)
    db.commit()
    return serialize_assessment(sched_repo.get_assessment_by_id(item.id) or item, user.timezone)


def create_manual_interview(db: Session, payload: InterviewCreateRequest) -> InterviewOut:
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    sched_repo = ScheduleRepository(db)
    user = job_repo.get_or_create_default_user()
    app = app_repo.get_by_id(payload.application_id)
    if app is None:
        raise ValueError("Application not found.")

    sched_utc = (
        normalize_to_utc(payload.scheduled_at, payload.source_timezone or user.timezone)
        if payload.scheduled_at
        else None
    )
    end_utc = (
        sched_utc + timedelta(minutes=payload.duration_minutes) if sched_utc else None
    )
    round_num = payload.round_number or (app.current_round + 1)
    if round_num > app.current_round:
        app.current_round = round_num

    status = "scheduled"
    if end_utc and end_utc < utc_now():
        status = "overdue"

    item = sched_repo.create_interview(
        user_id=user.id,
        application_id=app.id,
        round_number=round_num,
        interview_type=payload.interview_type,
        title=payload.title.strip(),
        scheduled_at=sched_utc,
        end_at=end_utc,
        duration_minutes=payload.duration_minutes,
        source_timezone=payload.source_timezone or user.timezone,
        meeting_link=payload.meeting_link,
        location_or_mode=payload.location_or_mode,
        interviewer_name=payload.interviewer_name,
        interviewer_email=payload.interviewer_email,
        status=status,
        notes=payload.notes,
        metadata_json={"manual": True},
    )
    _schedule_default_interview_reminders(sched_repo, item, app.company_name, app.role_title)
    app_repo.add_event(
        application_id=app.id,
        event_type="interview_scheduled",
        title=f"Round {round_num}: {item.title}",
        event_at=sched_utc or utc_now(),
        round_number=round_num,
        notes=payload.notes or None,
    )
    if app.status not in ("Offer Received", "Rejected", "Withdrawn"):
        app.status = "Interview Scheduled"

    db.commit()
    return serialize_interview(sched_repo.get_interview_by_id(item.id) or item, user.timezone)


def update_interview_details(
    db: Session, interview_id: str, payload: InterviewUpdateRequest
) -> InterviewOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    item = sched_repo.get_interview_by_id(interview_id)
    if item is None:
        raise ValueError("Interview not found.")
    if payload.status is not None and payload.status not in INTERVIEW_STATUSES:
        raise ValueError(f"Unsupported interview status '{payload.status}'.")

    if payload.round_number is not None:
        item.round_number = payload.round_number
    if payload.interview_type is not None:
        item.interview_type = payload.interview_type
    if payload.title is not None:
        item.title = payload.title.strip()
    if payload.duration_minutes is not None:
        item.duration_minutes = payload.duration_minutes
    if payload.source_timezone is not None:
        item.source_timezone = resolve_timezone_name(payload.source_timezone)
    if payload.meeting_link is not None:
        item.meeting_link = payload.meeting_link.strip() or None
    if payload.location_or_mode is not None:
        item.location_or_mode = payload.location_or_mode
    if payload.interviewer_name is not None:
        item.interviewer_name = payload.interviewer_name.strip() or None
    if payload.interviewer_email is not None:
        item.interviewer_email = payload.interviewer_email.strip() or None
    if payload.notes is not None:
        item.notes = payload.notes
    if payload.scheduled_at is not None:
        sched_utc = normalize_to_utc(payload.scheduled_at, item.source_timezone or user.timezone)
        item.scheduled_at = sched_utc
        item.end_at = sched_utc + timedelta(minutes=item.duration_minutes)
    elif item.scheduled_at is not None:
        item.end_at = item.scheduled_at + timedelta(minutes=item.duration_minutes)

    if payload.status is not None:
        item.status = payload.status
        if payload.status in ("completed", "cancelled", "no_show"):
            sched_repo.cancel_pending_reminders_for_interview(item.id)

    db.commit()
    return serialize_interview(sched_repo.get_interview_by_id(item.id) or item, user.timezone)


def reschedule_interview(
    db: Session, interview_id: str, payload: InterviewRescheduleRequest
) -> InterviewOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    app_repo = ApplicationRepository(db)
    item = sched_repo.get_interview_by_id(interview_id)
    if item is None:
        raise ValueError("Interview not found.")

    tz_for_input = payload.source_timezone or item.source_timezone or user.timezone
    new_sched_utc = normalize_to_utc(payload.new_scheduled_at, tz_for_input)
    duration = payload.duration_minutes or item.duration_minutes

    sched_repo.cancel_pending_reminders_for_interview(item.id)
    item.previous_scheduled_at = item.scheduled_at
    item.scheduled_at = new_sched_utc
    item.duration_minutes = duration
    item.end_at = new_sched_utc + timedelta(minutes=duration)
    item.source_timezone = resolve_timezone_name(tz_for_input)
    if payload.meeting_link is not None:
        item.meeting_link = payload.meeting_link.strip() or None
    item.reschedule_count += 1
    item.status = "rescheduled" if new_sched_utc >= utc_now() else "overdue"

    app = item.application
    company = app.company_name if app else "Company"
    role = app.role_title if app else "Role"

    _schedule_default_interview_reminders(sched_repo, item, company, role)
    sched_repo.create_notification_if_absent(
        user_id=item.user_id,
        application_id=item.application_id,
        interview_id=item.id,
        notification_type="schedule_rescheduled",
        severity="warning",
        title=f"Interview Rescheduled: {company}",
        message=f"Round {item.round_number} ({item.title}) moved to {format_in_user_timezone(new_sched_utc, user.timezone)}.",
        action_url="/schedule",
        dedupe_key=f"notif:manual_resched:{item.id}:{item.reschedule_count}:{int(new_sched_utc.timestamp())}",
    )
    if app:
        app_repo.add_event(
            application_id=app.id,
            event_type="interview_rescheduled",
            title=f"Round {item.round_number} Rescheduled",
            event_at=new_sched_utc,
            round_number=item.round_number,
            notes=payload.reason,
        )
    db.commit()
    return serialize_interview(sched_repo.get_interview_by_id(item.id) or item, user.timezone)


def mark_interview_completed(db: Session, interview_id: str) -> InterviewOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    app_repo = ApplicationRepository(db)
    item = sched_repo.get_interview_by_id(interview_id)
    if item is None:
        raise ValueError("Interview not found.")
    item.status = "completed"
    sched_repo.cancel_pending_reminders_for_interview(item.id)
    if item.application:
        if item.application.status == "Interview Scheduled":
            item.application.status = "Interview Completed"
        app_repo.add_event(
            application_id=item.application_id,
            event_type="interview_completed",
            title=f"Round {item.round_number} Completed: {item.title}",
            round_number=item.round_number,
        )
    db.commit()
    return serialize_interview(sched_repo.get_interview_by_id(item.id) or item, user.timezone)


def cancel_interview(
    db: Session, interview_id: str, payload: Optional[InterviewCancelRequest] = None
) -> InterviewOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    app_repo = ApplicationRepository(db)
    item = sched_repo.get_interview_by_id(interview_id)
    if item is None:
        raise ValueError("Interview not found.")
    item.status = "cancelled"
    item.cancellation_reason = payload.reason if payload else None
    sched_repo.cancel_pending_reminders_for_interview(item.id)
    if item.application:
        app_repo.add_event(
            application_id=item.application_id,
            event_type="interview_cancelled",
            title=f"Round {item.round_number} Cancelled: {item.title}",
            round_number=item.round_number,
            notes=item.cancellation_reason,
        )
    sched_repo.create_notification_if_absent(
        user_id=item.user_id,
        application_id=item.application_id,
        interview_id=item.id,
        notification_type="schedule_cancelled",
        severity="info",
        title=f"Interview Cancelled: {item.application.company_name if item.application else 'Interview'}",
        message=f"Round {item.round_number} ({item.title}) was cancelled.",
        action_url="/schedule",
        dedupe_key=f"notif:manual_cancel:{item.id}:{int(utc_now().timestamp())}",
    )
    db.commit()
    return serialize_interview(sched_repo.get_interview_by_id(item.id) or item, user.timezone)


def create_custom_reminder(db: Session, payload: ReminderCreateRequest) -> ReminderOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    trigger_utc = normalize_to_utc(payload.trigger_at, payload.source_timezone or user.timezone)

    app_id = payload.application_id
    if payload.assessment_id and not app_id:
        a = sched_repo.get_assessment_by_id(payload.assessment_id)
        if a is None:
            raise ValueError("Assessment not found.")
        app_id = a.application_id
    if payload.interview_id and not app_id:
        iv = sched_repo.get_interview_by_id(payload.interview_id)
        if iv is None:
            raise ValueError("Interview not found.")
        app_id = iv.application_id

    dedupe_key = (
        f"custom:{user.id}:{app_id or 'none'}:{payload.assessment_id or 'none'}:"
        f"{payload.interview_id or 'none'}:{int(trigger_utc.timestamp())}:{payload.title[:24]}"
    )
    existing = sched_repo.get_reminder_by_dedupe_key(dedupe_key)
    if existing is not None:
        return serialize_reminder(sched_repo.get_reminder_by_id(existing.id) or existing, user.timezone)

    rem = sched_repo.create_reminder_if_absent(
        user_id=user.id,
        application_id=app_id,
        assessment_id=payload.assessment_id,
        interview_id=payload.interview_id,
        reminder_type=payload.reminder_type,
        title=payload.title.strip(),
        message=payload.message,
        trigger_at=trigger_utc,
        offset_minutes=None,
        status="pending",
        dedupe_key=dedupe_key,
    )
    db.commit()
    return serialize_reminder(sched_repo.get_reminder_by_id(rem.id) or rem, user.timezone)


def dismiss_reminder(db: Session, reminder_id: str) -> ReminderOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    rem = sched_repo.get_reminder_by_id(reminder_id)
    if rem is None:
        raise ValueError("Reminder not found.")
    rem.status = "dismissed"
    db.commit()
    return serialize_reminder(rem, user.timezone)


def process_due_reminders_and_overdue(
    db: Session, now_override: Optional[datetime] = None
) -> ReminderDispatchResponse:
    """Detect overdue items and dispatch due reminders into notifications without duplicates."""
    now = normalize_to_utc(now_override) if now_override else utc_now()
    sched_repo = ScheduleRepository(db)

    overdue_assessments_marked = 0
    overdue_interviews_marked = 0
    reminders_dispatched = 0
    notifications_created = 0

    candidates = sched_repo.list_overdue_candidates(now)
    for assessment in candidates["assessments"]:
        assessment.status = "overdue"
        overdue_assessments_marked += 1
        app = assessment.application
        deadline_epoch = int(normalize_to_utc(assessment.deadline_at).timestamp()) if assessment.deadline_at else 0
        notif = sched_repo.create_notification_if_absent(
            user_id=assessment.user_id,
            application_id=assessment.application_id,
            assessment_id=assessment.id,
            notification_type="item_overdue",
            severity="urgent",
            title=f"Assessment Overdue: {app.company_name if app else assessment.title}",
            message=f"{assessment.title} passed its scheduled deadline.",
            action_url="/schedule",
            dedupe_key=f"notif:overdue:assessment:{assessment.id}:{deadline_epoch}",
        )
        if notif is not None:
            notifications_created += 1

    for interview in candidates["interviews"]:
        if interview.scheduled_at is None:
            continue
        end_at = interview.end_at or (
            normalize_to_utc(interview.scheduled_at) + timedelta(minutes=interview.duration_minutes)
        )
        end_utc = normalize_to_utc(end_at)
        if end_utc < now:
            interview.status = "overdue"
            overdue_interviews_marked += 1
            app = interview.application
            sched_epoch = int(normalize_to_utc(interview.scheduled_at).timestamp())
            notif = sched_repo.create_notification_if_absent(
                user_id=interview.user_id,
                application_id=interview.application_id,
                interview_id=interview.id,
                notification_type="item_overdue",
                severity="warning",
                title=f"Interview Marked Overdue: {app.company_name if app else interview.title}",
                message=f"Round {interview.round_number} ({interview.title}) ended without completion status.",
                action_url="/schedule",
                dedupe_key=f"notif:overdue:interview:{interview.id}:{sched_epoch}",
            )
            if notif is not None:
                notifications_created += 1

    due_reminders = sched_repo.list_due_pending_reminders(now)
    for rem in due_reminders:
        # Cancel orphaned reminders if parent assessment/interview was closed
        if rem.assessment and rem.assessment.status in ("completed", "cancelled", "skipped"):
            rem.status = "cancelled"
            continue
        if rem.interview and rem.interview.status in ("completed", "cancelled", "no_show"):
            rem.status = "cancelled"
            continue

        rem.status = "sent"
        rem.sent_at = now
        reminders_dispatched += 1
        notif = sched_repo.create_notification_if_absent(
            user_id=rem.user_id,
            reminder_id=rem.id,
            application_id=rem.application_id,
            assessment_id=rem.assessment_id,
            interview_id=rem.interview_id,
            notification_type="reminder_due",
            severity="urgent" if "1h" in rem.reminder_type or "6h" in rem.reminder_type else "info",
            title=rem.title,
            message=rem.message,
            action_url="/schedule",
            dedupe_key=f"notif:reminder:{rem.id}",
        )
        if notif is not None:
            notifications_created += 1

    db.commit()
    return ReminderDispatchResponse(
        overdue_assessments_marked=overdue_assessments_marked,
        overdue_interviews_marked=overdue_interviews_marked,
        reminders_dispatched=reminders_dispatched,
        notifications_created=notifications_created,
    )


def scheduled_reminder_dispatch_task(_settings: Settings) -> None:
    """APScheduler background task checking overdue items and due reminders."""
    db = SessionLocal()
    try:
        res = process_due_reminders_and_overdue(db)
        if res.reminders_dispatched or res.overdue_assessments_marked or res.overdue_interviews_marked:
            logger.info(
                "Scheduled reminder sweep: dispatched=%d overdue_assessments=%d overdue_interviews=%d",
                res.reminders_dispatched,
                res.overdue_assessments_marked,
                res.overdue_interviews_marked,
            )
    except Exception:
        logger.exception("Scheduled reminder sweep failed")
    finally:
        db.close()


def get_schedule_overview(db: Session) -> ScheduleOverviewOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    user_tz = resolve_timezone_name(user.timezone)

    interviews = sched_repo.list_interviews(user.id)
    assessments = sched_repo.list_assessments(user.id)
    reminders = sched_repo.list_reminders(user.id, status="pending")
    unread_count = sched_repo.count_unread_notifications(user.id)

    upcoming_interviews = [
        serialize_interview(i, user_tz)
        for i in interviews
        if i.status in ("scheduled", "rescheduled")
    ]
    upcoming_assessments = [
        serialize_assessment(a, user_tz)
        for a in assessments
        if a.status in ("scheduled",)
    ]
    overdue_count = sum(1 for i in interviews if i.status == "overdue") + sum(
        1 for a in assessments if a.status == "overdue"
    )

    return ScheduleOverviewOut(
        user_timezone=user_tz,
        current_local_time=format_in_user_timezone(utc_now(), user_tz) or "",
        upcoming_interviews=upcoming_interviews,
        upcoming_assessments=upcoming_assessments,
        overdue_count=overdue_count,
        pending_reminders_count=len(reminders),
        unread_notifications_count=unread_count,
    )


def get_notification_feed(
    db: Session, *, unread_only: bool = False, limit: int = 50
) -> NotificationFeedOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    user_tz = resolve_timezone_name(user.timezone)
    rows = sched_repo.list_notifications(user.id, unread_only=unread_only, limit=limit)
    return NotificationFeedOut(
        unread_count=sched_repo.count_unread_notifications(user.id),
        total=sched_repo.count_total_notifications(user.id),
        items=[serialize_notification(n, user_tz) for n in rows],
    )


def mark_notification_as_read(db: Session, notification_id: str) -> NotificationOut:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    notif = sched_repo.mark_notification_read(notification_id, user.id)
    if notif is None:
        raise ValueError("Notification not found.")
    db.commit()
    return serialize_notification(notif, resolve_timezone_name(user.timezone))


def mark_all_notifications_as_read(db: Session) -> Dict[str, int]:
    user = JobRepository(db).get_or_create_default_user()
    sched_repo = ScheduleRepository(db)
    updated = sched_repo.mark_all_notifications_read(user.id)
    db.commit()
    return {"marked_read": updated}
