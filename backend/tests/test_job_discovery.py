"""Phase 2 tests for job adapters, deduplication, fault isolation, freshness, and preferences."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from app.core.config import Settings
from app.database.seed import seed_job_sources
from app.integrations.job_sources.adzuna import AdzunaIndiaAdapter
from app.integrations.job_sources.arbeitnow import ArbeitnowAdapter
from app.integrations.job_sources.base import (
    JobSearchQuery,
    JobSourceError,
    NormalizedJobRecord,
    clear_job_api_cache,
)
from app.integrations.job_sources.jobicy import JobicyAdapter
from app.integrations.job_sources.remotive import RemotiveAdapter
from app.repositories.job_repository import JobRepository


def _make_record(
    *,
    source_slug: str,
    external_id: str,
    title: str,
    company: str,
    location: str,
    work_mode: str,
    url: str,
    description: str = "Build scalable Python FastAPI microservices and PostgreSQL pipelines.",
    skills: list[str] | None = None,
) -> NormalizedJobRecord:
    return NormalizedJobRecord(
        source_slug=source_slug,
        external_job_id=external_id,
        title=title,
        company_name=company,
        location=location,
        work_mode=work_mode,
        employment_type="full_time",
        experience_level="mid",
        salary_text=None,
        salary_min=None,
        salary_max=None,
        salary_currency=None,
        description_text=description,
        description_html_sanitized=f"<p>{description}</p>",
        original_url=url,
        skills=skills or ["Python", "FastAPI", "PostgreSQL"],
        published_at=datetime.now(timezone.utc),
    )


def test_adapters_parse_official_schemas_cleanly(test_settings: Settings) -> None:
    clear_job_api_cache()
    remotive = RemotiveAdapter()
    with patch.object(
        remotive,
        "_request_json",
        return_value={
            "jobs": [
                {
                    "id": 101,
                    "url": "https://remotive.com/remote-jobs/software-dev/python-dev-101?utm_source=api",
                    "title": "Python Backend Engineer",
                    "company_name": "CloudScale Inc.",
                    "category": "Software Development",
                    "tags": ["python", "fastapi", "docker"],
                    "job_type": "full_time",
                    "publication_date": "2026-12-01T10:00:00",
                    "candidate_required_location": "Worldwide",
                    "salary": "$90k - $120k",
                    "description": "<p>Build <b>FastAPI</b> services.</p><script>bad()</script>",
                }
            ]
        },
    ):
        res = remotive.fetch_jobs(JobSearchQuery(keywords="Python"), test_settings)
        assert len(res) == 1
        assert res[0].work_mode == "remote"
        assert "<script>" not in res[0].description_html_sanitized
        assert "Python" in res[0].skills

    arbeitnow = ArbeitnowAdapter()
    with patch.object(
        arbeitnow,
        "_request_json",
        return_value={
            "data": [
                {
                    "slug": "ml-eng-99",
                    "company_name": "DataFlow GmbH",
                    "title": "Senior ML Engineer",
                    "description": "<p>Scikit-learn and NLP experience</p>",
                    "remote": False,
                    "url": "https://arbeitnow.com/view/ml-eng-99",
                    "tags": ["Machine Learning"],
                    "job_types": ["Full-time"],
                    "location": "Berlin, Germany",
                    "created_at": 1733100000,
                }
            ]
        },
    ):
        res2 = arbeitnow.fetch_jobs(JobSearchQuery(keywords="ML"), test_settings)
        assert len(res2) == 1
        assert res2[0].experience_level == "senior"
        assert res2[0].work_mode == "onsite"

    jobicy = JobicyAdapter()
    with patch.object(
        jobicy,
        "_request_json",
        return_value={
            "jobs": [
                {
                    "id": 77,
                    "url": "https://jobicy.com/jobs/77",
                    "jobTitle": "React TypeScript Developer",
                    "companyName": "WebStudio",
                    "jobIndustry": ["Engineering"],
                    "jobType": ["Full-Time"],
                    "jobLevel": "Midweight",
                    "jobGeo": "APAC",
                    "jobDescription": "<p>React and Tailwind CSS</p>",
                    "pubDate": "2026-12-01T08:00:00Z",
                }
            ]
        },
    ):
        res3 = jobicy.fetch_jobs(JobSearchQuery(), test_settings)
        assert len(res3) == 1
        assert "React" in res3[0].skills

    adzuna = AdzunaIndiaAdapter()
    assert adzuna.is_configured(test_settings) is False
    india_settings = Settings(ADZUNA_APP_ID="aid", ADZUNA_APP_KEY="akey")
    assert adzuna.is_configured(india_settings) is True


def test_cross_source_deduplication_and_no_over_merging(db_session, test_settings: Settings) -> None:
    sources = seed_job_sources(db_session, test_settings)
    repo = JobRepository(db_session)

    # Same job posted on Remotive and Jobicy (slightly different URLs & company suffix)
    rec1 = _make_record(
        source_slug="remotive",
        external_id="rem-1",
        title="Backend Python Engineer",
        company="Acme Systems Inc.",
        location="Worldwide Remote",
        work_mode="remote",
        url="https://remotive.com/jobs/acme-backend-python?utm_source=remotive",
    )
    rec2 = _make_record(
        source_slug="jobicy",
        external_id="job-1",
        title="Backend Python Engineer",
        company="Acme Systems",
        location="Remote Anywhere",
        work_mode="remote",
        url="https://jobicy.com/jobs/acme-backend-python",
    )
    # Different seniority at the same company -> MUST NOT merge
    rec3 = _make_record(
        source_slug="arbeitnow",
        external_id="arb-1",
        title="Senior Backend Python Engineer",
        company="Acme Systems",
        location="Remote",
        work_mode="remote",
        url="https://arbeitnow.com/jobs/senior-acme-backend",
    )
    # Different onsite city -> MUST NOT merge
    rec4 = _make_record(
        source_slug="arbeitnow",
        external_id="arb-2",
        title="Backend Python Engineer",
        company="Acme Systems",
        location="Bengaluru, India",
        work_mode="onsite",
        url="https://arbeitnow.com/jobs/acme-blr-backend",
    )

    l1, is_new1, dedup1 = repo.upsert_normalized_job(sources["remotive"], rec1)
    l2, is_new2, dedup2 = repo.upsert_normalized_job(sources["jobicy"], rec2)
    l3, is_new3, dedup3 = repo.upsert_normalized_job(sources["arbeitnow"], rec3)
    l4, is_new4, dedup4 = repo.upsert_normalized_job(sources["arbeitnow"], rec4)
    db_session.commit()

    assert is_new1 is True and dedup1 is False
    assert is_new2 is False and dedup2 is True and l2.id == l1.id
    assert is_new3 is True and dedup3 is False and l3.id != l1.id
    assert is_new4 is True and dedup4 is False and l4.id != l1.id

    loaded = repo.get_job_by_id(l1.id)
    assert loaded is not None
    assert len(loaded.source_records) == 2


def test_discover_endpoint_fault_isolation_freshness_and_preferences(client, db_session) -> None:
    remotive_adapter = MagicMock()
    remotive_adapter.slug = "remotive"
    remotive_adapter.is_configured.return_value = True
    remotive_adapter.fetch_jobs.return_value = [
        _make_record(
            source_slug="remotive",
            external_id="r-500",
            title="Full Stack Python Engineer",
            company="FinStack Labs",
            location="India (Remote)",
            work_mode="remote",
            url="https://example.com/jobs/500",
        )
    ]

    failing_adapter = MagicMock()
    failing_adapter.slug = "arbeitnow"
    failing_adapter.is_configured.return_value = True
    failing_adapter.fetch_jobs.side_effect = JobSourceError("Arbeitnow HTTP 503")

    with patch(
        "app.services.job_service.get_job_adapter_map",
        return_value={"remotive": remotive_adapter, "arbeitnow": failing_adapter},
    ):
        resp = client.post(
            "/api/v1/jobs/discover",
            json={"keywords": "Python", "location": "India", "limit_per_source": 10},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "partial"
    assert body["listings_new"] == 1

    # Verify source availability updated cleanly
    sources_resp = client.get("/api/v1/jobs/sources")
    assert sources_resp.status_code == 200
    src_map = {s["slug"]: s for s in sources_resp.json()}
    assert src_map["remotive"]["availability_status"] == "available"
    assert src_map["arbeitnow"]["availability_status"] == "degraded"

    # List & filter jobs
    jobs_resp = client.get("/api/v1/jobs", params={"search": "FinStack", "work_mode": "remote"})
    assert jobs_resp.status_code == 200
    assert jobs_resp.json()["total"] == 1
    job_id = jobs_resp.json()["items"][0]["id"]

    # Freshness check: 404 marks listing expired (only when explicitly verified!)
    mock_http = MagicMock()
    mock_http.__enter__.return_value.head.return_value = MagicMock(status_code=404)
    with patch("app.services.job_service.httpx.Client", return_value=mock_http):
        ver_resp = client.post(f"/api/v1/jobs/{job_id}/verify")
    assert ver_resp.status_code == 200
    assert ver_resp.json()["availability_status"] == "expired"

    # Preferences PUT & GET
    pref_put = client.put(
        "/api/v1/jobs/preferences",
        json={
            "target_roles": ["Backend Engineer", "ML Engineer"],
            "preferred_skills": ["Python", "FastAPI", "PostgreSQL"],
            "experience_level": "entry",
            "preferred_locations": ["Bengaluru", "Remote"],
            "work_modes": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "min_salary": 1000000,
            "salary_currency": "INR",
            "auto_sync_enabled": True,
        },
    )
    assert pref_put.status_code == 200
    assert pref_put.json()["target_roles"] == ["Backend Engineer", "ML Engineer"]

    pref_get = client.get("/api/v1/jobs/preferences")
    assert pref_get.status_code == 200
    assert pref_get.json()["preferred_locations"] == ["Bengaluru", "Remote"]

