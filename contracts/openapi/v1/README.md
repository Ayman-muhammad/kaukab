# Kaukab OpenAPI v1 Contract

This directory contains the canonical OpenAPI 3.1 contract for
Kaukab's version 1 public REST API.

The `openapi.yaml` file is the entry point. It composes API
operations, reusable schemas, request parameters, response
headers, and security definitions through external references.

## Directory structure

```text
v1/
├── README.md
├── openapi.yaml
├── headers/
│   └── retry-after.yaml
├── parameters/
│   └── idempotency.yaml
├── paths/
│   └── agents.yaml
├── schemas/
│   ├── agent.yaml
│   └── errors.yaml
└── security/
    └── authentication.yaml
```

## Contract organization

### openapi.yaml

The root OpenAPI document defines:

- OpenAPI specification version.
- API title and version.
- API description.
- Server definitions.
- Global security requirements.
- API tags.
- References to individual API operations.
- References to shared security schemes.

It should remain a composition document rather than becoming
a large file containing every endpoint and schema.

### paths/

Contains HTTP operations grouped by API domain.

Each path file describes:

- HTTP methods and operation identifiers.
- Request parameters.
- Request bodies.
- Responses and status codes.
- References to reusable schemas and headers.

For example, `paths/agents.yaml` defines agent registration.

### schemas/

Contains reusable request, response, and error schemas.

Schemas should be shared across operations whenever their
meaning and validation requirements are identical.

Schemas must explicitly constrain accepted data and reject
unexpected properties where appropriate.

### parameters/

Contains reusable OpenAPI parameter definitions.

For example, `parameters/idempotency.yaml` defines the
`Idempotency-Key` request header.

Idempotency requirements include:

- Keys scoped to the authenticated tenant and operation.
- Atomic persistence of the key and operation outcome.
- Identical retries returning the original result.
- Conflicting payloads returning HTTP 409.
- Concurrent requests not creating duplicate resources.

The contract describes required behavior; backend implementation
and integration tests must enforce it.

### headers/

Contains reusable HTTP response-header definitions.

For example, `headers/retry-after.yaml` defines the
`Retry-After` header used by rate-limited or temporarily
unavailable operations.

Shared headers should have consistent descriptions and schemas
across all operations.

### security/

Contains reusable API authentication and security definitions.

Authentication and authorization are separate concepts:

- Authentication establishes the identity and tenant context
  associated with a credential.
- Authorization determines whether that credential can perform
  a requested operation.

Tenant identity must be derived from authenticated credentials,
not trusted request-body fields.

## External reference conventions

External references are resolved relative to the file containing
the `$ref`.

Examples:

From `openapi.yaml`:

```yaml
$ref: "./paths/agents.yaml"
```

From `paths/agents.yaml`:

```yaml
$ref: "../schemas/agent.yaml#/AgentCreateRequest"
```

From `paths/agents.yaml`:

```yaml
$ref: "../parameters/idempotency.yaml#/IdempotencyKey"
```

From `paths/agents.yaml`:

```yaml
$ref: "../headers/retry-after.yaml#/RetryAfter"
```

From `paths/agents.yaml`:

```yaml
$ref: "../schemas/errors.yaml#/Error"
```

From `openapi.yaml`:

```yaml
$ref: "./security/authentication.yaml#/BearerAuthentication"
```

Reference paths and component names must match the actual
repository structure.

## Contract design principles

1. The OpenAPI document is the canonical public REST API contract.
2. API contracts are independent of backend implementation details.
3. Request and response schemas must be explicit and restrictive.
4. Tenant ownership must be derived from authenticated credentials.
5. Authorization must be enforced by the server for every protected operation.
6. Security-sensitive operations must document authentication
   and authorization requirements.
7. Error responses must not disclose internal implementation
   details or sensitive information.
8. Idempotency requirements must be documented for operations
   that support safe retries.
9. Breaking API changes must follow an explicit versioning strategy.
10. SDKs and backend implementations must conform to the published contract.
11. Reusable parameters and headers should have one canonical definition.
12. External references must resolve and be validated before changes
    are accepted.

## Validation

Validate the complete OpenAPI document, including external references,
before accepting contract changes.

Current local validation command:

```bash
openapi-spec-validator contracts/openapi/v1/openapi.yaml
```

Validation should detect:

- Invalid YAML.
- Invalid OpenAPI structure.
- Missing referenced files.
- Invalid JSON Pointers.
- Duplicate operation identifiers.
- Incompatible request and response schemas.
- Invalid security scheme references.

Structural validation is not a substitute for backend contract tests.
The implementation must also be tested against the documented
request, response, authentication, authorization, and error behavior.

Contract validation should eventually run in CI whenever files
under `contracts/openapi/` change.

## Future expansion

Potential future API domains include:

- Credentials and API key lifecycle.
- Permissions and authorization decisions.
- Tenant management.
- Policy management.
- Human approvals.
- Audit events.

Only introduce an endpoint when its behavior, authorization
requirements, request schema, and response contract have been
properly designed.

Do not add placeholder endpoints or schemas merely to anticipate
future functionality.
