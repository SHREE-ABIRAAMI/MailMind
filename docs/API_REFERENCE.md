# MailMind REST API Reference (Phase 1)

Base URL: `http://127.0.0.1:8000`
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## Health
- `GET /health` — Service health status (`status`, `service`, `phase`).

## Gmail OAuth 2.0 (`/api/v1/auth/gmail`)
- `GET /api/v1/auth/gmail/status` — Connection status, `oauth_configured`, account email, last sync timestamp, scopes, and DB email count.
- `GET /api/v1/auth/gmail/connect` — Generates HMAC-signed `state` and Google OAuth consent URL (`gmail.readonly` scope). Pass `?redirect=true` to redirect directly.
- `GET /api/v1/auth/gmail/callback` — Exchanges OAuth `code`, validates `state`, stores Fernet-encrypted tokens, triggers initial background sync, and redirects to frontend Settings.
- `POST /api/v1/auth/gmail/disconnect` — Best-effort token revocation, clears stored tokens, marks account `disconnected`.

## Synchronization (`/api/v1/sync`)
- `POST /api/v1/sync/trigger?full_sync=false` — Triggers background initial or incremental (`history.list`) Gmail sync.
- `GET /api/v1/sync/logs?limit=20` — Returns synchronization run logs (`messages_fetched`, `messages_new`, `messages_classified`, `status`, `error_summary`).

## Emails & Corrections (`/api/v1/emails`)
- `GET /api/v1/emails` — Paginated email list supporting `category`, `search`, `unread_only`, `important_only`, `uncertain_only`, `page`, `page_size`.
- `GET /api/v1/emails/{email_id}` — Full email detail, sanitized HTML & plain text body, attachment metadata, active ML classification with explanation, and user correction if present.
- `POST /api/v1/emails/{email_id}/correct` — Saves user category correction (`corrected_category_slug`, `corrected_labels`, `reason`) without overwriting ML prediction history.
- `GET /api/v1/emails/feedback/export` — Exports user correction dataset for future model retraining.

## Dashboard & ML Metrics (`/api/v1`)
- `GET /api/v1/categories` — Lists all 12 canonical email categories.
- `GET /api/v1/dashboard/overview` — Returns database-backed KPIs, category distribution, recent emails, and latest sync summary.
- `GET /api/v1/ml/evaluation` — Returns baseline model comparison metrics, per-category precision/recall/F1, confusion matrix, and limitations.

## Dynamic Job Discovery & Preferences (`/api/v1/jobs`)
- `GET /api/v1/jobs` — Paginated discovered jobs supporting `search`, `location`, `work_mode`, `employment_type`, `source`, `availability_status`, `skill`, `page`, `page_size`.
- `POST /api/v1/jobs/discover` — Dynamically retrieves jobs from enabled external job sources, normalizes, deduplicates, and persists them.
- `GET /api/v1/jobs/{job_id}` — Full job details, freshness timestamps, and all source attribution links.
- `POST /api/v1/jobs/{job_id}/verify` — Verifies listing URL availability (`active`, `expired` on 404/410, or `unverified`).
- `GET /api/v1/jobs/sources` — Lists external job providers and availability status.
- `PATCH /api/v1/jobs/sources/{slug}` — Enables or disables a specific external job source.
- `GET /api/v1/jobs/sync/logs` — Lists recent job discovery sync telemetry.
- `GET /api/v1/jobs/preferences` & `PUT /api/v1/jobs/preferences` — Read and update configurable user job preferences.

## Candidate Profile & Intelligent Job Matching (`/api/v1`)
- `GET /api/v1/profile` & `PUT /api/v1/profile` — Retrieve and update candidate profile, skills, education, experience, and target roles (automatically recomputes job rankings on update).
- `POST /api/v1/jobs/match/recompute` — Re-score all active discovered jobs against the candidate profile.
- `GET /api/v1/jobs/recommended` — Paginated ranked job recommendations with sub-score breakdown, matched/missing skills, explanation text, and relevance disclaimer (`min_score`, `work_mode`, `search`).
- `GET /api/v1/jobs/{job_id}/analysis` — Structured JD requirement breakdown (mandatory vs. preferred skills, experience, education, responsibilities).
- `GET /api/v1/ml/job-matching-evaluation` — Offline benchmark metrics for JD skill extraction and ranking NDCG.

