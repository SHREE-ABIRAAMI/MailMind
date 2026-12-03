# Recruitment Email Understanding & Information Extraction (Phase 4)

## 1. Hierarchical 14-Intent Recruitment Classifier

Recruitment-related emails (identified by Phase 1 classification or manual correction) are routed through `backend/app/ml/recruitment_classifier/`:

- **Discovery:** `job_opportunity_alert`, `recruiter_outreach`
- **Application:** `application_acknowledgement`, `shortlisting_update`
- **Assessment:** `assessment_invitation`
- **Interview:** `technical_interview_invitation`, `hr_interview_invitation`, `next_round_notification`
- **Interview Update:** `interview_rescheduling`, `interview_cancellation`
- **Outcome:** `rejection_email`, `offer_letter`
- **Onboarding:** `document_verification`, `onboarding_instructions`

Evaluated on a group-isolated split (`StratifiedGroupKFold`, 140 samples, 112 train / 28 held-out test) comparing `ComplementNB`, `LogisticRegression`, and `CalibratedLinearSVC`. Selected `CalibratedLinearSVC` achieves **0.9643** hierarchical family accuracy and **0.8905** macro F1 across all 14 intents (`ml_artifacts/recruitment_classifier_eval.json`).

## 2. Context-Aware Entity & Date/Time Extraction

`backend/app/ml/entity_extraction/extractor.py` extracts:
- `company_name`, `job_role`, `job_id`, `application_reference`, `location`, `employment_type`
- `recruitment_stage`, `assessment_deadline`, `interview_date`, `interview_time`, `interview_datetime_utc`, `timezone`, `event_status` (`scheduled` / `rescheduled` / `cancelled`)
- `meeting_link`, `assessment_link`, `recruiter_contact` (`name`, `email`, `phone`), `required_next_action`, `source_email_id`

### Guarantees
1. **Thread Context Awareness:** When a reply/rescheduling email omits company or job role, earlier chronological messages in the same `email_threads` thread supply fallback context (`thread_context_used = true`).
2. **Date/Time Validation:** Uses `dateparser` anchored to each email's `received_at` timestamp in the detected timezone (`IST`, `UTC`, `EST`, `PST`, etc.) and converts to UTC ISO-8601 while preserving ambiguous-date flags.
3. **Unknown Preservation:** Missing or unverified entities remain `null` (`None`) and are never fabricated.
4. **Verbatim Evidence & Corrections:** Every extracted field stores its source (`subject`, `body`, `sender`, or `thread_context`) and verbatim text snippet in `evidence_spans_json`. User edits are stored in `corrected_fields_json` without overwriting raw ML extractions.

