"""Integration tests for emails, category corrections, dashboard overview, and ML eval APIs."""

from datetime import datetime, timedelta, timezone

from app.core.security import encrypt_secret
from app.database.seed import seed_categories
from app.repositories.email_repository import EmailRepository
from app.services.email_service import classify_email_record


def _seed_sample_db_emails(db_session, test_settings) -> list[str]:
    cats = seed_categories(db_session)
    repo = EmailRepository(db_session)
    user = repo.get_or_create_user("tester@gmail.com", "Tester")
    account = repo.upsert_gmail_account(
        user_id=user.id,
        email_address="tester@gmail.com",
        encrypted_access_token=encrypt_secret("tok", test_settings),
        encrypted_refresh_token=None,
        token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
        scopes=["https://www.googleapis.com/auth/gmail.readonly"],
    )

    samples = [
        (
            "m1",
            "t1",
            "Razorpay Careers <careers@razorpay.com>",
            "careers@razorpay.com",
            "Backend Engineer Interview Scheduled",
            "Technical interview round 1 via Google Meet tomorrow.",
            False,
            True,
        ),
        (
            "m2",
            "t2",
            "HDFC Bank <alerts@hdfcbank.net>",
            "alerts@hdfcbank.net",
            "Monthly Bank Statement Available",
            "Your November statement is attached.",
            True,
            False,
        ),
    ]

    ids = []
    for gid, tid, sender, semail, subj, body, is_read, is_imp in samples:
        thread = repo.get_or_create_thread(
            account_id=account.id,
            gmail_thread_id=tid,
            subject=subj,
            last_message_at=datetime.now(timezone.utc),
        )
        email, _ = repo.upsert_email(
            account_id=account.id,
            thread_id=thread.id,
            gmail_message_id=gid,
            sender=sender,
            sender_email=semail,
            recipients=["tester@gmail.com"],
            cc=[],
            subject=subj,
            snippet=body,
            body_text=body,
            body_html_sanitized=f"<p>{body}</p>",
            received_at=datetime.now(timezone.utc),
            labels=["INBOX"] + ([] if is_read else ["UNREAD"]),
            is_read=is_read,
            is_important=is_imp,
            has_attachments=False,
            attachments_meta=[],
            raw_headers={},
        )
        classify_email_record(repo, email, cats, test_settings)
        ids.append(email.id)
    db_session.commit()
    return ids


def test_health_and_categories(client) -> None:
    assert client.get("/health").status_code == 200
    cats = client.get("/api/v1/categories")
    assert cats.status_code == 200
    assert len(cats.json()) == 12


def test_emails_filter_detail_correction_preserves_history_and_overview(
    client, db_session, test_settings
) -> None:
    email_ids = _seed_sample_db_emails(db_session, test_settings)

    list_resp = client.get("/api/v1/emails")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 2

    search_resp = client.get("/api/v1/emails", params={"search": "Razorpay"})
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1

    unread_resp = client.get("/api/v1/emails", params={"unread_only": True})
    assert unread_resp.status_code == 200
    assert unread_resp.json()["total"] == 1

    # Inspect detail and submit user correction
    target_id = email_ids[1]
    detail_before = client.get(f"/api/v1/emails/{target_id}").json()
    original_clf_id = detail_before["classification"]["id"]

    corr_resp = client.post(
        f"/api/v1/emails/{target_id}/correct",
        json={
            "corrected_category_slug": "professional",
            "corrected_labels": ["professional", "finance"],
            "reason": "Corporate expense statement",
        },
    )
    assert corr_resp.status_code == 200
    updated = corr_resp.json()
    assert updated["effective_category"]["slug"] == "professional"
    assert updated["has_correction"] is True
    # Original prediction history remains intact
    assert updated["classification"]["id"] == original_clf_id

    # Feedback export endpoint exposes correction
    fb_resp = client.get("/api/v1/emails/feedback/export")
    assert fb_resp.status_code == 200
    assert fb_resp.json()["total_corrections"] == 1

    # Dashboard overview reflects DB counts
    ov_resp = client.get("/api/v1/dashboard/overview")
    assert ov_resp.status_code == 200
    ov = ov_resp.json()
    assert ov["total_emails"] == 2
    assert ov["unread_emails"] == 1
    assert ov["corrected_emails"] == 1

