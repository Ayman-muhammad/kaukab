# ADR-001: Backend Architecture

- Status: Accepted
- Date: 2026-12-31
- Decision owners: Kaukab project maintainers

## Context

Kaukab requires a secure backend for agent identity and authorization.

The backend must support:

- Agent registration and lifecycle management.
- Tenant-aware authentication.
- Permission-based authorization.
- Durable idempotency.
- Auditable operations.
- Self-hosted and offline/on-premises deployment.
- Optional managed-cloud deployment.
- Independent SDK and backend release lifecycles.

The first public API operation is agent registration:

`POST /v1/agents`

Its contract already defines Bearer authentication,
the `agents:write` permission, tenant ownership derived
from credentials, and atomic idempotency behavior.

The backend must implement this contract without coupling
the SDK to backend internals.

## Decision

Kaukab will initially use a modular monolith implemented
in Python.

The backend will be an independent package under `backend/`
with the Python import package `kaukab_server`.

The backend will use:

- FastAPI for the HTTP application.
- Pydantic v2 for API and configuration validation.
- SQLAlchemy 2.x for persistence.
- PostgreSQL as the authoritative datastore.
- Alembic for database migrations.
- An asynchronous database driver for request handling.
- pytest for automated testing.
- HTTPX for API and integration testing.

The backend package will have its own dependency declarations,
build configuration, tests, and release lifecycle.

It must not import the Python SDK.

## Layer boundaries

The backend is divided into five logical areas.

### API

Owns HTTP routing, request validation, authentication
dependencies, permission enforcement at route boundaries,
and HTTP error mapping.

It must not own business logic or persistence implementation.

### Application

Owns use cases, transaction orchestration, idempotency
coordination, and interactions with domain and infrastructure
interfaces.

Application services must remain independent of HTTP request
objects and framework-specific response types.

### Domain

Owns business invariants, agent identity concepts, tenant
ownership rules, credential concepts, and permission concepts.

The domain must not import FastAPI, SQLAlchemy, or provider SDKs.

### Infrastructure

Implements database access, repositories, transactions,
credential verification, migrations, and operational adapters.

Infrastructure details must not leak into domain rules.

### Bootstrap and operations

Owns controlled initial provisioning, migration commands,
and operational initialization.

Bootstrap privileges must not be exposed as ordinary
public API capabilities.

## Persistence

PostgreSQL is the initial authoritative datastore.

SQLAlchemy 2.x is used for database interaction.
Alembic manages schema evolution.

The application database role must be distinct from the
migration/schema-owner role.

The runtime role must not own tenant tables and must not
have the PostgreSQL BYPASSRLS privilege.

Database migrations must be explicit deployment operations,
not automatic application-startup behavior.

## Tenant isolation

The default model is a shared PostgreSQL database with
shared tables.

Tenant-owned records carry a tenant identifier.

Tenant identity is derived from authenticated credentials.

PostgreSQL Row-Level Security is used as defense in depth.

Tenant context is transaction-scoped using PostgreSQL
transaction-local settings. Pooled connections must not
retain tenant context after a transaction ends.

RLS policies must deny access when tenant context is absent.

Tenant-owned relationships must use constraints that prevent
cross-tenant references.

Separate schemas or databases may be introduced for Enterprise
deployments when operational or contractual requirements justify
the additional complexity.

## Authentication and authorization

API keys use the established public format:

`kab_live_<key-id>.<secret>`

The secret is generated using a cryptographically secure
random generator.

Only a pepper-protected HMAC-SHA-256 digest is persisted.
The plaintext secret is shown once and never logged.

The key identifier supports efficient credential lookup.
The secret must be verified using constant-time comparison.

Credential records support revocation, expiration, and rotation.

Pepper material is supplied outside the database through
deployment secrets. Rotation must support an explicit
pepper version strategy.

Authentication and authorization remain separate.

The authenticated principal contains the server-derived
tenant context and granted permissions.

Every protected operation requires an explicit permission check.
Unknown or missing permissions are denied.

The first agent registration operation requires `agents:write`.

## Bootstrap

Initial provisioning is performed through a controlled local
operator command rather than a public unauthenticated endpoint.

Bootstrap must:

