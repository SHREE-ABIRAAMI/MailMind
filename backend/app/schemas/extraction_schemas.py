"""Pydantic schemas for Phase 4 recruitment intent classification and structured extraction."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ExtractionRecordOut(BaseModel):
    id: str
    email_id: str
    source_email_subject: str
    source_email_sender: str
    source_email_received_at: datetime
    model_version: str
    intent_family: str
    recruitment_intent: str
    intent_confidence: float
    recruitment_stage: str
    extracted_fields: Dict[str, Any]
    effective_fields: Dict[str, Any]
    evidence_spans: Dict[str, Any]
    field_confidence: Dict[str, float]
    thread_context_used: bool
    user_verified: bool
    corrected_fields: Optional[Dict[str, Any]] = None
    correction_notes: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class PaginatedExtractionsOut(BaseModel):
    items: List[ExtractionRecordOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExtractionCorrectionRequest(BaseModel):
    corrected_fields: Dict[str, Any] = Field(default_factory=dict)
    recruitment_stage: Optional[str] = Field(default=None, max_length=64)
    correction_notes: Optional[str] = Field(default=None, max_length=1000)


class ExtractBatchResponse(BaseModel):
    processed: int
    extracted: int
    skipped: int

