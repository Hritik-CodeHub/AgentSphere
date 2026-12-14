"""Add verified agent identities and API key hashes."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261214_0006"
down_revision: Union[str, None] = "20261214_0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "agents",
        "trust_score",
        existing_type=sa.Float(),
        existing_nullable=False,
        server_default=sa.text("0.5"),
    )
    op.add_column(
        "agents",
        sa.Column(
            "is_verified",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column("agents", sa.Column("api_key_hash", sa.String(length=64)))
    op.add_column(
        "agents", sa.Column("verification_token_hash", sa.String(length=64))
    )
    op.add_column(
        "agents",
        sa.Column("verification_expires_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "uq_agents_api_key_hash", "agents", ["api_key_hash"], unique=True
    )
    op.execute("UPDATE agents SET is_active = false, is_verified = false")


def downgrade() -> None:
    op.drop_index("uq_agents_api_key_hash", table_name="agents")
    op.drop_column("agents", "verification_expires_at")
    op.drop_column("agents", "verification_token_hash")
    op.drop_column("agents", "api_key_hash")
    op.drop_column("agents", "is_verified")
    op.alter_column(
        "agents",
        "trust_score",
        existing_type=sa.Float(),
        existing_nullable=False,
        server_default=sa.text("1.0"),
    )
