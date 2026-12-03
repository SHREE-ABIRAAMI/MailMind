"""MailMind FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.analytics import router as analytics_router
from app.api.v1.applications import router as applications_router
from app.api.v1.auth_gmail import router as gmail_auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.emails import router as emails_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.matching import router as matching_router
from app.api.v1.recruitment import router as recruitment_router
from app.api.v1.schedule import router as schedule_router
from app.api.v1.sync import router as sync_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.seed import seed_categories, seed_job_sources
from app.database.session import SessionLocal
from app.ml.email_classifier.predictor import get_email_predictor
from app.services.job_service import scheduled_job_sync_task
from app.services.schedule_service import scheduled_reminder_dispatch_task

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    configure_logging()
    settings = get_settings()
    db = SessionLocal()
    try:
        seed_categories(db)
        seed_job_sources(db, settings)
    finally:
        db.close()

    try:
        get_email_predictor(settings)._load()
    except Exception as exc:
        logger.warning("Email classifier warm-up skipped: %s", type(exc).__name__)

    scheduler: BackgroundScheduler | None = None
    if settings.APP_ENV.lower() != "test":
        scheduler = BackgroundScheduler(timezone="UTC")
        scheduler.add_job(
            scheduled_job_sync_task,
            "interval",
            minutes=max(30, settings.JOB_SYNC_INTERVAL_MINUTES),
            args=[settings],
            id="scheduled_job_discovery_sync",
            replace_existing=True,
        )
        scheduler.add_job(
            scheduled_reminder_dispatch_task,
            "interval",
            minutes=1,
            args=[settings],
            id="scheduled_reminder_dispatch",
            replace_existing=True,
        )
        scheduler.start()
    app_instance.state.scheduler = scheduler

    logger.info("MailMind API initialized (env=%s)", settings.APP_ENV)
    try:
        yield
    finally:
        if scheduler is not None and scheduler.running:
            scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="MailMind API",
        description="Intelligent Email Classification and Recruitment Application Tracking System",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.get("/health", tags=["Health"])
    def health_check() -> dict:
        return {"status": "ok", "service": "mailmind-api", "phase": 7}

    app.include_router(gmail_auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(sync_router, prefix=settings.API_V1_PREFIX)
    app.include_router(emails_router, prefix=settings.API_V1_PREFIX)
    app.include_router(dashboard_router, prefix=settings.API_V1_PREFIX)
    app.include_router(recruitment_router, prefix=settings.API_V1_PREFIX)
    app.include_router(applications_router, prefix=settings.API_V1_PREFIX)
    app.include_router(schedule_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)
    # Register matching_router before jobs_router so /jobs/recommended matches before /jobs/{job_id}
    app.include_router(matching_router, prefix=settings.API_V1_PREFIX)
    app.include_router(jobs_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()

