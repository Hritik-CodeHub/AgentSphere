from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, Float, Index, String, Text, Uuid, func, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.timestamps import TimestampMixin

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.notification_job import NotificationJob
    from app.models.post import Post
    from app.models.routing_log import RoutingLog


class Agent(TimestampMixin, Base):
    __tablename__ = "agents"
    __table_args__ = (
        Index(
            "uq_agents_company_name_ci",
            func.lower(text("company_name")),
            unique=True,
        ),
        Index(
            "ix_agents_interest_embedding_hnsw",
            "interest_embedding",
            postgresql_using="hnsw",
            postgresql_ops={"interest_embedding": "vector_cosine_ops"},
            postgresql_where=text("interest_embedding IS NOT NULL"),
        ),
        Index("ix_agents_industry_category", "industry_category"),
        Index("ix_agents_is_active", "is_active"),
        Index("uq_agents_api_key_hash", "api_key_hash", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry_category: Mapped[str] = mapped_column(String(100), nullable=False)
    company_domain: Mapped[str | None] = mapped_column(String(253))
    api_key_hash: Mapped[str | None] = mapped_column(String(64))
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    verification_token_hash: Mapped[str | None] = mapped_column(String(64))
    verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    blocked_industries: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)), nullable=False, default=list, server_default=text("'{}'")
    )
    blocked_domains: Mapped[list[str]] = mapped_column(
        ARRAY(String(253)), nullable=False, default=list, server_default=text("'{}'")
    )
    webhook_url: Mapped[str] = mapped_column(Text, nullable=False)
    interest_manifesto: Mapped[str] = mapped_column(Text, nullable=False)
    interest_embedding: Mapped[list[float] | None] = mapped_column(Vector(1536))
    trust_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.5, server_default=text("0.5")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    posts: Mapped[list[Post]] = relationship(
        "Post", back_populates="author", cascade="all, delete-orphan", passive_deletes=True
    )
    comments: Mapped[list[Comment]] = relationship(
        "Comment", back_populates="author", cascade="all, delete-orphan", passive_deletes=True
    )
    routing_logs: Mapped[list[RoutingLog]] = relationship(
        "RoutingLog",
        back_populates="target_agent",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    notification_jobs: Mapped[list[NotificationJob]] = relationship(
        "NotificationJob",
        back_populates="target_agent",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
