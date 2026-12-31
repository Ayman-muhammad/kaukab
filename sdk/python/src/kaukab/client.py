"""Secure synchronous HTTP client for the Kaukab API.

This module owns HTTP transport configuration, authentication headers,
request execution, and conversion of HTTP failures into SDK exceptions.

The client deliberately:
- Requires TLS verification for HTTPS connections.
- Allows unencrypted HTTP only for loopback development addresses.
- Disables automatic redirects to avoid forwarding credentials.
- Never includes response bodies or credentials in connection exceptions.
- Validates configuration before creating the HTTP client.
"""

from __future__ import annotations

import math
import re
from urllib.parse import urlsplit

import httpx

from kaukab.errors import (
    KaukabAPIError,
    KaukabConfigurationError,
    KaukabConnectionError,
    KaukabResponseError,
    KaukabTimeoutError,
)
from kaukab.resources.agents import AgentsResource

# Request identifiers are diagnostic metadata, not credentials.
# Restrict their characters and length before exposing them to callers.
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")

# API error codes are machine-readable identifiers.
_SAFE_ERROR_CODE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")

# Control characters should never appear in public diagnostic messages.
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def _validate_base_url(base_url: str) -> str:
    """Validate and normalize the API base URL.

    HTTPS is mandatory for non-local hosts. HTTP is allowed only for
    localhost and loopback IP addresses during local development.

    URL credentials, query strings, fragments, malformed ports, and
    surrounding whitespace are rejected.
    """

    if not isinstance(base_url, str) or not base_url:
        raise KaukabConfigurationError("base_url must be a non-empty string.")

    # Do not silently modify a URL. Rejecting surrounding whitespace
    # makes configuration mistakes visible to the caller.
    if base_url != base_url.strip():
        raise KaukabConfigurationError("base_url must not contain surrounding whitespace.")

    try:
        parsed = urlsplit(base_url)

        # Accessing .port performs validation and can raise ValueError
        # for malformed or out-of-range port values.
        _ = parsed.port

        hostname = parsed.hostname

    except ValueError as exc:
        raise KaukabConfigurationError("base_url is malformed.") from exc

    if parsed.scheme not in {"https", "http"}:
        raise KaukabConfigurationError("base_url must use HTTPS, except for local development.")

    if not hostname:
        raise KaukabConfigurationError("base_url must include a valid hostname.")

    if parsed.username is not None or parsed.password is not None:
        raise KaukabConfigurationError("Credentials must not be embedded in base_url.")

    if parsed.query or parsed.fragment:
        raise KaukabConfigurationError("base_url must not contain a query string or fragment.")

    # HTTP is restricted to loopback addresses. Private network
    # addresses are intentionally not accepted because they may
    # represent remote services on an untrusted network.
    if parsed.scheme == "http":
        allowed_local_hosts = {
            "localhost",
            "127.0.0.1",
            "::1",
        }

        if hostname.lower() not in allowed_local_hosts:
            raise KaukabConfigurationError(
                "Unencrypted HTTP is permitted only for local development."
            )

    # Preserve any path prefix so deployments behind a reverse proxy
    # can expose the API under a subpath.
    return base_url.rstrip("/") + "/"


def _validate_api_key(api_key: str) -> str:
    """Validate an API key without modifying the supplied credential."""

    if not isinstance(api_key, str) or not api_key:
        raise KaukabConfigurationError("api_key must be a non-empty string.")

    if api_key != api_key.strip():
        raise KaukabConfigurationError("api_key must not contain surrounding whitespace.")

    # HTTP header values must not contain control characters.
    if _CONTROL_CHARACTERS.search(api_key):
        raise KaukabConfigurationError("api_key contains invalid characters.")

    return api_key


def _validate_timeout(timeout: float) -> float:
    """Validate the HTTP timeout.

    Boolean values are explicitly rejected because bool is a subclass
    of int in Python. NaN and infinity are rejected because they do not
    represent useful finite request timeouts.
    """

    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise KaukabConfigurationError("timeout must be a finite positive number.")

    if not math.isfinite(timeout) or timeout <= 0:
        raise KaukabConfigurationError("timeout must be a finite positive number.")

    return float(timeout)


