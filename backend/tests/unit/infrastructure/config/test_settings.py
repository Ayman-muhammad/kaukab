"""Tests for application configuration."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any, cast

import pytest
from pydantic import SecretStr, ValidationError

from kaukab_server.infrastructure.config.settings import Settings, get_settings

VALID_DATABASE_URL = "postgresql+asyncpg://app_user:strong_password@localhost:5432/kaukab"


def make_settings(**values: Any) -> Settings:
    """Construct settings without reading a local .env file.

    The cast is needed because pydantic-settings supports runtime
    constructor arguments such as _env_file that mypy does not expose
    as ordinary model fields.
    """
    settings_class = cast(Any, Settings)
    return settings_class(_env_file=None, **values)


def make_settings_from_environment() -> Settings:
    """Load environment variables while deliberately ignoring .env files."""
    settings_class = cast(Any, Settings)
    return settings_class(_env_file=None)


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Generator[None, None, None]:
    """Prevent cached settings from leaking between tests."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_default_settings_are_valid_when_database_url_is_supplied() -> None:
    settings = make_settings(database_url=SecretStr(VALID_DATABASE_URL))

    assert settings.app_name == "Kaukab"
    assert settings.environment == "development"
    assert settings.debug is False
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert isinstance(settings.database_url, SecretStr)


def test_database_url_is_required() -> None:
    with pytest.raises(ValidationError):
        make_settings()


def test_environment_variables_override_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KAUKAB_APP_NAME", "Kaukab Test")
    monkeypatch.setenv("KAUKAB_ENVIRONMENT", "testing")
    monkeypatch.setenv("KAUKAB_PORT", "9000")
    monkeypatch.setenv("KAUKAB_DATABASE_URL", VALID_DATABASE_URL)

    settings = make_settings_from_environment()

    assert settings.app_name == "Kaukab Test"
    assert settings.environment == "testing"
    assert settings.port == 9000


def test_app_name_is_normalized() -> None:
    settings = make_settings(
        database_url=SecretStr(VALID_DATABASE_URL),
        app_name="  Kaukab  ",
    )

    assert settings.app_name == "Kaukab"


@pytest.mark.parametrize("name", ["", " ", "   "])
def test_app_name_rejects_empty_values(name: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(database_url=SecretStr(VALID_DATABASE_URL), app_name=name)


def test_database_url_is_secret() -> None:
    settings = make_settings(database_url=SecretStr(VALID_DATABASE_URL))

    assert "strong_password" not in str(settings.database_url)
    assert settings.database_url.get_secret_value() == VALID_DATABASE_URL


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql://user:password@localhost:5432/kaukab",
        "sqlite:///./kaukab.db",
        "postgresql+asyncpg://localhost/kaukab",
        "postgresql+asyncpg://user:password@localhost",
        "postgresql+asyncpg://user:password@localhost:5432/",
        "postgresql+asyncpg://user:password@localhost:5432/kaukab#fragment",
        "postgresql+asyncpg://:password@localhost:5432/kaukab",
        "postgresql+asyncpg://user:@localhost:5432/kaukab",
    ],
)
def test_invalid_database_urls_are_rejected(database_url: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(database_url=SecretStr(database_url))


def test_malformed_database_url_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_settings(
            database_url=SecretStr("postgresql+asyncpg://user:password@localhost:invalid/kaukab")
        )


def test_valid_custom_database_url_is_accepted() -> None:
    database_url = "postgresql+asyncpg://app_user:strong_password@db.internal:5432/kaukab"
    settings = make_settings(database_url=SecretStr(database_url))

    assert settings.database_url.get_secret_value() == database_url


def test_database_url_query_parameters_are_supported() -> None:
    database_url = (
        "postgresql+asyncpg://app_user:strong_password@db.internal:5432/kaukab?ssl=require"
    )
    settings = make_settings(database_url=SecretStr(database_url))

    assert settings.database_url.get_secret_value() == database_url


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("port", 0),
        ("port", 65536),
        ("database_pool_size", 0),
        ("database_pool_size", 101),
        ("database_max_overflow", -1),
        ("request_timeout_seconds", 0),
        ("request_timeout_seconds", 301),
    ],
)
def test_numeric_settings_enforce_bounds(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        make_settings(database_url=SecretStr(VALID_DATABASE_URL), **{field: value})


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_settings(database_url=SecretStr(VALID_DATABASE_URL), environment="unknown")


def test_production_rejects_debug_mode() -> None:
    with pytest.raises(ValidationError):
        make_settings(
            database_url=SecretStr(VALID_DATABASE_URL),
            environment="production",
            debug=True,
            host="0.0.0.0",
        )


def test_production_rejects_loopback_host() -> None:
    with pytest.raises(ValidationError):
        make_settings(
            database_url=SecretStr(VALID_DATABASE_URL),
            environment="production",
            debug=False,
            host="127.0.0.1",
        )


def test_production_accepts_non_loopback_host() -> None:
    settings = make_settings(
        database_url=SecretStr(VALID_DATABASE_URL),
        environment="production",
        debug=False,
        host="0.0.0.0",
    )

    assert settings.environment == "production"


def test_testing_rejects_debug_mode() -> None:
    with pytest.raises(ValidationError):
        make_settings(
            database_url=SecretStr(VALID_DATABASE_URL),
            environment="testing",
            debug=True,
        )


def test_get_settings_requires_database_url(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Any,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KAUKAB_DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        get_settings()


def test_get_settings_returns_cached_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KAUKAB_DATABASE_URL", VALID_DATABASE_URL)

    first = get_settings()
    second = get_settings()

    assert first is second


def test_get_settings_cache_can_be_cleared(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KAUKAB_DATABASE_URL", VALID_DATABASE_URL)

    first = get_settings()

    monkeypatch.setenv("KAUKAB_APP_NAME", "Changed Kaukab")
    get_settings.cache_clear()

    second = get_settings()

    assert first.app_name == "Kaukab"
    assert second.app_name == "Changed Kaukab"
