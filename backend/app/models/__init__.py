"""ORM model exports for Alembic metadata discovery."""

from app.models.base import Base
from app.models.email_models import (
    AuditRecord,
    ConnectedEmailAccount,
    Email,
    EmailCategory,
    EmailClassificationResult,
    EmailThread,
    SynchronizationLog,
    User,
    UserClassificationCorrection,
)

__all__ = [
    "Base",
    "User",
    "ConnectedEmailAccount",
    "EmailThread",
    "Email",
    "EmailCategory",
    "EmailClassificationResult",
    "UserClassificationCorrection",
    "SynchronizationLog",
    "AuditRecord",
]
