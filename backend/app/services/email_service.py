"""Business orchestration for Gmail sync, email classification, corrections, and dashboard."""

import logging
import math
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.database.seed import seed_categories
from app.database.session import SessionLocal
from app.integrations.gmail.client import GmailClient, GmailSyncError, HistoryExpiredError
from app.integrations.gmail.oauth import GmailAuthError, get_valid_credentials
from app.ml.email_classifier.predictor import get_email_predictor
from app.models.base import utc_now
from app.models.email_models import (
    ConnectedEmailAccount,
    Email,
    EmailCategory,
    EmailClassificationResult,
    UserClassificationCorrection,
)
from app.repositories.email_repository import EmailRepository
from app.schemas.email_schemas import (
    AttachmentMetaOut,
    CategoryDistributionItem,
    CategoryOut,
    ClassificationResultOut,
    CorrectionOut,
    DashboardOverviewOut,
    EmailDetailOut,
    EmailSummaryOut,
    GmailAccountStatusOut,
    PaginatedEmailsOut,
    PredictedLabelOut,
    SyncLogOut,
)

logger = logging.getLogger(__name__)


def _to_category_out(cat: EmailCategory) -> CategoryOut:
    return CategoryOut.model_validate(cat)


def _build_classification_out(
    res: EmailClassificationResult,
    categories_by_slug: Dict[str, EmailCategory],
) -> ClassificationResultOut:
    labels: List[PredictedLabelOut] = []
    for item in res.predicted_labels_json or []:
        slug = str(item.get("slug") or "")
        cat = categories_by_slug.get(slug)
        labels.append(
            PredictedLabelOut(
                category=cat.name if cat else slug.title(),
                slug=slug,
                score=float(item.get("score") or 0.0),
            )
        )
    return ClassificationResultOut(
        id=res.id,
        model_version=res.model_version,
        primary_category=_to_category_out(res.primary_category),
        predicted_labels=labels,
        confidence_score=res.confidence_score,
        is_uncertain=res.is_uncertain,
        explanation=res.explanation_json or {},
        created_at=res.created_at,
    )


def serialize_email_summary(
    email: Email,
    categories_by_slug: Dict[str, EmailCategory],
) -> EmailSummaryOut:
    active_clf = next((c for c in email.classification_results if c.is_active), None)
    latest_corr = email.corrections[0] if email.corrections else None

    if latest_corr is not None:
        effective_cat = latest_corr.corrected_category
    elif active_clf is not None:
        effective_cat = active_clf.primary_category
    else:
        effective_cat = categories_by_slug["others"]

    corr_out = (
        CorrectionOut(
            id=latest_corr.id,
            corrected_category=_to_category_out(latest_corr.corrected_category),
            corrected_labels=latest_corr.corrected_labels_json or [],
            reason=latest_corr.reason,
            created_at=latest_corr.created_at,
        )
        if latest_corr
        else None
    )

    return EmailSummaryOut(
        id=email.id,
        gmail_message_id=email.gmail_message_id,
        thread_id=email.thread_id,
        sender=email.sender,
        sender_email=email.sender_email,
        subject=email.subject,
        snippet=email.snippet,
        received_at=email.received_at,
        is_read=email.is_read,
        is_important=email.is_important,
        has_attachments=email.has_attachments,
        labels=email.labels_json or [],
        effective_category=_to_category_out(effective_cat),
        classification=(
            _build_classification_out(active_clf, categories_by_slug) if active_clf else None
        ),
        has_correction=latest_corr is not None,
        latest_correction=corr_out,
    )


def serialize_email_detail(
    email: Email,
    categories_by_slug: Dict[str, EmailCategory],
) -> EmailDetailOut:
    summary = serialize_email_summary(email, categories_by_slug)
    attachments = [
        AttachmentMetaOut(
            filename=str(a.get("filename") or "attachment"),
            mime_type=str(a.get("mime_type") or "application/octet-stream"),
            size=int(a.get("size") or 0),
            attachment_id=a.get("attachment_id"),
        )
        for a in (email.attachments_meta_json or [])
    ]
    return EmailDetailOut(
        **summary.model_dump(),
        recipients=email.recipients_json or [],
        cc=email.cc_json or [],
        body_text=email.body_text,
        body_html_sanitized=email.body_html_sanitized,
        attachments_meta=attachments,
    )


