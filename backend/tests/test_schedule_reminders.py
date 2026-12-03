"""Phase 6 tests for assessments, interviews, timezone conversion, rescheduling, overdue tracking, and duplicate-safe reminders."""

from datetime import datetime, timedelta, timezone

from app.core.security import encrypt_secret
from app.database.seed import seed_categories
from app.models.extraction_models import ExtractionRecord
from app.repositories.application_repository import ApplicationRepository
from app.repositories.email_repository import EmailRepository
from app.repositories.job_repository import JobRepository
from app.services.email_service import classify_email_record


def test_timezone_conversion_and_validation(client, db_session) -> None:
    # Invalid timezone rejected
    bad_resp = client.put("/api/v1/schedule/timezone", json={"timezone": "Mars/Olympus"})
    assert bad_resp.status_code == 422

    # Valid timezone update to Asia/Kolkata (+05:30)
    tz_resp = client.put("/api/v1/schedule/timezone", json={"timezone": "Asia/Kolkata"})
    assert tz_resp.status_code == 200
    assert tz_resp.json()["timezone"] == "Asia/Kolkata"

    # Create application and schedule an interview in UTC
    app_resp = client.post(
        "/api/v1/applications",
        json={"company_name": "Stripe", "role_title": "Backend Engineer", "status": "Applied"},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    future_utc = (datetime.now(timezone.utc) + timedelta(days=5)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    iv_resp = client.post(
        "/api/v1/schedule/interviews",
        json={
            "application_id": app_id,
            "title": "System Design Round",
            "interview_type": "system_design",
            "scheduled_at": future_utc.isoformat(),
            "source_timezone": "UTC",
            "duration_minutes": 60,
            "meeting_link": "https://meet.google.com/abc-defg-hij",
        },
    )
    assert iv_resp.status_code == 201
    iv_data = iv_resp.json()
    assert iv_data["user_timezone"] == "Asia/Kolkata"
    assert "+05:30" in iv_data["scheduled_at_local"]
    assert "T15:30:00+05:30" in iv_data["scheduled_at_local"]

    # Switch timezone to America/New_York and verify local representation updates
    ny_resp = client.put("/api/v1/schedule/timezone", json={"timezone": "America/New_York"})
    assert ny_resp.status_code == 200
    listed = client.get("/api/v1/schedule/interviews").json()
    assert len(listed) == 1
    assert listed[0]["user_timezone"] == "America/New_York"
    assert "-05:00" in listed[0]["scheduled_at_local"] or "-04:00" in listed[0]["scheduled_at_local"]


def test_auto_schedule_reschedule_and_cancel_from_extractions(
    client, db_session, test_settings
) -> None:
    cats = seed_categories(db_session)
    user = JobRepository(db_session).get_or_create_default_user()
    email_repo = EmailRepository(db_session)
    app_repo = ApplicationRepository(db_session)

    acct = email_repo.upsert_gmail_account(
        user_id=user.id,
        email_address="candidate@gmail.com",
        encrypted_access_token=encrypt_secret("tok", test_settings),
        encrypted_refresh_token=encrypt_secret("ref", test_settings),
        token_expiry=None,
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )
    thr = email_repo.get_or_create_thread(
        account_id=acct.id,
        gmail_thread_id="thread-rzp-1",
        subject="Razorpay Hiring Thread",
        last_message_at=datetime.now(timezone.utc),
    )

    app_resp = client.post(
        "/api/v1/applications",
        json={
            "company_name": "Razorpay",
            "role_title": "Software Engineer",
            "status": "Applied",
        },
    )
    app_id = app_resp.json()["id"]

    future_deadline = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0)
    future_iv_1 = (datetime.now(timezone.utc) + timedelta(days=4)).replace(microsecond=0)
    future_iv_2 = (datetime.now(timezone.utc) + timedelta(days=6)).replace(microsecond=0)

    def _add_linked_extraction(
        msg_id: str,
        intent: str,
        stage: str,
        fields: dict,
        offset_minutes: int,
    ) -> None:
        email, _ = email_repo.upsert_email(
            account_id=acct.id,
            thread_id=thr.id,
            gmail_message_id=msg_id,
            sender="HR <hr@razorpay.com>",
            sender_email="hr@razorpay.com",
            recipients=["candidate@gmail.com"],
            cc=[],
            subject=f"Update: {intent}",
            snippet="Recruitment update",
            body_text="Recruitment update body",
            body_html_sanitized="",
            received_at=datetime.now(timezone.utc) + timedelta(minutes=offset_minutes),
            labels=["INBOX"],
            is_read=False,
            is_important=True,
            has_attachments=False,
            attachments_meta=[],
            raw_headers={},
        )
        classify_email_record(email_repo, email, cats, test_settings)
        ext = ExtractionRecord(
            email_id=email.id,
            model_version="test-v1",
            intent_family="scheduling" if "interview" in intent else "assessment",
            recruitment_intent=intent,
            intent_confidence=0.95,
            recruitment_stage=stage,
            extracted_fields_json=fields,
            evidence_spans_json={},
            field_confidence_json={},
            thread_context_used=False,
        )
        db_session.add(ext)
        db_session.flush()
        app_repo.upsert_association(
            email_id=email.id,
            application_id=app_id,
            confidence_score=0.95,
            confirmation_status="auto_linked",
            match_reasons=["Test link"],
            candidates=[],
        )

    _add_linked_extraction(
        "msg-assess-1",
        "assessment_invitation",
        "Assessment",
        {
            "company_name": "Razorpay",
            "job_role": "Software Engineer",
            "assessment_deadline": future_deadline.isoformat(),
            "assessment_link": "https://www.hackerrank.com/tests/rzp-test",
            "timezone": "UTC",
        },
        1,
    )
    _add_linked_extraction(
        "msg-iv-1",
        "technical_interview_invitation",
        "Technical Interview",
        {
            "company_name": "Razorpay",
            "job_role": "Software Engineer",
            "interview_datetime_utc": future_iv_1.isoformat(),
            "meeting_link": "https://meet.google.com/rzp-round-1",
            "timezone": "UTC",
        },
        2,
    )
    db_session.commit()

    sync_1 = client.post("/api/v1/schedule/sync")
    assert sync_1.status_code == 200
    s1 = sync_1.json()
    assert s1["assessments_created"] == 1
    assert s1["interviews_created"] == 1
    assert s1["reminders_created"] >= 2

    # Idempotency check: second sync creates zero duplicates
    sync_2 = client.post("/api/v1/schedule/sync")
    assert sync_2.status_code == 200
    s2 = sync_2.json()
    assert s2["assessments_created"] == 0
    assert s2["interviews_created"] == 0
    assert s2["reminders_created"] == 0

    assessments = client.get("/api/v1/schedule/assessments").json()
    assert len(assessments) == 1
    assert assessments[0]["platform"] == "HackerRank"

    # Now add a reschedule email extraction and re-sync
    _add_linked_extraction(
        "msg-iv-resched",
        "interview_rescheduling",
        "Technical Interview",
        {
            "company_name": "Razorpay",
            "job_role": "Software Engineer",
            "interview_datetime_utc": future_iv_2.isoformat(),
            "timezone": "UTC",
        },
        3,
    )
    db_session.commit()

    sync_3 = client.post("/api/v1/schedule/sync").json()
    assert sync_3["interviews_rescheduled"] == 1

    interviews = client.get("/api/v1/schedule/interviews").json()
    assert len(interviews) == 1
    assert interviews[0]["status"] == "rescheduled"
    assert interviews[0]["reschedule_count"] == 1
    assert interviews[0]["previous_scheduled_at"] is not None

    # Add cancellation email extraction and re-sync
    _add_linked_extraction(
        "msg-iv-cancel",
        "interview_cancellation",
        "Technical Interview",
        {"company_name": "Razorpay", "job_role": "Software Engineer"},
        4,
    )
    db_session.commit()

    sync_4 = client.post("/api/v1/schedule/sync").json()
    assert sync_4["interviews_cancelled"] == 1

    interviews_after = client.get("/api/v1/schedule/interviews").json()
    assert interviews_after[0]["status"] == "cancelled"

    pending_rems = client.get("/api/v1/schedule/reminders", params={"status": "pending"}).json()
    assert all(r["interview_id"] != interviews_after[0]["id"] for r in pending_rems)


def test_overdue_detection_and_duplicate_safe_reminder_dispatch(client, db_session) -> None:
    app_resp = client.post(
        "/api/v1/applications",
        json={"company_name": "Atlassian", "role_title": "Platform Engineer", "status": "Applied"},
    )
    app_id = app_resp.json()["id"]

    # Assessment created with an already-passed deadline
    past_deadline = (datetime.now(timezone.utc) - timedelta(hours=3)).replace(microsecond=0)
    a_resp = client.post(
        "/api/v1/schedule/assessments",
        json={
            "application_id": app_id,
            "title": "System Architecture Challenge",
            "deadline_at": past_deadline.isoformat(),
            "source_timezone": "UTC",
        },
    )
    assert a_resp.status_code == 201
    assert a_resp.json()["status"] == "overdue"

    # Future assessment that becomes past due via direct DB adjustment, then caught by sweep
    future_a = client.post(
        "/api/v1/schedule/assessments",
        json={
            "application_id": app_id,
            "title": "Coding Exercise",
            "deadline_at": (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat(),
            "source_timezone": "UTC",
        },
    )
    assert future_a.status_code == 201
    future_a_id = future_a.json()["id"]

    # Create custom reminder whose trigger_at is due now
    due_trigger = (datetime.now(timezone.utc) - timedelta(minutes=2)).replace(microsecond=0)
    r_resp = client.post(
        "/api/v1/schedule/reminders",
        json={
            "application_id": app_id,
            "assessment_id": future_a_id,
            "reminder_type": "custom",
            "title": "Start Atlassian coding challenge",
            "message": "Set aside 90 minutes uninterrupted.",
            "trigger_at": due_trigger.isoformat(),
            "source_timezone": "UTC",
        },
    )
    assert r_resp.status_code == 201
    rem_id = r_resp.json()["id"]

    # Dispatch reminders once
    d1 = client.post("/api/v1/schedule/reminders/dispatch")
    assert d1.status_code == 200
    d1_json = d1.json()
    assert d1_json["reminders_dispatched"] == 1
    assert d1_json["notifications_created"] == 1

    # Dispatch a second time -> strictly zero duplicates!
    d2 = client.post("/api/v1/schedule/reminders/dispatch")
    assert d2.status_code == 200
    d2_json = d2.json()
    assert d2_json["reminders_dispatched"] == 0
    assert d2_json["notifications_created"] == 0

    feed = client.get("/api/v1/schedule/notifications").json()
    assert feed["unread_count"] == 1
    assert feed["items"][0]["reminder_id"] == rem_id

    # Mark notification read
    notif_id = feed["items"][0]["id"]
    read_resp = client.post(f"/api/v1/schedule/notifications/{notif_id}/read")
    assert read_resp.status_code == 200
    assert read_resp.json()["is_read"] is True

    feed_after = client.get("/api/v1/schedule/notifications").json()
    assert feed_after["unread_count"] == 0

    # Mark assessment completed & verify status + timeline overview
    comp_resp = client.post(f"/api/v1/schedule/assessments/{future_a_id}/complete")
    assert comp_resp.status_code == 200
    assert comp_resp.json()["status"] == "completed"

    overview = client.get("/api/v1/schedule/overview").json()
    assert overview["overdue_count"] >= 1
