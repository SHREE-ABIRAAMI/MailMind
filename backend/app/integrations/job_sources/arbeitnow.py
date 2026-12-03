"""Arbeitnow public job board adapter (https://www.arbeitnow.com/api/job-board-api)."""

from typing import List

from app.core.config import Settings
from app.integrations.job_sources.base import (
    JobSearchQuery,
    JobSourceAdapter,
    NormalizedJobRecord,
    extract_skills,
    infer_experience_level,
    infer_work_mode,
    normalize_employment_type,
    parse_iso_or_epoch,
    sanitize_job_html,
)


class ArbeitnowAdapter(JobSourceAdapter):
    slug = "arbeitnow"
    name = "Arbeitnow"
    requires_api_key = False
    ENDPOINT = "https://www.arbeitnow.com/api/job-board-api"

    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        page = max(1, query.page)
        cache_key = f"arbeitnow:page={page}"
        payload = self._request_json(
            method="GET",
            url=self.ENDPOINT,
            params={"page": page},
            cache_key=cache_key,
            cache_ttl_seconds=settings.JOB_API_CACHE_TTL_SECONDS,
        )

        jobs = payload.get("data") or []
        results: List[NormalizedJobRecord] = []
        kw = query.keywords.strip().lower()
        loc_filter = query.location.strip().lower()

        for item in jobs:
            title = str(item.get("title") or "").strip()
            url = str(item.get("url") or "").strip()
            if not title or not url:
                continue

            company = str(item.get("company_name") or "Unknown Company").strip()
            location = str(item.get("location") or ("Remote" if item.get("remote") else "")).strip()
            html_clean, plain_text = sanitize_job_html(str(item.get("description") or ""))
            tags = [str(t) for t in (item.get("tags") or [])]

            if kw and kw not in f"{title} {company} {plain_text[:1000]} {' '.join(tags)}".lower():
                continue
            if loc_filter and loc_filter not in location.lower() and not (
                loc_filter == "remote" and item.get("remote")
            ):
                continue

            job_types = item.get("job_types") or []
            emp_type = normalize_employment_type(job_types[0] if job_types else "")
            if query.employment_type and emp_type != query.employment_type:
                continue

            work_mode = infer_work_mode(location, title, plain_text, remote_flag=item.get("remote"))
            if query.work_mode and work_mode != query.work_mode:
                continue

            results.append(
                NormalizedJobRecord(
                    source_slug=self.slug,
                    external_job_id=str(item.get("slug") or url),
                    title=title,
                    company_name=company,
                    location=location,
                    work_mode=work_mode,
                    employment_type=emp_type,
                    experience_level=infer_experience_level(None, title, plain_text),
                    salary_text=None,
                    salary_min=None,
                    salary_max=None,
                    salary_currency=None,
                    description_text=plain_text,
                    description_html_sanitized=html_clean,
                    original_url=url,
                    skills=extract_skills(tags, title, plain_text),
                    published_at=parse_iso_or_epoch(item.get("created_at")),
                    raw_payload={"job_types": job_types, "remote": item.get("remote")},
                )
            )
            if len(results) >= query.limit:
                break
        return results

