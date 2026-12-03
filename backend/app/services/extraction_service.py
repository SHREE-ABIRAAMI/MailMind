"""Service orchestration for recruitment email intent classification and entity extraction."""

from datetime import timezone
import math
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ml.entity_extraction.extractor import extract_recruitment_information
from app.ml.recruitment_classifier.predictor import get_recruitment_predictor
from app.models.email_models import (
    Email,
    EmailClassificationResult,
    UserClassificationCorrection,
)
from app.models.extraction_models import ExtractionRecord
from app.repositories.email_repository import EmailRepository
from app.repositories.extraction_repository import ExtractionRepository
from app.schemas.extraction_schemas import (
    ExtractBatchResponse,
    ExtractionCorrectionRequest,
    ExtractionRecordOut,
    PaginatedExtractionsOut,
)


def serialize_extraction(record: ExtractionRecord) -> ExtractionRecordOut:
    extracted = dict(record.extracted_fields_json or {})
    effective = dict(extracted)
    if record.corrected_fields_json:
        for k, v in record.corrected_fields_json.items():
            effective[k] = v

    return ExtractionRecordOut(
        id=record.id,
        email_id=record.email_id,
        source_email_subject=record.email.subject,
        source_email_sender=record.email.sender,
        source_email_received_at=record.email.received_at,
        model_version=record.model_version,
        intent_family=record.intent_family,
        recruitment_intent=record.recruitment_intent,
        intent_confidence=record.intent_confidence,
        recruitment_stage=record.recruitment_stage,
        extracted_fields=extracted,
        effective_fields=effective,
        evidence_spans=record.evidence_spans_json or {},
        field_confidence=record.field_confidence_json or {},
        thread_context_used=record.thread_context_used,
        user_verified=record.user_verified,
        corrected_fields=record.corrected_fields_json,
        correction_notes=record.correction_notes,
        verified_at=record.verified_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def is_email_recruitment_related(email: Email) -> bool:
    if email.corrections:
        latest = email.corrections[0]
        if latest.corrected_category.slug == "recruitment":
            return True
        if "recruitment" in (latest.corrected_labels_json or []):
            return True
        return False

    active = next((c for c in email.classification_results if c.is_active), None)
    if active:
        if active.primary_category and active.primary_category.slug == "recruitment":
            return True
        if any(lbl.get("slug") == "recruitment" for lbl in (active.predicted_labels_json or [])):
            return True
    return False


def process_recruitment_email(db: Session, email: Email) -> ExtractionRecord:
    """Classify recruitment intent and extract traceable structured fields for one email."""
    repo = ExtractionRepository(db)
    predictor = get_recruitment_predictor()
    pred = predictor.predict(
        {
            "sender": email.sender,
            "sender_email": email.sender_email or "",
            "subject": email.subject,
            "body_text": email.body_text,
        }
    )

    thread_msgs = repo.get_prior_thread_messages(email)
    received_utc = (
        email.received_at.replace(tzinfo=timezone.utc)
        if email.received_at.tzinfo is None
        else email.received_at.astimezone(timezone.utc)
    )

    ext = extract_recruitment_information(
        email_id=email.id,
        subject=email.subject,
        body_text=email.body_text,
        sender=email.sender,
        sender_email=email.sender_email or "",
        received_at=received_utc,
        intent=pred.intent,
        stage=pred.stage,
        thread_messages=thread_msgs,
    )

    record = repo.upsert_extraction(
        email_id=email.id,
        model_version=pred.model_version,
        intent_family=pred.intent_family,
        recruitment_intent=pred.intent,
        intent_confidence=pred.confidence,
        recruitment_stage=pred.stage,
        extracted_fields=ext.extracted_fields,
        evidence_spans=ext.evidence_spans,
        field_confidence=ext.field_confidence,
        thread_context_used=ext.thread_context_used,
    )
    db.commit()
    db.refresh(record)
    return repo.get_by_id(record.id) or record


def process_all_recruitment_emails(db: Session) -> ExtractBatchResponse:
    """Scan all persisted emails classified as recruitment and extract structured records."""
    emails = list(
        db.execute(
            select(Email)
            .options(
                joinedload(Email.classification_results).joinedload(
                    EmailClassificationResult.primary_category
                ),
                joinedload(Email.corrections).joinedload(
                    UserClassificationCorrection.corrected_category
                ),
            )
            .order_by(Email.received_at.asc())
        )
        .unique()
        .scalars()
        .all()
    )

    processed = 0
    extracted = 0
    skipped = 0
    for email in emails:
        processed += 1
        if is_email_recruitment_related(email):
            process_recruitment_email(db, email)
            extracted += 1
        else:
            skipped += 1
    return ExtractBatchResponse(processed=processed, extracted=extracted, skipped=skipped)


def list_paginated_extractions(
    db: Session,
    *,
    intent: Optional[str] = None,
    stage: Optional[str] = None,
    verified_only: Optional[bool] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedExtractionsOut:
    repo = ExtractionRepository(db)
    rows, total = repo.list_extractions(
        intent=intent,
        stage=stage,
        verified_only=verified_only,
        search=search,
        page=page,
        page_size=page_size,
    )
    items = [serialize_extraction(r) for r in rows]
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedExtractionsOut(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def apply_extraction_correction(
    db: Session,
    *,
    extraction_id: str,
    payload: ExtractionCorrectionRequest,
) -> ExtractionRecordOut:
    repo = ExtractionRepository(db)
    email_repo = EmailRepository(db)
    record = repo.get_by_id(extraction_id)
    if record is None:
        raise ValueError("Extraction record not found.")

    updated = repo.save_correction(
        record,
        corrected_fields=payload.corrected_fields,
        recruitment_stage=payload.recruitment_stage,
        correction_notes=payload.correction_notes,
    )
    email_repo.add_audit_record(
        user_id=None,
        entity_type="extraction_record",
        entity_id=updated.id,
        action="extraction_corrected",
        metadata={
            "email_id": updated.email_id,
            "corrected_keys": list(payload.corrected_fields.keys()),
            "recruitment_stage": updated.recruitment_stage,
        },
    )
    return serialize_extraction(repo.get_by_id(updated.id) or updated)

