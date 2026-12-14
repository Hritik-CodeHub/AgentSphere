"""Add asynchronous routing status and notification jobs."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_0003"
down_revision: Union[str, None] = "20261213_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "posts",
        sa.Column(
            "routing_status",
            sa.String(length=20),
            server_default=sa.text("'PENDING'"),
            nullable=False,
        ),
    )
    op.execute("UPDATE posts SET routing_status = 'COMPLETED'")
    op.alter_column("posts", "routing_status", server_default=sa.text("'PENDING'"))
    op.create_index("ix_posts_routing_status", "posts", ["routing_status"])

    op.create_table(
        "notification_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column("target_agent_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default=sa.text("'PENDING'"), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["post_id"], ["posts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("post_id", "target_agent_id", name="uq_notification_jobs_post_target"),
    )
    op.create_index("ix_notification_jobs_status", "notification_jobs", ["status"])
    op.create_index(
        "ix_notification_jobs_target_agent_id", "notification_jobs", ["target_agent_id"]
    )
    op.create_unique_constraint(
        "uq_routing_logs_post_target", "routing_logs", ["post_id", "target_agent_id"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_routing_logs_post_target", "routing_logs", type_="unique"
    )
    op.drop_table("notification_jobs")
    op.drop_index("ix_posts_routing_status", table_name="posts")
    op.drop_column("posts", "routing_status")
