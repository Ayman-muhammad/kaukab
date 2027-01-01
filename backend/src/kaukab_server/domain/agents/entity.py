"""Agent domain entity and lifecycle rules.

An agent belongs to exactly one tenant. This module contains domain
logic only and must not depend on persistence, API frameworks, or
external infrastructure.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4


class AgentStatus(StrEnum):
    """Supported agent lifecycle states."""

    ACTIVE = "active"
    SUSPENDED = "suspended"


@dataclass(frozen=True, slots=True)
class Agent:
    """Represent an agent and its core lifecycle state.

    Agent identity and tenant ownership are immutable. State and
    descriptive updates produce new entity instances.
    """

    id: UUID
    tenant_id: UUID
    name: str
    description: str | None
    status: AgentStatus
    created_at: datetime

    MAX_NAME_LENGTH = 100
    MAX_DESCRIPTION_LENGTH = 1000

    def __post_init__(self) -> None:
        """Enforce agent invariants at the domain boundary."""
        if not isinstance(self.id, UUID):
            raise ValueError("Agent id must be a UUID")

        if not isinstance(self.tenant_id, UUID):
            raise ValueError("Agent tenant_id must be a UUID")

        if not isinstance(self.name, str):
            raise ValueError("Agent name must be a string")

        normalized_name = self.name.strip()

        if not normalized_name:
            raise ValueError("Agent name must not be empty")

        if len(normalized_name) > self.MAX_NAME_LENGTH:
            raise ValueError(f"Agent name must not exceed {self.MAX_NAME_LENGTH} characters")

        if self.description is not None:
            if not isinstance(self.description, str):
                raise ValueError("Agent description must be a string or None")

            if len(self.description) > self.MAX_DESCRIPTION_LENGTH:
                raise ValueError(
                    f"Agent description must not exceed {self.MAX_DESCRIPTION_LENGTH} characters"
                )

        if not isinstance(self.status, AgentStatus):
            raise ValueError("Agent status is invalid")

        if not isinstance(self.created_at, datetime):
            raise ValueError("Agent creation timestamp must be a datetime")

        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("Agent creation timestamp must be timezone-aware")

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
        tenant_id: UUID,
        description: str | None = None,
        agent_id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> Agent:
        """Create an agent with a server-generated identity by default.

        The tenant identifier must come from trusted application context.
        Optional identity and timestamp arguments support deterministic
        tests and controlled internal workflows. They must not be
        accepted directly from untrusted API request bodies.
        """
        return cls(
            id=agent_id if agent_id is not None else uuid4(),
            tenant_id=tenant_id,
            name=name,
            description=description,
            status=AgentStatus.ACTIVE,
            created_at=created_at if created_at is not None else datetime.now(UTC),
        )

    def rename(self, name: str) -> Agent:
        """Return a new agent with a validated name."""
        return replace(self, name=name)

    def update_description(self, description: str | None) -> Agent:
        """Return a new agent with an updated description."""
        return replace(self, description=description)

    def suspend(self) -> Agent:
        """Return a suspended agent without mutating the original."""
        return replace(self, status=AgentStatus.SUSPENDED)

    def activate(self) -> Agent:
        """Return an active agent without mutating the original."""
        return replace(self, status=AgentStatus.ACTIVE)
