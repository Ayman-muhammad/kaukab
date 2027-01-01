"""Validated application configuration.

Settings are loaded from environment variables. Constructing settings
must not initialize infrastructure or perform network operations.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Literal, cast
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "testing", "staging", "production"]


class Settings(BaseSettings):
    """Application settings shared across backend components."""

    model_config = SettingsConfigDict(
        env_prefix="KAUKAB_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    app_name: str = Field(
        default="Kaukab",
        min_length=1,
        max_length=100,
    )
    environment: Environment = "development"
    debug: bool = False

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # Deliberately required: never fall back to embedded database credentials.
    database_url: SecretStr

    database_pool_size: int = Field(default=10, ge=1, le=100)
    database_max_overflow: int = Field(default=10, ge=0, le=100)
    database_pool_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    database_pool_recycle_seconds: int = Field(default=1800, ge=60, le=86400)

    request_timeout_seconds: float = Field(default=30.0, gt=0, le=300)

    @field_validator("app_name")
    @classmethod
    def validate_app_name(cls, value: str) -> str:
        """Reject whitespace-only names and normalize surrounding spaces."""
        normalized = value.strip()
        if not normalized:
            raise ValueError("app_name must not be empty")
        return normalized

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        """Reject empty or whitespace-containing bind hosts."""
        normalized = value.strip()
        if not normalized or any(character.isspace() for character in normalized):
            raise ValueError("host must be a non-empty hostname or IP address")
        return normalized

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        """Validate the database URL without exposing its credentials."""
        raw_url = value.get_secret_value()

        try:
            parsed = urlsplit(raw_url)
            # Accessing port validates malformed port values.
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("database_url is malformed") from exc

        if parsed.scheme != "postgresql+asyncpg":
            raise ValueError("database_url must use the postgresql+asyncpg scheme")

        if not parsed.hostname:
            raise ValueError("database_url must specify a database host")

        if not parsed.path or parsed.path == "/":
            raise ValueError("database_url must specify a database name")

        if parsed.fragment:
            raise ValueError("database_url must not contain a fragment")

        if not parsed.username or not parsed.password:
            raise ValueError("database_url must include explicit database credentials")

        return value

    @model_validator(mode="after")
    def validate_environment_security(self) -> Settings:
        """Enforce security-sensitive configuration constraints."""
        if self.environment == "production":
            if self.debug:
                raise ValueError("debug must be disabled in production")

            if self.host in {"127.0.0.1", "localhost", "::1"}:
                raise ValueError("production host must not be restricted to loopback")

        if self.environment == "testing" and self.debug:
            raise ValueError("debug must be disabled in testing")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide cached settings instance.

    Settings are loaded from the configured environment and .env file.
    Tests that change environment variables should clear this cache.
    """
    # Pydantic Settings resolves required fields through environment sources.
    # The cast describes that runtime factory behavior to static type checkers.
    settings_factory = cast(Callable[[], Settings], Settings)
    return settings_factory()
