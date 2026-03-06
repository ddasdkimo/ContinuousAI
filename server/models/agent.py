import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDMixin


class AgentType(str, enum.Enum):
    ai = "ai"
    human = "human"


class AgentStatus(str, enum.Enum):
    idle = "idle"
    working = "working"
    offline = "offline"


class Agent(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "agents"

    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[AgentType] = mapped_column(Enum(AgentType), default=AgentType.ai)
    role: Mapped[str] = mapped_column(String(100), default="worker")
    capabilities: Mapped[dict] = mapped_column(JSONB, default=list)
    status: Mapped[AgentStatus] = mapped_column(
        Enum(AgentStatus), default=AgentStatus.offline
    )
    is_master: Mapped[bool] = mapped_column(Boolean, default=False)
    token_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    config: Mapped[dict] = mapped_column(
        JSONB, default=lambda: {"poll_interval": 10}
    )

    tasks = relationship("Task", back_populates="assignee", foreign_keys="Task.assigned_to")
    created_tasks = relationship("Task", back_populates="creator", foreign_keys="Task.created_by")
    reports = relationship("Report", back_populates="agent")
