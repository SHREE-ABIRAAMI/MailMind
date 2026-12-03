"""Database seeding for canonical 12 email categories."""

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.email_models import EmailCategory
from app.models.job_models import JobSource

CANONICAL_CATEGORIES: List[Dict[str, str]] = [
    {
        "slug": "personal",
        "name": "Personal",
        "description": "Direct personal correspondence with family, friends, and acquaintances.",
        "color": "#3b82f6",
    },
    {
        "slug": "recruitment",
        "name": "Recruitment",
        "description": "Job applications, recruiter outreach, interview invitations, assessments, and offers.",
        "color": "#8b5cf6",
    },
    {
        "slug": "promotions",
        "name": "Promotions",
        "description": "Marketing campaigns, newsletters, product announcements, and discount offers.",
        "color": "#f59e0b",
    },
    {
        "slug": "finance",
        "name": "Finance",
        "description": "Bank statements, invoices, tax documents, payment receipts, and investment updates.",
        "color": "#10b981",
    },
    {
        "slug": "education",
        "name": "Education",
        "description": "University communications, online courses, certifications, and academic deadlines.",
        "color": "#06b6d4",
    },
    {
        "slug": "shopping",
        "name": "Shopping",
        "description": "Order confirmations, shipping updates, returns, and e-commerce receipts.",
        "color": "#ec4899",
    },
    {
        "slug": "travel",
        "name": "Travel",
        "description": "Flight itineraries, hotel bookings, train tickets, and travel alerts.",
        "color": "#14b8a6",
    },
    {
        "slug": "professional",
        "name": "Professional",
        "description": "Work collaboration, engineering updates, project discussions, and client threads.",
        "color": "#6366f1",
    },
    {
        "slug": "social",
        "name": "Social",
        "description": "Social network notifications, community digests, and event RSVPs.",
        "color": "#f97316",
    },
    {
        "slug": "security",
        "name": "Security",
        "description": "OTP codes, sign-in alerts, password resets, and account security notices.",
        "color": "#ef4444",
    },
    {
        "slug": "spam",
        "name": "Spam",
        "description": "Unsolicited bulk messages, phishing attempts, and suspicious solicitations.",
        "color": "#71717a",
    },
    {
        "slug": "others",
        "name": "Others",
        "description": "General messages that do not strongly align with specialized categories.",
        "color": "#64748b",
    },
]


def seed_categories(db: Session) -> Dict[str, EmailCategory]:
    """Ensure all 12 canonical categories exist idempotently; return slug->category map."""
    existing = {
        cat.slug: cat
        for cat in db.execute(select(EmailCategory)).scalars().all()
    }
    created = False
    for entry in CANONICAL_CATEGORIES:
        if entry["slug"] not in existing:
            cat = EmailCategory(
                slug=entry["slug"],
                name=entry["name"],
                description=entry["description"],
                color=entry["color"],
                is_system=True,
            )
            db.add(cat)
            existing[entry["slug"]] = cat
            created = True
    if created:
        db.commit()
        for cat in existing.values():
            db.refresh(cat)
    return existing


CANONICAL_JOB_SOURCES: List[Dict[str, object]] = [
    {
        "slug": "remotive",
        "name": "Remotive",
        "base_url": "https://remotive.com/api/remote-jobs",
        "requires_api_key": False,
        "attribution_text": "Jobs via Remotive (remotive.com)",
    },
    {
        "slug": "arbeitnow",
        "name": "Arbeitnow",
        "base_url": "https://www.arbeitnow.com/api/job-board-api",
        "requires_api_key": False,
        "attribution_text": "Jobs via Arbeitnow (arbeitnow.com)",
    },
    {
        "slug": "jobicy",
        "name": "Jobicy",
        "base_url": "https://jobicy.com/api/v2/remote-jobs",
        "requires_api_key": False,
        "attribution_text": "Jobs via Jobicy (jobicy.com)",
    },
    {
        "slug": "adzuna_in",
        "name": "Adzuna India",
        "base_url": "https://api.adzuna.com/v1/api/jobs/in/search",
        "requires_api_key": True,
        "attribution_text": "Jobs powered by Adzuna (adzuna.in)",
    },
    {
        "slug": "jooble_in",
        "name": "Jooble India",
        "base_url": "https://in.jooble.org/api",
        "requires_api_key": True,
        "attribution_text": "Jobs powered by Jooble (in.jooble.org)",
    },
]


def seed_job_sources(db: Session, settings: Settings | None = None) -> Dict[str, JobSource]:
    """Ensure canonical external job sources exist and reflect key configuration state."""
    existing = {
        src.slug: src for src in db.execute(select(JobSource)).scalars().all()
    }
    changed = False
    for entry in CANONICAL_JOB_SOURCES:
        slug = str(entry["slug"])
        if slug not in existing:
            src = JobSource(
                slug=slug,
                name=str(entry["name"]),
                base_url=str(entry["base_url"]),
                requires_api_key=bool(entry["requires_api_key"]),
                is_enabled=True,
                availability_status="available",
                attribution_text=str(entry["attribution_text"]),
            )
            db.add(src)
            existing[slug] = src
            changed = True

    if settings is not None:
        adzuna_ok = bool(settings.ADZUNA_APP_ID.strip() and settings.ADZUNA_APP_KEY.strip())
        jooble_ok = bool(settings.JOOBLE_API_KEY.strip())
        for slug, configured in (("adzuna_in", adzuna_ok), ("jooble_in", jooble_ok)):
            src = existing[slug]
            target_status = "available" if configured else "unconfigured"
            if src.availability_status in ("available", "unconfigured") and src.availability_status != target_status:
                src.availability_status = target_status
                changed = True

    if changed:
        db.commit()
        for src in existing.values():
            db.refresh(src)
    return existing

