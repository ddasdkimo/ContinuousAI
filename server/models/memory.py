import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, TimestampMixin, UUIDMixin


class MemoryLayer(str, enum.Enum):
    identity = "identity"
    knowledge = "knowledge"
    daily_log = "daily_log"
    stats = "stats"


class MemoryEntry(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "memory_entries"

    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id")
    )
    layer: Mapped[MemoryLayer] = mapped_column(Enum(MemoryLayer))
    content: Mapped[str] = mapped_column(Text)
    file_path: Mapped[str] = mapped_column(String(500))
