"""SQLAlchemy persistence model for tenants.

This model represents the database structure only. Domain behavior
and lifecycle rules belong in the tenant domain entity.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, String, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from kaukab_server.infrastructure.database.base import Base


class TenantModel(Base):
    """Persist a tenant and its lifecycle state."""

    __tablename__ = "tenants"

    __table_args__ = (
        CheckConstraint(
            "length(name) BETWEEN 1 AND 100 AND name = trim(name)",
            name="tenant_name_normalized",
        ),
        CheckConstraint(
            "status IN ('active', 'suspended')",
            name="tenant_status_valid",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="active",
        server_default=text("'active'"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
