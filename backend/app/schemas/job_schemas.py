"""Pydantic schemas for Phase 2 job discovery, sources, preferences, and sync logs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    base_url: str
    requires_api_key: bool
    is_enabled: bool
    availability_status: str
    last_synced_at: Optional[datetime] = None
    last_error: Optional[str] = None
    consecutive_failures: int
    attribution_text: str


class JobListingSourceOut(BaseModel):
    source_slug: str
    source_name: str
    external_job_id: str
    original_url: str
    attribution_text: str
    last_seen_at: datetime


class JobListingSummaryOut(BaseModel):
    id: str
    title: str
    company_name: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: Optional[str] = None
    salary_text: Optional[str] = None
    original_url: str
    primary_source_slug: str
    primary_source_name: str
    source_count: int
    skills: List[str]
    published_at: Optional[datetime] = None
    first_discovered_at: datetime
    last_verified_at: datetime
    availability_status: str


class JobListingDetailOut(JobListingSummaryOut):
    description_text: str
    description_html_sanitized: str
    source_updated_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    sources: List[JobListingSourceOut]


class PaginatedJobsOut(BaseModel):
    items: List[JobListingSummaryOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class JobSearchTriggerRequest(BaseModel):
    keywords: str = Field(default="", max_length=200)
    location: str = Field(default="", max_length=120)
    employment_type: str = Field(default="", max_length=64)
    work_mode: str = Field(default="", max_length=32)
    sources: List[str] = Field(default_factory=list)
    limit_per_source: int = Field(default=20, ge=1, le=50)
    bypass_cache: bool = False


class JobSyncLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_id: Optional[int] = None
    trigger_type: str
    query_params_json: Dict[str, Any]
    status: str
    listings_fetched: int
    listings_new: int
    listings_deduplicated: int
    error_summary: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class JobDiscoveryRunOut(BaseModel):
    status: str
    listings_fetched: int
    listings_new: int
    listings_deduplicated: int
    source_results: List[Dict[str, Any]]
    sync_log: JobSyncLogOut


class UserJobPreferenceOut(BaseModel):
    target_roles: List[str]
    preferred_skills: List[str]
    experience_level: str
    preferred_locations: List[str]
    work_modes: List[str]
    employment_types: List[str]
    min_salary: Optional[float] = None
    salary_currency: str
    auto_sync_enabled: bool
    updated_at: Optional[datetime] = None


class UserJobPreferenceUpdate(BaseModel):
    target_roles: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    experience_level: str = Field(default="any", max_length=64)
    preferred_locations: List[str] = Field(default_factory=list)
    work_modes: List[str] = Field(default_factory=list)
    employment_types: List[str] = Field(default_factory=list)
    min_salary: Optional[float] = Field(default=None, ge=0)
    salary_currency: str = Field(default="INR", max_length=16)
    auto_sync_enabled: bool = True

