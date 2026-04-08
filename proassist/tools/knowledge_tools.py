"""Firestore-backed knowledge graph tools for the Knowledge Agent."""
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from google.cloud import firestore


_client: Optional[firestore.Client] = None


def _get_client() -> firestore.Client:
    """Lazy-init Firestore client using ADC."""
    global _client
    if _client is None:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT", "pradeep2002gs")
        _client = firestore.Client(project=project)
    return _client


def _slugify(name: str) -> str:
    """Convert a name into a stable entity ID slug."""
    s = re.sub(r"[^\w\s-]", "", name.lower()).strip()
    s = re.sub(r"[\s_-]+", "_", s)
    return s or "unknown"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ============================================================
# ENTITIES
# ============================================================

def upsert_entity(
    name: str,
    entity_type: str,
    summary: str = "",
    status: str = "unknown",
    aliases: str = "",
    github_repo: str = "",
    github_issues: str = "",
) -> dict:
    """Create or update an entity in the knowledge graph.

    Entities are people, projects, features, tools, or teams that the system
    learns about from meetings, GitHub, and conversations.

    Args:
        name (str): Canonical name (e.g. "API Migration", "Bob").
        entity_type (str): One of "person", "project", "feature", "tool", "team".
        summary (str): One-line description for quick context.
        status (str): "in_progress", "done", "blocked", or "unknown".
        aliases (str): Comma-separated alternate names (e.g. "api v2,api upgrade").
        github_repo (str): Linked GitHub repo "owner/name" if applicable.
        github_issues (str): Comma-separated GitHub issue numbers (e.g. "42,58").

    Returns:
        dict: status and the entity_id.
    """
    try:
        db = _get_client()
        entity_id = _slugify(f"{entity_type}_{name}")
        ref = db.collection("entities").document(entity_id)
        snapshot = ref.get()

        now = _now_iso()
        alias_list = [a.strip() for a in aliases.split(",") if a.strip()]
        issue_list = [int(i.strip()) for i in github_issues.split(",") if i.strip().isdigit()]

        if snapshot.exists:
            existing = snapshot.to_dict()
            data = {
                "name": name,
                "type": entity_type,
                "summary": summary or existing.get("summary", ""),
                "status": status if status != "unknown" else existing.get("status", "unknown"),
                "aliases": list(set(existing.get("aliases", []) + alias_list)),
                "github_refs": {
                    "repo": github_repo or existing.get("github_refs", {}).get("repo", ""),
                    "issues": list(set(existing.get("github_refs", {}).get("issues", []) + issue_list)),
                },
                "last_activity": now,
                "first_seen": existing.get("first_seen", now),
            }
            ref.update(data)
            action = "updated"
        else:
            data = {
                "name": name,
                "type": entity_type,
                "summary": summary,
                "status": status,
                "aliases": alias_list,
                "github_refs": {"repo": github_repo, "issues": issue_list},
                "first_seen": now,
                "last_activity": now,
            }
            ref.set(data)
            action = "created"

        return {"status": "success", "action": action, "entity_id": entity_id, "name": name}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def query_entities(
    name_or_alias: str = "",
    entity_type: str = "",
    limit: int = 20,
) -> dict:
    """Find entities in the knowledge graph by name, alias, or type.

    Args:
        name_or_alias (str): Search text. Matches name (case-insensitive) and aliases.
        entity_type (str): Filter by type. Empty for all types.
        limit (int): Max results.

    Returns:
        dict: status and list of matching entities with id, name, type, status, summary.
    """
    try:
        db = _get_client()
        query = db.collection("entities")
        if entity_type:
            query = query.where(filter=firestore.FieldFilter("type", "==", entity_type))

        results = []
        search_lower = (name_or_alias or "").lower().strip()

        for doc in query.limit(limit * 3).stream():  # over-fetch for substring filter
            data = doc.to_dict()
            if search_lower:
                name = data.get("name", "").lower()
                aliases = [a.lower() for a in data.get("aliases", [])]
                if search_lower not in name and not any(search_lower in a or a in search_lower for a in aliases):
                    continue
            results.append({
                "id": doc.id,
                "name": data.get("name"),
                "type": data.get("type"),
                "status": data.get("status"),
                "summary": data.get("summary"),
                "aliases": data.get("aliases", []),
                "github_refs": data.get("github_refs", {}),
                "last_activity": data.get("last_activity"),
            })
            if len(results) >= limit:
                break

        return {"status": "success", "count": len(results), "entities": results}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ============================================================
# RELATIONSHIPS
# ============================================================

