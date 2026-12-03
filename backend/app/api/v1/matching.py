"""Phase 3 REST endpoints for user profile, JD analysis, and explainable job recommendations."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.ml.job_matching.evaluate import EVAL_PATH
from app.schemas.matching_schemas import (
    JobAnalysisOut,
    PaginatedRecommendationsOut,
    RecomputeMatchesResponse,
    UserProfileOut,
    UserProfileUpdate,
)
from app.services.matching_service import (
    analyze_single_job,
    get_full_user_profile,
    list_recommended_jobs,
    recompute_all_job_matches,
    save_full_user_profile,
)

router = APIRouter(tags=["Profile & Job Matching"])


@router.get("/profile", response_model=UserProfileOut)
def get_user_profile(db: Session = Depends(get_db)) -> UserProfileOut:
    """Return the editable candidate profile, skills, and preferences."""
    return get_full_user_profile(db)


@router.put("/profile", response_model=UserProfileOut)
def update_user_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
) -> UserProfileOut:
    """Save candidate profile and recompute job relevance rankings."""
    updated = save_full_user_profile(db, payload)
    recompute_all_job_matches(db)
    return updated


@router.post("/jobs/match/recompute", response_model=RecomputeMatchesResponse)
def trigger_match_recompute(db: Session = Depends(get_db)) -> RecomputeMatchesResponse:
    """Re-score all active discovered jobs against the user's current profile."""
    return recompute_all_job_matches(db)


@router.get("/jobs/recommended", response_model=PaginatedRecommendationsOut)
def get_recommended_jobs(
    min_score: float = Query(default=0.0, ge=0.0, le=100.0),
    work_mode: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedRecommendationsOut:
    """Return ranked job recommendations with matched/missing skills and score explanations."""
    return list_recommended_jobs(
        db,
        min_score=min_score,
        work_mode=work_mode,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}/analysis", response_model=JobAnalysisOut)
def get_job_analysis(job_id: str, db: Session = Depends(get_db)) -> JobAnalysisOut:
    """Return structured JD analysis (mandatory vs preferred skills, experience, education, duties)."""
    try:
        return analyze_single_job(db, job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/ml/job-matching-evaluation")
def get_job_matching_evaluation() -> Dict[str, Any]:
    """Return offline benchmark evaluation metrics for JD extraction and ranking relevance."""
    path = Path(EVAL_PATH)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Job matching evaluation report not found.")
    return json.loads(path.read_text(encoding="utf-8"))

