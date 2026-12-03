"""Service orchestration for unified job application lifecycle and email-application linking."""

import math
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.ml.application_linking.linker import (
    ApplicationCandidateInput,
    EmailLinkInput,
    score_email_to_applications,
)
from app.models.application_models import Application, EmailApplicationAssociation
from app.models.base import utc_now
from app.models.email_models import Email
from app.models.extraction_models import ExtractionRecord
from app.repositories.application_repository import ApplicationRepository
from app.repositories.email_repository import EmailRepository
from app.repositories.extraction_repository import ExtractionRepository
from app.repositories.job_repository import JobRepository
from app.schemas.application_schemas import (
    ApplicationCreateRequest,
    ApplicationDetailOut,
    ApplicationSummaryOut,
    ApplicationUpdateRequest,
    AssociationSyncResponse,
    LinkedEmailBriefOut,
    ManualEventCreateRequest,
    PaginatedApplicationsOut,
    PendingAssociationOut,
    RecruitmentEventOut,
    ResolveAssociationRequest,
    UnifiedTimelineItemOut,
)

_STATUS_PROGRESSION_ORDER: Dict[str, int] = {
    "Saved": 1,
    "Applied": 2,
    "Application Acknowledged": 3,
    "Shortlisted": 4,
    "Assessment Pending": 5,
    "Assessment Completed": 6,
    "Interview Scheduled": 7,
    "Interview Completed": 8,
    "Offer Received": 9,
    "Rejected": 10,
    "Withdrawn": 10,
    "On Hold": 6,
}


class DuplicateApplicationError(ValueError):
    """Raised when attempting to create a duplicate job application."""


def serialize_application_summary(app: Application) -> ApplicationSummaryOut:
    return ApplicationSummaryOut(
        id=app.id,
        job_listing_id=app.job_listing_id,
        company_name=app.company_name,
        role_title=app.role_title,
        external_job_ref=app.external_job_ref,
        application_reference=app.application_reference,
        location=app.location,
        job_url=app.job_url,
        source_type=app.source_type,
        status=app.status,
        current_round=app.current_round,
        applied_at=app.applied_at,
        notes=app.notes,
        event_count=len(app.events),
        linked_email_count=len(
            [
                a
                for a in app.email_associations
                if a.confirmation_status in ("auto_linked", "confirmed")
            ]
        ),
        created_at=app.created_at,
        updated_at=app.updated_at,
    )


def serialize_application_detail(app: Application) -> ApplicationDetailOut:
    summary = serialize_application_summary(app)
    events = [
        RecruitmentEventOut(
            id=ev.id,
            application_id=ev.application_id,
            event_type=ev.event_type,
            title=ev.title,
            event_at=ev.event_at,
            round_number=ev.round_number,
            source_email_id=ev.source_email_id,
            extraction_record_id=ev.extraction_record_id,
            notes=ev.notes,
            metadata=ev.metadata_json or {},
            created_at=ev.created_at,
        )
        for ev in app.events
    ]
    linked = [
        LinkedEmailBriefOut(
            association_id=assoc.id,
            email_id=assoc.email_id,
            subject=assoc.email.subject,
            sender=assoc.email.sender,
            received_at=assoc.email.received_at,
            confidence_score=assoc.confidence_score,
            confirmation_status=assoc.confirmation_status,
            match_reasons=assoc.match_reasons_json or [],
        )
        for assoc in app.email_associations
        if assoc.confirmation_status in ("auto_linked", "confirmed") and assoc.email
    ]
    return ApplicationDetailOut(**summary.model_dump(), events=events, linked_emails=linked)