- Refuse to initialize an already initialized installation.
- Avoid default credentials.
- Generate cryptographically secure credentials.
- Display the generated secret only once.
- Require explicit operator configuration.
- Keep bootstrap privileges separate from normal API privileges.
- Never expose bootstrap secrets through logs.

The runtime application must not retain schema-owner or
bootstrap database privileges.

## Idempotency

Agent registration uses a durable PostgreSQL idempotency record.

The idempotency uniqueness boundary is tenant plus operation
plus idempotency key.

The request digest is calculated from a deterministic
representation of validated request data.

The idempotency record and agent resource must be committed
within the same database transaction.

Concurrent requests using the same key must not create
duplicate resources.

Identical retries return the original response outcome.
A different payload using the same key returns HTTP 409.

No external distributed cache is required for this initial
transactional capability.

## API contract

OpenAPI 3.1 remains the canonical REST API contract.

The backend must conform to the existing contract under:

`contracts/openapi/v1/`

Contract changes must be deliberate and validated in CI.

The SDK and backend are independently versioned. The SDK
communicates only through the public versioned REST API.

## Deployment portability

The same backend application artifact is intended to support:

- Local development.
- Self-hosted deployments.
- Offline/on-premises deployments.
- Optional managed-cloud deployments.

The core application must not require Kaukab-operated cloud
infrastructure.

Optional integrations and telemetry must be replaceable.
Their absence must not prevent core identity and authorization
operations from functioning.

## Observability and operations

The backend must provide:

- Liveness and readiness endpoints.
- Structured application logs.
- Request correlation identifiers.
- Safe operational diagnostics.
- Graceful shutdown.
- Explicit configuration validation.

Logs must not contain API secrets, authorization headers,
or sensitive request payloads.

Readiness checks may verify critical dependencies such as
PostgreSQL. Liveness must not depend on external providers.

Optional telemetry must not become a mandatory runtime
dependency.

## Testing requirements

The backend must include:

- Domain unit tests.
- Application service tests.
- API behavior tests.
- PostgreSQL integration tests.
- OpenAPI contract tests.
- API-key verification tests.
- Permission enforcement tests.
- Tenant isolation and RLS tests.
- Idempotency replay tests.
- Concurrent idempotency tests.
- Migration tests.

SQLite is not an acceptable substitute for PostgreSQL
when verifying RLS, locking, transaction isolation,
or PostgreSQL-specific constraints.

## Alternatives considered

### Microservices from the beginning

Rejected.

The initial product has a small number of tightly related
operations. Distributed transactions and service boundaries
would add complexity before independent scaling or deployment
needs are demonstrated.

### Unstructured single-layer FastAPI application

Rejected.

Combining HTTP routing, business logic, authorization,
and database access in route functions would make security
boundaries and testing harder to maintain.

### Mandatory Redis

Rejected for the initial milestone.

PostgreSQL already provides durable transactions and uniqueness
constraints needed for agent-registration idempotency.

A distributed cache or rate-limiting adapter may be introduced
when justified by measured operational requirements.

### SQLite as production datastore

Rejected.

Kaukab requires PostgreSQL transaction behavior, Row-Level
Security, and production-grade tenant isolation.

### Backend imports from the SDK

Rejected.

The SDK is an external API client and must remain independently
installable and versionable.

## Consequences

Positive consequences:

- Clear separation of business rules and infrastructure.
- Stronger security boundaries.
- Durable transactional behavior.
- Independent SDK and backend lifecycles.
- Portable deployment architecture.
- A path to future service extraction.

Trade-offs:

- More initial structure than a minimal FastAPI application.
- Additional work to define interfaces and transaction boundaries.
- PostgreSQL is required for realistic security integration tests.
- RLS and database-role configuration require careful deployment
  and operational documentation.

## Revisit conditions

Revisit this decision if:

- Independent scaling requirements justify service extraction.
- Database workload requires a different persistence strategy.
- Tenant isolation requirements demand separate databases by default.
- Operational evidence justifies distributed idempotency or caching.
- Deployment requirements introduce a new infrastructure constraint.

Any revision must preserve the public API boundary, SDK
independence, tenant isolation, and security invariants.
