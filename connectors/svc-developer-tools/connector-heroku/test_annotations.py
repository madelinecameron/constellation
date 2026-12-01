"""Tests for the Heroku effect and scope annotations."""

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


def test_scope_roles_are_case_insensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["app", "team", "space"]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_app_team_and_space_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name in ("app", "team", "space"):
            if props.get(name, {}).get("type") == "string":
                assert props[name].get("x-scope") == name, cap["capability_id"]


def test_create_team_app_scopes_team_and_space():
    assert _scopes("heroku.create_team_app") == {"team": "team", "space": "space"}


def test_targets_are_not_scoped():
    assert _scopes("heroku.add_collaborator") == {"app": "app"}
    assert _scopes("heroku.transfer_team_app") == {"app": "app"}
    assert _scopes("heroku.add_team_member") == {"team": "team"}
    assert _scopes("heroku.update_space_member") == {"space": "space"}


def test_catalogs_are_unscoped_and_account_wide_lists_are_not():
    for cap_id in (
        "heroku.get_rate_limits",
        "heroku.list_regions",
        "heroku.get_account",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    for cap_id in (
        "heroku.list_apps",
        "heroku.list_all_addons",
        "heroku.resolve_addon",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_overwrites_transfers_and_arbitrary_commands_are_destructive():
    for cap_id in (
        "heroku.delete_app",
        "heroku.update_config_vars",
        "heroku.run_one_off_dyno",
        "heroku.transfer_team_app",
        "heroku.update_space_inbound_ruleset",
        "heroku.revoke_oauth_token",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_deploy_and_dyno_control_is_write():
    for cap_id in (
        "heroku.restart_dynos",
        "heroku.scale_formation",
        "heroku.rollback_release",
        "heroku.cancel_build",
        "heroku.stop_dyno",
        "heroku.create_pipeline_promotion",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
