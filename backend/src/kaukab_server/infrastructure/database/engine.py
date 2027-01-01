"""SQLAlchemy asynchronous database engine construction.

Engine creation is explicit. Importing this module does not create an
engine, establish a database connection, or initialize infrastructure.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from kaukab_server.infrastructure.config.settings import Settings


def create_database_engine(settings: Settings) -> AsyncEngine:
    """Create an asynchronous SQLAlchemy engine from validated settings.

    The caller owns the returned engine and must dispose of it during
    application shutdown.

    Database credentials are passed directly to SQLAlchemy and must never
    be logged or included in diagnostic messages.
    """
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout=settings.database_pool_timeout_seconds,
        pool_recycle=settings.database_pool_recycle_seconds,
    )
