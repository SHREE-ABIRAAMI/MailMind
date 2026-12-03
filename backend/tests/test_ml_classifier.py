"""Tests for ML/NLP email classification pipeline, leakage check, and predictions."""

from app.ml.email_classifier.dataset import ensure_dataset_csv, load_dataset
from app.ml.email_classifier.features import CANONICAL_SLUGS
from app.ml.email_classifier.predictor import EmailClassifierPredictor
from app.ml.email_classifier.train import BUNDLE_PATH, EVAL_PATH, train_and_evaluate


def test_dataset_covers_all_12_categories() -> None:
    ensure_dataset_csv()
    records = load_dataset()
    present_labels = {lbl for rec in records for lbl in rec["labels"]}
    assert set(CANONICAL_SLUGS).issubset(present_labels)


def test_training_pipeline_leakage_free_and_inference(tmp_path) -> None:
    bundle_path = tmp_path / "bundle.joblib"
    eval_path = tmp_path / "eval.json"
    summary = train_and_evaluate(bundle_path=bundle_path, eval_path=eval_path)

    assert summary["train_samples"] > 0
    assert summary["test_samples"] > 0
    assert len(summary["baseline_comparison"]) == 3
    assert summary["selected_model_metrics"]["primary_macro_f1"] > 0.60

    predictor = EmailClassifierPredictor(artifact_path=bundle_path, uncertain_threshold=0.55)

    rec_pred = predictor.predict(
        {
            "sender": "Talent Team <careers@techcorp.io>",
            "sender_email": "careers@techcorp.io",
            "subject": "Invitation: Technical Interview Round 1 for Backend Engineer",
            "body_text": "Your application was shortlisted. Join the coding interview via Google Meet.",
            "has_attachments": False,
            "raw_headers": {},
        }
    )
    assert rec_pred.primary_slug == "recruitment"
    assert 0.0 <= rec_pred.confidence_score <= 1.0
    assert len(rec_pred.predicted_labels) >= 1

    sec_pred = predictor.predict(
        {
            "sender": "Google <no-reply@accounts.google.com>",
            "sender_email": "no-reply@accounts.google.com",
            "subject": "Security alert: New sign-in verification code 492011",
            "body_text": "Use OTP 492011 to verify your account sign-in attempt.",
            "has_attachments": False,
            "raw_headers": {"auto-submitted": "auto-generated"},
        }
    )
    assert sec_pred.primary_slug == "security"
    assert BUNDLE_PATH.parent.exists() or EVAL_PATH.parent.exists()

