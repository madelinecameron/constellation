"""Credential verification for connector adapters.

Every connector must define ``verify(credentials)``. There is no automatic
capability selection: a connector that does not define ``verify`` returns
NO_VERIFY_METHOD.

Most connectors implement ``verify`` with :func:`probe_verify`, which runs one
named read-only capability through ``adapter.execute`` exactly once:

    def verify(self, credentials):
        return probe_verify(self, "github.get_authenticated_user", credentials)

A failed probe is the verify result. Nothing else is tried.
"""

import contextvars
from typing import Any, Callable, Optional

import requests

from .errors import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)


# Verify-only error codes (the rest are shared with errors.py).
NETWORK_ERROR = "NETWORK_ERROR"
NO_VERIFY_METHOD = "NO_VERIFY_METHOD"
DESTRUCTIVE_PROBE = "DESTRUCTIVE_PROBE"

_NO_VERIFY_MESSAGE = "Connector does not define verify()."

# Set by the servicer for the duration of a Verify RPC to the ids of the
# connector's capabilities that are not read-only, so probe_verify can refuse
# them.
unsafe_probe_ids: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    "unsafe_probe_ids", default=frozenset()
)


def _truncate(text: str, limit: int = 500) -> str:
    if not text:
        return ""
    return text if len(text) <= limit else text[:limit] + "..."


def no_verify_method_result() -> dict:
    return {
        "verified": False,
        "upstream_error": _NO_VERIFY_MESSAGE,
        "verified_capability_id": "",
        "error_code": NO_VERIFY_METHOD,
    }


def _failure(code: str, message: str, capability_id: str) -> dict:
    return {
        "verified": False,
        "upstream_error": _truncate(message),
        "verified_capability_id": capability_id,
        "error_code": code,
    }


def _classify_execution_error(err: ExecutionError, capability_id: str) -> dict:
    # BAD_REQUEST / NOT_FOUND mean upstream was reached but rejected the probe
    # for a non-auth reason. That is still a failed verify.
    code = err.code if err.code in (INVALID_TOKEN, RATE_LIMITED) else UPSTREAM_ERROR
    return _failure(code, err.message, capability_id)


def probe_verify(
    adapter: Any,
    capability_id: str,
    credentials: dict[str, str],
    params: Optional[dict] = None,
    check: Optional[Callable[[Any], Optional[str]]] = None,
) -> dict:
    """Verify credentials by running one capability once.

    Calls ``adapter.execute(capability_id, params or {}, credentials)``.
    Success means verified. Any error is returned as the result; no other
    capability is tried. Refuses any capability that is not read-only: one
    declared write or destructive, or an undeclared one marked destructive.

    ``check`` receives the capability's result for providers that report a
    bad credential in a 2xx body. Returning a message fails the verify as
    INVALID_TOKEN; returning None accepts it.
    """
    if capability_id in unsafe_probe_ids.get():
        return _failure(
            DESTRUCTIVE_PROBE,
            f"verify probe {capability_id} is not read-only; refusing to run it",
            capability_id,
        )
    try:
        result = adapter.execute(capability_id, dict(params or {}), credentials)
    except ExecutionError as e:
        return _classify_execution_error(e, capability_id)
    except (requests.ConnectionError, requests.Timeout) as e:
        return _failure(NETWORK_ERROR, f"network error: {e}", capability_id)
    except Exception as e:  # noqa: BLE001 — defensive: unknown adapter errors
        return _failure(UPSTREAM_ERROR, str(e), capability_id)
    if check is not None:
        problem = check(result)
        if problem:
            return _failure(INVALID_TOKEN, problem, capability_id)
    return {
        "verified": True,
        "upstream_error": "",
        "verified_capability_id": capability_id,
        "error_code": "",
    }


class Adapter:
    """Optional base class for connector adapters.

    Subclasses implement ``execute`` and override ``verify``. The base
    ``verify`` returns NO_VERIFY_METHOD.
    """

    def capabilities(self) -> list[dict]:
        return []

    def execute(self, capability: str, params: dict, credentials: dict) -> Any:
        raise NotImplementedError("adapters must implement execute()")

    def verify(self, credentials: dict[str, str]) -> dict:
        return no_verify_method_result()


__all__ = [
    "Adapter",
    "probe_verify",
    "no_verify_method_result",
    "unsafe_probe_ids",
    "DESTRUCTIVE_PROBE",
    "NETWORK_ERROR",
    "NO_VERIFY_METHOD",
]
