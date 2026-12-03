# MailMind Phase 6 — Assessment, Interview, and Reminder Management

## 1. Automated Extraction-to-Schedule Synchronization
Phase 6 extends Phase 4 recruitment extraction and Phase 5 application linking so schedule-relevant events automatically populate tracked schedules without duplicate creation:

- **`assessment_invitation`**: Creates an `Assessment` linked to `(application_id, source_email_id)` (enforced via unique constraint `uq_assessment_app_email`), infers testing platform (`HackerRank`, `Codility`, `CodeSignal`, `Mettl`, `TestGorilla`, etc.), parses UTC deadlines, and registers `24h` and `6h` reminders.
- **`technical_interview_invitation` / `hr_interview_invitation` / `next_round_notification`**: Creates an `Interview` linked to `(application_id, source_email_id)` (enforced via `uq_interview_app_email`), preserves round number, meeting link, and interviewer metadata, and registers `24h` and `1h` reminders.
- **`interview_rescheduling`**: Idempotently locates the active open interview for the application, preserves `previous_scheduled_at`, increments `reschedule_count`, transitions status to `rescheduled`, cancels stale `pending` reminders, creates fresh reminders for the new timestamp, and records a `schedule_rescheduled` notification.
- **`interview_cancellation`**: Idempotently marks the active interview `cancelled`, cancels `pending` reminders, updates application event history, and emits a `schedule_cancelled` notification.

## 2. UTC Storage & User Timezone Conversion
- All `deadline_at`, `scheduled_at`, `end_at`, and `trigger_at` timestamps are normalized and persisted in **UTC**.
- Each user's display timezone (`users.timezone`) is configurable via `PUT /api/v1/schedule/timezone` (validated against `zoneinfo.ZoneInfo`, supporting common aliases like `IST` → `Asia/Kolkata`).
- API responses expose both canonical UTC timestamps and timezone-converted local timestamps (`*_local` + `user_timezone`).

## 3. Overdue Detection & Duplicate-Safe APScheduler Dispatch
- APScheduler registers `scheduled_reminder_dispatch` (every 1 minute in non-test environments), and `POST /api/v1/schedule/reminders/dispatch` invokes `process_due_reminders_and_overdue` synchronously:
  1. Marks past-due `scheduled` assessments and ended `scheduled`/`rescheduled` interviews as `overdue` while preventing duplicate `item_overdue` notifications using `notifications.dedupe_key`.
  2. Transitions due `pending` reminders (`trigger_at <= now_utc`) to `sent` (or `cancelled` if the parent item was completed/cancelled) and emits at most one `Notification` per reminder via unique keys `uq_reminder_dedupe_key` and `uq_notification_dedupe_key`.

