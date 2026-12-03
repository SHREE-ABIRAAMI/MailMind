"""Pydantic schemas for Phase 3 user profiles, JD analysis, and job recommendations."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserSkillItem(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=120)
    proficiency: str = Field(default="intermediate", max_length=32)
    years_used: Optional[float] = Field(default=None, ge=0, le=50)


class UserProfileOut(BaseModel):
    user_id: str
    email: str
    full_name: Optional[str] = None
    headline: str
    bio_summary: str
    competencies: List[str]
    experience_years: float
    experience_level: str
    work_history_summary: str
    education_level: str
    education_field: str
    graduation_year: Optional[int] = None
    certifications: List[str]
    additional_qualifications: str
    skills: List[UserSkillItem]
    target_roles: List[str]
    preferred_locations: List[str]
    work_modes: List[str]
    employment_types: List[str]
    updated_at: Optional[datetime] = None


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=255)
    headline: str = Field(default="", max_length=255)
    bio_summary: str = Field(default="", max_length=3000)
    competencies: List[str] = Field(default_factory=list)
    experience_years: float = Field(default=0.0, ge=0, le=50)
    experience_level: str = Field(default="entry", max_length=64)
    work_history_summary: str = Field(default="", max_length=4000)
    education_level: str = Field(default="bachelor", max_length=64)
    education_field: str = Field(default="", max_length=255)
    graduation_year: Optional[int] = Field(default=None, ge=1960, le=2035)
    certifications: List[str] = Field(default_factory=list)
    additional_qualifications: str = Field(default="", max_length=2000)
    skills: List[UserSkillItem] = Field(default_factory=list)
    target_roles: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    work_modes: List[str] = Field(default_factory=list)
    employment_types: List[str] = Field(default_factory=list)


class JobAnalysisOut(BaseModel):
    job_id: str
    title: str
    required_skills: List[str]
    preferred_skills: List[str]
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    experience_level: Optional[str] = None
    required_education: Optional[str] = None
    responsibilities: List[str]
    has_explicit_mandatory_split: bool


class JobRecommendationOut(BaseModel):
    job_id: str
    title: str
    company_name: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: Optional[str] = None
    salary_text: Optional[str] = None
    original_url: str
    primary_source_name: str
    published_at: Optional[datetime] = None
    availability_status: str

    overall_score: float
    skill_score: float
    role_similarity_score: float
    experience_score: float
    location_score: float
    qualification_score: float

    matched_skills: List[str]
    missing_required_skills: List[str]
    missing_preferred_skills: List[str]
    factor_breakdown: Dict[str, Any]
    explanation_text: str
    computed_at: datetime


class PaginatedRecommendationsOut(BaseModel):
    items: List[JobRecommendationOut]
    total: int
    page: int
    page_size: int
    total_pages: int
    scoring_disclaimer: str


class RecomputeMatchesResponse(BaseModel):
    jobs_analyzed: int
    top_score: Optional[float] = None
    computed_at: datetime

