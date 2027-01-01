# Kaukab Architecture

## Purpose

This directory documents the architectural principles, system boundaries,
security model, and significant technical decisions governing Kaukab.

Kaukab is an agent identity and authorization platform. It owns agent
identity, tenant boundaries, permissions, authorization policies,
spending controls, human approvals, and audit records.

External payment and execution providers are replaceable integrations.
They must not become the source of truth for Kaukab identity or
authorization decisions.

## Architecture style

Kaukab initially uses a modular monolith.

The backend is one independently deployable application organized
around explicit domain and application boundaries. Modules communicate
through defined interfaces rather than depending on each other's
internal implementation details.

This approach provides:

- Strong transaction boundaries.
- A simpler deployment and operational model.
- Explicit security and authorization boundaries.
- Independent testing of domain and application behavior.
- A path to extract services when justified by measurable requirements.

Microservices are not an initial requirement.

## System components

### Python SDK

Location: `sdk/python/`

The SDK is an independently buildable, testable, versioned, and
releasable Python package.

It communicates with Kaukab exclusively through the versioned
public REST API.

It must not import backend implementation modules or require
backend installation.

### Public API contract

Location: `contracts/openapi/v1/`

OpenAPI 3.1 is the canonical contract for the public REST API.

The contract defines:

- Operations and HTTP methods.
- Request and response schemas.
- Authentication requirements.
- Authorization requirements.
- Error responses.
- Idempotency behavior.
- API versioning.

Backend implementations and SDKs must conform to this contract.

### Backend

Location: `backend/`

The backend is an independently buildable and deployable Python
application.

It implements identity, authentication, authorization,
tenant isolation, resource lifecycle operations, and auditability.

The backend must not depend on the SDK package.

### Integrations

Location: `integrations/`

External providers are implemented behind explicit interfaces.

Provider-specific behavior must not leak into domain logic.

The first planned payment integration is IntaSend. It is not a
foundational dependency of identity or authorization.

### Deployments

Location: `deployments/`

Deployment artifacts and operational configuration support
self-hosted, offline/on-premises, and optional managed-cloud
deployments.

The same application artifacts and API contracts should be used
across deployment models.

## Backend architecture layers

The backend uses five logical boundaries.

### API layer

Responsibilities:

- HTTP routing and versioning.
- Request and response validation.
- Authentication dependencies.
- Permission enforcement at operation boundaries.
- Request correlation.
- Mapping application outcomes to HTTP responses.

The API layer must not contain business rules or direct database
queries.

### Application layer

Responsibilities:

- Use-case orchestration.
- Transaction boundaries.
- Authorization orchestration.
- Idempotency coordination.
- Coordination of domain objects and infrastructure ports.

Application services must not depend on FastAPI request objects.

### Domain layer

Responsibilities:

- Agent identity and lifecycle invariants.
- Tenant ownership rules.
- Credential and permission concepts.
- Domain errors and value objects.
- Business rules independent of infrastructure.

The domain layer must remain independent of frameworks,
database libraries, and external providers.

### Infrastructure layer

Responsibilities:

- PostgreSQL persistence.
- SQLAlchemy models and repositories.
- Database transactions and connection management.
- API-key digest verification.
- Migration support.
- Logging and optional telemetry adapters.

Infrastructure implements interfaces required by the application
and domain layers.

### Bootstrap and operations

Responsibilities:

- Initial operator provisioning.
- Safe application initialization.
- Database migration commands.
- Operational diagnostics.
- Deployment-specific configuration.

Bootstrap privileges must not be available to ordinary API requests.

## Security architecture

Security is a foundational system property.

Kaukab follows:

- Deny-by-default authorization.
- Least privilege.
- Authentication on every protected request.
- Explicit permission checks.
- Server-derived tenant identity.
- Defense in depth.
- Safe error handling.
- Secret-free logs.
- Auditable security-sensitive operations.

Authentication establishes the identity and tenant context
associated with a credential.

Authorization determines whether that credential may perform
the requested operation.

These are separate responsibilities.

## Tenant isolation

The initial isolation model uses shared PostgreSQL databases
and shared tables.

Every tenant-owned record must carry a tenant identifier.

Tenant context is established from authenticated credentials,
never from untrusted request-body fields.

PostgreSQL Row-Level Security provides an additional isolation
boundary for tenant-owned records.

The runtime database role must not own tenant tables and must
not have the BYPASSRLS privilege.

Tenant context must be transaction-scoped and must not leak
between pooled database connections.

Cross-tenant access must be denied by default.

Stronger isolation options, including separate schemas or
databases, may be supported for Enterprise deployments.

## Persistence and transaction boundaries

PostgreSQL is the initial authoritative datastore.

SQLAlchemy 2.x provides database access and Alembic manages
schema migrations.

Operations involving resource creation and idempotency must
be atomic.

The database must enforce important invariants through
constraints in addition to application validation.

Migrations are executed as an explicit deployment operation.
The application must not automatically run schema migrations
during ordinary startup.

## Idempotency

Operations that support safe retries must implement idempotency
using durable database state.

For agent registration:

- Keys are scoped to tenant and operation.
- Request payloads are compared using a deterministic digest.
- A unique database constraint prevents duplicate processing.
- Resource creation and the stored idempotency outcome commit
  in the same transaction.
- Identical retries return the original outcome.
- Reuse with a different payload returns HTTP 409.
- Concurrent requests must not create duplicate resources.

## Configuration and deployment portability

Configuration is supplied through validated environment settings
or supported deployment-specific secret mechanisms.

Secrets must never be committed to source control.

The core backend must not require Kaukab-operated cloud services.

Optional telemetry, external messaging, and provider integrations
must be replaceable and must not prevent self-hosted operation
when they are unavailable.

## Testing strategy

Testing is organized into:

- Domain and application unit tests.
- API tests.
- PostgreSQL integration tests.
- OpenAPI contract tests.
- Authentication and authorization security tests.
- Tenant-isolation tests.
- Concurrency and idempotency tests.
- Deployment and operational tests.

Security-critical database behavior must be tested against
PostgreSQL, not inferred from SQLite behavior.

## Architecture decision records

Significant architectural decisions are recorded as ADRs
in `docs/architecture/decisions/`.

Each ADR should document:

- Context.
- Decision.
- Alternatives considered.
- Consequences and trade-offs.
- Security and operational implications.
- Conditions that would justify revisiting the decision.

## Current architecture decision

See [ADR-001: Backend Architecture](decisions/ADR-001-backend-architecture.md).
