"""Tests for the Gumroad effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["product"]


STORE_WIDE = {
    "gumroad.create_email",
    "gumroad.create_offer_code",
    "gumroad.update_offer_code",
}


def test_product_id_is_scoped_except_on_store_wide_tools():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "product_id" in props and cap["capability_id"] not in STORE_WIDE:
            assert props["product_id"].get("x-scope") == "product", cap["capability_id"]


def test_store_wide_tools_are_left_out_of_a_product_limit():
    for cap_id in STORE_WIDE:
        assert _scopes(cap_id) == {}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_license_key_is_not_a_scope():
    assert _scopes("gumroad.verify_license") == {"product_id": "product"}
    assert _scopes("gumroad.rotate_license") == {"product_id": "product"}


def test_optional_product_filter_on_sales_is_scoped():
    assert _scopes("gumroad.list_sales") == {"product_id": "product"}
    assert "product_id" not in BY_ID["gumroad.list_sales"]["parameter_schema"].get(
        "required", []
    )


def test_unscoped_tools():
    unscoped = {cap["capability_id"] for cap in CAPABILITIES if cap.get("unscoped")}
    assert unscoped == {
        "gumroad.get_me",
        "gumroad.list_categories",
        "gumroad.preview_profile_custom_html",
    }


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_money_and_data_loss_are_destructive():
    for cap_id in (
        "gumroad.refund_sale",
        "gumroad.revoke_sale_access",
        "gumroad.rotate_license",
        "gumroad.delete_product",
        "gumroad.edit_product",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_and_sends_are_write():
    for cap_id in (
        "gumroad.update_product",
        "gumroad.disable_license",
        "gumroad.restore_sale_access",
        "gumroad.send_email",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
