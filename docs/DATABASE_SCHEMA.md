# MailMind Database Schema (Phase 1)

All tables use UUID string primary keys (except integer `email_categories`), explicit foreign keys, unique constraints, and timezone-aware UTC timestamps—compatible with both PostgreSQL and SQLite.

## Phase 1 Tables

1. **`users`** — Application user profile (`id`, `email` unique, `full_name`, `timezone`).
2. **`connected_email_accounts`** — OAuth-linked Gmail accounts (`user_id` FK, encrypted access/refresh tokens, `token_expiry`, `scopes_json`, `history_id`, `status`, `last_synced_at`), unique on `(user_id, email_address)`.
3. **`email_threads`** — Gmail conversation threads (`account_id` FK, `gmail_thread_id`, `subject`, `last_message_at`, `message_count`), unique on `(account_id, gmail_thread_id)`.
4. **`emails`** — Normalized emails (`account_id` FK, `thread_id` FK, `gmail_message_id`, sender/recipients/cc, subject, snippet, `body_text`, `body_html_sanitized`, `received_at`, `labels_json`, `is_read`, `is_important`, `has_attachments`, `attachments_meta_json`, `raw_headers_json`), unique on `(account_id, gmail_message_id)`.
5. **`email_categories`** — Seeded 12 canonical categories (`personal`, `recruitment`, `promotions`, `finance`, `education`, `shopping`, `travel`, `professional`, `social`, `security`, `spam`, `others`) with optional `parent_category_id` self-FK.
6. **`email_classification_results`** — Model prediction records (`email_id` FK, `model_version`, `primary_category_id` FK, `predicted_labels_json`, `confidence_score`, `is_uncertain`, `explanation_json`, `is_active`).
7. **`user_classification_corrections`** — User feedback records (`email_id` FK, `classification_result_id` FK, `user_id` FK, `corrected_category_id` FK, `corrected_labels_json`, `reason`).
8. **`synchronization_logs`** — Sync run telemetry (`account_id` FK, `sync_type`, `status`, `messages_fetched`, `messages_new`, `messages_classified`, `error_summary`, `started_at`, `completed_at`).
9. **`audit_records`** — Security and account action audit trail (`user_id` FK, `entity_type`, `entity_id`, `action`, `metadata_json`, `created_at`).

## Phase 2 Tables

10. **`job_sources`** — External job API providers (`slug`, `name`, `base_url`, `requires_api_key`, `is_enabled`, `availability_status`, `last_synced_at`, `last_error`, `consecutive_failures`, `attribution_text`).
11. **`job_listings`** — Canonical deduplicated job opportunities (`primary_source_id` FK, `title`, `company_name`, `location`, `work_mode`, `employment_type`, `experience_level`, `salary_*`, `description_text`, `description_html_sanitized`, `original_url`, `canonical_url`, `fingerprint`, `published_at`, `first_discovered_at`, `last_verified_at`, `expires_at`, `availability_status`).
12. **`job_listing_sources`** — Source-specific provenance links preserving external job IDs and original URLs across providers (`job_listing_id` FK, `source_id` FK, `external_job_id`, `original_url`, `canonical_url`, `last_seen_at`), unique on `(source_id, external_job_id)`.
13. **`job_skills`** — Extracted skills/tags linked to `job_listings` (`job_listing_id` FK, `skill_name`, `is_required`).
14. **`user_job_preferences`** — Configurable user target roles, skills, locations, experience level, work modes, employment types, salary expectations, and auto-sync toggle (`user_id` FK unique).
15. **`job_sync_logs`** — Telemetry for on-demand and scheduled job discovery runs (`source_id` nullable FK, `trigger_type`, `query_params_json`, `status`, `listings_fetched`, `listings_new`, `listings_deduplicated`, `error_summary`).

## Phase 3 Tables

16. **`user_profiles`** — Candidate headline, summary, technical competencies, experience years/level, work history, education, certifications, and qualifications (`user_id` FK unique).
17. **`user_skills`** — Individual candidate skills with proficiency and years used (`user_id` FK, `skill_name`, `proficiency`, `years_used`), unique on `(user_id, skill_name)`.
18. **`job_matching_results`** — Persisted explainable relevance scores (`overall_score`, `skill_score`, `role_similarity_score`, `experience_score`, `location_score`, `qualification_score`, `matched_skills_json`, `missing_required_skills_json`, `missing_preferred_skills_json`, `factor_breakdown_json`, `explanation_text`), unique on `(user_id, job_listing_id)`.

## Phase 4 Tables

19. **`extraction_records`** — Recruitment intent & structured entity extraction per email (`email_id` unique FK, `intent_family`, `recruitment_intent`, `intent_confidence`, `recruitment_stage`, `extracted_fields_json`, `evidence_spans_json`, `field_confidence_json`, `thread_context_used`, `user_verified`, `corrected_fields_json`, `correction_notes`, `verified_at`).

## Phase 5 Tables

20. **`applications`** — Unified application records (`user_id` FK, `job_listing_id` nullable FK, `company_name`, `role_title`, `external_job_ref`, `application_reference`, `source_type`, `status` across 12 canonical stages, `current_round`, `applied_at`, `notes`).
21. **`recruitment_events`** — Chronological lifecycle events (`application_id` FK, `event_type`, `title`, `event_at`, `round_number`, `source_email_id` nullable FK, `extraction_record_id` nullable FK, `notes`).
22. **`email_application_associations`** — Confidence-scored links and disambiguation candidates (`email_id` unique FK, `application_id` nullable FK, `confidence_score`, `confirmation_status`, `match_reasons_json`, `candidate_application_ids_json`).

## Phase 6 Tables

23. **`assessments`** — Tracked online/coding assessments (`user_id` FK, `application_id` FK, `source_email_id` nullable FK, `title`, `assessment_type`, `platform`, `assessment_link`, `deadline_at`, `source_timezone`, `duration_minutes`, `status`, `completed_at`, `notes`), unique on `(application_id, source_email_id)`.
24. **`interviews`** — Tracked interview rounds (`user_id` FK, `application_id` FK, `source_email_id` nullable FK, `round_number`, `interview_type`, `title`, `scheduled_at`, `end_at`, `duration_minutes`, `source_timezone`, `meeting_link`, `location_or_mode`, `interviewer_name`, `interviewer_email`, `status`, `reschedule_count`, `previous_scheduled_at`, `cancellation_reason`), unique on `(application_id, source_email_id)`.
25. **`reminders`** — Scheduled reminder rules (`user_id` FK, nullable FKs to `applications`, `assessments`, `interviews`, `reminder_type`, `title`, `message`, `trigger_at`, `offset_minutes`, `status`, `sent_at`, `dedupe_key` unique).
26. **`notifications`** — In-app notification feed (`user_id` FK, `reminder_id` nullable FK, nullable entity FKs, `notification_type`, `severity`, `title`, `message`, `is_read`, `read_at`, `action_url`, `dedupe_key` unique, `created_at`).

