"""OAuth 2.0 token holder with auto-refresh.

Most modern provider APIs accept OAuth 2.0 bearer tokens with refresh-on-expiry.
This module gives adapters a single token holder that:

  - Tracks expiry
  - Refreshes via the standard ``refresh_token`` grant when it has a token
    endpoint, or via a caller-supplied callback for non-standard flows
  - Is thread-safe (multiple gRPC worker threads can share one OAuth2Client)
  - Notifies callers when a refresh produces a new token (so they can persist it)

Tokens are usually built from the ``credentials`` dict the gRPC shell hands to
``adapter.execute``; use :func:`from_credentials` for that.
"""

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import requests

from .errors import ExecutionError, INVALID_TOKEN, UPSTREAM_ERROR

DEFAULT_LEEWAY = 30.0  # seconds before expires_at to consider the token stale


@dataclass
class OAuth2Token:
    """An OAuth 2.0 access token plus optional refresh material."""

    access_token: str
    refresh_token: Optional[str] = None
    expires_at: Optional[float] = None  # epoch seconds; None = unknown
    token_type: str = "Bearer"
    scope: Optional[str] = None

    def is_expired(self, leeway: float = DEFAULT_LEEWAY) -> bool:
        if self.expires_at is None:
            return False
        return time.time() + leeway >= self.expires_at

    def auth_header(self) -> dict:
        return {"Authorization": f"{self.token_type} {self.access_token}"}


def from_credentials(creds: dict) -> OAuth2Token:
    """Build a token from the credentials dict an adapter receives.

    Honors either ``expires_at`` (epoch seconds) or ``expires_in`` (seconds from now).
    """
    expires_at = creds.get("expires_at")
    if expires_at is None and creds.get("expires_in") is not None:
        expires_at = time.time() + float(creds["expires_in"])
    return OAuth2Token(
        access_token=creds.get("access_token", ""),
        refresh_token=creds.get("refresh_token"),
        expires_at=expires_at,
        token_type=creds.get("token_type") or "Bearer",
        scope=creds.get("scope"),
    )


class OAuth2Client:
    """Thread-safe holder of an OAuth2Token with refresh-on-expiry.

    Two refresh modes:
      - **Standard**: provide ``token_endpoint`` (and usually ``client_id`` /
        ``client_secret``) and the client will POST a ``refresh_token`` grant
        when the access token expires.
      - **Custom**: provide ``refresh_fn(old_token) -> new_token`` for providers
        with non-standard flows (Revolut JWT assertion, AWS STS, etc.).

    ``on_refresh(new_token)`` is called whenever a refresh succeeds so the caller
    can persist the new credentials.
    """

    def __init__(
        self,
        token: OAuth2Token,
        token_endpoint: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        refresh_fn: Optional[Callable[[OAuth2Token], OAuth2Token]] = None,
        on_refresh: Optional[Callable[[OAuth2Token], None]] = None,
        timeout: float = 30.0,
    ):
        self._token = token
        self._lock = threading.Lock()
        self.token_endpoint = token_endpoint
        self.client_id = client_id
        self.client_secret = client_secret
        self._refresh_fn = refresh_fn
        self._on_refresh = on_refresh
        self._timeout = timeout

    @property
    def token(self) -> OAuth2Token:
        return self._token

    def get_valid_token(self) -> OAuth2Token:
        if not self._token.is_expired():
            return self._token
        with self._lock:
            # Re-check inside the lock — another thread may have refreshed.
            if self._token.is_expired():
                self._token = self._do_refresh()
                if self._on_refresh:
                    self._on_refresh(self._token)
            return self._token

    def auth_header(self) -> dict:
        return self.get_valid_token().auth_header()

    def _do_refresh(self) -> OAuth2Token:
        if self._refresh_fn:
            return self._refresh_fn(self._token)
        return self._refresh_via_endpoint()

    def _refresh_via_endpoint(self) -> OAuth2Token:
        if not self.token_endpoint:
            raise ExecutionError(
                INVALID_TOKEN, "token expired and no refresh endpoint configured"
            )
        if not self._token.refresh_token:
            raise ExecutionError(
                INVALID_TOKEN, "token expired and no refresh_token available"
            )

        data = {
            "grant_type": "refresh_token",
            "refresh_token": self._token.refresh_token,
        }
        if self.client_id:
            data["client_id"] = self.client_id
        if self.client_secret:
            data["client_secret"] = self.client_secret

        try:
            resp = requests.post(self.token_endpoint, data=data, timeout=self._timeout)
        except requests.RequestException as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"token endpoint network error: {e}", retryable=True
            ) from e

        if resp.status_code in (400, 401):
            raise ExecutionError(
                INVALID_TOKEN, f"refresh failed: {_truncate(resp.text)}"
            )
        if resp.status_code >= 500:
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"token endpoint returned {resp.status_code}",
                retryable=True,
            )
        if resp.status_code != 200:
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"token endpoint returned {resp.status_code}: {_truncate(resp.text)}",
            )

        body = resp.json()
        if "access_token" not in body:
            raise ExecutionError(
                UPSTREAM_ERROR, f"token endpoint missing access_token: {body}"
            )

        expires_at = None
        if "expires_in" in body:
            expires_at = time.time() + float(body["expires_in"])

        return OAuth2Token(
            access_token=body["access_token"],
            # Some providers rotate refresh tokens, others don't return one.
            refresh_token=body.get("refresh_token") or self._token.refresh_token,
            expires_at=expires_at,
            token_type=body.get("token_type") or self._token.token_type,
            scope=body.get("scope") or self._token.scope,
        )


def _truncate(text: str, limit: int = 200) -> str:
    if not text:
        return ""
    return text if len(text) <= limit else text[:limit] + "..."
