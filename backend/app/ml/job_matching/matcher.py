"""Explainable multi-factor job matching and ranking engine.

Scoring weights (sum = 1.00):
- skill_overlap (0.40): weighted mandatory (1.0) vs preferred (0.5) skill coverage
- role_similarity (0.25): TF-IDF cosine similarity + target role title fuzzy match
- experience_compatibility (0.15): years and seniority level alignment
- location_compatibility (0.10): work mode (remote/hybrid/onsite) + city/country match
- qualification_compatibility (0.10): employment type (0.05) + education threshold (0.05)

Note: Relevance scores quantify profile-to-listing alignment (0-100), NOT hiring probability.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.job_matching.jd_analyzer import (
    EDUCATION_RANK,
    AnalyzedJobDescription,
    analyze_job_description,
    canonicalize_skill,
)

MATCH_WEIGHTS: Dict[str, float] = {
    "skills": 0.40,
    "role_similarity": 0.25,
    "experience": 0.15,
    "location": 0.10,
    "qualifications": 0.10,
}

_EXP_LEVEL_YEARS: Dict[str, float] = {
    "internship": 0.0,
    "entry": 1.0,
    "mid": 3.5,
    "senior": 6.0,
    "lead": 8.0,
}


@dataclass
class CandidateProfileInput:
    skills: List[str] = field(default_factory=list)
    competencies: List[str] = field(default_factory=list)
    headline: str = ""
    bio_summary: str = ""
    work_history_summary: str = ""
    experience_years: float = 0.0
    experience_level: str = "entry"
    education_level: str = "bachelor"
    education_field: str = ""
    target_roles: List[str] = field(default_factory=list)
    preferred_locations: List[str] = field(default_factory=list)
    work_modes: List[str] = field(default_factory=list)
    employment_types: List[str] = field(default_factory=list)


@dataclass
class JobListingInput:
    job_id: str
    title: str
    company_name: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: Optional[str]
    description_text: str
    skills: List[str] = field(default_factory=list)


@dataclass
class JobMatchEvaluation:
    job_id: str
    overall_score: float
    skill_score: float
    role_similarity_score: float
    experience_score: float
    location_score: float
    qualification_score: float
    matched_skills: List[str]
    missing_required_skills: List[str]
    missing_preferred_skills: List[str]
    analyzed_jd: AnalyzedJobDescription
    factor_breakdown: Dict[str, Any]
    explanation_text: str


def _skill_matches(user_skills_canon: List[str], job_skill: str) -> bool:
    target = canonicalize_skill(job_skill).lower()
    for us in user_skills_canon:
        ul = us.lower()
        if ul == target or fuzz.token_sort_ratio(ul, target) >= 92:
            return True
    return False


def _score_skills(
    user_skills: List[str],
    analyzed: AnalyzedJobDescription,
    tfidf_sim: float,
) -> Tuple[float, List[str], List[str], List[str]]:
    user_canon = [canonicalize_skill(s) for s in user_skills if s.strip()]
    matched: List[str] = []
    missing_req: List[str] = []
    missing_pref: List[str] = []

    req_total_weight = 0.0
    earned_weight = 0.0

    for sk in analyzed.required_skills:
        req_total_weight += 1.0
        if _skill_matches(user_canon, sk):
            matched.append(sk)
            earned_weight += 1.0
        else:
            missing_req.append(sk)

    for sk in analyzed.preferred_skills:
        req_total_weight += 0.5
        if _skill_matches(user_canon, sk):
            matched.append(sk)
            earned_weight += 0.5
        else:
            missing_pref.append(sk)

    if req_total_weight == 0.0:
        # When listing has zero recognized skill tokens, scale strictly from text overlap
        return round(min(0.65, tfidf_sim * 1.2), 4), matched, missing_req, missing_pref

    return round(earned_weight / req_total_weight, 4), matched, missing_req, missing_pref


def _score_experience(
    user_years: float,
    user_level: str,
    analyzed: AnalyzedJobDescription,
) -> Tuple[float, str]:
    target_min = analyzed.min_experience_years
    if target_min is None and analyzed.experience_level:
        target_min = _EXP_LEVEL_YEARS.get(analyzed.experience_level)

    if target_min is None:
        return 0.75, "Experience requirement not explicitly specified in listing."

    diff = user_years - target_min
    if diff >= 0:
        if analyzed.max_experience_years and user_years > analyzed.max_experience_years + 3:
            return 0.85, f"Exceeds stated {int(target_min)}-{int(analyzed.max_experience_years)} yrs experience."
        return 1.0, f"Meets experience requirement ({user_years:.1f} yrs vs {target_min:.1f}+ yrs)."
    if diff >= -1.0:
        return 0.70, f"Close to experience requirement ({user_years:.1f} yrs vs {target_min:.1f}+ yrs)."
    if diff >= -2.5:
        return 0.45, f"Below stated experience ({user_years:.1f} yrs vs {target_min:.1f}+ yrs)."
    return 0.20, f"Significantly below stated experience ({user_years:.1f} yrs vs {target_min:.1f}+ yrs)."


def _score_location(
    preferred_locations: List[str],
    preferred_work_modes: List[str],
    job_location: str,
    job_work_mode: str,
) -> Tuple[float, str]:
    mode_ok = True
    if preferred_work_modes:
        if job_work_mode == "unknown":
            mode_ok = True
        else:
            mode_ok = job_work_mode in preferred_work_modes

    loc_ok = True
    job_loc_low = (job_location or "").lower()
    if preferred_locations:
        is_global_remote = job_work_mode == "remote" and any(
            w in job_loc_low for w in ("worldwide", "anywhere", "global", "remote")
        )
        if is_global_remote and (not preferred_work_modes or "remote" in preferred_work_modes):
            loc_ok = True
        else:
            loc_ok = any(
                pref.lower() in job_loc_low or fuzz.token_set_ratio(pref.lower(), job_loc_low) >= 80
                for pref in preferred_locations
            )

    if mode_ok and loc_ok:
        return 1.0, f"Matches location/work-mode preferences ({job_location or job_work_mode})."
    if mode_ok or loc_ok:
        return 0.55, f"Partial location/work-mode fit ({job_location or 'unspecified'}, {job_work_mode})."
    return 0.15, f"Location/work-mode mismatch ({job_location or 'unspecified'}, {job_work_mode})."


def _score_qualifications(
    user_emp_types: List[str],
    user_education: str,
    job_emp_type: str,
    analyzed: AnalyzedJobDescription,
) -> Tuple[float, str]:
    emp_score = 1.0
    if user_emp_types and job_emp_type != "unknown":
        emp_score = 1.0 if job_emp_type in user_emp_types else 0.25

    edu_score = 0.85
    note_parts: List[str] = []
    if analyzed.required_education:
        user_rank = EDUCATION_RANK.get(user_education.lower(), 3)
        req_rank = EDUCATION_RANK.get(analyzed.required_education.lower(), 3)
        if user_rank >= req_rank:
            edu_score = 1.0
            note_parts.append(f"meets {analyzed.required_education} requirement")
        else:
            edu_score = 0.35
            note_parts.append(f"listing prefers {analyzed.required_education}")
    else:
        note_parts.append("education requirement unspecified")

    combined = round((0.5 * emp_score) + (0.5 * edu_score), 4)
    return combined, "; ".join(note_parts)


def rank_jobs_for_profile(
    profile: CandidateProfileInput,
    jobs: List[JobListingInput],
) -> List[JobMatchEvaluation]:
    """Compute explainable relevance scores for all candidate jobs and return sorted descending."""
    if not jobs:
        return []

    profile_text = " ".join(
        [
            " ".join(profile.target_roles),
            profile.headline,
            " ".join(profile.competencies),
            " ".join(profile.skills),
            profile.bio_summary,
            profile.work_history_summary,
            profile.education_field,
        ]
    ).strip()

    job_texts = [
        f"{j.title} {j.company_name} {' '.join(j.skills)} {j.description_text[:2500]}".strip()
        for j in jobs
    ]

    if profile_text and any(job_texts):
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            max_features=6000,
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform([profile_text] + job_texts)
        sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
    else:
        sims = np.zeros(len(jobs), dtype=float)

    results: List[JobMatchEvaluation] = []
    for idx, job in enumerate(jobs):
        analyzed = analyze_job_description(
            title=job.title,
            description_text=job.description_text,
            existing_skills=job.skills,
            existing_experience_level=job.experience_level,
        )
        tfidf_sim = float(sims[idx])

        # Role similarity combines title fuzzy match with TF-IDF semantic content similarity
        if profile.target_roles:
            title_sim = max(
                fuzz.token_set_ratio(role.lower(), job.title.lower()) / 100.0
                for role in profile.target_roles
            )
        else:
            title_sim = tfidf_sim
        role_sim = round(min(1.0, (0.55 * title_sim) + (0.45 * min(1.0, tfidf_sim * 2.2))), 4)

        skill_score, matched, missing_req, missing_pref = _score_skills(
            profile.skills, analyzed, tfidf_sim
        )
        exp_score, exp_note = _score_experience(
            profile.experience_years, profile.experience_level, analyzed
        )
        loc_score, loc_note = _score_location(
            profile.preferred_locations, profile.work_modes, job.location, job.work_mode
        )
        qual_score, qual_note = _score_qualifications(
            profile.employment_types, profile.education_level, job.employment_type, analyzed
        )

        overall_0_1 = (
            MATCH_WEIGHTS["skills"] * skill_score
            + MATCH_WEIGHTS["role_similarity"] * role_sim
            + MATCH_WEIGHTS["experience"] * exp_score
            + MATCH_WEIGHTS["location"] * loc_score
            + MATCH_WEIGHTS["qualifications"] * qual_score
        )
        overall_100 = round(min(100.0, max(0.0, overall_0_1 * 100.0)), 1)

        parts = []
        if matched:
            parts.append(f"Matched {len(matched)} skill(s): {', '.join(matched[:6])}.")
        else:
            parts.append("No direct skill keyword overlap detected.")
        if missing_req:
            parts.append(f"Missing required: {', '.join(missing_req[:4])}.")
        if missing_pref:
            parts.append(f"Missing preferred: {', '.join(missing_pref[:3])}.")
        parts.append(exp_note)
        parts.append(loc_note)

        breakdown = {
            "weights": MATCH_WEIGHTS,
            "factors": {
                "skills": {"score": round(skill_score * 100, 1), "weight": 40},
                "role_similarity": {"score": round(role_sim * 100, 1), "weight": 25},
                "experience": {"score": round(exp_score * 100, 1), "weight": 15, "note": exp_note},
                "location": {"score": round(loc_score * 100, 1), "weight": 10, "note": loc_note},
                "qualifications": {"score": round(qual_score * 100, 1), "weight": 10, "note": qual_note},
            },
            "scoring_disclaimer": "Relevance score measures profile-to-listing alignment, not hiring probability.",
        }

        results.append(
            JobMatchEvaluation(
                job_id=job.job_id,
                overall_score=overall_100,
                skill_score=round(skill_score * 100, 1),
                role_similarity_score=round(role_sim * 100, 1),
                experience_score=round(exp_score * 100, 1),
                location_score=round(loc_score * 100, 1),
                qualification_score=round(qual_score * 100, 1),
                matched_skills=matched,
                missing_required_skills=missing_req,
                missing_preferred_skills=missing_pref,
                analyzed_jd=analyzed,
                factor_breakdown=breakdown,
                explanation_text=" ".join(parts),
            )
        )

    results.sort(key=lambda item: item.overall_score, reverse=True)
    return results
