"""Tests for the Home Assistant effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        assert not cap.get("unscoped"), cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_arbitrary_service_calls_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "home_assistant.call_service",
        "home_assistant.set_state",
        "home_assistant.restart",
        "home_assistant.delete_config_entry",
        "home_assistant.remove_todo_item",
        "home_assistant.save_automation_config",
        "home_assistant.submit_repair_flow_step",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_device_control_and_list_edits_are_write():
    for cap_id in (
        "home_assistant.activate_scene",
        "home_assistant.run_script",
        "home_assistant.add_todo_item",
        "home_assistant.send_notification",
        "home_assistant.submit_config_flow_step",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_reads_are_read():
    for cap_id in ("home_assistant.get_state", "home_assistant.render_template"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
