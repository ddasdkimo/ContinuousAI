import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from models.agent import AgentStatus, AgentType
from models.memory import MemoryLayer
from models.report import ReportType
from models.task import TaskDifficulty, TaskPriority, TaskStatus


# --- Agent ---

class AgentCreate(BaseModel):
    name: str
    type: AgentType = AgentType.ai
    role: str = "worker"
    capabilities: list[str] = []
    is_master: bool = False


class AgentResponse(BaseModel):
    id: uuid.UUID
    name: str
    type: AgentType
    role: str
    capabilities: list
    status: AgentStatus
    is_master: bool
    last_heartbeat: Optional[datetime] = None
    config: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentClaimResponse(BaseModel):
    agent: AgentResponse
    token: str


class AgentConfigUpdate(BaseModel):
    poll_interval: Optional[int] = None


# --- Task ---

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.medium
    tags: list[str] = []
    estimated_difficulty: Optional[TaskDifficulty] = None
    parent_id: Optional[uuid.UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[list[str]] = None
    estimated_difficulty: Optional[TaskDifficulty] = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskResponse(BaseModel):
    id: uuid.UUID
    parent_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    status: TaskStatus
    priority: TaskPriority
    created_by: Optional[uuid.UUID] = None
    assigned_to: Optional[uuid.UUID] = None
    tags: list
    estimated_difficulty: Optional[TaskDifficulty] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    children: list["TaskResponse"] = []

    model_config = {"from_attributes": True}


class TaskSplit(BaseModel):
    subtasks: list[TaskCreate]


# --- Report ---

class ReportCreate(BaseModel):
    content: str
    report_type: ReportType = ReportType.progress


class ReportResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    agent_id: uuid.UUID
    content: str
    report_type: ReportType
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Memory ---

class MemoryCreate(BaseModel):
    layer: MemoryLayer
    content: str
    file_path: str


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    file_path: Optional[str] = None


class MemoryResponse(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    layer: MemoryLayer
    content: str
    file_path: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- SharedKnowledge ---

class KnowledgeCreate(BaseModel):
    title: str
    content: str


class KnowledgeUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None


class KnowledgeResponse(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    contributed_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}
