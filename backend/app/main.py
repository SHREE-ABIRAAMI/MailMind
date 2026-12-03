"""MailMind FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth_gmail import router as gmail_auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.emails import router as emails_router
from app.api.v1.sync import router as sync_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.seed import seed_categories
from app.database.session import SessionLocal
from app.ml.email_classifier.predictor import get_email_predictor

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    settings = get_settings()
    db = SessionLocal()
    try:
        seed_categories(db)
    finally:
        db.close()

    try:
        get_email_predictor(settings)._load()
    except Exception as exc:
        logger.warning("Email classifier warm-up skipped: %s", type(exc).__name__)

    logger.info("MailMind API initialized (env=%s)", settings.APP_ENV)
    yield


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

    @app.get("/health", tags=["Health"])
    def health_check() -> dict:
        return {"status": "ok", "service": "mailmind-api", "phase": 1}

    app.include_router(gmail_auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(sync_router, prefix=settings.API_V1_PREFIX)
    app.include_router(emails_router, prefix=settings.API_V1_PREFIX)
    app.include_router(dashboard_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
