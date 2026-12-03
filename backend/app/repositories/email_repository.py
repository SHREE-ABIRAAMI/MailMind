"""Repository layer for users, Gmail accounts, emails, classifications, and sync logs."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.base import utc_now
from app.models.email_models import (
    AuditRecord,
    ConnectedEmailAccount,
    Email,
    EmailCategory,
    EmailClassificationResult,
    EmailThread,
    SynchronizationLog,
    User,
    UserClassificationCorrection,
)


class EmailRepository:
    """Encapsulates all relational database queries for Phase 1."""

    def __init__(self, db: Session):
        self.db = db

    def get_or_create_user(self, email: str, full_name: Optional[str] = None) -> User:
        user = self.db.execute(
            select(User).where(User.email == email.lower())
        ).scalar_one_or_none()
        if user is None:
            user = User(email=email.lower(), full_name=full_name)
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        elif full_name and not user.full_name:
            user.full_name = full_name
            self.db.commit()
            self.db.refresh(user)
        return user

    def get_active_gmail_account(self) -> Optional[ConnectedEmailAccount]:
        return self.db.execute(
            select(ConnectedEmailAccount)
            .where(ConnectedEmailAccount.status != "disconnected")
            .order_by(desc(ConnectedEmailAccount.updated_at))
        ).scalar_one_or_none()

    def get_latest_gmail_account(self) -> Optional[ConnectedEmailAccount]:
        return self.db.execute(
            select(ConnectedEmailAccount)
            .order_by(desc(ConnectedEmailAccount.updated_at))
        ).scalar_one_or_none()

    def get_account_by_id(self, account_id: str) -> Optional[ConnectedEmailAccount]:
        return self.db.execute(
            select(ConnectedEmailAccount).where(ConnectedEmailAccount.id == account_id)
        ).scalar_one_or_none()

    def upsert_gmail_account(
        self,
        *,
        user_id: str,
        email_address: str,
        encrypted_access_token: str,
        encrypted_refresh_token: Optional[str],
        token_expiry: Optional[datetime],
        scopes: List[str],
    ) -> ConnectedEmailAccount:
        account = self.db.execute(
            select(ConnectedEmailAccount).where(
                ConnectedEmailAccount.user_id == user_id,
                ConnectedEmailAccount.email_address == email_address.lower(),
            )
        ).scalar_one_or_none()

        if account is None:
            account = ConnectedEmailAccount(
                user_id=user_id,
                provider="gmail",
                email_address=email_address.lower(),
                encrypted_access_token=encrypted_access_token,
                encrypted_refresh_token=encrypted_refresh_token,
                token_expiry=token_expiry,
                scopes_json=scopes,
                status="connected",
                last_error=None,
            )
            self.db.add(account)
        else:
            account.encrypted_access_token = encrypted_access_token
            if encrypted_refresh_token:
                account.encrypted_refresh_token = encrypted_refresh_token
            account.token_expiry = token_expiry
            account.scopes_json = scopes
            account.status = "connected"
            account.last_error = None

        self.db.commit()
        self.db.refresh(account)
        return account

    def update_account_tokens(
        self,
        account: ConnectedEmailAccount,
        *,
        encrypted_access_token: str,
        token_expiry: Optional[datetime],
    ) -> ConnectedEmailAccount:
        account.encrypted_access_token = encrypted_access_token
        account.token_expiry = token_expiry
        account.status = "connected"
        account.last_error = None
        self.db.commit()
        self.db.refresh(account)
        return account

    def mark_account_status(
        self,
        account: ConnectedEmailAccount,
        status: str,
        last_error: Optional[str] = None,
    ) -> ConnectedEmailAccount:
        account.status = status
        account.last_error = last_error
        self.db.commit()
        self.db.refresh(account)
        return account

    def disconnect_account(self, account: ConnectedEmailAccount) -> ConnectedEmailAccount:
        account.encrypted_access_token = ""
        account.encrypted_refresh_token = None
        account.token_expiry = None
        account.status = "disconnected"
        account.last_error = None
        self.db.commit()
        self.db.refresh(account)
        return account

    def get_all_categories(self) -> List[EmailCategory]:
        return list(
            self.db.execute(select(EmailCategory).order_by(EmailCategory.id.asc())).scalars().all()
        )

    def get_category_by_slug(self, slug: str) -> Optional[EmailCategory]:
        return self.db.execute(
            select(EmailCategory).where(EmailCategory.slug == slug.lower())
        ).scalar_one_or_none()

    def get_or_create_thread(
        self,
        *,
        account_id: str,
        gmail_thread_id: str,
        subject: Optional[str],
        last_message_at: Optional[datetime],
    ) -> EmailThread:
        thread = self.db.execute(
            select(EmailThread).where(
                EmailThread.account_id == account_id,
                EmailThread.gmail_thread_id == gmail_thread_id,
            )
        ).scalar_one_or_none()
        if thread is None:
            thread = EmailThread(
                account_id=account_id,
                gmail_thread_id=gmail_thread_id,
                subject=subject[:1000] if subject else None,
                last_message_at=last_message_at,
                message_count=1,
            )
            self.db.add(thread)
            self.db.flush()
        else:
            if last_message_at:
                incoming_utc = (
                    last_message_at.replace(tzinfo=timezone.utc)
                    if last_message_at.tzinfo is None
                    else last_message_at.astimezone(timezone.utc)
                )
                existing_utc = (
                    thread.last_message_at.replace(tzinfo=timezone.utc)
                    if thread.last_message_at and thread.last_message_at.tzinfo is None
                    else thread.last_message_at.astimezone(timezone.utc)
                    if thread.last_message_at
                    else None
                )
                if existing_utc is None or incoming_utc > existing_utc:
                    thread.last_message_at = incoming_utc
            if subject and not thread.subject:
                thread.subject = subject[:1000]
            thread.message_count += 1
        return thread

    def get_email_by_gmail_id(
        self, account_id: str, gmail_message_id: str
    ) -> Optional[Email]:
        return self.db.execute(
            select(Email).where(
                Email.account_id == account_id,
                Email.gmail_message_id == gmail_message_id,
            )
        ).scalar_one_or_none()

    def get_email_by_id(self, email_id: str) -> Optional[Email]:
        return self.db.execute(
            select(Email)
            .options(
                joinedload(Email.classification_results).joinedload(
                    EmailClassificationResult.primary_category
                ),
                joinedload(Email.corrections).joinedload(
                    UserClassificationCorrection.corrected_category
                ),
            )
            .where(Email.id == email_id)
        ).unique().scalar_one_or_none()

    def upsert_email(
        self,
        *,
        account_id: str,
        thread_id: Optional[str],
        gmail_message_id: str,
        sender: str,
        sender_email: Optional[str],
        recipients: List[str],
        cc: List[str],
        subject: str,
        snippet: str,
        body_text: str,
        body_html_sanitized: str,
        received_at: datetime,
        labels: List[str],
        is_read: bool,
        is_important: bool,
        has_attachments: bool,
        attachments_meta: List[Dict[str, Any]],
        raw_headers: Dict[str, str],
    ) -> Tuple[Email, bool]:
        existing = self.get_email_by_gmail_id(account_id, gmail_message_id)
        if existing is not None:
            existing.labels_json = labels
            existing.is_read = is_read
            existing.is_important = is_important
            self.db.flush()
            return existing, False

        email = Email(
            account_id=account_id,
            thread_id=thread_id,
            gmail_message_id=gmail_message_id,
            sender=sender[:512],
            sender_email=sender_email[:255] if sender_email else None,
            recipients_json=recipients,
            cc_json=cc,
            subject=subject[:1000],
            snippet=snippet,
            body_text=body_text,
            body_html_sanitized=body_html_sanitized,
            received_at=received_at,
            labels_json=labels,
            is_read=is_read,
            is_important=is_important,
            has_attachments=has_attachments,
            attachments_meta_json=attachments_meta,
            raw_headers_json=raw_headers,
        )
        self.db.add(email)
        self.db.flush()
        return email, True

    def save_classification_result(
        self,
        *,
        email_id: str,
        model_version: str,
        primary_category_id: int,
        predicted_labels: List[Dict[str, Any]],
        confidence_score: float,
        is_uncertain: bool,
        explanation: Dict[str, Any],
    ) -> EmailClassificationResult:
        prior_active = self.db.execute(
            select(EmailClassificationResult).where(
                EmailClassificationResult.email_id == email_id,
                EmailClassificationResult.is_active.is_(True),
            )
        ).scalars().all()
        for row in prior_active:
            row.is_active = False

        result = EmailClassificationResult(
            email_id=email_id,
            model_version=model_version,
            primary_category_id=primary_category_id,
            predicted_labels_json=predicted_labels,
            confidence_score=confidence_score,
            is_uncertain=is_uncertain,
            explanation_json=explanation,
            is_active=True,
        )
        self.db.add(result)
        self.db.flush()
        return result

    def save_user_correction(
        self,
        *,
        email_id: str,
        classification_result_id: Optional[str],
        user_id: str,
        corrected_category_id: int,
        corrected_labels: List[str],
        reason: Optional[str],
    ) -> UserClassificationCorrection:
        correction = UserClassificationCorrection(
            email_id=email_id,
            classification_result_id=classification_result_id,
            user_id=user_id,
            corrected_category_id=corrected_category_id,
            corrected_labels_json=corrected_labels,
            reason=reason,
        )
        self.db.add(correction)
        self.db.commit()
        self.db.refresh(correction)
        return correction

    def list_emails(
        self,
        *,
        account_id: Optional[str] = None,
        category_slug: Optional[str] = None,
        search: Optional[str] = None,
        unread_only: bool = False,
        important_only: bool = False,
        uncertain_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Email], int]:
        stmt = select(Email).options(
            joinedload(Email.classification_results).joinedload(
                EmailClassificationResult.primary_category
            ),
            joinedload(Email.corrections).joinedload(
                UserClassificationCorrection.corrected_category
            ),
        )

        if account_id:
            stmt = stmt.where(Email.account_id == account_id)
        if unread_only:
            stmt = stmt.where(Email.is_read.is_(False))
        if important_only:
            stmt = stmt.where(Email.is_important.is_(True))
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Email.subject.ilike(term),
                    Email.sender.ilike(term),
                    Email.sender_email.ilike(term),
                    Email.snippet.ilike(term),
                    Email.body_text.ilike(term),
                )
            )

        stmt = stmt.order_by(desc(Email.received_at))
        rows = list(self.db.execute(stmt).unique().scalars().all())

        # Filter on effective category (user correction overrides active ML prediction)
        if category_slug:
            target = category_slug.lower()
            filtered: List[Email] = []
            for email in rows:
                eff = self.get_effective_category_slug(email)
                if eff == target:
                    filtered.append(email)
            rows = filtered

        if uncertain_only:
            filtered_uncertain: List[Email] = []
            for email in rows:
                active = next((c for c in email.classification_results if c.is_active), None)
                if active and active.is_uncertain and not email.corrections:
                    filtered_uncertain.append(email)
            rows = filtered_uncertain

        total = len(rows)
        offset = max(page - 1, 0) * page_size
        return rows[offset : offset + page_size], total

    @staticmethod
    def get_effective_category_slug(email: Email) -> Optional[str]:
        if email.corrections:
            return email.corrections[0].corrected_category.slug
        active = next((c for c in email.classification_results if c.is_active), None)
        if active and active.primary_category:
            return active.primary_category.slug
        return None

    def count_emails_for_account(self, account_id: str) -> int:
        return int(
            self.db.execute(
                select(func.count(Email.id)).where(Email.account_id == account_id)
            ).scalar_one()
        )

    def create_sync_log(self, *, account_id: str, sync_type: str) -> SynchronizationLog:
        log = SynchronizationLog(
            account_id=account_id,
            sync_type=sync_type,
            status="running",
            started_at=utc_now(),
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def finish_sync_log(
        self,
        log: SynchronizationLog,
        *,
        status: str,
        messages_fetched: int,
        messages_new: int,
        messages_classified: int,
        error_summary: Optional[str] = None,
    ) -> SynchronizationLog:
        log.status = status
        log.messages_fetched = messages_fetched
        log.messages_new = messages_new
        log.messages_classified = messages_classified
        log.error_summary = error_summary
        log.completed_at = utc_now()
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_sync_logs(self, account_id: Optional[str] = None, limit: int = 20) -> List[SynchronizationLog]:
        stmt = select(SynchronizationLog).order_by(desc(SynchronizationLog.started_at)).limit(limit)
        if account_id:
            stmt = stmt.where(SynchronizationLog.account_id == account_id)
        return list(self.db.execute(stmt).scalars().all())

    def add_audit_record(
        self,
        *,
        user_id: Optional[str],
        entity_type: str,
        entity_id: str,
        action: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditRecord:
        record = AuditRecord(
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            metadata_json=metadata or {},
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
