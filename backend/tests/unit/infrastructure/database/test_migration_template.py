"""Tests for the Alembic migration revision template."""

from __future__ import annotations

import ast
from pathlib import Path

from mako.template import Template

BACKEND_ROOT = Path(__file__).resolve().parents[4]
MIGRATION_TEMPLATE_PATH = BACKEND_ROOT / "migrations" / "script.py.mako"


def render_migration_template(
    *,
    down_revision: str | tuple[str, ...] | None = None,
    imports: str = "",
) -> str:
    """Render a representative migration without accessing a database."""
    template = Template(filename=str(MIGRATION_TEMPLATE_PATH))

    return template.render(
        message="Create initial schema",
        up_revision="abc123def456",
        down_revision=down_revision,
        create_date="2026-12-31 12:00:00",
        imports=imports,
        upgrades="pass",
        downgrades="pass",
        branch_labels=None,
        depends_on=None,
    )


def test_migration_template_exists() -> None:
    assert MIGRATION_TEMPLATE_PATH.is_file()


def test_template_renders_valid_python() -> None:
    rendered = render_migration_template()

    # Parsing verifies Python syntax without executing migration operations.
    ast.parse(rendered)


def test_rendered_migration_contains_expected_revision_metadata() -> None:
    rendered = render_migration_template()
    module = ast.parse(rendered)

    assert "Revision ID: abc123def456" in rendered
    assert "Create initial schema" in rendered
    assert "Revises: None" in rendered

    assigned_names = {
        target.id
        for node in module.body
        if isinstance(node, ast.AnnAssign)
        for target in [node.target]
        if isinstance(target, ast.Name)
    }

    assert {
        "revision",
        "down_revision",
        "branch_labels",
        "depends_on",
    }.issubset(assigned_names)

    function_names = {node.name for node in module.body if isinstance(node, ast.FunctionDef)}

    assert {"upgrade", "downgrade"}.issubset(function_names)


def test_template_preserves_optional_migration_imports() -> None:
    optional_import = "from sqlalchemy.dialects import postgresql"

    rendered = render_migration_template(imports=optional_import)

    assert optional_import in rendered
    ast.parse(rendered)


def test_template_supports_multiple_parent_revisions() -> None:
    parent_revisions = ("abc123def456", "def456abc123")

    rendered = render_migration_template(down_revision=parent_revisions)
    module = ast.parse(rendered)

    assert f"Revises: {parent_revisions}" in rendered

    down_revision_assignment = next(
        node
        for node in module.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "down_revision"
    )

    assert isinstance(down_revision_assignment.value, ast.Tuple)
    assert len(down_revision_assignment.value.elts) == 2
