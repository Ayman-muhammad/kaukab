"""Asynchronous SQLAlchemy session factory construction.

This module defines session factory creation only. It does not create
database engines, establish connections, or manage application lifecycle.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)


def create_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Create an application-scoped factory for independent database sessions.

    The caller owns the returned factory and is responsible for managing
    each session's lifetime and transaction boundaries.

    Sessions do not commit automatically. Callers must explicitly commit
    successful write transactions and roll back failed transactions.
    """
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )
