"""Phase 4 tests for 14-intent recruitment classifier, thread-aware entity/date extraction, and APIs."""

from datetime import datetime, timedelta, timezone

from app.core.security import encrypt_secret
from app.database.seed import seed_categories
from app.ml.entity_extraction.evaluate import evaluate_entity_extractor
from app.ml.entity_extraction.extractor import extract_recruitment_information
from app.ml.recruitment_classifier.dataset import (
    INTENT_HIERARCHY,
    ensure_recruitment_dataset_csv,
    load_recruitment_dataset,
)
from app.ml.recruitment_classifier.predictor import RecruitmentIntentPredictor
from app.ml.recruitment_classifier.train import train_and_evaluate_recruitment_classifier
from app.repositories.email_repository import EmailRepository
from app.services.email_service import classify_email_record


def test_recruitment_dataset_covers_all_14_intents() -> None:
    ensure_recruitment_dataset_csv()
    rows = load_recruitment_dataset()
    intents = {r["intent"] for r in rows}
    assert set(INTENT_HIERARCHY.keys()) == intents


def test_recruitment_classifier_training_and_prediction(tmp_path) -> None:
    bundle = tmp_path / "rec_bundle.joblib"
    eval_json = tmp_path / "rec_eval.json"
    summary = train_and_evaluate_recruitment_classifier(bundle_path=bundle, eval_path=eval_json)
    assert summary["selected_model_metrics"]["family_accuracy"] >= 0.80

    pred = RecruitmentIntentPredictor(artifact_path=bundle)
    p1 = pred.predict(
        {
            "sender": "Razorpay Talent <careers@razorpay.com>",
            "sender_email": "careers@razorpay.com",
            "subject": "Technical Interview Round 1 - Backend Engineer",
            "body_text": "Join Google Meet https://meet.google.com/abc-defg-hij tomorrow at 3 PM IST.",
        }
    )
    assert p1.intent == "technical_interview_invitation"
    assert p1.intent_family == "interview"

    p2 = pred.predict(
        {
            "sender": "HackerRank <noreply@hackerrank.com>",
            "sender_email": "noreply@hackerrank.com",
            "subject": "Invitation: Python & SQL Coding Assessment",
            "body_text": "Complete your online coding test before Friday 11:59 PM IST.",
        }
    )
    assert p2.intent == "assessment_invitation"


def test_entity_extraction_dates_thread_context_and_unknown_preservation(tmp_path) -> None:
    eval_summary = evaluate_entity_extractor(output_path=tmp_path / "ext_eval.json")
    assert eval_summary["entity_metrics"]["f1_score"] == 1.0
    assert eval_summary["datetime_accuracy"] == 1.0

    # Unknown fields must stay None rather than fabricated
    minimal = extract_recruitment_information(
        email_id="e-min",
        subject="Application update",
        body_text="Thank you for your interest. We will be in touch soon.",
        sender="No Reply <noreply@greenhouse.io>",
        sender_email="noreply@greenhouse.io",
        received_at=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
        intent="application_acknowledgement",
        stage="Application Acknowledged",
        thread_messages=[],
    )
    assert minimal.extracted_fields["company_name"] is None
    assert minimal.extracted_fields["job_role"] is None
    assert minimal.extracted_fields["interview_date"] is None
    assert minimal.extracted_fields["meeting_link"] is None

    # Cancellation preserves event_status='cancelled'
    cancelled = extract_recruitment_information(
        email_id="e-can",
        subject="Interview Cancelled - Backend Engineer",
        body_text="Your interview with Swiggy scheduled for Dec 15, 2026 has been cancelled.",
        sender="Swiggy <interviews@swiggy.in>",
        sender_email="interviews@swiggy.in",
        received_at=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
        intent="interview_cancellation",
        stage="Interview Cancelled",
        thread_messages=[],
    )
    assert cancelled.extracted_fields["event_status"] == "cancelled"
    assert cancelled.extracted_fields["company_name"] == "Swiggy"


