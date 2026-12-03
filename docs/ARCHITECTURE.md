# MailMind Architecture (Phase 1)

## Layered Modular Monolith

```text
frontend/ (React + TypeScript + Vite)
   │  HTTP JSON (/api/v1/*)
   ▼
backend/app/api/v1/          # FastAPI routers & Pydantic request/response contracts
   │
   ▼
backend/app/services/        # Business orchestration (sync, classification, corrections, dashboard)
   ├──▶ backend/app/repositories/   # SQLAlchemy 2.0 data-access layer
   ├──▶ backend/app/integrations/   # Official Gmail OAuth 2.0 + Gmail v1 REST client & MIME parser
   └──▶ backend/app/ml/             # Multi-label TF-IDF + LogisticRegression inference & training
```

## Key Architectural Guarantees

1. **Zero Circular Dependencies:** `repositories` and `ml` never import `api` or `integrations`.
2. **Untrusted Content Isolation:** Incoming email HTML is stripped of scripts, iframes, styles, and unsafe URLs via `BeautifulSoup` + `bleach` before persistence and rendering.
3. **Immutable Prediction History:** Model outputs are stored in `email_classification_results` (`is_active`), while manual user overrides are appended to `user_classification_corrections` so original predictions remain auditable and exportable for future retraining.
4. **Resilient Incremental Sync:** Initial sync uses paginated `messages.list`, stores the mailbox `historyId`, and subsequent syncs use `history.list` with automatic fallback if Gmail returns HTTP 404 (expired history cursor). Transient `429`/`5xx` errors use exponential backoff with jitter.
5. **Credential Security:** OAuth access and refresh tokens are encrypted at rest using Fernet symmetric encryption and redacted in structured logs.
