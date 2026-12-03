"""Pydantic schemas for Phase 7 data engineering, analytics, exports, and system readiness."""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class EmailTimeSeriesPoint(BaseModel):
    date: str
    total_emails: int
    recruitment_emails: int


class CategoryCountItem(BaseModel):
    slug: str
    name: str
    count: int


class FunnelStageItem(BaseModel):
    stage: str
    count: int
    percentage_of_total: float


class SourceEffectivenessItem(BaseModel):
    source_slug: str
    source_name: str
    total_listings: int
    active_listings: int
    avg_match_score: Optional[float] = None
    linked_applications: int


class SkillGapItem(BaseModel):
    skill: str
    missing_count: int
    matched_count: int


class ResponseLatencyMetrics(BaseModel):
    measured_applications: int
    avg_first_response_hours: Optional[float] = None
    median_first_response_hours: Optional[float] = None
    min_first_response_hours: Optional[float] = None
    max_first_response_hours: Optional[float] = None


class ScheduleAdherenceMetrics(BaseModel):
    total_assessments: int
    completed_assessments: int
    overdue_assessments: int
    total_interviews: int
    completed_interviews: int
    rescheduled_interviews: int
    cancelled_interviews: int
    overdue_interviews: int
    pending_reminders: int
    sent_reminders: int
    unread_notifications: int


class AnalyticsOverviewOut(BaseModel):
    generated_at: datetime
    user_timezone: str
    email_summary: Dict[str, float | int]
    email_time_series: List[EmailTimeSeriesPoint] = Field(default_factory=list)
    category_breakdown: List[CategoryCountItem] = Field(default_factory=list)
    application_total: int
    application_status_counts: Dict[str, int] = Field(default_factory=dict)
    conversion_funnel: List[FunnelStageItem] = Field(default_factory=list)
    response_latency: ResponseLatencyMetrics
    source_effectiveness: List[SourceEffectivenessItem] = Field(default_factory=list)
    top_skill_gaps: List[SkillGapItem] = Field(default_factory=list)
    schedule_metrics: ScheduleAdherenceMetrics


class SystemReadinessOut(BaseModel):
    status: str
    phase: int
    app_env: str
    database_ok: bool
    database_dialect: str
    gmail_oauth_configured: bool
    gmail_connected: bool
    email_classifier_ready: bool
    recruitment_classifier_ready: bool
    enabled_job_sources: int
    active_scheduler_jobs: List[str] = Field(default_factory=list)
    checked_at: datetime

