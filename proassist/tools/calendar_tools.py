"""Google Calendar tools for the Calendar Agent."""
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .google_auth import get_credentials


def _get_service():
    """Build a Calendar API client using cached credentials."""
    return build("calendar", "v3", credentials=get_credentials(), cache_discovery=False)


def _calendar_id() -> str:
    return os.environ.get("DEFAULT_CALENDAR_ID", "primary")


def _format_event(evt: dict) -> dict:
    """Reduce a Calendar event to the fields the agent cares about."""
    start = evt.get("start", {})
    end = evt.get("end", {})
    return {
        "id": evt.get("id"),
        "summary": evt.get("summary", "(no title)"),
        "description": evt.get("description", ""),
        "start": start.get("dateTime") or start.get("date"),
        "end": end.get("dateTime") or end.get("date"),
        "location": evt.get("location", ""),
        "attendees": [a.get("email") for a in evt.get("attendees", [])],
        "html_link": evt.get("htmlLink"),
    }


def list_events(
    days_ahead: int = 7,
    max_results: int = 20,
) -> dict:
    """List upcoming Google Calendar events.

    Use when the user asks "what's on my calendar", "what meetings do I have",
    "what's coming up this week", or as part of the daily briefing.

    Args:
        days_ahead (int): How many days from now to look ahead. Default 7.
        max_results (int): Max events to return. Default 20.

    Returns:
        dict: status and list of events with summary, start, end, attendees.
    """
    try:
        service = _get_service()
        now = datetime.now(timezone.utc)
        time_min = now.isoformat()
        time_max = (now + timedelta(days=days_ahead)).isoformat()

        result = service.events().list(
            calendarId=_calendar_id(),
            timeMin=time_min,
            timeMax=time_max,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        events = [_format_event(e) for e in result.get("items", [])]
        return {
            "status": "success",
            "count": len(events),
            "range_days": days_ahead,
            "events": events,
        }
    except HttpError as e:
        return {"status": "error", "error": f"Calendar API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def list_events_today(max_results: int = 20) -> dict:
    """List today's Calendar events from now until midnight local time.

    Use when the user asks "what's on my calendar today" or "what meetings do
    I have today".

    Args:
        max_results (int): Max events. Default 20.

    Returns:
        dict: status and list of today's events.
    """
    try:
        service = _get_service()
        now = datetime.now(timezone.utc)
        # End of today (midnight UTC tomorrow)
        end_of_day = now.replace(hour=23, minute=59, second=59, microsecond=0)

        result = service.events().list(
            calendarId=_calendar_id(),
            timeMin=now.isoformat(),
            timeMax=end_of_day.isoformat(),
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        events = [_format_event(e) for e in result.get("items", [])]
        return {"status": "success", "count": len(events), "events": events}
    except HttpError as e:
        return {"status": "error", "error": f"Calendar API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def create_event(
    title: str,
    start_iso: str,
    end_iso: str,
    description: str = "",
    attendees: str = "",
    location: str = "",
) -> dict:
    """Create a Google Calendar event.

    Use when the user asks to schedule a meeting, create an event, or block
    time on the calendar.

    Args:
        title (str): Event title/summary.
        start_iso (str): Start time in ISO 8601 format with timezone, e.g.
            "2026-04-08T10:00:00+05:30".
        end_iso (str): End time in ISO 8601 format with timezone.
        description (str): Optional description/notes.
        attendees (str): Comma-separated email addresses to invite.
        location (str): Optional location or meeting link.

    Returns:
        dict: status and the created event details.
    """
    try:
        service = _get_service()
        body = {
            "summary": title,
            "start": {"dateTime": start_iso},
            "end": {"dateTime": end_iso},
        }
        if description:
            body["description"] = description
        if location:
            body["location"] = location
        if attendees:
            body["attendees"] = [{"email": e.strip()} for e in attendees.split(",") if e.strip()]

        evt = service.events().insert(
            calendarId=_calendar_id(),
            body=body,
            sendUpdates="none",  # don't email attendees during testing
        ).execute()

        return {
            "status": "success",
            "event": _format_event(evt),
        }
    except HttpError as e:
        return {"status": "error", "error": f"Calendar API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def find_free_slot(
    duration_minutes: int = 30,
    days_ahead: int = 7,
    earliest_hour: int = 9,
    latest_hour: int = 18,
) -> dict:
    """Find the next available time slot in the user's calendar.

    Walks forward from now, working hours only (default 9am–6pm), and returns
    the first gap of the requested duration.

    Args:
        duration_minutes (int): Slot length needed. Default 30.
        days_ahead (int): How far to search. Default 7.
        earliest_hour (int): Earliest hour of day to consider. Default 9.
        latest_hour (int): Latest hour of day to consider. Default 18.

    Returns:
        dict: status and the suggested start/end ISO times.
    """
    try:
        service = _get_service()
        now = datetime.now(timezone.utc)
        time_max = now + timedelta(days=days_ahead)

        result = service.events().list(
            calendarId=_calendar_id(),
            timeMin=now.isoformat(),
            timeMax=time_max.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        # Build list of busy intervals
        busy = []
        for evt in result.get("items", []):
            s = evt.get("start", {}).get("dateTime")
            e = evt.get("end", {}).get("dateTime")
            if s and e:
                busy.append((datetime.fromisoformat(s.replace("Z", "+00:00")),
                             datetime.fromisoformat(e.replace("Z", "+00:00"))))

        # Walk forward in 15-min steps within working hours
        cursor = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        duration = timedelta(minutes=duration_minutes)
        end_search = now + timedelta(days=days_ahead)

        while cursor < end_search:
            local_hour = cursor.hour
            if earliest_hour <= local_hour < latest_hour:
                slot_end = cursor + duration
                conflict = any(s < slot_end and e > cursor for s, e in busy)
                if not conflict and slot_end.hour <= latest_hour:
                    return {
                        "status": "success",
                        "suggested_start": cursor.isoformat(),
                        "suggested_end": slot_end.isoformat(),
                        "duration_minutes": duration_minutes,
                    }
            cursor += timedelta(minutes=15)

        return {"status": "error", "error": f"No free slot found in next {days_ahead} days"}
    except HttpError as e:
        return {"status": "error", "error": f"Calendar API error: {e}"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
