"""Tests for asynchronous database engine construction."""

from __future__ import annotations

from unittest.mock import Mock

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine

from kaukab_server.infrastructure.config.settings import Settings
from kaukab_server.infrastructure.database import engine as engine_module

DATABASE_URL = "postgresql+asyncpg://app_user:strong_password@localhost:5432/kaukab"


def make_settings(**overrides: object) -> Settings:
    """Build validated settings without reading a local .env file."""
    values: dict[str, object] = {
        "database_url": SecretStr(DATABASE_URL),
    }
    values.update(overrides)

    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


def test_create_database_engine_uses_validated_settings(
    monkeypatch,
) -> None:
    settings = make_settings(
        database_pool_size=15,
        database_max_overflow=5,
        database_pool_timeout_seconds=45.0,
        database_pool_recycle_seconds=3600,
    )
    expected_engine = Mock(spec=AsyncEngine)
    create_engine_mock = Mock(return_value=expected_engine)

    monkeypatch.setattr(
        engine_module,
        "create_async_engine",
        create_engine_mock,
    )

    result = engine_module.create_database_engine(settings)

    assert result is expected_engine
    create_engine_mock.assert_called_once_with(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=15,
        max_overflow=5,
        pool_timeout=45.0,
        pool_recycle=3600,
    )


def test_create_database_engine_uses_default_pool_settings(
    monkeypatch,
) -> None:
    settings = make_settings()
    create_engine_mock = Mock(return_value=Mock(spec=AsyncEngine))

    monkeypatch.setattr(
        engine_module,
        "create_async_engine",
        create_engine_mock,
    )

    engine_module.create_database_engine(settings)

    create_engine_mock.assert_called_once_with(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=10,
        pool_timeout=30.0,
        pool_recycle=1800,
    )


def test_engine_factory_does_not_open_database_connections(
    monkeypatch,
) -> None:
    settings = make_settings()
    expected_engine = Mock(spec=AsyncEngine)
    create_engine_mock = Mock(return_value=expected_engine)

    monkeypatch.setattr(
        engine_module,
        "create_async_engine",
        create_engine_mock,
    )

    result = engine_module.create_database_engine(settings)

    assert result is expected_engine
    create_engine_mock.assert_called_once()
    expected_engine.connect.assert_not_called()
    expected_engine.begin.assert_not_called()


def test_database_url_is_not_exposed_by_settings_representation() -> None:
    settings = make_settings()

    assert "strong_password" not in str(settings.database_url)
    assert "strong_password" not in repr(settings.database_url)
