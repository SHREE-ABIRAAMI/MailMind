"""Repository layer for Phase 6 assessments, interviews, reminders, and notifications."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.base import utc_now
from app.models.schedule_models import Assessment, Interview, Notification, Reminder


class ScheduleRepository:
    """Data-access methods for schedule, reminder, and notification entities."""

    def __init__(self, db: Session):
        self.db = db

    # ---- Assessments ----
    def get_assessment_by_id(self, assessment_id: str) -> Optional[Assessment]:
        return (
            self.db.execute(
                select(Assessment)
                .options(joinedload(Assessment.application))
                .where(Assessment.id == assessment_id)
            )
            .scalars()
            .first()
        )

    def get_assessment_by_app_email(
        self, application_id: str, source_email_id: str
    ) -> Optional[Assessment]:
        return (
            self.db.execute(
                select(Assessment)
                .options(joinedload(Assessment.application))
                .where(
                    Assessment.application_id == application_id,
                    Assessment.source_email_id == source_email_id,
                )
            )
            .scalars()
            .first()
        )

    def list_assessments(
        self,
        user_id: str,
        *,
        status: Optional[str] = None,
        application_id: Optional[str] = None,
    ) -> List[Assessment]:
        stmt = (
            select(Assessment)
            .options(joinedload(Assessment.application))
            .where(Assessment.user_id == user_id)
        )
        if status:
            stmt = stmt.where(Assessment.status == status)
        if application_id:
            stmt = stmt.where(Assessment.application_id == application_id)
        stmt = stmt.order_by(Assessment.deadline_at.asc().nulls_last(), Assessment.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def create_assessment(self, **kwargs: Any) -> Assessment:
        assessment = Assessment(**kwargs)
        self.db.add(assessment)
        self.db.flush()
        return assessment

    # ---- Interviews ----
    def get_interview_by_id(self, interview_id: str) -> Optional[Interview]:
        return (
            self.db.execute(
                select(Interview)
                .options(joinedload(Interview.application))
                .where(Interview.id == interview_id)
            )
            .scalars()
            .first()
        )

    def get_interview_by_app_email(
        self, application_id: str, source_email_id: str
    ) -> Optional[Interview]:
        return (
            self.db.execute(
                select(Interview)
                .options(joinedload(Interview.application))
                .where(
                    Interview.application_id == application_id,
                    Interview.source_email_id == source_email_id,
                )
            )
            .scalars()
            .first()
        )

    def get_latest_open_interview_for_application(
        self, application_id: str
    ) -> Optional[Interview]:
        return (
            self.db.execute(
                select(Interview)
                .options(joinedload(Interview.application))
                .where(
                    Interview.application_id == application_id,
                    Interview.status.in_(("scheduled", "rescheduled")),
                )
                .order_by(Interview.round_number.desc(), Interview.created_at.desc())
            )
            .scalars()
            .first()
        )

    def list_interviews(
        self,
        user_id: str,
        *,
        status: Optional[str] = None,
        application_id: Optional[str] = None,
    ) -> List[Interview]:
        stmt = (
            select(Interview)
            .options(joinedload(Interview.application))
            .where(Interview.user_id == user_id)
        )
        if status:
            stmt = stmt.where(Interview.status == status)
        if application_id:
            stmt = stmt.where(Interview.application_id == application_id)
        stmt = stmt.order_by(Interview.scheduled_at.asc().nulls_last(), Interview.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def create_interview(self, **kwargs: Any) -> Interview:
        interview = Interview(**kwargs)
        self.db.add(interview)
        self.db.flush()
        return interview

    # ---- Reminders ----
    def get_reminder_by_id(self, reminder_id: str) -> Optional[Reminder]:
        return (
            self.db.execute(
                select(Reminder)
                .options(joinedload(Reminder.application))
                .where(Reminder.id == reminder_id)
            )
            .scalars()
            .first()
        )

    def get_reminder_by_dedupe_key(self, dedupe_key: str) -> Optional[Reminder]:
        return self.db.execute(
            select(Reminder).where(Reminder.dedupe_key == dedupe_key)
        ).scalars().first()

    def create_reminder_if_absent(self, **kwargs: Any) -> Optional[Reminder]:
        dedupe_key = kwargs["dedupe_key"]
        existing = self.get_reminder_by_dedupe_key(dedupe_key)
        if existing is not None:
            return None
        reminder = Reminder(**kwargs)
        self.db.add(reminder)
        self.db.flush()
        return reminder

    def list_reminders(
        self,
        user_id: str,
        *,
        status: Optional[str] = None,
    ) -> List[Reminder]:
        stmt = (
            select(Reminder)
            .options(joinedload(Reminder.application))
            .where(Reminder.user_id == user_id)
        )
        if status:
            stmt = stmt.where(Reminder.status == status)
        stmt = stmt.order_by(Reminder.trigger_at.asc())
        return list(self.db.execute(stmt).scalars().all())

    def cancel_pending_reminders_for_interview(self, interview_id: str) -> int:
        rows = list(
            self.db.execute(
                select(Reminder).where(
                    Reminder.interview_id == interview_id,
                    Reminder.status == "pending",
                )
            )
            .scalars()
            .all()
        )
        for row in rows:
            row.status = "cancelled"
        return len(rows)

    def cancel_pending_reminders_for_assessment(self, assessment_id: str) -> int:
        rows = list(
            self.db.execute(
                select(Reminder).where(
                    Reminder.assessment_id == assessment_id,
                    Reminder.status == "pending",
                )
            )
            .scalars()
            .all()
        )
        for row in rows:
            row.status = "cancelled"
        return len(rows)

    def list_due_pending_reminders(self, now_utc: datetime) -> List[Reminder]:
        return list(
            self.db.execute(
                select(Reminder)
                .options(
                    joinedload(Reminder.application),
                    joinedload(Reminder.assessment),
                    joinedload(Reminder.interview),
                )
                .where(
                    Reminder.status == "pending",
                    Reminder.trigger_at <= now_utc,
                )
                .order_by(Reminder.trigger_at.asc())
            )
            .scalars()
            .all()
        )

    def list_overdue_candidates(self, now_utc: datetime) -> Dict[str, List[Any]]:
        assessments = list(
            self.db.execute(
                select(Assessment)
                .options(joinedload(Assessment.application))
                .where(
                    Assessment.status == "scheduled",
                    Assessment.deadline_at.isnot(None),
                    Assessment.deadline_at < now_utc,
                )
            )
            .scalars()
            .all()
        )
        interviews = list(
            self.db.execute(
                select(Interview)
                .options(joinedload(Interview.application))
                .where(
                    Interview.status.in_(("scheduled", "rescheduled")),
                    Interview.scheduled_at.isnot(None),
                )
            )
            .scalars()
            .all()
        )
        return {"assessments": assessments, "interviews": interviews}

    # ---- Notifications ----
    def create_notification_if_absent(self, **kwargs: Any) -> Optional[Notification]:
        dedupe_key = kwargs.get("dedupe_key")
        if dedupe_key:
            existing = self.db.execute(
                select(Notification).where(Notification.dedupe_key == dedupe_key)
            ).scalars().first()
            if existing is not None:
                return None
        notif = Notification(**kwargs)
        self.db.add(notif)
        self.db.flush()
        return notif

    def list_notifications(
        self,
        user_id: str,
        *,
        unread_only: bool = False,
        limit: int = 50,
    ) -> List[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def count_unread_notifications(self, user_id: str) -> int:
        return int(
            self.db.execute(
                select(func.count(Notification.id)).where(
                    Notification.user_id == user_id,
                    Notification.is_read.is_(False),
                )
            ).scalar()
            or 0
        )

    def count_total_notifications(self, user_id: str) -> int:
        return int(
            self.db.execute(
                select(func.count(Notification.id)).where(Notification.user_id == user_id)
            ).scalar()
            or 0
        )

    def mark_notification_read(self, notification_id: str, user_id: str) -> Optional[Notification]:
        notif = self.db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        ).scalars().first()
        if notif and not notif.is_read:
            notif.is_read = True
            notif.read_at = utc_now()
        return notif

    def mark_all_notifications_read(self, user_id: str) -> int:
        rows = list(
            self.db.execute(
                select(Notification).where(
                    Notification.user_id == user_id,
                    Notification.is_read.is_(False),
                )
            )
            .scalars()
            .all()
        )
        now = utc_now()
        for row in rows:
            row.is_read = True
            row.read_at = now
        return len(rows)

