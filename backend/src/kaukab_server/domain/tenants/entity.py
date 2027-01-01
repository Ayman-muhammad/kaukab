"""Tenant domain entity and lifecycle rules.

This module contains domain logic only. It must not depend on
persistence, API frameworks, or external infrastructure.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4


class TenantStatus(StrEnum):
    """Supported tenant lifecycle states."""

    ACTIVE = "active"
    SUSPENDED = "suspended"


@dataclass(frozen=True, slots=True)
class Tenant:
    """Represent a tenant and its core lifecycle state.

    Tenant identity is immutable. State changes produce new entity
    instances, preserving the original instance for callers that need
    to reason about previous state.
    """

    id: UUID
    name: str
    status: TenantStatus
    created_at: datetime

    MAX_NAME_LENGTH = 100

    def __post_init__(self) -> None:
        """Enforce tenant invariants at the domain boundary."""
        if not isinstance(self.id, UUID):
            raise ValueError("Tenant id must be a UUID")

        if not isinstance(self.name, str):
            raise ValueError("Tenant name must be a string")

        normalized_name = self.name.strip()

        if not normalized_name:
            raise ValueError("Tenant name must not be empty")

        if len(normalized_name) > self.MAX_NAME_LENGTH:
            raise ValueError(f"Tenant name must not exceed {self.MAX_NAME_LENGTH} characters")

        if not isinstance(self.status, TenantStatus):
            raise ValueError("Tenant status is invalid")

        if not isinstance(self.created_at, datetime):
            raise ValueError("Tenant creation timestamp must be a datetime")

        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("Tenant creation timestamp must be timezone-aware")

        object.__setattr__(self, "name", normalized_name)
        object.__setattr__(
            self,
            "created_at",
            self.created_at.astimezone(UTC),
        )

    @classmethod
    def create(
        cls,
        name: str,
        *,
        tenant_id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> Tenant:
        """Create a tenant with a server-generated identity by default.

        Optional identity and timestamp arguments support deterministic
        tests and controlled internal creation workflows. They must not
        be accepted directly from untrusted API request bodies.
        """
        return cls(
            id=tenant_id if tenant_id is not None else uuid4(),
            name=name,
            status=TenantStatus.ACTIVE,
            created_at=(created_at if created_at is not None else datetime.now(UTC)),
        )

    def rename(self, name: str) -> Tenant:
        """Return a new tenant with a validated name."""
        return replace(self, name=name)

    def suspend(self) -> Tenant:
        """Return a suspended tenant without mutating the original."""
        return replace(self, status=TenantStatus.SUSPENDED)

    def activate(self) -> Tenant:
        """Return an active tenant without mutating the original."""
        return replace(self, status=TenantStatus.ACTIVE)
