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
