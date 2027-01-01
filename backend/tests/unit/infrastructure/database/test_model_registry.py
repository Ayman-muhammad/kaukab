"""Tests for the SQLAlchemy persistence model registry."""

from __future__ import annotations

from kaukab_server.infrastructure.database.base import Base
from kaukab_server.infrastructure.database.models import TenantModel, metadata


def test_model_registry_exports_shared_metadata() -> None:
    assert metadata is Base.metadata


def test_model_registry_registers_tenant_model() -> None:
    assert TenantModel.__tablename__ == "tenants"
    assert metadata.tables["tenants"] is TenantModel.__table__


def test_model_registry_exports_expected_public_names() -> None:
    from kaukab_server.infrastructure.database import models

    assert models.__all__ == ["TenantModel", "metadata"]
