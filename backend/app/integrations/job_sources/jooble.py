"""Jooble India REST API adapter (https://in.jooble.org/api/{api_key})."""

from typing import Any, Dict, List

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


class JoobleIndiaAdapter(JobSourceAdapter):
    slug = "jooble_in"
    name = "Jooble India"
    requires_api_key = True
    BASE_URL = "https://in.jooble.org/api"

    def is_configured(self, settings: Settings) -> bool:
        return bool(settings.JOOBLE_API_KEY.strip())

    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        if not self.is_configured(settings):
            return []

        api_key = settings.JOOBLE_API_KEY.strip()
        body: Dict[str, Any] = {
            "keywords": query.keywords.strip() or "software engineer",
            "location": query.location.strip() or "India",
            "page": max(1, query.page),
            "ResultOnPage": min(max(query.limit, 1), 30),
        }
        cache_key = f"jooble_in:{body['keywords']}:{body['location']}:{body['page']}"
        payload = self._request_json(
            method="POST",
            url=f"{self.BASE_URL}/{api_key}",
            json_body=body,
            cache_key=cache_key,
            cache_ttl_seconds=settings.JOB_API_CACHE_TTL_SECONDS,
        )

        results: List[NormalizedJobRecord] = []
        for item in payload.get("jobs") or []:
            title = str(item.get("title") or "").strip()
            url = str(item.get("link") or "").strip()
            if not title or not url:
                continue

            company = str(item.get("company") or "Unknown Company").strip()
            location = str(item.get("location") or "India").strip()
            html_clean, plain_text = sanitize_job_html(str(item.get("snippet") or ""))
            emp_type = normalize_employment_type(item.get("type"))
            work_mode = infer_work_mode(location, title, plain_text)

            results.append(
                NormalizedJobRecord(
                    source_slug=self.slug,
                    external_job_id=str(item.get("id") or url),
                    title=title,
                    company_name=company,
                    location=location,
                    work_mode=work_mode,
                    employment_type=emp_type,
                    experience_level=infer_experience_level(None, title, plain_text),
                    salary_text=str(item.get("salary") or "").strip() or None,
                    salary_min=None,
                    salary_max=None,
                    salary_currency=None,
                    description_text=plain_text,
                    description_html_sanitized=html_clean,
                    original_url=url,
                    skills=extract_skills([], title, plain_text),
                    published_at=parse_iso_or_epoch(item.get("updated")),
                    raw_payload={"source": item.get("source")},
                )
            )
        return results

