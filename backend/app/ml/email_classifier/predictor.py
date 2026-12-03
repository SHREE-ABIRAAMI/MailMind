"""Inference wrapper for MailMind multi-label email classification."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.core.config import Settings
from app.ml.email_classifier.features import extract_sender_tokens, normalize_email_text
from app.ml.email_classifier.train import BUNDLE_PATH, train_and_evaluate


@dataclass
class ClassificationPrediction:
    model_version: str
    primary_slug: str
    predicted_labels: List[Dict[str, Any]]
    confidence_score: float
    is_uncertain: bool
    explanation: Dict[str, Any]


class EmailClassifierPredictor:
    """Thread-safe lazy loader and predictor for the trained email classifier bundle."""

    def __init__(self, artifact_path: Path, uncertain_threshold: float = 0.55):
        self.artifact_path = artifact_path
        self.uncertain_threshold = uncertain_threshold
        self._bundle: Optional[Dict[str, Any]] = None

    def _load(self) -> Dict[str, Any]:
        if self._bundle is None:
            if not self.artifact_path.exists():
                train_and_evaluate(bundle_path=self.artifact_path)
            self._bundle = joblib.load(self.artifact_path)
        return self._bundle

    def predict(self, email_payload: Dict[str, Any]) -> ClassificationPrediction:
        """Predict primary category, multi-label scores, confidence, and top explanation cues."""
        bundle = self._load()
        pipeline = bundle["pipeline"]
        classes: List[str] = bundle["classes"]
        ml_threshold = float(bundle.get("multilabel_threshold", 0.40))
        model_version = str(bundle.get("model_version", "mailmind-email-clf-v1.0"))

        probs = pipeline.predict_proba([email_payload])[0]
        ranked_indices = np.argsort(probs)[::-1]
        top_idx = int(ranked_indices[0])
        second_idx = int(ranked_indices[1]) if len(ranked_indices) > 1 else top_idx

        primary_slug = classes[top_idx]
        primary_prob = float(probs[top_idx])
        second_prob = float(probs[second_idx])

        # Multi-label assignments: include primary plus any category above threshold
        predicted_labels: List[Dict[str, Any]] = []
        for idx in ranked_indices:
            score = float(probs[idx])
            if idx == top_idx or score >= ml_threshold:
                predicted_labels.append(
                    {
                        "slug": classes[idx],
                        "score": round(score, 4),
                    }
                )
            if len(predicted_labels) >= 4:
                break

        # Flag as uncertain if primary probability is below threshold or margin is narrow (<0.10)
        margin = primary_prob - second_prob
        is_uncertain = primary_prob < self.uncertain_threshold or (
            primary_prob < 0.70 and margin < 0.10
        )

        # Extract human-readable cues present in subject/sender/body
        subj_tokens = normalize_email_text(str(email_payload.get("subject") or "")).split()[:8]
        sender_cues = extract_sender_tokens(
            str(email_payload.get("sender") or ""),
            str(email_payload.get("sender_email") or ""),
        ).split()

        explanation = {
            "model": bundle.get("selected_model", "OneVsRest"),
            "top_candidates": [
                {"slug": classes[int(i)], "score": round(float(probs[int(i)]), 4)}
                for i in ranked_indices[:3]
            ],
            "margin_over_second": round(margin, 4),
            "sender_signals": sender_cues[:4],
            "subject_tokens": subj_tokens[:6],
        }

        return ClassificationPrediction(
            model_version=model_version,
            primary_slug=primary_slug,
            predicted_labels=predicted_labels,
            confidence_score=round(primary_prob, 4),
            is_uncertain=is_uncertain,
            explanation=explanation,
        )


_predictor_cache: Optional[EmailClassifierPredictor] = None


def get_email_predictor(settings: Settings) -> EmailClassifierPredictor:
    """Return cached predictor configured from Settings."""
    global _predictor_cache
    target_path = Path(settings.EMAIL_CLASSIFIER_ARTIFACT_PATH)
    if not target_path.is_absolute():
        target_path = BUNDLE_PATH
    if _predictor_cache is None or _predictor_cache.artifact_path != target_path:
        _predictor_cache = EmailClassifierPredictor(
            artifact_path=target_path,
            uncertain_threshold=settings.CLASSIFICATION_UNCERTAIN_THRESHOLD,
        )
    return _predictor_cache

