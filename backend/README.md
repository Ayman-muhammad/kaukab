# Kaukab Server

The independently packaged backend for Kaukab agent identity and
authorization infrastructure.

The backend implements the public Kaukab REST API and owns
authentication, authorization, tenant isolation, resource lifecycle
operations, and persistence.

## Architecture

Kaukab initially uses a modular monolith with explicit boundaries
between:

- API: HTTP routing, request validation, authentication dependencies,
  permission enforcement, and HTTP response mapping.
- Application: use-case orchestration, transaction coordination,
  and idempotency.
- Domain: identity concepts, tenant ownership, permissions, and
  business invariants.
- Infrastructure: PostgreSQL persistence, repositories, credential
  verification, and external adapters.
- Bootstrap and operations: controlled provisioning, migrations,
  configuration, and operational commands.

The domain layer must remain independent of FastAPI, SQLAlchemy,
and external provider SDKs.

The backend must never import the public Python SDK.

## Technology

- Python 3.11+
- FastAPI
- Pydantic v2 and Pydantic Settings
- SQLAlchemy 2.x asynchronous API
- PostgreSQL
- asyncpg
- Alembic
- pytest and HTTPX

## Public API contract

The canonical API contract is maintained separately from this package:

`../contracts/openapi/v1/`

The first operation is:

`POST /v1/agents`

The implementation must conform to the existing OpenAPI contract,
including Bearer authentication, the `agents:write` permission,
tenant ownership derived from credentials, and durable idempotency.

Contract changes must be deliberate and validated through CI.

## Development setup

Run these commands from the repository root:

```bash
cd backend

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Quality checks

Run from `backend/`:

```bash
ruff check src tests
ruff format --check src tests
mypy src
pytest
```

Some checks will become meaningful as implementation modules
and tests are introduced.

## Database and migrations

PostgreSQL is the authoritative datastore.

Alembic migrations are explicit deployment operations. The
application must not automatically apply schema migrations
during ordinary startup.

The runtime database role must be separate from the migration
role. It must not own tenant tables or have `BYPASSRLS`.

PostgreSQL Row-Level Security is part of the tenant-isolation
boundary. SQLite tests are not substitutes for PostgreSQL
integration tests involving RLS, locking, or transaction behavior.

## Security requirements

- Deny access by default.
- Authenticate every protected request.
- Enforce permissions independently of authentication.
- Derive tenant context from authenticated credentials.
- Never trust a client-supplied tenant identifier for authorization.
- Never persist plaintext API-key secrets.
- Never log credentials, authorization headers, or sensitive payloads.
- Scope tenant database context to individual transactions.
- Keep bootstrap privileges separate from runtime privileges.

## Deployment

The same backend application artifact is intended to support
local development, self-hosted installations, offline/on-premises
deployments, and optional managed-cloud deployments.

The core backend must not require Kaukab-operated cloud services.

## Project status

This package is the backend foundation. Its dependencies and
architecture boundaries are established independently of the SDK.

Do not consider the backend production-ready until the required
PostgreSQL integration, authentication, authorization, RLS,
idempotency, concurrency, contract, and operational tests pass.
