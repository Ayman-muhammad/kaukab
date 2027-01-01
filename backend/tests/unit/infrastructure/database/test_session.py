"""Tests for asynchronous SQLAlchemy session factory construction."""

from __future__ import annotations

from unittest.mock import Mock

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)

from kaukab_server.infrastructure.database.session import create_session_factory


def test_create_session_factory_returns_async_sessionmaker() -> None:
    engine = Mock(spec=AsyncEngine)

    factory = create_session_factory(engine)

    assert isinstance(factory, async_sessionmaker)
    assert factory.class_ is AsyncSession


def test_session_factory_uses_supplied_engine() -> None:
    engine = Mock(spec=AsyncEngine)

    factory = create_session_factory(engine)

    assert factory.kw["bind"] is engine


def test_session_factory_disables_implicit_flush_and_expiration() -> None:
    engine = Mock(spec=AsyncEngine)

    factory = create_session_factory(engine)

    assert factory.kw["autoflush"] is False
    assert factory.kw["expire_on_commit"] is False


def test_session_factory_creates_independent_sessions() -> None:
    engine = Mock(spec=AsyncEngine)
    factory = create_session_factory(engine)

    first_session = factory()
    second_session = factory()

    try:
        assert isinstance(first_session, AsyncSession)
        assert isinstance(second_session, AsyncSession)
        assert first_session is not second_session
        assert first_session.bind is engine
        assert second_session.bind is engine
    finally:
        # No connection is acquired by constructing these sessions.
        # Close them to preserve the session ownership contract.
        import asyncio

        async def close_sessions() -> None:
            await first_session.close()
            await second_session.close()

        asyncio.run(close_sessions())