def _apply_extraction_to_application_timeline(
    app_repo: ApplicationRepository,
    app: Application,
    extraction: ExtractionRecord,
) -> None:
    """Append chronological recruitment event and advance status safely without regression."""
    intent = extraction.recruitment_intent
    fields = dict(extraction.extracted_fields_json or {})
    if extraction.corrected_fields_json:
        fields.update(extraction.corrected_fields_json)

    intent_to_event = {
        "application_acknowledgement": ("application_acknowledged", "Application Acknowledged", "Application Acknowledged"),
        "shortlisting_update": ("shortlisted", "Application Shortlisted", "Shortlisted"),
        "assessment_invitation": ("assessment_invited", "Assessment Invited", "Assessment Pending"),
        "technical_interview_invitation": ("interview_scheduled", "Technical Interview Scheduled", "Interview Scheduled"),
        "hr_interview_invitation": ("interview_scheduled", "HR Interview Scheduled", "Interview Scheduled"),
        "next_round_notification": ("interview_scheduled", "Next Interview Round Invited", "Interview Scheduled"),
        "interview_rescheduling": ("interview_rescheduled", "Interview Rescheduled", "Interview Scheduled"),
        "interview_cancellation": ("interview_cancelled", "Interview Cancelled", None),
        "offer_letter": ("offer_received", "Offer Letter Received", "Offer Received"),
        "rejection_email": ("rejected", "Application Rejected", "Rejected"),
        "document_verification": ("document_verification", "Document Verification Requested", None),
        "onboarding_instructions": ("onboarding", "Onboarding Instructions Received", None),
    }

    mapping = intent_to_event.get(intent)
    if not mapping:
        return

    event_type, title, target_status = mapping
    round_num: Optional[int] = None
    if intent in ("technical_interview_invitation", "hr_interview_invitation", "next_round_notification"):
        # Check if an event already exists for this email so we don't double-increment round
        already = any(ev.source_email_id == extraction.email_id for ev in app.events)
        if not already:
            app.current_round += 1
        round_num = max(1, app.current_round)
    elif intent in ("interview_rescheduling", "interview_cancellation"):
        round_num = app.current_round if app.current_round > 0 else None

    if target_status:
        curr_rank = _STATUS_PROGRESSION_ORDER.get(app.status, 0)
        new_rank = _STATUS_PROGRESSION_ORDER.get(target_status, 0)
        if new_rank > curr_rank or (target_status == "Interview Scheduled" and app.status == "Interview Completed"):
            app.status = target_status

    if fields.get("application_reference") and not app.application_reference:
        app.application_reference = str(fields["application_reference"])[:128]
    if fields.get("job_id") and not app.external_job_ref:
        app.external_job_ref = str(fields["job_id"])[:128]

    app_repo.add_event(
        application_id=app.id,
        event_type=event_type,
        title=title,
        event_at=extraction.email.received_at if extraction.email else utc_now(),
        round_number=round_num,
        source_email_id=extraction.email_id,
        extraction_record_id=extraction.id,
        notes=fields.get("required_next_action"),
        metadata={"intent": intent, "interview_date": fields.get("interview_date")},
    )

    from app.services.schedule_service import sync_extraction_to_schedule

    sync_extraction_to_schedule(app_repo.db, app, extraction)


