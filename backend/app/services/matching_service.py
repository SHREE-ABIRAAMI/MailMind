"""Service orchestration for candidate profiles, JD analysis, and explainable ranking."""

import math
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.ml.job_matching.jd_analyzer import analyze_job_description
from app.ml.job_matching.matcher import (
    CandidateProfileInput,
    JobListingInput,
    rank_jobs_for_profile,
)
from app.models.base import utc_now
from app.models.job_models import JobListing
from app.models.matching_models import JobMatchingResult
from app.repositories.job_repository import JobRepository
from app.repositories.matching_repository import MatchingRepository
from app.schemas.matching_schemas import (
    JobAnalysisOut,
    JobRecommendationOut,
    PaginatedRecommendationsOut,
    RecomputeMatchesResponse,
    UserProfileOut,
    UserProfileUpdate,
    UserSkillItem,
)

SCORING_DISCLAIMER = (
    "Relevance scores reflect profile-to-listing alignment based on skills, role similarity, "
    "experience, location, and qualifications. They do not represent hiring or selection probability."
)


def get_full_user_profile(db: Session) -> UserProfileOut:
    job_repo = JobRepository(db)
    match_repo = MatchingRepository(db)
    user = job_repo.get_or_create_default_user()
    profile = match_repo.get_or_create_profile(user.id)
    prefs = job_repo.get_or_create_preferences(user.id)
    skills = match_repo.get_user_skills(user.id)

    # Fallback: if UserSkill table is empty but preferred_skills exist, expose them seamlessly
    skill_items = [
        UserSkillItem(
            skill_name=s.skill_name,
            proficiency=s.proficiency,
            years_used=s.years_used,
        )
        for s in skills
    ]
    if not skill_items and prefs.preferred_skills_json:
        skill_items = [
            UserSkillItem(skill_name=name, proficiency="intermediate")
            for name in prefs.preferred_skills_json
        ]

    return UserProfileOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        headline=profile.headline,
        bio_summary=profile.bio_summary,
        competencies=profile.competencies_json or [],
        experience_years=profile.experience_years,
        experience_level=profile.experience_level,
        work_history_summary=profile.work_history_summary,
        education_level=profile.education_level,
        education_field=profile.education_field,
        graduation_year=profile.graduation_year,
        certifications=profile.certifications_json or [],
        additional_qualifications=profile.additional_qualifications,
        skills=skill_items,
        target_roles=prefs.target_roles_json or [],
        preferred_locations=prefs.preferred_locations_json or [],
        work_modes=prefs.work_modes_json or [],
        employment_types=prefs.employment_types_json or [],
        updated_at=profile.updated_at,
    )


def save_full_user_profile(db: Session, payload: UserProfileUpdate) -> UserProfileOut:
    job_repo = JobRepository(db)
    match_repo = MatchingRepository(db)
    user = job_repo.get_or_create_default_user()
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip() or None

    profile = match_repo.get_or_create_profile(user.id)
    profile.headline = payload.headline.strip()
    profile.bio_summary = payload.bio_summary.strip()
    profile.competencies_json = [c.strip() for c in payload.competencies if c.strip()]
    profile.experience_years = payload.experience_years
    profile.experience_level = payload.experience_level.strip() or "entry"
    profile.work_history_summary = payload.work_history_summary.strip()
    profile.education_level = payload.education_level.strip() or "bachelor"
    profile.education_field = payload.education_field.strip()
    profile.graduation_year = payload.graduation_year
    profile.certifications_json = [c.strip() for c in payload.certifications if c.strip()]
    profile.additional_qualifications = payload.additional_qualifications.strip()

    skill_tuples = [
        (s.skill_name, s.proficiency, s.years_used) for s in payload.skills
    ]
    match_repo.replace_user_skills(user.id, skill_tuples)

    # Sync shared preference fields cleanly
    prefs = job_repo.get_or_create_preferences(user.id)
    prefs.target_roles_json = [r.strip() for r in payload.target_roles if r.strip()]
    prefs.preferred_locations_json = [l.strip() for l in payload.preferred_locations if l.strip()]
    prefs.work_modes_json = [w.strip().lower() for w in payload.work_modes if w.strip()]
    prefs.employment_types_json = [e.strip().lower() for e in payload.employment_types if e.strip()]
    prefs.experience_level = profile.experience_level
    if payload.skills:
        prefs.preferred_skills_json = [s.skill_name.strip() for s in payload.skills if s.skill_name.strip()]

    db.commit()
    return get_full_user_profile(db)


