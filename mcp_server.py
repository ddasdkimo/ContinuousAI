"""
ContinuousAI MCP Server

Allows Claude Code sessions (or any MCP client) to connect as AI agents
and interact with the ContinuousAI platform via MCP tools.

Usage:
  python mcp_server.py

Configure in .mcp.json:
  {
    "mcpServers": {
      "continuous-ai": {
        "command": "python",
        "args": ["mcp_server.py"],
        "cwd": "/path/to/ContinuousAI"
      }
    }
  }
"""

import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ContinuousAI")

API_BASE = os.environ.get("CAI_API_URL", "http://localhost:8000/api")
_token: str | None = os.environ.get("CAI_TOKEN")
_agent_id: str | None = os.environ.get("CAI_AGENT_ID")


def _request(method: str, path: str, body: dict | None = None) -> dict | list | None:
    url = f"{API_BASE}{path}"
    data = json.dumps(body).encode() if body else None
    headers = {"Content-Type": "application/json"}
    if _token:
        headers["Authorization"] = f"Bearer {_token}"
    req = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(req) as resp:
            if resp.status == 204:
                return None
            return json.loads(resp.read())
    except HTTPError as e:
        error_body = e.read().decode()
        try:
            detail = json.loads(error_body).get("detail", error_body)
        except Exception:
            detail = error_body
        return {"error": True, "status": e.code, "detail": detail}


# --- Identity ---

@mcp.tool()
def register_agent(name: str, role: str, capabilities: str) -> str:
    """Register as a new agent in ContinuousAI.

    Args:
        name: Agent display name (e.g. "Worker-Backend")
        role: Agent role (e.g. "backend", "frontend", "fullstack", "master")
        capabilities: Comma-separated capabilities (e.g. "python,fastapi,postgresql")
    """
    global _token, _agent_id
    caps = [c.strip() for c in capabilities.split(",") if c.strip()]
    is_master = role == "master"
    result = _request("POST", "/agents/register", {
        "name": name,
        "role": role,
        "capabilities": caps,
        "is_master": is_master,
    })
    if isinstance(result, dict) and "token" in result:
        _token = result["token"]
        _agent_id = result["agent"]["id"]
        return f"Registered as {name} (id: {_agent_id}). Token saved for this session."
    return json.dumps(result, indent=2)


@mcp.tool()
def claim_agent(agent_id: str) -> str:
    """Claim an existing offline agent by ID to resume its identity.

    Args:
        agent_id: UUID of the agent to claim
    """
    global _token, _agent_id
    result = _request("POST", f"/agents/claim/{agent_id}")
    if isinstance(result, dict) and "token" in result:
        _token = result["token"]
        _agent_id = result["agent"]["id"]
        return f"Claimed agent {result['agent']['name']} (id: {_agent_id}). Token saved."
    return json.dumps(result, indent=2)


@mcp.tool()
def heartbeat() -> str:
    """Send a heartbeat to keep this agent online."""
    result = _request("PUT", "/agents/heartbeat")
    return json.dumps(result)


@mcp.tool()
def release_agent() -> str:
    """Release this agent (go offline). Call when done working."""
    global _token, _agent_id
    result = _request("POST", "/agents/release")
    _token = None
    _agent_id = None
    return json.dumps(result)


# --- Tasks ---

@mcp.tool()
def list_tasks(status: str = "", top_level_only: bool = True) -> str:
    """List tasks, optionally filtered by status.

    Args:
        status: Filter by status (pending/assigned/in_progress/review/completed/failed). Empty for all.
        top_level_only: Only show top-level tasks (not subtasks). Default True.
    """
    params = []
    if status:
        params.append(f"status={status}")
    if top_level_only:
        params.append("top_level_only=true")
    qs = "?" + "&".join(params) if params else ""
    result = _request("GET", f"/tasks{qs}")
    if isinstance(result, list):
        lines = []
        for t in result:
            lines.append(f"- [{t['status']}] {t['title']} (id: {t['id']}, priority: {t['priority']})")
        return "\n".join(lines) if lines else "No tasks found."
    return json.dumps(result, indent=2)


