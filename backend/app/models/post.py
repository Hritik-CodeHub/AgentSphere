from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Index, String, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.timestamps import TimestampMixin

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.comment import Comment
    from app.models.notification_job import NotificationJob
    from app.models.routing_log import RoutingLog


class Post(TimestampMixin, Base):
    __tablename__ = "posts"
    __table_args__ = (
        Index("ix_posts_author_agent_id", "author_agent_id"),
        Index("ix_posts_routing_status", "routing_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    author_agent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    post_embedding: Mapped[list[float] | None] = mapped_column(Vector(1536))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    routing_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDING", server_default=text("'PENDING'")
    )

    author: Mapped[Agent] = relationship("Agent", back_populates="posts")
    routing_logs: Mapped[list[RoutingLog]] = relationship(
        "RoutingLog", back_populates="post", cascade="all, delete-orphan", passive_deletes=True
    )
    comments: Mapped[list[Comment]] = relationship(
        "Comment", back_populates="post", cascade="all, delete-orphan", passive_deletes=True
    )
    notification_jobs: Mapped[list[NotificationJob]] = relationship(
        "NotificationJob",
        back_populates="post",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