def test_recruitment_extraction_api_and_thread_context_workflow(
    client, db_session, test_settings
) -> None:
    cats = seed_categories(db_session)
    repo = EmailRepository(db_session)
    user = repo.get_or_create_user("candidate@gmail.com")
    account = repo.upsert_gmail_account(
        user_id=user.id,
        email_address="candidate@gmail.com",
        encrypted_access_token=encrypt_secret("tok", test_settings),
        encrypted_refresh_token=None,
        token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )

    thread = repo.get_or_create_thread(
        account_id=account.id,
        gmail_thread_id="thr_rec_1",
        subject="Backend Engineer at Razorpay",
        last_message_at=datetime.now(timezone.utc),
    )

    # Message 1 in thread establishes company + role
    m1, _ = repo.upsert_email(
        account_id=account.id,
        thread_id=thread.id,
        gmail_message_id="gm_rec_1",
        sender="Razorpay Talent <careers@razorpay.com>",
        sender_email="careers@razorpay.com",
        recipients=["candidate@gmail.com"],
        cc=[],
        subject="Application Received - Backend Engineer",
        snippet="Thank you for applying to Razorpay for the Backend Engineer role.",
        body_text="Thank you for applying to Razorpay for the Backend Engineer role (Job ID: RZP-881).",
        body_html_sanitized="",
        received_at=datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc),
        labels=["INBOX"],
        is_read=True,
        is_important=True,
        has_attachments=False,
        attachments_meta=[],
        raw_headers={},
    )
    classify_email_record(repo, m1, cats, test_settings)

    # Message 2 in same thread is a terse reschedule reply omitting company & role
    m2, _ = repo.upsert_email(
        account_id=account.id,
        thread_id=thread.id,
        gmail_message_id="gm_rec_2",
        sender="Scheduling <no-reply@greenhouse.io>",
        sender_email="no-reply@greenhouse.io",
        recipients=["candidate@gmail.com"],
        cc=[],
        subject="Re: Interview Rescheduled",
        snippet="Rescheduled to Dec 16, 2026 at 4:00 PM IST.",
        body_text="Your interview has been rescheduled to Dec 16, 2026 at 4:00 PM IST via https://meet.google.com/rzp-new-99.",
        body_html_sanitized="",
        received_at=datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc),
        labels=["INBOX", "UNREAD"],
        is_read=False,
        is_important=True,
        has_attachments=False,
        attachments_meta=[],
        raw_headers={},
    )
    classify_email_record(repo, m2, cats, test_settings)
    db_session.commit()

    # Extract all / list extractions
    scan_resp = client.post("/api/v1/recruitment/extract-all")
    assert scan_resp.status_code == 200
    assert scan_resp.json()["extracted"] == 2

    list_resp = client.get("/api/v1/recruitment/extractions")
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert len(items) == 2

    rescheduled_item = next(i for i in items if i["email_id"] == m2.id)
    assert rescheduled_item["thread_context_used"] is True
    assert rescheduled_item["effective_fields"]["company_name"] == "Razorpay"
    assert rescheduled_item["effective_fields"]["job_role"] == "Backend Engineer"
    assert rescheduled_item["effective_fields"]["interview_date"] == "2026-12-16"
    assert rescheduled_item["effective_fields"]["interview_time"] == "16:00"
    assert rescheduled_item["evidence_spans"]["meeting_link"]["source"] == "body"

    # Correct extraction while preserving raw extracted_fields
    corr_resp = client.post(
        f"/api/v1/recruitment/extractions/{rescheduled_item['id']}/correct",
        json={
            "corrected_fields": {"job_role": "Senior Backend Engineer"},
            "recruitment_stage": "Technical Interview Rescheduled",
            "correction_notes": "Confirmed role level with recruiter",
        },
    )
    assert corr_resp.status_code == 200
    updated = corr_resp.json()
    assert updated["user_verified"] is True
    assert updated["extracted_fields"]["job_role"] == "Backend Engineer"
    assert updated["effective_fields"]["job_role"] == "Senior Backend Engineer"

    eval_resp = client.get("/api/v1/ml/recruitment-evaluation")
    assert eval_resp.status_code == 200
    assert eval_resp.json()["intent_classification"] is not None
    assert eval_resp.json()["entity_extraction"] is not None

