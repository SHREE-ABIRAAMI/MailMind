"""Phase 1 relational models for users, Gmail accounts, emails, categories, and audit logs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, new_uuid, utc_now


class User(Base, TimestampMixin):
    """Application user owning connected accounts and classification corrections."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)

    accounts: Mapped[List["ConnectedEmailAccount"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    corrections: Mapped[List["UserClassificationCorrection"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ConnectedEmailAccount(Base, TimestampMixin):
    """Authenticated Gmail account with encrypted OAuth credentials and sync cursor."""

    __tablename__ = "connected_email_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "email_address", name="uq_user_email_account"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), default="gmail", nullable=False)
    email_address: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_access_token: Mapped[str] = mapped_column(Text, default="", nullable=False)
    encrypted_refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    token_expiry: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scopes_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    history_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="connected", nullable=False)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="accounts")
    threads: Mapped[List["EmailThread"]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )
    emails: Mapped[List["Email"]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )
    sync_logs: Mapped[List["SynchronizationLog"]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )


class EmailThread(Base, TimestampMixin):
    """Gmail thread grouping related messages."""

    __tablename__ = "email_threads"
    __table_args__ = (
        UniqueConstraint("account_id", "gmail_thread_id", name="uq_account_gmail_thread"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("connected_email_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    gmail_thread_id: Mapped[str] = mapped_column(String(128), nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    message_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    account: Mapped["ConnectedEmailAccount"] = relationship(back_populates="threads")
    emails: Mapped[List["Email"]] = relationship(back_populates="thread")


class Email(Base, TimestampMixin):
    """Synchronized Gmail email persisted with sanitized body and attachment metadata."""

    __tablename__ = "emails"
    __table_args__ = (
        UniqueConstraint("account_id", "gmail_message_id", name="uq_account_gmail_message"),
        Index("ix_emails_account_received", "account_id", "received_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("connected_email_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    thread_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("email_threads.id", ondelete="SET NULL"), nullable=True, index=True
    )
    gmail_message_id: Mapped[str] = mapped_column(String(128), nullable=False)
    sender: Mapped[str] = mapped_column(String(512), nullable=False)
    sender_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    recipients_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    cc_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    subject: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    snippet: Mapped[str] = mapped_column(Text, default="", nullable=False)
    body_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    body_html_sanitized: Mapped[str] = mapped_column(Text, default="", nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    labels_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_important: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    has_attachments: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attachments_meta_json: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    raw_headers_json: Mapped[Dict[str, str]] = mapped_column(JSON, default=dict, nullable=False)

    account: Mapped["ConnectedEmailAccount"] = relationship(back_populates="emails")
    thread: Mapped[Optional["EmailThread"]] = relationship(back_populates="emails")
    classification_results: Mapped[List["EmailClassificationResult"]] = relationship(
        back_populates="email",
        cascade="all, delete-orphan",
        order_by="EmailClassificationResult.created_at.desc()",
    )
    corrections: Mapped[List["UserClassificationCorrection"]] = relationship(
        back_populates="email",
        cascade="all, delete-orphan",
        order_by="UserClassificationCorrection.created_at.desc()",
    )


class EmailCategory(Base):
    """Canonical email classification categories supporting optional parent hierarchy."""

    __tablename__ = "email_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    color: Mapped[str] = mapped_column(String(32), default="#64748b", nullable=False)
    parent_category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("email_categories.id", ondelete="SET NULL"), nullable=True
    )
    is_system: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    parent: Mapped[Optional["EmailCategory"]] = relationship(remote_side=[id])


class EmailClassificationResult(Base):
    """Immutable ML/NLP prediction record for an email (supports multi-label output)."""

    __tablename__ = "email_classification_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    primary_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("email_categories.id"), nullable=False, index=True
    )
    predicted_labels_json: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_uncertain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    explanation_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    email: Mapped["Email"] = relationship(back_populates="classification_results")
    primary_category: Mapped["EmailCategory"] = relationship()


class UserClassificationCorrection(Base):
    """User override preserving original model predictions for active feedback learning."""

    __tablename__ = "user_classification_corrections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("emails.id", ondelete="CASCADE"), nullable=False, index=True
    )
    classification_result_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("email_classification_results.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    corrected_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("email_categories.id"), nullable=False
    )
    corrected_labels_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    email: Mapped["Email"] = relationship(back_populates="corrections")
    user: Mapped["User"] = relationship(back_populates="corrections")
    corrected_category: Mapped["EmailCategory"] = relationship()
    classification_result: Mapped[Optional["EmailClassificationResult"]] = relationship()


class SynchronizationLog(Base):
    """Audit trail of Gmail initial and incremental synchronization runs."""

    __tablename__ = "synchronization_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("connected_email_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sync_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    messages_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    messages_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    messages_classified: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    account: Mapped["ConnectedEmailAccount"] = relationship(back_populates="sync_logs")


class AuditRecord(Base):
    """Immutable audit log of sensitive user and system actions."""

    __tablename__ = "audit_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

