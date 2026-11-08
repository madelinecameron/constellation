"""Octopus Energy connector capability declarations.

Octopus uses a static API key (FlowAPIKey) — no OAuth scopes. ``required_scopes``
and ``scope_options`` are left empty everywhere. The public-product endpoints
don't need a key at all; account endpoints do. Capability-level deny is the
permissioning lever.

The GraphQL-backed capabilities exchange the same API key for a Kraken token,
so they need no extra credential.
"""


def _account_number_prop():
    return {
        "type": "string",
        "description": (
            "Octopus account number (format: A-XXXXXXXX). Found on your Octopus dashboard."
        ),
    }


def _mpan_prop():
    return {
        "type": "string",
        "description": (
            "13-digit electricity MPAN from octopus.list_electricity_meter_points."
        ),
        "x-enum-from": "octopus.list_electricity_meter_points",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.electricity_meter_points[*].mpan",
        "x-enum-label-path": "$.electricity_meter_points[*].mpan",
        "x-enum-depends-on": ["account_number"],
    }


def _mprn_prop():
    return {
        "type": "string",
        "description": "Gas MPRN (6 to 10 digits) from octopus.list_gas_meter_points.",
        "x-enum-from": "octopus.list_gas_meter_points",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.gas_meter_points[*].mprn",
        "x-enum-label-path": "$.gas_meter_points[*].mprn",
        "x-enum-depends-on": ["account_number"],
    }


def _product_code_prop():
    return {
        "type": "string",
        "description": "Octopus product code (e.g. AGILE-24-10-01)",
        "x-enum-from": "octopus.list_products",
        "x-enum-value-path": "$.products[*].code",
        "x-enum-label-path": "$.products[*].display_name",
    }


_PERIOD_FROM_PROP = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 lower bound for the time range (inclusive).",
}

_PERIOD_TO_PROP = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 upper bound for the time range (exclusive).",
}

_PAGE_SIZE_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 25000,
    "description": "Page size (Octopus default 100, max 25000).",
}

_WIDE_RATE_PAGE_SIZE_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 25000,
    "description": "Page size (Octopus default 100). Octopus returns at most 1500 per page.",
}

_RATE_PAGE_SIZE_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1500,
    "description": "Page size (Octopus default 100, max 1500).",
}


def _bound_account_number_prop():
    return {
        "type": "string",
        "description": "Octopus account number (A-XXXXXXXX) from octopus.list_accounts.",
        "x-enum-from": "octopus.list_accounts",
        "x-enum-value-path": "$.accounts[*].number",
        "x-enum-label-path": "$.accounts[*].number",
    }


def _meter_id_prop(source: str, fuel: str):
    return {
        "type": "string",
        "description": f"Kraken {fuel} meter ID (the id field) from {source}.",
        "x-enum-from": source,
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.meters[*].id",
        "x-enum-label-path": "$.meters[*].serialNumber",
        "x-enum-depends-on": ["account_number"],
    }


_FIRST_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Number of results to return per page (max 100).",
}

_AFTER_PROP = {
    "type": "string",
    "description": "Cursor from a previous response's next_cursor to fetch the next page.",
}

_FROM_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "Earliest date to include (YYYY-MM-DD).",
}

_TO_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "Latest date to include (YYYY-MM-DD).",
}


def _account_only_capability(capability_id: str, description: str) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "octopus",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {"account_number": _bound_account_number_prop()},
            "required": ["account_number"],
        },
        "required_scopes": [],
    }


def _meter_readings_capability(capability_id: str, source: str, fuel: str) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "octopus",
        "description": (
            f"Register readings for the {fuel} meter (smart, customer and estimated reads)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "meter_id": _meter_id_prop(source, fuel),
                "event_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "CUSTOMER",
                            "SMART_METER",
                            "ESTIMATE",
                            "CHANGE_OF_SUPPLY",
                            "METER_EXCHANGE",
                            "PREPAY",
                            "PRE_SUPPLIER",
                            "DATA_COLLECTOR",
                        ],
                    },
                    "description": "Only return readings from these sources.",
                },
                "read_from": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Earliest reading time to include (ISO 8601).",
                },
                "read_to": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Latest reading time to include (ISO 8601).",
                },
                "first": _FIRST_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["account_number", "meter_id"],
        },
        "required_scopes": [],
    }


def _tariff_rate_capability(
    capability_id: str, description: str, tariff_code_description: str
) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "octopus",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_code": _product_code_prop(),
                "tariff_code": {
                    "type": "string",
                    "description": tariff_code_description,
                },
                "period_from": _PERIOD_FROM_PROP,
                "period_to": _PERIOD_TO_PROP,
                "page_size": _RATE_PAGE_SIZE_PROP,
                "page": _PAGE_PROP,
            },
            "required": ["product_code", "tariff_code"],
        },
        "required_scopes": [],
    }


def _tariff_code_description(example: str) -> str:
    return f"Regional tariff code from octopus.get_product, e.g. {example}."


_PAGE_PROP = {
    "type": "integer",
    "minimum": 1,
    "description": "1-indexed page number.",
}


