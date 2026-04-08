# ProAssist — Multi-Agent Productivity Assistant

A conversational AI assistant built with **Google ADK** and **Gemini 2.5 Flash** that coordinates 6 specialized sub-agents to manage your meetings, tasks, schedule, and email — and connects the dots across all of them.

> **Track:** GenAI Academy APAC — Multi-Agent + MCP/AlloyDB AI Track

## What it does

You paste a meeting transcript. ProAssist:
1. Extracts structured action items, decisions, and follow-ups
2. Creates a GitHub Issue for each action item with priority labels
3. Stores entities, relationships, and events in a Firestore knowledge graph
4. Lets you ask "where does X stand?" and gives you cited evidence with reasoning

You ask for your daily briefing. ProAssist pulls from Calendar + GitHub + Gmail + the knowledge graph, then composes a single prioritized summary with **proactive cross-source suggestions** (e.g. "You have a 1:1 with Bob at 2pm — Issue #4 is high-priority and worth discussing").

## Why it's different

Most productivity tools are single-purpose. Jira tracks tasks. Calendar tracks meetings. Gmail tracks emails. None connect the dots.

ProAssist's **knowledge graph** is the differentiator — entities (people, projects), typed relationships (owns, blocks, depends_on), and timestamped events let it answer status questions with cited evidence pulled from multiple sources, not just summaries.

> *"Not what was said in meetings, but where things actually stand."*

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  USER (ADK Web Chat UI)                                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR (Gemini 2.5 Flash, ADK root_agent)            │
│  Routes intent, chains sub-agents in a single turn          │
└──┬───────────┬───────────┬───────────┬───────────┬──────────┘
   │           │           │           │           │
   ▼           ▼           ▼           ▼           ▼
┌──────┐  ┌──────┐  ┌─────────┐  ┌────────┐  ┌────────┐
│ Mtg  │  │ Task │  │Knowledge│  │Calendar│  │ Email  │
│ Mind │  │Agent │  │  Agent  │  │ Agent  │  │ Agent  │
└──────┘  └──┬───┘  └────┬────┘  └───┬────┘  └───┬────┘
             │           │           │           │
             ▼           ▼           ▼           ▼
         ┌──────┐  ┌──────────┐  ┌────────┐  ┌──────┐
         │GitHub│  │Firestore │  │  GCal  │  │Gmail │
         │ API  │  │  Graph   │  │  API   │  │ API  │
         └──────┘  └──────────┘  └────────┘  └──────┘

         ┌───────────────────────────────────────┐
         │  Briefing Agent — aggregates all      │
         │  sources into one daily summary       │
         └───────────────────────────────────────┘
```

## Sub-agents

| Agent | What it does | Tools |
|---|---|---|
| **Meeting Mind** | Extracts action items, decisions, follow-ups, priority scoring from raw notes or transcripts | File parsers (.txt/.vtt/.srt) |
| **Task Agent** | Manages tasks as GitHub Issues — create, list, update, search | PyGithub (Issues, labels, assignees) |
| **Knowledge Agent** | Maintains a knowledge graph of entities + relationships + events; answers "where does X stand?" with cited reasoning | Firestore |
| **Calendar Agent** | Lists events, creates meetings, finds free slots | Google Calendar API |
| **Email Agent** | Reads Gmail threads, drafts replies (never auto-sends) | Gmail API |
| **Briefing Agent** | Aggregates calendar + tasks + email + graph into one daily briefing with proactive cross-source insights | Calls all of the above |

## Tech stack

- **Agent framework:** Google ADK with `AgentTool` chaining
- **LLM:** Gemini 2.5 Flash
- **Database:** Firestore (asia-south1)
- **APIs:** GitHub REST, Google Calendar, Gmail
- **HTTP:** FastAPI + Uvicorn
- **Deployment:** Google Cloud Run (asia-south1, Mumbai)
- **Auth:** OAuth 2.0 for Google services, PAT for GitHub

## Project structure

```
.
├── app.py                         # FastAPI entry + auth middleware
├── Dockerfile
├── requirements.txt
├── .env.example
├── DEMO_SCRIPT.md                 # Guided walkthrough with sample prompts
├── proassist/
│   ├── agent.py                   # Root orchestrator
│   ├── prompts/                   # System prompts for each agent
│   ├── sub_agents/                # 6 sub-agents
│   ├── tools/                     # Tool functions (GitHub, Firestore, Calendar, Gmail)
│   └── test_data/                 # Sample meeting notes for demos
└── scripts/
    └── bootstrap_oauth.py         # One-time Google OAuth setup
```

## Setup

### Prerequisites

- Python 3.13+
- A GCP project with Firestore enabled
- A GitHub repo for issue tracking
- A Google account whose Calendar/Gmail you want to access

### 1. Clone and install

```bash
git clone <this-repo-url>
cd proassist-hackathon
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Set up credentials

```bash
cp .env.example .env
```

Then fill in `.env`:

- **`GOOGLE_API_KEY`** — from https://aistudio.google.com/apikey (paid tier recommended)
- **`GITHUB_TOKEN`** — from https://github.com/settings/tokens (`repo` scope)
- **`DEFAULT_GITHUB_REPO`** — `username/repo` you want issues created in
- **`GOOGLE_CLOUD_PROJECT`** — your GCP project ID
- **`GOOGLE_OAUTH_CLIENT_ID`** + **`GOOGLE_OAUTH_CLIENT_SECRET`** — from a Desktop OAuth client at https://console.cloud.google.com/apis/credentials

### 3. Enable Google Cloud APIs

```bash
gcloud services enable firestore.googleapis.com \
                       calendar-json.googleapis.com \
                       gmail.googleapis.com

gcloud auth application-default login

# Create the Firestore database (one time, free tier)
gcloud firestore databases create --location=asia-south1
```

### 4. Mint the OAuth refresh token (one time)

```bash
python scripts/bootstrap_oauth.py
```

This opens a browser. Sign in with the Google account whose Calendar/Gmail you want ProAssist to access. The refresh token gets saved to `.env` automatically.

> **Note:** The Google account must be added as a Test User on the OAuth consent screen, otherwise sign-in is blocked.

### 5. Run locally

```bash
python app.py
```

Open http://localhost:8080/dev-ui/?app=proassist in your browser.

### 6. Deploy to Cloud Run

```bash
gcloud run deploy proassist \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --memory=512Mi \
  --min-instances=0 \
  --max-instances=1 \
  --set-env-vars="GOOGLE_API_KEY=...,GITHUB_TOKEN=...,DEFAULT_GITHUB_REPO=...,GOOGLE_OAUTH_CLIENT_ID=...,GOOGLE_OAUTH_CLIENT_SECRET=...,GOOGLE_OAUTH_REFRESH_TOKEN=...,GOOGLE_CLOUD_PROJECT=..."
```

`--min-instances=0` keeps the bill at essentially zero — Cloud Run only charges per request.

## Optional: HTTP Basic Auth for public deployments

If you deploy publicly and want to gate access, set both `UI_USERNAME` and `UI_PASSWORD` in your env vars. The middleware in `app.py` will require Basic Auth on every request. Leave both blank to disable.

## Demo

See [DEMO_SCRIPT.md](./DEMO_SCRIPT.md) for a guided walkthrough with sample prompts and 5 example meeting transcripts in `proassist/test_data/`.

## License

MIT — see LICENSE file (or add one).
