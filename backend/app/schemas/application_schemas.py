"""Pydantic schemas for Phase 5 unified job application lifecycle and email linking."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

ApplicationStatusType = Literal[
    "Saved",
    "Applied",
    "Application Acknowledged",
    "Shortlisted",
    "Assessment Pending",
    "Assessment Completed",
    "Interview Scheduled",
    "Interview Completed",
    "Offer Received",
    "Rejected",
    "Withdrawn",
    "On Hold",
]


class RecruitmentEventOut(BaseModel):
    id: str
    application_id: str
    event_type: str
    title: str
    event_at: datetime
    round_number: Optional[int] = None
    source_email_id: Optional[str] = None
    extraction_record_id: Optional[str] = None
    notes: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class LinkedEmailBriefOut(BaseModel):
    association_id: str
    email_id: str
    subject: str
    sender: str
    received_at: datetime
    confidence_score: float
    confirmation_status: str
    match_reasons: List[str]


class ApplicationSummaryOut(BaseModel):
    id: str
    job_listing_id: Optional[str] = None
    company_name: str
    role_title: str
    external_job_ref: Optional[str] = None
    application_reference: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    source_type: str
    status: str
    current_round: int
    applied_at: Optional[datetime] = None
    notes: str
    event_count: int
    linked_email_count: int
    created_at: datetime
    updated_at: datetime


class ApplicationDetailOut(ApplicationSummaryOut):
    events: List[RecruitmentEventOut]
    linked_emails: List[LinkedEmailBriefOut]


class PaginatedApplicationsOut(BaseModel):
    items: List[ApplicationSummaryOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ApplicationCreateRequest(BaseModel):
    job_listing_id: Optional[str] = None
    extraction_record_id: Optional[str] = None
    company_name: Optional[str] = Field(default=None, max_length=255)
    role_title: Optional[str] = Field(default=None, max_length=500)
    external_job_ref: Optional[str] = Field(default=None, max_length=128)
    application_reference: Optional[str] = Field(default=None, max_length=128)
    location: Optional[str] = Field(default=None, max_length=255)
    job_url: Optional[str] = Field(default=None, max_length=1000)
    status: ApplicationStatusType = "Saved"
    notes: str = Field(default="", max_length=3000)


class ApplicationUpdateRequest(BaseModel):
    company_name: Optional[str] = Field(default=None, max_length=255)
    role_title: Optional[str] = Field(default=None, max_length=500)
    external_job_ref: Optional[str] = Field(default=None, max_length=128)
    application_reference: Optional[str] = Field(default=None, max_length=128)
    location: Optional[str] = Field(default=None, max_length=255)
    job_url: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[ApplicationStatusType] = None
    notes: Optional[str] = Field(default=None, max_length=3000)
    status_note: Optional[str] = Field(default=None, max_length=500)


class ManualEventCreateRequest(BaseModel):
    event_type: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=255)
    event_at: Optional[datetime] = None
    round_number: Optional[int] = Field(default=None, ge=1, le=20)
    new_status: Optional[ApplicationStatusType] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class PendingAssociationOut(BaseModel):
    association_id: str
    email_id: str
    email_subject: str
    email_sender: str
    email_received_at: datetime
    recruitment_intent: Optional[str] = None
    recruitment_stage: Optional[str] = None
    extracted_company: Optional[str] = None
    extracted_role: Optional[str] = None
    extracted_job_id: Optional[str] = None
    confirmation_status: str
    confidence_score: float
    match_reasons: List[str]
    candidates: List[Dict[str, Any]]


class ResolveAssociationRequest(BaseModel):
    action: Literal["link_existing", "create_application", "reject"]
    application_id: Optional[str] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    initial_status: ApplicationStatusType = "Applied"


class AssociationSyncResponse(BaseModel):
    evaluated: int
    auto_linked: int
    needs_confirmation: int
    unlinked: int


class UnifiedTimelineItemOut(BaseModel):
    event_id: str
    application_id: str
    company_name: str
    role_title: str
    application_status: str
    event_type: str
    title: str
    event_at: datetime
    round_number: Optional[int] = None
    source_email_id: Optional[str] = None
    notes: Optional[str] = None

