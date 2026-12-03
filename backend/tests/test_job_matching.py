"""Phase 3 tests for JD requirement extraction, explainable matching, evaluation, and APIs."""

from datetime import datetime, timezone

from app.database.seed import seed_job_sources
from app.integrations.job_sources.base import NormalizedJobRecord
from app.ml.job_matching.evaluate import evaluate_matching_engine
from app.ml.job_matching.jd_analyzer import analyze_job_description
from app.repositories.job_repository import JobRepository


def test_jd_analyzer_separates_mandatory_preferred_and_unspecified() -> None:
    jd = (
        "Responsibilities:\n"
        "- Design scalable FastAPI microservices\n"
        "Requirements:\n"
        "- 2+ years of Python, FastAPI, PostgreSQL, and Docker\n"
        "- Bachelor's degree in Computer Science\n"
        "Nice to have:\n"
        "- Experience with Kubernetes and Tailwind CSS\n"
    )
    res = analyze_job_description(title="Backend Engineer", description_text=jd)
    assert res.has_explicit_mandatory_split is True
    assert set(res.required_skills) == {"Python", "FastAPI", "PostgreSQL", "Docker"}
    assert set(res.preferred_skills) == {"Kubernetes", "Tailwind CSS"}
    assert "CSS" not in res.preferred_skills  # Tailwind CSS should not emit standalone CSS
    assert res.min_experience_years == 2.0
    assert res.required_education == "bachelor"
    assert len(res.responsibilities) >= 1

    plain_jd = analyze_job_description(title="Software Engineer", description_text="Join our team.")
    assert plain_jd.min_experience_years is None
    assert plain_jd.required_education is None


def test_matching_evaluation_script_runs(tmp_path) -> None:
    out = tmp_path / "job_matching_eval.json"
    summary = evaluate_matching_engine(output_path=out)
    assert out.exists()
    assert summary["skill_extraction_metrics"]["f1_score"] == 1.0
    assert summary["ranking_relevance_metrics"]["ndcg_at_4"] == 1.0


def test_profile_and_recommended_jobs_api_workflow(client, db_session, test_settings) -> None:
    sources = seed_job_sources(db_session, test_settings)
    repo = JobRepository(db_session)

    job1, _, _ = repo.upsert_normalized_job(
        sources["remotive"],
        NormalizedJobRecord(
            source_slug="remotive",
            external_job_id="match-1",
            title="Python Backend Engineer",
            company_name="FinScale",
            location="India (Remote)",
            work_mode="remote",
            employment_type="full_time",
            experience_level="entry",
            salary_text=None,
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            description_text=(
                "Required:\n- 1+ years Python, FastAPI, PostgreSQL\n"
                "Preferred:\n- Docker, Redis"
            ),
            description_html_sanitized="",
            original_url="https://example.com/jobs/match-1",
            skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
            published_at=datetime.now(timezone.utc),
        ),
    )
    job2, _, _ = repo.upsert_normalized_job(
        sources["arbeitnow"],
        NormalizedJobRecord(
            source_slug="arbeitnow",
            external_job_id="match-2",
            title="Senior Java Architect",
            company_name="LegacyBank",
            location="Berlin, Germany",
            work_mode="onsite",
            employment_type="full_time",
            experience_level="senior",
            salary_text=None,
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            description_text="Requirements: 8+ years Java, Spring, Kubernetes, AWS.",
            description_html_sanitized="",
            original_url="https://example.com/jobs/match-2",
            skills=["Java", "Kubernetes", "AWS"],
            published_at=datetime.now(timezone.utc),
        ),
    )
    db_session.commit()

    # Update candidate profile
    put_resp = client.put(
        "/api/v1/profile",
        json={
            "full_name": "Candidate Dev",
            "headline": "Python Backend Developer",
            "bio_summary": "Building FastAPI services and ML pipelines.",
            "competencies": ["REST APIs", "Backend Systems"],
            "experience_years": 2.0,
            "experience_level": "entry",
            "work_history_summary": "Built FastAPI and PostgreSQL microservices.",
            "education_level": "bachelor",
            "education_field": "Computer Science",
            "graduation_year": 2025,
            "certifications": [],
            "additional_qualifications": "",
            "skills": [
                {"skill_name": "Python", "proficiency": "advanced", "years_used": 2.0},
                {"skill_name": "FastAPI", "proficiency": "intermediate", "years_used": 1.5},
                {"skill_name": "PostgreSQL", "proficiency": "intermediate", "years_used": 1.5},
            ],
            "target_roles": ["Python Backend Engineer", "Backend Developer"],
            "preferred_locations": ["India", "Remote"],
            "work_modes": ["remote", "hybrid"],
            "employment_types": ["full_time"],
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["headline"] == "Python Backend Developer"

    # Fetch recommended jobs
    rec_resp = client.get("/api/v1/jobs/recommended")
    assert rec_resp.status_code == 200
    body = rec_resp.json()
    assert "not represent hiring" in body["scoring_disclaimer"].lower()
    assert body["total"] == 2
    items = body["items"]
    assert items[0]["job_id"] == job1.id
    assert items[0]["overall_score"] > items[1]["overall_score"]
    assert set(["Python", "FastAPI", "PostgreSQL"]).issubset(set(items[0]["matched_skills"]))
    assert "Docker" in items[0]["missing_preferred_skills"] or "Redis" in items[0]["missing_preferred_skills"]

    # Min score filter works
    high_resp = client.get("/api/v1/jobs/recommended", params={"min_score": 60})
    assert high_resp.status_code == 200
    assert all(item["overall_score"] >= 60 for item in high_resp.json()["items"])

    # Job analysis endpoint
    ana_resp = client.get(f"/api/v1/jobs/{job1.id}/analysis")
    assert ana_resp.status_code == 200
    assert "Python" in ana_resp.json()["required_skills"]

    # Recompute endpoint
    recomp_resp = client.post("/api/v1/jobs/match/recompute")
    assert recomp_resp.status_code == 200
    assert recomp_resp.json()["jobs_analyzed"] == 2

    # Ensure job2 ID is still directly accessible via Phase 2 endpoint
    detail_resp = client.get(f"/api/v1/jobs/{job2.id}")
    assert detail_resp.status_code == 200

