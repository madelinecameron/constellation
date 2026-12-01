"""Tests for the Wise effect annotations."""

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


def test_no_scope_roles_because_profile_id_is_not_a_plain_string():
    assert SCOPE_ROLES == []
    assert BY_ID["wise.list_balances"]["parameter_schema"]["properties"]["profile_id"][
        "type"
    ] == ["string", "integer"]
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_recipient_user_is_a_target_not_a_scope():
    assert BY_ID["wise.set_user_contact_email"]["effect"] == "write"
    assert _scopes("wise.set_user_contact_email") == {}


def test_reference_data_and_token_owner_are_unscoped():
    for cap_id in (
        "wise.list_currencies",
        "wise.get_rates",
        "wise.get_comparison",
        "wise.get_recipient_requirements",
        "wise.get_me",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["wise.list_profiles"].get("unscoped")
    assert not BY_ID["wise.list_transfers"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "wise.create_transfer",
        "wise.fund_transfer",
        "wise.move_balance",
        "wise.fund_batch_group",
        "wise.create_third_party_transfer",
        "wise.create_payment_instrument_payin",
        "wise.return_account_details_payment",
        "wise.close_hold_limit_breach",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_list_replacements_and_cancellations_are_destructive():
    for cap_id in (
        "wise.replace_directors",
        "wise.replace_ubos",
        "wise.cancel_transfer",
        "wise.cancel_card_order",
        "wise.update_card_status",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_setup_is_write():
    for cap_id in (
        "wise.create_quote",
        "wise.create_recipient",
        "wise.add_directors",
        "wise.update_card_spend_limits",
        "wise.simulate_balance_topup",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
