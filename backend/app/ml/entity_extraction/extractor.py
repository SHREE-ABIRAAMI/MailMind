"""Context-aware structured recruitment information extraction with evidence traceability."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import re
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import dateparser

_GENERIC_OR_ATS_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "proton.me",
    "icloud.com",
    "greenhouse.io",
    "lever.co",
    "hire.lever.co",
    "workday.com",
    "myworkday.com",
    "ashbyhq.com",
    "smartrecruiters.com",
    "bamboohr.com",
    "rippling.com",
    "deel.com",
    "icims.com",
    "indeed.com",
    "linkedin.com",
    "naukri.com",
    "internshala.com",
    "unstop.com",
    "hackerrank.com",
    "codility.com",
    "codesignal.com",
    "mettl.com",
    "testgorilla.com",
    "hackerearth.com",
    "qualified.io",
    "springverify.com",
    "authbridge.com",
    "hireright.com",
}

_TZ_OFFSETS: Dict[str, str] = {
    "IST": "Asia/Kolkata",
    "UTC": "UTC",
    "GMT": "UTC",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "CST": "America/Chicago",
    "CET": "Europe/Berlin",
    "CEST": "Europe/Berlin",
}

_MEETING_URL_RE = re.compile(
    r"https?://(?:meet\.google\.com|[\w.-]*zoom\.us|teams\.microsoft\.com|[\w.-]*webex\.com|coderpad\.io|meet\.jit\.si)/[^\s<>\"')]+",
    re.IGNORECASE,
)
_ASSESSMENT_URL_RE = re.compile(
    r"https?://(?:[\w.-]*hackerrank\.com|app\.codility\.com|app\.codesignal\.com|[\w.-]*mettl\.com|[\w.-]*testgorilla\.com|[\w.-]*hackerearth\.com|[\w.-]*qualified\.io)/[^\s<>\"')]+",
    re.IGNORECASE,
)
_JOB_ID_RE = re.compile(
    r"\b(?:Job\s*ID|Req(?:uisition)?(?:\s*ID|\s*#)?)\s*[:#-]?\s*([A-Z]{1,6}-?\d{2,10}|\d{4,10})\b",
    re.IGNORECASE,
)
_APP_REF_RE = re.compile(
    r"\b(?:Application\s*(?:Ref(?:erence)?|ID)|Reference(?:\s*ID|\s*#)?|Ref\s*#)\s*[:#-]?\s*([A-Z0-9-]{3,20})\b",
    re.IGNORECASE,
)
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}")
_TZ_RE = re.compile(r"\b(IST|UTC|GMT|EST|EDT|PST|PDT|CST|CET|CEST|Asia/Kolkata)\b")

_COMPANY_PATTERNS = [
    re.compile(r"\b(?:applying to|application to|application at|interview with|interviewing with|offer from|welcome to|reaching out from)\s+([A-Z][A-Za-z0-9&. ]{1,40}?)(?=[.!,\n(]| for | role| team| scheduled| on | via | regarding|$)"),
    re.compile(r"\b(?:position at|role at|opening at|opportunity at|assessment for)\s+([A-Z][A-Za-z0-9&. ]{1,40}?)(?=[.!,\n(]|$|\s+via\b|\s+scheduled\b)"),
    re.compile(r"\b([A-Z][A-Za-z0-9&.]{1,30})\s+invites you\b"),
    re.compile(r"\bAssessment\s*[-–]\s*([A-Z][A-Za-z0-9&. ]{2,40})$", re.MULTILINE),
]

_ROLE_PATTERNS = [
    re.compile(r"\bfor\s+(?:the\s+)?([A-Z][A-Za-z0-9/+#& -]{2,60}?)\s+(?:role|position|opening|internship)\b"),
    re.compile(r"[-–:]\s*([A-Z][A-Za-z0-9/+#& -]{3,60}?(?:Engineer|Developer|Analyst|Intern|Scientist|Architect|Manager|Designer|Consultant|Lead|Specialist)(?:\s*[I123]+)?)(?:\s*\(|$|\n)"),
]

_DATE_PHRASE_RE = re.compile(
    r"\b(?:(?:rescheduled|moved|shifted|scheduled|confirmed|deadline|due|before|by|on|for)\s+(?:to|for|on|before|by)?\s*)?"
    r"((?:tomorrow|today|next\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?:,?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,?\s+\d{4})?)?|"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,?\s+\d{4})?|"
    r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})"
    r"(?:\s*(?:at|@|,)?\s*\d{1,2}(?::\d{2})?\s*(?:am|pm)?(?:\s*(?:IST|UTC|GMT|EST|EDT|PST|PDT|CST|CET))?)?)",
    re.IGNORECASE,
)

_TIME_ONLY_RE = re.compile(
    r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)(?:\s*(?:IST|UTC|GMT|EST|EDT|PST|PDT|CST|CET))?)\b",
    re.IGNORECASE,
)

_LOCATION_RE = re.compile(
    r"\b(?:in|location\s*:)\s*(Bengaluru|Bangalore|Pune|Hyderabad|Mumbai|Chennai|Delhi|NCR|Gurugram|Noida|India|Remote|Hybrid)\b",
    re.IGNORECASE,
)


@dataclass
class ExtractionOutput:
    extracted_fields: Dict[str, Any] = field(default_factory=dict)
    evidence_spans: Dict[str, Dict[str, str]] = field(default_factory=dict)
    field_confidence: Dict[str, float] = field(default_factory=dict)
    thread_context_used: bool = False


def _clean_entity_name(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", raw).strip(" .,:;-")
    cleaned = re.sub(
        r"\b(Careers|Talent|Talent Team|Recruiting|Recruitment|Hiring|HR|People Ops|Onboarding)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip(" .,:;-")
    return cleaned


def _extract_company(
    subject: str, body: str, sender: str, sender_email: str
) -> Tuple[Optional[str], Optional[Dict[str, str]], float]:
    combined = f"{subject}\n{body[:2500]}"
    for pattern in _COMPANY_PATTERNS:
        m = pattern.search(combined)
        if m:
            candidate = _clean_entity_name(m.group(1))
            if 2 <= len(candidate) <= 45:
                src = "subject" if m.group(0) in subject else "body"
                return candidate, {"snippet": m.group(0).strip(), "source": src}, 0.90

    # Corporate domain fallback takes precedence over unlabelled human sender display names
    domain = sender_email.split("@")[-1].lower() if "@" in sender_email else ""
    if domain and domain not in _GENERIC_OR_ATS_DOMAINS:
        org_label = domain.split(".")[0]
        if len(org_label) >= 2:
            return org_label.capitalize(), {"snippet": sender_email, "source": "sender"}, 0.80

    # Sender display name (e.g. "Razorpay Talent Team") when explicit recruiting suffix was present
    display_name = sender.split("<")[0].strip().strip('"')
    has_org_cue = bool(
        re.search(r"\b(Careers|Talent|Recruiting|Recruitment|Hiring|HR|Onboarding|Inc|Corp|Labs|AI)\b", display_name, re.I)
    )
    cleaned_display = _clean_entity_name(display_name)
    if (
        has_org_cue
        and cleaned_display
        and cleaned_display.lower()
        not in (
            "talent acquisition",
            "hr operations",
            "hiring team",
            "recruiting team",
            "people ops",
            "greenhouse",
            "lever hire",
            "workday",
        )
        and len(cleaned_display.split()) <= 3
    ):
        if domain and domain not in _GENERIC_OR_ATS_DOMAINS:
            return cleaned_display, {"snippet": sender, "source": "sender"}, 0.82

    return None, None, 0.0


def _extract_job_role(
    subject: str, body: str
) -> Tuple[Optional[str], Optional[Dict[str, str]], float]:
    for pattern in _ROLE_PATTERNS:
        m = pattern.search(subject)
        if m:
            role = m.group(1).strip(" -–:,.")
            if 3 <= len(role) <= 65 and not re.search(r"\b(rescheduled|cancelled|received|round)\b", role.lower()):
                return role, {"snippet": m.group(0).strip(), "source": "subject"}, 0.88

    m_body = _ROLE_PATTERNS[0].search(body[:2500])
    if m_body:
        role = m_body.group(1).strip(" -–:,.")
        if 3 <= len(role) <= 65:
            return role, {"snippet": m_body.group(0).strip(), "source": "body"}, 0.84
    return None, None, 0.0


def _extract_datetime_info(
    *,
    intent: str,
    subject: str,
    body: str,
    received_at: datetime,
) -> Dict[str, Any]:
    text = f"{subject}\n{body[:3000]}"
    tz_match = _TZ_RE.search(text)
    tz_label = tz_match.group(1) if tz_match else None
    zone_name = _TZ_OFFSETS.get(tz_label, "UTC") if tz_label else "UTC"

    base_dt = received_at.astimezone(ZoneInfo(zone_name)).replace(tzinfo=None)
    candidates = [m for m in _DATE_PHRASE_RE.finditer(text)]

    # For rescheduled emails, prefer the clause mentioning rescheduled/moved/shifted/new
    selected_match = None
    if intent == "interview_rescheduling":
        for m in candidates:
            full = m.group(0).lower()
            if any(k in full for k in ("rescheduled", "moved", "shifted", "revised", "to ")):
                selected_match = m
                break
    if selected_match is None and candidates:
        selected_match = candidates[0]

    parsed_dt: Optional[datetime] = None
    raw_phrase: Optional[str] = None
    has_explicit_time = False
    ambiguous = False

    if selected_match:
        raw_phrase = selected_match.group(1).strip()
        # Flag vague numeric slash dates like 05/06/2026 where day<=12 and month<=12
        slash_m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})", raw_phrase)
        if slash_m and int(slash_m.group(1)) <= 12 and int(slash_m.group(2)) <= 12:
            ambiguous = True

        parsed_dt = dateparser.parse(
            raw_phrase,
            settings={
                "RELATIVE_BASE": base_dt,
                "PREFER_DATES_FROM": "future",
                "DATE_ORDER": "DMY",
            },
        )
        has_explicit_time = bool(_TIME_ONLY_RE.search(raw_phrase))
    else:
        time_only = _TIME_ONLY_RE.search(text)
        if time_only:
            raw_phrase = time_only.group(1).strip()
            has_explicit_time = True
            if "tomorrow" in text.lower():
                parsed_dt = dateparser.parse(
                    f"tomorrow {raw_phrase}",
                    settings={"RELATIVE_BASE": base_dt, "PREFER_DATES_FROM": "future"},
                )
            elif "today" in text.lower():
                parsed_dt = dateparser.parse(
                    f"today {raw_phrase}",
                    settings={"RELATIVE_BASE": base_dt},
                )

    if parsed_dt is not None and not has_explicit_time:
        # Also check nearby time expression
        time_near = _TIME_ONLY_RE.search(text)
        if time_near:
            t_parsed = dateparser.parse(time_near.group(1))
            if t_parsed:
                parsed_dt = parsed_dt.replace(hour=t_parsed.hour, minute=t_parsed.minute)
                has_explicit_time = True

    iso_utc: Optional[str] = None
    iso_date: Optional[str] = None
    iso_time: Optional[str] = None
    if parsed_dt is not None:
        aware_local = parsed_dt.replace(tzinfo=ZoneInfo(zone_name))
        iso_utc = aware_local.astimezone(timezone.utc).isoformat()
        iso_date = aware_local.date().isoformat()
        if has_explicit_time:
            iso_time = aware_local.strftime("%H:%M")

    return {
        "raw_phrase": raw_phrase,
        "timezone": tz_label,
        "iso_utc": iso_utc,
        "iso_date": iso_date,
        "iso_time": iso_time,
        "ambiguous": ambiguous,
    }


def _determine_next_action(intent: str, fields: Dict[str, Any]) -> str:
    actions = {
        "job_opportunity_alert": "Review recommended job openings and apply if aligned.",
        "recruiter_outreach": "Reply to recruiter with resume, notice period, and availability.",
        "application_acknowledgement": "Track application status; no immediate action required.",
        "shortlisting_update": "Watch inbox for upcoming assessment or interview scheduling.",
        "assessment_invitation": "Complete the online assessment before the deadline.",
        "technical_interview_invitation": "Prepare for technical round and join meeting link at scheduled time.",
        "hr_interview_invitation": "Join HR screening call at scheduled time.",
        "next_round_notification": "Confirm availability or prepare for the next interview round.",
        "interview_rescheduling": "Update calendar with the rescheduled interview date and time.",
        "interview_cancellation": "Note that the scheduled interview was cancelled.",
        "rejection_email": "Archive outcome; no further action required.",
        "offer_letter": "Review compensation terms and respond before offer deadline.",
        "document_verification": "Upload requested KYC, academic, and employment documents.",
        "onboarding_instructions": "Complete pre-joining onboarding checklist before start date.",
    }
    base = actions.get(intent, "Review recruitment email.")
    if intent == "assessment_invitation" and fields.get("assessment_deadline"):
        return f"Complete online assessment before {fields['assessment_deadline'][:10]}."
    return base


def extract_recruitment_information(
    *,
    email_id: str,
    subject: str,
    body_text: str,
    sender: str,
    sender_email: str,
    received_at: datetime,
    intent: str,
    stage: str,
    thread_messages: Optional[List[Dict[str, Any]]] = None,
) -> ExtractionOutput:
    """Extract structured recruitment entities with thread context fallback and verbatim evidence."""
    fields: Dict[str, Any] = {
        "company_name": None,
        "job_role": None,
        "job_id": None,
        "application_reference": None,
        "location": None,
        "employment_type": None,
        "recruitment_stage": stage,
        "assessment_deadline": None,
        "interview_date": None,
        "interview_time": None,
        "interview_datetime_utc": None,
        "timezone": None,
        "date_ambiguous": False,
        "event_status": None,
        "meeting_link": None,
        "assessment_link": None,
        "recruiter_contact": {"name": None, "email": None, "phone": None},
        "required_next_action": None,
        "source_email_id": email_id,
    }
    evidence: Dict[str, Dict[str, str]] = {}
    confidence: Dict[str, float] = {}
    thread_context_used = False

    combined = f"{subject}\n{body_text}"

    # 1. Company & Job Role
    company, comp_ev, comp_conf = _extract_company(subject, body_text, sender, sender_email)
    if company and comp_ev:
        fields["company_name"] = company
        evidence["company_name"] = comp_ev
        confidence["company_name"] = comp_conf

    role, role_ev, role_conf = _extract_job_role(subject, body_text)
    if role and role_ev:
        fields["job_role"] = role
        evidence["job_role"] = role_ev
        confidence["job_role"] = role_conf

    # Thread context fallback when reply omits company or role
    if thread_messages and (fields["company_name"] is None or fields["job_role"] is None):
        for prev in reversed(thread_messages):
            p_subj = str(prev.get("subject") or "")
            p_body = str(prev.get("body_text") or "")
            p_sender = str(prev.get("sender") or "")
            p_semail = str(prev.get("sender_email") or "")
            if fields["company_name"] is None:
                c2, ev2, conf2 = _extract_company(p_subj, p_body, p_sender, p_semail)
                if c2 and ev2:
                    fields["company_name"] = c2
                    evidence["company_name"] = {
                        "snippet": ev2["snippet"],
                        "source": "thread_context",
                    }
                    confidence["company_name"] = round(conf2 * 0.9, 2)
                    thread_context_used = True
            if fields["job_role"] is None:
                r2, ev2, conf2 = _extract_job_role(p_subj, p_body)
                if r2 and ev2:
                    fields["job_role"] = r2
                    evidence["job_role"] = {
                        "snippet": ev2["snippet"],
                        "source": "thread_context",
                    }
                    confidence["job_role"] = round(conf2 * 0.9, 2)
                    thread_context_used = True

    # 2. IDs & References
    jid = _JOB_ID_RE.search(combined)
    if jid:
        fields["job_id"] = jid.group(1)
        evidence["job_id"] = {"snippet": jid.group(0), "source": "subject" if jid.group(0) in subject else "body"}
        confidence["job_id"] = 0.92

    aref = _APP_REF_RE.search(combined)
    if aref:
        fields["application_reference"] = aref.group(1)
        evidence["application_reference"] = {"snippet": aref.group(0), "source": "body"}
        confidence["application_reference"] = 0.90

    # 3. Location & Employment Type
    loc_m = _LOCATION_RE.search(combined)
    if loc_m:
        fields["location"] = loc_m.group(1)
        evidence["location"] = {"snippet": loc_m.group(0), "source": "body"}
        confidence["location"] = 0.85

    low_all = combined.lower()
    if "internship" in low_all or "intern " in low_all:
        fields["employment_type"] = "internship"
    elif "contract" in low_all or "freelance" in low_all:
        fields["employment_type"] = "contract"
    elif "full-time" in low_all or "full time" in low_all or intent == "offer_letter":
        fields["employment_type"] = "full_time"

    # 4. Links
    meet_m = _MEETING_URL_RE.search(combined)
    if meet_m:
        fields["meeting_link"] = meet_m.group(0).rstrip(".,)")
        evidence["meeting_link"] = {"snippet": fields["meeting_link"], "source": "body"}
        confidence["meeting_link"] = 0.96

    assess_m = _ASSESSMENT_URL_RE.search(combined)
    if assess_m:
        fields["assessment_link"] = assess_m.group(0).rstrip(".,)")
        evidence["assessment_link"] = {"snippet": fields["assessment_link"], "source": "body"}
        confidence["assessment_link"] = 0.96

    # 5. Recruiter Contact
    sender_name = sender.split("<")[0].strip().strip('"')
    is_noreply = any(tok in sender_email.lower() for tok in ("noreply", "no-reply", "donotreply", "notifications"))
    phone_m = _PHONE_RE.search(body_text[:2500])
    fields["recruiter_contact"] = {
        "name": sender_name if sender_name and not is_noreply else None,
        "email": sender_email if sender_email and not is_noreply else None,
        "phone": phone_m.group(0).strip() if phone_m else None,
    }
    if fields["recruiter_contact"]["email"]:
        evidence["recruiter_contact"] = {"snippet": sender, "source": "sender"}
        confidence["recruiter_contact"] = 0.85

    # 6. Date / Time / Event Status
    dt_info = _extract_datetime_info(
        intent=intent, subject=subject, body=body_text, received_at=received_at
    )
    fields["timezone"] = dt_info["timezone"]
    fields["date_ambiguous"] = dt_info["ambiguous"]

    if intent == "interview_cancellation":
        fields["event_status"] = "cancelled"
        if dt_info["iso_date"]:
            fields["interview_date"] = dt_info["iso_date"]
            fields["interview_time"] = dt_info["iso_time"]
            fields["interview_datetime_utc"] = dt_info["iso_utc"]
    elif intent == "assessment_invitation":
        if dt_info["iso_utc"] or dt_info["iso_date"]:
            fields["assessment_deadline"] = dt_info["iso_utc"] or dt_info["iso_date"]
            evidence["assessment_deadline"] = {
                "snippet": dt_info["raw_phrase"] or "",
                "source": "body",
            }
            confidence["assessment_deadline"] = 0.80 if dt_info["ambiguous"] else 0.90
    elif intent in (
        "technical_interview_invitation",
        "hr_interview_invitation",
        "next_round_notification",
        "interview_rescheduling",
    ):
        fields["event_status"] = "rescheduled" if intent == "interview_rescheduling" else "scheduled"
        if dt_info["iso_date"]:
            fields["interview_date"] = dt_info["iso_date"]
            fields["interview_time"] = dt_info["iso_time"]
            fields["interview_datetime_utc"] = dt_info["iso_utc"]
            evidence["interview_date"] = {
                "snippet": dt_info["raw_phrase"] or "",
                "source": "body" if (dt_info["raw_phrase"] or "") in body_text else "subject",
            }
            confidence["interview_date"] = 0.78 if dt_info["ambiguous"] else 0.90

    fields["required_next_action"] = _determine_next_action(intent, fields)

    return ExtractionOutput(
        extracted_fields=fields,
        evidence_spans=evidence,
        field_confidence=confidence,
        thread_context_used=thread_context_used,
    )
