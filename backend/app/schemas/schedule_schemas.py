"""Pydantic schemas for Phase 6 assessments, interviews, reminders, and notifications."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.schedule_models import ASSESSMENT_STATUSES, INTERVIEW_STATUSES, REMINDER_STATUSES


class TimezoneSettingOut(BaseModel):
    timezone: str
    current_local_time: str
    supported_timezones: List[str]


class TimezoneUpdateRequest(BaseModel):
    timezone: str = Field(min_length=1, max_length=64)


class AssessmentCreateRequest(BaseModel):
    application_id: str
    title: str = Field(min_length=2, max_length=255)
    assessment_type: str = Field(default="coding_test", max_length=64)
    platform: Optional[str] = Field(default=None, max_length=128)
    assessment_link: Optional[str] = Field(default=None, max_length=1000)
    deadline_at: Optional[datetime] = None
    source_timezone: Optional[str] = Field(default=None, max_length=64)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=10080)
    notes: str = Field(default="")


class AssessmentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    assessment_type: Optional[str] = Field(default=None, max_length=64)
    platform: Optional[str] = Field(default=None, max_length=128)
    assessment_link: Optional[str] = Field(default=None, max_length=1000)
    deadline_at: Optional[datetime] = None
    source_timezone: Optional[str] = Field(default=None, max_length=64)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=10080)
    status: Optional[str] = Field(default=None)
    notes: Optional[str] = None


class AssessmentOut(BaseModel):
    id: str
    application_id: str
    company_name: str
    role_title: str
    source_email_id: Optional[str] = None
    extraction_record_id: Optional[str] = None
    title: str
    assessment_type: str
    platform: Optional[str] = None
    assessment_link: Optional[str] = None
    deadline_at: Optional[datetime] = None
    deadline_at_local: Optional[str] = None
    user_timezone: str = "UTC"
    source_timezone: Optional[str] = None
    duration_minutes: Optional[int] = None
    status: str
    completed_at: Optional[datetime] = None
    notes: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class InterviewCreateRequest(BaseModel):
    application_id: str
    round_number: Optional[int] = Field(default=None, ge=1, le=20)
    interview_type: str = Field(default="technical", max_length=64)
    title: str = Field(min_length=2, max_length=255)
    scheduled_at: Optional[datetime] = None
    duration_minutes: int = Field(default=60, ge=10, le=480)
    source_timezone: Optional[str] = Field(default=None, max_length=64)
    meeting_link: Optional[str] = Field(default=None, max_length=1000)
    location_or_mode: str = Field(default="video", max_length=64)
    interviewer_name: Optional[str] = Field(default=None, max_length=255)
    interviewer_email: Optional[str] = Field(default=None, max_length=255)
    notes: str = Field(default="")


class InterviewUpdateRequest(BaseModel):
    round_number: Optional[int] = Field(default=None, ge=1, le=20)
    interview_type: Optional[str] = Field(default=None, max_length=64)
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(default=None, ge=10, le=480)
    source_timezone: Optional[str] = Field(default=None, max_length=64)
    meeting_link: Optional[str] = Field(default=None, max_length=1000)
    location_or_mode: Optional[str] = Field(default=None, max_length=64)
    interviewer_name: Optional[str] = Field(default=None, max_length=255)
    interviewer_email: Optional[str] = Field(default=None, max_length=255)
    status: Optional[str] = None
    notes: Optional[str] = None


class InterviewRescheduleRequest(BaseModel):
    new_scheduled_at: datetime
    duration_minutes: Optional[int] = Field(default=None, ge=10, le=480)
    source_timezone: Optional[str] = Field(default=None, max_length=64)
    meeting_link: Optional[str] = Field(default=None, max_length=1000)
    reason: Optional[str] = Field(default=None, max_length=500)


class InterviewCancelRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class InterviewOut(BaseModel):
    id: str
    application_id: str
    company_name: str
    role_title: str
    source_email_id: Optional[str] = None
    extraction_record_id: Optional[str] = None
    round_number: int
    interview_type: str
    title: str
    scheduled_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    scheduled_at_local: Optional[str] = None
    end_at_local: Optional[str] = None
    user_timezone: str = "UTC"
    duration_minutes: int
    source_timezone: Optional[str] = None
    meeting_link: Optional[str] = None
    location_or_mode: str
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    status: str
    reschedule_count: int
    previous_scheduled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    notes: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class ReminderCreateRequest(BaseModel):
    application_id: Optional[str] = None
    assessment_id: Optional[str] = None
    interview_id: Optional[str] = None
    reminder_type: str = Field(default="custom", max_length=64)
    title: str = Field(min_length=2, max_length=255)
    message: str = Field(default="")
    trigger_at: datetime
    source_timezone: Optional[str] = Field(default=None, max_length=64)


class ReminderOut(BaseModel):
    id: str
    application_id: Optional[str] = None
    assessment_id: Optional[str] = None
    interview_id: Optional[str] = None
    company_name: Optional[str] = None
    role_title: Optional[str] = None
    reminder_type: str
    title: str
    message: str
    trigger_at: datetime
    trigger_at_local: str
    user_timezone: str = "UTC"
    offset_minutes: Optional[int] = None
    status: str
    sent_at: Optional[datetime] = None
    dedupe_key: str
    created_at: datetime


class NotificationOut(BaseModel):
    id: str
    reminder_id: Optional[str] = None
    application_id: Optional[str] = None
    assessment_id: Optional[str] = None
    interview_id: Optional[str] = None
    notification_type: str
    severity: str
    title: str
    message: str
    is_read: bool
    read_at: Optional[datetime] = None
    action_url: Optional[str] = None
    created_at: datetime
    created_at_local: str


class NotificationFeedOut(BaseModel):
    unread_count: int
    total: int
    items: List[NotificationOut]


class ScheduleSyncResponse(BaseModel):
    extractions_scanned: int
    assessments_created: int
    interviews_created: int
    interviews_rescheduled: int
    interviews_cancelled: int
    reminders_created: int


class ReminderDispatchResponse(BaseModel):
    overdue_assessments_marked: int
    overdue_interviews_marked: int
    reminders_dispatched: int
    notifications_created: int


class ScheduleOverviewOut(BaseModel):
    user_timezone: str
    current_local_time: str
    upcoming_interviews: List[InterviewOut]
    upcoming_assessments: List[AssessmentOut]
    overdue_count: int
    pending_reminders_count: int
    unread_notifications_count: int
    allowed_assessment_statuses: List[str] = Field(default_factory=lambda: list(ASSESSMENT_STATUSES))
    allowed_interview_statuses: List[str] = Field(default_factory=lambda: list(INTERVIEW_STATUSES))
    allowed_reminder_statuses: List[str] = Field(default_factory=lambda: list(REMINDER_STATUSES))

