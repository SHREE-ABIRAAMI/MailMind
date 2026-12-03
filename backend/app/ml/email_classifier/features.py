"""Text preprocessing and metadata feature engineering for email classification."""

import re
from typing import Any, Dict, Iterable, List
from urllib.parse import urlparse

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

CANONICAL_SLUGS: List[str] = [
    "personal",
    "recruitment",
    "promotions",
    "finance",
    "education",
    "shopping",
    "travel",
    "professional",
    "social",
    "security",
    "spam",
    "others",
]

_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^\w\s@.-]")
_REPLY_QUOTE_RE = re.compile(r"(?m)^>.*$")


def normalize_email_text(text: str) -> str:
    """Normalize text while preserving domain cues from URLs."""
    if not text:
        return ""
    cleaned = _REPLY_QUOTE_RE.sub(" ", text)

    def _replace_url(match: re.Match[str]) -> str:
        raw = match.group(0)
        try:
            host = (urlparse(raw).hostname or "").lower().replace(".", "_")
            return f" url_{host} " if host else " url_link "
        except Exception:
            return " url_link "

    cleaned = _URL_RE.sub(_replace_url, cleaned)
    cleaned = cleaned.lower()
    cleaned = _NON_WORD_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned)
    return cleaned.strip()


def extract_sender_tokens(sender: str, sender_email: str = "") -> str:
    """Extract sender domain and local-part signals (e.g., noreply, hr, careers)."""
    combined = f"{sender or ''} {sender_email or ''}".lower()
    tokens: List[str] = []
    match = re.search(r"([a-z0-9._%+-]+)@([a-z0-9.-]+\.[a-z]{2,})", combined)
    if match:
        local_part, domain = match.group(1), match.group(2)
        tokens.append(f"sender_domain_{domain.replace('.', '_')}")
        root_domain = ".".join(domain.split(".")[-2:])
        tokens.append(f"sender_root_{root_domain.replace('.', '_')}")
        if any(k in local_part for k in ("noreply", "no-reply", "donotreply")):
            tokens.append("sender_noreply")
        if any(k in local_part for k in ("careers", "jobs", "talent", "recruit", "hr")):
            tokens.append("sender_recruiting_alias")
        if any(k in local_part for k in ("security", "alert", "auth", "verify")):
            tokens.append("sender_security_alias")
        if any(k in local_part for k in ("billing", "invoice", "bank", "alerts")):
            tokens.append("sender_finance_alias")
    return " ".join(tokens)


class EmailTextSelector(BaseEstimator, TransformerMixin):
    """Selects and normalizes a specific text field ('subject_meta' or 'body') from records."""

    def __init__(self, field: str):
        self.field = field

    def fit(self, X: Iterable[Dict[str, Any]], y: Any = None) -> "EmailTextSelector":
        return self

    def transform(self, X: Iterable[Dict[str, Any]]) -> List[str]:
        outputs: List[str] = []
        for item in X:
            if self.field == "subject_meta":
                subj = normalize_email_text(str(item.get("subject") or ""))
                sender_toks = extract_sender_tokens(
                    str(item.get("sender") or ""),
                    str(item.get("sender_email") or ""),
                )
                outputs.append(f"{subj} {sender_toks}".strip())
            else:
                body = normalize_email_text(str(item.get("body_text") or ""))
                outputs.append(body[:6000])
        return outputs


class EmailNumericFeatureExtractor(BaseEstimator, TransformerMixin):
    """Extracts lightweight structural and header signals as numeric features."""

    def fit(self, X: Iterable[Dict[str, Any]], y: Any = None) -> "EmailNumericFeatureExtractor":
        return self

    def transform(self, X: Iterable[Dict[str, Any]]) -> np.ndarray:
        rows: List[List[float]] = []
        for item in X:
            headers = item.get("raw_headers") or {}
            sender = f"{item.get('sender', '')} {item.get('sender_email', '')}".lower()
            subject = str(item.get("subject") or "").lower()
            body = str(item.get("body_text") or "").lower()

            has_unsubscribe = 1.0 if ("list-unsubscribe" in headers or "unsubscribe" in body) else 0.0
            is_auto = 1.0 if ("auto-submitted" in headers or "noreply" in sender or "no-reply" in sender) else 0.0
            has_attachments = 1.0 if item.get("has_attachments") else 0.0
            has_otp_code = 1.0 if re.search(r"\b(otp|verification code|2fa|one-time password)\b", f"{subject} {body}") else 0.0
            has_money_cue = 1.0 if re.search(r"(\$|₹|inr|usd|invoice|statement|debited|credited)", f"{subject} {body}") else 0.0
            has_interview_cue = 1.0 if re.search(r"\b(interview|shortlisted|assessment|coding challenge|offer letter|application received|recruiter)\b", f"{subject} {body}") else 0.0
            has_promo_cue = 1.0 if re.search(r"\b(% off|discount|sale ends|promo code|limited time|flash deal)\b", f"{subject} {body}") else 0.0
            has_travel_cue = 1.0 if re.search(r"\b(pnr|boarding pass|flight|itinerary|check-in|hotel reservation)\b", f"{subject} {body}") else 0.0
            has_order_cue = 1.0 if re.search(r"\b(order #|shipped|out for delivery|tracking number|delivered)\b", f"{subject} {body}") else 0.0
            subject_len = min(len(subject) / 120.0, 1.0)
            body_len = min(len(body) / 2500.0, 1.0)

            rows.append(
                [
                    has_unsubscribe,
                    is_auto,
                    has_attachments,
                    has_otp_code,
                    has_money_cue,
                    has_interview_cue,
                    has_promo_cue,
                    has_travel_cue,
                    has_order_cue,
                    subject_len,
                    body_len,
                ]
            )
        return np.asarray(rows, dtype=np.float64)

