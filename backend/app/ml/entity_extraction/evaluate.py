"""Offline evaluation for entity extraction precision/recall/F1 and date/time accuracy."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List

from app.ml.entity_extraction.extractor import extract_recruitment_information

ROOT_DIR = Path(__file__).resolve().parents[4]
EXTRACTION_EVAL_PATH = ROOT_DIR / "ml_artifacts" / "entity_extraction_eval.json"


def evaluate_entity_extractor(output_path: Path = EXTRACTION_EVAL_PATH) -> Dict[str, Any]:
    """Evaluate structured field extraction and relative/rescheduled date parsing."""
    base_dt = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
    cases: List[Dict[str, Any]] = [
        {
            "email_id": "e1",
            "subject": "Technical Interview Round 1 - Backend Engineer",
            "body_text": (
                "Hi, Razorpay invites you to Technical Interview Round 1 on Dec 14, 2026 at 3:00 PM IST "
                "via https://meet.google.com/abc-defg-hij (Job ID: RZP-4412)."
            ),
            "sender": "Anjali Deshmukh <anjali@razorpay.com>",
            "sender_email": "anjali@razorpay.com",
            "received_at": base_dt,
            "intent": "technical_interview_invitation",
            "stage": "Technical Interview",
            "thread_messages": [],
            "expected": {
                "company_name": "Razorpay",
                "job_role": "Backend Engineer",
                "job_id": "RZP-4412",
                "meeting_link": "https://meet.google.com/abc-defg-hij",
                "timezone": "IST",
                "interview_date": "2026-12-14",
                "interview_time": "15:00",
            },
        },
        {
            "email_id": "e2",
            "subject": "Invitation: Python Assessment - FinTech Corp",
            "body_text": "Complete your assessment at https://www.hackerrank.com/tests/xyz before tomorrow at 6:00 PM IST.",
            "sender": "HackerRank <noreply@hackerrank.com>",
            "sender_email": "noreply@hackerrank.com",
            "received_at": base_dt,
            "intent": "assessment_invitation",
            "stage": "Assessment Invited",
            "thread_messages": [],
            "expected": {
                "company_name": "FinTech Corp",
                "assessment_link": "https://www.hackerrank.com/tests/xyz",
                "timezone": "IST",
                "assessment_deadline_date": "2026-12-11",
            },
        },
        {
            "email_id": "e3",
            "subject": "Re: Interview Rescheduled",
            "body_text": "Your interview has been rescheduled to 2026-12-18 at 11:30 AM UTC.",
            "sender": "Talent Ops <hr@greenhouse.io>",
            "sender_email": "hr@greenhouse.io",
            "received_at": base_dt,
            "intent": "interview_rescheduling",
            "stage": "Interview Rescheduled",
            "thread_messages": [
                {
                    "subject": "Technical Interview - ML Engineer",
                    "body_text": "Thank you for applying to Acme AI for the ML Engineer position.",
                    "sender": "Acme AI <recruiting@acmeai.com>",
                    "sender_email": "recruiting@acmeai.com",
                }
            ],
            "expected": {
                "company_name": "Acme AI",
                "job_role": "ML Engineer",
                "timezone": "UTC",
                "interview_date": "2026-12-18",
                "interview_time": "11:30",
            },
        },
    ]

    entity_keys = ("company_name", "job_role", "job_id", "meeting_link", "assessment_link", "timezone")
    tp = fp = fn = 0
    date_checks = 0
    date_correct = 0

    for c in cases:
        out = extract_recruitment_information(
            email_id=c["email_id"],
            subject=c["subject"],
            body_text=c["body_text"],
            sender=c["sender"],
            sender_email=c["sender_email"],
            received_at=c["received_at"],
            intent=c["intent"],
            stage=c["stage"],
            thread_messages=c["thread_messages"],
        )
        fields = out.extracted_fields
        exp = c["expected"]

        for key in entity_keys:
            pred_val = fields.get(key)
            exp_val = exp.get(key)
            if exp_val is not None and pred_val is not None:
                if str(pred_val).lower() == str(exp_val).lower():
                    tp += 1
                else:
                    fp += 1
                    fn += 1
            elif exp_val is not None and pred_val is None:
                fn += 1
            elif exp_val is None and pred_val is not None:
                fp += 1

        if "interview_date" in exp:
            date_checks += 1
            if fields.get("interview_date") == exp["interview_date"] and fields.get("interview_time") == exp.get("interview_time"):
                date_correct += 1
        if "assessment_deadline_date" in exp:
            date_checks += 1
            dl = str(fields.get("assessment_deadline") or "")
            if dl.startswith(exp["assessment_deadline_date"]):
                date_correct += 1

    precision = round(tp / max(1, tp + fp), 4)
    recall = round(tp / max(1, tp + fn), 4)
    f1 = round((2 * precision * recall) / max(1e-9, precision + recall), 4)
    date_acc = round(date_correct / max(1, date_checks), 4)

    summary = {
        "component": "MailMind Context-Aware Recruitment Extractor v1.0",
        "cases": len(cases),
        "entity_metrics": {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
        },
        "datetime_accuracy": date_acc,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate_entity_extractor(), indent=2))

