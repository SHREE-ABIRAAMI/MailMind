"""Phase 4 REST endpoints for recruitment intent classification and structured extraction."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.ml.entity_extraction.evaluate import EXTRACTION_EVAL_PATH
from app.ml.recruitment_classifier.train import RECRUITMENT_EVAL_PATH
from app.repositories.email_repository import EmailRepository
from app.repositories.extraction_repository import ExtractionRepository
from app.schemas.extraction_schemas import (
    ExtractBatchResponse,
    ExtractionCorrectionRequest,
    ExtractionRecordOut,
    PaginatedExtractionsOut,
)
from app.services.extraction_service import (
    apply_extraction_correction,
    list_paginated_extractions,
    process_all_recruitment_emails,
    process_recruitment_email,
    serialize_extraction,
)

router = APIRouter(tags=["Recruitment Extraction"])


@router.get("/recruitment/extractions", response_model=PaginatedExtractionsOut)
def list_extractions(
    intent: Optional[str] = Query(default=None),
    stage: Optional[str] = Query(default=None),
    verified_only: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedExtractionsOut:
    """List structured recruitment extractions with source email references and verification state."""
    return list_paginated_extractions(
        db,
        intent=intent,
        stage=stage,
        verified_only=verified_only,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/recruitment/extractions/{extraction_id}", response_model=ExtractionRecordOut)
def get_extraction_detail(
    extraction_id: str, db: Session = Depends(get_db)
) -> ExtractionRecordOut:
    repo = ExtractionRepository(db)
    record = repo.get_by_id(extraction_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Extraction record not found.")
    return serialize_extraction(record)


@router.post("/recruitment/extractions/{extraction_id}/correct", response_model=ExtractionRecordOut)
def correct_extraction(
    extraction_id: str,
    payload: ExtractionCorrectionRequest,
    db: Session = Depends(get_db),
) -> ExtractionRecordOut:
    """Allow users to review and correct extracted recruitment fields while preserving raw output."""
    try:
        return apply_extraction_correction(db, extraction_id=extraction_id, payload=payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/recruitment/emails/{email_id}/extract", response_model=ExtractionRecordOut)
def extract_single_email(
    email_id: str, db: Session = Depends(get_db)
) -> ExtractionRecordOut:
    """Run recruitment intent classification and context-aware extraction on a specific email."""
    email_repo = EmailRepository(db)
    email = email_repo.get_email_by_id(email_id)
    if email is None:
        raise HTTPException(status_code=404, detail="Email not found.")
    record = process_recruitment_email(db, email)
    return serialize_extraction(record)


@router.post("/recruitment/extract-all", response_model=ExtractBatchResponse)
def extract_all_recruitment_emails(
    db: Session = Depends(get_db),
) -> ExtractBatchResponse:
    """Run recruitment intent and entity extraction across all recruitment-classified emails."""
    return process_all_recruitment_emails(db)


@router.get("/ml/recruitment-evaluation")
def get_recruitment_evaluation() -> Dict[str, Any]:
    """Return offline evaluation metrics for recruitment intent classification and extraction."""
    intent_path = Path(RECRUITMENT_EVAL_PATH)
    entity_path = Path(EXTRACTION_EVAL_PATH)
    return {
        "intent_classification": (
            json.loads(intent_path.read_text(encoding="utf-8"))
            if intent_path.exists()
            else None
        ),
        "entity_extraction": (
            json.loads(entity_path.read_text(encoding="utf-8"))
            if entity_path.exists()
            else None
        ),
    }

