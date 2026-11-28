"""Effect and scope annotations layered onto a connector's capability dicts.

A connector keeps its generated CAPABILITIES list unchanged and applies a
separate annotations table to it::

    from clawband_connector import annotations

    CAPABILITIES = annotations.apply(_CAPABILITIES, {
        "github.get_repo": {
            "effect": "read",
            "scopes": {"owner": "account", "repo": "repository"},
        },
        "github.get_rate_limit": {"effect": "read", "unscoped": True},
    })

``effect`` is one of :data:`EFFECTS`. ``unscoped`` marks a capability that
touches nothing a sat can be scoped to. ``scopes`` maps a top-level parameter
name to the scope role it names; it becomes ``"x-scope": "<role>"`` on that
parameter's schema property.
"""

import copy

EFFECTS = ("read", "write", "destructive")

_KEYS = frozenset({"effect", "unscoped", "scopes"})


def apply(capabilities, annotations):
    """Return a new capability list with ``annotations`` applied.

    Every capability dict is copied. A capability gaining scopes gets a deep
    copy of its parameter_schema first, so property dicts shared between
    capabilities are never changed. Raises ValueError for an unknown
    capability id, parameter, annotation key or effect, and for an effect
    that contradicts a legacy ``"destructive": True``.
    """
    known = {cap.get("capability_id") for cap in capabilities}
    unknown = sorted(set(annotations) - known)
    if unknown:
        raise ValueError(f"annotations name unknown capabilities: {', '.join(unknown)}")

    out = []
    for cap in capabilities:
        cap = dict(cap)
        ann = annotations.get(cap.get("capability_id"))
        if ann is not None:
            _annotate(cap, ann)
        out.append(cap)
    return out


def _annotate(cap, ann):
    cap_id = cap["capability_id"]
    extra = sorted(set(ann) - _KEYS)
    if extra:
        raise ValueError(f"{cap_id}: unknown annotation keys: {', '.join(extra)}")

    if "effect" in ann:
        effect = ann["effect"]
        if effect not in EFFECTS:
            raise ValueError(f"{cap_id}: effect {effect!r} is not one of {EFFECTS}")
        if cap.get("destructive") is True and effect != "destructive":
            raise ValueError(f"{cap_id}: effect {effect!r} but marked destructive")
        cap["effect"] = effect

    if "unscoped" in ann:
        if not isinstance(ann["unscoped"], bool):
            raise ValueError(f"{cap_id}: unscoped must be a bool")
        cap["unscoped"] = ann["unscoped"]

    scopes = ann.get("scopes") or {}
    if scopes:
        schema = copy.deepcopy(cap.get("parameter_schema", {}))
        properties = schema.get("properties", {})
        for param, role in scopes.items():
            if param not in properties:
                raise ValueError(f"{cap_id}: no parameter {param!r} to scope")
            if not isinstance(role, str) or not role:
                raise ValueError(f"{cap_id}: scope role for {param!r} must be a name")
            properties[param]["x-scope"] = role
        cap["parameter_schema"] = schema
