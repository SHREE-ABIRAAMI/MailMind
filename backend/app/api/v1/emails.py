"""Email inbox, detail, classification correction, and feedback export endpoints."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.email_models import Email, UserClassificationCorrection
from app.repositories.email_repository import EmailRepository
from app.schemas.email_schemas import (
    CorrectionRequest,
    EmailDetailOut,
    PaginatedEmailsOut,
)
from app.services.email_service import (
    apply_email_correction,
    list_paginated_emails,
    serialize_email_detail,
)
from app.database.seed import seed_categories

router = APIRouter(prefix="/emails", tags=["Emails"])


@router.get("", response_model=PaginatedEmailsOut)
def list_emails(
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    unread_only: bool = Query(default=False),
    important_only: bool = Query(default=False),
    uncertain_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedEmailsOut:
    """List persisted emails with category segregation, search, and pagination."""
    return list_paginated_emails(
        db,
        category=category,
        search=search,
        unread_only=unread_only,
        important_only=important_only,
        uncertain_only=uncertain_only,
        page=page,
        page_size=page_size,
    )


@router.get("/feedback/export")
def export_correction_feedback(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Export user classification corrections paired with emails for future model retraining."""
    corrections = list(
        db.execute(
            select(UserClassificationCorrection)
            .options(
                joinedload(UserClassificationCorrection.email),
                joinedload(UserClassificationCorrection.corrected_category),
                joinedload(UserClassificationCorrection.classification_result),
            )
            .order_by(UserClassificationCorrection.created_at.desc())
        )
        .scalars()
        .all()
    )
    records = []
    for corr in corrections:
        if not corr.email:
            continue
        records.append(
            {
                "correction_id": corr.id,
                "email_id": corr.email_id,
                "sender_email": corr.email.sender_email,
                "subject": corr.email.subject,
                "body_text": corr.email.body_text[:2000],
                "corrected_category": corr.corrected_category.slug,
                "corrected_labels": corr.corrected_labels_json,
                "original_confidence": (
                    corr.classification_result.confidence_score
                    if corr.classification_result
                    else None
                ),
                "reason": corr.reason,
                "created_at": corr.created_at.isoformat(),
            }
        )
    return {"total_corrections": len(records), "records": records}


@router.get("/{email_id}", response_model=EmailDetailOut)
def get_email_detail(email_id: str, db: Session = Depends(get_db)) -> EmailDetailOut:
    """Fetch complete persisted email detail, attachment metadata, and classification history."""
    categories_by_slug = seed_categories(db)
    repo = EmailRepository(db)
    email = repo.get_email_by_id(email_id)
    if email is None:
        raise HTTPException(status_code=404, detail="Email not found.")
    return serialize_email_detail(email, categories_by_slug)


@router.post("/{email_id}/correct", response_model=EmailDetailOut)
def correct_email_category(
    email_id: str,
    payload: CorrectionRequest,
    db: Session = Depends(get_db),
) -> EmailDetailOut:
    """Store a user classification correction without overwriting model prediction history."""
    try:
        return apply_email_correction(
            db,
            email_id=email_id,
            corrected_category_slug=payload.corrected_category_slug,
            corrected_labels=payload.corrected_labels,
            reason=payload.reason,
        )
    except ValueError as exc:
        status = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc

