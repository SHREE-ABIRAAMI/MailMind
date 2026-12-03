"""Repository layer for recruitment extraction records and thread context lookup."""

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.models.base import utc_now
from app.models.email_models import Email
from app.models.extraction_models import ExtractionRecord


class ExtractionRepository:
    """Data-access abstraction for Phase 4 extraction records."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, extraction_id: str) -> Optional[ExtractionRecord]:
        return self.db.execute(
            select(ExtractionRecord)
            .options(joinedload(ExtractionRecord.email))
            .where(ExtractionRecord.id == extraction_id)
        ).scalar_one_or_none()

    def get_by_email_id(self, email_id: str) -> Optional[ExtractionRecord]:
        return self.db.execute(
            select(ExtractionRecord)
            .options(joinedload(ExtractionRecord.email))
            .where(ExtractionRecord.email_id == email_id)
        ).scalar_one_or_none()

    def get_prior_thread_messages(self, email: Email) -> List[Dict[str, Any]]:
        if not email.thread_id:
            return []
        rows = list(
            self.db.execute(
                select(Email)
                .where(
                    Email.thread_id == email.thread_id,
                    Email.id != email.id,
                )
                .order_by(Email.received_at.asc())
            )
            .scalars()
            .all()
        )
        return [
            {
                "id": row.id,
                "subject": row.subject,
                "body_text": row.body_text,
                "sender": row.sender,
                "sender_email": row.sender_email or "",
                "received_at": row.received_at,
            }
            for row in rows
        ]

    def upsert_extraction(
        self,
        *,
        email_id: str,
        model_version: str,
        intent_family: str,
        recruitment_intent: str,
        intent_confidence: float,
        recruitment_stage: str,
        extracted_fields: Dict[str, Any],
        evidence_spans: Dict[str, Any],
        field_confidence: Dict[str, float],
        thread_context_used: bool,
    ) -> ExtractionRecord:
        existing = self.get_by_email_id(email_id)
        if existing is None:
            existing = ExtractionRecord(
                email_id=email_id,
                model_version=model_version,
                intent_family=intent_family,
                recruitment_intent=recruitment_intent,
                intent_confidence=intent_confidence,
                recruitment_stage=recruitment_stage,
                extracted_fields_json=extracted_fields,
                evidence_spans_json=evidence_spans,
                field_confidence_json=field_confidence,
                thread_context_used=thread_context_used,
            )
            self.db.add(existing)
        else:
            existing.model_version = model_version
            existing.intent_family = intent_family
            existing.recruitment_intent = recruitment_intent
            existing.intent_confidence = intent_confidence
            if not existing.user_verified:
                existing.recruitment_stage = recruitment_stage
            existing.extracted_fields_json = extracted_fields
            existing.evidence_spans_json = evidence_spans
            existing.field_confidence_json = field_confidence
            existing.thread_context_used = thread_context_used
        self.db.flush()
        return existing

    def save_correction(
        self,
        record: ExtractionRecord,
        *,
        corrected_fields: Dict[str, Any],
        recruitment_stage: Optional[str],
        correction_notes: Optional[str],
    ) -> ExtractionRecord:
        merged = dict(record.corrected_fields_json or {})
        merged.update(corrected_fields)
        record.corrected_fields_json = merged
        if recruitment_stage:
            record.recruitment_stage = recruitment_stage.strip()
        if correction_notes is not None:
            record.correction_notes = correction_notes.strip() or None
        record.user_verified = True
        record.verified_at = utc_now()
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_extractions(
        self,
        *,
        intent: Optional[str] = None,
        stage: Optional[str] = None,
        verified_only: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[ExtractionRecord], int]:
        stmt = (
            select(ExtractionRecord)
            .join(Email, ExtractionRecord.email_id == Email.id)
            .options(joinedload(ExtractionRecord.email))
            .order_by(desc(Email.received_at))
        )
        if intent:
            stmt = stmt.where(ExtractionRecord.recruitment_intent == intent)
        if stage:
            stmt = stmt.where(ExtractionRecord.recruitment_stage == stage)
        if verified_only is True:
            stmt = stmt.where(ExtractionRecord.user_verified.is_(True))
        elif verified_only is False:
            stmt = stmt.where(ExtractionRecord.user_verified.is_(False))
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                Email.subject.ilike(term) | Email.sender.ilike(term) | Email.body_text.ilike(term)
            )

        rows = list(self.db.execute(stmt).unique().scalars().all())
        total = len(rows)
        offset = max(page - 1, 0) * page_size
        return rows[offset : offset + page_size], total

