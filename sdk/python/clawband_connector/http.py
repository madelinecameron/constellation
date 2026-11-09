"""HTTP client for connector adapters.

Wraps requests.Session with structured ExecutionError mapping, Retry-After
honoring, and exponential backoff. Adapters should use this instead of
hand-rolling retry/error logic.
"""

import logging
import random
import time
from typing import Any, Optional
from urllib.parse import quote

import requests

from .errors import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_BASE = 0.5  # seconds
DEFAULT_BACKOFF_MAX = 30.0  # seconds


class HTTPClient:
    """Thin wrapper around requests.Session with structured error mapping.

    Status code mapping (after retries are exhausted):
        401, 403       -> INVALID_TOKEN
        404            -> NOT_FOUND
        429            -> RATE_LIMITED (retryable=True)
        4xx (other)    -> BAD_REQUEST
        5xx            -> UPSTREAM_ERROR (retryable=True)
        network errors -> UPSTREAM_ERROR (retryable=True)

    429 and 5xx are retried up to ``max_retries`` times. Retry-After header is
    honored when present; otherwise exponential backoff with jitter is used.

    Subclass to customize ``_classify_response`` for provider-specific error
    bodies (e.g. Plaid's ``error_code`` field that distinguishes
    INVALID_ACCESS_TOKEN from other 400s).
    """

    def __init__(
        self,
        base_url: str = "",
        session: Optional[requests.Session] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_base: float = DEFAULT_BACKOFF_BASE,
        backoff_max: float = DEFAULT_BACKOFF_MAX,
        default_headers: Optional[dict] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.default_headers = default_headers or {}

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        kwargs.setdefault("timeout", self.timeout)

        # Caller can pass extra_ok_statuses to treat non-2xx responses as success
        # (e.g. 308 Resume Incomplete during Google Drive resumable uploads).
        extra_ok = set(kwargs.pop("extra_ok_statuses", None) or ())

        headers = dict(self.default_headers)
        headers.update(kwargs.pop("headers", {}) or {})
        if headers:
            kwargs["headers"] = headers

        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.request(method, url, **kwargs)
            except (requests.ConnectionError, requests.Timeout) as e:
                if attempt < self.max_retries:
                    self._sleep(self._backoff_delay(attempt))
                    continue
                raise ExecutionError(
                    UPSTREAM_ERROR, f"network error: {e}", retryable=True
                ) from e

            outcome = self._classify_response(resp, extra_ok)
            if outcome == _RETRY:
                if attempt < self.max_retries:
                    self._sleep(self._delay_for_response(resp, attempt))
                    continue
                # Fall through to raise the appropriate error below.
                if resp.status_code == 429:
                    raise ExecutionError(
                        RATE_LIMITED, "rate limit exceeded", retryable=True
                    )
                raise ExecutionError(
                    UPSTREAM_ERROR,
                    f"upstream {resp.status_code}: {_truncate(resp.text)}",
                    retryable=True,
                )
            if outcome is None:
                return resp
            raise outcome

        # Unreachable; the loop always returns or raises.
        raise ExecutionError(UPSTREAM_ERROR, "request loop exited unexpectedly")

    def _classify_response(
        self, resp: requests.Response, extra_ok: Optional[set] = None
    ):
        """Return an ExecutionError to raise, ``_RETRY`` to retry, or None to return."""
        code = resp.status_code
        if 200 <= code < 300:
            return None
        if extra_ok and code in extra_ok:
            return None
        if code == 429 or 500 <= code < 600:
            return _RETRY
        if code == 401 or code == 403:
            return ExecutionError(INVALID_TOKEN, _error_message(resp, "unauthorized"))
        if code == 404:
            return ExecutionError(NOT_FOUND, _error_message(resp, "not found"))
        if 400 <= code < 500:
            return ExecutionError(
                BAD_REQUEST, f"bad request {code}: {_truncate(resp.text)}"
            )
        return ExecutionError(
            UPSTREAM_ERROR, f"unexpected status {code}: {_truncate(resp.text)}"
        )

    def _delay_for_response(self, resp: requests.Response, attempt: int) -> float:
        retry_after = resp.headers.get("Retry-After")
        if retry_after:
            try:
                return min(float(retry_after), self.backoff_max)
            except ValueError:
                # HTTP-date form; ignore and use backoff.
                pass
        return self._backoff_delay(attempt)

    def _backoff_delay(self, attempt: int) -> float:
        base = self.backoff_base * (2**attempt)
        capped = min(base, self.backoff_max)
        jitter = random.uniform(0, capped * 0.1)
        return capped + jitter

    def _sleep(self, seconds: float) -> None:
        if seconds > 0:
            log.debug("HTTPClient: sleeping %.2fs before retry", seconds)
            time.sleep(seconds)

    # Convenience methods --------------------------------------------------

    def get(self, path: str, **kw: Any) -> requests.Response:
        return self.request("GET", path, **kw)

    def post(self, path: str, **kw: Any) -> requests.Response:
        return self.request("POST", path, **kw)

    def put(self, path: str, **kw: Any) -> requests.Response:
        return self.request("PUT", path, **kw)

    def patch(self, path: str, **kw: Any) -> requests.Response:
        return self.request("PATCH", path, **kw)

    def delete(self, path: str, **kw: Any) -> requests.Response:
        return self.request("DELETE", path, **kw)

    def get_json(self, path: str, **kw: Any) -> Any:
        return self.get(path, **kw).json()

    def post_json(self, path: str, **kw: Any) -> Any:
        resp = self.post(path, **kw)
        return resp.json() if resp.content else None


def path_segment(value: Any) -> str:
    """Escape one caller-supplied value for use as a single URL path segment.

    ``quote`` alone leaves ``.`` and ``..`` intact, and those still walk the
    path once the URL is normalised, so they are rejected.
    """
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


# Sentinel returned by _classify_response to signal a retry.
_RETRY = object()


def _truncate(text: str, limit: int = 200) -> str:
    if not text:
        return ""
    return text if len(text) <= limit else text[:limit] + "..."


def _error_message(resp: requests.Response, fallback: str) -> str:
    text = _truncate(resp.text)
    return text if text else fallback
