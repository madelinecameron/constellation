"""Effect and scope annotations layered onto a connector's capability dicts.

A connector keeps its generated CAPABILITIES list unchanged and applies a
separate annotations table to it::

    from constellation_connector import annotations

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

:func:`validate` checks the result: only top-level string properties may carry
``x-scope``, its value must be a role name, and an unscoped capability may
have none.
"""

import copy

EFFECTS = ("read", "write", "destructive")

_KEYS = frozenset({"effect", "unscoped", "scopes"})


def apply(capabilities, annotations):
    """Return a new capability list with ``annotations`` applied.

    Every capability dict is copied. A capability gaining scopes gets a deep
    copy of its parameter_schema first, so property dicts shared between
    capabilities are never changed. Raises ValueError for an unknown
    capability id, parameter, annotation key or effect, for an effect
    that contradicts a legacy ``"destructive": True``, and for any capability
    :func:`validate` rejects.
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
            validate(cap)
        out.append(cap)
    return out


def validate(cap):
    """Raise ValueError if ``cap``'s ``unscoped`` flag or ``x-scope``
    annotations are malformed."""
    cap_id = cap.get("capability_id")
    unscoped = cap.get("unscoped", False)
    if not isinstance(unscoped, bool):
        raise ValueError(f"{cap_id}: unscoped must be a bool")

    schema = cap.get("parameter_schema") or {}
    properties = schema.get("properties") or {}
    scoped = []
    for name, prop in properties.items():
        if not isinstance(prop, dict) or "x-scope" not in prop:
            continue
        role = prop["x-scope"]
        if not isinstance(role, str) or not role:
            raise ValueError(f"{cap_id}: x-scope on {name!r} must be a role name")
        if prop.get("type") != "string":
            raise ValueError(
                f"{cap_id}: x-scope on {name!r} needs a string property, "
                f"got type {prop.get('type')!r}"
            )
        scoped.append(name)

    nested = next(_nested_scopes(schema), None)
    if nested is not None:
        raise ValueError(
            f"{cap_id}: x-scope at {nested} is not on a top-level property"
        )

    if unscoped and scoped:
        raise ValueError(
            f"{cap_id}: unscoped but has x-scope on {', '.join(sorted(scoped))}"
        )


def _nested_scopes(node, path=()):
    """Yield the path of every x-scope that is not on a top-level property.
    A key directly inside a ``properties`` map is a parameter name, not a
    keyword, so it is never taken for an x-scope."""
    if isinstance(node, dict):
        in_properties_map = bool(path) and path[-1] == "properties"
        top_level = len(path) == 2 and path[0] == "properties"
        if "x-scope" in node and not in_properties_map and not top_level:
            yield ".".join(path) or "<root>"
        for key, value in node.items():
            yield from _nested_scopes(value, (*path, str(key)))
    elif isinstance(node, list):
        for i, item in enumerate(node):
            yield from _nested_scopes(item, (*path, str(i)))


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
        cap["unscoped"] = ann["unscoped"]

    scopes = ann.get("scopes", {})
    if not isinstance(scopes, dict):
        raise ValueError(f"{cap_id}: scopes must be a dict of parameter to role")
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
