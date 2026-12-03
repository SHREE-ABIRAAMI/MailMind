"""Phase 5 REST endpoints for unified job application tracking, timelines, and linking."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.ml.application_linking.evaluate import LINKING_EVAL_PATH
from app.repositories.application_repository import ApplicationRepository
from app.schemas.application_schemas import (
    ApplicationCreateRequest,
    ApplicationDetailOut,
    ApplicationUpdateRequest,
    AssociationSyncResponse,
    ManualEventCreateRequest,
    PaginatedApplicationsOut,
    PendingAssociationOut,
    ResolveAssociationRequest,
    UnifiedTimelineItemOut,
)
from app.services.application_service import (
    DuplicateApplicationError,
    add_manual_recruitment_event,
    create_user_confirmed_application,
    get_unified_timeline,
    list_paginated_applications,
    list_pending_associations,
    resolve_association,
    serialize_application_detail,
    sync_email_application_associations,
    update_application_details,
)

router = APIRouter(tags=["Applications & Timeline"])


@router.get("/applications", response_model=PaginatedApplicationsOut)
def list_applications(
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedApplicationsOut:
    return list_paginated_applications(
        db, status=status, search=search, page=page, page_size=page_size
    )


@router.post("/applications", response_model=ApplicationDetailOut, status_code=201)
def create_application(
    payload: ApplicationCreateRequest,
    db: Session = Depends(get_db),
) -> ApplicationDetailOut:
    try:
        return create_user_confirmed_application(db, payload)
    except DuplicateApplicationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/applications/timeline/all", response_model=List[UnifiedTimelineItemOut])
def unified_timeline(
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
) -> List[UnifiedTimelineItemOut]:
    return get_unified_timeline(db, limit=limit)


@router.get("/applications/associations/pending", response_model=List[PendingAssociationOut])
def pending_email_associations(db: Session = Depends(get_db)) -> List[PendingAssociationOut]:
    return list_pending_associations(db)


@router.post("/applications/associations/sync", response_model=AssociationSyncResponse)
def sync_associations(db: Session = Depends(get_db)) -> AssociationSyncResponse:
    return sync_email_application_associations(db)


@router.post("/applications/associations/{association_id}/resolve")
def resolve_pending_association(
    association_id: str,
    payload: ResolveAssociationRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        return resolve_association(db, association_id, payload)
    except DuplicateApplicationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/applications/{application_id}", response_model=ApplicationDetailOut)
def get_application_detail(
    application_id: str, db: Session = Depends(get_db)
) -> ApplicationDetailOut:
    repo = ApplicationRepository(db)
    app = repo.get_by_id(application_id)
    if app is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return serialize_application_detail(app)


@router.patch("/applications/{application_id}", response_model=ApplicationDetailOut)
def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    db: Session = Depends(get_db),
) -> ApplicationDetailOut:
    try:
        return update_application_details(db, application_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/applications/{application_id}/events", response_model=ApplicationDetailOut)
def add_application_event(
    application_id: str,
    payload: ManualEventCreateRequest,
    db: Session = Depends(get_db),
) -> ApplicationDetailOut:
    try:
        return add_manual_recruitment_event(db, application_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/ml/application-linking-evaluation")
def get_linking_evaluation() -> Dict[str, Any]:
    path = Path(LINKING_EVAL_PATH)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Application linking evaluation report not found.")
    return json.loads(path.read_text(encoding="utf-8"))

