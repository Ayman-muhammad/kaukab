"""Unit tests for Kaukab agent resource operations."""

from datetime import UTC, datetime
from uuid import UUID

import httpx
import pytest

from kaukab import (
    AgentStatus,
    Kaukab,
    KaukabAPIError,
    KaukabResponseError,
)

AGENT_RESPONSE = {
    "id": "019b7e30-6f44-7000-8000-000000000001",
    "name": "research-agent",
    "description": "An agent for research tasks",
    "status": "active",
    "created_at": "2026-12-30T15:00:00Z",
}

VALID_API_KEY = "kab_live_test-id.test-secret"
VALID_IDEMPOTENCY_KEY = "test-idempotency-key-0001"


def make_client(
    handler: httpx.MockTransport | httpx.BaseTransport,
) -> Kaukab:
    """Create a client backed by a mock transport."""

    return Kaukab(
        base_url="https://api.example.com",
        api_key=VALID_API_KEY,
        transport=handler,
    )


def test_create_agent_sends_authenticated_idempotent_request() -> None:
    """Agent registration sends the expected authenticated request."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        agent = client.agents.create(
            name="research-agent",
            description="An agent for research tasks",
            idempotency_key=VALID_IDEMPOTENCY_KEY,
        )

    assert agent.id == UUID(AGENT_RESPONSE["id"])
    assert agent.name == "research-agent"
    assert agent.description == "An agent for research tasks"
    assert agent.status is AgentStatus.ACTIVE
    assert agent.created_at == datetime(
        2026,
        12,
        30,
        15,
        0,
        tzinfo=UTC,
    )

    assert len(requests) == 1

    request = requests[0]

    assert request.method == "POST"
    assert request.url.path == "/v1/agents"
    assert request.headers["Authorization"] == f"Bearer {VALID_API_KEY}"
    assert request.headers["Idempotency-Key"] == VALID_IDEMPOTENCY_KEY

    assert request.read() == (
        b'{"name":"research-agent","description":"An agent for research tasks"}'
    )


def test_create_agent_generates_idempotency_key() -> None:
    """The SDK generates a sufficiently long random idempotency key."""

    captured_headers: list[httpx.Headers] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_headers.append(request.headers)

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        client.agents.create(name="research-agent")

    assert len(captured_headers) == 1

    generated_key = captured_headers[0]["Idempotency-Key"]

    assert len(generated_key) >= 16
    assert all(
        character.isascii() and (character.isalnum() or character in "._~-")
        for character in generated_key
    )


def test_create_agent_generates_different_keys_for_new_operations() -> None:
    """Separate operations receive separate generated idempotency keys."""

    captured_keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_keys.append(request.headers["Idempotency-Key"])

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        client.agents.create(name="research-agent")
        client.agents.create(name="research-agent")

    assert len(captured_keys) == 2
    assert captured_keys[0] != captured_keys[1]


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "name cannot be empty"),
        ("   ", "name cannot be empty"),
        ("\t", "name cannot be empty"),
        (" research-agent", "surrounding whitespace"),
        ("research-agent ", "surrounding whitespace"),
        ("a" * 101, "100 characters"),
        ("research\x00agent", "control characters"),
        ("research\nagent", "control characters"),
    ],
)
def test_create_agent_rejects_invalid_name(
    name: str,
    message: str,
) -> None:
    """Invalid names are rejected before a network request is made."""

    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError, match=message):
            client.agents.create(name=name)

    assert request_count == 0


@pytest.mark.parametrize(
    "name",
    [
        "research-agent",
        "Research Agent",
        "agent-研究",
        "agent_123",
        "agent.v2",
    ],
)
def test_create_agent_accepts_valid_names(name: str) -> None:
    """Valid Unicode and punctuation in names are supported."""

    def handler(request: httpx.Request) -> httpx.Response:
        response = {
            **AGENT_RESPONSE,
            "name": name,
        }

        return httpx.Response(201, json=response, request=request)

    with make_client(httpx.MockTransport(handler)) as client:
        agent = client.agents.create(name=name)

    assert agent.name == name


@pytest.mark.parametrize(
    "description",
    [
        None,
        "",
        "A research agent",
        "Unicode description: 研究",
        "x" * 1000,
    ],
)
def test_create_agent_accepts_valid_descriptions(
    description: str | None,
) -> None:
    """Valid optional descriptions are preserved."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json={
                **AGENT_RESPONSE,
                "description": description,
            },
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        agent = client.agents.create(
            name="research-agent",
            description=description,
        )

    assert agent.description == description


