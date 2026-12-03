# MailMind

**Intelligent Email Classification and Recruitment Application Tracking System**

MailMind connects to a real Gmail account via official Google OAuth 2.0, synchronizes emails incrementally, classifies communications across 12 categories using a multi-label ML/NLP pipeline, preserves user corrections without overwriting prediction history, and surfaces real-time inbox intelligence in a React + TypeScript dashboard.

## Current Status: Phase 7 (Complete) — Full Email Intelligence, Recruitment Tracking & Analytics Platform

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic, APScheduler, `dateparser`, Uvicorn
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts
- **Database:** PostgreSQL-compatible schema (SQLite default for local development)
- **ML/NLP:**
  - Email Classifier: Multi-label TF-IDF + structural/header signals (`OneVsRestClassifier(LogisticRegression)`)
  - Job Matching: Structured JD requirement extraction + explainable multi-factor scoring (`skills`, TF-IDF + `RapidFuzz` role similarity, experience, location, qualifications)
  - Recruitment Understanding: 14-intent hierarchical classifier (`CalibratedLinearSVC`) + thread-aware entity/date/timezone extraction with evidence traceability
  - Application Linking: Confidence-based email-to-application matching with multi-candidate disambiguation
- **External Integrations:** Official Gmail API (`gmail.readonly` scope) + Google OAuth 2.0, Remotive, Arbeitnow, Jobicy, plus optional keyed India providers (Adzuna India, Jooble India)

## Quick Start

### 1. Configure Environment

```bash
cp .env.example .env
# Generate an encryption key for stored OAuth tokens:
backend/.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Fill in `TOKEN_ENCRYPTION_KEY`, `APP_SECRET_KEY`, `GOOGLE_CLIENT_ID`, and `GOOGLE_CLIENT_SECRET` in `.env`. See [docs/OAUTH_SETUP.md](docs/OAUTH_SETUP.md) for Google Cloud Console setup.

### 2. Run Database Migrations & Train Baseline Classifier

```bash
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.ml.email_classifier.train
```

### 3. Start Backend API

```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs available at `http://127.0.0.1:8000/docs`.

### 4. Start Frontend Dashboard

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`.

## Running Tests

### Backend (`pytest`)
```bash
cd backend
.venv/bin/pytest -v
```

### Frontend (`vitest` & production build)
```bash
cd frontend
npm test
npm run build
```

## Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Google OAuth 2.0 Setup Guide](docs/OAUTH_SETUP.md)
- [External Job Sources Research](docs/JOB_SOURCES_RESEARCH.md)
- [Job Matching Methodology](docs/JOB_MATCHING_METHODOLOGY.md)
- [Recruitment Extraction Architecture](docs/RECRUITMENT_EXTRACTION.md)
- [Application Lifecycle & Linking](docs/APPLICATION_LIFECYCLE.md)
- [Schedule, Timezones & Reminders](docs/SCHEDULE_REMINDERS.md)
- [Analytics & Production Hardening](docs/ANALYTICS_AND_HARDENING.md)
- [REST API Reference](docs/API_REFERENCE.md)

