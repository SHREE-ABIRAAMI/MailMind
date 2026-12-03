"""Repository layer for user profiles, skills, and persisted job match evaluations."""

from typing import List, Optional, Tuple

from sqlalchemy import delete, desc, select
from sqlalchemy.orm import Session, joinedload

from app.ml.job_matching.matcher import JobMatchEvaluation
from app.models.base import utc_now
from app.models.job_models import JobListing, JobSkill
from app.models.matching_models import JobMatchingResult, UserProfile, UserSkill


class MatchingRepository:
    """Handles persistence for candidate profiles, skills, and job match scores."""

    def __init__(self, db: Session):
        self.db = db

    def get_or_create_profile(self, user_id: str) -> UserProfile:
        profile = self.db.execute(
            select(UserProfile).where(UserProfile.user_id == user_id)
        ).scalar_one_or_none()
        if profile is None:
            profile = UserProfile(user_id=user_id)
            self.db.add(profile)
            self.db.commit()
            self.db.refresh(profile)
        return profile

    def get_user_skills(self, user_id: str) -> List[UserSkill]:
        return list(
            self.db.execute(
                select(UserSkill)
                .where(UserSkill.user_id == user_id)
                .order_by(UserSkill.skill_name.asc())
            )
            .scalars()
            .all()
        )

    def replace_user_skills(
        self, user_id: str, skills: List[Tuple[str, str, Optional[float]]]
    ) -> List[UserSkill]:
        self.db.execute(delete(UserSkill).where(UserSkill.user_id == user_id))
        seen: set[str] = set()
        created: List[UserSkill] = []
        for name, proficiency, years in skills:
            cleaned = name.strip()
            if not cleaned or cleaned.lower() in seen:
                continue
            seen.add(cleaned.lower())
            row = UserSkill(
                user_id=user_id,
                skill_name=cleaned[:120],
                proficiency=proficiency or "intermediate",
                years_used=years,
            )
            self.db.add(row)
            created.append(row)
        self.db.flush()
        return created

    def sync_job_skill_requirements(
        self, job_listing_id: str, required_skills: List[str], preferred_skills: List[str]
    ) -> None:
        existing = {
            s.skill_name.lower(): s
            for s in self.db.execute(
                select(JobSkill).where(JobSkill.job_listing_id == job_listing_id)
            )
            .scalars()
            .all()
        }
        for name in required_skills:
            row = existing.get(name.lower())
            if row:
                row.is_required = True
            else:
                self.db.add(
                    JobSkill(job_listing_id=job_listing_id, skill_name=name[:120], is_required=True)
                )
        for name in preferred_skills:
            row = existing.get(name.lower())
            if row:
                row.is_required = False
            else:
                self.db.add(
                    JobSkill(
                        job_listing_id=job_listing_id, skill_name=name[:120], is_required=False
                    )
                )

    def upsert_match_result(
        self, user_id: str, eval_res: JobMatchEvaluation
    ) -> JobMatchingResult:
        existing = self.db.execute(
            select(JobMatchingResult).where(
                JobMatchingResult.user_id == user_id,
                JobMatchingResult.job_listing_id == eval_res.job_id,
            )
        ).scalar_one_or_none()
        now = utc_now()
        if existing is None:
            existing = JobMatchingResult(
                user_id=user_id,
                job_listing_id=eval_res.job_id,
                overall_score=eval_res.overall_score,
                skill_score=eval_res.skill_score,
                role_similarity_score=eval_res.role_similarity_score,
                experience_score=eval_res.experience_score,
                location_score=eval_res.location_score,
                qualification_score=eval_res.qualification_score,
                matched_skills_json=eval_res.matched_skills,
                missing_required_skills_json=eval_res.missing_required_skills,
                missing_preferred_skills_json=eval_res.missing_preferred_skills,
                factor_breakdown_json=eval_res.factor_breakdown,
                explanation_text=eval_res.explanation_text,
                computed_at=now,
            )
            self.db.add(existing)
        else:
            existing.overall_score = eval_res.overall_score
            existing.skill_score = eval_res.skill_score
            existing.role_similarity_score = eval_res.role_similarity_score
            existing.experience_score = eval_res.experience_score
            existing.location_score = eval_res.location_score
            existing.qualification_score = eval_res.qualification_score
            existing.matched_skills_json = eval_res.matched_skills
            existing.missing_required_skills_json = eval_res.missing_required_skills
            existing.missing_preferred_skills_json = eval_res.missing_preferred_skills
            existing.factor_breakdown_json = eval_res.factor_breakdown
            existing.explanation_text = eval_res.explanation_text
            existing.computed_at = now
        self.db.flush()
        return existing

    def list_ranked_matches(
        self,
        *,
        user_id: str,
        min_score: float = 0.0,
        work_mode: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[JobMatchingResult], int]:
        stmt = (
            select(JobMatchingResult)
            .join(JobListing, JobMatchingResult.job_listing_id == JobListing.id)
            .options(
                joinedload(JobMatchingResult.job_listing).joinedload(JobListing.primary_source)
            )
            .where(
                JobMatchingResult.user_id == user_id,
                JobMatchingResult.overall_score >= min_score,
                JobListing.availability_status != "expired",
            )
            .order_by(desc(JobMatchingResult.overall_score))
        )

        if work_mode:
            stmt = stmt.where(JobListing.work_mode == work_mode.lower())
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                JobListing.title.ilike(term)
                | JobListing.company_name.ilike(term)
                | JobListing.description_text.ilike(term)
            )

        rows = list(self.db.execute(stmt).unique().scalars().all())
        total = len(rows)
        offset = max(page - 1, 0) * page_size
        return rows[offset : offset + page_size], total

