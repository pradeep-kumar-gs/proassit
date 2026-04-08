# ProAssist Demo Script

A guided walkthrough showing all 6 agents working together. Designed for live demos, hackathon judging, or self-exploration.

## Access

| | |
|--|--|
| **URL** | https://proassist-130346257150.asia-south1.run.app/dev-ui/?app=proassist |
| **Username** | `proassist` |
| **Password** | `proassit$apac#hack2026` |

When the browser prompts for credentials, enter both. The chat UI will load.

> **Tip:** Click **+ New session** in the top-right between major demo sections to keep the conversation focused. Sessions persist context, so a fresh session = fresh start.

---

## Sample Meeting Files

Three realistic meeting transcripts are included in `proassist/test_data/`:

| File | Type | Best for showing |
|---|---|---|
| `sample_notes.txt` | Sprint planning (basic) | Quick demo, 4 action items |
| `sample_product_launch.txt` | Cross-functional launch sync | Critical priorities, blockers, 8+ action items, dependencies |
| `sample_engineering_review.txt` | Architecture review | Technical decisions, security findings, parallel workstreams |
| `sample_customer_call.txt` | External customer QBR | External commitments, contract terms, follow-up dates |
| `sample_transcript.vtt` | Google Meet export | Demonstrates VTT timestamp parsing |

To use any of them in the chat: open the file, copy the contents, paste into the chat with a wrapper prompt (see examples below).

---

## Demo Flow — 6 Steps

### Step 1: Process meeting notes (chains 3 agents in one turn)

**Open** `proassist/test_data/sample_product_launch.txt`, copy the entire contents, then paste into chat with this wrapper:

```
Process these meeting notes from today, April 7, 2026.

1. Use meeting_mind to extract action items, decisions, and follow-ups
2. Use task_agent to create one GitHub Issue per action item
3. Use knowledge_agent to store the meeting and update the graph

Notes:

[paste the file contents here]
```

**What you should see:**
- ProAssist routes to `meeting_mind` first → returns structured JSON
- Then `task_agent` creates 8-10 GitHub Issues with priority labels
- Then `knowledge_agent` stores the meeting and creates entities/relationships
- Final summary: number of issues created, critical items highlighted

**Verify:** Open https://github.com/pradeep-kumar-gs/proassist-demo/issues — new issues should be there with labels like `priority:high`, `urgent`.

---

### Step 2: Status query with cited reasoning

After Step 1 (or anytime), ask:

```
Where does the refund flow stand? I need full sources and reasoning.
```

**What you should see:**
- Routes to `knowledge_agent`
- Returns a structured response:
  - **Status:** in_progress — risk level: at risk / on track / overdue
  - **Sources:** 3-4 numbered citations [1] [2] [3] [4] from meeting/event log/graph/GitHub
  - **Reasoning:** arrow bullets explaining how each conclusion was reached
  - **💡 Suggestion:** one concrete next step

This demonstrates the **reasoning transparency** feature — every status answer is traceable.

---

### Step 3: Calendar check

```
What's on my calendar in the next 5 days?
```

**What you should see:**
- Routes to `calendar_agent`
- Returns real Google Calendar events grouped by date
- Includes attendees if present

Try follow-ups like:
- `Find me a free 30-minute slot tomorrow afternoon`
- `Show me today's events only`

---

### Step 4: Email triage

```
Show me unread emails in my inbox.
```

**What you should see:**
- Routes to `email_agent`
- Returns up to 10 recent unread messages with sender/subject/snippet

Try a search:
```
Search for any emails from GitHub in the last week.
```

Then a draft:
```
Draft a reply to bob@example.com with subject "API Migration Update" letting him know the refund flow work is in progress and we expect to merge by end of week. Save it as a draft.
```

The agent will create a Gmail draft (visible in your Gmail Drafts folder). It **never auto-sends**.

---

### Step 5: Daily briefing (the showpiece)

```
Give me my daily briefing for today.
```

**What you should see:**
- Routes to `briefing_agent`
- Aggregates from Calendar + GitHub + Gmail + Knowledge Graph in parallel
- Returns a single structured summary:
  - 📅 Meetings today
  - 🔴 Overdue items
  - 🟡 Due soon / in progress
  - 📧 Unanswered emails
  - 💡 Smart suggestions that **connect dots** ("You have a 1:1 with Bob at 2pm — Issue #4 is high-priority and worth discussing")

This is the most impressive single demo because it shows all 6 agents collaborating.

---

### Step 6: Cross-source insight

```
Who's blocked right now? Look at GitHub issues and the knowledge graph.
```

or

```
Are there any high-priority items that haven't been touched in days?
```

**What you should see:**
- Routes to `knowledge_agent` (and possibly `task_agent`)
- Traverses entity relationships and event timeline
- Surfaces stale items proactively

---

## Other Useful Prompts

### Quick task creation (no meeting needed)
```
Create a GitHub Issue: "Investigate slow query in dashboard analytics"
with priority high, assigned to me, body: "Users are reporting 10+ second
load times on the dashboard. Need to profile the query and add an index."
```

### Knowledge graph query
```
What do we know about the API migration? Tell me everything — owner,
deadline, related issues, blocking impact.
```

### Schedule a follow-up meeting
```
Schedule a 30-min sync about the API migration tomorrow at 2pm IST.
Title: "API Migration Sync".
```

### Combine calendar + tasks
```
I have a 1:1 with Bob today. What should we discuss based on his open issues?
```

---

## Troubleshooting

**400 INVALID_ARGUMENT error**
This is an ADK session-state issue. Click **+ New session** in the top-right and try again with a fresh session.

**"Quota exceeded"**
The Gemini API has rate limits. Wait 30-60 seconds and retry.

**Empty calendar / inbox**
Make sure the OAuth refresh token is still valid. The Google account whose Calendar/Gmail you want to access must be a test user on the OAuth consent screen.

**GitHub issue creation fails**
Check that `GITHUB_TOKEN` is valid and has `repo` scope. Token might have expired.

---

## What's Happening Under the Hood

When you send a single message, the orchestrator (Gemini 2.5 Flash) decides which sub-agents to call. Each sub-agent has its own model invocation, its own tools (Firestore, GitHub API, Calendar API, Gmail API), and its own structured output. The orchestrator chains them via ADK's `AgentTool` wrapper, so multi-step workflows happen in a single conversational turn.

For status questions, the **knowledge graph** is the secret sauce — entities (people, projects), typed relationships (owns, blocks, depends_on), and timestamped events let the Knowledge Agent answer "where does X stand?" with cited evidence pulled from multiple sources.

For the daily briefing, the **briefing agent** runs 4 tools in parallel (calendar, issues, emails, entities) and then composes a single ranked summary with cross-source insights.
