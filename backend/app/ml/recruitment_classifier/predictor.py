"""Inference wrapper for hierarchical 14-intent recruitment classification."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.ml.recruitment_classifier.dataset import INTENT_HIERARCHY
from app.ml.recruitment_classifier.train import (
    RECRUITMENT_BUNDLE_PATH,
    train_and_evaluate_recruitment_classifier,
)


@dataclass
class RecruitmentIntentPrediction:
    model_version: str
    intent: str
    intent_family: str
    stage: str
    confidence: float
    top_candidates: List[Dict[str, Any]]


class RecruitmentIntentPredictor:
    def __init__(self, artifact_path: Path = RECRUITMENT_BUNDLE_PATH):
        self.artifact_path = artifact_path
        self._bundle: Optional[Dict[str, Any]] = None

    def _load(self) -> Dict[str, Any]:
        if self._bundle is None:
            if not self.artifact_path.exists():
                train_and_evaluate_recruitment_classifier(bundle_path=self.artifact_path)
            self._bundle = joblib.load(self.artifact_path)
        return self._bundle

    def predict(self, email_payload: Dict[str, Any]) -> RecruitmentIntentPrediction:
        bundle = self._load()
        pipeline = bundle["pipeline"]
        classes: List[str] = list(bundle["classes"])
        model_version = str(bundle.get("model_version", "mailmind-recruit-clf-v1.0"))

        probs = pipeline.predict_proba([email_payload])[0]
        ranked = np.argsort(probs)[::-1]
        top_idx = int(ranked[0])
        intent = classes[top_idx]
        confidence = float(probs[top_idx])
        meta = INTENT_HIERARCHY.get(intent, {"family": "application", "stage": "Unknown"})

        return RecruitmentIntentPrediction(
            model_version=model_version,
            intent=intent,
            intent_family=meta["family"],
            stage=meta["stage"],
            confidence=round(confidence, 4),
            top_candidates=[
                {"intent": classes[int(i)], "score": round(float(probs[int(i)]), 4)}
                for i in ranked[:3]
            ],
        )


_predictor: Optional[RecruitmentIntentPredictor] = None


def get_recruitment_predictor() -> RecruitmentIntentPredictor:
    global _predictor
    if _predictor is None:
        _predictor = RecruitmentIntentPredictor()
    return _predictor