CAPABILITIES = [
    {
        "capability_id": "octopus.get_account",
        "provider": "octopus",
        "description": (
            "Fetch the full account record (properties, meter points, agreements)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"account_number": _account_number_prop()},
            "required": ["account_number"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "octopus.list_electricity_meter_points",
        "provider": "octopus",
        "description": (
            "Extract electricity meter points (MPANs) from the account record. "
            "Source for the mpan resolver binding."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"account_number": _account_number_prop()},
            "required": ["account_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_gas_meter_points",
        "provider": "octopus",
        "description": (
            "Extract gas meter points (MPRNs) from the account record. "
            "Source for the mprn resolver binding."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"account_number": _account_number_prop()},
            "required": ["account_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_electricity_consumption",
        "provider": "octopus",
        "description": (
            "Half-hourly electricity consumption for a given MPAN/meter serial. "
            "Use group_by to aggregate (hour/day/week/month/quarter)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _account_number_prop(),
                "mpan": _mpan_prop(),
                "serial_number": {
                    "type": "string",
                    "description": "Electricity meter serial number (per-meter identifier).",
                },
                "period_from": _PERIOD_FROM_PROP,
                "period_to": _PERIOD_TO_PROP,
                "group_by": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "quarter"],
                    "description": "Aggregation bucket. Omit for raw 30-minute readings.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["period", "-period"],
                    "description": "Sort order on the interval_start timestamp.",
                },
                "page_size": _PAGE_SIZE_PROP,
                "page": _PAGE_PROP,
            },
            "required": ["mpan", "serial_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_gas_consumption",
        "provider": "octopus",
        "description": (
            "Half-hourly or daily gas consumption for a given MPRN/meter serial."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _account_number_prop(),
                "mprn": _mprn_prop(),
                "serial_number": {
                    "type": "string",
                    "description": "Gas meter serial number (per-meter identifier).",
                },
                "period_from": _PERIOD_FROM_PROP,
                "period_to": _PERIOD_TO_PROP,
                "group_by": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "quarter"],
                    "description": "Aggregation bucket. Omit for raw readings.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["period", "-period"],
                },
                "page_size": _PAGE_SIZE_PROP,
                "page": _PAGE_PROP,
            },
            "required": ["mprn", "serial_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_products",
        "provider": "octopus",
        "description": (
            "List Octopus tariff products. Public endpoint (no credentials required)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_variable": {"type": "boolean"},
                "is_green": {"type": "boolean"},
                "is_tracker": {"type": "boolean"},
                "is_prepay": {"type": "boolean"},
                "is_business": {"type": "boolean"},
                "is_historical": {
                    "type": "boolean",
                    "description": "Include products that are no longer on sale.",
                },
                "brand": {
                    "type": "string",
                    "description": "Brand code to filter by, such as OCTOPUS_ENERGY.",
                },
                "available_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return only products available at this ISO 8601 timestamp.",
                },
                "page": _PAGE_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_product",
        "provider": "octopus",
        "description": "Get a single product with its tariff codes. Public endpoint.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_code": _product_code_prop(),
                "tariffs_active_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return tariffs active at this timestamp.",
                },
            },
            "required": ["product_code"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_electricity_standard_unit_rates",
        "provider": "octopus",
        "description": (
            "Standard unit rates (p/kWh) for an electricity tariff. Public endpoint. "
            "Half-hourly granularity for Agile tariffs."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_code": _product_code_prop(),
                "tariff_code": {
                    "type": "string",
                    "description": (
                        "Per-region tariff code (e.g. E-1R-AGILE-24-10-01-A). "
                        "Operator-supplied; depends on product + region letter."
                    ),
                },
                "period_from": _PERIOD_FROM_PROP,
                "period_to": _PERIOD_TO_PROP,
                "page_size": _WIDE_RATE_PAGE_SIZE_PROP,
                "page": _PAGE_PROP,
            },
            "required": ["product_code", "tariff_code"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_electricity_standing_charges",
        "provider": "octopus",
        "description": "Standing charges (p/day) for an electricity tariff. Public endpoint.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_code": _product_code_prop(),
                "tariff_code": {
                    "type": "string",
                    "description": "Per-region tariff code.",
                },
                "period_from": _PERIOD_FROM_PROP,
                "period_to": _PERIOD_TO_PROP,
                "page_size": _WIDE_RATE_PAGE_SIZE_PROP,
                "page": _PAGE_PROP,
            },
            "required": ["product_code", "tariff_code"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_grid_supply_point",
        "provider": "octopus",
        "description": (
            "Look up the Grid Supply Point (GSP) region letter for a UK postcode. "
            "Public endpoint; the GSP letter is the suffix on regional tariff codes."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "postcode": {
                    "type": "string",
                    "description": "UK postcode, full or outward (e.g. SW1A 1AA or SW1A).",
                },
            },
            "required": ["postcode"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_grid_supply_points",
        "provider": "octopus",
        "description": (
            "List every Grid Supply Point (GSP) region group. Public endpoint."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"page": _PAGE_PROP},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.get_electricity_meter_point",
        "provider": "octopus",
        "description": (
            "Get an electricity meter point's GSP region, MPAN and profile class."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _account_number_prop(),
                "mpan": _mpan_prop(),
            },
            "required": ["mpan"],
        },
        "required_scopes": [],
    },
    _tariff_rate_capability(
        "octopus.get_electricity_day_unit_rates",
        "Day unit rates (p/kWh) for a two-rate (Economy 7) electricity tariff. Public endpoint.",
        _tariff_code_description("E-2R-VAR-22-11-01-A"),
    ),
    _tariff_rate_capability(
        "octopus.get_electricity_night_unit_rates",
        "Night unit rates (p/kWh) for a two-rate (Economy 7) electricity tariff. Public endpoint.",
        _tariff_code_description("E-2R-VAR-22-11-01-A"),
    ),
    _tariff_rate_capability(
        "octopus.get_electricity_ev_device_peak_unit_rates",
        (
            "EV-device peak unit rates (p/kWh), only set on four-rate EV tariffs. "
            "Intelligent Octopus and Go rates are on standard unit rates. Public endpoint."
        ),
        "Regional four-rate EV tariff code from octopus.get_product.",
    ),
    _tariff_rate_capability(
        "octopus.get_electricity_ev_device_off_peak_unit_rates",
        (
            "EV-device off-peak unit rates (p/kWh), only set on four-rate EV tariffs. "
            "Intelligent Octopus and Go rates are on standard unit rates. Public endpoint."
        ),
        "Regional four-rate EV tariff code from octopus.get_product.",
    ),
    _tariff_rate_capability(
        "octopus.get_gas_standard_unit_rates",
        "Standard unit rates (p/kWh) for a gas tariff. Public endpoint.",
        _tariff_code_description("G-1R-VAR-22-11-01-A"),
    ),
    _tariff_rate_capability(
        "octopus.get_gas_standing_charges",
        "Standing charges (p/day) for a gas tariff. Public endpoint.",
        _tariff_code_description("G-1R-VAR-22-11-01-A"),
    ),
    {
        "capability_id": "octopus.get_viewer",
        "provider": "octopus",
        "description": "Get the profile of the account user who owns the API key.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_accounts",
        "provider": "octopus",
        "description": (
            "List the accounts the API key holder can access. "
            "Source for the account_number resolver binding."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _account_only_capability(
        "octopus.get_account_balance",
        "Current, overdue and projected balance for an account, in pence.",
    ),
    {
        "capability_id": "octopus.list_bills",
        "provider": "octopus",
        "description": "List bills and statements for an account with totals and dates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "from_date": _FROM_DATE_PROP,
                "to_date": _TO_DATE_PROP,
                "order_by": {
                    "type": "string",
                    "enum": ["FROM_DATE_DESC", "ISSUED_DATE_DESC"],
                    "description": "Sort order for the returned bills.",
                },
                "first": _FIRST_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["account_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_transactions",
        "provider": "octopus",
        "description": (
            "List ledger transactions (charges, credits, payments, refunds) for an account."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "from_date": _FROM_DATE_PROP,
                "to_date": _TO_DATE_PROP,
                "order_by": {
                    "type": "string",
                    "enum": ["POSTED_DATE_ASC", "POSTED_DATE_DESC"],
                    "description": "Sort order on the posted date.",
                },
                "first": _FIRST_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["account_number"],
        },
        "required_scopes": [],
    },
    _account_only_capability(
        "octopus.list_electricity_meters",
        "List electricity meters on an account with their Kraken meter IDs and MPANs.",
    ),
    _account_only_capability(
        "octopus.list_gas_meters",
        "List gas meters on an account with their Kraken meter IDs and MPRNs.",
    ),
    _meter_readings_capability(
        "octopus.list_electricity_meter_readings",
        "octopus.list_electricity_meters",
        "electricity",
    ),
    _meter_readings_capability(
        "octopus.list_gas_meter_readings", "octopus.list_gas_meters", "gas"
    ),
    _account_only_capability(
        "octopus.list_smart_meter_devices",
        "List smart meter devices (meters, IHDs, CADs) on an account's home area networks.",
    ),
    {
        "capability_id": "octopus.get_smart_meter_telemetry",
        "provider": "octopus",
        "description": (
            "Near-real-time consumption, demand and cost from a smart meter device "
            "(Octopus Home Mini)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "device_id": {
                    "type": "string",
                    "description": "Smart device ID (deviceId) from octopus.list_smart_meter_devices.",
                    "x-enum-from": "octopus.list_smart_meter_devices",
                    "x-enum-from-args": {"account_number": "$param:account_number"},
                    "x-enum-value-path": "$.devices[*].deviceId",
                    "x-enum-label-path": "$.devices[*].type",
                    "x-enum-depends-on": ["account_number"],
                },
                "start": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start of the telemetry window (ISO 8601).",
                },
                "end": {
                    "type": "string",
                    "format": "date-time",
                    "description": "End of the telemetry window (ISO 8601).",
                },
                "grouping": {
                    "type": "string",
                    "enum": [
                        "TEN_SECONDS",
                        "ONE_MINUTE",
                        "FIVE_MINUTES",
                        "HALF_HOURLY",
                        "HOURLY",
                    ],
                    "description": "Bucket size for the returned readings.",
                },
            },
            "required": ["account_number", "device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_flex_devices",
        "provider": "octopus",
        "description": (
            "List SmartFlex devices (EVs, chargers, batteries, heat pumps) on an account."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "property_id": {
                    "type": "string",
                    "description": "Only return devices at this property ID from octopus.get_account.",
                },
            },
            "required": ["account_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "octopus.list_planned_dispatches",
        "provider": "octopus",
        "description": (
            "Upcoming smart-charge dispatches planned for a SmartFlex device "
            "(e.g. Intelligent Octopus)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_number": _bound_account_number_prop(),
                "device_id": {
                    "type": "string",
                    "description": "SmartFlex device ID from octopus.list_flex_devices.",
                    "x-enum-from": "octopus.list_flex_devices",
                    "x-enum-from-args": {"account_number": "$param:account_number"},
                    "x-enum-value-path": "$.devices[*].id",
                    "x-enum-label-path": "$.devices[*].name",
                    "x-enum-depends-on": ["account_number"],
                },
            },
            "required": ["account_number", "device_id"],
        },
        "required_scopes": [],
    },
    _account_only_capability(
        "octopus.list_completed_dispatches",
        "Smart-charge dispatches completed on an account, most recent first.",
    ),
    _account_only_capability(
        "octopus.get_octoplus_account_info",
        "Octoplus rewards enrolment status and eligibility for an account.",
    ),
]


def _flex_device_id_prop():
    return {
        "type": "string",
        "description": "SmartFlex device ID from octopus.list_flex_devices.",
        "x-enum-from": "octopus.list_flex_devices",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].name",
        "x-enum-depends-on": ["account_number"],
    }


def _agreement_id_prop():
    return {
        "type": "string",
        "description": "Agreement ID from octopus.list_agreements.",
        "x-enum-from": "octopus.list_agreements",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.agreements[*].id",
        "x-enum-label-path": "$.agreements[*].id",
        "x-enum-depends-on": ["account_number"],
    }


def _property_id_prop():
    return {
        "type": "string",
        "description": "Property ID from octopus.list_properties.",
        "x-enum-from": "octopus.list_properties",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.properties[*].id",
        "x-enum-label-path": "$.properties[*].postcode",
        "x-enum-depends-on": ["account_number"],
    }


def _ledger_number_prop():
    return {
        "type": "string",
        "description": "Ledger number from octopus.list_ledgers. Omit for the main ledger.",
        "x-enum-from": "octopus.list_ledgers",
        "x-enum-from-args": {"account_number": "$param:account_number"},
        "x-enum-value-path": "$.ledgers[*].number",
        "x-enum-label-path": "$.ledgers[*].name",
        "x-enum-depends-on": ["account_number"],
    }


_SERIAL_NUMBER_PROP = {
    "type": "string",
    "description": "Meter serial number from the meter point's meters list.",
}

_POSTCODE_PROP = {
    "type": "string",
    "description": "UK postcode, full or outward (e.g. SW1A 1AA or SW1A).",
}


def _capability(
    capability_id: str,
    description: str,
    properties: dict,
    required: list,
    destructive: bool = False,
) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "octopus",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _account_connection_capability(
    capability_id: str, description: str, extra: dict | None = None
) -> dict:
    properties = {"account_number": _bound_account_number_prop()}
    properties.update(extra or {})
    properties["first"] = _FIRST_PROP
    properties["after"] = _AFTER_PROP
    return _capability(capability_id, description, properties, ["account_number"])


_STATUS_FILTER_PROP = {
    "type": "array",
    "items": {"type": "string", "enum": ["ACTIVE", "PROVISIONAL", "FAILED"]},
    "description": "Only return instructions with these statuses.",
}

_ACTIVE_ONLY_PROP = {
    "type": "boolean",
    "description": "True for active records only, false for inactive only. Omit for all.",
}


CAPABILITIES += [
    _capability(
        "octopus.list_agreements",
        "List electricity and gas supply agreements (tariff contracts) on an account.",
        {"account_number": _bound_account_number_prop(), "active": _ACTIVE_ONLY_PROP},
        ["account_number"],
    ),
    _capability(
        "octopus.list_agreement_rates",
        "List the unit rates and standing charges that apply under one agreement.",
        {
            "account_number": _bound_account_number_prop(),
            "agreement_id": _agreement_id_prop(),
            "active_at": {
                "type": "string",
                "format": "date-time",
                "description": "Only return rates in force at this time (ISO 8601).",
            },
            "first": _FIRST_PROP,
            "after": _AFTER_PROP,
        },
        ["account_number", "agreement_id"],
    ),
    _capability(
        "octopus.list_applicable_rates",
        "Unit rates that applied to a meter point over a time window, per rate period.",
        {
            "account_number": _bound_account_number_prop(),
            "mpxn": {
                "type": "string",
                "description": "MPAN or MPRN from octopus.list_electricity_meters or list_gas_meters.",
            },
            "start_at": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the window (ISO 8601).",
            },
            "end_at": {
                "type": "string",
                "format": "date-time",
                "description": "End of the window (ISO 8601).",
            },
            "first": _FIRST_PROP,
            "after": _AFTER_PROP,
        },
        ["account_number", "mpxn", "start_at", "end_at"],
    ),
    _account_only_capability(
        "octopus.get_balance_forecast",
        "Whether a balance forecast is available for an account, and why not if it is not.",
    ),
    _account_only_capability(
        "octopus.list_payment_plans",
        "Debt repayment plans on an account with amounts paid and remaining, in pence.",
    ),
    _account_connection_capability(
        "octopus.list_payment_schedules",
        "Direct Debit payment schedules on an account: amount, day and frequency.",
        {"active": _ACTIVE_ONLY_PROP},
    ),
    _account_connection_capability(
        "octopus.list_direct_debit_instructions",
        "Direct Debit mandates on an account. Bank details are masked.",
        {"statuses": _STATUS_FILTER_PROP},
    ),
    _account_connection_capability(
        "octopus.list_payment_methods",
        "Stored payment methods (Direct Debit, card) on an account. Details are masked.",
        {"statuses": _STATUS_FILTER_PROP},
    ),
    _account_only_capability(
        "octopus.list_ledgers",
        "Ledgers on an account (main, debt, prepay) with balances in pence.",
    ),
    _account_only_capability(
        "octopus.get_refund_eligibility",
        "Whether an account can request a refund and the maximum refundable amount.",
    ),
    _account_connection_capability(
        "octopus.list_annual_statements",
        "Annual energy statements issued for an account.",
    ),
    _capability(
        "octopus.get_annual_electricity_consumption",
        "Industry estimated annual consumption (EAC) in kWh for an electricity meter point.",
        {"account_number": _bound_account_number_prop(), "mpan": _mpan_prop()},
        ["account_number", "mpan"],
    ),
    _capability(
        "octopus.get_annual_gas_consumption",
        "Industry annual quantity (AQ) in kWh for a gas meter point.",
        {"account_number": _bound_account_number_prop(), "mprn": _mprn_prop()},
        ["account_number", "mprn"],
    ),
    _capability(
        "octopus.list_properties",
        "List properties on an account with their meter points. Source for property_id.",
        {"account_number": _bound_account_number_prop(), "active": _ACTIVE_ONLY_PROP},
        ["account_number"],
    ),
    _capability(
        "octopus.list_measurements",
        "Interval consumption or generation readings for a property, with costs.",
        {
            "account_number": _bound_account_number_prop(),
            "property_id": _property_id_prop(),
            "start_at": {
                "type": "string",
                "format": "date-time",
                "description": "Earliest reading time to include (ISO 8601).",
            },
            "end_at": {
                "type": "string",
                "format": "date-time",
                "description": "Latest reading time to include (ISO 8601).",
            },
            "timezone": {
                "type": "string",
                "description": "IANA timezone for day and month buckets, such as Europe/London.",
            },
            "fuel": {
                "type": "string",
                "enum": ["electricity", "gas"],
                "description": "Which fuel the filters apply to. Defaults to electricity.",
            },
            "reading_frequency": {
                "type": "string",
                "enum": [
                    "RAW_INTERVAL",
                    "FIVE_MIN_INTERVAL",
                    "FIFTEEN_MIN_INTERVAL",
                    "THIRTY_MIN_INTERVAL",
                    "HOUR_INTERVAL",
                    "DAY_INTERVAL",
                    "WEEK_INTERVAL",
                    "MONTH_INTERVAL",
                    "QUARTER_INTERVAL",
                    "DAILY",
                    "POINT_IN_TIME",
                    "INTERVALIZED",
                ],
                "description": "Bucket size for the returned readings.",
            },
            "reading_direction": {
                "type": "string",
                "enum": ["CONSUMPTION", "GENERATION"],
                "description": "Import or export readings. Electricity only.",
            },
            "market_supply_point_id": {
                "type": "string",
                "description": "Only return readings for this MPAN or MPRN from octopus.list_properties.",
            },
            "first": _FIRST_PROP,
            "after": _AFTER_PROP,
        },
        ["account_number", "property_id"],
    ),
    _capability(
        "octopus.get_carbon_intensity_forecast",
        "Projected regional grid carbon intensity (gCO2/kWh) for a postcode.",
        {"postcode": _POSTCODE_PROP},
        ["postcode"],
    ),
    _capability(
        "octopus.get_solar_generation_estimate",
        "Hourly solar generation estimates for a postcode from a start date.",
        {
            "postcode": _POSTCODE_PROP,
            "from_date": {
                "type": "string",
                "format": "date",
                "description": "First date to estimate (YYYY-MM-DD).",
            },
        },
        ["postcode", "from_date"],
    ),
    _capability(
        "octopus.list_energy_products",
        "List energy products available at a postcode, with filters.",
        {
            "postcode": _POSTCODE_PROP,
            "brand": {
                "type": "string",
                "description": "Brand code to filter by. Defaults to OCTOPUS_ENERGY.",
            },
            "availability": {
                "type": "string",
                "enum": ["AVAILABLE", "UNAVAILABLE"],
                "description": "Only return products that are on sale, or not on sale.",
            },
            "direction": {
                "type": "string",
                "enum": ["IMPORT", "EXPORT"],
                "description": "Import (supply) or export (generation) products.",
            },
            "filter_by": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "PREPAY",
                        "BUSINESS",
                        "DOMESTIC",
                        "VARIABLE",
                        "FIXED",
                        "SMART",
                        "GREEN",
                    ],
                },
                "description": "Only return products matching all of these traits.",
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only return products with these tags.",
            },
            "exclude_tags": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Leave out products with these tags.",
            },
            "first": _FIRST_PROP,
            "after": _AFTER_PROP,
        },
        ["postcode"],
    ),
    _capability(
        "octopus.get_energy_product",
        "Get one energy product. Pass a postcode to include its regional tariffs.",
        {
            "product_code": _product_code_prop(),
            "postcode": {
                "type": "string",
                "description": "UK postcode to return the regional tariffs for. Omit to skip tariffs.",
            },
        },
        ["product_code"],
    ),
    _account_only_capability(
        "octopus.get_heat_pump_status",
        "Live heat pump connection, climate control and hot water temperatures.",
    ),
    _capability(
        "octopus.get_heat_pump_device",
        "Get the heat pump device ID and provider at a property.",
        {
            "account_number": _bound_account_number_prop(),
            "property_id": _property_id_prop(),
        },
        ["account_number", "property_id"],
    ),
    _account_connection_capability(
        "octopus.list_prepay_payments",
        "Prepayment meter top-ups on an account. Top-up codes are not returned.",
    ),
    _capability(
        "octopus.get_electricity_prepay_ledgers",
        "Credit, debt and payment ledgers for an electricity prepayment meter.",
        {
            "account_number": _bound_account_number_prop(),
            "mpan": _mpan_prop(),
            "serial_number": _SERIAL_NUMBER_PROP,
        },
        ["account_number", "mpan", "serial_number"],
    ),
    _capability(
        "octopus.get_gas_prepay_ledgers",
        "Credit, debt and payment ledgers for a gas prepayment meter.",
        {
            "account_number": _bound_account_number_prop(),
            "mprn": _mprn_prop(),
            "serial_number": _SERIAL_NUMBER_PROP,
        },
        ["account_number", "mprn", "serial_number"],
    ),
    _account_only_capability(
        "octopus.list_product_enrolments",
        "Product enrolments (e.g. Intelligent Octopus, Saving Sessions) and their stages.",
    ),
    _account_connection_capability(
        "octopus.list_campaigns",
        "Campaigns the account is part of, with start and expiry dates.",
        {
            "status": {
                "type": "string",
                "enum": ["ACTIVE", "EXPIRED", "SCHEDULED"],
                "description": "Only return campaigns in this state.",
            }
        },
    ),
    _account_only_capability(
        "octopus.list_active_campaign_offers",
        "Campaign offers the account can currently take up.",
    ),
    _account_connection_capability(
        "octopus.list_vouchers",
        "Vouchers bought for or awarded to an account, with balances in pence.",
        {
            "redeemable_only": {
                "type": "boolean",
                "description": "Only return vouchers that can still be redeemed. Defaults to false.",
            }
        },
    ),
    _account_only_capability(
        "octopus.get_loyalty_points_balance",
        "Octoplus points balance and its value in pence.",
    ),
    _account_connection_capability(
        "octopus.list_referrals",
        "Friend referrals made from an account and the reward paid for each.",
        {
            "status": {
                "type": "string",
                "enum": ["PENDING", "PAID", "CANCELLED"],
                "description": "Only return referrals with this payment status.",
            }
        },
    ),
    _account_only_capability(
        "octopus.get_weekly_usage_insights",
        "Latest weekly electricity usage and carbon insight for an account.",
    ),
    _capability(
        "octopus.get_winter_gas_comparison",
        "Compare a property's winter gas use with similar homes.",
        {
            "account_number": _bound_account_number_prop(),
            "property_id": _property_id_prop(),
        },
        ["account_number", "property_id"],
    ),
    _account_connection_capability(
        "octopus.list_account_events",
        "Messages sent to or received from an account (email, letter, SMS, push).",
        {
            "event_types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "EMAIL_SENT",
                        "EMAIL_RECEIVED",
                        "MARKETING_EMAIL_SENT",
                        "PRINT_SENT",
                        "PRINT_FAILED",
                        "PRINT_RETURNED",
                        "PRINT_CANCELLED",
                        "PRINT_SUCCEEDED",
                        "SMS_SENT",
                        "SMS_RECEIVED",
                        "PUSH_NOTIFICATION_SENT",
                    ],
                },
                "description": "Only return events of these types.",
            }
        },
    ),
    _capability(
        "octopus.get_comms_preferences",
        "Marketing and notification opt-ins for the account user who owns the API key.",
        {},
        [],
    ),
    _account_only_capability(
        "octopus.get_smart_meter_data_preferences",
        "How often Octopus collects smart meter readings and whether analysis is allowed.",
    ),
    _capability(
        "octopus.get_rate_limit_info",
        "GraphQL points allowance, points used and time until reset for this API key.",
        {},
        [],
    ),
    _capability(
        "octopus.get_kraken_version",
        "Version of the Kraken platform serving the GraphQL API.",
        {},
        [],
    ),
    _capability(
        "octopus.submit_electricity_meter_reading",
        "Submit a customer meter reading for an electricity meter.",
        {
            "account_number": _bound_account_number_prop(),
            "mpan": _mpan_prop(),
            "serial_number": _SERIAL_NUMBER_PROP,
            "read_at": {
                "type": "string",
                "format": "date",
                "description": "Date the meter was read (YYYY-MM-DD).",
            },
            "readings": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "register_id": {
                            "type": "string",
                            "description": "Register identifier from octopus.list_electricity_meter_readings.",
                        },
                        "reading": {
                            "type": "integer",
                            "minimum": 0,
                            "description": "Whole-number register value shown on the meter.",
                        },
                    },
                    "required": ["register_id", "reading"],
                },
                "description": "One reading per register; two-rate meters have a day and night register.",
            },
        },
        ["account_number", "mpan", "serial_number", "read_at", "readings"],
        destructive=True,
    ),
    _capability(
        "octopus.submit_gas_meter_reading",
        "Submit a customer meter reading for a gas meter.",
        {
            "account_number": _bound_account_number_prop(),
            "mprn": _mprn_prop(),
            "serial_number": _SERIAL_NUMBER_PROP,
            "read_at": {
                "type": "string",
                "format": "date",
                "description": "Date the meter was read (YYYY-MM-DD).",
            },
            "reading": {
                "type": "integer",
                "minimum": 0,
                "description": "Whole-number value shown on the meter.",
            },
        },
        ["account_number", "mprn", "serial_number", "read_at", "reading"],
        destructive=True,
    ),
    _capability(
        "octopus.set_flex_device_preferences",
        "Set the weekly charge or temperature targets for a SmartFlex device.",
        {
            "account_number": _bound_account_number_prop(),
            "device_id": _flex_device_id_prop(),
            "mode": {
                "type": "string",
                "enum": ["CHARGE", "HEAT", "COOL"],
                "description": "CHARGE for EVs and batteries, HEAT or COOL for heat pumps.",
            },
            "unit": {
                "type": "string",
                "enum": ["PERCENTAGE", "CELSIUS"],
                "description": "PERCENTAGE for state of charge, CELSIUS for temperature.",
            },
            "schedules": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "day_of_week": {
                            "type": "string",
                            "enum": [
                                "MONDAY",
                                "TUESDAY",
                                "WEDNESDAY",
                                "THURSDAY",
                                "FRIDAY",
                                "SATURDAY",
                                "SUNDAY",
                            ],
                            "description": "Day this target applies to.",
                        },
                        "time": {
                            "type": "string",
                            "description": "Ready-by time in 24-hour HH:MM, such as 07:30.",
                        },
                        "max": {
                            "type": "number",
                            "description": "Target charge percent or temperature in the chosen unit.",
                        },
                        "min": {
                            "type": "number",
                            "description": "Lower bound in the chosen unit. Optional.",
                        },
                    },
                    "required": ["day_of_week", "time", "max"],
                },
                "description": "One entry per day of the week.",
            },
        },
        ["account_number", "device_id", "mode", "unit", "schedules"],
        destructive=True,
    ),
    _capability(
        "octopus.update_boost_charge",
        "Start or cancel an immediate boost charge on a SmartFlex EV or charger.",
        {
            "account_number": _bound_account_number_prop(),
            "device_id": _flex_device_id_prop(),
            "action": {
                "type": "string",
                "enum": ["BOOST", "CANCEL"],
                "description": "BOOST to charge now at the current rate, CANCEL to stop a boost.",
            },
            "end_time": {
                "type": "string",
                "format": "date-time",
                "description": "When the boost should stop (ISO 8601). Optional.",
            },
            "target_soc_percentage": {
                "type": "integer",
                "minimum": 1,
                "maximum": 100,
                "description": "Battery percent to boost to. Optional.",
            },
        },
        ["account_number", "device_id", "action"],
        destructive=True,
    ),
    _capability(
        "octopus.update_flex_device_smart_control",
        "Suspend or resume Octopus smart control of a SmartFlex device.",
        {
            "account_number": _bound_account_number_prop(),
            "device_id": _flex_device_id_prop(),
            "action": {
                "type": "string",
                "enum": ["SUSPEND", "UNSUSPEND"],
                "description": "SUSPEND to stop smart scheduling, UNSUSPEND to resume it.",
            },
        },
        ["account_number", "device_id", "action"],
        destructive=True,
    ),
    _capability(
        "octopus.update_flex_device_grid_export",
        "Allow or stop a SmartFlex battery or inverter exporting to the grid.",
        {
            "account_number": _bound_account_number_prop(),
            "device_id": _flex_device_id_prop(),
            "enabled": {
                "type": "boolean",
                "description": "True to allow grid export, false to stop it.",
            },
        },
        ["account_number", "device_id", "enabled"],
        destructive=True,
    ),
    _capability(
        "octopus.list_available_products",
        "Products a meter point on the account could switch to at a given time.",
        {
            "account_number": _bound_account_number_prop(),
            "mpxns": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string"},
                "description": (
                    "MPANs or MPRNs from octopus.list_electricity_meter_points "
                    "or octopus.list_gas_meter_points."
                ),
            },
            "available_at": {
                "type": "string",
                "format": "date-time",
                "description": "When the products must be on sale (ISO 8601).",
            },
            "include_restricted_products": {
                "type": "boolean",
                "description": "Also return products restricted to some customers. Defaults to false.",
            },
        },
        ["account_number", "mpxns", "available_at"],
    ),
    _capability(
        "octopus.list_product_switch_dates",
        "Dates an agreement can switch to a new product on.",
        {
            "account_number": _bound_account_number_prop(),
            "agreement_id": _agreement_id_prop(),
            "max_range": {
                "type": "integer",
                "minimum": 1,
                "description": "How many days ahead to look. Optional.",
            },
        },
        ["account_number", "agreement_id"],
    ),
    _capability(
        "octopus.join_octoplus",
        "Enrol an account in the Octoplus rewards scheme.",
        {"account_number": _bound_account_number_prop()},
        ["account_number"],
        destructive=True,
    ),
    _capability(
        "octopus.redeem_loyalty_points",
        "Convert Octoplus points into account credit. Cannot be undone.",
        {
            "account_number": _bound_account_number_prop(),
            "points": {
                "type": "integer",
                "minimum": 1,
                "description": "Points to redeem, up to the balance from octopus.get_loyalty_points_balance.",
            },
        },
        ["account_number", "points"],
        destructive=True,
    ),
    _capability(
        "octopus.update_billing_email",
        "Change the email address bills and statements are sent to.",
        {
            "account_number": _bound_account_number_prop(),
            "billing_email": {
                "type": "string",
                "format": "email",
                "description": "New billing email address.",
            },
        },
        ["account_number", "billing_email"],
        destructive=True,
    ),
    _capability(
        "octopus.update_billing_name",
        "Change the name shown on bills for an account.",
        {
            "account_number": _bound_account_number_prop(),
            "billing_name": {
                "type": "string",
                "description": "New billing name.",
            },
            "billing_sub_name": {
                "type": "string",
                "description": "Second line of the billing name, such as c/o. Optional.",
            },
        },
        ["account_number", "billing_name"],
        destructive=True,
    ),
    _capability(
        "octopus.update_billing_address",
        "Change the postal address bills are sent to.",
        {
            "account_number": _bound_account_number_prop(),
            "street_address": {
                "type": "string",
                "description": "Street lines, separated by newlines.",
            },
            "dependent_locality": {
                "type": "string",
                "description": "Village or district within the town. Optional.",
            },
            "locality": {"type": "string", "description": "Town or city."},
            "administrative_area": {
                "type": "string",
                "description": "County. Optional.",
            },
            "postal_code": {"type": "string", "description": "UK postcode."},
            "country": {
                "type": "string",
                "description": "ISO 3166-1 alpha-2 country code, such as GB.",
            },
        },
        ["account_number"],
        destructive=True,
    ),
    _capability(
        "octopus.update_comms_delivery_preference",
        "Choose whether bills and statements arrive by email or post.",
        {
            "account_number": _bound_account_number_prop(),
            "preference": {
                "type": "string",
                "enum": ["EMAIL", "POSTAL_MAIL"],
                "description": "How bills should be delivered.",
            },
        },
        ["account_number", "preference"],
        destructive=True,
    ),
    _capability(
        "octopus.update_comms_preferences",
        "Change marketing and notification opt-ins for the account user.",
        {
            "opted_in_to_client_messages": {
                "type": "boolean",
                "description": "Receive Octopus news and product messages.",
            },
            "opted_in_to_offer_messages": {
                "type": "boolean",
                "description": "Receive offers and promotions.",
            },
            "opted_in_to_recommended_messages": {
                "type": "boolean",
                "description": "Receive recommendations based on usage.",
            },
            "opted_in_to_update_messages": {
                "type": "boolean",
                "description": "Receive service updates.",
            },
            "opted_in_to_third_party_messages": {
                "type": "boolean",
                "description": "Receive messages from Octopus partners.",
            },
            "opted_in_to_sms_messages": {
                "type": "boolean",
                "description": "Receive SMS messages.",
            },
            "opted_in_meter_reading_confirmations": {
                "type": "boolean",
                "description": "Receive a confirmation when a meter reading is submitted.",
            },
        },
        [],
        destructive=True,
    ),
    _capability(
        "octopus.update_smart_meter_data_preferences",
        "Set how often Octopus collects smart meter readings and if it may analyse them.",
        {
            "account_number": _bound_account_number_prop(),
            "reading_frequency": {
                "type": "string",
                "enum": ["HALF_HOURLY", "DAILY", "MONTHLY"],
                "description": "How often readings are collected from the smart meter.",
            },
            "allow_readings_analysis": {
                "type": "boolean",
                "description": "Allow Octopus to analyse readings for insights. Optional.",
            },
        },
        ["account_number", "reading_frequency"],
        destructive=True,
    ),
    _capability(
        "octopus.request_printed_bill",
        "Ask Octopus to post a paper copy of a bill.",
        {
            "account_number": _bound_account_number_prop(),
            "bill_id": {
                "type": "string",
                "description": "Bill ID from octopus.list_bills.",
                "x-enum-from": "octopus.list_bills",
                "x-enum-from-args": {"account_number": "$param:account_number"},
                "x-enum-value-path": "$.bills[*].id",
                "x-enum-label-path": "$.bills[*].issuedDate",
                "x-enum-depends-on": ["account_number"],
            },
        },
        ["account_number", "bill_id"],
        destructive=True,
    ),
    _capability(
        "octopus.create_refund_request",
        "Request a refund of account credit to the customer's bank. Moves money.",
        {
            "account_number": _bound_account_number_prop(),
            "amount": {
                "type": "integer",
                "minimum": 1,
                "description": "Amount in pence, up to the maximum from octopus.get_refund_eligibility.",
            },
        },
        ["account_number", "amount"],
        destructive=True,
    ),
    _capability(
        "octopus.update_payment_schedule_amount",
        "Change the regular Direct Debit amount on an account.",
        {
            "account_number": _bound_account_number_prop(),
            "amount": {
                "type": "integer",
                "minimum": 1,
                "description": "New Direct Debit amount in pence.",
            },
            "ledger_number": _ledger_number_prop(),
        },
        ["account_number", "amount"],
        destructive=True,
    ),
    _capability(
        "octopus.update_payment_schedule_day",
        "Change the day of the month the Direct Debit is collected.",
        {
            "account_number": _bound_account_number_prop(),
            "payment_day": {
                "type": "integer",
                "minimum": 1,
                "maximum": 28,
                "description": "Day of the month to collect payment (1 to 28).",
            },
            "ledger_number": _ledger_number_prop(),
        },
        ["account_number", "payment_day"],
        destructive=True,
    ),
]
