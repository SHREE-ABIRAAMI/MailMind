"""Remotive public remote jobs adapter (https://remotive.com/api/remote-jobs)."""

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


class RemotiveAdapter(JobSourceAdapter):
    slug = "remotive"
    name = "Remotive"
    requires_api_key = False
    ENDPOINT = "https://remotive.com/api/remote-jobs"

    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        params: Dict[str, Any] = {"limit": min(max(query.limit, 1), 50)}
        if query.keywords.strip():
            params["search"] = query.keywords.strip()

        cache_key = f"remotive:{params.get('search', '')}:{params['limit']}"
        payload = self._request_json(
            method="GET",
            url=self.ENDPOINT,
            params=params,
            cache_key=cache_key,
            cache_ttl_seconds=settings.JOB_API_CACHE_TTL_SECONDS,
        )

        jobs = payload.get("jobs") or []
        results: List[NormalizedJobRecord] = []
        loc_filter = query.location.strip().lower()

        for item in jobs:
            title = str(item.get("title") or "").strip()
            url = str(item.get("url") or "").strip()
            if not title or not url:
                continue

            location = str(item.get("candidate_required_location") or "Worldwide (Remote)").strip()
            if loc_filter and loc_filter not in location.lower() and "worldwide" not in location.lower() and "anywhere" not in location.lower():
                continue

            html_clean, plain_text = sanitize_job_html(str(item.get("description") or ""))
            tags = [str(t) for t in (item.get("tags") or [])]
            if item.get("category"):
                tags.append(str(item["category"]))

            emp_type = normalize_employment_type(item.get("job_type"))
            if query.employment_type and emp_type != query.employment_type:
                continue

            results.append(
                NormalizedJobRecord(
                    source_slug=self.slug,
                    external_job_id=str(item.get("id") or url),
                    title=title,
                    company_name=str(item.get("company_name") or "Unknown Company").strip(),
                    location=location,
                    work_mode="remote",
                    employment_type=emp_type,
                    experience_level=infer_experience_level(None, title, plain_text),
                    salary_text=str(item.get("salary") or "").strip() or None,
                    salary_min=None,
                    salary_max=None,
                    salary_currency=None,
                    description_text=plain_text,
                    description_html_sanitized=html_clean,
                    original_url=url,
                    skills=extract_skills(tags, title, plain_text),
                    published_at=parse_iso_or_epoch(item.get("publication_date")),
                    raw_payload={
                        "category": item.get("category"),
                        "company_logo": item.get("company_logo"),
                    },
                )
            )
        return results

