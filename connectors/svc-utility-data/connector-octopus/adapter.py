"""Octopus Energy connector adapter — pure business logic, no gRPC/proto.

Octopus Energy REST API v1. Auth: HTTP Basic with API key as username and an
empty password. Public product/tariff endpoints are unauthenticated; account
and consumption endpoints require the customer's API key.

The Kraken GraphQL API at ``/v1/graphql/`` is reached with the same API key:
``obtainKrakenToken`` exchanges it for a short-lived JWT that is sent as the raw
``Authorization`` header. GraphQL errors arrive as HTTP 200 with an ``errors``
array and are mapped to ExecutionError codes here.

Docs: https://developer.octopus.energy/rest/
"""

import hashlib
import time
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://api.octopus.energy/v1"
GRAPHQL_PATH = "/graphql/"
TOKEN_REUSE_MARGIN_SECONDS = 300
MAX_PAYMENT_DAY = 28
DEFAULT_BRAND = "OCTOPUS_ENERGY"


class OctopusAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )
        self._token_cache: dict[str, tuple[str, float]] = {}

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "octopus.get_viewer", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "octopus.get_account": self._get_account,
            "octopus.list_electricity_meter_points": self._list_electricity_meter_points,
            "octopus.list_gas_meter_points": self._list_gas_meter_points,
            "octopus.get_electricity_consumption": self._get_electricity_consumption,
            "octopus.get_gas_consumption": self._get_gas_consumption,
            "octopus.list_products": self._list_products,
            "octopus.get_product": self._get_product,
            "octopus.get_electricity_standard_unit_rates": self._get_electricity_standard_unit_rates,
            "octopus.get_electricity_standing_charges": self._get_electricity_standing_charges,
            "octopus.get_grid_supply_point": self._get_grid_supply_point,
            "octopus.list_grid_supply_points": self._list_grid_supply_points,
            "octopus.get_electricity_meter_point": self._get_electricity_meter_point,
            "octopus.get_electricity_day_unit_rates": self._get_electricity_day_unit_rates,
            "octopus.get_electricity_night_unit_rates": self._get_electricity_night_unit_rates,
            "octopus.get_electricity_ev_device_peak_unit_rates": self._get_electricity_ev_device_peak_unit_rates,
            "octopus.get_electricity_ev_device_off_peak_unit_rates": self._get_electricity_ev_device_off_peak_unit_rates,
            "octopus.get_gas_standard_unit_rates": self._get_gas_standard_unit_rates,
            "octopus.get_gas_standing_charges": self._get_gas_standing_charges,
            "octopus.get_viewer": self._get_viewer,
            "octopus.list_accounts": self._list_accounts,
            "octopus.get_account_balance": self._get_account_balance,
            "octopus.list_bills": self._list_bills,
            "octopus.list_transactions": self._list_transactions,
            "octopus.list_electricity_meters": self._list_electricity_meters,
            "octopus.list_gas_meters": self._list_gas_meters,
            "octopus.list_electricity_meter_readings": self._list_electricity_meter_readings,
            "octopus.list_gas_meter_readings": self._list_gas_meter_readings,
            "octopus.list_smart_meter_devices": self._list_smart_meter_devices,
            "octopus.get_smart_meter_telemetry": self._get_smart_meter_telemetry,
            "octopus.list_flex_devices": self._list_flex_devices,
            "octopus.list_planned_dispatches": self._list_planned_dispatches,
            "octopus.list_completed_dispatches": self._list_completed_dispatches,
            "octopus.get_octoplus_account_info": self._get_octoplus_account_info,
            "octopus.list_agreements": self._list_agreements,
            "octopus.list_agreement_rates": self._list_agreement_rates,
            "octopus.list_applicable_rates": self._list_applicable_rates,
            "octopus.get_balance_forecast": self._get_balance_forecast,
            "octopus.list_payment_plans": self._list_payment_plans,
            "octopus.list_payment_schedules": self._list_payment_schedules,
            "octopus.list_direct_debit_instructions": self._list_direct_debit_instructions,
            "octopus.list_payment_methods": self._list_payment_methods,
            "octopus.list_ledgers": self._list_ledgers,
            "octopus.get_refund_eligibility": self._get_refund_eligibility,
            "octopus.list_annual_statements": self._list_annual_statements,
            "octopus.get_annual_electricity_consumption": self._get_annual_electricity_consumption,
            "octopus.get_annual_gas_consumption": self._get_annual_gas_consumption,
            "octopus.list_properties": self._list_properties,
            "octopus.list_measurements": self._list_measurements,
            "octopus.get_carbon_intensity_forecast": self._get_carbon_intensity_forecast,
            "octopus.get_solar_generation_estimate": self._get_solar_generation_estimate,
            "octopus.list_energy_products": self._list_energy_products,
            "octopus.get_energy_product": self._get_energy_product,
            "octopus.get_heat_pump_status": self._get_heat_pump_status,
            "octopus.get_heat_pump_device": self._get_heat_pump_device,
            "octopus.list_prepay_payments": self._list_prepay_payments,
            "octopus.get_electricity_prepay_ledgers": self._get_electricity_prepay_ledgers,
            "octopus.get_gas_prepay_ledgers": self._get_gas_prepay_ledgers,
            "octopus.list_product_enrolments": self._list_product_enrolments,
            "octopus.list_campaigns": self._list_campaigns,
            "octopus.list_active_campaign_offers": self._list_active_campaign_offers,
            "octopus.list_vouchers": self._list_vouchers,
            "octopus.get_loyalty_points_balance": self._get_loyalty_points_balance,
            "octopus.list_referrals": self._list_referrals,
            "octopus.get_weekly_usage_insights": self._get_weekly_usage_insights,
            "octopus.get_winter_gas_comparison": self._get_winter_gas_comparison,
            "octopus.list_account_events": self._list_account_events,
            "octopus.get_comms_preferences": self._get_comms_preferences,
            "octopus.get_smart_meter_data_preferences": self._get_smart_meter_data_preferences,
            "octopus.get_rate_limit_info": self._get_rate_limit_info,
            "octopus.get_kraken_version": self._get_kraken_version,
            "octopus.submit_electricity_meter_reading": self._submit_electricity_meter_reading,
            "octopus.submit_gas_meter_reading": self._submit_gas_meter_reading,
            "octopus.set_flex_device_preferences": self._set_flex_device_preferences,
            "octopus.update_boost_charge": self._update_boost_charge,
            "octopus.update_flex_device_smart_control": self._update_flex_device_smart_control,
            "octopus.update_flex_device_grid_export": self._update_flex_device_grid_export,
            "octopus.list_available_products": self._list_available_products,
            "octopus.list_product_switch_dates": self._list_product_switch_dates,
            "octopus.join_octoplus": self._join_octoplus,
            "octopus.redeem_loyalty_points": self._redeem_loyalty_points,
            "octopus.update_billing_email": self._update_billing_email,
            "octopus.update_billing_name": self._update_billing_name,
            "octopus.update_billing_address": self._update_billing_address,
            "octopus.update_comms_delivery_preference": self._update_comms_delivery_preference,
            "octopus.update_comms_preferences": self._update_comms_preferences,
            "octopus.update_smart_meter_data_preferences": self._update_smart_meter_data_preferences,
            "octopus.request_printed_bill": self._request_printed_bill,
            "octopus.create_refund_request": self._create_refund_request,
            "octopus.update_payment_schedule_amount": self._update_payment_schedule_amount,
            "octopus.update_payment_schedule_day": self._update_payment_schedule_day,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ---- Auth helpers ------------------------------------------------------

    def _authed_http(self, credentials: dict) -> tuple[HTTPClient, tuple[str, str]]:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        return self._http_factory(), (api_key, "")

    def _public_http(self) -> HTTPClient:
        return self._http_factory()

    # ---- Account ----------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        account_number = _segment(params, "account_number")
        http, auth = self._authed_http(credentials)
        payload = http.get_json(f"/accounts/{account_number}/", auth=auth)
        return {"account": payload or {}}

    def _list_electricity_meter_points(self, params: dict, credentials: dict) -> dict:
        return {
            "electricity_meter_points": _flatten_meter_points(
                self._get_account(params, credentials)["account"],
                "electricity_meter_points",
            )
        }

    def _list_gas_meter_points(self, params: dict, credentials: dict) -> dict:
        return {
            "gas_meter_points": _flatten_meter_points(
                self._get_account(params, credentials)["account"],
                "gas_meter_points",
            )
        }

    # ---- Consumption -------------------------------------------------------

    def _get_electricity_consumption(self, params: dict, credentials: dict) -> dict:
        mpan = _segment(params, "mpan")
        serial = _segment(params, "serial_number")
        http, auth = self._authed_http(credentials)
        query = _consumption_query(params)
        payload = http.get_json(
            f"/electricity-meter-points/{mpan}/meters/{serial}/consumption/",
            params=query or None,
            auth=auth,
        )
        return {
            "consumption": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
            "previous": payload.get("previous") if payload else None,
        }

    def _get_gas_consumption(self, params: dict, credentials: dict) -> dict:
        mprn = _segment(params, "mprn")
        serial = _segment(params, "serial_number")
        http, auth = self._authed_http(credentials)
        query = _consumption_query(params)
        payload = http.get_json(
            f"/gas-meter-points/{mprn}/meters/{serial}/consumption/",
            params=query or None,
            auth=auth,
        )
        return {
            "consumption": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
            "previous": payload.get("previous") if payload else None,
        }

    # ---- Products (public) -------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        http = self._public_http()
        query: dict[str, str] = {}
        if params.get("is_variable") is not None:
            query["is_variable"] = _bool_str(params["is_variable"])
        if params.get("is_green") is not None:
            query["is_green"] = _bool_str(params["is_green"])
        if params.get("is_tracker") is not None:
            query["is_tracker"] = _bool_str(params["is_tracker"])
        if params.get("is_prepay") is not None:
            query["is_prepay"] = _bool_str(params["is_prepay"])
        if params.get("is_business") is not None:
            query["is_business"] = _bool_str(params["is_business"])
        if params.get("is_historical") is not None:
            query["is_historical"] = _bool_str(params["is_historical"])
        if params.get("brand"):
            query["brand"] = str(params["brand"])
        if params.get("available_at"):
            query["available_at"] = str(params["available_at"])
        if params.get("page"):
            query["page"] = str(params["page"])
        payload = http.get_json("/products/", params=query or None)
        return {
            "products": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
            "previous": payload.get("previous") if payload else None,
        }

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_code = _segment(params, "product_code")
        http = self._public_http()
        query: dict[str, str] = {}
        if params.get("tariffs_active_at"):
            query["tariffs_active_at"] = str(params["tariffs_active_at"])
        payload = http.get_json(f"/products/{product_code}/", params=query or None)
        return {"product": payload or {}}

    # ---- Tariffs (public) --------------------------------------------------

    def _get_electricity_standard_unit_rates(
        self, params: dict, credentials: dict
    ) -> dict:
        product_code = _segment(params, "product_code")
        tariff_code = _segment(params, "tariff_code")
        http = self._public_http()
        query = _tariff_query(params)
        payload = http.get_json(
            f"/products/{product_code}/electricity-tariffs/{tariff_code}/standard-unit-rates/",
            params=query or None,
        )
        return {
            "rates": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
        }

    def _get_electricity_standing_charges(
        self, params: dict, credentials: dict
    ) -> dict:
        product_code = _segment(params, "product_code")
        tariff_code = _segment(params, "tariff_code")
        http = self._public_http()
        query = _tariff_query(params)
        payload = http.get_json(
            f"/products/{product_code}/electricity-tariffs/{tariff_code}/standing-charges/",
            params=query or None,
        )
        return {
            "charges": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
        }

    def _get_electricity_day_unit_rates(self, params: dict, credentials: dict) -> dict:
        return self._tariff_rates(params, "electricity-tariffs", "day-unit-rates")

    def _get_electricity_night_unit_rates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._tariff_rates(params, "electricity-tariffs", "night-unit-rates")

    def _get_electricity_ev_device_peak_unit_rates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._tariff_rates(
            params, "electricity-tariffs", "ev-device-peak-unit-rates"
        )

    def _get_electricity_ev_device_off_peak_unit_rates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._tariff_rates(
            params, "electricity-tariffs", "ev-device-off-peak-unit-rates"
        )

    def _get_gas_standard_unit_rates(self, params: dict, credentials: dict) -> dict:
        return self._tariff_rates(params, "gas-tariffs", "standard-unit-rates")

    def _get_gas_standing_charges(self, params: dict, credentials: dict) -> dict:
        return self._tariff_rates(
            params, "gas-tariffs", "standing-charges", result_key="charges"
        )

    def _tariff_rates(
        self, params: dict, fuel: str, kind: str, result_key: str = "rates"
    ) -> dict:
        product_code = _segment(params, "product_code")
        tariff_code = _segment(params, "tariff_code")
        http = self._public_http()
        query = _tariff_query(params)
        payload = http.get_json(
            f"/products/{product_code}/{fuel}/{tariff_code}/{kind}/",
            params=query or None,
        )
        return {
            result_key: payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
        }

    # ---- Electricity meter point -------------------------------------------

    def _get_electricity_meter_point(self, params: dict, credentials: dict) -> dict:
        mpan = _segment(params, "mpan")
        http, auth = self._authed_http(credentials)
        payload = http.get_json(f"/electricity-meter-points/{mpan}/", auth=auth)
        return {"meter_point": payload or {}}

    # ---- Grid supply point (public) ---------------------------------------

    def _get_grid_supply_point(self, params: dict, credentials: dict) -> dict:
        postcode = _required(params, "postcode")
        http = self._public_http()
        payload = http.get_json(
            "/industry/grid-supply-points/", params={"postcode": str(postcode)}
        )
        return {
            "grid_supply_points": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
        }

    def _list_grid_supply_points(self, params: dict, credentials: dict) -> dict:
        http = self._public_http()
        query: dict[str, str] = {}
        if params.get("page"):
            query["page"] = str(params["page"])
        payload = http.get_json("/industry/grid-supply-points/", params=query or None)
        return {
            "grid_supply_points": payload.get("results", []) if payload else [],
            "count": payload.get("count") if payload else None,
            "next": payload.get("next") if payload else None,
        }

    # ---- Kraken GraphQL transport -----------------------------------------

    def _graphql(
        self, credentials: dict, query: str, variables: Optional[dict] = None
    ) -> dict:
        http, auth = self._authed_http(credentials)
        body = {"query": query, "variables": variables or {}}
        token, cached = self._kraken_token(http, auth[0])
        try:
            return self._graphql_post(token, body)
        except ExecutionError as e:
            if not cached or e.code != INVALID_TOKEN:
                raise
        self._token_cache.pop(_token_cache_key(auth[0]), None)
        token, _ = self._kraken_token(http, auth[0])
        return self._graphql_post(token, body)

    def _graphql_post(self, token: str, body: dict) -> dict:
        http = self._http_factory()
        headers = {"Authorization": token}
        if not body["query"].lstrip().startswith("mutation"):
            return _graphql_data(
                http.post_json(GRAPHQL_PATH, json=body, headers=headers)
            )
        # Kraken mutations take no idempotency key, so a resend after a 5xx or
        # timeout could apply the change twice.
        http.max_retries = 0
        try:
            payload = http.post_json(GRAPHQL_PATH, json=body, headers=headers)
        except ExecutionError as e:
            if e.code != UPSTREAM_ERROR:
                raise
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"{e.message} (the change may or may not have been applied)",
            ) from e
        return _graphql_data(payload)

    def _kraken_token(self, http: HTTPClient, api_key: str) -> tuple[str, bool]:
        key = _token_cache_key(api_key)
        hit = self._token_cache.get(key)
        if hit and hit[1] > time.time():
            return hit[0], True
        payload = http.post_json(
            GRAPHQL_PATH,
            json={
                "query": _OBTAIN_TOKEN_MUTATION,
                "variables": {"input": {"APIKey": api_key}},
            },
        )
        if isinstance(payload, dict) and payload.get("errors"):
            _raise_token_error(payload["errors"])
        result = ((payload or {}).get("data") or {}).get("obtainKrakenToken") or {}
        if not result.get("token"):
            raise ExecutionError(INVALID_TOKEN, "could not obtain Kraken token")
        expires_at = (result.get("payload") or {}).get("exp")
        if isinstance(expires_at, (int, float)) and not isinstance(expires_at, bool):
            self._token_cache[key] = (
                result["token"],
                expires_at - TOKEN_REUSE_MARGIN_SECONDS,
            )
        return result["token"], False

    def _assert_owned(
        self, params: dict, credentials: dict, name: str, resource: str
    ) -> None:
        lister, list_key, id_key = {
            "mpan": (
                self._list_electricity_meter_points,
                "electricity_meter_points",
                "mpan",
            ),
            "mprn": (self._list_gas_meter_points, "gas_meter_points", "mprn"),
            "flex_device": (self._list_flex_devices, "devices", "id"),
            "smart_meter_device": (
                self._list_smart_meter_devices,
                "devices",
                "deviceId",
            ),
            "agreement": (self._list_agreements, "agreements", "id"),
            "property": (self._list_properties, "properties", "id"),
        }[resource]
        account_number = str(_required(params, "account_number"))
        value = str(_required(params, name))
        listing = lister({"account_number": account_number}, credentials)
        if value not in {str(item.get(id_key)) for item in listing.get(list_key) or []}:
            raise ExecutionError(
                NOT_FOUND, f"{name} {value} not found on account {account_number}"
            )

    def _graphql_account(
        self, params: dict, credentials: dict, query: str, extra: Optional[dict] = None
    ) -> dict:
        variables = {"accountNumber": str(_required(params, "account_number"))}
        variables.update(extra or {})
        data = self._graphql(credentials, query, variables)
        account = data.get("account")
        if account is None:
            raise ExecutionError(NOT_FOUND, "account not found")
        return account

    # ---- Viewer & accounts (GraphQL) --------------------------------------

    def _get_viewer(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _VIEWER_QUERY)
        return {"viewer": data.get("viewer") or {}}

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _VIEWER_ACCOUNTS_QUERY)
        return {"accounts": (data.get("viewer") or {}).get("accounts") or []}

    def _get_account_balance(self, params: dict, credentials: dict) -> dict:
        return {
            "balance": self._graphql_account(
                params, credentials, _ACCOUNT_BALANCE_QUERY
            )
        }

    # ---- Billing (GraphQL) -------------------------------------------------

    def _list_bills(self, params: dict, credentials: dict) -> dict:
        variables = _connection_vars(params)
        variables.update(_date_range_vars(params))
        if params.get("order_by"):
            variables["orderBy"] = str(params["order_by"])
        account = self._graphql_account(params, credentials, _BILLS_QUERY, variables)
        return _connection_result(account.get("bills"), "bills")

    def _list_transactions(self, params: dict, credentials: dict) -> dict:
        variables = _connection_vars(params)
        variables.update(_date_range_vars(params))
        if params.get("order_by"):
            variables["orderBy"] = str(params["order_by"])
        account = self._graphql_account(
            params, credentials, _TRANSACTIONS_QUERY, variables
        )
        return _connection_result(account.get("transactions"), "transactions")

    # ---- Meters & readings (GraphQL) --------------------------------------

    def _list_electricity_meters(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(params, credentials, _METERS_QUERY)
        return {"meters": _flatten_meters(account, "electricityMeterPoints", "mpan")}

    def _list_gas_meters(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(params, credentials, _METERS_QUERY)
        return {"meters": _flatten_meters(account, "gasMeterPoints", "mprn")}

    def _list_electricity_meter_readings(self, params: dict, credentials: dict) -> dict:
        return self._meter_readings(
            params, credentials, _ELECTRICITY_READINGS_QUERY, "electricityMeterReadings"
        )

    def _list_gas_meter_readings(self, params: dict, credentials: dict) -> dict:
        return self._meter_readings(
            params, credentials, _GAS_READINGS_QUERY, "gasMeterReadings"
        )

    def _meter_readings(
        self, params: dict, credentials: dict, query: str, field: str
    ) -> dict:
        variables = {
            "accountNumber": str(_required(params, "account_number")),
            "meterId": str(_required(params, "meter_id")),
        }
        variables.update(_connection_vars(params))
        if params.get("event_types"):
            variables["eventTypes"] = [str(e) for e in params["event_types"]]
        if params.get("read_from"):
            variables["readFrom"] = str(params["read_from"])
        if params.get("read_to"):
            variables["readTo"] = str(params["read_to"])
        data = self._graphql(credentials, query, variables)
        return _connection_result(data.get(field), "readings")

    # ---- Smart meter devices (GraphQL) ------------------------------------

    def _list_smart_meter_devices(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(params, credentials, _SMART_DEVICES_QUERY)
        devices: list = []
        for prop in account.get("properties") or []:
            for network in prop.get("smartDeviceNetworks") or []:
                for device in network.get("smartDevices") or []:
                    entry = dict(device)
                    entry["property_id"] = prop.get("id")
                    entry["network_id"] = network.get("id")
                    devices.append(entry)
        return {"devices": devices}

    def _get_smart_meter_telemetry(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {"deviceId": str(_required(params, "device_id"))}
        if params.get("start"):
            variables["start"] = str(params["start"])
        if params.get("end"):
            variables["end"] = str(params["end"])
        if params.get("grouping"):
            variables["grouping"] = str(params["grouping"])
        self._assert_owned(params, credentials, "device_id", "smart_meter_device")
        data = self._graphql(credentials, _TELEMETRY_QUERY, variables)
        return {"telemetry": data.get("smartMeterTelemetry") or []}

    # ---- SmartFlex devices & dispatches (GraphQL) -------------------------

    def _list_flex_devices(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number"))
        }
        if params.get("property_id"):
            variables["propertyId"] = str(params["property_id"])
        data = self._graphql(credentials, _FLEX_DEVICES_QUERY, variables)
        return {"devices": data.get("devices") or []}

    def _list_planned_dispatches(self, params: dict, credentials: dict) -> dict:
        self._assert_owned(params, credentials, "device_id", "flex_device")
        data = self._graphql(
            credentials,
            _PLANNED_DISPATCHES_QUERY,
            {"deviceId": str(_required(params, "device_id"))},
        )
        return {"dispatches": data.get("flexPlannedDispatches") or []}

    def _list_completed_dispatches(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials,
            _COMPLETED_DISPATCHES_QUERY,
            {"accountNumber": str(_required(params, "account_number"))},
        )
        return {"dispatches": data.get("completedDispatches") or []}

    # ---- Octoplus (GraphQL) ------------------------------------------------

    def _get_octoplus_account_info(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials,
            _OCTOPLUS_INFO_QUERY,
            {"accountNumber": str(_required(params, "account_number"))},
        )
        return {"octoplus": data.get("octoplusAccountInfo") or {}}

    # ---- Agreements & rates (GraphQL) -------------------------------------

    def _list_agreements(self, params: dict, credentials: dict) -> dict:
        extra = {}
        if params.get("active") is not None:
            extra["active"] = bool(params["active"])
        account = self._graphql_account(params, credentials, _AGREEMENTS_QUERY, extra)
        agreements: list = []
        for fuel, key in (
            ("electricity", "electricityAgreements"),
            ("gas", "gasAgreements"),
        ):
            for agreement in account.get(key) or []:
                entry = dict(agreement)
                entry["fuel"] = fuel
                agreements.append(entry)
        return {"agreements": agreements}

    def _list_agreement_rates(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {
            "agreementId": str(_required(params, "agreement_id"))
        }
        variables.update(_connection_vars(params))
        if params.get("active_at"):
            variables["activeAt"] = str(params["active_at"])
        self._assert_owned(params, credentials, "agreement_id", "agreement")
        data = self._graphql(credentials, _AGREEMENT_RATES_QUERY, variables)
        return _connection_result(data.get("agreementRates"), "rates")

    def _list_applicable_rates(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number")),
            "mpxn": str(_required(params, "mpxn")),
            "startAt": str(_required(params, "start_at")),
            "endAt": str(_required(params, "end_at")),
        }
        variables.update(_connection_vars(params))
        data = self._graphql(credentials, _APPLICABLE_RATES_QUERY, variables)
        return _connection_result(data.get("applicableRates"), "rates")

    # ---- Payments (GraphQL) -----------------------------------------------

    def _get_balance_forecast(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _BALANCE_FORECAST_QUERY, _account_var(params))
        return {"forecast": data.get("balanceForecast") or {}}

    def _list_payment_plans(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _PAYMENT_PLANS_QUERY, _account_var(params))
        return {"payment_plans": data.get("paymentPlanDetails") or []}

    def _list_payment_schedules(self, params: dict, credentials: dict) -> dict:
        extra = _connection_vars(params)
        if params.get("active") is not None:
            extra["active"] = bool(params["active"])
        account = self._graphql_account(
            params, credentials, _PAYMENT_SCHEDULES_QUERY, extra
        )
        return _connection_result(account.get("paymentSchedules"), "payment_schedules")

    def _list_direct_debit_instructions(self, params: dict, credentials: dict) -> dict:
        extra = _connection_vars(params)
        if params.get("statuses"):
            extra["statuses"] = [str(s) for s in params["statuses"]]
        account = self._graphql_account(
            params, credentials, _DIRECT_DEBIT_INSTRUCTIONS_QUERY, extra
        )
        return _connection_result(
            account.get("directDebitInstructions"), "instructions"
        )

    def _list_payment_methods(self, params: dict, credentials: dict) -> dict:
        extra = _connection_vars(params)
        if params.get("statuses"):
            extra["statuses"] = [str(s) for s in params["statuses"]]
        account = self._graphql_account(
            params, credentials, _PAYMENT_METHODS_QUERY, extra
        )
        return _connection_result(account.get("paymentMethods"), "payment_methods")

    def _list_ledgers(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(params, credentials, _LEDGERS_QUERY)
        return {"ledgers": account.get("ledgers") or []}

    def _get_refund_eligibility(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(params, credentials, _REFUND_ELIGIBILITY_QUERY)
        return {"refund_eligibility": account}

    def _list_annual_statements(self, params: dict, credentials: dict) -> dict:
        account = self._graphql_account(
            params, credentials, _ANNUAL_STATEMENTS_QUERY, _connection_vars(params)
        )
        return _connection_result(account.get("annualStatements"), "statements")

    # ---- Consumption estimates & properties (GraphQL) ---------------------

    def _get_annual_electricity_consumption(
        self, params: dict, credentials: dict
    ) -> dict:
        self._assert_owned(params, credentials, "mpan", "mpan")
        data = self._graphql(
            credentials,
            _ANNUAL_ELECTRICITY_CONSUMPTION_QUERY,
            {"mpan": str(_required(params, "mpan"))},
        )
        return {
            "annual_consumption": data.get("annualElectricityConsumption") or {},
            "extended_annual_consumption": data.get(
                "extendedAnnualElectricityConsumption"
            )
            or {},
        }

    def _get_annual_gas_consumption(self, params: dict, credentials: dict) -> dict:
        self._assert_owned(params, credentials, "mprn", "mprn")
        data = self._graphql(
            credentials,
            _ANNUAL_GAS_CONSUMPTION_QUERY,
            {"mprn": str(_required(params, "mprn"))},
        )
        return {"annual_consumption": data.get("annualGasConsumption") or {}}

    def _list_properties(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        if params.get("active") is not None:
            variables["active"] = bool(params["active"])
        data = self._graphql(credentials, _PROPERTIES_QUERY, variables)
        return {"properties": data.get("properties") or []}

    def _list_measurements(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {
            "propertyId": str(_required(params, "property_id"))
        }
        variables.update(_connection_vars(params))
        for name, var in (
            ("start_at", "startAt"),
            ("end_at", "endAt"),
            ("timezone", "timezone"),
        ):
            if params.get(name):
                variables[var] = str(params[name])
        filters = _measurement_filters(params)
        if filters:
            variables["utilityFilters"] = [filters]
        self._assert_owned(params, credentials, "property_id", "property")
        data = self._graphql(credentials, _MEASUREMENTS_QUERY, variables)
        prop = data.get("property")
        if prop is None:
            raise ExecutionError(NOT_FOUND, "property not found")
        return _connection_result(prop.get("measurements"), "measurements")

    # ---- Regional data (GraphQL) ------------------------------------------

    def _get_carbon_intensity_forecast(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials,
            _CARBON_INTENSITY_QUERY,
            {"postcode": str(_required(params, "postcode"))},
        )
        result = data.get("getProjectedRegionalCarbonIntensity") or {}
        return {"forecast": result.get("projectedRegionalCarbonIntensity") or []}

    def _get_solar_generation_estimate(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials,
            _SOLAR_ESTIMATE_QUERY,
            {
                "postcode": str(_required(params, "postcode")),
                "fromDate": str(_required(params, "from_date")),
            },
        )
        result = data.get("getSolarGenerationEstimate") or {}
        return {"estimates": result.get("solarGenerationEstimates") or []}

    # ---- Energy products (GraphQL) ----------------------------------------

    def _list_energy_products(self, params: dict, credentials: dict) -> dict:
        variables: dict[str, Any] = {
            "postcode": str(_required(params, "postcode")),
            "brand": str(params.get("brand") or DEFAULT_BRAND),
        }
        variables.update(_connection_vars(params))
        for name, var in (
            ("availability", "availability"),
            ("direction", "direction"),
        ):
            if params.get(name):
                variables[var] = str(params[name])
        for name, var in (
            ("filter_by", "filterBy"),
            ("tags", "tags"),
            ("exclude_tags", "excludeTags"),
        ):
            if params.get(name):
                variables[var] = [str(v) for v in params[name]]
        data = self._graphql(credentials, _ENERGY_PRODUCTS_QUERY, variables)
        return _connection_result(data.get("energyProducts"), "products")

    def _get_energy_product(self, params: dict, credentials: dict) -> dict:
        variables = {"code": str(_required(params, "product_code"))}
        query = _ENERGY_PRODUCT_QUERY
        if params.get("postcode"):
            variables["postcode"] = str(params["postcode"])
            query = _ENERGY_PRODUCT_WITH_TARIFFS_QUERY
        data = self._graphql(credentials, query, variables)
        product = data.get("energyProduct")
        if product is None:
            raise ExecutionError(NOT_FOUND, "product not found")
        product = dict(product)
        if "tariffs" in product:
            product["tariffs"] = [
                edge["node"]
                for edge in (product.get("tariffs") or {}).get("edges") or []
                if edge and edge.get("node") is not None
            ]
        return {"product": product}

    # ---- Heat pumps (GraphQL) ---------------------------------------------

    def _get_heat_pump_status(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _HEAT_PUMP_STATUS_QUERY, _account_var(params))
        return {"status": data.get("heatPumpStatus") or {}}

    def _get_heat_pump_device(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables["propertyId"] = _int_param(params, "property_id")
        data = self._graphql(credentials, _HEAT_PUMP_DEVICE_QUERY, variables)
        return {"device": data.get("heatPumpDevice") or {}}

    # ---- Prepay (GraphQL) -------------------------------------------------

    def _list_prepay_payments(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables.update(_connection_vars(params))
        data = self._graphql(credentials, _PREPAY_PAYMENTS_QUERY, variables)
        return _connection_result(data.get("prepayPayments"), "payments")

    def _get_electricity_prepay_ledgers(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables["mpan"] = str(_required(params, "mpan"))
        variables["serialNumber"] = str(_required(params, "serial_number"))
        data = self._graphql(credentials, _ELECTRICITY_PREPAY_LEDGERS_QUERY, variables)
        return {"ledgers": data.get("electricityPrepayLedgers") or {}}

    def _get_gas_prepay_ledgers(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables["mprn"] = str(_required(params, "mprn"))
        variables["serialNumber"] = str(_required(params, "serial_number"))
        data = self._graphql(credentials, _GAS_PREPAY_LEDGERS_QUERY, variables)
        return {"ledgers": data.get("gasPrepayLedgers") or {}}

    # ---- Enrolments, campaigns & rewards (GraphQL) ------------------------

    def _list_product_enrolments(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials, _PRODUCT_ENROLMENTS_QUERY, _account_var(params)
        )
        return {"enrolments": data.get("productEnrolments") or []}

    def _list_campaigns(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables.update(_connection_vars(params))
        if params.get("status"):
            variables["status"] = str(params["status"])
        data = self._graphql(credentials, _CAMPAIGNS_QUERY, variables)
        return _connection_result(data.get("campaigns"), "campaigns")

    def _list_active_campaign_offers(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials, _ACTIVE_CAMPAIGN_OFFERS_QUERY, _account_var(params)
        )
        return {"offers": data.get("activeCampaignOffers") or []}

    def _list_vouchers(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables["redeemableOnly"] = bool(params.get("redeemable_only", False))
        variables.update(_connection_vars(params))
        data = self._graphql(credentials, _VOUCHERS_QUERY, variables)
        return _connection_result(data.get("vouchersForAccount"), "vouchers")

    def _get_loyalty_points_balance(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            credentials,
            _LOYALTY_POINTS_QUERY,
            {"input": {"accountNumber": str(_required(params, "account_number"))}},
        )
        return {"loyalty_points": data.get("loyaltyPointsBalance") or {}}

    def _list_referrals(self, params: dict, credentials: dict) -> dict:
        extra = _connection_vars(params)
        if params.get("status"):
            extra["status"] = str(params["status"])
        account = self._graphql_account(params, credentials, _REFERRALS_QUERY, extra)
        return _connection_result(account.get("referrals"), "referrals")

    # ---- Insights (GraphQL) -----------------------------------------------

    def _get_weekly_usage_insights(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _WEEKLY_USAGE_QUERY, _account_var(params))
        return {"insights": data.get("weeklyUsageInsights") or {}}

    def _get_winter_gas_comparison(self, params: dict, credentials: dict) -> dict:
        variables = _account_var(params)
        variables["propertyId"] = _int_param(params, "property_id")
        data = self._graphql(credentials, _WINTER_GAS_QUERY, variables)
        result = data.get("getWinterGasComparison") or {}
        return {"comparisons": result.get("winterGasComparison") or []}

    # ---- Communications (GraphQL) -----------------------------------------

    def _list_account_events(self, params: dict, credentials: dict) -> dict:
        extra = _connection_vars(params)
        if params.get("event_types"):
            extra["eventTypes"] = [str(e) for e in params["event_types"]]
        account = self._graphql_account(
            params, credentials, _ACCOUNT_EVENTS_QUERY, extra
        )
        return _connection_result(account.get("events"), "events")

    def _get_comms_preferences(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _COMMS_PREFERENCES_QUERY)
        return {"preferences": (data.get("viewer") or {}).get("preferences") or {}}

    def _get_smart_meter_data_preferences(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._graphql(
            credentials, _SMART_METER_DATA_PREFERENCES_QUERY, _account_var(params)
        )
        return {"preferences": data.get("smartMeterDataPreferences") or {}}

    # ---- Platform (GraphQL) -----------------------------------------------

    def _get_rate_limit_info(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _RATE_LIMIT_QUERY)
        info = data.get("rateLimitInfo") or {}
        return {"rate_limit": info.get("pointsAllowanceRateLimit") or {}}

    def _get_kraken_version(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _KRAKEN_VERSION_QUERY)
        return {"version": data.get("krakenVersion") or {}}

    # ---- Meter reading submission (GraphQL mutations) ---------------------

    def _submit_electricity_meter_reading(
        self, params: dict, credentials: dict
    ) -> dict:
        readings = _object_list_param(params, "readings")
        variables = {
            "mpan": str(_required(params, "mpan")),
            "serialNumber": str(_required(params, "serial_number")),
            "readAt": str(_required(params, "read_at")),
            "readings": [
                {
                    "registerId": str(_required(r, "register_id")),
                    "reading": _int_param(r, "reading"),
                }
                for r in readings
            ],
        }
        self._assert_owned(params, credentials, "mpan", "mpan")
        data = self._graphql(
            credentials, _CREATE_ELECTRICITY_READING_MUTATION, variables
        )
        _raise_reading_errors(data.get("createElectricityMeterReading"))
        return {"submitted": True}

    def _submit_gas_meter_reading(self, params: dict, credentials: dict) -> dict:
        variables = {
            "mprn": str(_required(params, "mprn")),
            "serialNumber": str(_required(params, "serial_number")),
            "readAt": str(_required(params, "read_at")),
            "reading": _int_param(params, "reading"),
        }
        self._assert_owned(params, credentials, "mprn", "mprn")
        data = self._graphql(credentials, _CREATE_GAS_READING_MUTATION, variables)
        _raise_reading_errors(data.get("createGasMeterReading"))
        return {"submitted": True}

    # ---- SmartFlex control (GraphQL mutations) ----------------------------

    def _set_flex_device_preferences(self, params: dict, credentials: dict) -> dict:
        schedules = _object_list_param(params, "schedules")
        payload = []
        for s in schedules:
            entry: dict[str, Any] = {
                "dayOfWeek": str(_required(s, "day_of_week")),
                "time": str(_required(s, "time")),
                "max": _required(s, "max"),
            }
            if s.get("min") is not None:
                entry["min"] = s["min"]
            payload.append(entry)
        variables = {
            "input": {
                "deviceId": str(_required(params, "device_id")),
                "mode": str(_required(params, "mode")),
                "unit": str(_required(params, "unit")),
                "schedules": payload,
            }
        }
        self._assert_owned(params, credentials, "device_id", "flex_device")
        data = self._graphql(credentials, _SET_DEVICE_PREFERENCES_MUTATION, variables)
        return {"device": data.get("setDevicePreferences") or {}}

    def _update_boost_charge(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "deviceId": str(_required(params, "device_id")),
            "action": str(_required(params, "action")),
        }
        if params.get("end_time"):
            payload["endTime"] = str(params["end_time"])
        if params.get("target_soc_percentage") is not None:
            payload["targetSocPercentage"] = _int_param(params, "target_soc_percentage")
        self._assert_owned(params, credentials, "device_id", "flex_device")
        data = self._graphql(
            credentials, _UPDATE_BOOST_CHARGE_MUTATION, {"input": payload}
        )
        return {"device": data.get("updateBoostCharge") or {}}

    def _update_flex_device_smart_control(
        self, params: dict, credentials: dict
    ) -> dict:
        variables = {
            "input": {
                "deviceId": str(_required(params, "device_id")),
                "action": str(_required(params, "action")),
            }
        }
        self._assert_owned(params, credentials, "device_id", "flex_device")
        data = self._graphql(credentials, _UPDATE_SMART_CONTROL_MUTATION, variables)
        return {"device": data.get("updateDeviceSmartControl") or {}}

    def _update_flex_device_grid_export(self, params: dict, credentials: dict) -> dict:
        enabled = _required(params, "enabled")
        if not isinstance(enabled, bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be true or false")
        variables = {
            "input": {
                "deviceId": str(_required(params, "device_id")),
                "enabled": enabled,
            }
        }
        self._assert_owned(params, credentials, "device_id", "flex_device")
        data = self._graphql(credentials, _UPDATE_GRID_EXPORT_MUTATION, variables)
        return {"device": data.get("updateDeviceGridExport") or {}}

    # ---- Tariff switching (GraphQL) ---------------------------------------

    def _list_available_products(self, params: dict, credentials: dict) -> dict:
        mpxns = _required(params, "mpxns")
        if not isinstance(mpxns, list) or not mpxns:
            raise ExecutionError(BAD_REQUEST, "mpxns must be a non-empty list")
        variables: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number")),
            "mpxns": [str(m) for m in mpxns],
            "availableAt": str(_required(params, "available_at")),
        }
        if params.get("include_restricted_products") is not None:
            variables["includeRestrictedProducts"] = bool(
                params["include_restricted_products"]
            )
        data = self._graphql(credentials, _AVAILABLE_PRODUCTS_QUERY, variables)
        return {"meter_points": data.get("availableProductsForMeterPoint") or []}

    def _list_product_switch_dates(self, params: dict, credentials: dict) -> dict:
        variables = {"agreementId": _int_param(params, "agreement_id")}
        if params.get("max_range") is not None:
            variables["maxRange"] = _positive_int_param(params, "max_range")
        self._assert_owned(params, credentials, "agreement_id", "agreement")
        data = self._graphql(credentials, _PRODUCT_SWITCH_DATES_QUERY, variables)
        return {"switch_dates": data.get("availableProductSwitchDates") or []}

    # ---- Rewards (GraphQL mutations) --------------------------------------

    def _join_octoplus(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(credentials, _JOIN_OCTOPLUS_MUTATION, _account_var(params))
        outcome = (data.get("joinOctoplusCampaign") or {}).get("outcome") or {}
        return {"enrolled": bool((outcome.get("octoplus") or {}).get("hasEnrolled"))}

    def _redeem_loyalty_points(self, params: dict, credentials: dict) -> dict:
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "points": _int_param(params, "points"),
            }
        }
        data = self._graphql(credentials, _REDEEM_LOYALTY_POINTS_MUTATION, variables)
        result = data.get("redeemLoyaltyPointsForAccountCredit") or {}
        return {"points_redeemed": result.get("pointsRedeemed")}

    # ---- Account settings (GraphQL mutations) -----------------------------

    def _update_billing_email(self, params: dict, credentials: dict) -> dict:
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "billingEmail": str(_required(params, "billing_email")),
            }
        }
        data = self._graphql(credentials, _UPDATE_BILLING_EMAIL_MUTATION, variables)
        return {"account": (data.get("updateAccountBillingEmail") or {}).get("account")}

    def _update_billing_name(self, params: dict, credentials: dict) -> dict:
        payload = {
            "accountNumber": str(_required(params, "account_number")),
            "billingName": str(_required(params, "billing_name")),
        }
        if params.get("billing_sub_name") is not None:
            payload["billingSubName"] = str(params["billing_sub_name"])
        data = self._graphql(
            credentials, _UPDATE_BILLING_NAME_MUTATION, {"input": payload}
        )
        return {"account": (data.get("updateAccountBillingName") or {}).get("account")}

    def _update_billing_address(self, params: dict, credentials: dict) -> dict:
        address: dict[str, str] = {}
        for name, var in _BILLING_ADDRESS_FIELDS:
            if params.get(name):
                address[var] = str(params[name])
        if not address:
            raise ExecutionError(BAD_REQUEST, "at least one address field is required")
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "billingAddress": address,
            }
        }
        data = self._graphql(credentials, _UPDATE_BILLING_ADDRESS_MUTATION, variables)
        return {
            "account": (data.get("updateAccountBillingAddress") or {}).get("account")
        }

    def _update_comms_delivery_preference(
        self, params: dict, credentials: dict
    ) -> dict:
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "commsDeliveryPreference": str(_required(params, "preference")),
            }
        }
        data = self._graphql(credentials, _UPDATE_COMMS_DELIVERY_MUTATION, variables)
        return {
            "account": (data.get("updateCommsDeliveryPreference") or {}).get("account")
        }

    def _update_comms_preferences(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {}
        for name, var in _COMMS_PREFERENCE_FIELDS:
            if params.get(name) is not None:
                payload[var] = bool(params[name])
        if not payload:
            raise ExecutionError(BAD_REQUEST, "at least one preference is required")
        data = self._graphql(
            credentials, _UPDATE_COMMS_PREFERENCES_MUTATION, {"input": payload}
        )
        result = data.get("updateCommsPreferences") or {}
        errors = result.get("errors") or []
        if errors:
            raise ExecutionError(
                BAD_REQUEST,
                "; ".join(
                    f"{e.get('field')}: {', '.join(e.get('messages') or [])}"
                    for e in errors
                ),
            )
        return {"preferences": result.get("commsPreferences") or {}}

    def _update_smart_meter_data_preferences(
        self, params: dict, credentials: dict
    ) -> dict:
        payload: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number")),
            "readingFrequency": str(_required(params, "reading_frequency")),
        }
        if params.get("allow_readings_analysis") is not None:
            payload["allowReadingsAnalysis"] = bool(params["allow_readings_analysis"])
        data = self._graphql(
            credentials,
            _UPDATE_SMART_METER_DATA_PREFERENCES_MUTATION,
            {"input": payload},
        )
        result = data.get("updateSmartMeterDataPreferences") or {}
        return {
            "updated": bool(result.get("preferencesUpdated")),
            "preferences": result.get("smartMeterDataPreferences") or {},
        }

    def _request_printed_bill(self, params: dict, credentials: dict) -> dict:
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "billingDocumentId": str(_required(params, "bill_id")),
            }
        }
        data = self._graphql(credentials, _REQUEST_PRINTED_BILL_MUTATION, variables)
        return {
            "requested": bool((data.get("requestPrintedBill") or {}).get("success"))
        }

    # ---- Money movement (GraphQL mutations) -------------------------------

    def _create_refund_request(self, params: dict, credentials: dict) -> dict:
        variables = {
            "input": {
                "accountNumber": str(_required(params, "account_number")),
                "requestedAmount": _positive_int_param(params, "amount"),
            }
        }
        data = self._graphql(credentials, _CREATE_REFUND_REQUEST_MUTATION, variables)
        result = data.get("createRefundRequest") or {}
        return {"refund_request": result.get("refundRequest") or {}}

    def _update_payment_schedule_amount(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number")),
            "amount": _positive_int_param(params, "amount"),
        }
        if params.get("ledger_number"):
            payload["ledgerNumber"] = str(params["ledger_number"])
        data = self._graphql(
            credentials, _UPDATE_PAYMENT_AMOUNT_MUTATION, {"input": payload}
        )
        result = data.get("updatePaymentSchedulePaymentAmount") or {}
        return {"payment_schedule": result.get("paymentSchedule") or {}}

    def _update_payment_schedule_day(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "accountNumber": str(_required(params, "account_number")),
            "paymentDay": _payment_day_param(params),
        }
        if params.get("ledger_number"):
            payload["ledgerNumber"] = str(params["ledger_number"])
        data = self._graphql(
            credentials, _UPDATE_PAYMENT_DAY_MUTATION, {"input": payload}
        )
        result = data.get("updatePaymentSchedulePaymentDay") or {}
        return {"payment_schedule": result.get("paymentSchedule") or {}}


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(params: dict, name: str) -> str:
    value = str(_required(params, name)).strip()
    if value in (".", "..") or "/" in value:
        raise ExecutionError(BAD_REQUEST, f"invalid value for {name}")
    return quote(value, safe="")


def _bool_str(value: Any) -> str:
    return "true" if bool(value) else "false"


def _flatten_meter_points(account: dict, key: str) -> list:
    out: list = []
    for prop in account.get("properties", []) or []:
        for mp in prop.get(key, []) or []:
            entry = dict(mp)
            if prop.get("id") is not None:
                entry["property_id"] = prop["id"]
            out.append(entry)
    return out


def _consumption_query(params: dict) -> dict:
    query: dict[str, str] = {}
    if params.get("period_from"):
        query["period_from"] = str(params["period_from"])
    if params.get("period_to"):
        query["period_to"] = str(params["period_to"])
    if params.get("page_size"):
        query["page_size"] = str(params["page_size"])
    if params.get("page"):
        query["page"] = str(params["page"])
    if params.get("order_by"):
        query["order_by"] = str(params["order_by"])
    if params.get("group_by"):
        query["group_by"] = str(params["group_by"])
    return query


def _tariff_query(params: dict) -> dict:
    query: dict[str, str] = {}
    if params.get("period_from"):
        query["period_from"] = str(params["period_from"])
    if params.get("period_to"):
        query["period_to"] = str(params["period_to"])
    if params.get("page_size"):
        query["page_size"] = str(params["page_size"])
    if params.get("page"):
        query["page"] = str(params["page"])
    return query


def _required_or_none(params: dict, name: str) -> Optional[Any]:
    val = params.get(name)
    return val if val not in (None, "") else None


def _account_var(params: dict) -> dict:
    return {"accountNumber": str(_required(params, "account_number"))}


def _int_param(params: dict, name: str) -> int:
    value = _required(params, name)
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _positive_int_param(params: dict, name: str) -> int:
    value = _int_param(params, name)
    if value <= 0:
        raise ExecutionError(BAD_REQUEST, f"{name} must be greater than zero")
    return value


def _payment_day_param(params: dict) -> int:
    value = _int_param(params, "payment_day")
    if not 1 <= value <= MAX_PAYMENT_DAY:
        raise ExecutionError(
            BAD_REQUEST, f"payment_day must be between 1 and {MAX_PAYMENT_DAY}"
        )
    return value


def _object_list_param(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
    if not all(isinstance(item, dict) for item in value):
        raise ExecutionError(BAD_REQUEST, f"each {name} item must be an object")
    return value


def _measurement_filters(params: dict) -> dict:
    fuel = params.get("fuel")
    filters: dict[str, str] = {}
    if params.get("reading_frequency"):
        filters["readingFrequencyType"] = str(params["reading_frequency"])
    if params.get("market_supply_point_id"):
        filters["marketSupplyPointId"] = str(params["market_supply_point_id"])
    if params.get("reading_direction"):
        if fuel == "gas":
            raise ExecutionError(
                BAD_REQUEST, "reading_direction only applies to electricity"
            )
        filters["readingDirection"] = str(params["reading_direction"])
    if not filters and not fuel:
        return {}
    key = "gasFilters" if fuel == "gas" else "electricityFilters"
    return {key: filters}


def _raise_reading_errors(result: Optional[dict]) -> None:
    errors = (result or {}).get("readingErrors") or []
    messages = []
    for err in errors:
        for detail in err.get("errors") or []:
            text = detail.get("message") or detail.get("code") or "invalid"
            messages.append(f"{err.get('field')}: {text}")
    if errors:
        raise ExecutionError(BAD_REQUEST, "; ".join(messages) or "reading rejected")


_BILLING_ADDRESS_FIELDS = (
    ("street_address", "streetAddress"),
    ("dependent_locality", "dependentLocality"),
    ("locality", "locality"),
    ("administrative_area", "administrativeArea"),
    ("postal_code", "postalCode"),
    ("country", "country"),
)

_COMMS_PREFERENCE_FIELDS = (
    ("opted_in_to_client_messages", "isOptedInToClientMessages"),
    ("opted_in_to_offer_messages", "isOptedInToOfferMessages"),
    ("opted_in_to_recommended_messages", "isOptedInToRecommendedMessages"),
    ("opted_in_to_update_messages", "isOptedInToUpdateMessages"),
    ("opted_in_to_third_party_messages", "isOptedInToThirdPartyMessages"),
    ("opted_in_to_sms_messages", "isOptedInToSmsMessages"),
    ("opted_in_meter_reading_confirmations", "isOptedInMeterReadingConfirmations"),
)

_GRAPHQL_AUTH_ERROR_TYPES = {"AUTHORIZATION", "AUTHENTICATION"}
_GRAPHQL_RATE_LIMIT_CODES = {"KT-CT-1199"}
_TOKEN_REJECTED_ERROR_TYPES = _GRAPHQL_AUTH_ERROR_TYPES | {"VALIDATION"}


def _token_cache_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()


def _raise_token_error(errors: list) -> None:
    first = errors[0] if isinstance(errors[0], dict) else {}
    ext = first.get("extensions") or {}
    message = _graphql_error_message(first)
    if ext.get("errorCode") in _GRAPHQL_RATE_LIMIT_CODES:
        raise ExecutionError(RATE_LIMITED, message, retryable=True)
    if ext.get("errorType") in _TOKEN_REJECTED_ERROR_TYPES:
        raise ExecutionError(INVALID_TOKEN, message)
    raise ExecutionError(UPSTREAM_ERROR, message, retryable=True)


def _graphql_error_message(error: dict) -> str:
    ext = error.get("extensions") or {}
    code = ext.get("errorCode")
    message = error.get("message") or "graphql error"
    return f"{code}: {message}" if code else message


def _graphql_data(payload: Any) -> dict:
    if not isinstance(payload, dict):
        raise ExecutionError(BAD_REQUEST, "empty GraphQL response")
    errors = payload.get("errors") or []
    if errors:
        first = errors[0] if isinstance(errors[0], dict) else {}
        ext = first.get("extensions") or {}
        message = _graphql_error_message(first)
        if ext.get("errorCode") in _GRAPHQL_RATE_LIMIT_CODES:
            raise ExecutionError(RATE_LIMITED, message, retryable=True)
        if ext.get("errorType") in _GRAPHQL_AUTH_ERROR_TYPES:
            raise ExecutionError(INVALID_TOKEN, message)
        if ext.get("errorType") == "NOT_FOUND":
            raise ExecutionError(NOT_FOUND, message)
        raise ExecutionError(BAD_REQUEST, message)
    return payload.get("data") or {}


def _connection_vars(params: dict) -> dict:
    variables: dict[str, Any] = {}
    if params.get("first"):
        variables["first"] = _int_param(params, "first")
    if params.get("after"):
        variables["after"] = str(params["after"])
    return variables


def _date_range_vars(params: dict) -> dict:
    variables: dict[str, str] = {}
    if params.get("from_date"):
        variables["fromDate"] = str(params["from_date"])
    if params.get("to_date"):
        variables["toDate"] = str(params["to_date"])
    return variables


def _connection_result(connection: Optional[dict], key: str) -> dict:
    connection = connection or {}
    page_info = connection.get("pageInfo") or {}
    return {
        key: [
            edge["node"]
            for edge in connection.get("edges") or []
            if edge and edge.get("node") is not None
        ],
        "count": connection.get("totalCount"),
        "has_next_page": bool(page_info.get("hasNextPage")),
        "next_cursor": page_info.get("endCursor")
        if page_info.get("hasNextPage")
        else None,
    }


def _flatten_meters(account: dict, points_key: str, id_key: str) -> list:
    out: list = []
    for prop in account.get("properties") or []:
        for point in prop.get(points_key) or []:
            for meter in point.get("meters") or []:
                entry = dict(meter)
                entry[id_key] = point.get(id_key)
                entry["property_id"] = prop.get("id")
                out.append(entry)
    return out


# ---- GraphQL documents -----------------------------------------------------

_OBTAIN_TOKEN_MUTATION = """
mutation ObtainKrakenToken($input: ObtainJSONWebTokenInput!) {
  obtainKrakenToken(input: $input) { token payload }
}
"""

# AccountUserType.liveSecretKey is the API key itself, so it is never selected.
_VIEWER_QUERY = """
query Viewer {
  viewer {
    id number givenName familyName preferredName email mobile createdAt
  }
}
"""

_VIEWER_ACCOUNTS_QUERY = """
query ViewerAccounts {
  viewer {
    accounts { __typename number brand status createdAt }
  }
}
"""

_ACCOUNT_BALANCE_QUERY = """
query AccountBalance($accountNumber: String!) {
  account(accountNumber: $accountNumber) {
    number status balance overdueBalance projectedBalance
    recommendedBalanceAdjustment canRequestRefund
  }
}
"""

_BILLS_QUERY = """
query AccountBills(
  $accountNumber: String!, $first: Int, $after: String,
  $fromDate: Date, $toDate: Date, $orderBy: BillsOrderBy
) {
  account(accountNumber: $accountNumber) {
    bills(first: $first, after: $after, fromDate: $fromDate, toDate: $toDate,
          orderBy: $orderBy) {
      totalCount
      pageInfo { hasNextPage endCursor }
      edges {
        node {
          __typename id billType fromDate toDate issuedDate
          ... on StatementType {
            openingBalance closingBalance paymentDueDate isFinal status
            totalCharges { netTotal taxTotal grossTotal }
            totalCredits { netTotal taxTotal grossTotal }
          }
        }
      }
    }
  }
}
"""

_TRANSACTIONS_QUERY = """
query AccountTransactions(
  $accountNumber: String!, $first: Int, $after: String,
  $fromDate: Date, $toDate: Date, $orderBy: TransactionsOrderBy
) {
  account(accountNumber: $accountNumber) {
    transactions(first: $first, after: $after, fromDate: $fromDate,
                 toDate: $toDate, orderBy: $orderBy) {
      totalCount
      pageInfo { hasNextPage endCursor }
      edges {
        node {
          __typename id postedDate createdAt title note reasonCode
          amounts { net tax gross }
          balanceCarriedForward isHeld isIssued isReversed
          billingDocumentIdentifier
        }
      }
    }
  }
}
"""

# ElectricityMeterPointType.installCode is a smart-meter pairing secret, so it is never selected.
_METERS_QUERY = """
query AccountMeters($accountNumber: String!) {
  account(accountNumber: $accountNumber) {
    properties {
      id
      electricityMeterPoints {
        mpan
        meters { id serialNumber activeFrom activeTo meterType makeAndType }
      }
      gasMeterPoints {
        mprn
        meters { id serialNumber activeFrom activeTo meterType modelName }
      }
    }
  }
}
"""

_READING_FIELDS = """
      totalCount
      pageInfo { hasNextPage endCursor }
      edges {
        node {
          id readAt readingSource source readingType
          registers { identifier name value digits isQuarantined }
        }
      }
"""

_ELECTRICITY_READINGS_QUERY = (
    """
query ElectricityMeterReadings(
  $accountNumber: String!, $meterId: String!, $eventTypes: [MeterReadingEventType],
  $readFrom: DateTime, $readTo: DateTime, $first: Int, $after: String
) {
  electricityMeterReadings(
    accountNumber: $accountNumber, meterId: $meterId, eventTypes: $eventTypes,
    readFrom: $readFrom, readTo: $readTo, first: $first, after: $after
  ) {"""
    + _READING_FIELDS
    + """  }
}
"""
)

_GAS_READINGS_QUERY = (
    """
query GasMeterReadings(
  $accountNumber: String!, $meterId: String!, $eventTypes: [MeterReadingEventType],
  $readFrom: DateTime, $readTo: DateTime, $first: Int, $after: String
) {
  gasMeterReadings(
    accountNumber: $accountNumber, meterId: $meterId, eventTypes: $eventTypes,
    readFrom: $readFrom, readTo: $readTo, first: $first, after: $after
  ) {"""
    + _READING_FIELDS
    + """  }
}
"""
)

_SMART_DEVICES_QUERY = """
query SmartMeterDevices($accountNumber: String!) {
  account(accountNumber: $accountNumber) {
    properties {
      id
      smartDeviceNetworks {
        id
        smartDevices {
          deviceId type status manufacturer model serialNumber
          firmwareVersion paymentMode
        }
      }
    }
  }
}
"""

_TELEMETRY_QUERY = """
query SmartMeterTelemetry(
  $deviceId: String!, $start: DateTime, $end: DateTime, $grouping: TelemetryGrouping
) {
  smartMeterTelemetry(deviceId: $deviceId, start: $start, end: $end, grouping: $grouping) {
    readAt consumption export demand consumptionDelta costDelta costDeltaWithTax
  }
}
"""

_FLEX_DEVICES_QUERY = """
query FlexDevices($accountNumber: String!, $propertyId: ID) {
  devices(accountNumber: $accountNumber, propertyId: $propertyId) {
    id name deviceType integrationDeviceId propertyId
    status { current isSuspended currentState }
  }
}
"""

_PLANNED_DISPATCHES_QUERY = """
query FlexPlannedDispatches($deviceId: String!) {
  flexPlannedDispatches(deviceId: $deviceId) { start end type energyAddedKwh }
}
"""

_COMPLETED_DISPATCHES_QUERY = """
query CompletedDispatches($accountNumber: String!) {
  completedDispatches(accountNumber: $accountNumber) {
    start end delta meta { source location }
  }
}
"""

_OCTOPLUS_INFO_QUERY = """
query OctoplusAccountInfo($accountNumber: String!) {
  octoplusAccountInfo(accountNumber: $accountNumber) {
    enrollmentStatus isLoyaltyPointsUser
    octoplusEligibility { isEligible }
  }
}
"""

_PAGE_INFO = "totalCount pageInfo { hasNextPage endCursor }"

_ELECTRICITY_TARIFF_FIELDS = """
        __typename
        ... on TariffType {
          id displayName fullName productCode tariffCode standingCharge isExport
        }
        ... on StandardTariff { unitRate }
        ... on DayNightTariff { dayRate nightRate }
        ... on ThreeRateTariff { dayRate nightRate offPeakRate }
        ... on FourRateEvTariff {
          dayRate nightRate evDevicePeakRate evDeviceOffPeakRate
        }
"""

_PREPAY_TARIFF_FIELDS = """
        ... on PrepayTariff { unitRate }
"""

_HALF_HOURLY_TARIFF_FIELDS = """
        ... on HalfHourlyTariff { unitRates { validFrom validTo value } }
"""

_GAS_TARIFF_FIELDS = """
        ... on GasTariffType { unitRate }
"""

_AGREEMENTS_QUERY = (
    """
query AccountAgreements($accountNumber: String!, $active: Boolean) {
  account(accountNumber: $accountNumber) {
    electricityAgreements(active: $active) {
      id validFrom validTo agreedFrom agreedTo isRevoked
      meterPoint { mpan }
      tariff {"""
    + _ELECTRICITY_TARIFF_FIELDS
    + _HALF_HOURLY_TARIFF_FIELDS
    + _PREPAY_TARIFF_FIELDS
    + """      }
    }
    gasAgreements(active: $active) {
      id validFrom validTo agreedFrom agreedTo isRevoked
      meterPoint { mprn }
      tariff {
        id displayName fullName productCode tariffCode standingCharge unitRate isExport
      }
    }
  }
}
"""
)

_AGREEMENT_RATES_QUERY = (
    """
query AgreementRates(
  $agreementId: ID!, $activeAt: DateTime, $first: Int, $after: String
) {
  agreementRates(agreementId: $agreementId, activeAt: $activeAt, first: $first,
                 after: $after) {
    """
    + _PAGE_INFO
    + """
    edges {
      node {
        name pricePerUnit unit unitDisplay currency category isSalesTax
        validityPeriod { start end }
      }
    }
  }
}
"""
)

_APPLICABLE_RATES_QUERY = (
    """
query ApplicableRates(
  $accountNumber: String!, $mpxn: String!, $startAt: DateTime!, $endAt: DateTime!,
  $first: Int, $after: String
) {
  applicableRates(accountNumber: $accountNumber, mpxn: $mpxn, startAt: $startAt,
                  endAt: $endAt, first: $first, after: $after) {
    """
    + _PAGE_INFO
    + """
    edges { node { value validFrom validTo } }
  }
}
"""
)

_BALANCE_FORECAST_QUERY = """
query BalanceForecast($accountNumber: String!) {
  balanceForecast(accountNumber: $accountNumber) {
    availability { isAvailable unavailabilityReason }
  }
}
"""

_PAYMENT_PLANS_QUERY = """
query PaymentPlanDetails($accountNumber: String!) {
  paymentPlanDetails(accountNumber: $accountNumber) {
    paymentPlanId paymentPlanStatus totalPlanValue totalAmountRemaining
    totalAmountPaid paymentFrequency paymentFrequencyMultiplier
  }
}
"""

_PAYMENT_SCHEDULE_FIELDS = """
          id validFrom validTo reason paymentDay paymentFrequency
          paymentFrequencyMultiplier paymentAmount isVariablePaymentAmount
          isPaymentHoliday totalDebtAmount ledgerNumber
"""

_PAYMENT_SCHEDULES_QUERY = (
    """
query PaymentSchedules(
  $accountNumber: String!, $active: Boolean, $first: Int, $after: String
) {
  account(accountNumber: $accountNumber) {
    paymentSchedules(active: $active, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {"""
    + _PAYMENT_SCHEDULE_FIELDS
    + """        }
      }
    }
  }
}
"""
)

# DirectDebitInstructionType.iban and sortCode are full bank details, so only the masked fields are selected.
_DIRECT_DEBIT_INSTRUCTIONS_QUERY = (
    """
query DirectDebitInstructions(
  $accountNumber: String!, $statuses: [DirectDebitInstructionStatus],
  $first: Int, $after: String
) {
  account(accountNumber: $accountNumber) {
    directDebitInstructions(statuses: $statuses, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {
          id status accountHolder instructionType maskedAccountIdentifier maskedIban
          cardPaymentNetwork cardExpiryMonth cardExpiryYear
        }
      }
    }
  }
}
"""
)

# PaymentInstructionType.iban, sortCode, bankCode and cardNumber are full payment details, so they are never selected.
_PAYMENT_METHODS_QUERY = (
    """
query PaymentMethods(
  $accountNumber: String!, $statuses: [PaymentInstructionStatus],
  $first: Int, $after: String
) {
  account(accountNumber: $accountNumber) {
    paymentMethods(statuses: $statuses, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {
          id status validFrom accountHolder instructionType vendor accountType
          maskedAccountIdentifier cardPaymentNetwork cardType cardExpiryMonth
          cardExpiryYear
        }
      }
    }
  }
}
"""
)

_LEDGERS_QUERY = """
query AccountLedgers($accountNumber: String!) {
  account(accountNumber: $accountNumber) {
    ledgers {
      name number ledgerType balance amountOwedByCustomer affectsAccountBalance
      acceptsPayments supportsStatements supportsInvoices
    }
  }
}
"""

_REFUND_ELIGIBILITY_QUERY = """
query RefundEligibility($accountNumber: String!) {
  account(accountNumber: $accountNumber) {
    canRequestRefund
    requestRefundEligibility { canRequestRefund reason }
    maximumRefund { amount reasonToRecommendAmount recommendedBalance }
  }
}
"""

_ANNUAL_STATEMENTS_QUERY = (
    """
query AnnualStatements($accountNumber: String!, $first: Int, $after: String) {
  account(accountNumber: $accountNumber) {
    annualStatements(first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges { node { id periodStartsAt periodEndsAt } }
    }
  }
}
"""
)

_ANNUAL_ELECTRICITY_CONSUMPTION_QUERY = """
query AnnualElectricityConsumption($mpan: String!) {
  annualElectricityConsumption(mpan: $mpan) {
    eac eacEffectiveFromDate supplierName supplierEffectiveFromDate
    hasErroneousTransfer
  }
  extendedAnnualElectricityConsumption(mpan: $mpan) { eacStandard eacDay eacNight }
}
"""

_ANNUAL_GAS_CONSUMPTION_QUERY = """
query AnnualGasConsumption($mprn: String!) {
  annualGasConsumption(mprn: $mprn) {
    aq aqEffectiveFromDate supplierName supplierEffectiveFromDate
  }
}
"""

_PROPERTIES_QUERY = """
query AccountProperties($accountNumber: String!, $active: Boolean) {
  properties(accountNumber: $accountNumber, active: $active) {
    id postcode address splitAddress wanCoverage
    occupancyPeriods { effectiveFrom effectiveTo isOccupier }
    electricityMeterPoints { mpan }
    gasMeterPoints { mprn }
  }
}
"""

_MEASUREMENTS_QUERY = (
    """
query PropertyMeasurements(
  $propertyId: ID!, $startAt: DateTime, $endAt: DateTime, $timezone: String,
  $utilityFilters: [UtilityFiltersInput], $first: Int, $after: String
) {
  property(id: $propertyId) {
    measurements(startAt: $startAt, endAt: $endAt, timezone: $timezone,
                 utilityFilters: $utilityFilters, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {
          source value unit readAt
          ... on IntervalMeasurementType { startAt endAt durationInSeconds }
          metaData {
            statistics {
              type label value
              costInclTax { estimatedAmount costCurrency }
            }
          }
        }
      }
    }
  }
}
"""
)

_CARBON_INTENSITY_QUERY = """
query ProjectedRegionalCarbonIntensity($postcode: String!) {
  getProjectedRegionalCarbonIntensity(postcode: $postcode) {
    projectedRegionalCarbonIntensity { periodStart value index }
  }
}
"""

_SOLAR_ESTIMATE_QUERY = """
query SolarGenerationEstimate($postcode: String!, $fromDate: Date!) {
  getSolarGenerationEstimate(postcode: $postcode, fromDate: $fromDate) {
    solarGenerationEstimates { date hour value }
  }
}
"""

_ENERGY_PRODUCT_FIELDS = """
          id code fullName displayName description direction availableFrom
          availableTo isVariable isGreen isBusiness isChargedHalfHourly isPrepay
          isFixed isDomestic term exitFees exitFeesType tags
"""

_ENERGY_PRODUCTS_QUERY = (
    """
query EnergyProducts(
  $postcode: String!, $brand: String, $availability: EnergyProductAvailability,
  $filterBy: [EnergyProductFilters], $direction: EnergyProductDirection,
  $tags: [String], $excludeTags: [String], $first: Int, $after: String
) {
  energyProducts(postcode: $postcode, brand: $brand, availability: $availability,
                 filterBy: $filterBy, direction: $direction, tags: $tags,
                 excludeTags: $excludeTags, first: $first, after: $after) {
    """
    + _PAGE_INFO
    + """
    edges {
      node {"""
    + _ENERGY_PRODUCT_FIELDS
    + """      }
    }
  }
}
"""
)

_ENERGY_PRODUCT_QUERY = (
    """
query EnergyProduct($code: String!) {
  energyProduct(code: $code) {"""
    + _ENERGY_PRODUCT_FIELDS
    + """  }
}
"""
)

_ENERGY_PRODUCT_WITH_TARIFFS_QUERY = (
    """
query EnergyProductTariffs($code: String!, $postcode: String!) {
  energyProduct(code: $code) {"""
    + _ENERGY_PRODUCT_FIELDS
    + """
    tariffs(postcode: $postcode, first: 100) {
      edges {
        node {"""
    + _ELECTRICITY_TARIFF_FIELDS
    + _GAS_TARIFF_FIELDS
    + """        }
      }
    }
  }
}
"""
)

_HEAT_PUMP_STATUS_QUERY = """
query HeatPumpStatus($accountNumber: String!) {
  heatPumpStatus(accountNumber: $accountNumber) {
    isConnected
    climateControlStatus {
      climateControlEnabled targetClimateControlTemperature
      currentClimateControlTemperature
    }
    waterTemperatureStatus { waterTemperatureEnabled currentWaterTemperature }
  }
}
"""

_HEAT_PUMP_DEVICE_QUERY = """
query HeatPumpDevice($accountNumber: String!, $propertyId: Int!) {
  heatPumpDevice(accountNumber: $accountNumber, propertyId: $propertyId) {
    krakenflexDeviceId provider
  }
}
"""

# PrepayPaymentType.utrn is a top-up code that credits the meter when keyed in, so it is never selected.
_PREPAY_PAYMENTS_QUERY = (
    """
query PrepayPayments($accountNumber: String!, $first: Int, $after: String) {
  prepayPayments(accountNumber: $accountNumber, first: $first, after: $after) {
    """
    + _PAGE_INFO
    + """
    edges {
      node { id amount paymentDate smartPrepayProcessStatus meter { id serialNumber } }
    }
  }
}
"""
)

_PREPAY_LEDGER_FIELDS = """
    creditLedger { name ledgerType number currentBalance }
    debtLedger { name ledgerType number currentBalance }
    paymentLedger {
      name ledgerType number currentBalance
      payments { id amount paymentDate smartPrepayProcessStatus }
      creditTransfers { id netAmount createdDate smartPrepayProcessStatus reason }
    }
"""

_ELECTRICITY_PREPAY_LEDGERS_QUERY = (
    """
query ElectricityPrepayLedgers(
  $accountNumber: String!, $mpan: String!, $serialNumber: String!
) {
  electricityPrepayLedgers(accountNumber: $accountNumber, mpan: $mpan,
                           serialNumber: $serialNumber) {"""
    + _PREPAY_LEDGER_FIELDS
    + """  }
}
"""
)

_GAS_PREPAY_LEDGERS_QUERY = (
    """
query GasPrepayLedgers(
  $accountNumber: String!, $mprn: String!, $serialNumber: String!
) {
  gasPrepayLedgers(accountNumber: $accountNumber, mprn: $mprn,
                   serialNumber: $serialNumber) {"""
    + _PREPAY_LEDGER_FIELDS
    + """  }
}
"""
)

_PRODUCT_ENROLMENTS_QUERY = """
query ProductEnrolments($accountNumber: String!) {
  productEnrolments(accountNumber: $accountNumber) {
    id status
    product { code displayName }
    electricityMeterPoint { mpan }
    gasMeterPoint { mprn }
    stages { name status steps { displayName status updatedAt } }
  }
}
"""

_CAMPAIGNS_QUERY = (
    """
query AccountCampaigns(
  $accountNumber: String!, $status: CampaignAccountStatus, $first: Int, $after: String
) {
  campaigns(accountNumber: $accountNumber, status: $status, first: $first,
            after: $after) {
    """
    + _PAGE_INFO
    + """
    edges { node { name slug startDate expiryDate campaignExpiryDate } }
  }
}
"""
)

_ACTIVE_CAMPAIGN_OFFERS_QUERY = """
query ActiveCampaignOffers($accountNumber: String!) {
  activeCampaignOffers(accountNumber: $accountNumber) { name slug expiryDate }
}
"""

_VOUCHERS_QUERY = (
    """
query AccountVouchers(
  $accountNumber: ID!, $redeemableOnly: Boolean!, $first: Int, $after: String
) {
  vouchersForAccount(accountNumber: $accountNumber, redeemableOnly: $redeemableOnly,
                     first: $first, after: $after) {
    """
    + _PAGE_INFO
    + """
    edges {
      node {
        id displayName purchasedAt voucherValue availableFrom balance refundedAt
        redemptions { id claimedAt isReversed }
      }
    }
  }
}
"""
)

_LOYALTY_POINTS_QUERY = """
query LoyaltyPointsBalance($input: LoyaltyPointsBalanceInput) {
  loyaltyPointsBalance(input: $input) { loyaltyPoints totalMonetaryAmount }
}
"""

_REFERRALS_QUERY = (
    """
query AccountReferrals(
  $accountNumber: String!, $status: ReferralStatus, $first: Int, $after: String
) {
  account(accountNumber: $accountNumber) {
    referrals(status: $status, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {
          id code schemeType paymentStatus paymentDate referredUserJoinDate
          referredUserPaymentAmount referringUserPaymentAmount combinedPaymentAmount
        }
      }
    }
  }
}
"""
)

_WEEKLY_USAGE_QUERY = """
query WeeklyUsageInsights($accountNumber: String!) {
  weeklyUsageInsights(accountNumber: $accountNumber) {
    weekStart periodStart periodEnd mpan propertyId consumptionKwh carbonGrams
    achievedCarbonRate achievedCarbonIndex achievedCarbonRank hasFullReadings
    isLatestWeek
  }
}
"""

_WINTER_GAS_QUERY = """
query WinterGasComparison($accountNumber: String!, $propertyId: Int!) {
  getWinterGasComparison(accountNumber: $accountNumber, propertyId: $propertyId) {
    winterGasComparison {
      periodStart comparisonGroup propertyType numberOfBedrooms
      percentageAboveGroupAvg postcodeOutcode
    }
  }
}
"""

_ACCOUNT_EVENTS_QUERY = (
    """
query AccountEvents(
  $accountNumber: String!, $eventTypes: [AccountEventType], $first: Int, $after: String
) {
  account(accountNumber: $accountNumber) {
    events(eventTypes: $eventTypes, first: $first, after: $after) {
      """
    + _PAGE_INFO
    + """
      edges {
        node {
          __typename
          ... on EmailEventType { id eventType occurredAt }
          ... on PrintEventType { id eventType occurredAt }
          ... on SMSEventType { id eventType occurredAt }
          ... on PushNotificationEventType { id eventType occurredAt }
        }
      }
    }
  }
}
"""
)

_COMMS_PREFERENCES_QUERY = """
query CommsPreferences {
  viewer {
    preferences {
      isOptedInToClientMessages isOptedInToOfferMessages
      isOptedInToRecommendedMessages isOptedInToUpdateMessages
      isOptedInToThirdPartyMessages isOptedInMeterReadingConfirmations
      isOptedInToSmsMessages emailFormat isUsingInvertedEmailColours
      fontSizeMultiplier
    }
  }
}
"""

_SMART_METER_DATA_PREFERENCES_QUERY = """
query SmartMeterDataPreferences($accountNumber: String!) {
  smartMeterDataPreferences(accountNumber: $accountNumber) {
    readingFrequency readingsAnalysisConsentProvided
    readingsAnalysisConsentUpdatedDatetime
  }
}
"""

_RATE_LIMIT_QUERY = """
query RateLimitInfo {
  rateLimitInfo {
    pointsAllowanceRateLimit { limit remainingPoints usedPoints ttl isBlocked }
  }
}
"""

_KRAKEN_VERSION_QUERY = """
query KrakenVersion {
  krakenVersion { number SHA isPinned }
}
"""

# ---- GraphQL mutations -----------------------------------------------------

_READING_ERRORS = """
    readingErrors {
      field
      errors { __typename ... on SerializerErrorType { message code } }
    }
"""

_CREATE_ELECTRICITY_READING_MUTATION = (
    """
mutation CreateElectricityMeterReading(
  $mpan: String!, $serialNumber: String!, $readAt: Date!, $readings: [ReadingInputType]!
) {
  createElectricityMeterReading(mpan: $mpan, serialNumber: $serialNumber,
                                readAt: $readAt, readings: $readings) {"""
    + _READING_ERRORS
    + """  }
}
"""
)

_CREATE_GAS_READING_MUTATION = (
    """
mutation CreateGasMeterReading(
  $mprn: String!, $serialNumber: String!, $readAt: Date!, $reading: Int!
) {
  createGasMeterReading(mprn: $mprn, serialNumber: $serialNumber, readAt: $readAt,
                        reading: $reading) {"""
    + _READING_ERRORS
    + """  }
}
"""
)

_FLEX_DEVICE_RESULT = """
    id name deviceType
    status { current isSuspended currentState }
    preferences { mode unit schedules { dayOfWeek time min max } }
"""

_SET_DEVICE_PREFERENCES_MUTATION = (
    """
mutation SetDevicePreferences($input: SmartFlexDevicePreferencesInput!) {
  setDevicePreferences(input: $input) {"""
    + _FLEX_DEVICE_RESULT
    + """  }
}
"""
)

_UPDATE_BOOST_CHARGE_MUTATION = (
    """
mutation UpdateBoostCharge($input: UpdateBoostChargeInput) {
  updateBoostCharge(input: $input) {"""
    + _FLEX_DEVICE_RESULT
    + """  }
}
"""
)

_UPDATE_SMART_CONTROL_MUTATION = (
    """
mutation UpdateDeviceSmartControl($input: SmartControlInput!) {
  updateDeviceSmartControl(input: $input) {"""
    + _FLEX_DEVICE_RESULT
    + """  }
}
"""
)

_UPDATE_GRID_EXPORT_MUTATION = (
    """
mutation UpdateDeviceGridExport($input: UpdateDeviceGridExportInput) {
  updateDeviceGridExport(input: $input) {"""
    + _FLEX_DEVICE_RESULT
    + """  }
}
"""
)

_AVAILABLE_PRODUCTS_QUERY = (
    """
query AvailableProductsForMeterPoint(
  $accountNumber: String!, $mpxns: [String]!, $availableAt: DateTime!,
  $includeRestrictedProducts: Boolean
) {
  availableProductsForMeterPoint(
    accountNumber: $accountNumber, mpxns: $mpxns, availableAt: $availableAt,
    includeRestrictedProducts: $includeRestrictedProducts
  ) {
    mpxn
    products {"""
    + _ENERGY_PRODUCT_FIELDS
    + """    }
  }
}
"""
)

_PRODUCT_SWITCH_DATES_QUERY = """
query AvailableProductSwitchDates($agreementId: Int!, $maxRange: Int) {
  availableProductSwitchDates(agreementId: $agreementId, maxRange: $maxRange)
}
"""

_JOIN_OCTOPLUS_MUTATION = """
mutation JoinOctoplusCampaign($accountNumber: String) {
  joinOctoplusCampaign(accountNumber: $accountNumber) { outcome { octoplus { hasEnrolled } } }
}
"""

_REDEEM_LOYALTY_POINTS_MUTATION = """
mutation RedeemLoyaltyPoints($input: RedeemLoyaltyPointsInput!) {
  redeemLoyaltyPointsForAccountCredit(input: $input) { pointsRedeemed }
}
"""

_UPDATE_BILLING_EMAIL_MUTATION = """
mutation UpdateAccountBillingEmail($input: UpdateAccountBillingEmailInput!) {
  updateAccountBillingEmail(input: $input) { account { number billingEmail } }
}
"""

_UPDATE_BILLING_NAME_MUTATION = """
mutation UpdateAccountBillingName($input: UpdateAccountBillingNameInput!) {
  updateAccountBillingName(input: $input) {
    account { number billingName billingSubName }
  }
}
"""

_UPDATE_BILLING_ADDRESS_MUTATION = """
mutation UpdateAccountBillingAddress($input: AccountBillingAddressInput!) {
  updateAccountBillingAddress(input: $input) {
    account { number billingAddress billingAddressPostcode billingCountryCode }
  }
}
"""

_UPDATE_COMMS_DELIVERY_MUTATION = """
mutation UpdateCommsDeliveryPreference($input: UpdateCommsDeliveryPreferenceInput!) {
  updateCommsDeliveryPreference(input: $input) {
    account { number commsDeliveryPreference }
  }
}
"""

_UPDATE_COMMS_PREFERENCES_MUTATION = """
mutation UpdateCommsPreferences($input: UpdateAccountUserCommsPreferencesMutationInput!) {
  updateCommsPreferences(input: $input) {
    errors { field messages }
    commsPreferences {
      isOptedInToClientMessages isOptedInToOfferMessages
      isOptedInToRecommendedMessages isOptedInToUpdateMessages
      isOptedInToThirdPartyMessages isOptedInMeterReadingConfirmations
      isOptedInToSmsMessages emailFormat isUsingInvertedEmailColours
      fontSizeMultiplier
    }
  }
}
"""

_UPDATE_SMART_METER_DATA_PREFERENCES_MUTATION = """
mutation UpdateSmartMeterDataPreferences($input: UpdateSmartMeterDataPreferencesInput!) {
  updateSmartMeterDataPreferences(input: $input) {
    preferencesUpdated
    smartMeterDataPreferences {
      readingFrequency readingsAnalysisConsentProvided
      readingsAnalysisConsentUpdatedDatetime
    }
  }
}
"""

_REQUEST_PRINTED_BILL_MUTATION = """
mutation RequestPrintedBill($input: RequestPrintedBillInput!) {
  requestPrintedBill(input: $input) { success }
}
"""

_CREATE_REFUND_REQUEST_MUTATION = """
mutation CreateRefundRequest($input: RefundRequestInput!) {
  createRefundRequest(input: $input) { refundRequest { requestedAmountToReturn } }
}
"""

_UPDATE_PAYMENT_AMOUNT_MUTATION = (
    """
mutation UpdatePaymentSchedulePaymentAmount(
  $input: UpdatePaymentSchedulePaymentAmountInput!
) {
  updatePaymentSchedulePaymentAmount(input: $input) {
    paymentSchedule {"""
    + _PAYMENT_SCHEDULE_FIELDS
    + """    }
  }
}
"""
)

_UPDATE_PAYMENT_DAY_MUTATION = (
    """
mutation UpdatePaymentSchedulePaymentDay($input: UpdatePaymentSchedulePaymentDayInput!) {
  updatePaymentSchedulePaymentDay(input: $input) {
    paymentSchedule {"""
    + _PAYMENT_SCHEDULE_FIELDS
    + """    }
  }
}
"""
)
