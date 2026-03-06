import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.agent import Agent
from models.report import Report
from models.task import Task, TaskStatus

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/agents/{agent_id}")
async def agent_stats(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Task counts by status
    task_counts = {}
    for s in TaskStatus:
        count_result = await db.execute(
            select(func.count(Task.id)).where(
                Task.assigned_to == agent_id, Task.status == s
            )
        )
        task_counts[s.value] = count_result.scalar() or 0

    total_assigned = sum(task_counts.values())
    completed = task_counts.get("completed", 0)
    failed = task_counts.get("failed", 0)

    # Report count
    report_count_result = await db.execute(
        select(func.count(Report.id)).where(Report.agent_id == agent_id)
    )
    report_count = report_count_result.scalar() or 0

    # Created tasks count
    created_count_result = await db.execute(
        select(func.count(Task.id)).where(Task.created_by == agent_id)
    )
    created_count = created_count_result.scalar() or 0

    return {
        "agent_id": str(agent_id),
        "agent_name": agent.name,
        "role": agent.role,
        "is_master": agent.is_master,
        "tasks_by_status": task_counts,
        "total_assigned": total_assigned,
        "completed": completed,
        "failed": failed,
        "success_rate": round(completed / total_assigned * 100, 1) if total_assigned > 0 else 0,
        "reports_submitted": report_count,
        "tasks_created": created_count,
    }


@router.get("/overview")
async def overview_stats(db: AsyncSession = Depends(get_db)):
    # Agent counts
    agent_result = await db.execute(select(func.count(Agent.id)))
    agent_count = agent_result.scalar() or 0

    online_result = await db.execute(
        select(func.count(Agent.id)).where(Agent.status != "offline")
    )
    online_count = online_result.scalar() or 0

    # Task counts by status
    task_counts = {}
    for s in TaskStatus:
        count_result = await db.execute(
            select(func.count(Task.id)).where(Task.status == s)
        )
        task_counts[s.value] = count_result.scalar() or 0

    total_tasks = sum(task_counts.values())

    return {
        "agents_total": agent_count,
        "agents_online": online_count,
        "tasks_total": total_tasks,
        "tasks_by_status": task_counts,
    }
