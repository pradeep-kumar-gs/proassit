"""Task Agent sub-agent — manages GitHub Issues."""
from google.adk.agents import Agent

from ..prompts.task_prompt import TASK_PROMPT
from ..tools.github_tools import (
    create_issue,
    list_issues,
    update_issue,
    search_issues,
)


task_agent = Agent(
    name="task_agent",
    model="gemini-2.5-flash",
    description=(
        "Manages tasks as GitHub Issues. Creates issues from action items, "
        "lists/filters existing issues, updates status or labels, and searches. "
        "Use whenever the user wants to create, view, update, or search tasks, "
        "or when Meeting Mind extracts action items that need to be tracked."
    ),
    instruction=TASK_PROMPT,
    tools=[create_issue, list_issues, update_issue, search_issues],
)
