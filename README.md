# Kaukab

Kaukab is an agent identity and authorization platform for software agents.

It provides the foundation for applications to register agents, define permissions and policies, enforce spending limits, request human approval for sensitive actions, and maintain auditable records of authorization decisions.

Kaukab is provider-neutral. It owns agent identity and authorization decisions; external payment and execution providers are replaceable integrations rather than sources of identity or policy authority.

## Project status

**Early development.**

The repository currently establishes the monorepo structure and independent Python SDK package foundation. The public API, authorization engine, approval workflows, and provider integrations are planned but not yet implemented.

## Repository structure

```text
kaukab/
├── sdk/
│   └── python/          # Independently buildable Python SDK
├── contracts/
│   └── openapi/         # Public API contracts
├── integrations/
│   └── intasend/        # Initial payment provider integration
├── deployments/
│   ├── docker/
│   └── self-hosted/
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── sdk/
│   └── operations/
├── tests/
│   ├── contract/
│   └── integration/
└── .github/
    └── workflows/
```

The backend will be introduced as a separate deployable component when its implementation milestone begins.

## Planned components

- **Python SDK:** independently installable client library.
- **REST API:** versioned service boundary for identity, authorization, policy, and audit operations.
- **Identity and authorization:** agent registration, permissions, policy evaluation, and spending controls.
- **Human approvals:** explicit approval workflows for sensitive actions.
- **Auditability:** durable records of authorization decisions and relevant actions.
- **Provider integrations:** replaceable execution integrations, beginning with IntaSend.
- **Deployment options:** self-hosted and offline/on-premises deployments, with optional managed cloud.

## SDK development

Requirements:

- Python 3.11 or newer
- Git

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e "sdk/python[dev]"
```

On Windows Git Bash, activate the environment with:

```bash
source .venv/Scripts/activate
```

Run SDK checks:

```bash
cd sdk/python

ruff check src tests
ruff format --check src tests
pytest
python -m build
python -m twine check dist/*
```

## Design principles

- Kaukab owns agent identity and authorization decisions.
- The SDK and backend are independently buildable and versionable.
- The SDK communicates with the backend through a public, versioned API.
- Integrations must not become foundational dependencies of identity or policy.
- Authorization decisions must be explicit, explainable, and auditable.
- Sensitive actions should support policy-driven human approval.
- Tenant isolation and security boundaries must be designed into the platform.
- Self-hosted deployments must not require Kaukab-operated cloud services.

## License

MIT. See [LICENSE](LICENSE).
