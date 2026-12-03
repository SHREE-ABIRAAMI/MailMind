"""Categories, dashboard overview, and ML model evaluation endpoints."""

import json
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.seed import seed_categories
from app.database.session import get_db
from app.ml.email_classifier.train import EVAL_PATH
from app.schemas.email_schemas import CategoryOut, DashboardOverviewOut
from app.services.email_service import get_dashboard_overview

router = APIRouter(tags=["Dashboard & Categories"])


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> List[CategoryOut]:
    """Return all canonical email categories."""
    categories = seed_categories(db)
    return [CategoryOut.model_validate(cat) for cat in categories.values()]


@router.get("/dashboard/overview", response_model=DashboardOverviewOut)
def dashboard_overview(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DashboardOverviewOut:
    """Return real database-backed dashboard metrics and category distribution."""
    return get_dashboard_overview(db, settings)


@router.get("/ml/evaluation")
def get_ml_evaluation_report() -> Dict[str, Any]:
    """Return the persisted offline evaluation metrics for the active email classifier."""
    path = Path(EVAL_PATH)
    if not path.exists():
        raise HTTPException(status_code=404, detail="ML evaluation report not generated yet.")
    return json.loads(path.read_text(encoding="utf-8"))

