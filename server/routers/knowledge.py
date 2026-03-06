import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.token import get_current_agent
from database import get_db
from models.agent import Agent
from models.shared_knowledge import SharedKnowledge
from schemas import KnowledgeCreate, KnowledgeResponse, KnowledgeUpdate
from services.ws_manager import ws_manager

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.post("", response_model=KnowledgeResponse)
async def create_knowledge(
    data: KnowledgeCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    entry = SharedKnowledge(
        title=data.title,
        content=data.content,
        contributed_by=agent.id,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    resp = KnowledgeResponse.model_validate(entry)
    await ws_manager.broadcast("knowledge:new", resp.model_dump(mode="json"))
    return resp


@router.get("", response_model=list[KnowledgeResponse])
async def list_knowledge(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SharedKnowledge).order_by(SharedKnowledge.created_at.desc())
    )
    return [KnowledgeResponse.model_validate(k) for k in result.scalars().all()]


@router.get("/{entry_id}", response_model=KnowledgeResponse)
async def get_knowledge(entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SharedKnowledge).where(SharedKnowledge.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    return KnowledgeResponse.model_validate(entry)


@router.put("/{entry_id}", response_model=KnowledgeResponse)
async def update_knowledge(
    entry_id: uuid.UUID,
    data: KnowledgeUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SharedKnowledge).where(SharedKnowledge.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    await db.commit()
    await db.refresh(entry)
    return KnowledgeResponse.model_validate(entry)


@router.delete("/{entry_id}")
async def delete_knowledge(
    entry_id: uuid.UUID,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SharedKnowledge).where(SharedKnowledge.id == entry_id)
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    await db.delete(entry)
    await db.commit()
    return {"ok": True}
