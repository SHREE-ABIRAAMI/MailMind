"""Phase 3 relational models for user profiles, skills, and explainable job matching results."""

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


class UserProfile(Base, TimestampMixin):
    """Extended candidate profile for intelligent job matching and ranking."""

    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    headline: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    bio_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    competencies_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    experience_level: Mapped[str] = mapped_column(String(64), default="entry", nullable=False)
    work_history_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    education_level: Mapped[str] = mapped_column(String(64), default="bachelor", nullable=False)
    education_field: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    certifications_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    additional_qualifications: Mapped[str] = mapped_column(Text, default="", nullable=False)


class UserSkill(Base, TimestampMixin):
    """Individual user skills with proficiency and years of experience."""

    __tablename__ = "user_skills"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_name", name="uq_user_skill_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    proficiency: Mapped[str] = mapped_column(String(32), default="intermediate", nullable=False)
    years_used: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class JobMatchingResult(Base):
    """Explainable profile-to-job relevance score and skill gap breakdown."""

    __tablename__ = "job_matching_results"
    __table_args__ = (
        UniqueConstraint("user_id", "job_listing_id", name="uq_user_job_match"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_listing_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    skill_score: Mapped[float] = mapped_column(Float, nullable=False)
    role_similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    location_score: Mapped[float] = mapped_column(Float, nullable=False)
    qualification_score: Mapped[float] = mapped_column(Float, nullable=False)

    matched_skills_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_required_skills_json: Mapped[List[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    missing_preferred_skills_json: Mapped[List[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    factor_breakdown_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    explanation_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    job_listing = relationship("JobListing")

