# Kaukab Python SDK

The official Python SDK for [Kaukab](https://github.com/Ayman-muhammad/kaukab), an agent identity and authorization platform.

The SDK provides a typed Python interface for applications integrating with Kaukab. It communicates with the Kaukab service through its versioned REST API. It does not import or depend on backend implementation code.

## Project status

**Early development.**

The Python SDK has an independent package structure and an initial agent-registration capability.

The current SDK supports:

- Configuring a Kaukab service endpoint and tenant-scoped API key.
- Registering an agent through `POST /v1/agents`.
- Supplying an optional agent description.
- Supplying an idempotency key to make retries safe.
- Receiving a validated, typed `Agent` response.
- Handling connection, timeout, response, and API errors.

The backend service and additional API capabilities are being developed separately. The SDK's current tests do not imply that a publicly accessible Kaukab service is available.

## Requirements

- Python 3.11 or newer.
- A Kaukab service endpoint for live API operations.
- A valid tenant-scoped API key with the `agents:write` permission for agent registration.

## Installation

The package is not yet published to PyPI. Do not install it using a public PyPI package name.

From the monorepo root, install the SDK in editable development mode:

```bash
python -m pip install -e "sdk/python[dev]"