import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from auth.token import get_current_agent, get_optional_agent
from database import get_db
from models.agent import Agent, AgentStatus
from models.task import Task, TaskStatus
from schemas import (
    TaskCreate,
    TaskResponse,
    TaskSplit,
    TaskStatusUpdate,
    TaskUpdate,
)
from services.ws_manager import ws_manager

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def task_to_response(task: Task) -> dict:
    data = TaskResponse.model_validate(task).model_dump()
    return data


@router.post("", response_model=TaskResponse)
async def create_task(
    data: TaskCreate,
    agent: Agent | None = Depends(get_optional_agent),
    db: AsyncSession = Depends(get_db),
):
    task = Task(
        title=data.title,
        description=data.description,
        priority=data.priority,
        tags=data.tags,
        estimated_difficulty=data.estimated_difficulty,
        parent_id=data.parent_id,
        created_by=agent.id if agent else None,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    resp = TaskResponse.model_validate(task)
    await ws_manager.broadcast("task:created", resp.model_dump(mode="json"))
    return resp


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    assigned_to: Optional[uuid.UUID] = None,
    tag: Optional[str] = None,
    top_level_only: bool = Query(False),
    db: AsyncSession = Depends(get_db),
):
    query = select(Task).options(
        selectinload(Task.children).selectinload(Task.children)
    )
    if status:
        query = query.where(Task.status == status)
    if assigned_to:
        query = query.where(Task.assigned_to == assigned_to)
    if top_level_only:
        query = query.where(Task.parent_id.is_(None))
    if tag:
        query = query.where(Task.tags.contains([tag]))
    query = query.order_by(Task.created_at.desc())
    result = await db.execute(query)
    return [TaskResponse.model_validate(t) for t in result.scalars().all()]


@router.get("/next", response_model=Optional[TaskResponse])
async def get_next_task(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Task)
        .where(Task.status == TaskStatus.pending)
        .order_by(
            Task.priority.desc(),
            Task.created_at.asc(),
        )
        .limit(1)
    )
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    if task is None:
        return None
    return TaskResponse.model_validate(task)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(selectinload(Task.children))
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.model_validate(task)


@router.get("/{task_id}/tree", response_model=TaskResponse)
async def get_task_tree(task_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Task)
        .where(Task.id == task_id)
        .options(selectinload(Task.children).selectinload(Task.children))
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse.model_validate(task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    resp = TaskResponse.model_validate(task)
    await ws_manager.broadcast("task:updated", resp.model_dump(mode="json"))
    return resp


@router.post("/{task_id}/claim", response_model=TaskResponse)
async def claim_task(
    task_id: uuid.UUID,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status not in (TaskStatus.pending, TaskStatus.assigned):
        raise HTTPException(status_code=409, detail="Task cannot be claimed")
    task.assigned_to = agent.id
    task.status = TaskStatus.in_progress
    agent.status = AgentStatus.working
    await db.commit()
    await db.refresh(task)
    resp = TaskResponse.model_validate(task)
    await ws_manager.broadcast("task:assigned", {"task_id": str(task_id), "agent_id": str(agent.id)})
    return resp


@router.post("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: uuid.UUID,
    assignee_id: uuid.UUID = Query(...),
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    if not agent.is_master:
        raise HTTPException(status_code=403, detail="Only master can assign tasks")
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task.assigned_to = assignee_id
    task.status = TaskStatus.assigned
    await db.commit()
    await db.refresh(task)
    resp = TaskResponse.model_validate(task)
    await ws_manager.broadcast("task:assigned", {"task_id": str(task_id), "agent_id": str(assignee_id)})
    return resp


@router.put("/{task_id}/status", response_model=TaskResponse)
async def update_task_status(
    task_id: uuid.UUID,
    data: TaskStatusUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = data.status
    if data.status == TaskStatus.completed:
        task.completed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(task)
    resp = TaskResponse.model_validate(task)
    await ws_manager.broadcast("task:updated", resp.model_dump(mode="json"))
    return resp


@router.post("/{task_id}/split", response_model=list[TaskResponse])
async def split_task(
    task_id: uuid.UUID,
    data: TaskSplit,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    parent = result.scalar_one_or_none()
    if parent is None:
        raise HTTPException(status_code=404, detail="Task not found")

    children = []
    for sub in data.subtasks:
        child = Task(
            title=sub.title,
            description=sub.description,
            priority=sub.priority,
            tags=sub.tags,
            estimated_difficulty=sub.estimated_difficulty,
            parent_id=task_id,
            created_by=agent.id,
        )
        db.add(child)
        children.append(child)

    await db.commit()
    results = []
    for child in children:
        await db.refresh(child)
        results.append(TaskResponse.model_validate(child))

    await ws_manager.broadcast("task:split", {
        "parent_id": str(task_id),
        "children": [r.model_dump(mode="json") for r in results],
    })
    return results
