"""Tests for the Mailchimp effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def _effects(effect):
    return {cid for cid, cap in BY_ID.items() if cap["effect"] == effect}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    assert list(ANNOTATIONS) == sorted(ANNOTATIONS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["audience", "store"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


LANDING_PAGE_SETTINGS = {
    "mailchimp.create_landing_page",
    "mailchimp.update_landing_page",
}


def test_audience_and_store_params_are_scoped():
    for cap in CAPABILITIES:
        if cap["capability_id"] in LANDING_PAGE_SETTINGS:
            continue
        props = cap["parameter_schema"].get("properties", {})
        for name in ("list_id", "audience_id"):
            if props.get(name, {}).get("type") == "string":
                assert props[name].get("x-scope") == "audience", cap["capability_id"]
        if "store_id" in props:
            assert props["store_id"].get("x-scope") == "store", cap["capability_id"]


def test_landing_page_audience_and_store_are_settings_not_scopes():
    for cap_id in LANDING_PAGE_SETTINGS:
        assert _scopes(cap_id) == {}, cap_id


def test_member_email_is_a_target_not_a_scope():
    assert _scopes("mailchimp.add_member") == {"list_id": "audience"}
    assert _scopes("mailchimp.delete_member_permanently") == {"list_id": "audience"}


def test_survey_copy_scopes_both_audiences():
    assert _scopes("mailchimp.replicate_audience_survey") == {
        "list_id": "audience",
        "target_list_id": "audience",
    }


def test_ping_and_account_are_unscoped():
    assert {cid for cid, cap in BY_ID.items() if cap.get("unscoped")} == {
        "mailchimp.ping",
        "mailchimp.get_account",
    }


def test_search_campaigns_is_scoped_but_has_no_scope_param():
    assert not BY_ID["mailchimp.search_campaigns"].get("unscoped")
    assert _scopes("mailchimp.search_campaigns") == {}


def test_sends_erasures_and_list_replacements_are_destructive():
    for cap_id in (
        "mailchimp.send_campaign",
        "mailchimp.send_sms_campaign",
        "mailchimp.add_automation_queue_member",
        "mailchimp.forget_contact",
        "mailchimp.archive_automation",
        "mailchimp.update_audience_survey",
        "mailchimp.update_segment",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_drafts_and_schedules_are_write():
    for cap_id in (
        "mailchimp.create_campaign",
        "mailchimp.schedule_campaign",
        "mailchimp.unschedule_campaign",
        "mailchimp.archive_member",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
