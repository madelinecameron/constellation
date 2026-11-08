"""HMAC signature verification for inbound webhooks.

All comparisons use ``hmac.compare_digest`` to avoid timing attacks. Use the
provider-specific helpers when available — they handle the quirks of each
provider's signature scheme — and fall back to ``verify_hmac`` for ad-hoc cases.
"""

import hashlib
import hmac
import time
from typing import Union

ALGO_SHA1 = "sha1"
ALGO_SHA256 = "sha256"
ALGO_SHA512 = "sha512"

_HASH_FUNCS = {
    ALGO_SHA1: hashlib.sha1,
    ALGO_SHA256: hashlib.sha256,
    ALGO_SHA512: hashlib.sha512,
}

Bytes = Union[bytes, str]


def _b(value: Bytes) -> bytes:
    return value.encode() if isinstance(value, str) else value


def compute_hmac(secret: Bytes, body: Bytes, algorithm: str = ALGO_SHA256) -> str:
    """Return the lowercase hex HMAC of ``body`` keyed by ``secret``."""
    if algorithm not in _HASH_FUNCS:
        raise ValueError(f"unsupported algorithm: {algorithm}")
    return hmac.new(_b(secret), _b(body), _HASH_FUNCS[algorithm]).hexdigest()


def verify_hmac(
    secret: Bytes,
    body: Bytes,
    signature: str,
    algorithm: str = ALGO_SHA256,
    prefix: str = "",
) -> bool:
    """Verify a hex HMAC signature in constant time.

    If the signature header is prefixed (e.g. ``sha256=abcd...``), pass the
    prefix so it gets stripped before comparison.
    """
    if signature is None:
        return False
    if prefix and signature.startswith(prefix):
        signature = signature[len(prefix) :]
    expected = compute_hmac(secret, body, algorithm)
    return hmac.compare_digest(expected, signature.lower())


def verify_github(secret: Bytes, body: Bytes, signature_header: str) -> bool:
    """Verify a GitHub webhook (``X-Hub-Signature-256`` header).

    Header form: ``sha256=<hex>`` (the prefix is required — GitHub always sends
    it, and refusing bare hex prevents accidentally accepting a header from a
    downgraded scheme). GitHub's older ``X-Hub-Signature`` (sha1) is supported
    via ``verify_hmac(..., algorithm=ALGO_SHA1, prefix="sha1=")``.
    """
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    return verify_hmac(secret, body, signature_header, ALGO_SHA256, prefix="sha256=")


def verify_stripe(
    secret: Bytes,
    body: Bytes,
    signature_header: str,
    tolerance: float = 300.0,
) -> bool:
    """Verify a Stripe webhook (``Stripe-Signature`` header).

    Header form: ``t=<unix_ts>,v1=<hex>``. The signed payload is
    ``<unix_ts>.<raw_body>``. Rejects signatures older than ``tolerance``
    seconds (Stripe default: 5 minutes).
    """
    if not signature_header:
        return False

    parts: dict[str, str] = {}
    for piece in signature_header.split(","):
        if "=" in piece:
            k, v = piece.split("=", 1)
            parts.setdefault(k.strip(), v.strip())

    timestamp = parts.get("t")
    sig = parts.get("v1")
    if not (timestamp and sig):
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts) > tolerance:
        return False

    payload = f"{timestamp}.".encode() + _b(body)
    expected = compute_hmac(secret, payload, ALGO_SHA256)
    return hmac.compare_digest(expected, sig)


def verify_slack(
    signing_secret: Bytes,
    body: Bytes,
    timestamp: str,
    signature_header: str,
    tolerance: float = 300.0,
) -> bool:
    """Verify a Slack webhook signature.

    Slack sends:
      - ``X-Slack-Request-Timestamp`` -> pass as ``timestamp``
      - ``X-Slack-Signature`` (form: ``v0=<hex>``) -> pass as ``signature_header``

    The signed string is ``v0:<timestamp>:<raw_body>``.
    """
    if not signature_header:
        return False
    try:
        ts = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(time.time() - ts) > tolerance:
        return False

    base = f"v0:{timestamp}:".encode() + _b(body)
    expected_hex = compute_hmac(signing_secret, base, ALGO_SHA256)
    expected = f"v0={expected_hex}"
    return hmac.compare_digest(expected, signature_header)
