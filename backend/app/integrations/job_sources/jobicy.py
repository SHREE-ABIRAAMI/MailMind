"""Jobicy public remote jobs API v2 adapter (https://jobicy.com/api/v2/remote-jobs)."""

from typing import Any, Dict, List

from app.core.config import Settings
from app.integrations.job_sources.base import (
    JobSearchQuery,
    JobSourceAdapter,
    NormalizedJobRecord,
    extract_skills,
    infer_experience_level,
    normalize_employment_type,
    parse_iso_or_epoch,
    sanitize_job_html,
)


class JobicyAdapter(JobSourceAdapter):
    slug = "jobicy"
    name = "Jobicy"
    requires_api_key = False
    ENDPOINT = "https://jobicy.com/api/v2/remote-jobs"

    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        params: Dict[str, Any] = {"count": min(max(query.limit, 1), 50)}
        if query.keywords.strip():
            params["tag"] = query.keywords.strip().split()[0]
        if query.location.strip():
            loc = query.location.strip().lower()
            if loc in ("india", "apac", "asia"):
                params["geo"] = "apac"

        cache_key = f"jobicy:{params.get('tag', '')}:{params.get('geo', '')}:{params['count']}"
        payload = self._request_json(
            method="GET",
            url=self.ENDPOINT,
            params=params,
            cache_key=cache_key,
            cache_ttl_seconds=settings.JOB_API_CACHE_TTL_SECONDS,
        )

        jobs = payload.get("jobs") or []
        results: List[NormalizedJobRecord] = []
        kw = query.keywords.strip().lower()

        for item in jobs:
            title = str(item.get("jobTitle") or "").strip()
            url = str(item.get("url") or "").strip()
            if not title or not url:
                continue

            company = str(item.get("companyName") or "Unknown Company").strip()
            location = str(item.get("jobGeo") or "Anywhere (Remote)").strip()
            html_clean, plain_text = sanitize_job_html(str(item.get("jobDescription") or ""))
            if not plain_text:
                plain_text = str(item.get("jobExcerpt") or "").strip()

            if kw and kw not in f"{title} {company} {plain_text[:1000]}".lower():
                continue

            raw_types = item.get("jobType") or []
            emp_type = normalize_employment_type(
                raw_types[0] if isinstance(raw_types, list) and raw_types else str(raw_types)
            )
            if query.employment_type and emp_type != query.employment_type:
                continue

            industries = item.get("jobIndustry") or []
            tags = [str(x) for x in industries] if isinstance(industries, list) else []

            results.append(
                NormalizedJobRecord(
                    source_slug=self.slug,
                    external_job_id=str(item.get("id") or item.get("jobSlug") or url),
                    title=title,
                    company_name=company,
                    location=location,
                    work_mode="remote",
                    employment_type=emp_type,
                    experience_level=infer_experience_level(
                        str(item.get("jobLevel") or ""), title, plain_text
                    ),
                    salary_text=None,
                    salary_min=None,
                    salary_max=None,
                    salary_currency=None,
                    description_text=plain_text,
                    description_html_sanitized=html_clean,
                    original_url=url,
                    skills=extract_skills(tags, title, plain_text),
                    published_at=parse_iso_or_epoch(item.get("pubDate")),
                    expires_at=parse_iso_or_epoch(item.get("expiryDate")),
                    raw_payload={
                        "jobLevel": item.get("jobLevel"),
                        "jobGeo": item.get("jobGeo"),
                    },
                )
            )
        return results