def classify_email_record(
    repo: EmailRepository,
    email: Email,
    categories_by_slug: Dict[str, EmailCategory],
    settings: Settings,
) -> EmailClassificationResult:
    """Run ML/NLP inference on a persisted email and store immutable result."""
    predictor = get_email_predictor(settings)
    prediction = predictor.predict(
        {
            "sender": email.sender,
            "sender_email": email.sender_email or "",
            "subject": email.subject,
            "body_text": email.body_text,
            "has_attachments": email.has_attachments,
            "raw_headers": email.raw_headers_json or {},
        }
    )
    primary_cat = categories_by_slug.get(prediction.primary_slug) or categories_by_slug["others"]
    res = repo.save_classification_result(
        email_id=email.id,
        model_version=prediction.model_version,
        primary_category_id=primary_cat.id,
        predicted_labels=prediction.predicted_labels,
        confidence_score=prediction.confidence_score,
        is_uncertain=prediction.is_uncertain,
        explanation=prediction.explanation,
    )
    if prediction.primary_slug == "recruitment" or any(
        lbl.get("slug") == "recruitment" for lbl in prediction.predicted_labels
    ):
        try:
            from app.services.extraction_service import process_recruitment_email

            process_recruitment_email(repo.db, email)
        except Exception as exc:
            logger.warning("Recruitment extraction skipped for %s: %s", email.id, type(exc).__name__)
    return res


