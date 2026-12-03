"""Phase 5 relational models for unified application tracking, timeline events, and email links."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, new_uuid, utc_now

APPLICATION_STATUSES: tuple[str, ...] = (
    "Saved",
    "Applied",
    "Application Acknowledged",
    "Shortlisted",
    "Assessment Pending",
    "Assessment Completed",
    "Interview Scheduled",
    "Interview Completed",
    "Offer Received",
    "Rejected",
    "Withdrawn",
    "On Hold",
)


class Application(Base, TimestampMixin):
    """Unified job application record connecting discovered jobs, manual entries, and emails."""

    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_listing_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("job_listings.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    normalized_company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    normalized_role: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    external_job_ref: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    application_reference: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    job_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    source_type: Mapped[str] = mapped_column(
        String(32), default="manual", nullable=False
    )  # discovered_job | manual | email_confirmed
    status: Mapped[str] = mapped_column(String(64), default="Saved", nullable=False, index=True)
    current_round: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    job_listing = relationship("JobListing")
    events: Mapped[List["RecruitmentEvent"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="RecruitmentEvent.event_at.asc()",
    )
    email_associations: Mapped[List["EmailApplicationAssociation"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )


class RecruitmentEvent(Base):
    """Chronological lifecycle event retaining source email or manual provenance."""

    __tablename__ = "recruitment_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    round_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_email_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="SET NULL"), nullable=True
    )
    extraction_record_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("extraction_records.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    application: Mapped["Application"] = relationship(back_populates="events")
    source_email = relationship("Email")


class EmailApplicationAssociation(Base, TimestampMixin):
    """Confidence-scored link between a recruitment email and an application (or disambiguation queue)."""

    __tablename__ = "email_application_associations"
    __table_args__ = (
        UniqueConstraint("email_id", name="uq_email_single_association"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="CASCADE"), nullable=False, index=True
    )
    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="SET NULL"), nullable=True, index=True
    )
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confirmation_status: Mapped[str] = mapped_column(
        String(32), default="unlinked", nullable=False, index=True
    )  # auto_linked | confirmed | needs_confirmation | rejected | unlinked
    match_reasons_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    candidate_application_ids_json: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )

    email = relationship("Email")
    application: Mapped[Optional["Application"]] = relationship(
        back_populates="email_associations"
    )

