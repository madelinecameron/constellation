import copy

import pytest

from constellation_connector import annotations

_OWNER = {"type": "string", "description": "Account login"}
_REPO = {"type": "string"}

CAPS = [
    {
        "capability_id": "gh.get_repo",
        "provider": "gh",
        "parameter_schema": {
            "type": "object",
            "properties": {"owner": _OWNER, "repo": _REPO},
        },
    },
    {
        "capability_id": "gh.list_repos",
        "provider": "gh",
        "parameter_schema": {"type": "object", "properties": {"owner": _OWNER}},
    },
    {
        "capability_id": "gh.delete_repo",
        "provider": "gh",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"owner": _OWNER, "repo": _REPO},
        },
    },
    {"capability_id": "gh.rate_limit", "provider": "gh"},
]


def test_applies_effect_unscoped_and_scopes():
    out = annotations.apply(
        CAPS,
        {
            "gh.get_repo": {
                "effect": "read",
                "scopes": {"owner": "account", "repo": "repository"},
            },
            "gh.rate_limit": {"effect": "read", "unscoped": True},
        },
    )
    by_id = {c["capability_id"]: c for c in out}
    get_repo = by_id["gh.get_repo"]
    assert get_repo["effect"] == "read"
    props = get_repo["parameter_schema"]["properties"]
    assert props["owner"]["x-scope"] == "account"
    assert props["repo"]["x-scope"] == "repository"
    assert props["owner"]["description"] == "Account login"
    assert by_id["gh.rate_limit"] == {
        "capability_id": "gh.rate_limit",
        "provider": "gh",
        "effect": "read",
        "unscoped": True,
    }
    assert "effect" not in by_id["gh.list_repos"]


def test_shared_property_dicts_are_not_mutated():
    before = copy.deepcopy(CAPS)
    out = annotations.apply(CAPS, {"gh.get_repo": {"scopes": {"owner": "account"}}})
    assert CAPS == before
    assert "x-scope" not in _OWNER
    by_id = {c["capability_id"]: c for c in out}
    assert (
        "x-scope"
        not in by_id["gh.list_repos"]["parameter_schema"]["properties"]["owner"]
    )
    assert by_id["gh.get_repo"]["parameter_schema"]["properties"]["owner"] is not _OWNER


def test_returns_new_list_of_new_dicts():
    out = annotations.apply(CAPS, {})
    assert out == CAPS
    assert out is not CAPS
    assert all(a is not b for a, b in zip(out, CAPS))


def test_unknown_capability_raises():
    with pytest.raises(ValueError, match="gh.nope"):
        annotations.apply(CAPS, {"gh.nope": {"effect": "read"}})


def test_unknown_param_raises():
    with pytest.raises(ValueError, match="'org'"):
        annotations.apply(CAPS, {"gh.get_repo": {"scopes": {"org": "account"}}})


def test_unknown_key_raises():
    with pytest.raises(ValueError, match="scope"):
        annotations.apply(CAPS, {"gh.get_repo": {"scope": {"owner": "account"}}})


def test_unknown_effect_raises():
    with pytest.raises(ValueError, match="delete"):
        annotations.apply(CAPS, {"gh.get_repo": {"effect": "delete"}})


def test_effect_contradicting_destructive_raises():
    with pytest.raises(ValueError, match="destructive"):
        annotations.apply(CAPS, {"gh.delete_repo": {"effect": "write"}})
    out = annotations.apply(CAPS, {"gh.delete_repo": {"effect": "destructive"}})
    assert out[2]["effect"] == "destructive"


def test_non_bool_unscoped_raises():
    with pytest.raises(ValueError, match="unscoped"):
        annotations.apply(CAPS, {"gh.rate_limit": {"unscoped": "yes"}})


def test_unscoped_with_scopes_raises():
    with pytest.raises(ValueError, match="unscoped but has x-scope on owner"):
        annotations.apply(
            CAPS, {"gh.get_repo": {"unscoped": True, "scopes": {"owner": "account"}}}
        )


def test_unscoped_with_existing_x_scope_raises():
    caps = [
        {
            "capability_id": "gh.op",
            "provider": "gh",
            "parameter_schema": {
                "type": "object",
                "properties": {"owner": {"type": "string", "x-scope": "account"}},
            },
        }
    ]
    with pytest.raises(ValueError, match="unscoped"):
        annotations.apply(caps, {"gh.op": {"unscoped": True}})


def test_non_dict_scopes_raises():
    with pytest.raises(ValueError, match="scopes must be a dict"):
        annotations.apply(CAPS, {"gh.get_repo": {"scopes": ["owner"]}})


def test_non_string_role_raises():
    with pytest.raises(ValueError, match="must be a name"):
        annotations.apply(CAPS, {"gh.get_repo": {"scopes": {"owner": 1}}})


def test_scope_on_non_string_property_raises():
    caps = [
        {
            "capability_id": "gh.op",
            "provider": "gh",
            "parameter_schema": {
                "type": "object",
                "properties": {"id": {"type": "integer"}},
            },
        }
    ]
    with pytest.raises(ValueError, match="needs a string property"):
        annotations.apply(caps, {"gh.op": {"scopes": {"id": "account"}}})


def test_nested_x_scope_raises():
    caps = [
        {
            "capability_id": "gh.op",
            "provider": "gh",
            "parameter_schema": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "filter": {
                        "type": "object",
                        "properties": {
                            "repo": {"type": "string", "x-scope": "repository"}
                        },
                    },
                },
            },
        }
    ]
    with pytest.raises(ValueError, match="properties.filter.properties.repo"):
        annotations.apply(caps, {"gh.op": {"scopes": {"owner": "account"}}})
