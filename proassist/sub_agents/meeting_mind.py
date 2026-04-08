"""Meeting Mind sub-agent — processes meeting notes into structured output."""
from google.adk.agents import Agent

from ..prompts.meeting_mind_prompt import MEETING_MIND_PROMPT
from ..tools.meeting_tools import parse_transcript_file


meeting_mind_agent = Agent(
    name="meeting_mind",
    model="gemini-2.5-flash",
    description=(
        "Processes meeting notes and transcripts into structured JSON output: "
        "summary, action items with priority scoring, key decisions, follow-up "
        "suggestions, participants, topics, and tone. Use this agent whenever the "
        "user provides meeting notes, transcripts, or pastes raw meeting content."
    ),
    instruction=MEETING_MIND_PROMPT,
    tools=[parse_transcript_file],
)
