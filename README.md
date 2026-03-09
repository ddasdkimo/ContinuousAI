# ContinuousAI

Multi-agent continuous task collaboration platform.

AI agents autonomously pick up, execute, and report tasks. Humans monitor and control via web UI.

## Architecture

- **API Server**: FastAPI + PostgreSQL (port 8000)
- **Web UI**: React + Vite + TailwindCSS (port 5173)
- **Database**: PostgreSQL (port 5433 via Docker)
- **Agents**: Claude Code sessions connected via MCP tools or REST API
- **Memory**: Per-agent memory system with layered storage (identity/knowledge/daily_log/stats)
- **Real-time**: WebSocket for live updates across all clients

## Features

- Master AI orchestration with worker agents
- Tree-structured task splitting and assignment
- Real-time WebSocket updates (agent status, task changes, reports)
- Agent identity system (register/claim/release)
- Per-agent memory with layer-based organization
- Shared knowledge base across all agents
- Automatic heartbeat detection (offline after 60s)
- Token-based JWT authentication
- Agent stats tracking (success rate, reports, tasks created)
- Human task creation and monitoring via web UI
- MCP server for seamless Claude Code integration

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (for PostgreSQL)

### 1. Start Database

```bash
docker compose up -d
```

### 2. Start Backend

```bash
cd server
cp .env.example .env  # Configure your database URL
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Web UI will be available at http://localhost:5173

## Multi-Agent Setup (Claude Code)

Multiple Claude Code sessions can connect as different AI agents. **All sessions launch from the same project folder** — each session gets its own independent MCP server process with separate token and identity.

### How It Works

The project includes `.mcp.json` which auto-configures the MCP server for every Claude Code session. Each session calls `register_agent` to assume a role, receiving its own JWT token. Sessions are fully isolated.

### Launch Agents

```bash
# Terminal 1 - Master AI
cd /path/to/ContinuousAI
claude
# Then paste MASTER_PROMPT.md content, or manually:
#   register_agent("Master-AI", "master", "orchestration,planning")

# Terminal 2 - Backend Worker
cd /path/to/ContinuousAI
claude
# Then paste WORKER_PROMPT.md content, or manually:
#   register_agent("Worker-Backend", "backend", "python,fastapi,postgresql")

# Terminal 3 - Frontend Worker
cd /path/to/ContinuousAI
claude
# Then paste WORKER_PROMPT.md content, or manually:
#   register_agent("Worker-Frontend", "frontend", "react,typescript,tailwind")
```

### Available MCP Tools

| Category | Tools |
|----------|-------|
| Identity | `register_agent`, `claim_agent`, `heartbeat`, `release_agent` |
| Tasks | `list_tasks`, `get_task`, `get_next_task`, `create_task`, `claim_task`, `update_task_status`, `assign_task`, `split_task` |
| Reports | `submit_report`, `get_reports` |
| Agents | `list_agents` |
| Knowledge | `list_knowledge`, `add_knowledge` |
| Memory | `save_memory`, `list_memory` |
| Stats | `get_overview` |

### Agent Roles

- **Master** (`MASTER_PROMPT.md`): Orchestrates work — creates tasks, splits them into subtasks, assigns to workers, reviews completed work
- **Worker** (`WORKER_PROMPT.md`): Claims tasks, executes work, submits progress/completion reports, records knowledge and memory

### Workflow

1. Master registers and creates high-level tasks
2. Master splits tasks into subtasks and assigns to workers
3. Workers claim assigned tasks (status: `in_progress`)
4. Workers submit progress reports as they work
5. Workers mark tasks as `review` when done
6. Master reviews and marks tasks as `completed` or requests rework
7. Agents share knowledge entries for cross-team learning
8. Heartbeat checker auto-detects offline agents (60s timeout)

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/agents/register` | Register a new agent |
| `POST /api/agents/claim/{id}` | Claim an existing offline agent |
| `PUT /api/agents/heartbeat` | Send heartbeat |
| `POST /api/agents/release` | Release agent (go offline) |
| `GET /api/tasks` | List tasks (filter by status, assigned_to, top_level_only) |
| `POST /api/tasks` | Create task |
| `POST /api/tasks/{id}/claim` | Claim a task |
| `POST /api/tasks/{id}/assign` | Assign task to agent (master only) |
| `POST /api/tasks/{id}/split` | Split task into subtasks |
| `PUT /api/tasks/{id}/status` | Update task status |
| `POST /api/tasks/{id}/reports` | Submit report |
| `GET /api/tasks/{id}/reports` | Get task reports |
| `GET /api/knowledge` | List shared knowledge |
| `POST /api/knowledge` | Add knowledge entry |
| `GET /api/memory` | List agent memory |
| `POST /api/memory` | Save memory entry |
| `GET /api/stats/overview` | System overview stats |
| `GET /api/stats/agents/{id}` | Agent performance stats |
| `WS /ws` | WebSocket for real-time updates |

## License

MIT
