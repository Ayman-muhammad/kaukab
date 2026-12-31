"""Exceptions raised by the Kaukab Python SDK."""

from __future__ import annotations


class KaukabError(Exception):
    """Base exception for Kaukab SDK errors."""


class KaukabConfigurationError(KaukabError):
    """Raised when the SDK client configuration is invalid."""


class KaukabConnectionError(KaukabError):
    """Raised when the SDK cannot connect to the Kaukab API."""


class KaukabTimeoutError(KaukabConnectionError):
    """Raised when a request exceeds its configured timeout."""


class KaukabResponseError(KaukabError):
    """Raised when the API returns an invalid or unexpected response."""


class KaukabAPIError(KaukabError):
    """Raised when the Kaukab API returns a non-success HTTP response."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        request_id: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.request_id = request_id

        super().__init__(f"Kaukab API error {status_code}: {code}: {message}")
