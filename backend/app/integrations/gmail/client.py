"""Official Gmail API client with pagination, incremental history sync, and retry backoff."""

from dataclasses import dataclass
import logging
import random
import time
from typing import Callable, List, Optional, Tuple, TypeVar

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.integrations.gmail.parser import ParsedGmailMessage, parse_gmail_message

logger = logging.getLogger(__name__)
T = TypeVar("T")

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class GmailSyncError(Exception):
    """Raised on unrecoverable Gmail API synchronization failures."""


class HistoryExpiredError(GmailSyncError):
    """Raised when stored Gmail historyId is older than Gmail retention window (HTTP 404)."""


@dataclass
class HistorySyncBatch:
    message_ids: List[str]
    latest_history_id: Optional[str]


class GmailClient:
    """Thin resilient wrapper over Google's official Gmail v1 REST client."""

    def __init__(self, credentials: Credentials, max_retries: int = 4):
        self.service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        self.max_retries = max_retries

    def _execute_with_retry(self, fn: Callable[[], T]) -> T:
        attempt = 0
        while True:
            try:
                return fn()
            except HttpError as exc:
                status = getattr(exc.resp, "status", None)
                if status in _RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                    delay = (2**attempt) + random.uniform(0.1, 0.5)
                    logger.warning(
                        "Gmail API transient HTTP %s; retrying in %.2fs (attempt %d/%d)",
                        status,
                        delay,
                        attempt + 1,
                        self.max_retries,
                    )
                    time.sleep(delay)
                    attempt += 1
                    continue
                raise

    def get_profile(self) -> Tuple[str, Optional[str]]:
        """Return (email_address, current_history_id)."""
        profile = self._execute_with_retry(
            lambda: self.service.users().getProfile(userId="me").execute()
        )
        return str(profile.get("emailAddress") or "").lower(), (
            str(profile["historyId"]) if profile.get("historyId") else None
        )

    def list_message_ids(self, max_results: int = 100) -> List[str]:
        """Paginate through Gmail messages.list up to max_results."""
        collected: List[str] = []
        page_token: Optional[str] = None

        while len(collected) < max_results:
            batch_limit = min(100, max_results - len(collected))
            resp = self._execute_with_retry(
                lambda pt=page_token, mr=batch_limit: self.service.users()
                .messages()
                .list(userId="me", maxResults=mr, pageToken=pt)
                .execute()
            )
            for item in resp.get("messages") or []:
                msg_id = item.get("id")
                if msg_id:
                    collected.append(str(msg_id))
            page_token = resp.get("nextPageToken")
            if not page_token:
                break

        return collected

    def list_history_changes(self, start_history_id: str) -> HistorySyncBatch:
        """Fetch message additions and label changes since start_history_id."""
        seen_ids: set[str] = set()
        ordered_ids: List[str] = []
        page_token: Optional[str] = None
        latest_history_id: Optional[str] = start_history_id

        while True:
            try:
                resp = self._execute_with_retry(
                    lambda pt=page_token: self.service.users()
                    .history()
                    .list(
                        userId="me",
                        startHistoryId=start_history_id,
                        historyTypes=["messageAdded", "labelAdded", "labelRemoved"],
                        pageToken=pt,
                    )
                    .execute()
                )
            except HttpError as exc:
                status = getattr(exc.resp, "status", None)
                if status == 404:
                    raise HistoryExpiredError(
                        "Stored Gmail historyId expired; fallback to recent message sync."
                    ) from exc
                raise GmailSyncError(f"Gmail history sync failed with HTTP {status}") from exc

            if resp.get("historyId"):
                latest_history_id = str(resp["historyId"])

            for record in resp.get("history") or []:
                for added in record.get("messagesAdded") or []:
                    msg_id = (added.get("message") or {}).get("id")
                    if msg_id and msg_id not in seen_ids:
                        seen_ids.add(msg_id)
                        ordered_ids.append(str(msg_id))
                for lbl_event in (record.get("labelsAdded") or []) + (
                    record.get("labelsRemoved") or []
                ):
                    msg_id = (lbl_event.get("message") or {}).get("id")
                    if msg_id and msg_id not in seen_ids:
                        seen_ids.add(msg_id)
                        ordered_ids.append(str(msg_id))

            page_token = resp.get("nextPageToken")
            if not page_token:
                break

        return HistorySyncBatch(message_ids=ordered_ids, latest_history_id=latest_history_id)

    def fetch_parsed_message(self, message_id: str) -> Optional[ParsedGmailMessage]:
        """Fetch a single full message and normalize safely; returns None if deleted/malformed."""
        try:
            raw = self._execute_with_retry(
                lambda: self.service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )
            return parse_gmail_message(raw)
        except HttpError as exc:
            status = getattr(exc.resp, "status", None)
            if status == 404:
                logger.info("Gmail message %s no longer exists (404); skipping.", message_id)
                return None
            logger.warning("Failed fetching Gmail message %s (HTTP %s)", message_id, status)
            raise
        except Exception as exc:
            logger.warning(
                "Malformed Gmail message %s could not be parsed safely: %s",
                message_id,
                type(exc).__name__,
            )
            return None