def create_user_confirmed_application(
    db: Session, payload: ApplicationCreateRequest
) -> ApplicationDetailOut:
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    ext_repo = ExtractionRepository(db)
    user = job_repo.get_or_create_default_user()

    company_name = payload.company_name or ""
    role_title = payload.role_title or ""
    external_job_ref = payload.external_job_ref
    application_reference = payload.application_reference
    location = payload.location
    job_url = payload.job_url
    source_type = "manual"
    linked_extraction: Optional[ExtractionRecord] = None

    if payload.job_listing_id:
        job = job_repo.get_job_by_id(payload.job_listing_id)
        if job is None:
            raise ValueError("Referenced job listing not found.")
        company_name = company_name or job.company_name
        role_title = role_title or job.title
        external_job_ref = external_job_ref or job.external_job_id
        location = location or job.location
        job_url = job_url or job.original_url
        source_type = "discovered_job"

    if payload.extraction_record_id:
        linked_extraction = ext_repo.get_by_id(payload.extraction_record_id)
        if linked_extraction is None:
            raise ValueError("Referenced extraction record not found.")
        eff = dict(linked_extraction.extracted_fields_json or {})
        if linked_extraction.corrected_fields_json:
            eff.update(linked_extraction.corrected_fields_json)
        company_name = company_name or str(eff.get("company_name") or "")
        role_title = role_title or str(eff.get("job_role") or "")
        external_job_ref = external_job_ref or eff.get("job_id")
        application_reference = application_reference or eff.get("application_reference")
        location = location or eff.get("location")
        source_type = "email_confirmed"

    if not company_name.strip() or not role_title.strip():
        raise ValueError("Both company_name and role_title are required.")

    dup = app_repo.find_duplicate_application(
        user_id=user.id,
        job_listing_id=payload.job_listing_id,
        company_name=company_name,
        role_title=role_title,
        external_job_ref=external_job_ref,
    )
    if dup is not None:
        raise DuplicateApplicationError(
            f"An application already exists for {dup.company_name} — {dup.role_title}."
        )

    applied_at = utc_now() if payload.status != "Saved" else None
    app = app_repo.create_application(
        user_id=user.id,
        job_listing_id=payload.job_listing_id,
        company_name=company_name,
        role_title=role_title,
        external_job_ref=external_job_ref,
        application_reference=application_reference,
        location=location,
        job_url=job_url,
        source_type=source_type,
        status=payload.status,
        notes=payload.notes,
        applied_at=applied_at,
    )

    ev_type = "application_saved" if payload.status == "Saved" else "application_applied"
    ev_title = (
        "Job Saved to Tracker"
        if payload.status == "Saved"
        else f"Application Confirmed ({payload.status})"
    )
    app_repo.add_event(
        application_id=app.id,
        event_type=ev_type,
        title=ev_title,
        notes=payload.notes or None,
    )

    if linked_extraction is not None:
        app_repo.upsert_association(
            email_id=linked_extraction.email_id,
            application_id=app.id,
            confidence_score=1.0,
            confirmation_status="confirmed",
            match_reasons=["User created application directly from email"],
            candidates=[],
        )
        _apply_extraction_to_application_timeline(app_repo, app, linked_extraction)

    db.commit()
    return serialize_application_detail(app_repo.get_by_id(app.id) or app)


def update_application_details(
    db: Session, application_id: str, payload: ApplicationUpdateRequest
) -> ApplicationDetailOut:
    app_repo = ApplicationRepository(db)
    email_repo = EmailRepository(db)
    app = app_repo.get_by_id(application_id)
    if app is None:
        raise ValueError("Application not found.")

    old_status = app.status
    if payload.company_name is not None:
        app.company_name = payload.company_name.strip()[:255]
    if payload.role_title is not None:
        app.role_title = payload.role_title.strip()[:500]
    if payload.external_job_ref is not None:
        app.external_job_ref = payload.external_job_ref.strip() or None
    if payload.application_reference is not None:
        app.application_reference = payload.application_reference.strip() or None
    if payload.location is not None:
        app.location = payload.location.strip() or None
    if payload.job_url is not None:
        app.job_url = payload.job_url.strip() or None
    if payload.notes is not None:
        app.notes = payload.notes

    if payload.status is not None and payload.status != old_status:
        app.status = payload.status
        if payload.status == "Applied" and app.applied_at is None:
            app.applied_at = utc_now()
        app_repo.add_event(
            application_id=app.id,
            event_type="status_updated",
            title=f"Status changed: {old_status} -> {payload.status}",
            notes=payload.status_note,
        )

    email_repo.add_audit_record(
        user_id=app.user_id,
        entity_type="application",
        entity_id=app.id,
        action="application_updated",
        metadata={"old_status": old_status, "new_status": app.status},
    )
    db.commit()
    return serialize_application_detail(app_repo.get_by_id(app.id) or app)


def add_manual_recruitment_event(
    db: Session, application_id: str, payload: ManualEventCreateRequest
) -> ApplicationDetailOut:
    app_repo = ApplicationRepository(db)
    app = app_repo.get_by_id(application_id)
    if app is None:
        raise ValueError("Application not found.")

    if payload.round_number and payload.round_number > app.current_round:
        app.current_round = payload.round_number
    if payload.new_status:
        app.status = payload.new_status
        if payload.new_status == "Applied" and app.applied_at is None:
            app.applied_at = utc_now()

    app_repo.add_event(
        application_id=app.id,
        event_type=payload.event_type,
        title=payload.title,
        event_at=payload.event_at or utc_now(),
        round_number=payload.round_number,
        notes=payload.notes,
        metadata={"manual": True},
    )
    db.commit()
    return serialize_application_detail(app_repo.get_by_id(app.id) or app)


