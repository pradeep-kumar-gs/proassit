"""GitHub tools for the Task Agent — CRUD operations on Issues."""
import os
from typing import Optional
from github import Github, GithubException


def _get_client() -> Github:
    """Get authenticated GitHub client. Raises if GITHUB_TOKEN missing."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN not set in environment")
    return Github(token)


def _resolve_repo(repo: Optional[str]) -> str:
    """Resolve repo name, falling back to DEFAULT_GITHUB_REPO."""
    if repo:
        return repo
    default = os.environ.get("DEFAULT_GITHUB_REPO")
    if not default:
        raise RuntimeError("No repo specified and DEFAULT_GITHUB_REPO not set")
    return default


def create_issue(
    title: str,
    body: str = "",
    assignee: str = "",
    labels: str = "",
    repo: str = "",
) -> dict:
    """Create a new GitHub Issue.

    Use this whenever the user asks to create a task, track work, or file an
    issue. Also used after Meeting Mind extracts action items — each action
    item becomes an Issue.

    Args:
        title (str): Issue title (the task or action item).
        body (str): Markdown body — include deadline, priority reason, source meeting.
        assignee (str): GitHub username to assign. Empty string if unassigned.
        labels (str): Comma-separated labels like "priority:high,urgent".
            Use priority:high / priority:medium / priority:low for priority scoring.
        repo (str): Full repo name "owner/repo". Uses DEFAULT_GITHUB_REPO if empty.

    Returns:
        dict: Status, issue number, URL, and created fields.
    """
    try:
        repo_name = _resolve_repo(repo)
        gh = _get_client()
        repository = gh.get_repo(repo_name)

        kwargs = {"title": title, "body": body}
        if assignee:
            kwargs["assignee"] = assignee
        if labels:
            kwargs["labels"] = [l.strip() for l in labels.split(",") if l.strip()]

        issue = repository.create_issue(**kwargs)
        return {
            "status": "success",
            "issue_number": issue.number,
            "url": issue.html_url,
            "title": issue.title,
            "assignee": issue.assignee.login if issue.assignee else None,
            "labels": [l.name for l in issue.labels],
            "repo": repo_name,
        }
    except GithubException as e:
        return {
            "status": "error",
            "error": f"GitHub API error: {e.data.get('message', str(e))}",
            "code": e.status,
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def list_issues(
    state: str = "open",
    assignee: str = "",
    labels: str = "",
    repo: str = "",
    limit: int = 20,
) -> dict:
    """List GitHub Issues with optional filters.

    Use when the user asks "what are my open issues", "list tasks",
    "what's assigned to Bob", etc.

    Args:
        state (str): Issue state — "open", "closed", or "all". Default "open".
        assignee (str): Filter by assignee username. Empty for all.
        labels (str): Comma-separated labels to filter by.
        repo (str): Full repo name. Uses DEFAULT_GITHUB_REPO if empty.
        limit (int): Max issues to return. Default 20.

    Returns:
        dict: Status and list of issue dicts with number, title, state,
            assignee, labels, created_at, updated_at, url.
    """
    try:
        repo_name = _resolve_repo(repo)
        gh = _get_client()
        repository = gh.get_repo(repo_name)

        kwargs = {"state": state}
        if assignee:
            kwargs["assignee"] = assignee
        if labels:
            kwargs["labels"] = [l.strip() for l in labels.split(",") if l.strip()]

        issues = []
        for i, issue in enumerate(repository.get_issues(**kwargs)):
            if i >= limit:
                break
            # Skip PRs (get_issues returns both in GitHub API)
            if issue.pull_request:
                continue
            issues.append({
                "number": issue.number,
                "title": issue.title,
                "state": issue.state,
                "assignee": issue.assignee.login if issue.assignee else None,
                "labels": [l.name for l in issue.labels],
                "created_at": issue.created_at.isoformat(),
                "updated_at": issue.updated_at.isoformat(),
                "url": issue.html_url,
            })

        return {
            "status": "success",
            "count": len(issues),
            "repo": repo_name,
            "filter": {"state": state, "assignee": assignee, "labels": labels},
            "issues": issues,
        }
    except GithubException as e:
        return {"status": "error", "error": f"GitHub API error: {e.data.get('message', str(e))}", "code": e.status}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def update_issue(
    issue_number: int,
    state: str = "",
    comment: str = "",
    add_labels: str = "",
    repo: str = "",
) -> dict:
    """Update a GitHub Issue — change state, add labels, or add a comment.

    Use when user says "close issue 42", "mark #15 as done", "add a comment
    to issue 7 saying X", or "label #20 as urgent".

    Args:
        issue_number (int): The issue number to update.
        state (str): New state — "open" or "closed". Empty to leave unchanged.
        comment (str): Comment to add to the issue. Empty to skip.
        add_labels (str): Comma-separated labels to add.
        repo (str): Full repo name. Uses DEFAULT_GITHUB_REPO if empty.

    Returns:
        dict: Status and updated issue details.
    """
    try:
        repo_name = _resolve_repo(repo)
        gh = _get_client()
        repository = gh.get_repo(repo_name)
        issue = repository.get_issue(issue_number)

        changes = []
        if state and state in ("open", "closed"):
            issue.edit(state=state)
            changes.append(f"state={state}")
        if add_labels:
            new_labels = [l.strip() for l in add_labels.split(",") if l.strip()]
            for lbl in new_labels:
                issue.add_to_labels(lbl)
            changes.append(f"added labels={new_labels}")
        if comment:
            issue.create_comment(comment)
            changes.append("comment added")

        # Re-read to get updated state
        updated = repository.get_issue(issue_number)
        return {
            "status": "success",
            "issue_number": issue_number,
            "changes": changes,
            "current_state": updated.state,
            "labels": [l.name for l in updated.labels],
            "url": updated.html_url,
        }
    except GithubException as e:
        return {"status": "error", "error": f"GitHub API error: {e.data.get('message', str(e))}", "code": e.status}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def search_issues(query: str, repo: str = "", limit: int = 20) -> dict:
    """Search GitHub Issues by text query (title/body).

    Use when user asks "find issues about X", "search for payment bug",
    "any open issues mentioning OAuth?".

    Args:
        query (str): Search text.
        repo (str): Full repo name. Uses DEFAULT_GITHUB_REPO if empty.
        limit (int): Max results. Default 20.

    Returns:
        dict: Status and matching issues.
    """
    try:
        repo_name = _resolve_repo(repo)
        gh = _get_client()
        # GitHub search syntax: "query repo:owner/name is:issue"
        search_query = f"{query} repo:{repo_name} is:issue"
        results = gh.search_issues(search_query)

        issues = []
        for i, issue in enumerate(results):
            if i >= limit:
                break
            issues.append({
                "number": issue.number,
                "title": issue.title,
                "state": issue.state,
                "assignee": issue.assignee.login if issue.assignee else None,
                "labels": [l.name for l in issue.labels],
                "url": issue.html_url,
            })

        return {
            "status": "success",
            "query": query,
            "count": len(issues),
            "repo": repo_name,
            "issues": issues,
        }
    except GithubException as e:
        return {"status": "error", "error": f"GitHub API error: {e.data.get('message', str(e))}", "code": e.status}
    except Exception as e:
        return {"status": "error", "error": str(e)}
