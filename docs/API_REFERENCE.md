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