def sync_gmail_account_sync(
    account_id: str,
    settings: Settings,
    sync_type: str = "manual",
    sync_log_id: Optional[str] = None,
) -> Optional[str]:
    """Synchronize emails from Gmail (initial or incremental history) and classify new messages."""
    db = SessionLocal()
    try:
        repo = EmailRepository(db)
        categories_by_slug = seed_categories(db)
        account = repo.get_account_by_id(account_id)
        if account is None or account.status == "disconnected":
            return None

        sync_log = (
            db.get(
                __import__("app.models.email_models", fromlist=["SynchronizationLog"]).SynchronizationLog,
                sync_log_id,
            )
            if sync_log_id
            else repo.create_sync_log(account_id=account.id, sync_type=sync_type)
        )
        if sync_log is None:
            sync_log = repo.create_sync_log(account_id=account.id, sync_type=sync_type)

        fetched_count = 0
        new_count = 0
        classified_count = 0
        message_errors: List[str] = []

        try:
            creds = get_valid_credentials(account, settings, repo)
            client = GmailClient(creds)
            _, latest_history_id = client.get_profile()

            message_ids: List[str] = []
            used_incremental = False

            if account.history_id and sync_type != "initial":
                try:
                    batch = client.list_history_changes(account.history_id)
                    message_ids = batch.message_ids
                    latest_history_id = batch.latest_history_id or latest_history_id
                    used_incremental = True
                except HistoryExpiredError:
                    logger.info(
                        "History ID expired for account %s; falling back to recent listing.",
                        account.id,
                    )

            if not used_incremental:
                message_ids = client.list_message_ids(
                    max_results=settings.GMAIL_INITIAL_SYNC_MAX_RESULTS
                )

            for msg_id in message_ids:
                try:
                    parsed = client.fetch_parsed_message(msg_id)
                    if parsed is None:
                        continue
                    fetched_count += 1

                    thread = repo.get_or_create_thread(
                        account_id=account.id,
                        gmail_thread_id=parsed.gmail_thread_id,
                        subject=parsed.subject,
                        last_message_at=parsed.received_at,
                    )
                    email_row, is_new = repo.upsert_email(
                        account_id=account.id,
                        thread_id=thread.id,
                        gmail_message_id=parsed.gmail_message_id,
                        sender=parsed.sender,
                        sender_email=parsed.sender_email,
                        recipients=parsed.recipients,
                        cc=parsed.cc,
                        subject=parsed.subject,
                        snippet=parsed.snippet,
                        body_text=parsed.body_text,
                        body_html_sanitized=parsed.body_html_sanitized,
                        received_at=parsed.received_at,
                        labels=parsed.labels,
                        is_read=parsed.is_read,
                        is_important=parsed.is_important,
                        has_attachments=parsed.has_attachments,
                        attachments_meta=parsed.attachments_meta,
                        raw_headers=parsed.raw_headers,
                    )
                    if is_new:
                        new_count += 1
                    has_active_clf = bool(
                        [c for c in email_row.classification_results if c.is_active]
                    )
                    if is_new or not has_active_clf:
                        classify_email_record(repo, email_row, categories_by_slug, settings)
                        classified_count += 1
                    db.commit()
                except Exception as exc:
                    db.rollback()
                    err_label = f"msg:{msg_id}:{type(exc).__name__}"
                    message_errors.append(err_label)
                    logger.warning("Skipping message %s due to error: %s", msg_id, type(exc).__name__)

            if latest_history_id:
                account.history_id = latest_history_id
            account.last_synced_at = utc_now()
            account.status = "connected"
            account.last_error = (
                f"{len(message_errors)} message(s) skipped due to parse/fetch errors"
                if message_errors
                else None
            )
            db.commit()

            final_status = "partial" if message_errors else "completed"
            repo.finish_sync_log(
                sync_log,
                status=final_status,
                messages_fetched=fetched_count,
                messages_new=new_count,
                messages_classified=classified_count,
                error_summary="; ".join(message_errors[:5]) if message_errors else None,
            )
            return sync_log.id

        except (GmailAuthError, GmailSyncError, Exception) as exc:
            db.rollback()
            err_msg = str(exc) or type(exc).__name__
            logger.error("Gmail synchronization failed for account %s: %s", account.id, err_msg)
            repo.mark_account_status(
                account,
                "reauth_required" if isinstance(exc, GmailAuthError) else "error",
                err_msg[:500],
            )
            repo.finish_sync_log(
                sync_log,
                status="failed",
                messages_fetched=fetched_count,
                messages_new=new_count,
                messages_classified=classified_count,
                error_summary=err_msg[:500],
            )
            return sync_log.id
    finally:
        db.close()


def get_gmail_status(db: Session, settings: Settings) -> GmailAccountStatusOut:
    repo = EmailRepository(db)
    account = repo.get_active_gmail_account() or repo.get_latest_gmail_account()
    if account is None:
        return GmailAccountStatusOut(
            connected=False,
            oauth_configured=settings.gmail_oauth_configured,
            status="disconnected",
        )
    total_emails = repo.count_emails_for_account(account.id)
    return GmailAccountStatusOut(
        connected=account.status in ("connected", "error", "reauth_required"),
        oauth_configured=settings.gmail_oauth_configured,
        account_id=account.id,
        email_address=account.email_address,
        status=account.status,
        last_synced_at=account.last_synced_at,
        last_error=account.last_error,
        scopes=account.scopes_json or [],
        total_emails=total_emails,
    )


