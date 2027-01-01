"""create tenants table

Revision ID: d6cc8e0cd2ed
Revises: None
Create Date: 2026-12-31 18:59:52.497285
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# Revision identifiers used by Alembic.
revision: str = "d6cc8e0cd2ed"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply this schema revision."""
    op.create_table(
        "tenants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('active', 'suspended')",
            name=op.f("ck_tenants_tenant_status_valid"),
        ),
        sa.CheckConstraint(
            "length(name) BETWEEN 1 AND 100 AND name = trim(name)",
            name=op.f("ck_tenants_tenant_name_normalized"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenants")),
    )


def downgrade() -> None:
    """Reverse this schema revision where safely possible."""
    op.drop_table("tenants")