def sync_email_application_associations(db: Session) -> AssociationSyncResponse:
    """Run confidence-based email-to-application linking across extracted recruitment emails."""
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    user = job_repo.get_or_create_default_user()

    apps = app_repo.list_all_for_user(user.id)
    candidates_in = [
        ApplicationCandidateInput(
            application_id=a.id,
            company_name=a.company_name,
            role_title=a.role_title,
            external_job_ref=a.external_job_ref,
            application_reference=a.application_reference,
            known_recruiter_emails=[
                assoc.email.sender_email
                for assoc in a.email_associations
                if assoc.confirmation_status in ("auto_linked", "confirmed")
                and assoc.email
                and assoc.email.sender_email
            ],
        )
        for a in apps
    ]

    extractions = list(
        db.execute(
            select(ExtractionRecord)
            .options(joinedload(ExtractionRecord.email))
            .order_by(ExtractionRecord.created_at.asc())
        )
        .scalars()
        .all()
    )

    evaluated = auto_linked = needs_confirmation = unlinked = 0

    for ext in extractions:
        if not ext.email:
            continue
        existing_assoc = app_repo.get_association_by_email_id(ext.email_id)
        if existing_assoc and existing_assoc.confirmation_status in ("confirmed", "rejected"):
            continue

        evaluated += 1
        eff = dict(ext.extracted_fields_json or {})
        if ext.corrected_fields_json:
            eff.update(ext.corrected_fields_json)

        # Check thread continuity from other emails in the same thread
        thread_app_id: Optional[str] = None
        if ext.email.thread_id:
            peer_assoc = db.execute(
                select(EmailApplicationAssociation)
                .join(Email, EmailApplicationAssociation.email_id == Email.id)
                .where(
                    Email.thread_id == ext.email.thread_id,
                    EmailApplicationAssociation.confirmation_status.in_(
                        ("auto_linked", "confirmed")
                    ),
                    EmailApplicationAssociation.application_id.isnot(None),
                )
            ).scalars().first()
            if peer_assoc:
                thread_app_id = peer_assoc.application_id

        recruiter_email = (eff.get("recruiter_contact") or {}).get("email") or ext.email.sender_email
        decision = score_email_to_applications(
            EmailLinkInput(
                email_id=ext.email_id,
                company_name=eff.get("company_name"),
                job_role=eff.get("job_role"),
                job_id=eff.get("job_id"),
                application_reference=eff.get("application_reference"),
                recruiter_email=recruiter_email,
                thread_linked_application_id=thread_app_id,
            ),
            candidates_in,
        )

        cand_dicts = [
            {
                "application_id": c.application_id,
                "company_name": c.company_name,
                "role_title": c.role_title,
                "score": c.score,
                "reasons": c.reasons,
            }
            for c in decision.candidates
        ]

        app_repo.upsert_association(
            email_id=ext.email_id,
            application_id=decision.matched_application_id,
            confidence_score=decision.confidence_score,
            confirmation_status=decision.status,
            match_reasons=decision.reasons,
            candidates=cand_dicts,
        )

        if decision.status == "auto_linked" and decision.matched_application_id:
            auto_linked += 1
            matched_app = app_repo.get_by_id(decision.matched_application_id)
            if matched_app:
                _apply_extraction_to_application_timeline(app_repo, matched_app, ext)
        elif decision.status == "needs_confirmation":
            needs_confirmation += 1
        else:
            unlinked += 1

    db.commit()
    return AssociationSyncResponse(
        evaluated=evaluated,
        auto_linked=auto_linked,
        needs_confirmation=needs_confirmation,
        unlinked=unlinked,
    )


