"""Add per-agent routing blocklists and company domain."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261213_0002"
down_revision: Union[str, None] = "20261213_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("agents", sa.Column("company_domain", sa.String(length=253), nullable=True))
    op.add_column(
        "agents",
        sa.Column(
            "blocked_industries",
            postgresql.ARRAY(sa.String(length=100)),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    op.add_column(
        "agents",
        sa.Column(
            "blocked_domains",
            postgresql.ARRAY(sa.String(length=253)),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("agents", "blocked_domains")
    op.drop_column("agents", "blocked_industries")
    op.drop_column("agents", "company_domain")
