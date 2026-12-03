"""Pydantic schemas for API requests and responses."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    description: str
    color: str
    parent_category_id: Optional[int] = None


class PredictedLabelOut(BaseModel):
    category: str
    slug: str
    score: float


class ClassificationResultOut(BaseModel):
    id: str
    model_version: str
    primary_category: CategoryOut
    predicted_labels: List[PredictedLabelOut]
    confidence_score: float
    is_uncertain: bool
    explanation: Dict[str, Any]
    created_at: datetime


class CorrectionOut(BaseModel):
    id: str
    corrected_category: CategoryOut
    corrected_labels: List[str]
    reason: Optional[str] = None
    created_at: datetime


class EmailSummaryOut(BaseModel):
    id: str
    gmail_message_id: str
    thread_id: Optional[str] = None
    sender: str
    sender_email: Optional[str] = None
    subject: str
    snippet: str
    received_at: datetime
    is_read: bool
    is_important: bool
    has_attachments: bool
    labels: List[str]
    effective_category: CategoryOut
    classification: Optional[ClassificationResultOut] = None
    has_correction: bool = False
    latest_correction: Optional[CorrectionOut] = None


class AttachmentMetaOut(BaseModel):
    filename: str
    mime_type: str
    size: int = 0
    attachment_id: Optional[str] = None


class EmailDetailOut(EmailSummaryOut):
    recipients: List[str]
    cc: List[str]
    body_text: str
    body_html_sanitized: str
    attachments_meta: List[AttachmentMetaOut]


class PaginatedEmailsOut(BaseModel):
    items: List[EmailSummaryOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CorrectionRequest(BaseModel):
    corrected_category_slug: str = Field(..., min_length=1, max_length=64)
    corrected_labels: List[str] = Field(default_factory=list)
    reason: Optional[str] = Field(default=None, max_length=500)


class GmailAccountStatusOut(BaseModel):
    connected: bool
    oauth_configured: bool
    account_id: Optional[str] = None
    email_address: Optional[str] = None
    status: str = "disconnected"
    last_synced_at: Optional[datetime] = None
    last_error: Optional[str] = None
    scopes: List[str] = Field(default_factory=list)
    total_emails: int = 0


class SyncLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    account_id: str
    sync_type: str
    status: str
    messages_fetched: int
    messages_new: int
    messages_classified: int
    error_summary: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class SyncTriggerResponse(BaseModel):
    status: str
    sync_log_id: Optional[str] = None
    message: str


class CategoryDistributionItem(BaseModel):
    slug: str
    name: str
    color: str
    count: int
    percentage: float


class DashboardOverviewOut(BaseModel):
    total_emails: int
    unread_emails: int
    important_emails: int
    uncertain_emails: int
    corrected_emails: int
    connected_account: GmailAccountStatusOut
    category_distribution: List[CategoryDistributionItem]
    recent_emails: List[EmailSummaryOut]
    latest_sync: Optional[SyncLogOut] = None

