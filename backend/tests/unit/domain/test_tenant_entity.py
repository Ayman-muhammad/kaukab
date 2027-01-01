"""Tests for the tenant domain entity."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from kaukab_server.domain.tenants.entity import Tenant, TenantStatus


def test_create_generates_uuid_and_active_status() -> None:
    tenant = Tenant.create("Kaukab Customer")

    assert isinstance(tenant.id, UUID)
    assert tenant.name == "Kaukab Customer"
    assert tenant.status is TenantStatus.ACTIVE
    assert tenant.created_at.tzinfo is UTC


def test_create_accepts_controlled_identity_and_timestamp() -> None:
    tenant_id = uuid4()
    created_at = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)

    tenant = Tenant.create(
        "Example Tenant",
        tenant_id=tenant_id,
        created_at=created_at,
    )

    assert tenant.id == tenant_id
    assert tenant.created_at == created_at


def test_create_normalizes_tenant_name() -> None:
    tenant = Tenant.create("  Example Tenant  ")

    assert tenant.name == "Example Tenant"


@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "\t\n",
    ],
)
def test_create_rejects_empty_tenant_name(name: str) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        Tenant.create(name)


def test_create_rejects_non_string_name() -> None:
    with pytest.raises(ValueError, match="must be a string"):
        Tenant.create(None)  # type: ignore[arg-type]


def test_create_rejects_name_exceeding_maximum_length() -> None:
    with pytest.raises(ValueError, match="must not exceed 100 characters"):
        Tenant.create("A" * 101)


def test_tenant_name_accepts_maximum_length() -> None:
    tenant = Tenant.create("A" * 100)

    assert len(tenant.name) == 100


def test_create_normalizes_timestamp_to_utc() -> None:
    original_timestamp = datetime(
        2026,
        12,
        31,
        15,
        0,
        tzinfo=timezone(timedelta(hours=3)),
    )

    tenant = Tenant.create(
        "Example Tenant",
        created_at=original_timestamp,
    )

    assert tenant.created_at == datetime(
        2026,
        12,
        31,
        12,
        0,
        tzinfo=UTC,
    )


def test_create_rejects_naive_timestamp() -> None:
    naive_timestamp = datetime(2026, 12, 31, 12, 0)

    with pytest.raises(ValueError, match="must be timezone-aware"):
        Tenant.create("Example Tenant", created_at=naive_timestamp)


def test_rename_returns_new_tenant_without_mutating_original() -> None:
    original = Tenant.create("Original Name")
    renamed = original.rename("New Name")

    assert original.name == "Original Name"
    assert renamed.name == "New Name"
    assert renamed.id == original.id
    assert renamed.created_at == original.created_at
    assert renamed.status is original.status
    assert renamed is not original


def test_rename_applies_name_validation() -> None:
    tenant = Tenant.create("Original Name")

    with pytest.raises(ValueError, match="must not be empty"):
        tenant.rename("  ")


def test_suspend_returns_new_suspended_tenant() -> None:
    original = Tenant.create("Example Tenant")
    suspended = original.suspend()

    assert original.status is TenantStatus.ACTIVE
    assert suspended.status is TenantStatus.SUSPENDED
    assert suspended.id == original.id
    assert suspended is not original


def test_activate_returns_new_active_tenant() -> None:
    original = Tenant.create("Example Tenant").suspend()
    activated = original.activate()

    assert original.status is TenantStatus.SUSPENDED
    assert activated.status is TenantStatus.ACTIVE
    assert activated.id == original.id
    assert activated is not original


def test_tenant_is_immutable() -> None:
    tenant = Tenant.create("Example Tenant")

    with pytest.raises(AttributeError):
        tenant.name = "Changed Name"  # type: ignore[misc]