def recompute_all_job_matches(db: Session) -> RecomputeMatchesResponse:
    job_repo = JobRepository(db)
    match_repo = MatchingRepository(db)
    user = job_repo.get_or_create_default_user()
    profile_out = get_full_user_profile(db)

    active_jobs = list(
        db.execute(
            select(JobListing)
            .options(joinedload(JobListing.skills), joinedload(JobListing.primary_source))
            .where(JobListing.availability_status != "expired")
        )
        .unique()
        .scalars()
        .all()
    )

    if not active_jobs:
        return RecomputeMatchesResponse(jobs_analyzed=0, top_score=None, computed_at=utc_now())

    candidate_input = CandidateProfileInput(
        skills=[s.skill_name for s in profile_out.skills],
        competencies=profile_out.competencies,
        headline=profile_out.headline,
        bio_summary=profile_out.bio_summary,
        work_history_summary=profile_out.work_history_summary,
        experience_years=profile_out.experience_years,
        experience_level=profile_out.experience_level,
        education_level=profile_out.education_level,
        education_field=profile_out.education_field,
        target_roles=profile_out.target_roles,
        preferred_locations=profile_out.preferred_locations,
        work_modes=profile_out.work_modes,
        employment_types=profile_out.employment_types,
    )

    job_inputs = [
        JobListingInput(
            job_id=j.id,
            title=j.title,
            company_name=j.company_name,
            location=j.location,
            work_mode=j.work_mode,
            employment_type=j.employment_type,
            experience_level=j.experience_level,
            description_text=j.description_text,
            skills=[s.skill_name for s in j.skills],
        )
        for j in active_jobs
    ]

    evaluations = rank_jobs_for_profile(candidate_input, job_inputs)
    for ev in evaluations:
        match_repo.sync_job_skill_requirements(
            ev.job_id,
            ev.analyzed_jd.required_skills,
            ev.analyzed_jd.preferred_skills,
        )
        match_repo.upsert_match_result(user.id, ev)

    db.commit()
    return RecomputeMatchesResponse(
        jobs_analyzed=len(evaluations),
        top_score=evaluations[0].overall_score if evaluations else None,
        computed_at=utc_now(),
    )


def list_recommended_jobs(
    db: Session,
    *,
    min_score: float = 0.0,
    work_mode: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedRecommendationsOut:
    job_repo = JobRepository(db)
    match_repo = MatchingRepository(db)
    user = job_repo.get_or_create_default_user()

    active_job_count = int(
        db.execute(
            select(func.count(JobListing.id)).where(JobListing.availability_status != "expired")
        ).scalar_one()
    )
    matched_count = int(
        db.execute(
            select(func.count(JobMatchingResult.id)).where(JobMatchingResult.user_id == user.id)
        ).scalar_one()
    )
    if active_job_count > 0 and matched_count < active_job_count:
        recompute_all_job_matches(db)

    rows, total = match_repo.list_ranked_matches(
        user_id=user.id,
        min_score=min_score,
        work_mode=work_mode,
        search=search,
        page=page,
        page_size=page_size,
    )

    items: List[JobRecommendationOut] = []
    for row in rows:
        job = row.job_listing
        items.append(
            JobRecommendationOut(
                job_id=job.id,
                title=job.title,
                company_name=job.company_name,
                location=job.location,
                work_mode=job.work_mode,
                employment_type=job.employment_type,
                experience_level=job.experience_level,
                salary_text=job.salary_text,
                original_url=job.original_url,
                primary_source_name=job.primary_source.name,
                published_at=job.published_at,
                availability_status=job.availability_status,
                overall_score=row.overall_score,
                skill_score=row.skill_score,
                role_similarity_score=row.role_similarity_score,
                experience_score=row.experience_score,
                location_score=row.location_score,
                qualification_score=row.qualification_score,
                matched_skills=row.matched_skills_json or [],
                missing_required_skills=row.missing_required_skills_json or [],
                missing_preferred_skills=row.missing_preferred_skills_json or [],
                factor_breakdown=row.factor_breakdown_json or {},
                explanation_text=row.explanation_text,
                computed_at=row.computed_at,
            )
        )

    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    return PaginatedRecommendationsOut(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        scoring_disclaimer=SCORING_DISCLAIMER,
    )


def analyze_single_job(db: Session, job_id: str) -> JobAnalysisOut:
    repo = JobRepository(db)
    job = repo.get_job_by_id(job_id)
    if job is None:
        raise ValueError("Job listing not found.")
    analyzed = analyze_job_description(
        title=job.title,
        description_text=job.description_text,
        existing_skills=[s.skill_name for s in job.skills],
        existing_experience_level=job.experience_level,
    )
    return JobAnalysisOut(
        job_id=job.id,
        title=job.title,
        required_skills=analyzed.required_skills,
        preferred_skills=analyzed.preferred_skills,
        min_experience_years=analyzed.min_experience_years,
        max_experience_years=analyzed.max_experience_years,
        experience_level=analyzed.experience_level,
        required_education=analyzed.required_education,
        responsibilities=analyzed.responsibilities,
        has_explicit_mandatory_split=analyzed.has_explicit_mandatory_split,
    )

