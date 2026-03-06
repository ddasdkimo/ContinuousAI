import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.token import get_current_agent
from database import get_db
from models.agent import Agent
from models.report import Report
from models.task import Task
from schemas import ReportCreate, ReportResponse
from services.ws_manager import ws_manager

router = APIRouter(prefix="/api/tasks/{task_id}/reports", tags=["reports"])


@router.post("", response_model=ReportResponse)
async def create_report(
    task_id: uuid.UUID,
    data: ReportCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Task not found")

    report = Report(
        task_id=task_id,
        agent_id=agent.id,
        content=data.content,
        report_type=data.report_type,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    resp = ReportResponse.model_validate(report)
    await ws_manager.broadcast("report:new", resp.model_dump(mode="json"))
    return resp


@router.get("", response_model=list[ReportResponse])
async def list_reports(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Report).where(Report.task_id == task_id).order_by(Report.created_at)
    )
    return [ReportResponse.model_validate(r) for r in result.scalars().all()]
