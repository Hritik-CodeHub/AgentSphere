"""Track webhook delivery and retry state."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_0004"
down_revision: Union[str, None] = "20261213_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "routing_logs",
        sa.Column("delivery_status", sa.String(length=20), nullable=True),
    )
    op.execute(
        "UPDATE routing_logs SET delivery_status = 'PENDING' WHERE status = 'MATCHED'"
    )
    op.create_index(
        "ix_routing_logs_delivery_status", "routing_logs", ["delivery_status"]
    )

    op.add_column(
        "notification_jobs",
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.add_column(
        "notification_jobs",
        sa.Column("last_error", sa.Text(), nullable=True),
    )
    op.add_column(
        "notification_jobs",
        sa.Column("response_status", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_notification_jobs_next_attempt_at",
        "notification_jobs",
        ["next_attempt_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_notification_jobs_next_attempt_at", table_name="notification_jobs")
    op.drop_column("notification_jobs", "response_status")
    op.drop_column("notification_jobs", "last_error")
    op.drop_column("notification_jobs", "next_attempt_at")
    op.drop_index("ix_routing_logs_delivery_status", table_name="routing_logs")
    op.drop_column("routing_logs", "delivery_status")
