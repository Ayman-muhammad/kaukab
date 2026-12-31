"""Agent data models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID


class AgentStatus(StrEnum):
    """Possible agent lifecycle statuses."""

    ACTIVE = "active"


@dataclass(frozen=True, slots=True)
class Agent:
    """An agent registered with Kaukab."""

    id: UUID
    name: str
    description: str | None
    status: AgentStatus
    created_at: datetime

    @classmethod
    def from_dict(cls, data: object) -> Agent:
        """Construct an Agent from an API response."""

        if not isinstance(data, dict):
            raise ValueError("Agent response must be a JSON object.")

        required_fields = {
            "id",
            "name",
            "description",
            "status",
            "created_at",
        }

        if set(data) != required_fields:
            raise ValueError("Agent response contains missing or unexpected fields.")

        if not isinstance(data["id"], str):
            raise ValueError("Agent id must be a string.")

        if not isinstance(data["name"], str):
            raise ValueError("Agent name must be a string.")

        description = data["description"]
        if description is not None and not isinstance(description, str):
            raise ValueError("Agent description must be a string or null.")

        if not isinstance(data["status"], str):
            raise ValueError("Agent status must be a string.")

        if not isinstance(data["created_at"], str):
            raise ValueError("Agent created_at must be a string.")

        try:
            agent_id = UUID(data["id"])
            status = AgentStatus(data["status"])
            created_at = datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
        except (ValueError, TypeError) as exc:
            raise ValueError("Agent response contains an invalid field.") from exc

        if created_at.tzinfo is None or created_at.utcoffset() is None:
            raise ValueError("Agent created_at must include a timezone.")

        return cls(
            id=agent_id,
            name=data["name"],
            description=description,
            status=status,
            created_at=created_at.astimezone(UTC),
        )
