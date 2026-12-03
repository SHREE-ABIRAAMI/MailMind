"""Phase 6 relational models for assessments, interviews, reminders, and notifications."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, new_uuid, utc_now

ASSESSMENT_STATUSES: tuple[str, ...] = (
    "scheduled",
    "completed",
    "overdue",
    "cancelled",
    "skipped",
)

INTERVIEW_STATUSES: tuple[str, ...] = (
    "scheduled",
    "rescheduled",
    "completed",
    "cancelled",
    "overdue",
    "no_show",
)

REMINDER_STATUSES: tuple[str, ...] = (
    "pending",
    "sent",
    "dismissed",
    "cancelled",
    "failed",
)


class Assessment(Base, TimestampMixin):
    """Tracked technical/online assessment tied to a job application."""

    __tablename__ = "assessments"
    __table_args__ = (
        UniqueConstraint("application_id", "source_email_id", name="uq_assessment_app_email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_email_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="SET NULL"), nullable=True, index=True
    )
    extraction_record_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("extraction_records.id", ondelete="SET NULL"), nullable=True
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    assessment_type: Mapped[str] = mapped_column(String(64), default="coding_test", nullable=False)
    platform: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    assessment_link: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    deadline_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    source_timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    application = relationship("Application")
    source_email = relationship("Email")
    reminders: Mapped[List["Reminder"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class Interview(Base, TimestampMixin):
    """Tracked recruitment interview round supporting rescheduling and cancellation history."""

    __tablename__ = "interviews"
    __table_args__ = (
        UniqueConstraint("application_id", "source_email_id", name="uq_interview_app_email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_email_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="SET NULL"), nullable=True, index=True
    )
    extraction_record_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("extraction_records.id", ondelete="SET NULL"), nullable=True
    )

    round_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    interview_type: Mapped[str] = mapped_column(String(64), default="technical", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    source_timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    meeting_link: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    location_or_mode: Mapped[str] = mapped_column(String(64), default="video", nullable=False)
    interviewer_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    interviewer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False, index=True)
    reschedule_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    previous_scheduled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    application = relationship("Application")
    source_email = relationship("Email")
    reminders: Mapped[List["Reminder"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )


class Reminder(Base, TimestampMixin):
    """Scheduled reminder rule with unique dedupe_key to guarantee duplicate-safe delivery."""

    __tablename__ = "reminders"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_reminder_dedupe_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=True, index=True
    )
    assessment_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=True, index=True
    )
    interview_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("interviews.id", ondelete="CASCADE"), nullable=True, index=True
    )

    reminder_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    trigger_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    offset_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(160), nullable=False)

    application = relationship("Application")
    assessment: Mapped[Optional["Assessment"]] = relationship(back_populates="reminders")
    interview: Mapped[Optional["Interview"]] = relationship(back_populates="reminders")


class Notification(Base):
    """In-app notification feed generated by due reminders and schedule lifecycle updates."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_notification_dedupe_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reminder_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("reminders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assessment_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("assessments.id", ondelete="SET NULL"), nullable=True
    )
    interview_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("interviews.id", ondelete="SET NULL"), nullable=True
    )

    notification_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), default="info", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    action_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    dedupe_key: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

