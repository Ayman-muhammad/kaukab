# Kaukab Python SDK

The official Python SDK for Kaukab, an agent identity and authorization platform.

The SDK provides a typed Python interface for applications that integrate with Kaukab. It communicates with the Kaukab service through its versioned REST API and does not import backend implementation code.

## Project status

**Early development.**

The package currently establishes the independent SDK distribution and development foundation. The public client, API resources, authentication flows, and authorization operations will be introduced incrementally.

## Requirements

- Python 3.11 or newer
- A Kaukab service endpoint when using API functionality

## Installation

The package is not yet published to PyPI.

From the monorepo root, install it in editable development mode:

```bash
python -m pip install -e "sdk/python[dev]"
```

For SDK-only development, you can also enter the project directory:

```bash
cd sdk/python
python -m pip install -e ".[dev]"
```

## Development

Run these commands from `sdk/python`:

```bash
ruff check src tests
ruff format --check src tests
pytest
python -m build
python -m twine check dist/*
```

## Package structure

```text
sdk/python/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/
│   └── kaukab/
│       ├── __init__.py
│       ├── py.typed
│       ├── models/
│       └── resources/
├── tests/
│   ├── unit/
│   └── integration/
└── docs/
```

## Compatibility principles

- The SDK is independently installable and distributable.
- The SDK communicates with the backend through the public REST API.
- The SDK does not depend on backend internals.
- SDK and backend versions may evolve independently.
- API compatibility must be considered when introducing SDK functionality.

## License

MIT. See [LICENSE](LICENSE).
