"""Adzuna India Jobs API adapter (https://api.adzuna.com/v1/api/jobs/in/search/{page})."""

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


class AdzunaIndiaAdapter(JobSourceAdapter):
    slug = "adzuna_in"
    name = "Adzuna India"
    requires_api_key = True
    BASE_URL = "https://api.adzuna.com/v1/api/jobs/in/search"

    def is_configured(self, settings: Settings) -> bool:
        return bool(settings.ADZUNA_APP_ID.strip() and settings.ADZUNA_APP_KEY.strip())

    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        if not self.is_configured(settings):
            return []

        page = max(1, query.page)
        params: Dict[str, Any] = {
            "app_id": settings.ADZUNA_APP_ID.strip(),
            "app_key": settings.ADZUNA_APP_KEY.strip(),
            "results_per_page": min(max(query.limit, 1), 50),
        }
        if query.keywords.strip():
            params["what"] = query.keywords.strip()
        if query.location.strip() and query.location.strip().lower() != "remote":
            params["where"] = query.location.strip()

        cache_key = f"adzuna_in:{page}:{params.get('what', '')}:{params.get('where', '')}"
        payload = self._request_json(
            method="GET",
            url=f"{self.BASE_URL}/{page}",
            params=params,
            cache_key=cache_key,
            cache_ttl_seconds=settings.JOB_API_CACHE_TTL_SECONDS,
        )

        results: List[NormalizedJobRecord] = []
        for item in payload.get("results") or []:
            title = str(item.get("title") or "").strip()
            url = str(item.get("redirect_url") or "").strip()
            if not title or not url:
                continue

            company = str((item.get("company") or {}).get("display_name") or "Unknown Company").strip()
            location = str((item.get("location") or {}).get("display_name") or "India").strip()
            html_clean, plain_text = sanitize_job_html(str(item.get("description") or ""))
            emp_type = normalize_employment_type(
                item.get("contract_type") or item.get("contract_time")
            )
            work_mode = infer_work_mode(location, title, plain_text)

            s_min = item.get("salary_min")
            s_max = item.get("salary_max")
            salary_text = (
                f"INR {int(s_min):,} - {int(s_max):,}"
                if s_min and s_max
                else (f"INR {int(s_min):,}+" if s_min else None)
            )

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
                    salary_text=salary_text,
                    salary_min=float(s_min) if s_min is not None else None,
                    salary_max=float(s_max) if s_max is not None else None,
                    salary_currency="INR" if (s_min or s_max) else None,
                    description_text=plain_text,
                    description_html_sanitized=html_clean,
                    original_url=url,
                    skills=extract_skills([], title, plain_text),
                    published_at=parse_iso_or_epoch(item.get("created")),
                    raw_payload={"category": (item.get("category") or {}).get("label")},
                )
            )
        return results

