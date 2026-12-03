"""Phase 6 REST API endpoints for assessments, interviews, timezone, reminders, and notifications."""

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.job_repository import JobRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.schemas.schedule_schemas import (
    AssessmentCreateRequest,
    AssessmentOut,
    AssessmentUpdateRequest,
    InterviewCancelRequest,
    InterviewCreateRequest,
    InterviewOut,
    InterviewRescheduleRequest,
    InterviewUpdateRequest,
    NotificationFeedOut,
    NotificationOut,
    ReminderCreateRequest,
    ReminderDispatchResponse,
    ReminderOut,
    ScheduleOverviewOut,
    ScheduleSyncResponse,
    TimezoneSettingOut,
    TimezoneUpdateRequest,
)
from app.services.schedule_service import (
    cancel_assessment,
    cancel_interview,
    create_custom_reminder,
    create_manual_assessment,
    create_manual_interview,
    dismiss_reminder,
    get_notification_feed,
    get_schedule_overview,
    get_user_timezone_setting,
    mark_all_notifications_as_read,
    mark_assessment_completed,
    mark_interview_completed,
    mark_notification_as_read,
    process_due_reminders_and_overdue,
    reschedule_interview,
    resolve_timezone_name,
    serialize_assessment,
    serialize_interview,
    serialize_reminder,
    sync_all_extractions_to_schedule,
    update_assessment_details,
    update_interview_details,
    update_user_timezone_setting,
)

router = APIRouter(tags=["Schedule & Reminders"])


@router.get("/schedule/overview", response_model=ScheduleOverviewOut)
def schedule_overview(db: Session = Depends(get_db)) -> ScheduleOverviewOut:
    """Return upcoming assessments, interviews, overdue counts, and unread notifications."""
    return get_schedule_overview(db)


@router.get("/schedule/timezone", response_model=TimezoneSettingOut)
def read_user_timezone(db: Session = Depends(get_db)) -> TimezoneSettingOut:
    """Return the user's configured display timezone and local reference timestamp."""
    return get_user_timezone_setting(db)


@router.put("/schedule/timezone", response_model=TimezoneSettingOut)
def update_user_timezone(
    payload: TimezoneUpdateRequest, db: Session = Depends(get_db)
) -> TimezoneSettingOut:
    """Update the user's preferred IANA timezone for local timestamp conversions."""
    try:
        return update_user_timezone_setting(db, payload.timezone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/schedule/sync", response_model=ScheduleSyncResponse)
def sync_schedule_from_extractions(db: Session = Depends(get_db)) -> ScheduleSyncResponse:
    """Auto-schedule assessments, interviews, reschedules, and cancellations from linked emails."""
    return sync_all_extractions_to_schedule(db)


# ---- Assessments ----
@router.get("/schedule/assessments", response_model=List[AssessmentOut])
def list_assessments(
    status: Optional[str] = Query(default=None),
    application_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[AssessmentOut]:
    user = JobRepository(db).get_or_create_default_user()
    tz = resolve_timezone_name(user.timezone)
    rows = ScheduleRepository(db).list_assessments(
        user.id, status=status, application_id=application_id
    )
    return [serialize_assessment(r, tz) for r in rows]


@router.post("/schedule/assessments", response_model=AssessmentOut, status_code=201)
def create_assessment(
    payload: AssessmentCreateRequest, db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        return create_manual_assessment(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/schedule/assessments/{assessment_id}", response_model=AssessmentOut)
def patch_assessment(
    assessment_id: str, payload: AssessmentUpdateRequest, db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        return update_assessment_details(db, assessment_id, payload)
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post("/schedule/assessments/{assessment_id}/complete", response_model=AssessmentOut)
def complete_assessment(
    assessment_id: str, db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        return mark_assessment_completed(db, assessment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/schedule/assessments/{assessment_id}/cancel", response_model=AssessmentOut)
def cancel_assessment_endpoint(
    assessment_id: str, db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        return cancel_assessment(db, assessment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---- Interviews ----
@router.get("/schedule/interviews", response_model=List[InterviewOut])
def list_interviews(
    status: Optional[str] = Query(default=None),
    application_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[InterviewOut]:
    user = JobRepository(db).get_or_create_default_user()
    tz = resolve_timezone_name(user.timezone)
    rows = ScheduleRepository(db).list_interviews(
        user.id, status=status, application_id=application_id
    )
    return [serialize_interview(r, tz) for r in rows]


@router.post("/schedule/interviews", response_model=InterviewOut, status_code=201)
def create_interview(
    payload: InterviewCreateRequest, db: Session = Depends(get_db)
) -> InterviewOut:
    try:
        return create_manual_interview(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/schedule/interviews/{interview_id}", response_model=InterviewOut)
def patch_interview(
    interview_id: str, payload: InterviewUpdateRequest, db: Session = Depends(get_db)
) -> InterviewOut:
    try:
        return update_interview_details(db, interview_id, payload)
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post("/schedule/interviews/{interview_id}/reschedule", response_model=InterviewOut)
def reschedule_interview_endpoint(
    interview_id: str, payload: InterviewRescheduleRequest, db: Session = Depends(get_db)
) -> InterviewOut:
    try:
        return reschedule_interview(db, interview_id, payload)
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post("/schedule/interviews/{interview_id}/complete", response_model=InterviewOut)
def complete_interview_endpoint(
    interview_id: str, db: Session = Depends(get_db)
) -> InterviewOut:
    try:
        return mark_interview_completed(db, interview_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/schedule/interviews/{interview_id}/cancel", response_model=InterviewOut)
def cancel_interview_endpoint(
    interview_id: str,
    payload: Optional[InterviewCancelRequest] = None,
    db: Session = Depends(get_db),
) -> InterviewOut:
    try:
        return cancel_interview(db, interview_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---- Reminders ----
@router.get("/schedule/reminders", response_model=List[ReminderOut])
def list_reminders(
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ReminderOut]:
    user = JobRepository(db).get_or_create_default_user()
    tz = resolve_timezone_name(user.timezone)
    rows = ScheduleRepository(db).list_reminders(user.id, status=status)
    return [serialize_reminder(r, tz) for r in rows]


@router.post("/schedule/reminders", response_model=ReminderOut, status_code=201)
def create_reminder(
    payload: ReminderCreateRequest, db: Session = Depends(get_db)
) -> ReminderOut:
    try:
        return create_custom_reminder(db, payload)
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@router.post("/schedule/reminders/{reminder_id}/dismiss", response_model=ReminderOut)
def dismiss_reminder_endpoint(
    reminder_id: str, db: Session = Depends(get_db)
) -> ReminderOut:
    try:
        return dismiss_reminder(db, reminder_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/schedule/reminders/dispatch", response_model=ReminderDispatchResponse)
def dispatch_due_reminders(db: Session = Depends(get_db)) -> ReminderDispatchResponse:
    """Run overdue detection and duplicate-safe reminder notification dispatch."""
    return process_due_reminders_and_overdue(db)


# ---- Notifications ----
@router.get("/schedule/notifications", response_model=NotificationFeedOut)
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> NotificationFeedOut:
    return get_notification_feed(db, unread_only=unread_only, limit=limit)


@router.post("/schedule/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read_endpoint(
    notification_id: str, db: Session = Depends(get_db)
) -> NotificationOut:
    try:
        return mark_notification_as_read(db, notification_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/schedule/notifications/read-all")
def mark_all_notifications_read_endpoint(db: Session = Depends(get_db)) -> Dict[str, int]:
    return mark_all_notifications_as_read(db)

