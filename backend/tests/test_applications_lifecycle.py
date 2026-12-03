"""Phase 5 tests for unified application lifecycle, anti-duplication, linking, and timelines."""

from datetime import datetime, timedelta, timezone

from app.core.security import encrypt_secret
from app.database.seed import seed_categories, seed_job_sources
from app.integrations.job_sources.base import NormalizedJobRecord
from app.ml.application_linking.evaluate import evaluate_application_linker
from app.repositories.email_repository import EmailRepository
from app.repositories.job_repository import JobRepository
from app.services.email_service import classify_email_record


def test_linker_evaluation_metrics(tmp_path) -> None:
    out = tmp_path / "linking_eval.json"
    summary = evaluate_application_linker(output_path=out)
    assert out.exists()
    assert summary["matching_precision"] == 1.0
    assert summary["false_association_rate"] == 0.0


def test_application_creation_duplicate_guard_and_multi_round_timeline(
    client, db_session, test_settings
) -> None:
    sources = seed_job_sources(db_session, test_settings)
    job_repo = JobRepository(db_session)
    job, _, _ = job_repo.upsert_normalized_job(
        sources["remotive"],
        NormalizedJobRecord(
            source_slug="remotive",
            external_job_id="rzp-job-901",
            title="Backend Software Engineer",
            company_name="Razorpay",
            location="Bengaluru (Remote)",
            work_mode="remote",
            employment_type="full_time",
            experience_level="entry",
            salary_text=None,
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            description_text="Python FastAPI PostgreSQL",
            description_html_sanitized="",
            original_url="https://example.com/jobs/rzp-901",
            skills=["Python", "FastAPI"],
            published_at=datetime.now(timezone.utc),
        ),
    )
    db_session.commit()

    # Viewing a job does not create an application
    assert client.get("/api/v1/applications").json()["total"] == 0

    # Save job -> status 'Saved', applied_at is None
    save_resp = client.post(
        "/api/v1/applications",
        json={"job_listing_id": job.id, "status": "Saved"},
    )
    assert save_resp.status_code == 201
    saved = save_resp.json()
    assert saved["status"] == "Saved"
    assert saved["applied_at"] is None

    # Duplicate creation on same job_listing_id blocked with 409
    dup_resp = client.post(
        "/api/v1/applications",
        json={"job_listing_id": job.id, "status": "Applied"},
    )
    assert dup_resp.status_code == 409

    # Move Saved -> Applied and add multiple interview rounds
    upd_resp = client.patch(
        f"/api/v1/applications/{saved['id']}",
        json={"status": "Applied", "status_note": "Submitted via company portal"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["applied_at"] is not None

    r1 = client.post(
        f"/api/v1/applications/{saved['id']}/events",
        json={
            "event_type": "interview_completed",
            "title": "Technical Round 1 Completed",
            "round_number": 1,
            "new_status": "Interview Completed",
        },
    )
    assert r1.status_code == 200
    assert r1.json()["current_round"] == 1

    r2 = client.post(
        f"/api/v1/applications/{saved['id']}/events",
        json={
            "event_type": "interview_scheduled",
            "title": "System Design Round 2 Scheduled",
            "round_number": 2,
            "new_status": "Interview Scheduled",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["current_round"] == 2
    assert len(r2.json()["events"]) == 4


def test_confidence_based_email_linking_and_disambiguation(
    client, db_session, test_settings
) -> None:
    cats = seed_categories(db_session)
    email_repo = EmailRepository(db_session)
    user = email_repo.get_or_create_user("candidate@gmail.com")
    account = email_repo.upsert_gmail_account(
        user_id=user.id,
        email_address="candidate@gmail.com",
        encrypted_access_token=encrypt_secret("tok", test_settings),
        encrypted_refresh_token=None,
        token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )

    # Create two applications at the SAME company (to test disambiguation!)
    app_be = client.post(
        "/api/v1/applications",
        json={
            "company_name": "Razorpay",
            "role_title": "Backend Engineer",
            "external_job_ref": "RZP-101",
            "status": "Applied",
        },
    ).json()
    app_ml = client.post(
        "/api/v1/applications",
        json={
            "company_name": "Razorpay",
            "role_title": "Machine Learning Engineer",
            "external_job_ref": "RZP-202",
            "status": "Applied",
        },
    ).json()

    # Email 1: Exact Job ID RZP-101 -> should auto-link to app_be and advance to Assessment Pending
    thr1 = email_repo.get_or_create_thread(
        account_id=account.id,
        gmail_thread_id="thr_app_1",
        subject="Coding Assessment",
        last_message_at=datetime.now(timezone.utc),
    )
    m_exact, _ = email_repo.upsert_email(
        account_id=account.id,
        thread_id=thr1.id,
        gmail_message_id="gm_app_1",
        sender="HackerRank <noreply@hackerrank.com>",
        sender_email="noreply@hackerrank.com",
        recipients=["candidate@gmail.com"],
        cc=[],
        subject="Invitation: Python Coding Assessment - Razorpay (Job ID: RZP-101)",
        snippet="Complete assessment before Dec 18.",
        body_text="Complete your Razorpay assessment for Backend Engineer (Job ID: RZP-101) at https://www.hackerrank.com/tests/rzp before Dec 18, 2026.",
        body_html_sanitized="",
        received_at=datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc),
        labels=["INBOX"],
        is_read=False,
        is_important=True,
        has_attachments=False,
        attachments_meta=[],
        raw_headers={},
    )
    classify_email_record(email_repo, m_exact, cats, test_settings)

    # Email 2: Ambiguous (mentions Razorpay but omits role & job ID) -> must NOT auto-link!
    thr2 = email_repo.get_or_create_thread(
        account_id=account.id,
        gmail_thread_id="thr_app_2",
        subject="Next steps at Razorpay",
        last_message_at=datetime.now(timezone.utc),
    )
    m_ambig, _ = email_repo.upsert_email(
        account_id=account.id,
        thread_id=thr2.id,
        gmail_message_id="gm_app_2",
        sender="Razorpay Talent <careers@razorpay.com>",
        sender_email="careers@razorpay.com",
        recipients=["candidate@gmail.com"],
        cc=[],
        subject="Congratulations! Your profile has been shortlisted",
        snippet="Shortlisted by Razorpay.",
        body_text="We are pleased to share your profile has been shortlisted at Razorpay for next steps.",
        body_html_sanitized="",
        received_at=datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc),
        labels=["INBOX"],
        is_read=False,
        is_important=True,
        has_attachments=False,
        attachments_meta=[],
        raw_headers={},
    )
    classify_email_record(email_repo, m_ambig, cats, test_settings)
    db_session.commit()

    sync_resp = client.post("/api/v1/applications/associations/sync")
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["auto_linked"] == 1
    assert sync_data["needs_confirmation"] == 1

    # Verify app_be auto-progressed to Assessment Pending
    be_detail = client.get(f"/api/v1/applications/{app_be['id']}").json()
    assert be_detail["status"] == "Assessment Pending"
    assert be_detail["linked_email_count"] == 1

    # Verify ambiguous email appears in pending queue and can be resolved to app_ml
    pend = client.get("/api/v1/applications/associations/pending").json()
    assert len(pend) == 1
    assert pend[0]["confirmation_status"] == "needs_confirmation"

    res_resp = client.post(
        f"/api/v1/applications/associations/{pend[0]['association_id']}/resolve",
        json={"action": "link_existing", "application_id": app_ml["id"]},
    )
    assert res_resp.status_code == 200

    ml_detail = client.get(f"/api/v1/applications/{app_ml['id']}").json()
    assert ml_detail["status"] == "Shortlisted"

    # Unified timeline contains events from both applications with source references
    tl = client.get("/api/v1/applications/timeline/all").json()
    assert len(tl) >= 4
    assert any(item["source_email_id"] == m_exact.id for item in tl)

