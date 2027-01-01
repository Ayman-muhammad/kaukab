"""Tests for dedicated migration database URL configuration."""

from __future__ import annotations

import pytest

from kaukab_server.infrastructure.database.migration_config import (
    MIGRATION_DATABASE_URL_ENV,
    get_migration_database_url,
)


def test_migration_url_is_required(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(MIGRATION_DATABASE_URL_ENV, raising=False)

    with pytest.raises(RuntimeError) as exc_info:
        get_migration_database_url()

    assert "must be configured" in str(exc_info.value)


def test_runtime_database_url_is_not_used_as_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(MIGRATION_DATABASE_URL_ENV, raising=False)
    monkeypatch.setenv(
        "KAUKAB_DATABASE_URL",
        "postgresql+asyncpg://runtime:runtime-secret@localhost/kaukab",
    )

    with pytest.raises(RuntimeError) as exc_info:
        get_migration_database_url()

    assert "must be configured" in str(exc_info.value)


def test_valid_migration_url_is_returned_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    migration_url = "postgresql+asyncpg://migration:secret@localhost/kaukab?ssl=require"
    monkeypatch.setenv(MIGRATION_DATABASE_URL_ENV, migration_url)

    assert get_migration_database_url() == migration_url


@pytest.mark.parametrize(
    ("migration_url", "expected_message"),
    [
        (
            "not-a-valid-url",
            f"{MIGRATION_DATABASE_URL_ENV} is malformed",
        ),
        (
            "://missing-scheme",
            f"{MIGRATION_DATABASE_URL_ENV} is malformed",
        ),
        (
            "postgresql://user:password@localhost/kaukab",
            "Migration database URL must use the postgresql+asyncpg driver",
        ),
        (
            "postgresql+asyncpg:///kaukab",
            "Migration database URL must specify a host and database",
        ),
        (
            "postgresql+asyncpg://user:password@localhost",
            "Migration database URL must specify a host and database",
        ),
        (
            "postgresql+asyncpg://localhost/kaukab",
            "Migration database URL must include explicit credentials",
        ),
        (
            "postgresql+asyncpg://user@localhost/kaukab",
            "Migration database URL must include explicit credentials",
        ),
        (
            "postgresql+asyncpg://user:password@localhost:99999/kaukab",
            f"{MIGRATION_DATABASE_URL_ENV} is malformed",
        ),
        (
            "postgresql+asyncpg://user:password@localhost:0/kaukab",
            f"{MIGRATION_DATABASE_URL_ENV} is malformed",
        ),
        (
            "postgresql+asyncpg://user:password@localhost:65536/kaukab",
            f"{MIGRATION_DATABASE_URL_ENV} is malformed",
        ),
        (
            "postgresql+asyncpg://user:password@localhost/kaukab#fragment",
            "Migration database URL must not contain a fragment",
        ),
    ],
)
def test_invalid_migration_urls_are_rejected_without_exposing_credentials(
    monkeypatch: pytest.MonkeyPatch,
    migration_url: str,
    expected_message: str,
) -> None:
    secret = "password"
    monkeypatch.setenv(MIGRATION_DATABASE_URL_ENV, migration_url)

    with pytest.raises(RuntimeError) as exc_info:
        get_migration_database_url()

    assert str(exc_info.value) == expected_message
    assert secret not in str(exc_info.value)
    assert migration_url not in str(exc_info.value)
