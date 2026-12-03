"""Tests for Gmail MIME parsing, XSS sanitization, incremental sync, and error handling."""

import base64
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import encrypt_secret
from app.database.seed import seed_categories
from app.integrations.gmail.client import HistoryExpiredError, HistorySyncBatch
from app.integrations.gmail.parser import parse_gmail_message
from app.models import Base
from app.repositories.email_repository import EmailRepository
from app.services.email_service import sync_gmail_account_sync


def _b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")


def test_parse_gmail_message_sanitizes_html_and_extracts_attachments() -> None:
    raw = {
        "id": "msg_001",
        "threadId": "thr_001",
        "labelIds": ["INBOX", "UNREAD", "IMPORTANT"],
        "snippet": "Technical interview invitation",
        "internalDate": "1733200000000",
        "payload": {
            "headers": [
                {"name": "From", "value": "Talent Team <careers@acme.io>"},
                {"name": "To", "value": "user@gmail.com"},
                {"name": "Cc", "value": "hiring@acme.io"},
                {"name": "Subject", "value": "Technical Interview Round 1"},
            ],
            "mimeType": "multipart/mixed",
            "parts": [
                {
                    "mimeType": "multipart/alternative",
                    "parts": [
                        {
                            "mimeType": "text/plain",
                            "body": {"data": _b64("Hi, join Google Meet tomorrow at 3 PM.")},
                        },
                        {
                            "mimeType": "text/html",
                            "body": {
                                "data": _b64(
                                    "<p>Hi, join <b>Google Meet</b></p><script>alert(1)</script>"
                                )
                            },
                        },
                    ],
                },
                {
                    "filename": "interview_guide.pdf",
                    "mimeType": "application/pdf",
                    "body": {"size": 20480, "attachmentId": "att_99"},
                },
            ],
        },
    }

    parsed = parse_gmail_message(raw)
    assert parsed.gmail_message_id == "msg_001"
    assert parsed.sender_email == "careers@acme.io"
    assert parsed.is_read is False
    assert parsed.is_important is True
    assert parsed.has_attachments is True
    assert parsed.attachments_meta[0]["filename"] == "interview_guide.pdf"
    assert "<script>" not in parsed.body_html_sanitized
    assert "<b>Google Meet</b>" in parsed.body_html_sanitized
    assert "Google Meet tomorrow at 3 PM" in parsed.body_text


def test_sync_initial_incremental_deduplication_and_history_fallback(test_settings) -> None:
    engine = create_engine(
        test_settings.DATABASE_URL, connect_args={"check_same_thread": False}, future=True
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec) -> None:
        c = conn.cursor()
        c.execute("PRAGMA foreign_keys=ON")
        c.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with TestingSession() as db:
        seed_categories(db)
        repo = EmailRepository(db)
        user = repo.get_or_create_user("syncuser@gmail.com")
        acc = repo.upsert_gmail_account(
            user_id=user.id,
            email_address="syncuser@gmail.com",
            encrypted_access_token=encrypt_secret("tok", test_settings),
            encrypted_refresh_token=encrypt_secret("ref", test_settings),
            token_expiry=datetime.now(timezone.utc),
            scopes=["https://www.googleapis.com/auth/gmail.readonly"],
        )
        account_id = acc.id

    msg1 = parse_gmail_message(
        {
            "id": "gm_1",
            "threadId": "th_1",
            "labelIds": ["INBOX", "UNREAD"],
            "snippet": "Interview Round 1 invitation",
            "payload": {
                "headers": [
                    {"name": "From", "value": "HR <careers@company.com>"},
                    {"name": "Subject", "value": "Technical Interview Round 1"},
                ],
                "mimeType": "text/plain",
                "body": {"data": _b64("Your coding interview is scheduled for Monday.")},
            },
        }
    )
    msg2 = parse_gmail_message(
        {
            "id": "gm_2",
            "threadId": "th_2",
            "labelIds": ["INBOX"],
            "snippet": "Bank debit alert",
            "payload": {
                "headers": [
                    {"name": "From", "value": "Alerts <alerts@hdfcbank.net>"},
                    {"name": "Subject", "value": "INR 500 debited from account"},
                ],
                "mimeType": "text/plain",
                "body": {"data": _b64("INR 500 debited via UPI.")},
            },
        }
    )

    mock_client = MagicMock()
    mock_client.get_profile.return_value = ("syncuser@gmail.com", "hist_100")
    mock_client.list_message_ids.return_value = ["gm_1"]
    mock_client.fetch_parsed_message.side_effect = lambda mid: msg1 if mid == "gm_1" else msg2

    with patch("app.services.email_service.SessionLocal", TestingSession), patch(
        "app.services.email_service.get_valid_credentials", return_value=MagicMock()
    ), patch("app.services.email_service.GmailClient", return_value=mock_client):
        # 1. Initial sync
        sync_gmail_account_sync(account_id, test_settings, sync_type="initial")

        # 2. Incremental history sync returning existing gm_1 + new gm_2 (tests deduplication)
        mock_client.list_history_changes.return_value = HistorySyncBatch(
            message_ids=["gm_1", "gm_2"], latest_history_id="hist_200"
        )
        sync_gmail_account_sync(account_id, test_settings, sync_type="incremental")

        # 3. Expired history fallback
        mock_client.get_profile.return_value = ("syncuser@gmail.com", "hist_250")
        mock_client.list_history_changes.side_effect = HistoryExpiredError("expired")
        mock_client.list_message_ids.return_value = ["gm_1", "gm_2"]
        sync_gmail_account_sync(account_id, test_settings, sync_type="incremental")

    with TestingSession() as db:
        repo = EmailRepository(db)
        assert repo.count_emails_for_account(account_id) == 2
        acc = repo.get_account_by_id(account_id)
        assert acc is not None
        assert acc.history_id == "hist_250"
        logs = repo.list_sync_logs(account_id=account_id)
        assert len(logs) == 3
        assert all(log.status == "completed" for log in logs)

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
