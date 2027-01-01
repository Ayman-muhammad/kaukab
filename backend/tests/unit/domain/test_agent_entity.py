"""Unit tests for the agent domain entity."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from kaukab_server.domain.agents.entity import Agent, AgentStatus


def test_create_generates_identity_and_active_status() -> None:
    tenant_id = uuid4()

    agent = Agent.create("Research Agent", tenant_id=tenant_id)

    assert isinstance(agent.id, UUID)
    assert agent.tenant_id == tenant_id
    assert agent.name == "Research Agent"
    assert agent.description is None
    assert agent.status is AgentStatus.ACTIVE
    assert agent.created_at.tzinfo is UTC


def test_create_accepts_controlled_identity_and_timestamp() -> None:
    agent_id = uuid4()
    tenant_id = uuid4()
    created_at = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)

    agent = Agent.create(
        "Research Agent",
        tenant_id=tenant_id,
        description="Performs research tasks.",
        agent_id=agent_id,
        created_at=created_at,
    )

    assert agent.id == agent_id
    assert agent.tenant_id == tenant_id
    assert agent.description == "Performs research tasks."
    assert agent.created_at == created_at


def test_create_generates_unique_agent_ids() -> None:
    tenant_id = uuid4()

    first = Agent.create("First Agent", tenant_id=tenant_id)
    second = Agent.create("Second Agent", tenant_id=tenant_id)

    assert first.id != second.id


def test_create_requires_tenant_id() -> None:
    with pytest.raises(TypeError):
        Agent.create("Research Agent")  # type: ignore[call-arg]


def test_create_rejects_non_uuid_tenant_id() -> None:
    with pytest.raises(ValueError, match="tenant_id must be a UUID"):
        Agent.create("Research Agent", tenant_id="invalid")  # type: ignore[arg-type]


def test_create_rejects_non_uuid_agent_id() -> None:
    with pytest.raises(ValueError, match="Agent id must be a UUID"):
        Agent.create(
            "Research Agent",
            tenant_id=uuid4(),
            agent_id="invalid",  # type: ignore[arg-type]
        )


def test_name_is_trimmed() -> None:
    agent = Agent.create("  Research Agent  ", tenant_id=uuid4())

    assert agent.name == "Research Agent"


@pytest.mark.parametrize("name", ["", " ", "\t", "\n"])
def test_rejects_empty_or_whitespace_name(name: str) -> None:
    with pytest.raises(ValueError, match="Agent name must not be empty"):
        Agent.create(name, tenant_id=uuid4())


@pytest.mark.parametrize("name", [None, 123, [], {}])
def test_rejects_non_string_name(name: object) -> None:
    with pytest.raises(ValueError, match="Agent name must be a string"):
        Agent.create(name, tenant_id=uuid4())  # type: ignore[arg-type]


def test_accepts_name_at_maximum_length() -> None:
    agent = Agent.create("A" * Agent.MAX_NAME_LENGTH, tenant_id=uuid4())

    assert len(agent.name) == Agent.MAX_NAME_LENGTH


def test_rejects_name_exceeding_maximum_length() -> None:
    with pytest.raises(ValueError, match="must not exceed 100 characters"):
        Agent.create("A" * (Agent.MAX_NAME_LENGTH + 1), tenant_id=uuid4())


def test_accepts_none_description() -> None:
    agent = Agent.create("Research Agent", tenant_id=uuid4())

    assert agent.description is None


def test_preserves_description_text() -> None:
    description = "  Performs research tasks.  "

    agent = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        description=description,
    )

    assert agent.description == description


def test_accepts_empty_description() -> None:
    agent = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        description="",
    )

    assert agent.description == ""


def test_accepts_description_at_maximum_length() -> None:
    description = "A" * Agent.MAX_DESCRIPTION_LENGTH

    agent = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        description=description,
    )

    assert agent.description == description


def test_rejects_description_exceeding_maximum_length() -> None:
    description = "A" * (Agent.MAX_DESCRIPTION_LENGTH + 1)

    with pytest.raises(ValueError, match="must not exceed 1000 characters"):
        Agent.create(
            "Research Agent",
            tenant_id=uuid4(),
            description=description,
        )


@pytest.mark.parametrize("description", [123, [], {}])
def test_rejects_non_string_description(description: object) -> None:
    with pytest.raises(ValueError, match="description must be a string or None"):
        Agent.create(
            "Research Agent",
            tenant_id=uuid4(),
            description=description,  # type: ignore[arg-type]
        )


def test_rejects_invalid_status() -> None:
    with pytest.raises(ValueError, match="Agent status is invalid"):
        Agent(
            id=uuid4(),
            tenant_id=uuid4(),
            name="Research Agent",
            description=None,
            status="active",  # type: ignore[arg-type]
            created_at=datetime.now(UTC),
        )


def test_normalizes_creation_timestamp_to_utc() -> None:
    offset = timezone(timedelta(hours=3))
    created_at = datetime(2026, 12, 31, 15, 0, tzinfo=offset)

    agent = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        created_at=created_at,
    )

    assert agent.created_at.tzinfo is UTC
    assert agent.created_at.hour == 12


def test_rejects_naive_creation_timestamp() -> None:
    with pytest.raises(
        ValueError,
        match="Agent creation timestamp must be timezone-aware",
    ):
        Agent.create(
            "Research Agent",
            tenant_id=uuid4(),
            created_at=datetime(2026, 12, 31, 12, 0),
        )


def test_rejects_non_datetime_creation_timestamp() -> None:
    with pytest.raises(
        ValueError,
        match="Agent creation timestamp must be a datetime",
    ):
        Agent.create(
            "Research Agent",
            tenant_id=uuid4(),
            created_at="invalid",  # type: ignore[arg-type]
        )


def test_rename_returns_new_agent_without_mutating_original() -> None:
    original = Agent.create("Research Agent", tenant_id=uuid4())

    renamed = original.rename("Updated Agent")

    assert renamed.name == "Updated Agent"
    assert original.name == "Research Agent"
    assert renamed.id == original.id
    assert renamed.tenant_id == original.tenant_id
    assert renamed.created_at == original.created_at


def test_rename_validates_new_name() -> None:
    agent = Agent.create("Research Agent", tenant_id=uuid4())

    with pytest.raises(ValueError, match="Agent name must not be empty"):
        agent.rename("   ")


def test_update_description_returns_new_agent() -> None:
    original = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        description="Original description",
    )

    updated = original.update_description("Updated description")

    assert updated.description == "Updated description"
    assert original.description == "Original description"
    assert updated.id == original.id
    assert updated.tenant_id == original.tenant_id


def test_update_description_can_clear_description() -> None:
    agent = Agent.create(
        "Research Agent",
        tenant_id=uuid4(),
        description="Original description",
    )

    updated = agent.update_description(None)

    assert updated.description is None
    assert agent.description == "Original description"


def test_update_description_validates_new_description() -> None:
    agent = Agent.create("Research Agent", tenant_id=uuid4())

    with pytest.raises(ValueError, match="must not exceed 1000 characters"):
        agent.update_description("A" * (Agent.MAX_DESCRIPTION_LENGTH + 1))


def test_suspend_returns_new_agent_without_mutating_original() -> None:
    original = Agent.create("Research Agent", tenant_id=uuid4())

    suspended = original.suspend()

    assert suspended.status is AgentStatus.SUSPENDED
    assert original.status is AgentStatus.ACTIVE
    assert suspended.id == original.id
    assert suspended.tenant_id == original.tenant_id


def test_activate_returns_new_agent_without_mutating_original() -> None:
    original = Agent.create("Research Agent", tenant_id=uuid4()).suspend()

    activated = original.activate()

    assert activated.status is AgentStatus.ACTIVE
    assert original.status is AgentStatus.SUSPENDED
    assert activated.id == original.id
    assert activated.tenant_id == original.tenant_id


def test_agent_is_immutable() -> None:
    agent = Agent.create("Research Agent", tenant_id=uuid4())

    with pytest.raises(FrozenInstanceError):
        agent.name = "Changed Agent"  # type: ignore[misc]


def test_tenant_ownership_is_immutable() -> None:
    agent = Agent.create("Research Agent", tenant_id=uuid4())

    with pytest.raises(FrozenInstanceError):
        agent.tenant_id = uuid4()  # type: ignore[misc]
