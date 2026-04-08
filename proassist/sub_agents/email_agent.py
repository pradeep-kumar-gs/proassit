"""Email Agent sub-agent — reads Gmail and drafts replies (never sends)."""
from google.adk.agents import Agent

from ..prompts.email_prompt import EMAIL_PROMPT
from ..tools.email_tools import (
    list_recent_emails,
    search_emails,
    read_email,
    draft_email,
)


email_agent = Agent(
    name="email_agent",
    model="gemini-2.5-flash",
    description=(
        "Reads Gmail threads and drafts replies. Use whenever the user asks "
        "about their inbox, wants to search emails, read a specific message, "
        "or compose/draft a reply. NEVER sends emails — only creates drafts "
        "for the user to review and send manually."
    ),
    instruction=EMAIL_PROMPT,
    tools=[list_recent_emails, search_emails, read_email, draft_email],
)
