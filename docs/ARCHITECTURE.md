# MailMind Architecture (Phases 1–7)

## Layered Modular Monolith

```text
frontend/ (React + TypeScript + Vite + Tailwind + Recharts)
   │  HTTP JSON & CSV/JSON Exports (/api/v1/*)
   ▼
backend/app/api/v1/          # FastAPI routers & Pydantic request/response contracts
   │
   ├──▶ backend/app/services/        # Business orchestration (sync, classification, matching, lifecycle, scheduling)
   ├──▶ backend/app/analytics/       # Phase 7 database-backed KPI pipelines & CSV/JSON exporters
   ├──▶ backend/app/repositories/    # SQLAlchemy 2.0 data-access layer
   ├──▶ backend/app/integrations/    # Official Gmail OAuth 2.0 / API & external job source adapters
   └──▶ backend/app/ml/              # Email classifier, recruitment classifier, entity extraction, JD matching & linking
```

## Key Architectural Guarantees

1. **Zero Circular Dependencies:** `repositories` and `ml` never import `api` or `integrations`.
2. **Untrusted Content Isolation:** Incoming email HTML and external job descriptions are sanitized via `BeautifulSoup` + `bleach` before persistence and rendering, reinforced by HTTP security response headers.
3. **Immutable Prediction & Extraction History:** Original ML predictions (`email_classification_results`, `extraction_records`) remain auditable while manual user corrections override effective values.
4. **Traceability & Anti-Duplication:** Extracted recruitment fields preserve verbatim email evidence spans, applications enforce duplicate guards, and reminders/notifications enforce database `dedupe_key` uniqueness.
5. **Credential Security:** OAuth access and refresh tokens are encrypted at rest using Fernet symmetric encryption and redacted from structured logs and `/api/v1/system/status`.

