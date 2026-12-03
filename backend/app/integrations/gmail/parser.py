"""Safe MIME decoding, HTML sanitization, and metadata extraction for Gmail messages."""

import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import getaddresses, parsedate_to_datetime
import html
import re
from typing import Any, Dict, List, Optional

import bleach
from bs4 import BeautifulSoup

_ALLOWED_HTML_TAGS = [
    "a",
    "abbr",
    "b",
    "blockquote",
    "br",
    "code",
    "div",
    "em",
    "h1",
    "h2",
    "h3",
    "h4",
    "hr",
    "i",
    "li",
    "ol",
    "p",
    "pre",
    "span",
    "strong",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
]

_ALLOWED_HTML_ATTRS = {
    "a": ["href", "title", "target", "rel"],
    "*": ["class"],
}


@dataclass
class ParsedGmailMessage:
    gmail_message_id: str
    gmail_thread_id: str
    sender: str
    sender_email: Optional[str]
    recipients: List[str] = field(default_factory=list)
    cc: List[str] = field(default_factory=list)
    subject: str = ""
    snippet: str = ""
    body_text: str = ""
    body_html_sanitized: str = ""
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    labels: List[str] = field(default_factory=list)
    is_read: bool = True
    is_important: bool = False
    has_attachments: bool = False
    attachments_meta: List[Dict[str, Any]] = field(default_factory=list)
    raw_headers: Dict[str, str] = field(default_factory=dict)


def _decode_base64url(data: str) -> str:
    if not data:
        return ""
    padded = data + "=" * (-len(data) % 4)
    try:
        raw_bytes = base64.urlsafe_b64decode(padded.encode("ascii"))
    except Exception:
        return ""
    for encoding in ("utf-8", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def sanitize_email_html(raw_html: str) -> str:
    """Strip scripts, event handlers, iframes, and unsafe URLs from untrusted email HTML."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "iframe", "object", "embed", "form", "meta", "link"]):
        tag.decompose()
    cleaned = bleach.clean(
        str(soup),
        tags=_ALLOWED_HTML_TAGS,
        attributes=_ALLOWED_HTML_ATTRS,
        protocols=["http", "https", "mailto"],
        strip=True,
    )
    return cleaned


def html_to_plain_text(raw_html: str) -> str:
    """Convert HTML into clean readable plain text."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "head"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    collapsed = "\n".join(line for line in lines if line)
    return re.sub(r"\n{3,}", "\n\n", collapsed).strip()


def _parse_address_list(header_value: str) -> List[str]:
    if not header_value:
        return []
    parsed = []
    for name, addr in getaddresses([header_value]):
        if addr:
            parsed.append(f"{name} <{addr}>".strip() if name else addr)
    return parsed


def _parse_received_timestamp(date_header: Optional[str], internal_date_ms: Optional[str]) -> datetime:
    if internal_date_ms:
        try:
            return datetime.fromtimestamp(int(internal_date_ms) / 1000.0, tz=timezone.utc)
        except (ValueError, TypeError, OSError):
            pass
    if date_header:
        try:
            dt = parsedate_to_datetime(date_header)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except Exception:
            pass
    return datetime.now(timezone.utc)


def _walk_mime_parts(
    part: Dict[str, Any],
    plain_parts: List[str],
    html_parts: List[str],
    attachments: List[Dict[str, Any]],
) -> None:
    mime_type = (part.get("mimeType") or "").lower()
    filename = part.get("filename") or ""
    body = part.get("body") or {}

    if filename:
        attachments.append(
            {
                "filename": filename,
                "mime_type": mime_type or "application/octet-stream",
                "size": int(body.get("size") or 0),
                "attachment_id": body.get("attachmentId"),
            }
        )
    elif mime_type == "text/plain" and body.get("data"):
        plain_parts.append(_decode_base64url(body["data"]))
    elif mime_type == "text/html" and body.get("data"):
        html_parts.append(_decode_base64url(body["data"]))

    for sub_part in part.get("parts") or []:
        if isinstance(sub_part, dict):
            _walk_mime_parts(sub_part, plain_parts, html_parts, attachments)


def parse_gmail_message(raw_message: Dict[str, Any]) -> ParsedGmailMessage:
    """Convert a raw Gmail API message resource into a normalized, safe structure."""
    message_id = str(raw_message.get("id") or "")
    thread_id = str(raw_message.get("threadId") or message_id)
    payload = raw_message.get("payload") or {}
    headers_list = payload.get("headers") or []

    headers: Dict[str, str] = {}
    for h in headers_list:
        name = (h.get("name") or "").strip()
        val = (h.get("value") or "").strip()
        if name:
            headers[name.lower()] = val

    sender_raw = headers.get("from", "Unknown Sender")
    parsed_sender = getaddresses([sender_raw])
    sender_email = parsed_sender[0][1].lower() if parsed_sender and parsed_sender[0][1] else None

    recipients = _parse_address_list(headers.get("to", ""))
    cc = _parse_address_list(headers.get("cc", ""))
    subject = headers.get("subject", "(No Subject)") or "(No Subject)"
    snippet = html.unescape(raw_message.get("snippet") or "")

    plain_parts: List[str] = []
    html_parts: List[str] = []
    attachments: List[Dict[str, Any]] = []
    _walk_mime_parts(payload, plain_parts, html_parts, attachments)

    raw_html = "\n".join(p for p in html_parts if p).strip()
    sanitized_html = sanitize_email_html(raw_html)
    plain_text = "\n\n".join(p.strip() for p in plain_parts if p.strip()).strip()
    if not plain_text and raw_html:
        plain_text = html_to_plain_text(raw_html)
    if not plain_text:
        plain_text = snippet

    labels = [str(lbl) for lbl in (raw_message.get("labelIds") or [])]
    is_read = "UNREAD" not in labels
    is_important = "IMPORTANT" in labels or "STARRED" in labels
    received_at = _parse_received_timestamp(headers.get("date"), raw_message.get("internalDate"))

    retained_headers = {
        k: headers[k]
        for k in ("list-unsubscribe", "auto-submitted", "precedence", "reply-to", "x-mailer")
        if k in headers
    }

    return ParsedGmailMessage(
        gmail_message_id=message_id,
        gmail_thread_id=thread_id,
        sender=sender_raw,
        sender_email=sender_email,
        recipients=recipients,
        cc=cc,
        subject=subject,
        snippet=snippet,
        body_text=plain_text,
        body_html_sanitized=sanitized_html,
        received_at=received_at,
        labels=labels,
        is_read=is_read,
        is_important=is_important,
        has_attachments=bool(attachments),
        attachments_meta=attachments,
        raw_headers=retained_headers,
    )

