"""Phase 2 relational models for job sources, job listings, source links, skills, and preferences."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, new_uuid, utc_now


class JobSource(Base, TimestampMixin):
    """External job API/feed provider with availability and error tracking."""

    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False)
    requires_api_key: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    availability_status: Mapped[str] = mapped_column(
        String(32), default="available", nullable=False
    )
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attribution_text: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class JobListing(Base, TimestampMixin):
    """Canonical deduplicated external job listing with freshness and availability state."""

    __tablename__ = "job_listings"
    __table_args__ = (
        Index("ix_job_listings_company_title", "normalized_company", "normalized_title"),
        Index("ix_job_listings_published", "published_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    primary_source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_sources.id"), nullable=False, index=True
    )
    external_job_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    normalized_title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    normalized_company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), default="", nullable=False, index=True)
    normalized_location: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    work_mode: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False, index=True)
    employment_type: Mapped[str] = mapped_column(
        String(64), default="unknown", nullable=False, index=True
    )
    experience_level: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    salary_text: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    salary_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salary_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    description_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_html_sanitized: Mapped[str] = mapped_column(Text, default="", nullable=False)
    original_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    source_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    first_discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    availability_status: Mapped[str] = mapped_column(
        String(32), default="active", nullable=False, index=True
    )
    raw_metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    primary_source: Mapped["JobSource"] = relationship()
    source_records: Mapped[List["JobListingSource"]] = relationship(
        back_populates="job_listing",
        cascade="all, delete-orphan",
    )
    skills: Mapped[List["JobSkill"]] = relationship(
        back_populates="job_listing",
        cascade="all, delete-orphan",
    )


class JobListingSource(Base):
    """Per-provider occurrence preserving external IDs and original application links."""

    __tablename__ = "job_listing_sources"
    __table_args__ = (
        UniqueConstraint("source_id", "external_job_id", name="uq_source_external_job"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    job_listing_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_job_id: Mapped[str] = mapped_column(String(255), nullable=False)
    original_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    source_published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    raw_payload_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    job_listing: Mapped["JobListing"] = relationship(back_populates="source_records")
    source: Mapped["JobSource"] = relationship()


class JobSkill(Base):
    """Extracted skill tags associated with a discovered job listing."""

    __tablename__ = "job_skills"
    __table_args__ = (
        UniqueConstraint("job_listing_id", "skill_name", name="uq_job_listing_skill"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    job_listing_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    job_listing: Mapped["JobListing"] = relationship(back_populates="skills")


class UserJobPreference(Base, TimestampMixin):
    """Configurable user preferences for job discovery and filtering."""

    __tablename__ = "user_job_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    target_roles_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_skills_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    experience_level: Mapped[str] = mapped_column(String(64), default="any", nullable=False)
    preferred_locations_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    work_modes_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    employment_types_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    min_salary: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(16), default="INR", nullable=False)
    auto_sync_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class JobSyncLog(Base):
    """Telemetry log for on-demand and scheduled external job discovery runs."""

    __tablename__ = "job_sync_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("job_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    trigger_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    query_params_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="running", nullable=False)
    listings_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    listings_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    listings_deduplicated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    source: Mapped[Optional["JobSource"]] = relationship()

