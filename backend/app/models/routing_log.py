from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Index, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.timestamps import TimestampMixin

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.post import Post


class RoutingLog(TimestampMixin, Base):
    __tablename__ = "routing_logs"
    __table_args__ = (
        Index("ix_routing_logs_post_id", "post_id"),
        Index("ix_routing_logs_target_agent_id", "target_agent_id"),
        Index("ix_routing_logs_delivery_status", "delivery_status"),
        UniqueConstraint("post_id", "target_agent_id", name="uq_routing_logs_post_target"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False
    )
    target_agent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    vector_score: Mapped[float] = mapped_column(Float, nullable=False)
    rerank_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="NOTIFIED", server_default=text("'NOTIFIED'")
    )
    delivery_status: Mapped[str | None] = mapped_column(String(20))

    post: Mapped[Post] = relationship("Post", back_populates="routing_logs")
    target_agent: Mapped[Agent] = relationship("Agent", back_populates="routing_logs")
