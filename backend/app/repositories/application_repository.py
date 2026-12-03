"""Repository layer for applications, chronological recruitment events, and email links."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.application_models import (
    Application,
    EmailApplicationAssociation,
    RecruitmentEvent,
)
from app.models.base import utc_now
from app.repositories.job_repository import normalize_company_name, normalize_job_title


class ApplicationRepository:
    """Data-access layer for Phase 5 unified application lifecycle tracking."""

    def __init__(self, db: Session):
        self.db = db

    def find_duplicate_application(
        self,
        *,
        user_id: str,
        job_listing_id: Optional[str],
        company_name: str,
        role_title: str,
        external_job_ref: Optional[str],
    ) -> Optional[Application]:
        if job_listing_id:
            by_job = self.db.execute(
                select(Application).where(
                    Application.user_id == user_id,
                    Application.job_listing_id == job_listing_id,
                )
            ).scalar_one_or_none()
            if by_job is not None:
                return by_job

        norm_comp = normalize_company_name(company_name)
        norm_role = normalize_job_title(role_title)

        if external_job_ref and norm_comp:
            by_ref = self.db.execute(
                select(Application).where(
                    Application.user_id == user_id,
                    Application.normalized_company == norm_comp,
                    Application.external_job_ref == external_job_ref.strip(),
                )
            ).scalar_one_or_none()
            if by_ref is not None:
                return by_ref

        if norm_comp and norm_role:
            return self.db.execute(
                select(Application).where(
                    Application.user_id == user_id,
                    Application.normalized_company == norm_comp,
                    Application.normalized_role == norm_role,
                )
            ).scalar_one_or_none()
        return None

    def create_application(
        self,
        *,
        user_id: str,
        job_listing_id: Optional[str],
        company_name: str,
        role_title: str,
        external_job_ref: Optional[str],
        application_reference: Optional[str],
        location: Optional[str],
        job_url: Optional[str],
        source_type: str,
        status: str,
        notes: str,
        applied_at: Optional[datetime],
    ) -> Application:
        app = Application(
            user_id=user_id,
            job_listing_id=job_listing_id,
            company_name=company_name.strip()[:255],
            normalized_company=normalize_company_name(company_name)[:255],
            role_title=role_title.strip()[:500],
            normalized_role=normalize_job_title(role_title)[:500],
            external_job_ref=external_job_ref.strip()[:128] if external_job_ref else None,
            application_reference=application_reference.strip()[:128] if application_reference else None,
            location=location.strip()[:255] if location else None,
            job_url=job_url.strip()[:1000] if job_url else None,
            source_type=source_type,
            status=status,
            applied_at=applied_at,
            notes=notes,
        )
        self.db.add(app)
        self.db.flush()
        return app

    def get_by_id(self, application_id: str) -> Optional[Application]:
        return self.db.execute(
            select(Application)
            .options(
                joinedload(Application.events),
                joinedload(Application.email_associations).joinedload(
                    EmailApplicationAssociation.email
                ),
            )
            .where(Application.id == application_id)
        ).unique().scalar_one_or_none()

    def list_all_for_user(self, user_id: str) -> List[Application]:
        return list(
            self.db.execute(
                select(Application)
                .options(
                    joinedload(Application.email_associations).joinedload(
                        EmailApplicationAssociation.email
                    )
                )
                .where(Application.user_id == user_id)
                .order_by(desc(Application.updated_at))
            )
            .unique()
            .scalars()
            .all()
        )

    def list_paginated(
        self,
        *,
        user_id: str,
        status: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Application], int]:
        stmt = (
            select(Application)
            .options(
                joinedload(Application.events),
                joinedload(Application.email_associations),
            )
            .where(Application.user_id == user_id)
            .order_by(desc(Application.updated_at))
        )
        if status:
            stmt = stmt.where(Application.status == status)
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Application.company_name.ilike(term),
                    Application.role_title.ilike(term),
                    Application.external_job_ref.ilike(term),
                )
            )
        rows = list(self.db.execute(stmt).unique().scalars().all())
        total = len(rows)
        offset = max(page - 1, 0) * page_size
        return rows[offset : offset + page_size], total

    def add_event(
        self,
        *,
        application_id: str,
        event_type: str,
        title: str,
        event_at: Optional[datetime] = None,
        round_number: Optional[int] = None,
        source_email_id: Optional[str] = None,
        extraction_record_id: Optional[str] = None,
        notes: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[RecruitmentEvent]:
        if source_email_id:
            existing = self.db.execute(
                select(RecruitmentEvent).where(
                    RecruitmentEvent.application_id == application_id,
                    RecruitmentEvent.source_email_id == source_email_id,
                )
            ).scalar_one_or_none()
            if existing is not None:
                return existing

        ev = RecruitmentEvent(
            application_id=application_id,
            event_type=event_type,
            title=title[:255],
            event_at=event_at or utc_now(),
            round_number=round_number,
            source_email_id=source_email_id,
            extraction_record_id=extraction_record_id,
            notes=notes,
            metadata_json=metadata or {},
        )
        self.db.add(ev)
        self.db.flush()
        return ev

    def get_association_by_email_id(
        self, email_id: str
    ) -> Optional[EmailApplicationAssociation]:
        return self.db.execute(
            select(EmailApplicationAssociation)
            .options(joinedload(EmailApplicationAssociation.email))
            .where(EmailApplicationAssociation.email_id == email_id)
        ).scalar_one_or_none()

    def get_association_by_id(
        self, association_id: str
    ) -> Optional[EmailApplicationAssociation]:
        return self.db.execute(
            select(EmailApplicationAssociation)
            .options(joinedload(EmailApplicationAssociation.email))
            .where(EmailApplicationAssociation.id == association_id)
        ).scalar_one_or_none()

    def upsert_association(
        self,
        *,
        email_id: str,
        application_id: Optional[str],
        confidence_score: float,
        confirmation_status: str,
        match_reasons: List[str],
        candidates: List[Dict[str, Any]],
    ) -> EmailApplicationAssociation:
        existing = self.get_association_by_email_id(email_id)
        if existing is None:
            existing = EmailApplicationAssociation(
                email_id=email_id,
                application_id=application_id,
                confidence_score=confidence_score,
                confirmation_status=confirmation_status,
                match_reasons_json=match_reasons,
                candidate_application_ids_json=candidates,
            )
            self.db.add(existing)
        else:
            existing.application_id = application_id
            existing.confidence_score = confidence_score
            existing.confirmation_status = confirmation_status
            existing.match_reasons_json = match_reasons
            existing.candidate_application_ids_json = candidates
        self.db.flush()
        return existing

    def list_timeline_events(
        self, user_id: str, limit: int = 100
    ) -> List[Tuple[RecruitmentEvent, Application]]:
        rows = self.db.execute(
            select(RecruitmentEvent, Application)
            .join(Application, RecruitmentEvent.application_id == Application.id)
            .where(Application.user_id == user_id)
            .order_by(desc(RecruitmentEvent.event_at))
            .limit(limit)
        ).all()
        return [(row[0], row[1]) for row in rows]

