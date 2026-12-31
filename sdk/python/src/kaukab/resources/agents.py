"""Agent resource operations for the Kaukab API.

This module contains the public operations for agent registration.

It deliberately does not manage authentication or HTTP transport.
Those responsibilities belong to the central Kaukab client.
"""

from __future__ import annotations

import re
import secrets
from collections.abc import Callable
from typing import Any

from kaukab.errors import KaukabResponseError
from kaukab.models import Agent

# Idempotency keys are sent as HTTP header values.
# This character set supports SDK-generated URL-safe random keys
# and caller-generated identifiers without accepting whitespace or
# control characters.
_IDEMPOTENCY_KEY_PATTERN = re.compile(r"^[A-Za-z0-9._~-]{16,255}$")

# Agent names and descriptions are human-readable values.
# Reject control characters while permitting normal Unicode letters,
# punctuation, and printable whitespace-free text.
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def _validate_name(name: str) -> str:
    """Validate an agent name without silently modifying it."""

    if not isinstance(name, str):
        raise ValueError("name must be a string.")

    # Check whitespace-only input before surrounding whitespace.
    # This ensures "   " produces the correct empty-name error.
    if not name.strip():
        raise ValueError("name cannot be empty.")

    # Reject padded names instead of silently changing caller input.
    if name != name.strip():
        raise ValueError("name must not contain surrounding whitespace.")

    if len(name) > 100:
        raise ValueError("name cannot exceed 100 characters.")

    if _CONTROL_CHARACTERS.search(name):
        raise ValueError("name contains invalid control characters.")

    return name


def _validate_description(description: str | None) -> str | None:
    """Validate an optional agent description.

    The API contract prohibits control characters in descriptions.
    Reject them locally so invalid requests fail before network I/O.
    """

    if description is None:
        return None

    if not isinstance(description, str):
        raise ValueError("description must be a string or None.")

    if len(description) > 1000:
        raise ValueError("description cannot exceed 1000 characters.")

    if _CONTROL_CHARACTERS.search(description):
        raise ValueError("description contains invalid control characters.")

    return description


def _validate_idempotency_key(idempotency_key: str) -> str:
    """Validate a caller-provided idempotency key.

    Keys must be between 16 and 255 characters and use the supported
    printable character set. This prevents whitespace and control
    characters from entering HTTP headers.
    """

    if not isinstance(idempotency_key, str) or not _IDEMPOTENCY_KEY_PATTERN.fullmatch(
        idempotency_key
    ):
        raise ValueError("idempotency_key must contain between 16 and 255 URL-safe characters.")

    return idempotency_key


class AgentsResource:
    """Operations for registering and managing Kaukab agents.

    Instances are created by the public Kaukab client. Applications
    should normally access this resource through ``client.agents``.
    """

    def __init__(
        self,
        request: Callable[..., object],
    ) -> None:
        self._request = request

    def create(
        self,
        *,
        name: str,
        description: str | None = None,
        idempotency_key: str | None = None,
    ) -> Agent:
        """Register an agent under the authenticated tenant.

        Tenant ownership is derived by the Kaukab service from the
        authenticated API key. This operation never accepts a tenant
        identifier from the caller.

        Args:
            name:
                Human-readable agent name. Must contain between 1 and
                100 characters and must not have surrounding whitespace.

            description:
                Optional agent description, limited to 1000 characters.
                Control characters are not permitted.

            idempotency_key:
                Optional caller-provided idempotency key. If omitted,
                a cryptographically random URL-safe key is generated.

                Applications should reuse the same caller-provided key
                when retrying an operation whose previous outcome is
                unknown. Generating a new key represents a new request.

        Returns:
            A typed Agent instance returned by the Kaukab API.

        Raises:
            ValueError:
                If a supplied argument is invalid.

            KaukabAPIError:
                If the Kaukab API rejects the request.

            KaukabConnectionError:
                If the API cannot be reached.

            KaukabResponseError:
                If the API returns an invalid response.
        """

        # Validate all caller input before making a network request.
        validated_name = _validate_name(name)
        validated_description = _validate_description(description)

        if idempotency_key is None:
            # token_urlsafe uses a cryptographically secure random
            # source and generates a URL-safe value suitable for an
            # HTTP header.
            validated_idempotency_key = secrets.token_urlsafe(32)
        else:
            validated_idempotency_key = _validate_idempotency_key(idempotency_key)

        # The request schema is deliberately explicit. Tenant identity,
        # agent ID, status, and creation timestamp are server-owned.
        payload: dict[str, Any] = {
            "name": validated_name,
            "description": validated_description,
        }

        response = self._request(
            "POST",
            "v1/agents",
            json=payload,
            headers={
                "Idempotency-Key": validated_idempotency_key,
            },
        )

        # Treat the API response as untrusted input. The Agent model
        # validates its structure and field types before construction.
        try:
            return Agent.from_dict(response)

        except (TypeError, ValueError) as exc:
            raise KaukabResponseError("The Kaukab API returned an invalid agent response.") from exc
