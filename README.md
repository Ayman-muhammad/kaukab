# Kaukab

Kaukab is an agent identity and authorization platform for software agents.

It provides the foundation for applications to register agents, define permissions and policies, enforce spending limits, request human approval for sensitive actions, and maintain auditable records of authorization decisions.

Kaukab is designed to be provider-neutral. It owns identity and authorization decisions; external payment and execution providers are integrations rather than sources of identity or policy authority.

## Project status

**Early development.** The repository currently establishes the Python SDK package and its quality checks. The public API, authorization engine, approval workflows, and provider integrations are not yet implemented.

## Planned components

- **Python SDK:** a typed client for applications integrating with Kaukab.
- **REST API:** the service boundary for identity, authorization, policy, and audit operations.
- **Identity and authorization:** agent registration, permissions, policy evaluation, and spending controls.
- **Human approvals:** explicit approval workflows for actions requiring human oversight.
- **Auditability:** durable records of authorization decisions and relevant actions.
- **Provider integrations:** replaceable execution integrations, beginning with IntaSend.

## Development

Requirements:

- Python 3.11 or newer
- Git

Create and activate a virtual environment, then install the development dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

On Windows Git Bash, the activation command above is also:

```bash
source .venv/Scripts/activate
```

Run the quality checks:

```bash
ruff check .
ruff format --check .
pytest
python -m build
python -m twine check dist/*
```

## Design principles

- Kaukab owns agent identity and authorization decisions.
- Integrations must not become foundational dependencies of the identity or policy model.
- Authorization decisions must be explicit, explainable, and auditable.
- Sensitive actions should support policy-driven human approval.
- Security boundaries and tenant isolation must be designed into the platform, not added later.

## License

MIT. See [LICENSE](LICENSE).
