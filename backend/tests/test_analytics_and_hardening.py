"""Phase 7 tests for analytics pipelines, CSV/JSON exports, system readiness, and hardening."""

from datetime import datetime, timedelta, timezone

from app.core.security import encrypt_secret
from app.database.seed import seed_categories, seed_job_sources
from app.integrations.job_sources.base import NormalizedJobRecord
from app.models.matching_models import JobMatchingResult
from app.repositories.application_repository import ApplicationRepository
from app.repositories.email_repository import EmailRepository
from app.repositories.job_repository import JobRepository
from app.services.email_service import classify_email_record


def test_analytics_overview_and_csv_json_exports(client, db_session, test_settings) -> None:
    cats = seed_categories(db_session)
    sources = seed_job_sources(db_session, test_settings)

    email_repo = EmailRepository(db_session)
    job_repo = JobRepository(db_session)
    app_repo = ApplicationRepository(db_session)
    user = job_repo.get_or_create_default_user()

    acct = email_repo.upsert_gmail_account(
        user_id=user.id,
        email_address="candidate@gmail.com",
        encrypted_access_token=encrypt_secret("tok", test_settings),
        encrypted_refresh_token=None,
        token_expiry=None,
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )
    thr = email_repo.get_or_create_thread(
        account_id=acct.id,
        gmail_thread_id="thr-analytics-1",
        subject="Interview Update",
        last_message_at=datetime.now(timezone.utc),
    )

    t0 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    e1, _ = email_repo.upsert_email(
        account_id=acct.id,
        thread_id=thr.id,
        gmail_message_id="gm-an-1",
        sender="Recruiter <hr@acme.io>",
        sender_email="hr@acme.io",
        recipients=["candidate@gmail.com"],
        cc=[],
        subject="Technical Interview Invitation for Backend Engineer",
        snippet="Interview scheduled",
        body_text="Your interview with Acme is scheduled for Dec 5.",
        body_html_sanitized="",
        received_at=t0 + timedelta(hours=12),
        labels=["INBOX"],
        is_read=False,
        is_important=True,
        has_attachments=False,
        attachments_meta=[],
        raw_headers={},
    )
    classify_email_record(email_repo, e1, cats, test_settings)

    # Create a discovered job and matching score
    job, _, _ = job_repo.upsert_normalized_job(
        sources["remotive"],
        NormalizedJobRecord(
            source_slug="remotive",
            external_job_id="rem-an-77",
            title="Senior Python Engineer",
            company_name="Acme",
            location="Remote",
            work_mode="remote",
            employment_type="full_time",
            experience_level="mid",
            salary_text=None,
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            description_text="Python FastAPI Kubernetes Terraform",
            description_html_sanitized="",
            original_url="https://example.com/jobs/rem-an-77",
            skills=["Python", "FastAPI", "Kubernetes"],
            published_at=t0,
        ),
    )
    db_session.flush()
    db_session.add(
        JobMatchingResult(
            user_id=user.id,
            job_listing_id=job.id,
            overall_score=84.5,
            skill_score=80.0,
            role_similarity_score=90.0,
            experience_score=85.0,
            location_score=100.0,
            qualification_score=80.0,
            matched_skills_json=["Python", "FastAPI"],
            missing_required_skills_json=["Kubernetes"],
            missing_preferred_skills_json=["Terraform"],
            factor_breakdown_json={},
            explanation_text="Strong Python/FastAPI fit.",
        )
    )

    # Create application + linked response event 12h after applied_at
    app = app_repo.create_application(
        user_id=user.id,
        job_listing_id=job.id,
        company_name="Acme",
        role_title="Senior Python Engineer",
        external_job_ref="rem-an-77",
        application_reference=None,
        location="Remote",
        job_url=job.original_url,
        source_type="discovered_job",
        status="Interview Scheduled",
        notes="",
        applied_at=t0,
    )
    app.current_round = 1
    app_repo.add_event(
        application_id=app.id,
        event_type="interview_scheduled",
        title="Technical Interview Scheduled",
        event_at=t0 + timedelta(hours=12),
        round_number=1,
        source_email_id=e1.id,
    )
    db_session.commit()

    # Schedule an interview + assessment for adherence metrics
    client.post(
        "/api/v1/schedule/interviews",
        json={
            "application_id": app.id,
            "title": "Round 1 Technical",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        },
    )

    ov_resp = client.get("/api/v1/analytics/overview")
    assert ov_resp.status_code == 200
    ov = ov_resp.json()
    assert ov["email_summary"]["total_emails"] >= 1
    assert ov["application_total"] == 1
    assert ov["application_status_counts"]["Interview Scheduled"] == 1
    assert ov["response_latency"]["measured_applications"] == 1
    assert ov["response_latency"]["avg_first_response_hours"] == 12.0
    assert any(g["skill"] == "Kubernetes" and g["missing_count"] == 1 for g in ov["top_skill_gaps"])
    remotive_row = next(s for s in ov["source_effectiveness"] if s["source_slug"] == "remotive")
    assert remotive_row["total_listings"] >= 1
    assert remotive_row["avg_match_score"] == 84.5
    assert remotive_row["linked_applications"] == 1
    assert ov["schedule_metrics"]["total_interviews"] == 1

    # CSV and JSON exports
    apps_csv = client.get("/api/v1/analytics/export", params={"dataset": "applications", "format": "csv"})
    assert apps_csv.status_code == 200
    assert "text/csv" in apps_csv.headers["content-type"]
    assert "Acme,Senior Python Engineer,Interview Scheduled" in apps_csv.text

    jobs_csv = client.get("/api/v1/analytics/export", params={"dataset": "jobs", "format": "csv"})
    assert jobs_csv.status_code == 200
    assert "Kubernetes" in jobs_csv.text

    sched_csv = client.get("/api/v1/analytics/export", params={"dataset": "schedule", "format": "csv"})
    assert sched_csv.status_code == 200
    assert "Round 1 Technical" in sched_csv.text

    summary_json = client.get("/api/v1/analytics/export", params={"dataset": "summary", "format": "json"})
    assert summary_json.status_code == 200
    assert summary_json.json()["application_total"] == 1


def test_system_readiness_and_security_headers(client, db_session, test_settings) -> None:
    seed_job_sources(db_session, test_settings)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["phase"] == 7
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"

    status_resp = client.get("/api/v1/system/status")
    assert status_resp.status_code == 200
    body = status_resp.json()
    assert body["phase"] == 7
    assert body["database_ok"] is True
    assert body["enabled_job_sources"] >= 3
    # Ensure no secret material keys exist in diagnostic output
    serialized = str(body).lower()
    assert "client_secret" not in serialized
    assert "encryption_key" not in serialized
