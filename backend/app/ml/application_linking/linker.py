"""Confidence-based email-to-application matching with multi-candidate disambiguation."""

from dataclasses import dataclass, field
from typing import List, Optional

from rapidfuzz import fuzz

from app.repositories.job_repository import normalize_company_name, normalize_job_title


@dataclass
class EmailLinkInput:
    email_id: str
    company_name: Optional[str] = None
    job_role: Optional[str] = None
    job_id: Optional[str] = None
    application_reference: Optional[str] = None
    recruiter_email: Optional[str] = None
    thread_linked_application_id: Optional[str] = None


@dataclass
class ApplicationCandidateInput:
    application_id: str
    company_name: str
    role_title: str
    external_job_ref: Optional[str] = None
    application_reference: Optional[str] = None
    known_recruiter_emails: List[str] = field(default_factory=list)


@dataclass
class CandidateMatchScore:
    application_id: str
    company_name: str
    role_title: str
    score: float
    reasons: List[str] = field(default_factory=list)


@dataclass
class AssociationDecision:
    status: str  # auto_linked | needs_confirmation | unlinked
    matched_application_id: Optional[str]
    confidence_score: float
    reasons: List[str]
    candidates: List[CandidateMatchScore]


def score_email_to_applications(
    email_in: EmailLinkInput,
    applications: List[ApplicationCandidateInput],
) -> AssociationDecision:
    """Match a recruitment email against candidate applications without false merges."""
    if not applications:
        return AssociationDecision(
            status="unlinked",
            matched_application_id=None,
            confidence_score=0.0,
            reasons=["No existing applications to match against."],
            candidates=[],
        )

    scored: List[CandidateMatchScore] = []
    norm_e_comp = normalize_company_name(email_in.company_name or "")
    norm_e_role = normalize_job_title(email_in.job_role or "")

    for app in applications:
        reasons: List[str] = []
        score = 0.0

        # 1. Thread continuity
        if (
            email_in.thread_linked_application_id
            and email_in.thread_linked_application_id == app.application_id
        ):
            score = max(score, 0.96)
            reasons.append("Email belongs to the same Gmail thread as a linked email")

        # 2. Exact Job ID or Application Reference
        if email_in.job_id and app.external_job_ref:
            if email_in.job_id.strip().lower() == app.external_job_ref.strip().lower():
                score = max(score, 0.96)
                reasons.append(f"Exact Job ID match ({email_in.job_id})")
            else:
                # Conflicting explicit Job IDs at same company -> prevent wrong auto-link
                score -= 0.50
                reasons.append(f"Job ID mismatch ({email_in.job_id} vs {app.external_job_ref})")

        if email_in.application_reference and app.application_reference:
            if (
                email_in.application_reference.strip().lower()
                == app.application_reference.strip().lower()
            ):
                score = max(score, 0.96)
                reasons.append(f"Exact Application Ref match ({email_in.application_reference})")

        # 3. Company + Role similarity
        norm_a_comp = normalize_company_name(app.company_name)
        norm_a_role = normalize_job_title(app.role_title)

        comp_sim = (
            fuzz.token_sort_ratio(norm_e_comp, norm_a_comp) / 100.0
            if norm_e_comp and norm_a_comp
            else 0.0
        )
        role_sim = (
            fuzz.token_set_ratio(norm_e_role, norm_a_role) / 100.0
            if norm_e_role and norm_a_role
            else None
        )

        if comp_sim >= 0.78:
            if role_sim is not None:
                if role_sim >= 0.60:
                    cr_score = (0.52 * comp_sim) + (0.48 * role_sim)
                    score = max(score, cr_score)
                    reasons.append(
                        f"Company ({int(comp_sim*100)}%) & Role ({int(role_sim*100)}%) match"
                    )
                else:
                    # Same company, low role similarity -> cap below auto-link to ask user
                    cr_score = min(0.62, 0.55 * comp_sim + 0.15 * role_sim)
                    score = max(score, cr_score)
                    reasons.append(
                        f"Company match ({int(comp_sim*100)}%), different role title"
                    )
            else:
                # Email lacked explicit role -> moderate confidence, needs confirmation if multiple
                cr_score = min(0.79, 0.78 * comp_sim)
                score = max(score, cr_score)
                reasons.append(f"Company match ({int(comp_sim*100)}%), role unspecified in email")

        # 4. Recruiter historical context
        if email_in.recruiter_email and app.known_recruiter_emails:
            if email_in.recruiter_email.lower() in [
                e.lower() for e in app.known_recruiter_emails
            ]:
                score = min(0.98, max(score, 0.72) + 0.12)
                reasons.append("Matched known recruiter contact")

        score = round(max(0.0, min(1.0, score)), 4)
        if score >= 0.50:
            scored.append(
                CandidateMatchScore(
                    application_id=app.application_id,
                    company_name=app.company_name,
                    role_title=app.role_title,
                    score=score,
                    reasons=reasons,
                )
            )

    if not scored:
        return AssociationDecision(
            status="unlinked",
            matched_application_id=None,
            confidence_score=0.0,
            reasons=["No existing application exceeded similarity threshold."],
            candidates=[],
        )

    scored.sort(key=lambda c: c.score, reverse=True)
    top = scored[0]
    margin = top.score - (scored[1].score if len(scored) > 1 else 0.0)

    if top.score >= 0.78 and (len(scored) == 1 or margin >= 0.15):
        return AssociationDecision(
            status="auto_linked",
            matched_application_id=top.application_id,
            confidence_score=top.score,
            reasons=top.reasons,
            candidates=scored[:5],
        )

    return AssociationDecision(
        status="needs_confirmation",
        matched_application_id=None,
        confidence_score=top.score,
        reasons=top.reasons + (
            ["Multiple plausible applications found; user confirmation requested."]
            if len(scored) > 1
            else ["Moderate match confidence; user confirmation requested."]
        ),
        candidates=scored[:5],
    )