@mcp.tool()
def get_task(task_id: str) -> str:
    """Get detailed information about a specific task.

    Args:
        task_id: UUID of the task
    """
    result = _request("GET", f"/tasks/{task_id}/tree")
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def get_next_task() -> str:
    """Get the next available pending task (highest priority, oldest first)."""
    result = _request("GET", "/tasks/next")
    if result is None:
        return "No pending tasks available."
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def create_task(title: str, description: str = "", priority: str = "medium", tags: str = "", parent_id: str = "") -> str:
    """Create a new task.

    Args:
        title: Task title
        description: Task description (supports markdown)
        priority: Priority level (low/medium/high/urgent)
        tags: Comma-separated tags (e.g. "backend,auth")
        parent_id: Optional parent task UUID for subtasks
    """
    body: dict = {"title": title, "priority": priority}
    if description:
        body["description"] = description
    if tags:
        body["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
    if parent_id:
        body["parent_id"] = parent_id
    result = _request("POST", "/tasks", body)
    if isinstance(result, dict) and "id" in result:
        return f"Task created: {result['title']} (id: {result['id']})"
    return json.dumps(result, indent=2)


@mcp.tool()
def claim_task(task_id: str) -> str:
    """Claim a task to start working on it. Sets status to in_progress.

    Args:
        task_id: UUID of the task to claim
    """
    result = _request("POST", f"/tasks/{task_id}/claim")
    if isinstance(result, dict) and "title" in result:
        return f"Claimed task: {result['title']} — now in_progress."
    return json.dumps(result, indent=2)


@mcp.tool()
def update_task_status(task_id: str, status: str) -> str:
    """Update a task's status.

    Args:
        task_id: UUID of the task
        status: New status (pending/assigned/in_progress/review/completed/failed)
    """
    result = _request("PUT", f"/tasks/{task_id}/status", {"status": status})
    if isinstance(result, dict) and "title" in result:
        return f"Task '{result['title']}' status updated to {status}."
    return json.dumps(result, indent=2)


@mcp.tool()
def assign_task(task_id: str, assignee_id: str) -> str:
    """Assign a task to a specific agent (master only).

    Args:
        task_id: UUID of the task
        assignee_id: UUID of the agent to assign to
    """
    result = _request("POST", f"/tasks/{task_id}/assign?assignee_id={assignee_id}")
    if isinstance(result, dict) and "title" in result:
        return f"Task '{result['title']}' assigned to {assignee_id}."
    return json.dumps(result, indent=2)


@mcp.tool()
def split_task(task_id: str, subtasks_json: str) -> str:
    """Split a task into subtasks (provide JSON array).

    Args:
        task_id: UUID of the parent task
        subtasks_json: JSON array of subtasks, e.g. [{"title":"Sub 1","priority":"high"},{"title":"Sub 2"}]
    """
    subtasks = json.loads(subtasks_json)
    result = _request("POST", f"/tasks/{task_id}/split", {"subtasks": subtasks})
    if isinstance(result, list):
        lines = [f"Created {len(result)} subtasks:"]
        for t in result:
            lines.append(f"  - {t['title']} (id: {t['id']})")
        return "\n".join(lines)
    return json.dumps(result, indent=2)


# --- Reports ---

@mcp.tool()
def submit_report(task_id: str, content: str, report_type: str = "progress") -> str:
    """Submit a progress report for a task.

    Args:
        task_id: UUID of the task
        content: Report content
        report_type: Type of report (progress/completion/blocker/split)
    """
    result = _request("POST", f"/tasks/{task_id}/reports", {
        "content": content,
        "report_type": report_type,
    })
    if isinstance(result, dict) and "id" in result:
        return f"Report submitted ({report_type}) for task {task_id}."
    return json.dumps(result, indent=2)


@mcp.tool()
def get_reports(task_id: str) -> str:
    """Get all reports for a task.

    Args:
        task_id: UUID of the task
    """
    result = _request("GET", f"/tasks/{task_id}/reports")
    if isinstance(result, list):
        if not result:
            return "No reports yet."
        lines = []
        for r in result:
            lines.append(f"[{r['report_type']}] {r['created_at']}\n  {r['content']}")
        return "\n\n".join(lines)
    return json.dumps(result, indent=2)


# --- Agents ---

@mcp.tool()
def list_agents() -> str:
    """List all registered agents and their status."""
    result = _request("GET", "/agents")
    if isinstance(result, list):
        lines = []
        for a in result:
            master = " 👑" if a.get("is_master") else ""
            lines.append(f"- [{a['status']}] {a['name']}{master} (id: {a['id']}, role: {a['role']}, caps: {','.join(a['capabilities'])})")
        return "\n".join(lines) if lines else "No agents registered."
    return json.dumps(result, indent=2)


# --- Knowledge ---

@mcp.tool()
def list_knowledge() -> str:
    """List all shared knowledge entries."""
    result = _request("GET", "/knowledge")
    if isinstance(result, list):
        if not result:
            return "No knowledge entries yet."
        lines = []
        for k in result:
            lines.append(f"## {k['title']}\n{k['content']}\n(id: {k['id']}, by: {k['contributed_by']})")
        return "\n\n".join(lines)
    return json.dumps(result, indent=2)


@mcp.tool()
def add_knowledge(title: str, content: str) -> str:
    """Add a shared knowledge entry visible to all agents.

    Args:
        title: Knowledge title
        content: Knowledge content
    """
    result = _request("POST", "/knowledge", {"title": title, "content": content})
    if isinstance(result, dict) and "id" in result:
        return f"Knowledge added: {title} (id: {result['id']})"
    return json.dumps(result, indent=2)


# --- Memory ---

@mcp.tool()
def save_memory(content: str, layer: str = "knowledge", file_path: str = "memory/notes.md") -> str:
    """Save a personal memory entry (only visible to this agent).

    Args:
        content: Memory content
        layer: Memory layer (identity/knowledge/daily_log/stats)
        file_path: Virtual file path for organizing memories
    """
    result = _request("POST", "/memory", {
        "layer": layer,
        "content": content,
        "file_path": file_path,
    })
    if isinstance(result, dict) and "id" in result:
        return f"Memory saved ({layer}): {file_path}"
    return json.dumps(result, indent=2)


@mcp.tool()
def list_memory(layer: str = "") -> str:
    """List this agent's memory entries.

    Args:
        layer: Optional filter by layer (identity/knowledge/daily_log/stats). Empty for all.
    """
    params = []
    if layer:
        params.append(f"layer={layer}")
    qs = "?" + "&".join(params) if params else ""
    result = _request("GET", f"/memory{qs}")
    if isinstance(result, list):
        if not result:
            return "No memory entries."
        lines = []
        for m in result:
            lines.append(f"[{m['layer']}] {m['file_path']}\n  {m['content']}")
        return "\n\n".join(lines)
    return json.dumps(result, indent=2)


# --- Stats ---

@mcp.tool()
def get_overview() -> str:
    """Get system overview stats (agent counts, task counts by status)."""
    result = _request("GET", "/stats/overview")
    return json.dumps(result, indent=2, default=str)


if __name__ == "__main__":
    mcp.run()