## Recruitment Email Understanding & Extraction (`/api/v1`)
- `GET /api/v1/recruitment/extractions` — Paginated extracted recruitment intelligence with source email reference, evidence spans, and verification status.
- `GET /api/v1/recruitment/extractions/{extraction_id}` — Detailed extraction record.
- `POST /api/v1/recruitment/extractions/{extraction_id}/correct` — Save user review/correction while preserving raw ML extraction output.
- `POST /api/v1/recruitment/emails/{email_id}/extract` — Classify recruitment intent and extract entities for a single email.
- `POST /api/v1/recruitment/extract-all` — Batch-extract all recruitment-classified emails.
- `GET /api/v1/ml/recruitment-evaluation` — Offline evaluation metrics for the 14-intent classifier and entity/date extractor.

## Unified Application Lifecycle & Timeline (`/api/v1/applications`)
- `GET /api/v1/applications` & `POST /api/v1/applications` — List/filter applications and create user-confirmed applications from discovered jobs, manual entry, or extracted emails (with duplicate prevention).
- `GET /api/v1/applications/{application_id}` & `PATCH /api/v1/applications/{application_id}` — View full application detail with chronological timeline or update status/details.
- `POST /api/v1/applications/{application_id}/events` — Add manual recruitment events (e.g., interview rounds, assessment completion, follow-ups).
- `POST /api/v1/applications/associations/sync` & `GET /api/v1/applications/associations/pending` — Run confidence-based email-to-application linking and review pending disambiguations.
- `POST /api/v1/applications/associations/{association_id}/resolve` — Link email to selected application, create & link new application, or dismiss.
- `GET /api/v1/applications/timeline/all` — Chronological timeline across all tracked applications.
- `GET /api/v1/ml/application-linking-evaluation` — Offline precision, recall, and false association rate metrics.

## Schedule, Reminders & Notifications (`/api/v1/schedule`)
- `GET /api/v1/schedule/overview` — Upcoming interviews, active assessments, overdue count, pending reminder count, unread notifications, and active user timezone.
- `GET /api/v1/schedule/timezone` & `PUT /api/v1/schedule/timezone` — Read and update the user's preferred IANA display timezone (`ZoneInfo` validated).
- `POST /api/v1/schedule/sync` — Idempotently project linked recruitment extractions onto assessments, interviews, reschedules, cancellations, and reminders.
- `GET /api/v1/schedule/assessments`, `POST /api/v1/schedule/assessments`, `PATCH /api/v1/schedule/assessments/{id}`, `POST /api/v1/schedule/assessments/{id}/complete`, `POST /api/v1/schedule/assessments/{id}/cancel` — Manage online/coding assessments and deadlines.
- `GET /api/v1/schedule/interviews`, `POST /api/v1/schedule/interviews`, `PATCH /api/v1/schedule/interviews/{id}`, `POST /api/v1/schedule/interviews/{id}/reschedule`, `POST /api/v1/schedule/interviews/{id}/complete`, `POST /api/v1/schedule/interviews/{id}/cancel` — Manage interview rounds, rescheduling history, and cancellations.
- `GET /api/v1/schedule/reminders`, `POST /api/v1/schedule/reminders`, `POST /api/v1/schedule/reminders/{id}/dismiss`, `POST /api/v1/schedule/reminders/dispatch` — List/create/dismiss reminders and run duplicate-safe overdue + due-reminder sweep.
- `GET /api/v1/schedule/notifications`, `POST /api/v1/schedule/notifications/{id}/read`, `POST /api/v1/schedule/notifications/read-all` — Inspect and mark in-app notifications read.

## Analytics, Exports & System Readiness (`/api/v1`)
- `GET /api/v1/analytics/overview?days=30` — Database-backed email trends, conversion funnel, first-response latency, source effectiveness, skill gaps, and schedule adherence metrics.
- `GET /api/v1/analytics/export?dataset=applications|jobs|schedule|summary&format=csv|json` — Downloadable CSV or formatted JSON reports.
- `GET /api/v1/system/status` — Non-sensitive production readiness diagnostics across DB, Gmail OAuth, ML artifacts, job sources, and APScheduler tasks.

