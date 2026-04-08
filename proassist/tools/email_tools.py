"""Gmail tools for the Email Agent. Drafts only — never sends automatically."""
import base64
from email.mime.text import MIMEText
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .google_auth import get_credentials


def _get_service():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)


def _extract_headers(payload: dict) -> dict:
    """Pull a few key headers from a Gmail message payload."""
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
    return {
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "subject": headers.get("subject", "(no subject)"),
        "date": headers.get("date", ""),
    }


def _extract_snippet(message: dict) -> str:
    return message.get("snippet", "")[:300]


def list_recent_emails(max_results: int = 10, query: str = "") -> dict:
    """List recent emails from the inbox.

    Use when the user asks "what's in my inbox", "any new emails", "show me
    recent messages", or as part of the daily briefing.

    Args:
        max_results (int): Max emails to return. Default 10.
        query (str): Optional Gmail search query (e.g. "is:unread", "from:boss@x.com").
            Empty for all recent inbox items.

    Returns:
        dict: status and list of email summaries (id, from, subject, snippet, date).
    """
    try:
        service = _get_service()
        gmail_query = query if query else "in:inbox"
        result = service.users().messages().list(
            userId="me", q=gmail_query, maxResults=max_results
        ).execute()

        messages = result.get("messages", [])
        emails = []
        for msg_ref in messages:
            msg = service.users().messages().get(
                userId="me",
                id=msg_ref["id"],
                format="metadata",
                metadataHeaders=["From", "To", "Subject", "Date"],
            ).execute()
            headers = _extract_headers(msg.get("payload", {}))
            emails.append({
                "id": msg["id"],
                "thread_id": msg.get("threadId"),
                "from": headers["from"],
                "subject": headers["subject"],
                "date": headers["date"],
                "snippet": _extract_snippet(msg),
                "unread": "UNREAD" in msg.get("labelIds", []),
            })

        return {"status": "success", "count": len(emails), "query": gmail_query, "emails": emails}
    except HttpError as e:
        return {"status": "error", "error": f"Gmail API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def search_emails(query: str, max_results: int = 10) -> dict:
    """Search Gmail using Gmail's standard search syntax.

    Use when the user asks "find emails about X", "any messages from Bob",
    "search for invoice from last week".

    Args:
        query (str): Gmail search query (e.g. "from:client subject:contract",
            "is:unread newer_than:3d").
        max_results (int): Max results. Default 10.

    Returns:
        dict: status and matching email summaries.
    """
    return list_recent_emails(max_results=max_results, query=query)


def read_email(message_id: str) -> dict:
    """Read the full body of a specific email.

    Use after listing or searching emails when the user wants the full content
    of a particular message (or when the agent needs full context to draft a reply).

    Args:
        message_id (str): The Gmail message ID from list/search results.

    Returns:
        dict: status, headers, and full text body.
    """
    try:
        service = _get_service()
        msg = service.users().messages().get(
            userId="me", id=message_id, format="full"
        ).execute()
        payload = msg.get("payload", {})
        headers = _extract_headers(payload)

        # Extract plain text body — walk parts recursively
        def find_text(p):
            mime = p.get("mimeType", "")
            if mime == "text/plain" and p.get("body", {}).get("data"):
                return base64.urlsafe_b64decode(p["body"]["data"]).decode("utf-8", errors="ignore")
            for part in p.get("parts", []):
                t = find_text(part)
                if t:
                    return t
            return ""

        body_text = find_text(payload) or msg.get("snippet", "")

        return {
            "status": "success",
            "id": message_id,
            "thread_id": msg.get("threadId"),
            "from": headers["from"],
            "to": headers["to"],
            "subject": headers["subject"],
            "date": headers["date"],
            "body": body_text[:5000],  # cap to keep responses manageable
        }
    except HttpError as e:
        return {"status": "error", "error": f"Gmail API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def draft_email(
    to: str,
    subject: str,
    body: str,
    cc: str = "",
    in_reply_to_message_id: str = "",
) -> dict:
    """Create a Gmail draft. Never sends — user must manually review and send.

    Use when the user asks to "draft an email", "compose a reply", or
    "write a message to someone". The Knowledge Agent can be called first
    to gather project context for the body.

    Args:
        to (str): Recipient email address (or comma-separated list).
        subject (str): Subject line.
        body (str): Plain text body.
        cc (str): Optional CC addresses.
        in_reply_to_message_id (str): If replying to an existing thread, the
            Gmail message ID of the message being replied to.

    Returns:
        dict: status, draft_id, and a message confirming it's saved as a draft.
    """
    try:
        service = _get_service()
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        if cc:
            message["cc"] = cc

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

        draft_body = {"message": {"raw": raw}}

        # If replying, link to the original thread
        if in_reply_to_message_id:
            try:
                original = service.users().messages().get(
                    userId="me", id=in_reply_to_message_id, format="metadata"
                ).execute()
                draft_body["message"]["threadId"] = original.get("threadId")
            except Exception:
                pass

        draft = service.users().drafts().create(userId="me", body=draft_body).execute()

        return {
            "status": "success",
            "draft_id": draft.get("id"),
            "message": "Draft saved. User must manually review and send from Gmail.",
            "to": to,
            "subject": subject,
        }
    except HttpError as e:
        return {"status": "error", "error": f"Gmail API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
