"""Tests for the SQLAlchemy declarative model foundation."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from kaukab_server.infrastructure.database.base import (
    NAMING_CONVENTION,
    Base,
)


def test_base_is_a_sqlalchemy_declarative_base() -> None:
    assert issubclass(Base, DeclarativeBase)


def test_base_uses_shared_metadata() -> None:
    assert Base.metadata.naming_convention == NAMING_CONVENTION


def test_metadata_has_stable_constraint_naming_conventions() -> None:
    assert NAMING_CONVENTION == {
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }


def test_metadata_generates_primary_key_name() -> None:
    class PrimaryKeyModel(Base):
        __tablename__ = "example_base_primary_key"

        id: Mapped[int] = mapped_column(primary_key=True)

    assert PrimaryKeyModel.__table__.primary_key.name == "pk_example_base_primary_key"


def test_metadata_generates_index_name() -> None:
    class IndexModel(Base):
        __tablename__ = "example_base_index"

        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str] = mapped_column()

        __table_args__ = (Index(None, "name"),)

    assert "ix_example_base_index_name" in {index.name for index in IndexModel.__table__.indexes}


def test_metadata_generates_unique_constraint_name() -> None:
    class UniqueModel(Base):
        __tablename__ = "example_base_unique"

        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str] = mapped_column()

        __table_args__ = (UniqueConstraint("name"),)

    assert "uq_example_base_unique_name" in {
        constraint.name for constraint in UniqueModel.__table__.constraints
    }


def test_metadata_generates_foreign_key_constraint_name() -> None:
    class ParentModel(Base):
        __tablename__ = "example_base_parent"

        id: Mapped[int] = mapped_column(primary_key=True)

    class ChildModel(Base):
        __tablename__ = "example_base_child"

        id: Mapped[int] = mapped_column(primary_key=True)
        parent_id: Mapped[int] = mapped_column(
            ForeignKey("example_base_parent.id"),
        )

    assert "fk_example_base_child_parent_id_example_base_parent" in {
        constraint.name for constraint in ChildModel.__table__.constraints
    }


def test_metadata_generates_check_constraint_name() -> None:
    class CheckModel(Base):
        __tablename__ = "example_base_check"

        id: Mapped[int] = mapped_column(primary_key=True)

        __table_args__ = (CheckConstraint("id > 0", name="positive_id"),)

    assert "ck_example_base_check_positive_id" in {
        constraint.name for constraint in CheckModel.__table__.constraints
    }
