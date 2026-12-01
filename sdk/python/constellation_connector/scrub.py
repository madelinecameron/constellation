"""Response-scrubbing helpers.

Adapters use these to strip credential-like fields from upstream responses
before they reach an agent. The threat is privilege escalation: an agent
granted a narrow capability shouldn't be able to read back the user's own
API token or a sibling secret and then act outside the gateway with it.

The rule for *what* to scrub lives in
``specs/connector-response-scrubbing.md`` — this module only provides the
spelling so reviewers can grep ``scrub.`` to find every redaction site.

Usage:

    from constellation_connector import scrub

    payload = http.get_json("/me", ...)
    return {"user": scrub.drop(payload, ["api_token"])}

    accounts = http.get_json("/accounts", ...)
    return {
        "accounts": [scrub.drop(a, ["auth_token"]) for a in accounts or []],
    }
"""

from typing import Any, Iterable, Mapping


def drop(payload: Any, keys: Iterable[str]) -> Any:
    """Return ``payload`` with the named top-level keys removed.

    Returns the payload unchanged (and untyped) when it isn't a mapping so
    callers can pipe through ``None`` / list shapes without special-casing.
    Operates on a shallow copy — does not recurse.
    """
    if not isinstance(payload, Mapping):
        return payload
    drop_set = set(keys)
    return {k: v for k, v in payload.items() if k not in drop_set}


def mask(payload: Any, key: str, show_last: int = 4) -> Any:
    """Return ``payload`` with ``key`` replaced by a masked suffix.

    Use when the agent legitimately needs to *recognize* a value (e.g. to
    correlate which key was used) but must not be able to *use* it. For
    pure removal prefer :func:`drop`.
    """
    if not isinstance(payload, Mapping) or key not in payload:
        return payload
    value = payload[key]
    if not isinstance(value, str) or len(value) <= show_last:
        return {**payload, key: "***"}
    return {**payload, key: f"***{value[-show_last:]}"}
