"""Registry of available external job source adapters."""

from typing import Dict, List

from app.integrations.job_sources.adzuna import AdzunaIndiaAdapter
from app.integrations.job_sources.arbeitnow import ArbeitnowAdapter
from app.integrations.job_sources.base import JobSourceAdapter
from app.integrations.job_sources.jobicy import JobicyAdapter
from app.integrations.job_sources.jooble import JoobleIndiaAdapter
from app.integrations.job_sources.remotive import RemotiveAdapter


def get_job_adapters() -> List[JobSourceAdapter]:
    """Instantiate all supported external job source adapters."""
    return [
        RemotiveAdapter(),
        ArbeitnowAdapter(),
        JobicyAdapter(),
        AdzunaIndiaAdapter(),
        JoobleIndiaAdapter(),
    ]


def get_job_adapter_map() -> Dict[str, JobSourceAdapter]:
    return {adapter.slug: adapter for adapter in get_job_adapters()}

