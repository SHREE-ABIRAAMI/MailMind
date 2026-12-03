"""Offline evaluation for email-to-application matching precision, recall, and false association rate."""

import json
from pathlib import Path
from typing import Any, Dict

from app.ml.application_linking.linker import (
    ApplicationCandidateInput,
    EmailLinkInput,
    score_email_to_applications,
)

ROOT_DIR = Path(__file__).resolve().parents[4]
LINKING_EVAL_PATH = ROOT_DIR / "ml_artifacts" / "email_app_matching_eval.json"


def evaluate_application_linker(output_path: Path = LINKING_EVAL_PATH) -> Dict[str, Any]:
    apps = [
        ApplicationCandidateInput(
            application_id="app_rzp_be",
            company_name="Razorpay",
            role_title="Backend Software Engineer",
            external_job_ref="RZP-4412",
            application_reference="APP-101",
            known_recruiter_emails=["anjali@razorpay.com"],
        ),
        ApplicationCandidateInput(
            application_id="app_rzp_ml",
            company_name="Razorpay",
            role_title="Machine Learning Engineer",
            external_job_ref="RZP-5500",
            application_reference="APP-102",
        ),
        ApplicationCandidateInput(
            application_id="app_swiggy",
            company_name="Swiggy",
            role_title="Data Engineer",
            external_job_ref="SWG-310",
        ),
    ]

    # Ground truth: expected_auto_id (None means should NOT auto-link)
    cases = [
        {
            "name": "exact_job_id",
            "email": EmailLinkInput(email_id="e1", company_name="Razorpay", job_role="Backend Software Engineer", job_id="RZP-4412"),
            "expected_auto_id": "app_rzp_be",
            "expected_status": "auto_linked",
        },
        {
            "name": "thread_continuity",
            "email": EmailLinkInput(email_id="e2", thread_linked_application_id="app_swiggy"),
            "expected_auto_id": "app_swiggy",
            "expected_status": "auto_linked",
        },
        {
            "name": "ambiguous_two_roles_at_same_company",
            "email": EmailLinkInput(email_id="e3", company_name="Razorpay", job_role=None),
            "expected_auto_id": None,
            "expected_status": "needs_confirmation",
        },
        {
            "name": "unrelated_company",
            "email": EmailLinkInput(email_id="e4", company_name="Stripe", job_role="Platform Engineer"),
            "expected_auto_id": None,
            "expected_status": "unlinked",
        },
        {
            "name": "company_and_role_fuzzy_match",
            "email": EmailLinkInput(email_id="e5", company_name="Swiggy", job_role="Data Engineer"),
            "expected_auto_id": "app_swiggy",
            "expected_status": "auto_linked",
        },
    ]

    tp = fp = fn = tn = 0
    status_correct = 0

    for c in cases:
        dec = score_email_to_applications(c["email"], apps)
        if dec.status == c["expected_status"]:
            status_correct += 1
        pred_id = dec.matched_application_id
        exp_id = c["expected_auto_id"]

        if exp_id is not None:
            if pred_id == exp_id:
                tp += 1
            elif pred_id is not None:
                fp += 1
                fn += 1
            else:
                fn += 1
        else:
            if pred_id is not None:
                fp += 1
            else:
                tn += 1

    precision = round(tp / max(1, tp + fp), 4)
    recall = round(tp / max(1, tp + fn), 4)
    false_assoc_rate = round(fp / max(1, fp + tn), 4)

    summary = {
        "component": "MailMind Email-to-Application Linker v1.0",
        "cases": len(cases),
        "matching_precision": precision,
        "matching_recall": recall,
        "false_association_rate": false_assoc_rate,
        "decision_status_accuracy": round(status_correct / len(cases), 4),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate_application_linker(), indent=2))

