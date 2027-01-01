"""Tests for the tenant SQLAlchemy persistence model."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, DateTime, String, UniqueConstraint, Uuid

from kaukab_server.infrastructure.database.base import Base
from kaukab_server.infrastructure.database.models.tenant import TenantModel


def test_tenant_model_uses_shared_declarative_base() -> None:
    assert issubclass(TenantModel, Base)


def test_tenant_model_registers_tenants_table() -> None:
    assert TenantModel.__tablename__ == "tenants"
    assert "tenants" in Base.metadata.tables
    assert Base.metadata.tables["tenants"] is TenantModel.__table__


def test_tenant_model_defines_expected_columns() -> None:
    assert set(TenantModel.__table__.columns.keys()) == {
        "id",
        "name",
        "status",
        "created_at",
    }


def test_tenant_id_is_a_required_uuid_primary_key() -> None:
    column = TenantModel.__table__.c.id

    assert isinstance(column.type, Uuid)
    assert column.type.as_uuid is True
    assert column.primary_key is True
    assert column.nullable is False
    assert column.default is None
    assert column.server_default is None


def test_tenant_name_has_expected_storage_constraints() -> None:
    column = TenantModel.__table__.c.name

    assert isinstance(column.type, String)
    assert column.type.length == 100
    assert column.nullable is False


def test_tenant_status_has_expected_storage_constraints() -> None:
    column = TenantModel.__table__.c.status

    assert isinstance(column.type, String)
    assert column.type.length == 16
    assert column.nullable is False
    assert column.default is not None
    assert column.default.arg == "active"
    assert column.server_default is not None


def test_tenant_created_at_uses_timezone_aware_timestamp_type() -> None:
    column = TenantModel.__table__.c.created_at

    assert isinstance(column.type, DateTime)
    assert column.type.timezone is True
    assert column.nullable is False
    assert column.server_default is not None


def test_tenant_name_check_constraint_is_registered() -> None:
    constraints = {
        constraint.name: constraint
        for constraint in TenantModel.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    }

    constraint = constraints["ck_tenants_tenant_name_normalized"]

    assert "length(name)" in str(constraint.sqltext)
    assert "trim(name)" in str(constraint.sqltext)


def test_tenant_status_check_constraint_is_registered() -> None:
    constraints = {
        constraint.name: constraint
        for constraint in TenantModel.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    }

    constraint = constraints["ck_tenants_tenant_status_valid"]

    assert "active" in str(constraint.sqltext)
    assert "suspended" in str(constraint.sqltext)


def test_tenant_name_is_not_globally_unique() -> None:
    unique_constraints = [
        constraint
        for constraint in TenantModel.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    assert unique_constraints == []
