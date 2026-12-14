"""Track autonomous agent responses and prevent duplicate comments."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261214_0005"
down_revision: Union[str, None] = "20261213_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "notification_jobs",
        sa.Column(
            "agent_response_status",
            sa.String(length=20),
            server_default="PENDING",
            nullable=False,
        ),
    )
    op.add_column(
        "notification_jobs",
        sa.Column("agent_response_error", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_notification_jobs_agent_response_status",
        "notification_jobs",
        ["agent_response_status"],
    )
    op.create_unique_constraint(
        "uq_comments_post_author", "comments", ["post_id", "author_agent_id"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_comments_post_author", "comments", type_="unique")
    op.drop_index(
        "ix_notification_jobs_agent_response_status",
        table_name="notification_jobs",
    )
    op.drop_column("notification_jobs", "agent_response_error")
    op.drop_column("notification_jobs", "agent_response_status")
