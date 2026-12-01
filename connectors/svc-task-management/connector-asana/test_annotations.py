"""Tests for the Asana effect and scope annotations."""

import ast
import inspect
import textwrap

import adapter
from adapter import AsanaAdapter
from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "project"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_scoped_gids_use_their_role():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in (("workspace_gid", "workspace"), ("project_gid", "project")):
            if "x-scope" in props.get(name, {}):
                assert props[name]["x-scope"] == role, cap["capability_id"]


def test_get_project_scopes_project_only():
    assert _scopes("asana.get_project") == {"project_gid": "project"}


def test_tools_keyed_on_another_gid_have_no_scope():
    for cap_id in (
        "asana.delete_tag",
        "asana.update_section",
        "asana.delete_custom_field",
        "asana.get_goal",
        "asana.remove_user_from_team",
    ):
        assert _scopes(cap_id) == {}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_tools_with_unpinnable_alternatives_have_no_scope():
    for cap_id in ("asana.create_task", "asana.list_tasks"):
        assert _scopes(cap_id) == {}, cap_id


def _handler_names():
    tree = ast.parse(textwrap.dedent(inspect.getsource(AsanaAdapter.execute)))
    return {
        key.value: value.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Dict)
        for key, value in zip(node.keys, node.values)
        if isinstance(key, ast.Constant) and isinstance(value, ast.Attribute)
    }


def _strings_used(func, seen):
    if func.__name__ in seen:
        return set()
    seen.add(func.__name__)
    out = set()
    for node in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(func)))):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.add(node.value)
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            helper = getattr(adapter, name, None) or getattr(AsanaAdapter, name, None)
            if inspect.isfunction(helper) and helper.__module__ == "adapter":
                out |= _strings_used(helper, seen)
    return out


def test_every_scoped_argument_is_read_by_the_handler():
    handlers = _handler_names()
    for cap in CAPABILITIES:
        used = _strings_used(getattr(AsanaAdapter, handlers[cap["capability_id"]]), set())
        for name in _scopes(cap["capability_id"]):
            assert name in used, (cap["capability_id"], name)


def test_user_to_add_or_remove_is_not_a_scope():
    for cap_id in ("asana.add_user_to_workspace", "asana.remove_user_from_workspace"):
        assert "user" not in _scopes(cap_id)
        assert _scopes(cap_id) == {"workspace_gid": "workspace"}


def test_token_owner_lookups_are_unscoped():
    assert BY_ID["asana.get_me"].get("unscoped") is True


def test_listing_workspaces_is_not_unscoped():
    assert not BY_ID["asana.list_workspaces"].get("unscoped")


def test_search_is_scoped_by_workspace_not_unscoped():
    for cap_id in ("asana.search_tasks", "asana.typeahead"):
        assert not BY_ID[cap_id].get("unscoped")
        assert _scopes(cap_id) == {"workspace_gid": "workspace"}


def test_deletes_removals_and_replacements_are_destructive():
    for cap_id in (
        "asana.delete_task",
        "asana.delete_project",
        "asana.remove_project_members",
        "asana.remove_user_from_workspace",
        "asana.reject_access_request",
        "asana.update_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_creates_and_updates_are_write():
    for cap_id in ("asana.create_task", "asana.update_task", "asana.add_comment"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
