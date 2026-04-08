"""Knowledge Agent sub-agent — knowledge graph and cross-source reasoning."""
from google.adk.agents import Agent

from ..prompts.knowledge_prompt import KNOWLEDGE_PROMPT
from ..tools.knowledge_tools import (
    upsert_entity,
    query_entities,
    upsert_relationship,
    query_relationships,
    add_event,
    query_events,
    store_meeting,
    search_meetings,
)


knowledge_agent = Agent(
    name="knowledge_agent",
    model="gemini-2.5-flash",
    description=(
        "Maintains a Firestore knowledge graph of people, projects, decisions, and "
        "relationships. Answers status questions like 'Where does X stand?', "
        "'Who is blocked?', and 'What do we know about Y?' by cross-referencing "
        "the graph, meeting history, and events. Updates the graph after meetings "
        "are processed. Always cites sources with [1] [2] [3] markers."
    ),
    instruction=KNOWLEDGE_PROMPT,
    tools=[
        upsert_entity, query_entities,
        upsert_relationship, query_relationships,
        add_event, query_events,
        store_meeting, search_meetings,
    ],
)
