"""Offline evaluation for JD skill extraction and profile-to-job ranking relevance."""

import json
import math
from pathlib import Path
from typing import Any, Dict, List

from app.ml.job_matching.jd_analyzer import analyze_job_description
from app.ml.job_matching.matcher import (
    CandidateProfileInput,
    JobListingInput,
    rank_jobs_for_profile,
)

ROOT_DIR = Path(__file__).resolve().parents[4]
EVAL_PATH = ROOT_DIR / "ml_artifacts" / "job_matching_eval.json"


def _dcg(relevances: List[int]) -> float:
    return sum((2**rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(relevances))


def evaluate_matching_engine(output_path: Path = EVAL_PATH) -> Dict[str, Any]:
    """Run benchmark evaluation on labeled JD skill extractions and ranking ground truth."""
    skill_cases = [
        {
            "title": "Backend Python Engineer",
            "description": (
                "Required:\n- Python, FastAPI, PostgreSQL, Docker\n"
                "Nice to have:\n- Kubernetes, Redis"
            ),
            "expected_required": {"Python", "FastAPI", "PostgreSQL", "Docker"},
            "expected_preferred": {"Kubernetes", "Redis"},
        },
        {
            "title": "Machine Learning Engineer",
            "description": (
                "Must have:\n- Python, Scikit-learn, Pandas, NLP\n"
                "Preferred:\n- PyTorch, AWS"
            ),
            "expected_required": {"Machine Learning", "Python", "Scikit-learn", "Pandas", "NLP"},
            "expected_preferred": {"PyTorch", "AWS"},
        },
        {
            "title": "Frontend React Developer",
            "description": (
                "Requirements:\n- React, TypeScript, Tailwind CSS, Git\n"
                "Bonus:\n- GraphQL"
            ),
            "expected_required": {"React", "TypeScript", "Tailwind CSS", "Git"},
            "expected_preferred": {"GraphQL"},
        },
    ]

    tp = fp = fn = 0
    split_correct = 0
    for case in skill_cases:
        analyzed = analyze_job_description(
            title=case["title"], description_text=case["description"]
        )
        pred_all = set(analyzed.required_skills) | set(analyzed.preferred_skills)
        exp_all = case["expected_required"] | case["expected_preferred"]
        tp += len(pred_all & exp_all)
        fp += len(pred_all - exp_all)
        fn += len(exp_all - pred_all)
        if set(analyzed.required_skills) == case["expected_required"] and set(
            analyzed.preferred_skills
        ) == case["expected_preferred"]:
            split_correct += 1

    skill_precision = round(tp / max(1, tp + fp), 4)
    skill_recall = round(tp / max(1, tp + fn), 4)
    skill_f1 = round(
        (2 * skill_precision * skill_recall) / max(1e-9, skill_precision + skill_recall),
        4,
    )

    profile = CandidateProfileInput(
        skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Scikit-learn"],
        competencies=["Backend APIs", "Machine Learning Pipelines"],
        headline="Python Backend & ML Engineer",
        experience_years=2.0,
        experience_level="entry",
        education_level="bachelor",
        target_roles=["Backend Engineer", "Python Developer"],
        preferred_locations=["Bengaluru", "Remote"],
        work_modes=["remote", "hybrid"],
        employment_types=["full_time"],
    )

    # Ground-truth relevance grades: 3=ideal, 2=good, 1=partial, 0=poor
    labeled_jobs = [
        (
            3,
            JobListingInput(
                job_id="j1",
                title="Python Backend Engineer",
                company_name="FinStack",
                location="Bengaluru (Remote)",
                work_mode="remote",
                employment_type="full_time",
                experience_level="entry",
                description_text="Required: 1-3 years Python, FastAPI, PostgreSQL, Docker. Preferred: Redis.",
                skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
            ),
        ),
        (
            2,
            JobListingInput(
                job_id="j2",
                title="ML Data Engineer",
                company_name="AI Labs",
                location="Remote",
                work_mode="remote",
                employment_type="full_time",
                experience_level="mid",
                description_text="Required: Python, Scikit-learn, Pandas, SQL.",
                skills=["Python", "Scikit-learn", "Pandas", "SQL"],
            ),
        ),
        (
            1,
            JobListingInput(
                job_id="j3",
                title="Senior Java Microservices Architect",
                company_name="LegacyBank",
                location="Mumbai",
                work_mode="onsite",
                employment_type="full_time",
                experience_level="senior",
                description_text="Required: 8+ years Java, Kubernetes, AWS, PostgreSQL.",
                skills=["Java", "Kubernetes", "AWS", "PostgreSQL"],
            ),
        ),
        (
            0,
            JobListingInput(
                job_id="j4",
                title="iOS Swift Mobile Intern",
                company_name="AppStudio",
                location="Berlin",
                work_mode="onsite",
                employment_type="internship",
                experience_level="internship",
                description_text="Required: Swift, UIKit, Xcode.",
                skills=[],
            ),
        ),
    ]

    ranked = rank_jobs_for_profile(profile, [j for _, j in labeled_jobs])
    rel_by_id = {j.job_id: rel for rel, j in labeled_jobs}
    predicted_rels = [rel_by_id[r.job_id] for r in ranked]
    ideal_rels = sorted(predicted_rels, reverse=True)
    ndcg_at_4 = round(_dcg(predicted_rels) / max(1e-9, _dcg(ideal_rels)), 4)

    summary = {
        "component": "MailMind Job Matching & JD Analyzer v1.0",
        "skill_extraction_metrics": {
            "cases": len(skill_cases),
            "precision": skill_precision,
            "recall": skill_recall,
            "f1_score": skill_f1,
            "mandatory_preferred_split_accuracy": round(split_correct / len(skill_cases), 4),
        },
        "ranking_relevance_metrics": {
            "benchmark_jobs": len(labeled_jobs),
            "ndcg_at_4": ndcg_at_4,
            "top_ranked_job_id": ranked[0].job_id,
            "predicted_order_scores": [
                {"job_id": r.job_id, "score": r.overall_score, "ground_truth_rel": rel_by_id[r.job_id]}
                for r in ranked
            ],
        },
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = evaluate_matching_engine()
    print(json.dumps(res, indent=2))