def list_pending_associations(db: Session) -> List[PendingAssociationOut]:
    rows = list(
        db.execute(
            select(EmailApplicationAssociation)
            .options(joinedload(EmailApplicationAssociation.email))
            .where(
                EmailApplicationAssociation.confirmation_status.in_(
                    ("needs_confirmation", "unlinked")
                )
            )
            .order_by(EmailApplicationAssociation.updated_at.desc())
        )
        .scalars()
        .all()
    )

    ext_repo = ExtractionRepository(db)
    results: List[PendingAssociationOut] = []
    for assoc in rows:
        if not assoc.email:
            continue
        ext = ext_repo.get_by_email_id(assoc.email_id)
        eff: Dict[str, Any] = {}
        if ext:
            eff = dict(ext.extracted_fields_json or {})
            if ext.corrected_fields_json:
                eff.update(ext.corrected_fields_json)
        results.append(
            PendingAssociationOut(
                association_id=assoc.id,
                email_id=assoc.email_id,
                email_subject=assoc.email.subject,
                email_sender=assoc.email.sender,
                email_received_at=assoc.email.received_at,
                recruitment_intent=ext.recruitment_intent if ext else None,
                recruitment_stage=ext.recruitment_stage if ext else None,
                extracted_company=eff.get("company_name"),
                extracted_role=eff.get("job_role"),
                extracted_job_id=eff.get("job_id"),
                confirmation_status=assoc.confirmation_status,
                confidence_score=assoc.confidence_score,
                match_reasons=assoc.match_reasons_json or [],
                candidates=assoc.candidate_application_ids_json or [],
            )
        )
    return results


def resolve_association(
    db: Session, association_id: str, payload: ResolveAssociationRequest
) -> Dict[str, Any]:
    app_repo = ApplicationRepository(db)
    ext_repo = ExtractionRepository(db)
    assoc = app_repo.get_association_by_id(association_id)
    if assoc is None:
        raise ValueError("Association record not found.")

    if payload.action == "reject":
        assoc.application_id = None
        assoc.confirmation_status = "rejected"
        db.commit()
        return {"status": "rejected", "association_id": assoc.id}

    ext = ext_repo.get_by_email_id(assoc.email_id)

    if payload.action == "link_existing":
        if not payload.application_id:
            raise ValueError("application_id is required when action is 'link_existing'.")
        app = app_repo.get_by_id(payload.application_id)
        if app is None:
            raise ValueError("Target application not found.")
        assoc.application_id = app.id
        assoc.confirmation_status = "confirmed"
        assoc.confidence_score = 1.0
        assoc.match_reasons_json = ["User confirmed association"]
        if ext is not None:
            _apply_extraction_to_application_timeline(app_repo, app, ext)
        db.commit()
        return {"status": "confirmed", "application_id": app.id}

    # create_application
    if ext is None:
        raise ValueError("Extraction record not found for email.")
    created = create_user_confirmed_application(
        db,
        ApplicationCreateRequest(
            extraction_record_id=ext.id,
            company_name=payload.company_name,
            role_title=payload.role_title,
            status=payload.initial_status,
        ),
    )
    return {"status": "created_and_linked", "application_id": created.id}


def list_paginated_applications(
    db: Session,
    *,
    status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedApplicationsOut:
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    user = job_repo.get_or_create_default_user()
    rows, total = app_repo.list_paginated(
        user_id=user.id, status=status, search=search, page=page, page_size=page_size
    )
    items = [serialize_application_summary(a) for a in rows]
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedApplicationsOut(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


def get_unified_timeline(db: Session, limit: int = 100) -> List[UnifiedTimelineItemOut]:
    job_repo = JobRepository(db)
    app_repo = ApplicationRepository(db)
    user = job_repo.get_or_create_default_user()
    rows = app_repo.list_timeline_events(user.id, limit=limit)
    return [
        UnifiedTimelineItemOut(
            event_id=ev.id,
            application_id=app.id,
            company_name=app.company_name,
            role_title=app.role_title,
            application_status=app.status,
            event_type=ev.event_type,
            title=ev.title,
            event_at=ev.event_at,
            round_number=ev.round_number,
            source_email_id=ev.source_email_id,
            notes=ev.notes,
        )
        for ev, app in rows
    ]

