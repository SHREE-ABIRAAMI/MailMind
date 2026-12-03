"""Modular external job source adapter interface, normalization helpers, caching, and retries."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
import random
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx

from app.core.config import Settings
from app.integrations.gmail.parser import html_to_plain_text, sanitize_email_html

logger = logging.getLogger(__name__)

_RETRYABLE_HTTP_STATUS = {429, 500, 502, 503, 504}
_TRACKING_QUERY_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "source",
}

_SKILL_LEXICON = [
    "Python",
    "FastAPI",
    "Django",
    "Flask",
    "JavaScript",
    "TypeScript",
    "React",
    "Node.js",
    "SQL",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "MongoDB",
    "Redis",
    "Docker",
    "Kubernetes",
    "AWS",
    "GCP",
    "Azure",
    "Git",
    "Linux",
    "Machine Learning",
    "Deep Learning",
    "NLP",
    "Scikit-learn",
    "Pandas",
    "NumPy",
    "PyTorch",
    "TensorFlow",
    "REST API",
    "GraphQL",
    "CI/CD",
    "Java",
    "Go",
    "C++",
    "Tailwind CSS",
]

_SKILL_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (skill, re.compile(rf"(?<!\w){re.escape(skill)}(?!\w)", re.IGNORECASE))
    for skill in _SKILL_LEXICON
]


class JobSourceError(Exception):
    """Raised when an external job provider request fails."""


@dataclass
class JobSearchQuery:
    keywords: str = ""
    location: str = ""
    employment_type: str = ""
    work_mode: str = ""
    page: int = 1
    limit: int = 30


@dataclass
class NormalizedJobRecord:
    source_slug: str
    external_job_id: str
    title: str
    company_name: str
    location: str
    work_mode: str
    employment_type: str
    experience_level: Optional[str]
    salary_text: Optional[str]
    salary_min: Optional[float]
    salary_max: Optional[float]
    salary_currency: Optional[str]
    description_text: str
    description_html_sanitized: str
    original_url: str
    skills: List[str] = field(default_factory=list)
    published_at: Optional[datetime] = None
    source_updated_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    raw_payload: Dict[str, Any] = field(default_factory=dict)


_CACHE_LOCK = threading.Lock()
_RESPONSE_CACHE: Dict[str, Tuple[float, Any]] = {}


def clear_job_api_cache() -> None:
    """Clear in-memory short-TTL HTTP response cache (useful for tests/force refresh)."""
    with _CACHE_LOCK:
        _RESPONSE_CACHE.clear()


def canonicalize_url(raw_url: str) -> str:
    """Normalize URL for duplicate comparison without losing path identity."""
    if not raw_url:
        return ""
    try:
        parsed = urlparse(raw_url.strip())
        clean_query = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=False)
            if k.lower() not in _TRACKING_QUERY_PARAMS
        ]
        normalized = parsed._replace(
            scheme=(parsed.scheme or "https").lower(),
            netloc=parsed.netloc.lower(),
            path=parsed.path.rstrip("/") or "/",
            query=urlencode(clean_query),
            fragment="",
        )
        return urlunparse(normalized)
    except Exception:
        return raw_url.strip().lower()


def normalize_employment_type(raw: Optional[str]) -> str:
    val = (raw or "").strip().lower().replace("-", "_").replace(" ", "_")
    if "intern" in val:
        return "internship"
    if "contract" in val or "freelance" in val or "temp" in val:
        return "contract"
    if "part" in val:
        return "part_time"
    if "full" in val or "permanent" in val:
        return "full_time"
    return "unknown"


def infer_work_mode(location: str, title: str, description: str, remote_flag: Optional[bool] = None) -> str:
    if remote_flag is True:
        return "remote"
    combined = f"{location} {title} {description[:600]}".lower()
    if "hybrid" in combined:
        return "hybrid"
    if "remote" in combined or "work from home" in combined or "anywhere" in combined:
        return "remote"
    if any(k in combined for k in ("on-site", "onsite", "in-office", "in office")):
        return "onsite"
    if remote_flag is False and location.strip():
        return "onsite"
    return "unknown"


def infer_experience_level(raw_level: Optional[str], title: str, description: str) -> Optional[str]:
    text = f"{raw_level or ''} {title}".lower()
    if any(k in text for k in ("intern", "trainee")):
        return "internship"
    if any(k in text for k in ("junior", "entry", "fresher", "associate", "graduate", "jr.")):
        return "entry"
    if any(k in text for k in ("principal", "staff", "lead", "architect", "director", "vp")):
        return "lead"
    if any(k in text for k in ("senior", "sr.", "sr ")):
        return "senior"
    if re.search(r"\b(mid[\s-]?level|intermediate)\b", f"{text} {description[:500].lower()}"):
        return "mid"
    return raw_level.strip().lower() if raw_level else None


def extract_skills(tags: List[str], title: str, description_text: str) -> List[str]:
    """Combine explicit source tags with curated lexicon matches in title/description."""
    found: Dict[str, str] = {}
    for tag in tags:
        cleaned = str(tag).strip()
        if cleaned and len(cleaned) <= 60:
            found[cleaned.lower()] = cleaned

    haystack = f"{title}\n{description_text[:4000]}"
    for canonical, pattern in _SKILL_PATTERNS:
        if pattern.search(haystack) or canonical.lower() in found:
            found[canonical.lower()] = canonical

    return list(found.values())[:25]


def sanitize_job_html(raw_html: str) -> Tuple[str, str]:
    """Return (sanitized_html, plain_text) for untrusted job descriptions."""
    if not raw_html:
        return "", ""
    if "<" in raw_html and ">" in raw_html:
        return sanitize_email_html(raw_html), html_to_plain_text(raw_html)
    return "", raw_html.strip()


def parse_iso_or_epoch(value: Any) -> Optional[datetime]:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (ValueError, OSError):
            return None
    text = str(value).strip()
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


class JobSourceAdapter(ABC):
    """Abstract provider contract for external job integrations."""

    slug: str
    name: str
    requires_api_key: bool = False

    def is_configured(self, settings: Settings) -> bool:
        return True

    @abstractmethod
    def fetch_jobs(self, query: JobSearchQuery, settings: Settings) -> List[NormalizedJobRecord]:
        """Retrieve and normalize job listings from the external source."""

    def _request_json(
        self,
        *,
        method: str,
        url: str,
        cache_key: str,
        cache_ttl_seconds: int,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        max_retries: int = 3,
        timeout: float = 15.0,
    ) -> Any:
        now = time.time()
        with _CACHE_LOCK:
            cached = _RESPONSE_CACHE.get(cache_key)
            if cached and (now - cached[0]) < cache_ttl_seconds:
                return cached[1]

        attempt = 0
        while True:
            try:
                with httpx.Client(
                    timeout=timeout,
                    follow_redirects=True,
                    headers={"User-Agent": "MailMind-JobDiscovery/1.0"},
                ) as client:
                    if method.upper() == "POST":
                        resp = client.post(url, params=params, json=json_body)
                    else:
                        resp = client.get(url, params=params)

                if resp.status_code in _RETRYABLE_HTTP_STATUS and attempt < max_retries:
                    delay = (2**attempt) + random.uniform(0.1, 0.4)
                    logger.warning(
                        "Job source %s returned HTTP %s; retrying in %.2fs",
                        self.slug,
                        resp.status_code,
                        delay,
                    )
                    time.sleep(delay)
                    attempt += 1
                    continue

                if resp.status_code >= 400:
                    raise JobSourceError(
                        f"{self.name} API error HTTP {resp.status_code}"
                    )

                payload = resp.json()
                with _CACHE_LOCK:
                    _RESPONSE_CACHE[cache_key] = (time.time(), payload)
                return payload
            except httpx.HTTPError as exc:
                if attempt < max_retries:
                    delay = (2**attempt) + random.uniform(0.1, 0.4)
                    time.sleep(delay)
                    attempt += 1
                    continue
                raise JobSourceError(f"{self.name} network failure: {type(exc).__name__}") from exc