@pytest.mark.parametrize(
    "description",
    [
        "\x00",
        "description\x00text",
        "Line one\nLine two",
        "Line one\rLine two",
        "description\twith-tab",
        "description\x7ftext",
    ],
)
def test_create_agent_rejects_description_control_characters(
    description: str,
) -> None:
    """Control characters in descriptions are rejected before network I/O."""

    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError, match="description.*control characters"):
            client.agents.create(
                name="research-agent",
                description=description,
            )

    assert request_count == 0


def test_create_agent_rejects_non_string_description() -> None:
    """Description values must be strings or None."""

    with make_client(
        httpx.MockTransport(
            lambda request: httpx.Response(
                201,
                json=AGENT_RESPONSE,
                request=request,
            )
        )
    ) as client:
        with pytest.raises(ValueError, match="description"):
            client.agents.create(
                name="research-agent",
                description=123,  # type: ignore[arg-type]
            )


def test_create_agent_rejects_description_over_limit() -> None:
    """Descriptions longer than the contract limit are rejected."""

    with make_client(
        httpx.MockTransport(
            lambda request: httpx.Response(
                201,
                json=AGENT_RESPONSE,
                request=request,
            )
        )
    ) as client:
        with pytest.raises(ValueError, match="1000 characters"):
            client.agents.create(
                name="research-agent",
                description="x" * 1001,
            )


@pytest.mark.parametrize(
    "idempotency_key",
    [
        "",
        "short",
        "contains whitespace ",
        "contains spaces inside",
        "contains\nnewline123",
        "contains\x00nullbyte",
        "x" * 256,
        "unicode-研究-key-123",
    ],
)
def test_create_agent_rejects_invalid_idempotency_key(
    idempotency_key: str,
) -> None:
    """Invalid idempotency keys never reach the HTTP transport."""

    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError, match="idempotency_key"):
            client.agents.create(
                name="research-agent",
                idempotency_key=idempotency_key,
            )

    assert request_count == 0


@pytest.mark.parametrize(
    "idempotency_key",
    [
        "1234567890123456",
        "test-idempotency-key-0001",
        "valid_key.with~symbols-123",
        "x" * 255,
    ],
)
def test_create_agent_accepts_valid_idempotency_keys(
    idempotency_key: str,
) -> None:
    """Supported idempotency key values are transmitted unchanged."""

    captured_keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_keys.append(request.headers["Idempotency-Key"])

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        client.agents.create(
            name="research-agent",
            idempotency_key=idempotency_key,
        )

    assert captured_keys == [idempotency_key]


def test_create_agent_does_not_send_tenant_identifier() -> None:
    """Tenant ownership must be derived from authenticated credentials."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        return httpx.Response(
            201,
            json=AGENT_RESPONSE,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        client.agents.create(name="research-agent")

    payload = requests[0].read().decode()

    assert "tenant_id" not in payload
    assert "agent_id" not in payload


def test_api_error_preserves_safe_structured_fields() -> None:
    """Structured API errors expose their documented fields."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={
                "error": {
                    "code": "invalid_api_key",
                    "message": "The API key is invalid.",
                    "request_id": "req_test_123",
                }
            },
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(KaukabAPIError) as captured:
            client.agents.create(name="research-agent")

    assert captured.value.status_code == 401
    assert captured.value.code == "invalid_api_key"
    assert captured.value.request_id == "req_test_123"


def test_agent_response_rejects_unexpected_fields() -> None:
    """Unexpected response fields are rejected by the strict model."""

    invalid_response = {
        **AGENT_RESPONSE,
        "tenant_id": "unexpected-tenant",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json=invalid_response,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(KaukabResponseError):
            client.agents.create(name="research-agent")


@pytest.mark.parametrize(
    "invalid_response",
    [
        {},
        {"id": "not-a-uuid"},
        {**AGENT_RESPONSE, "status": "unknown"},
        {**AGENT_RESPONSE, "created_at": "not-a-date"},
        {**AGENT_RESPONSE, "name": 123},
        {**AGENT_RESPONSE, "description": 123},
    ],
)
def test_agent_response_rejects_invalid_fields(
    invalid_response: dict[str, object],
) -> None:
    """Malformed response fields never produce an Agent instance."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json=invalid_response,
            request=request,
        )

    with make_client(httpx.MockTransport(handler)) as client:
        with pytest.raises(KaukabResponseError):
            client.agents.create(name="research-agent")
