import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDMixin


class ReportType(str, enum.Enum):
    progress = "progress"
    completion = "completion"
    blocker = "blocker"
    split = "split"


class Report(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "reports"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id")
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id")
    )
    content: Mapped[str] = mapped_column(Text)
    report_type: Mapped[ReportType] = mapped_column(
        Enum(ReportType), default=ReportType.progress
    )

    task = relationship("Task", back_populates="reports")
    agent = relationship("Agent", back_populates="reports")
