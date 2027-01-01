"""SQLAlchemy persistence model registry.

Importing this package registers all persistence models with the
shared declarative metadata used by Alembic and database tooling.
"""

from kaukab_server.infrastructure.database.base import Base
from kaukab_server.infrastructure.database.models.tenant import TenantModel

metadata = Base.metadata

__all__ = ["TenantModel", "metadata"]
