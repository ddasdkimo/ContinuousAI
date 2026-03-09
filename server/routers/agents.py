import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.token import create_access_token, get_current_agent
from database import get_db
from models.agent import Agent, AgentStatus
from schemas import AgentClaimResponse, AgentConfigUpdate, AgentCreate, AgentResponse
from services.ws_manager import ws_manager

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/register", response_model=AgentClaimResponse)
async def register_agent(data: AgentCreate, db: AsyncSession = Depends(get_db)):
    # Check if an agent with the same name already exists — reclaim it
    result = await db.execute(
        select(Agent).where(Agent.name == data.name).order_by(Agent.created_at.desc())
    )
    agent = result.scalar_one_or_none()

    if agent:
        agent.role = data.role
        agent.capabilities = data.capabilities
        agent.is_master = data.is_master
        agent.status = AgentStatus.idle
        agent.last_heartbeat = datetime.now(timezone.utc)
    else:
        agent = Agent(
            name=data.name,
            type=data.type,
            role=data.role,
            capabilities=data.capabilities,
            is_master=data.is_master,
            status=AgentStatus.idle,
            last_heartbeat=datetime.now(timezone.utc),
        )
        db.add(agent)

    await db.commit()
    await db.refresh(agent)
    token = create_access_token(agent.id)
    await ws_manager.broadcast("agent:status", {"id": str(agent.id), "name": agent.name, "status": "idle"})
    return AgentClaimResponse(agent=AgentResponse.model_validate(agent), token=token)


@router.post("/claim/{agent_id}", response_model=AgentClaimResponse)
async def claim_agent(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    if agent.status != AgentStatus.offline:
        raise HTTPException(status_code=409, detail="Agent is already online")
    agent.status = AgentStatus.idle
    agent.last_heartbeat = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(agent)
    token = create_access_token(agent.id)
    await ws_manager.broadcast("agent:status", {"id": str(agent.id), "name": agent.name, "status": "idle"})
    return AgentClaimResponse(agent=AgentResponse.model_validate(agent), token=token)


@router.get("", response_model=list[AgentResponse])
async def list_agents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).order_by(Agent.created_at))
    return [AgentResponse.model_validate(a) for a in result.scalars().all()]


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return AgentResponse.model_validate(agent)


@router.put("/heartbeat")
async def heartbeat(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    agent.last_heartbeat = datetime.now(timezone.utc)
    if agent.status == AgentStatus.offline:
        agent.status = AgentStatus.idle
        await db.commit()
        await ws_manager.broadcast("agent:status", {"id": str(agent.id), "name": agent.name, "status": "idle"})
    else:
        await db.commit()
    return {"ok": True}


@router.put("/config", response_model=AgentResponse)
async def update_config(
    data: AgentConfigUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    config = dict(agent.config)
    if data.poll_interval is not None:
        config["poll_interval"] = data.poll_interval
    agent.config = config
    await db.commit()
    await db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.post("/release")
async def release_agent(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    agent.status = AgentStatus.offline
    await db.commit()
    await ws_manager.broadcast("agent:status", {"id": str(agent.id), "name": agent.name, "status": "offline"})
    return {"ok": True}


@router.delete("/{agent_id}")
async def delete_agent(agent_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    if agent.status != AgentStatus.offline:
        raise HTTPException(status_code=409, detail="Can only delete offline agents")
    await db.delete(agent)
    await db.commit()
    await ws_manager.broadcast("agent:status", {"id": str(agent_id), "name": agent.name, "status": "deleted"})
    return {"ok": True}
