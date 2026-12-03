"""Repository layer for job sources, deduplicated listings, skills, preferences, and sync logs."""

from datetime import datetime, timezone
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

from rapidfuzz import fuzz
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, joinedload

from app.integrations.job_sources.base import NormalizedJobRecord, canonicalize_url
from app.models.base import utc_now
from app.models.email_models import User
from app.models.job_models import (
    JobListing,
    JobListingSource,
    JobSkill,
    JobSource,
    JobSyncLog,
    UserJobPreference,
)

_CORP_SUFFIX_RE = re.compile(
    r"\b(inc\.?|llc|ltd\.?|limited|pvt\.?|private|corp\.?|corporation|gmbh|co\.?|technologies|tech)\b",
    re.IGNORECASE,
)
_SPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")
_LEVEL_TOKENS = ("intern", "internship", "junior", "jr", "entry", "senior", "sr", "staff", "principal", "lead", "architect", "manager", "director", "i", "ii", "iii")


def normalize_company_name(name: str) -> str:
    cleaned = _CORP_SUFFIX_RE.sub(" ", name or "")
    cleaned = _PUNCT_RE.sub(" ", cleaned.lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def normalize_job_title(title: str) -> str:
    cleaned = _PUNCT_RE.sub(" ", (title or "").lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def normalize_location_text(location: str) -> str:
    cleaned = _PUNCT_RE.sub(" ", (location or "").lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def compute_job_fingerprint(norm_company: str, norm_title: str) -> str:
    raw = f"{norm_company}::{norm_title}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _extract_level_markers(norm_title: str) -> set[str]:
    tokens = set(norm_title.split())
    markers = set()
    for tok in _LEVEL_TOKENS:
        if tok in tokens:
            if tok == "jr":
                markers.add("junior")
            elif tok == "sr":
                markers.add("senior")
            elif tok == "internship":
                markers.add("intern")
            else:
                markers.add(tok)
    return markers


def _locations_compatible(loc_a: str, work_mode_a: str, loc_b: str, work_mode_b: str) -> bool:
    if work_mode_a == "remote" and work_mode_b == "remote":
        return True
    if not loc_a or not loc_b:
        return True
    la, lb = loc_a.lower(), loc_b.lower()
    if any(w in la for w in ("worldwide", "anywhere", "remote")) and any(
        w in lb for w in ("worldwide", "anywhere", "remote")
    ):
        return True
    if la == lb or la in lb or lb in la:
        return True
    return fuzz.token_set_ratio(la, lb) >= 80


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class JobRepository:
    """Encapsulates persistence, deduplication, and search queries for Phase 2."""

    def __init__(self, db: Session):
        self.db = db

    def get_all_sources(self) -> List[JobSource]:
        return list(self.db.execute(select(JobSource).order_by(JobSource.id.asc())).scalars().all())

    def get_source_by_slug(self, slug: str) -> Optional[JobSource]:
        return self.db.execute(
            select(JobSource).where(JobSource.slug == slug.lower())
        ).scalar_one_or_none()

    def get_or_create_default_user(self) -> User:
        user = self.db.execute(select(User).order_by(User.created_at.asc())).scalars().first()
        if user is None:
            user = User(email="local@mailmind.app", full_name="MailMind User", timezone="UTC")
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        return user

    def get_or_create_preferences(self, user_id: str) -> UserJobPreference:
        pref = self.db.execute(
            select(UserJobPreference).where(UserJobPreference.user_id == user_id)
        ).scalar_one_or_none()
        if pref is None:
            pref = UserJobPreference(user_id=user_id)
            self.db.add(pref)
            self.db.commit()
            self.db.refresh(pref)
        return pref

    def update_preferences(
        self,
        user_id: str,
        *,
        target_roles: List[str],
        preferred_skills: List[str],
        experience_level: str,
        preferred_locations: List[str],
        work_modes: List[str],
        employment_types: List[str],
        min_salary: Optional[float],
        salary_currency: str,
        auto_sync_enabled: bool,
    ) -> UserJobPreference:
        pref = self.get_or_create_preferences(user_id)
        pref.target_roles_json = [r.strip() for r in target_roles if r.strip()]
        pref.preferred_skills_json = [s.strip() for s in preferred_skills if s.strip()]
        pref.experience_level = experience_level.strip() or "any"
        pref.preferred_locations_json = [l.strip() for l in preferred_locations if l.strip()]
        pref.work_modes_json = [w.strip().lower() for w in work_modes if w.strip()]
        pref.employment_types_json = [e.strip().lower() for e in employment_types if e.strip()]
        pref.min_salary = min_salary
        pref.salary_currency = salary_currency.strip().upper() or "INR"
        pref.auto_sync_enabled = auto_sync_enabled
        self.db.commit()
        self.db.refresh(pref)
        return pref

    def _find_duplicate_listing(
        self,
        *,
        source_id: int,
        external_job_id: str,
        canonical_url: str,
        norm_company: str,
        norm_title: str,
        norm_location: str,
        work_mode: str,
        description_text: str,
    ) -> Tuple[Optional[JobListing], bool]:
        """Return (existing_listing, already_linked_for_this_source)."""
        # 1. Exact provider + external ID
        src_rec = self.db.execute(
            select(JobListingSource)
            .options(joinedload(JobListingSource.job_listing))
            .where(
                JobListingSource.source_id == source_id,
                JobListingSource.external_job_id == external_job_id,
            )
        ).scalar_one_or_none()
        if src_rec is not None:
            return src_rec.job_listing, True

        # 2. Exact canonical URL across sources
        if canonical_url:
            by_url = self.db.execute(
                select(JobListing).where(JobListing.canonical_url == canonical_url)
            ).scalars().first()
            if by_url is not None:
                return by_url, False

        # 3. Cross-provider composite fuzzy match within company
        if norm_company and norm_title:
            candidates = list(
                self.db.execute(
                    select(JobListing).where(
                        JobListing.normalized_company == norm_company
                    )
                ).scalars().all()
            )
            incoming_levels = _extract_level_markers(norm_title)
            for cand in candidates:
                cand_levels = _extract_level_markers(cand.normalized_title)
                if incoming_levels and cand_levels and incoming_levels != cand_levels:
                    continue

                title_score = fuzz.token_sort_ratio(norm_title, cand.normalized_title)
                if title_score < 88:
                    continue

                if not _locations_compatible(
                    norm_location, work_mode, cand.normalized_location, cand.work_mode
                ):
                    continue

                if (
                    title_score < 95
                    and len(description_text) > 80
                    and len(cand.description_text) > 80
                ):
                    desc_score = fuzz.token_set_ratio(
                        description_text[:1200].lower(),
                        cand.description_text[:1200].lower(),
                    )
                    if desc_score < 65:
                        continue

                return cand, False

        return None, False

    def upsert_normalized_job(
        self,
        source: JobSource,
        record: NormalizedJobRecord,
    ) -> Tuple[JobListing, bool, bool]:
        """Persist or deduplicate a normalized job. Returns (listing, is_new, was_deduplicated)."""
        now = utc_now()
        canonical_url = canonicalize_url(record.original_url)
        norm_company = normalize_company_name(record.company_name)
        norm_title = normalize_job_title(record.title)
        norm_location = normalize_location_text(record.location)
        fingerprint = compute_job_fingerprint(norm_company, norm_title)

        expires_utc = _ensure_utc(record.expires_at)
        initial_availability = (
            "expired" if (expires_utc and expires_utc < now) else "active"
        )

        existing, already_linked = self._find_duplicate_listing(
            source_id=source.id,
            external_job_id=record.external_job_id,
            canonical_url=canonical_url,
            norm_company=norm_company,
            norm_title=norm_title,
            norm_location=norm_location,
            work_mode=record.work_mode,
            description_text=record.description_text,
        )

        if existing is not None:
            existing.last_verified_at = now
            if record.source_updated_at:
                existing.source_updated_at = record.source_updated_at
            if expires_utc:
                existing.expires_at = expires_utc
            if expires_utc and expires_utc < now:
                existing.availability_status = "expired"
            elif existing.availability_status == "unverified":
                existing.availability_status = "active"

            if already_linked:
                src_link = self.db.execute(
                    select(JobListingSource).where(
                        JobListingSource.source_id == source.id,
                        JobListingSource.external_job_id == record.external_job_id,
                    )
                ).scalar_one()
                src_link.last_seen_at = now
                self.db.flush()
                return existing, False, False

            # Same job discovered on a different provider -> preserve source link
            new_link = JobListingSource(
                job_listing_id=existing.id,
                source_id=source.id,
                external_job_id=record.external_job_id,
                original_url=record.original_url,
                canonical_url=canonical_url,
                source_published_at=record.published_at,
                last_seen_at=now,
                raw_payload_json=record.raw_payload,
            )
            self.db.add(new_link)
            self._merge_skills(existing, record.skills)
            self.db.flush()
            return existing, False, True

        # Brand new canonical listing
        listing = JobListing(
            primary_source_id=source.id,
            external_job_id=record.external_job_id,
            title=record.title[:500],
            normalized_title=norm_title[:500],
            company_name=record.company_name[:255],
            normalized_company=norm_company[:255],
            location=record.location[:255],
            normalized_location=norm_location[:255],
            work_mode=record.work_mode,
            employment_type=record.employment_type,
            experience_level=record.experience_level,
            salary_text=record.salary_text[:255] if record.salary_text else None,
            salary_min=record.salary_min,
            salary_max=record.salary_max,
            salary_currency=record.salary_currency,
            description_text=record.description_text,
            description_html_sanitized=record.description_html_sanitized,
            original_url=record.original_url[:1000],
            canonical_url=canonical_url[:1000],
            fingerprint=fingerprint,
            published_at=record.published_at,
            source_updated_at=record.source_updated_at,
            expires_at=expires_utc,
            first_discovered_at=now,
            last_verified_at=now,
            availability_status=initial_availability,
            raw_metadata_json=record.raw_payload,
        )
        self.db.add(listing)
        self.db.flush()

        self.db.add(
            JobListingSource(
                job_listing_id=listing.id,
                source_id=source.id,
                external_job_id=record.external_job_id,
                original_url=record.original_url[:1000],
                canonical_url=canonical_url[:1000],
                source_published_at=record.published_at,
                last_seen_at=now,
                raw_payload_json=record.raw_payload,
            )
        )
        self._merge_skills(listing, record.skills)
        self.db.flush()
        return listing, True, False

    def _merge_skills(self, listing: JobListing, skills: List[str]) -> None:
        existing_rows = self.db.execute(
            select(JobSkill.skill_name).where(JobSkill.job_listing_id == listing.id)
        ).scalars().all()
        existing_names = {name.lower() for name in existing_rows}
        for raw_skill in skills:
            cleaned = raw_skill.strip()
            if not cleaned or cleaned.lower() in existing_names:
                continue
            existing_names.add(cleaned.lower())
            self.db.add(
                JobSkill(
                    job_listing_id=listing.id,
                    skill_name=cleaned[:120],
                    is_required=True,
                )
            )

    def list_jobs(
        self,
        *,
        search: Optional[str] = None,
        location: Optional[str] = None,
        work_mode: Optional[str] = None,
        employment_type: Optional[str] = None,
        source_slug: Optional[str] = None,
        availability_status: Optional[str] = None,
        skill: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[JobListing], int]:
        stmt = (
            select(JobListing)
            .options(
                joinedload(JobListing.primary_source),
                joinedload(JobListing.source_records).joinedload(JobListingSource.source),
                joinedload(JobListing.skills),
            )
            .order_by(desc(JobListing.published_at), desc(JobListing.first_discovered_at))
        )

        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    JobListing.title.ilike(term),
                    JobListing.company_name.ilike(term),
                    JobListing.description_text.ilike(term),
                )
            )
        if location:
            loc_term = f"%{location.strip()}%"
            stmt = stmt.where(JobListing.location.ilike(loc_term))
        if work_mode:
            stmt = stmt.where(JobListing.work_mode == work_mode.lower())
        if employment_type:
            stmt = stmt.where(JobListing.employment_type == employment_type.lower())
        if availability_status:
            stmt = stmt.where(JobListing.availability_status == availability_status.lower())

        rows = list(self.db.execute(stmt).unique().scalars().all())

        if source_slug:
            target = source_slug.lower()
            rows = [
                job
                for job in rows
                if any(sr.source.slug == target for sr in job.source_records)
            ]

        if skill:
            target_skill = skill.strip().lower()
            rows = [
                job
                for job in rows
                if any(target_skill in s.skill_name.lower() for s in job.skills)
            ]

        total = len(rows)
        offset = max(page - 1, 0) * page_size
        return rows[offset : offset + page_size], total

    def get_job_by_id(self, job_id: str) -> Optional[JobListing]:
        return self.db.execute(
            select(JobListing)
            .options(
                joinedload(JobListing.primary_source),
                joinedload(JobListing.source_records).joinedload(JobListingSource.source),
                joinedload(JobListing.skills),
            )
            .where(JobListing.id == job_id)
        ).unique().scalar_one_or_none()

    def create_job_sync_log(
        self,
        *,
        source_id: Optional[int],
        trigger_type: str,
        query_params: Dict[str, Any],
    ) -> JobSyncLog:
        log = JobSyncLog(
            source_id=source_id,
            trigger_type=trigger_type,
            query_params_json=query_params,
            status="running",
            started_at=utc_now(),
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def finish_job_sync_log(
        self,
        log: JobSyncLog,
        *,
        status: str,
        listings_fetched: int,
        listings_new: int,
        listings_deduplicated: int,
        error_summary: Optional[str] = None,
    ) -> JobSyncLog:
        log.status = status
        log.listings_fetched = listings_fetched
        log.listings_new = listings_new
        log.listings_deduplicated = listings_deduplicated
        log.error_summary = error_summary
        log.completed_at = utc_now()
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_job_sync_logs(self, limit: int = 20) -> List[JobSyncLog]:
        return list(
            self.db.execute(
                select(JobSyncLog).order_by(desc(JobSyncLog.started_at)).limit(limit)
            )
            .scalars()
            .all()
        )
