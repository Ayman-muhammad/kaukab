"""Configuration helpers for database schema migrations.

Migration credentials are deliberately separate from application runtime
credentials. This module performs validation only; it never creates
database connections or initializes Alembic.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

MIGRATION_DATABASE_URL_ENV = "KAUKAB_MIGRATION_DATABASE_URL"


def get_migration_database_url() -> str:
    """Retrieve and validate the dedicated migration database URL.

    Runtime database credentials are never used as a fallback.

    Raises:
        RuntimeError: If the migration URL is missing or invalid.

    The supplied URL is never included in validation errors.
    """
    raw_url = os.environ.get(MIGRATION_DATABASE_URL_ENV)

    if not raw_url:
        raise RuntimeError(
            f"{MIGRATION_DATABASE_URL_ENV} must be configured for database migrations"
        )

    try:
        url_parts = urlsplit(raw_url)
        parsed_url: URL = make_url(raw_url)

        # Accessing .port validates that the supplied port is numeric.
        port = parsed_url.port
    except (ArgumentError, ValueError, TypeError):
        raise RuntimeError(f"{MIGRATION_DATABASE_URL_ENV} is malformed") from None

    if not url_parts.scheme:
        raise RuntimeError(f"{MIGRATION_DATABASE_URL_ENV} is malformed")

    if parsed_url.drivername != "postgresql+asyncpg":
        raise RuntimeError("Migration database URL must use the postgresql+asyncpg driver")

    if not parsed_url.host or not parsed_url.database:
        raise RuntimeError("Migration database URL must specify a host and database")

    if not parsed_url.username or not parsed_url.password:
        raise RuntimeError("Migration database URL must include explicit credentials")

    if port is not None and not 1 <= port <= 65535:
        raise RuntimeError(f"{MIGRATION_DATABASE_URL_ENV} is malformed")

    if url_parts.fragment:
        raise RuntimeError("Migration database URL must not contain a fragment")

    return raw_url
