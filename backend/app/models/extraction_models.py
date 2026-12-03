"""Phase 4 relational model for recruitment intent classification and structured extraction."""

from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, new_uuid


class ExtractionRecord(Base, TimestampMixin):
    """Structured recruitment intelligence extracted from a recruitment email with evidence."""

    __tablename__ = "extraction_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("emails.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    intent_family: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    recruitment_intent: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    intent_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    recruitment_stage: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    extracted_fields_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    evidence_spans_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    field_confidence_json: Mapped[Dict[str, float]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    thread_context_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    corrected_fields_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON, nullable=True
    )
    correction_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    email = relationship("Email")

