"""Regression tests for the initial tenant database migration."""

from __future__ import annotations

import importlib.util
from io import StringIO
from pathlib import Path
from types import ModuleType

from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from sqlalchemy.dialects import postgresql

from kaukab_server.infrastructure.database.models import TenantModel

BACKEND_ROOT = Path(__file__).resolve().parents[4]
MIGRATION_PATH = BACKEND_ROOT / "migrations" / "versions" / "d6cc8e0cd2ed_create_tenants_table.py"


def load_migration() -> ModuleType:
    """Load the revision module directly from its migration file."""
    spec = importlib.util.spec_from_file_location(
        "tenant_initial_migration",
        MIGRATION_PATH,
    )

    assert spec is not None
    assert spec.loader is not None

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def render_migration_sql(operation_name: str) -> str:
    """Render a migration operation using PostgreSQL offline SQL."""
    migration = load_migration()
    output = StringIO()

    migration_context = MigrationContext.configure(
        dialect=postgresql.dialect(),
        opts={
            "as_sql": True,
            "output_buffer": output,
        },
    )

    operation = getattr(migration, operation_name)

    with Operations.context(migration_context):
        operation()

    return output.getvalue()


def test_initial_migration_file_exists() -> None:
    assert MIGRATION_PATH.is_file()


def test_initial_migration_revision_metadata() -> None:
    migration = load_migration()

    assert migration.revision == "d6cc8e0cd2ed"
    assert migration.down_revision is None
    assert migration.branch_labels is None
    assert migration.depends_on is None


def test_upgrade_generates_expected_postgresql_schema() -> None:
    sql = " ".join(render_migration_sql("upgrade").split())

    assert "CREATE TABLE tenants" in sql

    # Identity and tenant name.
    assert "id UUID NOT NULL" in sql
    assert "name VARCHAR(100) NOT NULL" in sql

    # Lifecycle status and database-generated defaults.
    assert "status VARCHAR(16) DEFAULT 'active' NOT NULL" in sql
    assert "created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL" in sql

    # Primary key and domain constraints.
    assert "CONSTRAINT pk_tenants PRIMARY KEY (id)" in sql
    assert (
        "CONSTRAINT ck_tenants_tenant_status_valid CHECK (status IN ('active', 'suspended'))"
    ) in sql
    assert (
        "CONSTRAINT ck_tenants_tenant_name_normalized "
        "CHECK (length(name) BETWEEN 1 AND 100 AND name = trim(name))"
    ) in sql


def test_downgrade_generates_expected_postgresql_sql() -> None:
    sql = " ".join(render_migration_sql("downgrade").split())

    assert "DROP TABLE tenants" in sql


def test_migration_schema_matches_tenant_model() -> None:
    table = TenantModel.__table__

    assert set(table.columns.keys()) == {
        "id",
        "name",
        "status",
        "created_at",
    }

    assert table.c.name.type.length == 100
    assert table.c.status.type.length == 16
    assert table.c.created_at.type.timezone is True

    constraint_names = {constraint.name for constraint in table.constraints}

    assert constraint_names == {
        "pk_tenants",
        "ck_tenants_tenant_name_normalized",
        "ck_tenants_tenant_status_valid",
    }
