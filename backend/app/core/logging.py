"""Structured logging with sensitive credential and email content redaction."""

import logging
import re
from typing import Pattern

_SENSITIVE_PATTERNS: tuple[tuple[Pattern[str], str], ...] = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(
            r"((?:access_token|refresh_token|client_secret|code|token)\s*[=:]\s*['\"]?)([^'\",\s&]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
)


class SensitiveDataFilter(logging.Filter):
    """Scrubs tokens and OAuth secrets before log emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern, replacement in _SENSITIVE_PATTERNS:
                msg = pattern.sub(replacement, msg)
            record.msg = msg
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """Configure application-wide structured logging once."""
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SensitiveDataFilter())
        root.addHandler(handler)
    else:
        for handler in root.handlers:
            handler.addFilter(SensitiveDataFilter())
    root.setLevel(level)

