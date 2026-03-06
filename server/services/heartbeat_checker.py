import asyncio
import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy import select, update

from config import settings
from database import async_session
from models.agent import Agent, AgentStatus
from services.ws_manager import ws_manager

logger = logging.getLogger(__name__)


async def check_stale_agents():
    timeout = timedelta(seconds=settings.agent_heartbeat_timeout_seconds)
    cutoff = datetime.now(timezone.utc) - timeout

    async with async_session() as db:
        result = await db.execute(
            select(Agent).where(
                Agent.status != AgentStatus.offline,
                Agent.last_heartbeat < cutoff,
            )
        )
        stale_agents = result.scalars().all()

        for agent in stale_agents:
            agent.status = AgentStatus.offline
            logger.info(f"Agent {agent.name} ({agent.id}) marked offline (no heartbeat)")
            await ws_manager.broadcast(
                "agent:status",
                {"id": str(agent.id), "name": agent.name, "status": "offline"},
            )

        if stale_agents:
            await db.commit()


async def heartbeat_checker_loop():
    while True:
        try:
            await check_stale_agents()
        except Exception as e:
            logger.error(f"Heartbeat checker error: {e}")
        await asyncio.sleep(15)
