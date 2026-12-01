"""EasyPost (REST API v2) provider adapter — pure business logic.

Every capability maps to one EasyPost endpoint under ``/v2``, except
``get_stateless_rates`` which uses the ``/beta`` API. Money-moving calls
(``buy_*``, ``create_and_buy_*``, ``insure_shipment``, ``create_insurance``,
``fund_wallet``) are sent without automatic retries: EasyPost has no
idempotency keys, so a retry after a timeout or 5xx could charge twice.

Auth: HTTP Basic. API key is the username; password is empty.
    Test keys begin with ``EZTK``; production keys begin with ``EZAK``.

Credential shape:
    {"access_token": "EZTK..."}  — the API key is supplied via access_token to
    fit the shell's existing credential plumbing.
"""

import re
from typing import Any, Iterable, Optional
from urllib.parse import quote, urlsplit, urlunsplit

from requests.auth import HTTPBasicAuth

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
    scrub,
)

API_BASE = "https://api.easypost.com/v2"
BETA_API_BASE = "https://api.easypost.com/beta"

_ADDRESS_FIELDS = (
    "street1",
    "street2",
    "city",
    "state",
    "zip",
    "country",
    "name",
    "company",
    "phone",
    "email",
    "residential",
)
_PAGE_KEYS = ("page_size", "before_id", "after_id", "start_datetime", "end_datetime")
_REPORT_TYPES = {
    "cash_flow",
    "insurance",
    "payment_log",
    "refund",
    "shipment",
    "shipment_invoice",
    "tracker",
}
_MONTH_RE = re.compile(r"^[0-9]{4}-[0-9]{2}$")
_MASKED_VISIBILITY = {"password", "masked"}
_SAFE_PAYLOAD_HEADERS = {"accept", "content-length", "content-type", "user-agent"}
_CUSTOM_WORKFLOW_CARRIER_TYPES = frozenset(
    (
        "AmazonShippingAccount",
        "FedexAccount",
        "FedexDefaultAccount",
        "FedexSmartpostAccount",
        "GofoWalletAccount",
        "UniUniWalletAccount",
        "UpsAccount",
        "UpsDapAccount",
        "UpsMailInnovationsAccount",
        "UpsSurepostAccount",
        "UspsShipAccount",
        "VehoWalletAccount",
    )
)


def _make_http(session=None, retry: bool = True) -> HTTPClient:
    if retry:
        return HTTPClient(base_url=API_BASE, session=session)
    return HTTPClient(base_url=API_BASE, session=session, max_retries=0)