def upsert_relationship(
    from_entity_id: str,
    to_entity_id: str,
    relation_type: str,
    source: str = "",
    confidence: float = 0.9,
) -> dict:
    """Create a typed relationship between two entities.

    Relationship types: "owns", "blocks", "depends_on", "decided",
    "assigned", "reviews", "part_of", "mentioned_in".

    Args:
        from_entity_id (str): Source entity ID.
        to_entity_id (str): Target entity ID.
        relation_type (str): Type of relationship.
        source (str): Where this relationship was learned (meeting_id, github_issue, etc.).
        confidence (float): 0.0–1.0. Use 0.9 for explicit, 0.7 for inferred.

    Returns:
        dict: status and relationship_id.
    """
    try:
        db = _get_client()
        rel_id = f"{from_entity_id}__{relation_type}__{to_entity_id}"
        ref = db.collection("relationships").document(rel_id)
        ref.set({
            "from_entity": from_entity_id,
            "to_entity": to_entity_id,
            "type": relation_type,
            "source": source,
            "confidence": confidence,
            "timestamp": _now_iso(),
        })
        return {"status": "success", "relationship_id": rel_id}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def query_relationships(
    entity_id: str,
    relation_type: str = "",
    direction: str = "both",
) -> dict:
    """Find relationships involving an entity.

    Args:
        entity_id (str): The entity to query.
        relation_type (str): Filter by type. Empty for all.
        direction (str): "from", "to", or "both".

    Returns:
        dict: status and list of relationships.
    """
    try:
        db = _get_client()
        results = []

        if direction in ("from", "both"):
            q = db.collection("relationships").where(
                filter=firestore.FieldFilter("from_entity", "==", entity_id))
            if relation_type:
                q = q.where(filter=firestore.FieldFilter("type", "==", relation_type))
            for doc in q.stream():
                d = doc.to_dict()
                d["id"] = doc.id
                d["direction"] = "outgoing"
                results.append(d)

        if direction in ("to", "both"):
            q = db.collection("relationships").where(
                filter=firestore.FieldFilter("to_entity", "==", entity_id))
            if relation_type:
                q = q.where(filter=firestore.FieldFilter("type", "==", relation_type))
            for doc in q.stream():
                d = doc.to_dict()
                d["id"] = doc.id
                d["direction"] = "incoming"
                results.append(d)

        return {"status": "success", "count": len(results), "relationships": results}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ============================================================
# EVENTS (timeline)
# ============================================================

def add_event(
    entity_id: str,
    event_type: str,
    detail: str,
    source: str = "",
) -> dict:
    """Log a timestamped event for an entity.

    Event types: "status_change", "mention", "commit", "pr_update",
    "decision", "deadline_set", "issue_created", "issue_closed".

    Args:
        entity_id (str): The entity this event relates to.
        event_type (str): Type of event.
        detail (str): Human-readable description.
        source (str): "github", "meeting", "gmail", "user", "calendar".

    Returns:
        dict: status and event_id.
    """
    try:
        db = _get_client()
        event_id = str(uuid.uuid4())
        db.collection("events").document(event_id).set({
            "entity_id": entity_id,
            "type": event_type,
            "detail": detail,
            "source": source,
            "timestamp": _now_iso(),
        })
        return {"status": "success", "event_id": event_id}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def query_events(entity_id: str, limit: int = 20) -> dict:
    """Get the timeline of events for an entity, newest first.

    Args:
        entity_id (str): The entity to query.
        limit (int): Max events.

    Returns:
        dict: status and list of events.
    """
    try:
        db = _get_client()
        # Filter only — sort in Python to avoid needing a composite index
        q = db.collection("events").where(
            filter=firestore.FieldFilter("entity_id", "==", entity_id))
        events = []
        for doc in q.stream():
            d = doc.to_dict()
            d["id"] = doc.id
            events.append(d)
        events.sort(key=lambda e: e.get("timestamp", ""), reverse=True)
        return {"status": "success", "count": len(events[:limit]), "events": events[:limit]}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ============================================================
# MEETINGS
# ============================================================

def store_meeting(
    title: str,
    date: str,
    summary: str,
    participants: str = "",
    topics: str = "",
    tone: str = "neutral",
) -> dict:
    """Store a processed meeting record from Meeting Mind output.

    Args:
        title (str): Meeting title.
        date (str): Meeting date YYYY-MM-DD.
        summary (str): 2-3 sentence summary.
        participants (str): Comma-separated participant names.
        topics (str): Comma-separated topics.
        tone (str): Meeting tone.

    Returns:
        dict: status and meeting_id.
    """
    try:
        db = _get_client()
        meeting_id = _slugify(f"meeting_{date}_{title}")
        db.collection("meetings").document(meeting_id).set({
            "title": title,
            "date": date,
            "summary": summary,
            "participants": [p.strip() for p in participants.split(",") if p.strip()],
            "topics": [t.strip() for t in topics.split(",") if t.strip()],
            "tone": tone,
            "stored_at": _now_iso(),
        })
        return {"status": "success", "meeting_id": meeting_id}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def search_meetings(query: str = "", limit: int = 10) -> dict:
    """Search meeting history by topic or summary keywords.

    Args:
        query (str): Search text. Empty returns most recent.
        limit (int): Max results.

    Returns:
        dict: status and list of meetings.
    """
    try:
        db = _get_client()
        q_lower = (query or "").lower().strip()
        results = []
        for doc in db.collection("meetings").limit(limit * 3).stream():
            d = doc.to_dict()
            if q_lower:
                haystack = (d.get("summary", "") + " " + " ".join(d.get("topics", []))).lower()
                if q_lower not in haystack:
                    continue
            d["id"] = doc.id
            results.append(d)
            if len(results) >= limit:
                break
        return {"status": "success", "count": len(results), "meetings": results}
    except Exception as e:
        return {"status": "error", "error": str(e)}