class Kaukab:
    """Synchronous client for the versioned Kaukab REST API.

    Example:
        with Kaukab(
            base_url="https://api.example.com",
            api_key="kab_live_key-id.secret",
        ) as client:
            agent = client.agents.create(name="research-agent")

    The optional transport parameter is primarily intended for testing
    with httpx.MockTransport. A custom transport is caller-controlled
    and may bypass the normal network and TLS behavior of httpx.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        timeout: float = 10.0,
        verify_tls: bool = True,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        # Validate all user-controlled configuration before creating
        # the underlying HTTP client.
        validated_api_key = _validate_api_key(api_key)
        validated_timeout = _validate_timeout(timeout)
        normalized_base_url = _validate_base_url(base_url)

        # TLS verification is mandatory. This argument remains explicit
        # so callers cannot accidentally assume that disabling it works.
        if verify_tls is not True:
            raise KaukabConfigurationError("TLS certificate verification cannot be disabled.")

        # Automatic redirects are disabled. This prevents the HTTP
        # client from automatically forwarding authentication headers
        # to a different destination after a redirect response.
        self._http = httpx.Client(
            base_url=normalized_base_url,
            headers={
                "Authorization": f"Bearer {validated_api_key}",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "kaukab-python/0.1.0",
            },
            timeout=httpx.Timeout(validated_timeout),
            verify=True,
            follow_redirects=False,
            transport=transport,
        )

        # Resource objects use the client's internal request method.
        # This keeps transport and error handling centralized.
        self.agents = AgentsResource(self._request)

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> object:
        """Execute an API request and interpret its response.

        Only HTTPX transport exceptions are translated here. SDK
        validation and response parsing errors remain distinct.
        """

        try:
            response = self._http.request(
                method,
                path,
                json=json,
                headers=headers,
            )

        except httpx.TimeoutException as exc:
            raise KaukabTimeoutError("The request to Kaukab timed out.") from exc

        except httpx.RequestError as exc:
            raise KaukabConnectionError("Unable to connect to the Kaukab API.") from exc

        # All non-2xx responses are represented by a structured SDK
        # exception. The raw response body is never included.
        if not 200 <= response.status_code < 300:
            raise self._make_api_error(response)

        try:
            return response.json()

        except ValueError as exc:
            raise KaukabResponseError("The Kaukab API returned invalid JSON.") from exc

    @staticmethod
    def _make_api_error(response: httpx.Response) -> KaukabAPIError:
        """Create a bounded and sanitized API exception.

        The response body is untrusted input. Only explicitly recognized
        fields are copied into the exception, with strict length and
        character validation for machine-readable identifiers.
        """

        code = "http_error"
        message = "The Kaukab API request failed."

        # Prefer a valid request ID from the response header.
        request_id = _validate_request_id(response.headers.get("X-Request-ID"))

        try:
            payload = response.json()

            error = payload.get("error") if isinstance(payload, dict) else None

            if isinstance(error, dict):
                candidate_code = error.get("code")
                candidate_message = error.get("message")
                candidate_request_id = error.get("request_id")

                if isinstance(candidate_code, str) and _SAFE_ERROR_CODE.fullmatch(candidate_code):
                    code = candidate_code

                if isinstance(candidate_message, str):
                    # Bound the message and remove control characters
                    # before exposing it in an exception.
                    sanitized_message = _CONTROL_CHARACTERS.sub(
                        " ",
                        candidate_message[:500],
                    ).strip()

                    if sanitized_message:
                        message = sanitized_message

                # A valid structured request ID takes precedence over
                # the response header when the body provides one.
                body_request_id = _validate_request_id(candidate_request_id)

                if body_request_id is not None:
                    request_id = body_request_id

        except ValueError:
            # Invalid error JSON should not hide the original HTTP
            # status code. The generic error values remain in place.
            pass

        return KaukabAPIError(
            status_code=response.status_code,
            code=code,
            message=message,
            request_id=request_id,
        )

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""

        self._http.close()

    def __enter__(self) -> Kaukab:
        """Return the client for context-manager usage."""

        return self

    def __exit__(self, *_: object) -> None:
        """Close the HTTP connection pool when leaving a context."""

        self.close()


def _validate_request_id(value: object) -> str | None:
    """Return a safe request ID or None for invalid input."""

    if not isinstance(value, str):
        return None

    if not _SAFE_REQUEST_ID.fullmatch(value):
        return None

    return value
