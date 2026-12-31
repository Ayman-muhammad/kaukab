# Kaukab Python SDK

The official Python SDK for Kaukab agent identity and authorization
infrastructure.

## Status

Early development. The SDK currently supports the initial agent
registration operation against the Kaukab API v1 contract.

The backend implementation is being developed separately.

## Requirements

- Python 3.11+
- Kaukab API v1
- A valid tenant-scoped Kaukab API key

## Installation

From the repository root:

```bash
python -m pip install -e "sdk/python[dev]"