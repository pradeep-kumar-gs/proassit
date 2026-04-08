"""Briefing Agent sub-agent — daily summary aggregating all sources."""
from google.adk.agents import Agent

from ..prompts.briefing_prompt import BRIEFING_PROMPT
from ..tools.calendar_tools import list_events_today
from ..tools.github_tools import list_issues
from ..tools.email_tools import list_recent_emails
from ..tools.knowledge_tools import query_entities


def list_calendar_today() -> dict:
    """Get today's Google Calendar events for the daily briefing.

    Returns:
        dict: Today's events from now until end of day.
    """
    return list_events_today(max_results=20)


def list_open_issues_for_briefing() -> dict:
    """List all open GitHub Issues for inclusion in the daily briefing.

    Returns:
        dict: Open issues across the default repo with assignee and labels.
    """
    return list_issues(state="open", limit=50)


def list_recent_inbox_for_briefing() -> dict:
    """Pull recent unread inbox emails for the briefing.

    Returns:
        dict: Recent unread emails from the user's Gmail inbox.
    """
    return list_recent_emails(max_results=10, query="is:unread in:inbox")


def get_stale_entities() -> dict:
    """Get all entities from the knowledge graph (caller filters for stale).

    Returns:
        dict: All entities with their last_activity timestamps.
    """
    return query_entities(limit=100)


briefing_agent = Agent(
    name="briefing_agent",
    model="gemini-2.5-flash",
    description=(
        "Generates the user's daily briefing — a single prioritized summary "
        "aggregating today's calendar events, overdue and due-soon GitHub Issues, "
        "stale knowledge graph items, unread emails, and proactive suggestions. "
        "Use whenever the user asks for a daily briefing, morning summary, "
        "'what's on my plate', or 'what should I focus on today'."
    ),
    instruction=BRIEFING_PROMPT,
    tools=[
        list_calendar_today,
        list_open_issues_for_briefing,
        list_recent_inbox_for_briefing,
        get_stale_entities,
    ],
)
