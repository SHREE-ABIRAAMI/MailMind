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
from app.models.application_models import (
    Application,
    EmailApplicationAssociation,
    RecruitmentEvent,
)
from app.models.extraction_models import ExtractionRecord
from app.models.job_models import (
    JobListing,
    JobListingSource,
    JobSkill,
    JobSource,
    JobSyncLog,
    UserJobPreference,
)
from app.models.matching_models import (
    JobMatchingResult,
    UserProfile,
    UserSkill,
)
from app.models.schedule_models import (
    Assessment,
    Interview,
    Notification,
    Reminder,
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
    "JobSource",
    "JobListing",
    "JobListingSource",
    "JobSkill",
    "UserJobPreference",
    "JobSyncLog",
    "UserProfile",
    "UserSkill",
    "JobMatchingResult",
    "ExtractionRecord",
    "Application",
    "RecruitmentEvent",
    "EmailApplicationAssociation",
    "Assessment",
    "Interview",
    "Reminder",
    "Notification",
]

