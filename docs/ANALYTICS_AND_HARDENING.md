# MailMind Phase 7 — Data Engineering, Analytics & Production Hardening

## 1. Analytics Data Engineering Pipeline (`backend/app/analytics/`)
`compute_analytics_overview` ([pipeline.py](file:///home/shree/Final%20Projects/Resume%202/MailMind/backend/app/analytics/pipeline.py)) computes strictly database-backed metrics across all seven phases without hardcoded numbers or fabricated records:
- **Email Intelligence & Volume Series**: Daily email counts vs. recruitment-classified counts (respecting user category corrections), unread counts, uncertainty rate, and user correction rate.
- **Application Conversion Funnel**: Stage progression breakdown across `Tracked`, `Applied`, `Progressed (Ack/Shortlisted)`, `Assessment Stage`, `Interview Stage`, and `Offer Received`.
- **First-Response Latency**: Mean, median, minimum, and maximum response time in hours measured from `applied_at` (or application creation) to the earliest source-email-backed external response event via NumPy.
- **External Job Source Effectiveness**: Listing inventory, active ratio, average match score (`JobMatchingResult`), and linked applications grouped per `JobSource` (`Remotive`, `Arbeitnow`, `Jobicy`, `Adzuna India`, `Jooble India`).
- **Candidate Skill Gap Trends**: Aggregated missing required skills vs. matched skills across scored job recommendations.
- **Schedule & Reminder Adherence**: Assessment completion/overdue rates, interview completion/reschedule/cancellation/overdue counts, reminder dispatch reliability, and unread alerts.

## 2. Exportable Reports ([exporter.py](file:///home/shree/Final%20Projects/Resume%202/MailMind/backend/app/analytics/exporter.py))
- `GET /api/v1/analytics/export?dataset=applications&format=csv`
- `GET /api/v1/analytics/export?dataset=jobs&format=csv`
- `GET /api/v1/analytics/export?dataset=schedule&format=csv`
- `GET /api/v1/analytics/export?dataset=summary&format=json`

## 3. Production Hardening Checklist
- **HTTP Security Headers Middleware**: Every FastAPI response enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.
- **Non-Sensitive Diagnostics**: `GET /api/v1/system/status` verifies database connectivity (`SELECT 1`), dialect (`sqlite` / `postgresql`), Gmail OAuth configuration/connection booleans, trained ML artifact availability, active job providers, and registered APScheduler jobs without exposing any token, key, or credential.
- **PostgreSQL Portability**: All 26 relational tables use SQLAlchemy 2.0 + Alembic migrations with explicit foreign keys, unique constraints, and UTC-aware `DateTime(timezone=True)` columns.
- **Duplicate-Safe Background Jobs**: Both job discovery sync (`scheduled_job_discovery_sync`) and reminder sweeps (`scheduled_reminder_dispatch`) execute inside isolated DB sessions with unique `dedupe_key` guards.

