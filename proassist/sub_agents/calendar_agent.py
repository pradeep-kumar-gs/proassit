"""Calendar Agent sub-agent — manages Google Calendar."""
from google.adk.agents import Agent

from ..prompts.calendar_prompt import CALENDAR_PROMPT
from ..tools.calendar_tools import (
    list_events,
    list_events_today,
    create_event,
    find_free_slot,
)


calendar_agent = Agent(
    name="calendar_agent",
    model="gemini-2.5-flash",
    description=(
        "Manages the user's Google Calendar. Lists upcoming events, creates new "
        "meetings, finds free time slots, and reports on today's schedule. Use "
        "whenever the user asks about meetings, scheduling, availability, or "
        "needs to book time on the calendar."
    ),
    instruction=CALENDAR_PROMPT,
    tools=[list_events, list_events_today, create_event, find_free_slot],
)
