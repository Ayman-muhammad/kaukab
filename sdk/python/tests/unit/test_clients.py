"""Unit tests for Kaukab HTTP client configuration and behavior."""

import httpx
import pytest

from kaukab import (
    Kaukab,
    KaukabAPIError,
    KaukabConfigurationError,
    KaukabConnectionError,
    KaukabResponseError,
    KaukabTimeoutError,
)

VALID_API_KEY = "kab_live_test-id.test-secret"
VALID_BASE_URL = "https://api.example.com"

AGENT_RESPONSE = {
    "id": "019b7e30-6f44-7000-8000-000000000001",
    "name": "research-agent",
    "description": None,
    "status": "active",
    "created_at": "2026-12-30T15:00:00Z",
}


class TrackingTransport(httpx.MockTransport):
    """Mock transport that records whether its resources were closed."""

    def __init__(self) -> None:
        super().__init__(
            lambda request: httpx.Response(
                200,
                json={},
                request=request,
            )
        )
        self.closed = False

    def close(self) -> None:
        """Record transport cleanup before delegating to HTTPX."""
        self.closed = True
        super().close()


@pytest.mark.parametrize(
    "base_url",
    [
        "",
        "ftp://api.example.com",
        "http://api.example.com",
        "https://user:password@api.example.com",
        "https://api.example.com?token=secret",
        "https://api.example.com#fragment",
        "https://api.example.com:invalid",
        "https://api.example.com:99999",
        "https://[invalid-ipv6",
    ],
)
def test_rejects_unsafe_base_urls(base_url: str) -> None:
    """Unsafe or malformed base URLs are rejected."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=base_url,
            api_key=VALID_API_KEY,
        )


@pytest.mark.parametrize(
    "base_url",
    [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://[::1]:8000",
    ],
)
def test_allows_local_http_development(base_url: str) -> None:
    """Plain HTTP is allowed for loopback development addresses."""

    client = Kaukab(
        base_url=base_url,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={},
                request=request,
            )
        ),
    )

    client.close()


def test_allows_https_base_url_with_path_prefix() -> None:
    """A valid HTTPS base URL may contain a deployment path prefix."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with Kaukab(
        base_url="https://api.example.com/platform",
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        client.agents.create(name="research-agent")

    assert requests[0].url.path == "/platform/v1/agents"


def test_normalizes_trailing_slash_in_base_url() -> None:
    """A trailing slash on a valid base URL is accepted and normalized."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with Kaukab(
        base_url="https://api.example.com/",
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        client.agents.create(name="research-agent")

    assert requests[0].url.path == "/v1/agents"


@pytest.mark.parametrize(
    "verify_tls",
    [
        False,
        None,
        0,
        1,
        "true",
    ],
)
def test_rejects_disabled_or_invalid_tls_verification(
    verify_tls: object,
) -> None:
    """TLS verification cannot be disabled or supplied as a non-boolean."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=VALID_BASE_URL,
            api_key=VALID_API_KEY,
            verify_tls=verify_tls,  # type: ignore[arg-type]
        )


def test_rejects_empty_api_key() -> None:
    """An empty API key is rejected during client initialization."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=VALID_BASE_URL,
            api_key="",
        )


@pytest.mark.parametrize(
    "api_key",
    [
        " leading-space",
        "trailing-space ",
        "embedded\nnewline",
        "embedded\x00null",
        "embedded\x7fdelete",
    ],
)
def test_rejects_api_keys_with_whitespace_or_control_characters(
    api_key: str,
) -> None:
    """API keys cannot contain unsafe whitespace or control characters."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=VALID_BASE_URL,
            api_key=api_key,
        )


@pytest.mark.parametrize(
    "timeout",
    [
        0,
        -1,
        -0.1,
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        "10",
        None,
    ],
)
def test_rejects_invalid_timeout_values(timeout: object) -> None:
    """Timeout values must be finite positive numbers, not booleans."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=VALID_BASE_URL,
            api_key=VALID_API_KEY,
            timeout=timeout,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize(
    "timeout",
    [
        0.1,
        1,
        5.0,
        30,
    ],
)
def test_accepts_valid_timeout_values(timeout: int | float) -> None:
    """Positive finite integer and floating-point timeouts are accepted."""

    client = Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        timeout=timeout,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={},
                request=request,
            )
        ),
    )

    client.close()


def test_rejects_api_key_with_surrounding_whitespace() -> None:
    """API key whitespace is rejected instead of silently stripped."""

    with pytest.raises(KaukabConfigurationError):
        Kaukab(
            base_url=VALID_BASE_URL,
            api_key=f" {VALID_API_KEY}",
        )


def test_context_manager_closes_transport() -> None:
    """Context-manager exit closes the supplied HTTP transport."""

    transport = TrackingTransport()

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=transport,
    ):
        assert transport.closed is False

    assert transport.closed is True


def test_http_error_is_mapped_to_kaukab_api_error() -> None:
    """HTTP error responses are converted into typed SDK exceptions."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={
                "error": {
                    "code": "permission_denied",
                    "message": "The operation is not permitted.",
                    "request_id": "req_permission_123",
                }
            },
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.status_code == 403
    assert captured.value.code == "permission_denied"
    assert captured.value.request_id == "req_permission_123"


def test_timeout_is_mapped_to_kaukab_timeout_error() -> None:
    """HTTP transport timeouts are exposed as a dedicated SDK exception."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout(
            "The upstream request timed out.",
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabTimeoutError):
            client.agents.create(name="research-agent")


def test_connection_error_is_mapped_to_kaukab_connection_error() -> None:
    """Network failures are exposed without leaking transport internals."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "Connection refused.",
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabConnectionError):
            client.agents.create(name="research-agent")


def test_success_response_with_invalid_json_raises_response_error() -> None:
    """Invalid JSON from a successful response is treated as a protocol error."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            content=b"not-valid-json",
            headers={"Content-Type": "application/json"},
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabResponseError):
            client.agents.create(name="research-agent")


def test_error_response_does_not_expose_unstructured_body() -> None:
    """Unstructured server error bodies are not copied into API exceptions."""

    sensitive_body = "internal-secret-diagnostic-information"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            500,
            content=sensitive_body.encode(),
            headers={"Content-Type": "text/plain"},
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.status_code == 500
    assert sensitive_body not in str(captured.value)


def test_error_response_uses_safe_request_id_header() -> None:
    """A valid request ID response header is available to the caller."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={
                "error": {
                    "code": "invalid_api_key",
                    "message": "The API key is invalid.",
                }
            },
            headers={"X-Request-ID": "req_header_123"},
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.request_id == "req_header_123"


def test_invalid_request_id_is_not_exposed() -> None:
    """Untrusted request IDs containing unsafe characters are discarded."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={
                "error": {
                    "code": "invalid_api_key",
                    "message": "The API key is invalid.",
                    "request_id": "req_test\ninjected",
                }
            },
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.request_id is None


def test_redirects_are_not_followed() -> None:
    """The client does not automatically follow HTTP redirects."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        return httpx.Response(
            307,
            headers={"Location": "https://other.example.com/redirected"},
            request=request,
        )

    with Kaukab(
        base_url=VALID_BASE_URL,
        api_key=VALID_API_KEY,
        transport=httpx.MockTransport(handler),
    ) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.status_code == 307
    assert len(requests) == 1
