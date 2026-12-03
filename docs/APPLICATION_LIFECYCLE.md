# Unified Job Application Lifecycle & Email Linking (Phase 5)

## 1. Application Creation Rules
- **Discovered Jobs:** Users explicitly click **Save Job** (`status="Saved"`) or **Confirm Applied** (`status="Applied"`, with confirmation dialog). Viewing a listing never auto-creates an application.
- **Manual Entry:** Users can log external applications directly on `/applications`.
- **Recruitment Emails:** Emails extracted in Phase 4 can create or link applications only after confidence-based verification or user confirmation.
- **Duplicate Prevention:** Guarded on `(user_id, job_listing_id)`, `(user_id, normalized_company, external_job_ref)`, and `(user_id, normalized_company, normalized_role)`.

## 2. Canonical 12 Lifecycle Statuses
`Saved`, `Applied`, `Application Acknowledged`, `Shortlisted`, `Assessment Pending`, `Assessment Completed`, `Interview Scheduled`, `Interview Completed`, `Offer Received`, `Rejected`, `Withdrawn`, `On Hold`.

Multiple interview rounds (`current_round`, `round_number`) and multiple assessment events are tracked in chronological `recruitment_events`.

## 3. Confidence-Based Email-to-Application Association
`backend/app/ml/application_linking/linker.py` evaluates:
1. Gmail thread continuity (`0.96`)
2. Exact Job ID / Application Reference match (`0.96`; explicit mismatch penalizes `-0.50`)
3. Company + Role `RapidFuzz` similarity (`>= 0.78` with margin `>= 0.15` → `auto_linked`)
4. Known recruiter contact history (`+0.12`)

If multiple applications are plausible (margin `< 0.15`) or confidence is moderate (`0.50–0.77`), the email is routed to `needs_confirmation` with candidate scores so the user disambiguates instead of auto-linking the wrong application.

