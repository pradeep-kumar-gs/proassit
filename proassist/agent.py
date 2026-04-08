"""ProAssist root agent — orchestrates all sub-agents."""
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from .prompts.orchestrator_prompt import ORCHESTRATOR_PROMPT
from .sub_agents.meeting_mind import meeting_mind_agent
from .sub_agents.task_agent import task_agent
from .sub_agents.knowledge_agent import knowledge_agent
from .sub_agents.calendar_agent import calendar_agent
from .sub_agents.email_agent import email_agent
from .sub_agents.briefing_agent import briefing_agent

load_dotenv()


# Wrap each sub-agent as a tool so the orchestrator can call them sequentially
# in a single turn (chained workflows like notes -> issues -> graph update).
root_agent = Agent(
    name="proassist",
    model="gemini-2.5-flash",
    description=(
        "Multi-agent productivity assistant that processes meetings, manages tasks, "
        "tracks real-time project status, handles calendar and email, and generates "
        "daily briefings by coordinating specialized sub-agents."
    ),
    instruction=ORCHESTRATOR_PROMPT,
    tools=[
        AgentTool(agent=meeting_mind_agent),
        AgentTool(agent=task_agent),
        AgentTool(agent=knowledge_agent),
        AgentTool(agent=calendar_agent),
        AgentTool(agent=email_agent),
        AgentTool(agent=briefing_agent),
    ],
)