class EasyPostAdapter:
    def __init__(self):
        self._http_factory = _make_http

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        name = capability.removeprefix("easypost.")
        if name == capability or name not in _CAPABILITY_NAMES:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return getattr(self, f"_{name}")(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "easypost.list_addresses", credentials, params={"page_size": 1}
        )

    # ── HTTP helper ──────────────────────────────────────────────

    def _http(
        self, credentials: dict, retry: bool = True
    ) -> tuple[HTTPClient, HTTPBasicAuth]:
        api_key = credentials.get("access_token") or credentials.get("api_key")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing EasyPost API key (access_token)")
        return self._http_factory(retry=retry), HTTPBasicAuth(api_key, "")

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        json_body: Optional[dict] = None,
        query: Optional[dict] = None,
        retry: bool = True,
    ) -> Any:
        http, auth = self._http(credentials, retry=retry)
        resp = http.request(method, path, auth=auth, json=json_body, params=query)
        if not resp.content:
            return {}
        return resp.json()

    def _list(
        self,
        path: str,
        key: str,
        params: dict,
        credentials: dict,
        keys: Iterable[str] = _PAGE_KEYS,
    ) -> dict:
        data = self._request("GET", path, credentials, query=_pick(params, keys))
        return {key: data.get(key, []), "has_more": data.get("has_more", False)}

    # ── Addresses ────────────────────────────────────────────────

    def _create_address(self, params: dict, credentials: dict) -> dict:
        if not params.get("street1"):
            raise ExecutionError(BAD_REQUEST, "street1 is required")

        body: dict = {"address": _pick(params, _ADDRESS_FIELDS)}
        if params.get("verify"):
            body["verify"] = True
        if params.get("verify_strict"):
            body["verify_strict"] = True

        data = self._request("POST", "/addresses", credentials, json_body=body)
        return {"address": data}

    def _create_and_verify_address(self, params: dict, credentials: dict) -> dict:
        if not params.get("street1"):
            raise ExecutionError(BAD_REQUEST, "street1 is required")
        body = {"address": _pick(params, _ADDRESS_FIELDS)}
        data = self._request(
            "POST", "/addresses/create_and_verify", credentials, json_body=body
        )
        return {"address": data.get("address", data)}

    def _verify_address(self, params: dict, credentials: dict) -> dict:
        address_id = _seg(params, "address_id")
        data = self._request("GET", f"/addresses/{address_id}/verify", credentials)
        return {"address": data.get("address", data)}

    def _get_address(self, params: dict, credentials: dict) -> dict:
        address_id = _seg(params, "address_id")
        return {
            "address": self._request("GET", f"/addresses/{address_id}", credentials)
        }

    def _list_addresses(self, params: dict, credentials: dict) -> dict:
        return self._list("/addresses", "addresses", params, credentials)

    # ── Parcels and customs ──────────────────────────────────────

    def _create_parcel(self, params: dict, credentials: dict) -> dict:
        if not params.get("weight"):
            raise ExecutionError(BAD_REQUEST, "weight is required (in ounces)")

        parcel_fields = _pick(
            params, ("length", "width", "height", "weight", "predefined_package")
        )
        data = self._request(
            "POST", "/parcels", credentials, json_body={"parcel": parcel_fields}
        )
        return {"parcel": data}

    def _get_parcel(self, params: dict, credentials: dict) -> dict:
        parcel_id = _seg(params, "parcel_id")
        return {"parcel": self._request("GET", f"/parcels/{parcel_id}", credentials)}

    def _create_customs_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "description", "quantity", "weight", "value")
        item = _pick(
            params,
            (
                "description",
                "quantity",
                "weight",
                "value",
                "hs_tariff_number",
                "origin_country",
                "currency",
                "manufacturer",
                "code",
                "eccn",
                "printed_commodity_identifier",
            ),
        )
        data = self._request(
            "POST", "/customs_items", credentials, json_body={"customs_item": item}
        )
        return {"customs_item": data}

    def _get_customs_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "customs_item_id")
        data = self._request("GET", f"/customs_items/{item_id}", credentials)
        return {"customs_item": data}

    def _create_customs_info(self, params: dict, credentials: dict) -> dict:
        _require(params, "customs_items")
        info = _pick(
            params,
            (
                "customs_items",
                "contents_type",
                "contents_explanation",
                "restriction_type",
                "restriction_comments",
                "customs_certify",
                "customs_signer",
                "non_delivery_option",
                "eel_pfc",
            ),
        )
        data = self._request(
            "POST", "/customs_infos", credentials, json_body={"customs_info": info}
        )
        return {"customs_info": data}

    def _get_customs_info(self, params: dict, credentials: dict) -> dict:
        info_id = _seg(params, "customs_info_id")
        data = self._request("GET", f"/customs_infos/{info_id}", credentials)
        return {"customs_info": data}

    # ── Shipments ────────────────────────────────────────────────

    def _create_shipment(self, params: dict, credentials: dict) -> dict:
        shipment = _shipment_body(params)
        data = self._request(
            "POST", "/shipments", credentials, json_body={"shipment": shipment}
        )
        return {"shipment": data}

    def _create_and_buy_shipment(self, params: dict, credentials: dict) -> dict:
        _require(params, "carrier_accounts", "service")
        shipment = _shipment_body(params)
        shipment["service"] = params["service"]
        shipment.update(_pick(params, ("insurance", "end_shipper_id")))
        data = self._request(
            "POST",
            "/shipments",
            credentials,
            json_body={"shipment": shipment},
            retry=False,
        )
        return {"shipment": data}

    def _buy_shipment(self, params: dict, credentials: dict) -> dict:
        if not params.get("shipment_id") or not params.get("rate_id"):
            raise ExecutionError(BAD_REQUEST, "shipment_id and rate_id are required")
        shipment_id = _seg(params, "shipment_id")

        body: dict = {"rate": {"id": params["rate_id"]}}
        body.update(_pick(params, ("insurance", "carbon_offset", "end_shipper_id")))

        data = self._request(
            "POST",
            f"/shipments/{shipment_id}/buy",
            credentials,
            json_body=body,
            retry=False,
        )
        return {"shipment": data}

    def _get_shipment(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        data = self._request("GET", f"/shipments/{shipment_id}", credentials)
        return {"shipment": data}

    def _list_shipments(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/shipments",
            "shipments",
            params,
            credentials,
            (*_PAGE_KEYS, "purchased", "include_children"),
        )

    def _refund_shipment(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        data = self._request("POST", f"/shipments/{shipment_id}/refund", credentials)
        return {"shipment": data}

    def _convert_shipment_label(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "file_format")
        data = self._request(
            "GET",
            f"/shipments/{shipment_id}/label",
            credentials,
            query={"file_format": params["file_format"]},
        )
        return {"shipment": data}

    def _insure_shipment(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "amount")
        data = self._request(
            "POST",
            f"/shipments/{shipment_id}/insure",
            credentials,
            json_body={"amount": params["amount"]},
            retry=False,
        )
        return {"shipment": data}

    def _regenerate_rates(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        data = self._request("POST", f"/shipments/{shipment_id}/rerate", credentials)
        return {"rates": data.get("rates", [])}

    def _generate_shipment_form(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "type")
        form = _pick(params, ("type", "barcode", "line_items"))
        data = self._request(
            "POST",
            f"/shipments/{shipment_id}/forms",
            credentials,
            json_body={"form": form},
        )
        return {"shipment": data}

    def _get_rate(self, params: dict, credentials: dict) -> dict:
        rate_id = _seg(params, "rate_id")
        return {"rate": self._request("GET", f"/rates/{rate_id}", credentials)}

    def _get_stateless_rates(self, params: dict, credentials: dict) -> dict:
        shipment = _shipment_body(params, optional=("carrier_accounts", "reference"))
        shipment.update(_pick(params, ("service",)))
        data = self._request(
            "POST",
            f"{BETA_API_BASE}/rates",
            credentials,
            json_body={"shipment": shipment},
        )
        return {"rates": data.get("rates", [])}

    # ── SmartRate ────────────────────────────────────────────────

    def _get_smartrates(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        data = self._request("GET", f"/shipments/{shipment_id}/smartrate", credentials)
        return {"rates": data.get("result", [])}

    def _estimate_delivery_date(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "planned_ship_date")
        data = self._request(
            "GET",
            f"/shipments/{shipment_id}/smartrate/delivery_date",
            credentials,
            query={"planned_ship_date": params["planned_ship_date"]},
        )
        return {"rates": data.get("rates", [])}

    def _recommend_ship_date(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "desired_delivery_date")
        data = self._request(
            "GET",
            f"/shipments/{shipment_id}/smartrate/precision_shipping",
            credentials,
            query={"desired_delivery_date": params["desired_delivery_date"]},
        )
        return {"rates": data.get("rates", [])}

    def _estimate_deliver_by(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_zip", "to_zip", "planned_ship_date", "carriers")
        body = _pick(
            params,
            (
                "from_zip",
                "to_zip",
                "planned_ship_date",
                "carriers",
                "saturday_delivery",
            ),
        )
        data = self._request(
            "POST", "/smartrate/deliver_by", credentials, json_body=body
        )
        return {"estimate": data}

    def _estimate_deliver_on(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_zip", "to_zip", "desired_delivery_date", "carriers")
        body = _pick(
            params,
            (
                "from_zip",
                "to_zip",
                "desired_delivery_date",
                "carriers",
                "saturday_delivery",
            ),
        )
        data = self._request(
            "POST", "/smartrate/deliver_on", credentials, json_body=body
        )
        return {"estimate": data}

    # ── Luma ─────────────────────────────────────────────────────

    def _get_luma_promise(self, params: dict, credentials: dict) -> dict:
        _require(params, "ruleset_name", "planned_ship_date")
        shipment = _shipment_body(params, optional=())
        shipment.update(_pick(params, _LUMA_KEYS))
        data = self._request(
            "POST", "/luma/promise", credentials, json_body={"shipment": shipment}
        )
        return {"luma_info": data.get("luma_info", data)}

    def _create_and_buy_luma_shipment(self, params: dict, credentials: dict) -> dict:
        _require(params, "ruleset_name", "planned_ship_date")
        shipment = _shipment_body(params, optional=("carrier_accounts",))
        shipment.update(_pick(params, (*_LUMA_KEYS, "insurance", "persist_label")))
        data = self._request(
            "POST",
            "/shipments/luma",
            credentials,
            json_body={"shipment": shipment},
            retry=False,
        )
        return {"shipment": data}

    def _buy_shipment_luma(self, params: dict, credentials: dict) -> dict:
        shipment_id = _seg(params, "shipment_id")
        _require(params, "ruleset_name", "planned_ship_date")
        data = self._request(
            "POST",
            f"/shipments/{shipment_id}/luma",
            credentials,
            json_body=_pick(params, _LUMA_KEYS),
            retry=False,
        )
        return {"shipment": data}

    # ── Trackers ─────────────────────────────────────────────────

    def _track_shipment(self, params: dict, credentials: dict) -> dict:
        if params.get("tracker_id"):
            tracker_id = _seg(params, "tracker_id")
            data = self._request("GET", f"/trackers/{tracker_id}", credentials)
            return {"tracker": data}

        tracking_code = params.get("tracking_code")
        if not tracking_code:
            raise ExecutionError(BAD_REQUEST, "tracker_id or tracking_code is required")
        body = {"tracker": {"tracking_code": tracking_code}}
        if "carrier" in params:
            body["tracker"]["carrier"] = params["carrier"]
        if "is_return" in params:
            body["tracker"]["options"] = {"is_return": params["is_return"]}
        data = self._request("POST", "/trackers", credentials, json_body=body)
        return {"tracker": data}

    def _list_trackers(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/trackers",
            "trackers",
            params,
            credentials,
            (*_PAGE_KEYS, "tracking_code", "carrier"),
        )

    def _get_trackers_batch(self, params: dict, credentials: dict) -> dict:
        _require(params, "tracking_codes")
        data = self._request(
            "POST",
            "/trackers/batch",
            credentials,
            json_body={"tracking_codes": params["tracking_codes"]},
        )
        return {"trackers": data.get("trackers", [])}

    def _delete_tracker(self, params: dict, credentials: dict) -> dict:
        tracker_id = _seg(params, "tracker_id")
        self._request("DELETE", f"/trackers/{tracker_id}", credentials)
        return {"deleted": True, "tracker_id": params["tracker_id"]}

    # ── Batches and scan forms ───────────────────────────────────

    def _create_batch(self, params: dict, credentials: dict) -> dict:
        batch = _pick(params, ("reference",))
        if "shipments" in params:
            batch["shipments"] = [_ref_or_inline(s) for s in params["shipments"]]
        data = self._request(
            "POST", "/batches", credentials, json_body={"batch": batch}
        )
        return {"batch": data}

    def _list_batches(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/batches", "batches", params, credentials, (*_PAGE_KEYS, "sort")
        )

    def _get_batch(self, params: dict, credentials: dict) -> dict:
        batch_id = _seg(params, "batch_id")
        return {"batch": self._request("GET", f"/batches/{batch_id}", credentials)}

    def _add_batch_shipments(self, params: dict, credentials: dict) -> dict:
        return self._batch_shipments("add_shipments", params, credentials)

    def _remove_batch_shipments(self, params: dict, credentials: dict) -> dict:
        return self._batch_shipments("remove_shipments", params, credentials)

    def _batch_shipments(self, action: str, params: dict, credentials: dict) -> dict:
        batch_id = _seg(params, "batch_id")
        _require(params, "shipment_ids")
        body = {"shipments": [{"id": sid} for sid in params["shipment_ids"]]}
        data = self._request(
            "POST", f"/batches/{batch_id}/{action}", credentials, json_body=body
        )
        return {"batch": data}

    def _buy_batch(self, params: dict, credentials: dict) -> dict:
        batch_id = _seg(params, "batch_id")
        data = self._request(
            "POST", f"/batches/{batch_id}/buy", credentials, retry=False
        )
        return {"batch": data}

    def _generate_batch_label(self, params: dict, credentials: dict) -> dict:
        batch_id = _seg(params, "batch_id")
        _require(params, "file_format")
        data = self._request(
            "POST",
            f"/batches/{batch_id}/label",
            credentials,
            json_body={"file_format": params["file_format"]},
        )
        return {"batch": data}

    def _create_batch_scan_form(self, params: dict, credentials: dict) -> dict:
        batch_id = _seg(params, "batch_id")
        data = self._request("POST", f"/batches/{batch_id}/scan_form", credentials)
        return {"batch": data}

    def _create_scan_form(self, params: dict, credentials: dict) -> dict:
        _require(params, "shipment_ids")
        body = {"shipments": [{"id": sid} for sid in params["shipment_ids"]]}
        data = self._request("POST", "/scan_forms", credentials, json_body=body)
        return {"scan_form": data}

    def _list_scan_forms(self, params: dict, credentials: dict) -> dict:
        return self._list("/scan_forms", "scan_forms", params, credentials)

    def _get_scan_form(self, params: dict, credentials: dict) -> dict:
        scan_form_id = _seg(params, "scan_form_id")
        data = self._request("GET", f"/scan_forms/{scan_form_id}", credentials)
        return {"scan_form": data}

    # ── Pickups ──────────────────────────────────────────────────

    def _create_pickup(self, params: dict, credentials: dict) -> dict:
        for field in ("min_datetime", "max_datetime", "address"):
            if not params.get(field):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        if not params.get("shipment_id") and not params.get("batch_id"):
            raise ExecutionError(BAD_REQUEST, "shipment_id is required (or batch_id)")

        pickup: dict = {
            "min_datetime": params["min_datetime"],
            "max_datetime": params["max_datetime"],
            "address": _ref_or_inline(params["address"]),
        }
        if params.get("shipment_id"):
            pickup["shipment"] = {"id": params["shipment_id"]}
        if params.get("batch_id"):
            pickup["batch"] = {"id": params["batch_id"]}
        pickup.update(
            _pick(
                params,
                ("is_account_address", "instructions", "reference", "carrier_accounts"),
            )
        )

        data = self._request(
            "POST", "/pickups", credentials, json_body={"pickup": pickup}
        )
        return {"pickup": data}

    def _buy_pickup(self, params: dict, credentials: dict) -> dict:
        pickup_id = _seg(params, "pickup_id")
        _require(params, "carrier", "service")
        data = self._request(
            "POST",
            f"/pickups/{pickup_id}/buy",
            credentials,
            json_body=_pick(params, ("carrier", "service")),
            retry=False,
        )
        return {"pickup": data}

    def _cancel_pickup(self, params: dict, credentials: dict) -> dict:
        pickup_id = _seg(params, "pickup_id")
        data = self._request("POST", f"/pickups/{pickup_id}/cancel", credentials)
        return {"pickup": data}

    def _list_pickups(self, params: dict, credentials: dict) -> dict:
        return self._list("/pickups", "pickups", params, credentials)

    def _get_pickup(self, params: dict, credentials: dict) -> dict:
        pickup_id = _seg(params, "pickup_id")
        return {"pickup": self._request("GET", f"/pickups/{pickup_id}", credentials)}

    # ── Orders ───────────────────────────────────────────────────

    def _create_order(self, params: dict, credentials: dict) -> dict:
        order = _order_body(params)
        data = self._request("POST", "/orders", credentials, json_body={"order": order})
        return {"order": data}

    def _create_and_buy_order(self, params: dict, credentials: dict) -> dict:
        _require(params, "carrier_accounts", "service")
        order = _order_body(params)
        order["service"] = params["service"]
        data = self._request(
            "POST", "/orders", credentials, json_body={"order": order}, retry=False
        )
        return {"order": data}

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        return {"order": self._request("GET", f"/orders/{order_id}", credentials)}

    def _buy_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        _require(params, "carrier", "service")
        data = self._request(
            "POST",
            f"/orders/{order_id}/buy",
            credentials,
            json_body=_pick(params, ("carrier", "service")),
            retry=False,
        )
        return {"order": data}

    # ── Refunds and insurance ────────────────────────────────────

    def _create_refund(self, params: dict, credentials: dict) -> dict:
        _require(params, "carrier", "tracking_codes")
        body = {"refund": _pick(params, ("carrier", "tracking_codes"))}
        data = self._request("POST", "/refunds", credentials, json_body=body)
        return {"refunds": data if isinstance(data, list) else data.get("refunds", [])}

    def _list_refunds(self, params: dict, credentials: dict) -> dict:
        return self._list("/refunds", "refunds", params, credentials)

    def _get_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        return {"refund": self._request("GET", f"/refunds/{refund_id}", credentials)}

    def _create_insurance(self, params: dict, credentials: dict) -> dict:
        _require(params, "tracking_code", "amount")
        insurance = _pick(params, ("tracking_code", "carrier", "amount", "reference"))
        for key in ("to_address", "from_address"):
            if params.get(key):
                insurance[key] = _ref_or_inline(params[key])
        data = self._request(
            "POST",
            "/insurances",
            credentials,
            json_body={"insurance": insurance},
            retry=False,
        )
        return {"insurance": data}

    def _list_insurances(self, params: dict, credentials: dict) -> dict:
        return self._list("/insurances", "insurances", params, credentials)

    def _get_insurance(self, params: dict, credentials: dict) -> dict:
        insurance_id = _seg(params, "insurance_id")
        data = self._request("GET", f"/insurances/{insurance_id}", credentials)
        return {"insurance": data}

    def _refund_insurance(self, params: dict, credentials: dict) -> dict:
        insurance_id = _seg(params, "insurance_id")
        data = self._request("POST", f"/insurances/{insurance_id}/refund", credentials)
        return {"insurance": data}

    # ── Claims ───────────────────────────────────────────────────

    def _create_claim(self, params: dict, credentials: dict) -> dict:
        _require(
            params, "tracking_code", "type", "amount", "description", "contact_email"
        )
        body = _pick(
            params,
            (
                "tracking_code",
                "type",
                "amount",
                "description",
                "recipient_name",
                "contact_email",
                "reference",
                "email_evidence_attachments",
                "invoice_attachments",
                "supporting_documentation_attachments",
            ),
        )
        return {"claim": self._request("POST", "/claims", credentials, json_body=body)}

    def _list_claims(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/claims", "claims", params, credentials, (*_PAGE_KEYS, "type", "status")
        )

    def _get_claim(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "claim_id")
        return {"claim": self._request("GET", f"/claims/{claim_id}", credentials)}

    def _cancel_claim(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "claim_id")
        data = self._request("POST", f"/claims/{claim_id}/cancel", credentials)
        return {"claim": data}

    def _list_claim_messages(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "claim_id")
        return self._list(
            f"/claims/{claim_id}/messages",
            "messages",
            params,
            credentials,
            ("page_size", "before_id", "after_id"),
        )

    def _create_claim_message(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "claim_id")
        _require(params, "idempotency_key")
        if not params.get("body") and not params.get("attachments"):
            raise ExecutionError(BAD_REQUEST, "body or attachments is required")
        body = _pick(params, ("body", "attachments", "idempotency_key"))
        data = self._request(
            "POST", f"/claims/{claim_id}/messages", credentials, json_body=body
        )
        return {"message": data}

    def _get_claim_payout_report(self, params: dict, credentials: dict) -> dict:
        month = params.get("month")
        if not isinstance(month, str) or not _MONTH_RE.match(month):
            raise ExecutionError(BAD_REQUEST, "month must be in YYYY-MM format")
        data = self._request("GET", f"/claim_payout_reports/{month}", credentials)
        return {"payout_report": data}

    # ── USPS carrier claims ──────────────────────────────────────

    def _list_usps_claims(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/carrier_claims/usps_claims",
            "usps_claims",
            params,
            credentials,
            (
                "page_size",
                "before_id",
                "after_id",
                "status",
                "claim_type",
                "tracking_code",
                "shipment_id",
                "include_children",
            ),
        )

    def _list_usps_claims_needing_info(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/carrier_claims/usps_claims/needs_info",
            "usps_claims",
            params,
            credentials,
            ("page_size", "before_id", "after_id", "include_children"),
        )

    def _get_usps_claim(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "usps_claim_id")
        data = self._request(
            "GET",
            f"/carrier_claims/usps_claims/{claim_id}",
            credentials,
            query=_pick(params, ("include_children",)),
        )
        return {"usps_claim": data}

    def _create_usps_claim(self, params: dict, credentials: dict) -> dict:
        _require(params, "tracking_code")
        body = _pick(params, ("tracking_code", "claim_type", "shipment_id"))
        data = self._request(
            "POST", "/carrier_claims/usps_claims", credentials, json_body=body
        )
        return {"usps_claim": data}

    def _submit_usps_claim_evidence(self, params: dict, credentials: dict) -> dict:
        claim_id = _seg(params, "usps_claim_id")
        _require(params, "product_value")
        data = self._request(
            "POST",
            f"/carrier_claims/usps_claims/{claim_id}/evidence",
            credentials,
            json_body={"product_value": params["product_value"]},
            query=_pick(params, ("include_children",)),
        )
        return {"usps_claim": data}

    def _submit_usps_claims_evidence_bulk(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "claims")
        claims = [
            {"id": c.get("id"), "product_value": c.get("product_value")}
            for c in params["claims"]
        ]
        data = self._request(
            "POST",
            "/carrier_claims/usps_claims/evidence",
            credentials,
            json_body={"claims": claims},
            query=_pick(params, ("include_children",)),
        )
        return {
            "summary": data.get("summary"),
            "usps_claims": data.get("usps_claims", []),
            "failed_claims": data.get("failed_claims", {}),
        }

    # ── Events ───────────────────────────────────────────────────

    def _list_events(self, params: dict, credentials: dict) -> dict:
        return self._list("/events", "events", params, credentials)

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        return {"event": self._request("GET", f"/events/{event_id}", credentials)}

    def _list_event_payloads(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        data = self._request("GET", f"/events/{event_id}/payloads", credentials)
        return {"payloads": [_scrub_payload(p) for p in data.get("payloads", [])]}

    def _get_event_payload(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        payload_id = _seg(params, "payload_id")
        data = self._request(
            "GET", f"/events/{event_id}/payloads/{payload_id}", credentials
        )
        return {"payload": _scrub_payload(data)}

    # ── Webhooks ─────────────────────────────────────────────────

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "url")
        webhook = _pick(params, ("url", "webhook_secret", "custom_headers"))
        data = self._request(
            "POST", "/webhooks", credentials, json_body={"webhook": webhook}
        )
        return {"webhook": _scrub_webhook(data)}

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/webhooks", credentials)
        return {"webhooks": [_scrub_webhook(w) for w in data.get("webhooks", [])]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        data = self._request("GET", f"/webhooks/{webhook_id}", credentials)
        return {"webhook": _scrub_webhook(data)}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        data = self._request(
            "PATCH",
            f"/webhooks/{webhook_id}",
            credentials,
            json_body=_pick(params, ("webhook_secret", "custom_headers")),
        )
        return {"webhook": _scrub_webhook(data)}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        self._request("DELETE", f"/webhooks/{webhook_id}", credentials)
        return {"deleted": True, "webhook_id": params["webhook_id"]}

    # ── Reports ──────────────────────────────────────────────────

    def _create_report(self, params: dict, credentials: dict) -> dict:
        report_type = _report_type(params)
        _require(params, "start_date", "end_date")
        body = _pick(
            params,
            (
                "start_date",
                "end_date",
                "include_children",
                "send_email",
                "columns",
                "additional_columns",
            ),
        )
        data = self._request(
            "POST", f"/reports/{report_type}", credentials, json_body=body
        )
        return {"report": data}

    def _list_reports(self, params: dict, credentials: dict) -> dict:
        report_type = _report_type(params)
        return self._list(
            f"/reports/{report_type}",
            "reports",
            params,
            credentials,
            ("page_size", "before_id", "after_id"),
        )

    def _get_report(self, params: dict, credentials: dict) -> dict:
        report_id = _seg(params, "report_id")
        return {"report": self._request("GET", f"/reports/{report_id}", credentials)}

    # ── End shippers ─────────────────────────────────────────────

    def _create_end_shipper(self, params: dict, credentials: dict) -> dict:
        body = _end_shipper_body(params)
        data = self._request("POST", "/end_shippers", credentials, json_body=body)
        return {"end_shipper": data}

    def _list_end_shippers(self, params: dict, credentials: dict) -> dict:
        return self._list(
            "/end_shippers",
            "end_shippers",
            params,
            credentials,
            ("page_size", "after_id"),
        )

    def _get_end_shipper(self, params: dict, credentials: dict) -> dict:
        end_shipper_id = _seg(params, "end_shipper_id")
        data = self._request("GET", f"/end_shippers/{end_shipper_id}", credentials)
        return {"end_shipper": data}

    def _update_end_shipper(self, params: dict, credentials: dict) -> dict:
        end_shipper_id = _seg(params, "end_shipper_id")
        body = _end_shipper_body(params)
        data = self._request(
            "PUT", f"/end_shippers/{end_shipper_id}", credentials, json_body=body
        )
        return {"end_shipper": data}

    # ── Carrier accounts and metadata ────────────────────────────

    def _list_carrier_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/carrier_accounts", credentials)
        # EasyPost returns a bare array for this endpoint.
        accounts = data if isinstance(data, list) else data.get("carrier_accounts", [])
        return {"carrier_accounts": [_scrub_carrier_account(a) for a in accounts]}

    def _get_carrier_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "carrier_account_id")
        data = self._request("GET", f"/carrier_accounts/{account_id}", credentials)
        return {"carrier_account": _scrub_carrier_account(data)}

    def _create_carrier_account(self, params: dict, credentials: dict) -> dict:
        _require(params, "type", "credentials")
        if params["type"] in _CUSTOM_WORKFLOW_CARRIER_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"{params['type']} uses a custom registration flow; "
                "connect it in the EasyPost dashboard",
            )
        account = _pick(
            params,
            ("type", "description", "reference", "credentials", "test_credentials"),
        )
        data = self._request(
            "POST",
            "/carrier_accounts",
            credentials,
            json_body={"carrier_account": account},
        )
        return {"carrier_account": _scrub_carrier_account(data)}

    def _update_carrier_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "carrier_account_id")
        account = _pick(
            params, ("description", "reference", "credentials", "test_credentials")
        )
        data = self._request(
            "PATCH",
            f"/carrier_accounts/{account_id}",
            credentials,
            json_body={"carrier_account": account},
        )
        return {"carrier_account": _scrub_carrier_account(data)}

    def _delete_carrier_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "carrier_account_id")
        self._request("DELETE", f"/carrier_accounts/{account_id}", credentials)
        return {"deleted": True, "carrier_account_id": params["carrier_account_id"]}

    def _list_carrier_types(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/carrier_types", credentials)
        types = data if isinstance(data, list) else data.get("carrier_types", [])
        return {"carrier_types": types}

    def _get_carrier_metadata(self, params: dict, credentials: dict) -> dict:
        query = {
            key: ",".join(params[key])
            for key in ("carriers", "types")
            if params.get(key)
        }
        data = self._request("GET", "/metadata/carriers", credentials, query=query)
        return {"carriers": data.get("carriers", [])}

    # ── Users and API keys ───────────────────────────────────────

    def _get_user(self, params: dict, credentials: dict) -> dict:
        path = "/users"
        if params.get("user_id"):
            path = f"/users/{_seg(params, 'user_id')}"
        return {"user": _mask_api_keys(self._request("GET", path, credentials))}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        if not user_id:
            user_id = self._request("GET", "/users", credentials).get("id")
            if not user_id:
                raise ExecutionError(
                    UPSTREAM_ERROR, "could not resolve authenticated user"
                )
            params = {**params, "user_id": user_id}
        user = _pick(
            params,
            (
                "name",
                "phone_number",
                "recharge_amount",
                "secondary_recharge_amount",
                "recharge_threshold",
            ),
        )
        data = self._request(
            "PATCH",
            f"/users/{_seg(params, 'user_id')}",
            credentials,
            json_body={"user": user},
        )
        return {"user": _mask_api_keys(data)}

    def _update_brand(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        brand = _pick(
            params,
            (
                "background_color",
                "color",
                "logo",
                "logo_href",
                "ad",
                "ad_href",
                "theme",
            ),
        )
        data = self._request(
            "PATCH", f"/users/{user_id}/brand", credentials, json_body={"brand": brand}
        )
        return {"brand": data}

    def _create_child_user(self, params: dict, credentials: dict) -> dict:
        user = _pick(params, ("name",))
        data = self._request("POST", "/users", credentials, json_body={"user": user})
        return {"user": _mask_api_keys(data)}

    def _list_child_users(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/users/children",
            credentials,
            query=_pick(params, ("page_size", "after_id")),
        )
        return {
            "children": _mask_api_keys(data.get("children", [])),
            "has_more": data.get("has_more", False),
        }

    def _delete_child_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._request("DELETE", f"/users/{user_id}", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/api_keys", credentials)
        masked = _mask_api_keys(data)
        return {"keys": masked.get("keys", []), "children": masked.get("children", [])}

    def _enable_api_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "api_key_id")
        data = self._request("POST", f"/api_keys/{key_id}/enable", credentials)
        return {"api_key": _mask_api_keys(data)}

    def _disable_api_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "api_key_id")
        data = self._request("POST", f"/api_keys/{key_id}/disable", credentials)
        return {"api_key": _mask_api_keys(data)}

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "api_key_id")
        self._request("DELETE", f"/api_keys/{key_id}", credentials)
        return {"deleted": True, "api_key_id": params["api_key_id"]}

    # ── Billing ──────────────────────────────────────────────────

    def _list_payment_methods(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/payment_methods", credentials)
        return {
            "primary_payment_method": data.get("primary_payment_method"),
            "secondary_payment_method": data.get("secondary_payment_method"),
        }

    def _fund_wallet(self, params: dict, credentials: dict) -> dict:
        amount = str(params.get("amount", ""))
        if not amount.isdigit() or int(amount) <= 0:
            raise ExecutionError(
                BAD_REQUEST, "amount must be a positive integer of cents"
            )
        path = self._payment_method_path(params, credentials)
        self._request(
            "POST",
            f"{path}/charges",
            credentials,
            json_body={"amount": amount},
            retry=False,
        )
        return {"funded": True, "amount": amount, "priority": params["priority"]}

    def _delete_payment_method(self, params: dict, credentials: dict) -> dict:
        path = self._payment_method_path(params, credentials)
        self._request("DELETE", path, credentials)
        return {"deleted": True, "priority": params["priority"]}

    def _payment_method_path(self, params: dict, credentials: dict) -> str:
        priority = params.get("priority")
        if priority not in ("primary", "secondary"):
            raise ExecutionError(BAD_REQUEST, "priority must be primary or secondary")
        methods = self._request("GET", "/payment_methods", credentials)
        method = methods.get(f"{priority}_payment_method") or {}
        if not method.get("id"):
            raise ExecutionError(NOT_FOUND, f"no {priority} payment method on file")
        method_id = _seg({"id": method["id"]}, "id")
        is_bank = method.get("object") == "BankAccount" or method["id"].startswith(
            "bank_"
        )
        return f"/{'bank_accounts' if is_bank else 'credit_cards'}/{method_id}"


_LUMA_KEYS = ("ruleset_name", "planned_ship_date", "deliver_by_date")

_CAPABILITY_NAMES = frozenset(
    (
        "create_address",
        "create_and_verify_address",
        "verify_address",
        "get_address",
        "list_addresses",
        "create_parcel",
        "get_parcel",
        "create_customs_item",
        "get_customs_item",
        "create_customs_info",
        "get_customs_info",
        "create_shipment",
        "create_and_buy_shipment",
        "buy_shipment",
        "get_shipment",
        "list_shipments",
        "refund_shipment",
        "convert_shipment_label",
        "insure_shipment",
        "regenerate_rates",
        "generate_shipment_form",
        "get_rate",
        "get_stateless_rates",
        "get_smartrates",
        "estimate_delivery_date",
        "recommend_ship_date",
        "estimate_deliver_by",
        "estimate_deliver_on",
        "get_luma_promise",
        "create_and_buy_luma_shipment",
        "buy_shipment_luma",
        "track_shipment",
        "list_trackers",
        "get_trackers_batch",
        "delete_tracker",
        "create_batch",
        "list_batches",
        "get_batch",
        "add_batch_shipments",
        "remove_batch_shipments",
        "buy_batch",
        "generate_batch_label",
        "create_batch_scan_form",
        "create_scan_form",
        "list_scan_forms",
        "get_scan_form",
        "create_pickup",
        "buy_pickup",
        "cancel_pickup",
        "list_pickups",
        "get_pickup",
        "create_order",
        "create_and_buy_order",
        "get_order",
        "buy_order",
        "create_refund",
        "list_refunds",
        "get_refund",
        "create_insurance",
        "list_insurances",
        "get_insurance",
        "refund_insurance",
        "create_claim",
        "list_claims",
        "get_claim",
        "cancel_claim",
        "list_claim_messages",
        "create_claim_message",
        "get_claim_payout_report",
        "list_usps_claims",
        "list_usps_claims_needing_info",
        "get_usps_claim",
        "create_usps_claim",
        "submit_usps_claim_evidence",
        "submit_usps_claims_evidence_bulk",
        "list_events",
        "get_event",
        "list_event_payloads",
        "get_event_payload",
        "create_webhook",
        "list_webhooks",
        "get_webhook",
        "update_webhook",
        "delete_webhook",
        "create_report",
        "list_reports",
        "get_report",
        "create_end_shipper",
        "list_end_shippers",
        "get_end_shipper",
        "update_end_shipper",
        "list_carrier_accounts",
        "get_carrier_account",
        "create_carrier_account",
        "update_carrier_account",
        "delete_carrier_account",
        "list_carrier_types",
        "get_carrier_metadata",
        "get_user",
        "update_user",
        "update_brand",
        "create_child_user",
        "list_child_users",
        "delete_child_user",
        "list_api_keys",
        "enable_api_key",
        "disable_api_key",
        "delete_api_key",
        "list_payment_methods",
        "fund_wallet",
        "delete_payment_method",
    )
)


def _pick(params: dict, keys: Iterable[str]) -> dict:
    return {k: params[k] for k in keys if k in params}


def _require(params: dict, *fields: str) -> None:
    for field in fields:
        if params.get(field) in (None, "", []):
            raise ExecutionError(BAD_REQUEST, f"{field} is required")


def _seg(params: dict, field: str) -> str:
    """Return ``params[field]`` escaped for use as a single URL path segment."""
    value = params.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ExecutionError(BAD_REQUEST, f"{field} is required")
    if value in (".", "..") or any(c in value for c in "/\\?#"):
        raise ExecutionError(BAD_REQUEST, f"{field} is not a valid EasyPost ID")
    return quote(value, safe="")


def _report_type(params: dict) -> str:
    report_type = params.get("type")
    if report_type not in _REPORT_TYPES:
        raise ExecutionError(
            BAD_REQUEST, f"type must be one of: {', '.join(sorted(_REPORT_TYPES))}"
        )
    return report_type


def _shipment_body(
    params: dict,
    optional: Iterable[str] = (
        "customs_info",
        "options",
        "reference",
        "carrier_accounts",
        "is_return",
        "tax_identifiers",
    ),
) -> dict:
    for required in ("to_address", "from_address", "parcel"):
        if not params.get(required):
            raise ExecutionError(
                BAD_REQUEST, f"{required} is required (id or inline object)"
            )
    shipment: dict = {
        "to_address": _ref_or_inline(params["to_address"]),
        "from_address": _ref_or_inline(params["from_address"]),
        "parcel": _ref_or_inline(params["parcel"]),
    }
    if params.get("return_address"):
        shipment["return_address"] = _ref_or_inline(params["return_address"])
    shipment.update(_pick(params, optional))
    return shipment


def _order_body(params: dict) -> dict:
    _require(params, "to_address", "from_address", "shipments")
    order: dict = {
        "to_address": _ref_or_inline(params["to_address"]),
        "from_address": _ref_or_inline(params["from_address"]),
        "shipments": params["shipments"],
    }
    if params.get("return_address"):
        order["return_address"] = _ref_or_inline(params["return_address"])
    order.update(_pick(params, ("customs_info", "carrier_accounts", "reference")))
    return order


def _end_shipper_body(params: dict) -> dict:
    _require(params, "street1", "city", "state", "zip", "country", "phone", "email")
    if not params.get("name") and not params.get("company"):
        raise ExecutionError(BAD_REQUEST, "name or company is required")
    address = _pick(params, [f for f in _ADDRESS_FIELDS if f != "residential"])
    return {"address": address}


def _scrub_carrier_account(account: Any) -> Any:
    # credentials / test_credentials: carrier login secrets (passwords, API keys).
    cleaned = scrub.drop(account, ["credentials", "test_credentials"])
    if isinstance(cleaned, dict) and isinstance(cleaned.get("fields"), dict):
        cleaned = {**cleaned, "fields": _mask_secret_fields(cleaned["fields"])}
    return cleaned


def _mask_secret_fields(node: Any) -> Any:
    if isinstance(node, dict):
        if node.get("visibility") in _MASKED_VISIBILITY and "value" in node:
            return {**node, "value": "***"}
        return {k: _mask_secret_fields(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_mask_secret_fields(v) for v in node]
    return node


def _scrub_webhook(webhook: Any) -> Any:
    # webhook_secret: HMAC signing secret for deliveries.
    cleaned = scrub.drop(webhook, ["webhook_secret"])
    if isinstance(cleaned, dict) and isinstance(cleaned.get("custom_headers"), list):
        # custom_headers[].value: often carries auth tokens for the receiver.
        cleaned = {
            **cleaned,
            "custom_headers": [
                scrub.mask(h, "value") for h in cleaned["custom_headers"]
            ],
        }
    return cleaned


def _scrub_payload(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    cleaned = dict(payload)
    headers = cleaned.get("request_headers")
    if isinstance(headers, dict):
        # request_headers: outgoing webhook headers, incl. custom auth headers.
        cleaned["request_headers"] = {
            k: v if str(k).lower() in _SAFE_PAYLOAD_HEADERS else "***"
            for k, v in headers.items()
        }
    if isinstance(cleaned.get("request_url"), str):
        # request_url: may embed basic-auth user:password for the receiver.
        cleaned["request_url"] = _strip_userinfo(cleaned["request_url"])
    return cleaned


def _strip_userinfo(url: str) -> str:
    parts = urlsplit(url)
    if "@" not in parts.netloc:
        return url
    return urlunsplit(parts._replace(netloc=parts.netloc.rsplit("@", 1)[1]))


def _mask_api_keys(node: Any) -> Any:
    # key: raw EasyPost API key material on ApiKey objects.
    if isinstance(node, dict):
        masked = {k: _mask_api_keys(v) for k, v in node.items()}
        if isinstance(masked.get("key"), str):
            masked = scrub.mask(masked, "key")
        return masked
    if isinstance(node, list):
        return [_mask_api_keys(v) for v in node]
    return node


def _ref_or_inline(value: Any) -> Any:
    """Accept either an EasyPost resource ID (e.g. ``adr_xxx``) or an inline object."""
    if isinstance(value, str):
        return {"id": value}
    return value