def list_paginated_emails(
    db: Session,
    *,
    category: Optional[str] = None,
    search: Optional[str] = None,
    unread_only: bool = False,
    important_only: bool = False,
    uncertain_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedEmailsOut:
    categories_by_slug = seed_categories(db)
    repo = EmailRepository(db)
    rows, total = repo.list_emails(
        category_slug=category,
        search=search,
        unread_only=unread_only,
        important_only=important_only,
        uncertain_only=uncertain_only,
        page=page,
        page_size=page_size,
    )
    items = [serialize_email_summary(email, categories_by_slug) for email in rows]
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedEmailsOut(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def apply_email_correction(
    db: Session,
    *,
    email_id: str,
    corrected_category_slug: str,
    corrected_labels: List[str],
    reason: Optional[str],
) -> EmailDetailOut:
    categories_by_slug = seed_categories(db)
    repo = EmailRepository(db)
    email = repo.get_email_by_id(email_id)
    if email is None:
        raise ValueError("Email not found.")

    target_cat = categories_by_slug.get(corrected_category_slug.lower())
    if target_cat is None:
        raise ValueError(f"Unknown category slug: {corrected_category_slug}")

    account = repo.get_account_by_id(email.account_id)
    if account is None:
        raise ValueError("Associated account not found.")

    active_clf = next((c for c in email.classification_results if c.is_active), None)
    labels_to_save = corrected_labels or [target_cat.slug]

    correction = repo.save_user_correction(
        email_id=email.id,
        classification_result_id=active_clf.id if active_clf else None,
        user_id=account.user_id,
        corrected_category_id=target_cat.id,
        corrected_labels=labels_to_save,
        reason=reason,
    )
    repo.add_audit_record(
        user_id=account.user_id,
        entity_type="email",
        entity_id=email.id,
        action="classification_corrected",
        metadata={
            "correction_id": correction.id,
            "original_category": active_clf.primary_category.slug if active_clf else None,
            "corrected_category": target_cat.slug,
        },
    )
    refreshed = repo.get_email_by_id(email.id)
    assert refreshed is not None
    if target_cat.slug == "recruitment" or "recruitment" in labels_to_save:
        try:
            from app.services.extraction_service import process_recruitment_email

            process_recruitment_email(db, refreshed)
        except Exception as exc:
            logger.warning("Recruitment extraction skipped after correction for %s: %s", email.id, type(exc).__name__)
    return serialize_email_detail(refreshed, categories_by_slug)


def get_dashboard_overview(db: Session, settings: Settings) -> DashboardOverviewOut:
    categories_by_slug = seed_categories(db)
    repo = EmailRepository(db)

    all_emails = list(
        db.execute(
            select(Email)
            .options(
                joinedload(Email.classification_results).joinedload(
                    EmailClassificationResult.primary_category
                ),
                joinedload(Email.corrections).joinedload(
                    UserClassificationCorrection.corrected_category
                ),
            )
            .order_by(desc(Email.received_at))
        )
        .unique()
        .scalars()
        .all()
    )

    total_emails = len(all_emails)
    unread_emails = sum(1 for e in all_emails if not e.is_read)
    important_emails = sum(1 for e in all_emails if e.is_important)

    counts: Dict[str, int] = {slug: 0 for slug in categories_by_slug}
    uncertain_emails = 0
    corrected_emails = 0

    for email in all_emails:
        if email.corrections:
            corrected_emails += 1
        active_clf = next((c for c in email.classification_results if c.is_active), None)
        if active_clf and active_clf.is_uncertain and not email.corrections:
            uncertain_emails += 1
        eff_slug = repo.get_effective_category_slug(email) or "others"
        counts[eff_slug] = counts.get(eff_slug, 0) + 1

    distribution: List[CategoryDistributionItem] = []
    for cat in categories_by_slug.values():
        cnt = counts.get(cat.slug, 0)
        pct = round((cnt / total_emails) * 100.0, 1) if total_emails else 0.0
        distribution.append(
            CategoryDistributionItem(
                slug=cat.slug,
                name=cat.name,
                color=cat.color,
                count=cnt,
                percentage=pct,
            )
        )
    distribution.sort(key=lambda item: (-item.count, item.name))

    recent_emails = [serialize_email_summary(e, categories_by_slug) for e in all_emails[:8]]
    account_status = get_gmail_status(db, settings)
    logs = repo.list_sync_logs(limit=1)
    latest_sync = SyncLogOut.model_validate(logs[0]) if logs else None

    return DashboardOverviewOut(
        total_emails=total_emails,
        unread_emails=unread_emails,
        important_emails=important_emails,
        uncertain_emails=uncertain_emails,
        corrected_emails=corrected_emails,
        connected_account=account_status,
        category_distribution=distribution,
        recent_emails=recent_emails,
        latest_sync=latest_sync,
    )

