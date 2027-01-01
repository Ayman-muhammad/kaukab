"""Structural regression tests for the Alembic migration environment."""

from __future__ import annotations

import ast
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[4]
MIGRATION_ENV_PATH = BACKEND_ROOT / "migrations" / "env.py"


def load_migration_environment_ast() -> ast.Module:
    """Parse the Alembic environment without executing its lifecycle."""
    source = MIGRATION_ENV_PATH.read_text(encoding="utf-8")
    return ast.parse(source, filename=str(MIGRATION_ENV_PATH))


def test_environment_imports_shared_migration_url_helper() -> None:
    module = load_migration_environment_ast()

    matching_imports = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.ImportFrom)
        and node.module == "kaukab_server.infrastructure.database.migration_config"
    ]

    assert len(matching_imports) == 1
    assert any(alias.name == "get_migration_database_url" for alias in matching_imports[0].names)


def test_environment_imports_model_registry_metadata() -> None:
    module = load_migration_environment_ast()

    matching_imports = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.ImportFrom)
        and node.module == "kaukab_server.infrastructure.database.models"
    ]

    assert len(matching_imports) == 1

    assert any(
        alias.name == "metadata" and alias.asname == "target_metadata"
        for alias in matching_imports[0].names
    )


def test_environment_uses_registry_metadata_as_target_metadata() -> None:
    module = load_migration_environment_ast()

    assignments = [
        node
        for node in module.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "target_metadata"
            for target in node.targets
        )
    ]

    assert assignments == []


def test_environment_does_not_override_imported_target_metadata() -> None:
    module = load_migration_environment_ast()

    target_metadata_reassignments = [
        node
        for node in ast.walk(module)
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr))
        and (
            any(
                isinstance(target, ast.Name) and target.id == "target_metadata"
                for target in node.targets
            )
            if isinstance(node, ast.Assign)
            else (isinstance(node.target, ast.Name) and node.target.id == "target_metadata")
        )
    ]

    assert target_metadata_reassignments == []


def test_offline_and_online_migrations_use_shared_url_helper() -> None:
    module = load_migration_environment_ast()

    functions = {
        node.name: node
        for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    for function_name in ("run_migrations_offline", "run_async_migrations"):
        function = functions[function_name]
        helper_calls = [
            node
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "get_migration_database_url"
        ]

        assert len(helper_calls) == 1


def test_online_migrations_use_null_pool_and_dispose_engine() -> None:
    module = load_migration_environment_ast()

    functions = {
        node.name: node
        for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    online_function = functions["run_async_migrations"]

    null_pool_arguments = [
        keyword
        for node in ast.walk(online_function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "create_async_engine"
        for keyword in node.keywords
        if keyword.arg == "poolclass"
        and isinstance(keyword.value, ast.Attribute)
        and isinstance(keyword.value.value, ast.Name)
        and keyword.value.value.id == "pool"
        and keyword.value.attr == "NullPool"
    ]

    assert len(null_pool_arguments) == 1

    disposal_calls = [
        node
        for node in ast.walk(online_function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "dispose"
    ]

    assert len(disposal_calls) == 1
