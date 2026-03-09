import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.token import get_current_agent, get_optional_agent
from database import get_db
from models.agent import Agent
from models.memory import MemoryEntry, MemoryLayer
from schemas import MemoryCreate, MemoryResponse, MemoryUpdate

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.post("", response_model=MemoryResponse)
async def create_memory(
    data: MemoryCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    entry = MemoryEntry(
        agent_id=agent.id,
        layer=data.layer,
        content=data.content,
        file_path=data.file_path,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return MemoryResponse.model_validate(entry)


@router.get("", response_model=list[MemoryResponse])
async def list_memory(
    agent_id: Optional[uuid.UUID] = None,
    layer: Optional[MemoryLayer] = None,
    agent: Agent | None = Depends(get_optional_agent),
    db: AsyncSession = Depends(get_db),
):
    query = select(MemoryEntry)
    target_id = agent_id if agent_id else (agent.id if agent else None)
    if target_id is None:
        raise HTTPException(status_code=400, detail="agent_id is required when not authenticated")
    query = query.where(MemoryEntry.agent_id == target_id)
    if layer:
        query = query.where(MemoryEntry.layer == layer)
    query = query.order_by(MemoryEntry.created_at.desc())
    result = await db.execute(query)
    return [MemoryResponse.model_validate(m) for m in result.scalars().all()]


@router.get("/{entry_id}", response_model=MemoryResponse)
async def get_memory(
    entry_id: uuid.UUID,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(MemoryEntry).where(MemoryEntry.id == entry_id))
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    return MemoryResponse.model_validate(entry)


@router.put("/{entry_id}", response_model=MemoryResponse)
async def update_memory(
    entry_id: uuid.UUID,
    data: MemoryUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(MemoryEntry).where(MemoryEntry.id == entry_id))
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    if entry.agent_id != agent.id:
        raise HTTPException(status_code=403, detail="Can only update own memory")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    await db.commit()
    await db.refresh(entry)
    return MemoryResponse.model_validate(entry)


@router.delete("/{entry_id}")
async def delete_memory(
    entry_id: uuid.UUID,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(MemoryEntry).where(MemoryEntry.id == entry_id))
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    if entry.agent_id != agent.id:
        raise HTTPException(status_code=403, detail="Can only delete own memory")
    await db.delete(entry)
    await db.commit()
    return {"ok": True}
