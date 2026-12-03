"""Database seeding for canonical 12 email categories."""

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.email_models import EmailCategory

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
