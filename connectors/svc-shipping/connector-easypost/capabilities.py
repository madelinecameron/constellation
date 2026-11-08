"""EasyPost connector capability declarations.

EasyPost uses a static API key (FlowAPIKey) — there is no OAuth scope system.
``required_scopes`` and ``scope_options`` are left empty everywhere; the
credential-level fence is the API key tier (``EZTK`` test vs ``EZAK`` prod),
and capability-level deny is the primary permissioning lever (especially for
the money-moving capabilities flagged ``destructive``).
"""


def _cap(capability_id, description, properties, required=(), destructive=False):
    cap = {
        "capability_id": capability_id,
        "provider": "easypost",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties},
        "required_scopes": [],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _id(description, enum_from=None):
    prop = {"type": "string", "description": description}
    if enum_from:
        prop["x-enum-from"] = enum_from
    return prop


def _address_id_prop():
    return _id(
        "Address ID (adr_...) from easypost.create_address or easypost.list_addresses.",
        "easypost.list_addresses",
    )


def _parcel_id_prop():
    return _id("Parcel ID (prcl_...) from a prior easypost.create_parcel result.")


def _shipment_id_prop():
    return _id(
        "Shipment ID (shp_...) from easypost.create_shipment or easypost.list_shipments.",
        "easypost.list_shipments",
    )


def _batch_id_prop():
    return _id(
        "Batch ID (batch_...) from easypost.create_batch or easypost.list_batches.",
        "easypost.list_batches",
    )


def _pickup_id_prop():
    return _id(
        "Pickup ID (pickup_...) from easypost.create_pickup or easypost.list_pickups.",
        "easypost.list_pickups",
    )


def _carrier_accounts_prop(description):
    return {
        "type": "array",
        "items": {"type": "string", "x-enum-from": "easypost.list_carrier_accounts"},
        "description": description,
    }


def _address_input_prop(description):
    return {
        "oneOf": [
            {"type": "string", "description": "Existing EasyPost address ID (adr_...)"},
            {
                "type": "object",
                "description": "Inline address object (street1, city, state, zip, country, ...)",
            },
        ],
        "description": description,
    }


def _parcel_input_prop():
    return {
        "oneOf": [
            _parcel_id_prop(),
            {
                "type": "object",
                "description": "Inline parcel object (length, width, height, weight)",
            },
        ],
        "description": "Parcel ID or inline parcel object (weight in ounces).",
    }


def _insurance_prop():
    return {
        "oneOf": [{"type": "string"}, {"type": "number"}],
        "description": "Declared insured value in USD, e.g. 249.99; adds an insurance charge.",
    }


def _page_props(id_prefix, dates=True, default=20):
    props = {
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 100,
            "default": default,
            "description": "Records per page, up to 100.",
        },
        "before_id": _str(
            f"Cursor: return records created before this {id_prefix} ID from a prior page."
        ),
        "after_id": _str(
            f"Cursor: return records created after this {id_prefix} ID from a prior page."
        ),
    }
    if dates:
        props["start_datetime"] = _str("ISO-8601 lower bound on created_at.")
        props["end_datetime"] = _str("ISO-8601 upper bound on created_at.")
    return props


def _address_fields(required_note=""):
    return {
        "street1": _str(f"Street address line 1{required_note}."),
        "street2": _str("Street address line 2."),
        "city": _str("City name."),
        "state": _str("State or province code."),
        "zip": _str("Postal code."),
        "country": _str("ISO-3166 alpha-2 country code, e.g. US."),
        "name": _str("Contact name."),
        "company": _str("Company name."),
        "phone": _str("Contact phone number."),
        "email": _str("Contact email address."),
    }


def _shipment_build_props():
    return {
        "to_address": _address_input_prop("Destination address (ID or inline object)"),
        "from_address": _address_input_prop("Origin address (ID or inline object)"),
        "return_address": _address_input_prop(
            "Return address (ID or inline object); defaults to from_address."
        ),
        "parcel": _parcel_input_prop(),
        "customs_info": {
            "type": "object",
            "description": "International customs declaration object, or {id} from create_customs_info.",
        },
        "options": {
            "type": "object",
            "description": "Carrier-specific shipment options such as label_format or signature.",
        },
        "carrier_accounts": _carrier_accounts_prop(
            "Carrier account IDs (ca_...) to limit rating to; omit for all enabled."
        ),
        "reference": _str("Caller-defined reference string for this shipment."),
        "is_return": _bool("Set true to create a return label for this shipment."),
        "tax_identifiers": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Tax ID objects (entity, tax_id, tax_id_type, issuing_country).",
        },
    }


_REPORT_TYPES = [
    "cash_flow",
    "insurance",
    "payment_log",
    "refund",
    "shipment",
    "shipment_invoice",
    "tracker",
]

_DATE = "Date in YYYY-MM-DD format."


ADDRESS_CAPABILITIES = [
    {
        "capability_id": "easypost.create_address",
        "provider": "easypost",
        "description": (
            "Create (and optionally verify/normalize) a shipping address. "
            "Returns an ``adr_*`` ID usable in downstream shipment calls."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_address_fields(" (required)"),
                "residential": _bool("True if this is a residential address."),
                "verify": _bool("If true, EasyPost runs delivery verification."),
                "verify_strict": _bool(
                    "If true, verification failure fails the request instead of warning."
                ),
            },
            "required": ["street1"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    _cap(
        "easypost.create_and_verify_address",
        "Create an address and verify it in one call. Fails if the address "
        "cannot be verified for delivery.",
        {
            **_address_fields(" (required)"),
            "residential": _bool("True if this is a residential address."),
        },
        required=["street1"],
    ),
    _cap(
        "easypost.verify_address",
        "Re-run delivery verification on an existing EasyPost address.",
        {"address_id": _address_id_prop()},
        required=["address_id"],
    ),
    _cap(
        "easypost.get_address",
        "Fetch an address by ID, with its fields and any verification results.",
        {"address_id": _address_id_prop()},
        required=["address_id"],
    ),
    _cap(
        "easypost.list_addresses",
        "List previously-created EasyPost address records.",
        _page_props("adr_..."),
    ),
]


PARCEL_CAPABILITIES = [
    _cap(
        "easypost.create_parcel",
        "Create a parcel record (dimensions + weight). Returns a ``prcl_*`` "
        "ID usable in downstream shipment calls.",
        {
            "length": {"type": "number", "description": "Length in inches."},
            "width": {"type": "number", "description": "Width in inches."},
            "height": {"type": "number", "description": "Height in inches."},
            "weight": {"type": "number", "description": "Weight in ounces (required)."},
            "predefined_package": _str(
                "Carrier package code such as FlatRateEnvelope; dimensions are ignored."
            ),
        },
        required=["weight"],
    ),
    _cap(
        "easypost.get_parcel",
        "Fetch a parcel by ID, with its dimensions, weight and predefined package.",
        {"parcel_id": _parcel_id_prop()},
        required=["parcel_id"],
    ),
]


CUSTOMS_CAPABILITIES = [
    _cap(
        "easypost.create_customs_item",
        "Create a customs item describing one product line in an international shipment.",
        {
            "description": _str("Plain-language description of the item."),
            "quantity": {"type": "number", "description": "Number of units."},
            "weight": {"type": "number", "description": "Total weight in ounces."},
            "value": {"type": "number", "description": "Total value in USD."},
            "hs_tariff_number": _str("Harmonized System tariff code."),
            "origin_country": _str("ISO-3166 alpha-2 country of manufacture."),
            "currency": _str("ISO-4217 currency code, e.g. USD."),
            "manufacturer": _str("Manufacturer name."),
            "code": _str("SKU or internal product code."),
            "eccn": _str("Export Control Classification Number."),
            "printed_commodity_identifier": _str(
                "Commodity identifier printed on the customs form."
            ),
        },
        required=["description", "quantity", "weight", "value"],
    ),
    _cap(
        "easypost.get_customs_item",
        "Fetch a customs item by ID, with its description, value, weight and tariff code.",
        {
            "customs_item_id": _id(
                "Customs item ID (cstitem_...) from easypost.create_customs_item."
            )
        },
        required=["customs_item_id"],
    ),
    _cap(
        "easypost.create_customs_info",
        "Create a customs declaration to attach to an international shipment.",
        {
            "customs_items": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Customs item objects, or {id} refs from create_customs_item.",
            },
            "contents_type": _str(
                "Contents type such as merchandise, gift, documents, returned_goods, other."
            ),
            "contents_explanation": _str(
                "Explanation, required when contents_type is other."
            ),
            "restriction_type": _str(
                "Restriction type such as none, quarantine, other."
            ),
            "restriction_comments": _str(
                "Comments, required when restriction_type is not none."
            ),
            "customs_certify": _bool("True to electronically certify the information."),
            "customs_signer": _str(
                "Name of the signer, required when customs_certify is true."
            ),
            "non_delivery_option": _str(
                "What to do if undeliverable: return or abandon."
            ),
            "eel_pfc": _str("EEL or PFC code, e.g. NOEEI 30.37(a)."),
        },
        required=["customs_items"],
    ),
    _cap(
        "easypost.get_customs_info",
        "Fetch a customs declaration by ID, with its items, contents type and signer.",
        {
            "customs_info_id": _id(
                "Customs info ID (cstinfo_...) from easypost.create_customs_info."
            )
        },
        required=["customs_info_id"],
    ),
]


SHIPMENT_CAPABILITIES = [
    _cap(
        "easypost.create_shipment",
        "Create a shipment with from/to addresses and a parcel. Response "
        "includes a ``rates`` array. Pick one and pass its id to "
        "``easypost.buy_shipment`` to purchase a label.",
        _shipment_build_props(),
        required=["to_address", "from_address", "parcel"],
    ),
    _cap(
        "easypost.create_and_buy_shipment",
        "Create a shipment and buy its label for one carrier service. Commits funds.",
        {
            **_shipment_build_props(),
            "carrier_accounts": _carrier_accounts_prop(
                "Carrier account ID (ca_...) to buy with, from list_carrier_accounts."
            ),
            "service": _str("Carrier service name to buy, e.g. Priority or GROUND."),
            "insurance": _insurance_prop(),
            "end_shipper_id": _id(
                "End shipper ID (es_...) from easypost.list_end_shippers.",
                "easypost.list_end_shippers",
            ),
        },
        required=[
            "to_address",
            "from_address",
            "parcel",
            "carrier_accounts",
            "service",
        ],
        destructive=True,
    ),
    _cap(
        "easypost.buy_shipment",
        "Purchase a shipping label for a given shipment and rate. "
        "Commits funds against the EasyPost account wallet and prints a real label.",
        {
            "shipment_id": _shipment_id_prop(),
            "rate_id": _str(
                "Rate ID (rate_...) from shipment.rates[].id on a create_shipment result."
            ),
            "insurance": _insurance_prop(),
            "carbon_offset": _bool("Add EasyPost's carbon offset surcharge."),
            "end_shipper_id": _id(
                "End shipper ID (es_...) from easypost.list_end_shippers.",
                "easypost.list_end_shippers",
            ),
        },
        required=["shipment_id", "rate_id"],
        destructive=True,
    ),
    _cap(
        "easypost.get_shipment",
        "Fetch a shipment by ID (including rates and label info if purchased).",
        {"shipment_id": _shipment_id_prop()},
        required=["shipment_id"],
    ),
    _cap(
        "easypost.list_shipments",
        "List shipments with cursor-based pagination.",
        {
            **_page_props("shp_..."),
            "purchased": _bool(
                "True for purchased shipments only, false for unpurchased."
            ),
            "include_children": _bool("True to include shipments of child users."),
        },
    ),
    _cap(
        "easypost.refund_shipment",
        "Request a refund on a purchased shipment. Carrier-dependent. "
        "USPS typically processes within ~14 days; other carriers vary.",
        {"shipment_id": _shipment_id_prop()},
        required=["shipment_id"],
        destructive=True,
    ),
    _cap(
        "easypost.convert_shipment_label",
        "Convert a purchased label to PNG, PDF, ZPL or EPL2. Returns the new label URL.",
        {
            "shipment_id": _shipment_id_prop(),
            "file_format": _str(
                "Target label format.", enum=["PNG", "PDF", "ZPL", "EPL2"]
            ),
        },
        required=["shipment_id", "file_format"],
    ),
    _cap(
        "easypost.insure_shipment",
        "Add EasyPost insurance to a purchased shipment. Charges an insurance fee.",
        {
            "shipment_id": _shipment_id_prop(),
            "amount": _str("Declared value to insure in USD, e.g. 200.00."),
        },
        required=["shipment_id", "amount"],
        destructive=True,
    ),
    _cap(
        "easypost.regenerate_rates",
        "Regenerate rates for an unpurchased shipment using its carrier accounts.",
        {"shipment_id": _shipment_id_prop()},
        required=["shipment_id"],
    ),
    _cap(
        "easypost.generate_shipment_form",
        "Generate a form (e.g. return_packing_slip, commercial_invoice) for a shipment.",
        {
            "shipment_id": _shipment_id_prop(),
            "type": _str("Form type, e.g. return_packing_slip or commercial_invoice."),
            "barcode": _str(
                "Barcode value printed on the form, such as an RMA number."
            ),
            "line_items": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Line items ({product: {title, barcode}, units}) for the form.",
            },
        },
        required=["shipment_id", "type"],
    ),
    _cap(
        "easypost.get_rate",
        "Fetch one rate by ID: carrier, service, price and delivery estimate.",
        {
            "rate_id": _str(
                "Rate ID (rate_...) from shipment.rates[].id on a create_shipment result."
            )
        },
        required=["rate_id"],
    ),
    _cap(
        "easypost.get_stateless_rates",
        "Quote rates without creating a shipment record. Uses the EasyPost beta API.",
        {
            "to_address": _address_input_prop(
                "Destination address (ID or inline object)"
            ),
            "from_address": _address_input_prop("Origin address (ID or inline object)"),
            "parcel": _parcel_input_prop(),
            "carrier_accounts": _carrier_accounts_prop(
                "Carrier account IDs (ca_...) to rate with, from list_carrier_accounts."
            ),
            "service": _str("Limit quotes to this carrier service name."),
            "reference": _str("Caller-defined reference string."),
        },
        required=["to_address", "from_address", "parcel"],
    ),
]


SMARTRATE_CAPABILITIES = [
    _cap(
        "easypost.get_smartrates",
        "Get rates for a shipment with time-in-transit percentiles (SmartRate).",
        {"shipment_id": _shipment_id_prop()},
        required=["shipment_id"],
    ),
    _cap(
        "easypost.estimate_delivery_date",
        "Estimate delivery dates for each rate on a shipment given a planned ship date.",
        {
            "shipment_id": _shipment_id_prop(),
            "planned_ship_date": _str(f"Planned ship date. {_DATE}"),
        },
        required=["shipment_id", "planned_ship_date"],
    ),
    _cap(
        "easypost.recommend_ship_date",
        "Recommend a ship date per rate to arrive by a desired delivery date.",
        {
            "shipment_id": _shipment_id_prop(),
            "desired_delivery_date": _str(f"Desired delivery date. {_DATE}"),
        },
        required=["shipment_id", "desired_delivery_date"],
    ),
    _cap(
        "easypost.estimate_deliver_by",
        "Estimate delivery dates between two ZIP codes for a planned ship date, "
        "without a shipment.",
        {
            "from_zip": _str("Origin ZIP code."),
            "to_zip": _str("Destination ZIP code."),
            "planned_ship_date": _str(f"Planned ship date. {_DATE}"),
            "carriers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Carrier names to estimate for, e.g. USPS or UPS.",
            },
            "saturday_delivery": _bool("True to include Saturday delivery."),
        },
        required=["from_zip", "to_zip", "planned_ship_date", "carriers"],
    ),
    _cap(
        "easypost.estimate_deliver_on",
        "Recommend ship dates between two ZIP codes to arrive on a desired date, "
        "without a shipment.",
        {
            "from_zip": _str("Origin ZIP code."),
            "to_zip": _str("Destination ZIP code."),
            "desired_delivery_date": _str(f"Desired delivery date. {_DATE}"),
            "carriers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Carrier names to estimate for, e.g. USPS or UPS.",
            },
            "saturday_delivery": _bool("True to include Saturday delivery."),
        },
        required=["from_zip", "to_zip", "desired_delivery_date", "carriers"],
    ),
]


_LUMA_PROPS = {
    "ruleset_name": _str("Luma ruleset name configured in the EasyPost dashboard."),
    "planned_ship_date": _str(f"Planned ship date. {_DATE}"),
    "deliver_by_date": _str(f"Deliver-by date, required by some rulesets. {_DATE}"),
}

LUMA_CAPABILITIES = [
    _cap(
        "easypost.get_luma_promise",
        "Pick a rate with a Luma ruleset and return it with a delivery date, without buying.",
        {
            "to_address": _address_input_prop(
                "Destination address (ID or inline object)"
            ),
            "from_address": _address_input_prop("Origin address (ID or inline object)"),
            "parcel": _parcel_input_prop(),
            **_LUMA_PROPS,
        },
        required=[
            "to_address",
            "from_address",
            "parcel",
            "ruleset_name",
            "planned_ship_date",
        ],
    ),
    _cap(
        "easypost.create_and_buy_luma_shipment",
        "Create a shipment and buy the rate a Luma ruleset picks. Commits funds.",
        {
            "to_address": _address_input_prop(
                "Destination address (ID or inline object)"
            ),
            "from_address": _address_input_prop("Origin address (ID or inline object)"),
            "parcel": _parcel_input_prop(),
            "carrier_accounts": _carrier_accounts_prop(
                "Carrier account IDs (ca_...) to rate with; omit for all enabled."
            ),
            **_LUMA_PROPS,
            "insurance": _insurance_prop(),
            "persist_label": _bool(
                "True to return a hosted label URL instead of base64."
            ),
        },
        required=[
            "to_address",
            "from_address",
            "parcel",
            "ruleset_name",
            "planned_ship_date",
        ],
        destructive=True,
    ),
    _cap(
        "easypost.buy_shipment_luma",
        "Buy the rate a Luma ruleset picks for an existing shipment. Commits funds.",
        {"shipment_id": _shipment_id_prop(), **_LUMA_PROPS},
        required=["shipment_id", "ruleset_name", "planned_ship_date"],
        destructive=True,
    ),
]


TRACKER_CAPABILITIES = [
    _cap(
        "easypost.track_shipment",
        "Look up or create a tracker. Pass ``tracker_id`` for an existing "
        "tracker, or ``tracking_code`` (+ optional ``carrier``) to create one.",
        {
            "tracker_id": _id(
                "Existing tracker ID (trk_...) from easypost.list_trackers.",
                "easypost.list_trackers",
            ),
            "tracking_code": _str(
                "Carrier tracking number; required when tracker_id is not set."
            ),
            "carrier": _str(
                "Carrier name such as USPS, UPS, FedEx; improves auto-detection accuracy."
            ),
            "is_return": _bool(
                "True to classify a new tracker as a return package. Create only."
            ),
        },
    ),
    _cap(
        "easypost.list_trackers",
        "List trackers with their latest status, filtered by tracking code or carrier.",
        {
            **_page_props("trk_..."),
            "tracking_code": _str("Only return trackers for this tracking number."),
            "carrier": _str("Only return trackers for this carrier name."),
        },
    ),
    _cap(
        "easypost.get_trackers_batch",
        "Fetch trackers for several tracking codes in one call.",
        {
            "tracking_codes": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Carrier tracking numbers of existing trackers.",
            }
        },
        required=["tracking_codes"],
    ),
    _cap(
        "easypost.delete_tracker",
        "Delete a tracker. Stops future tracking updates for it.",
        {
            "tracker_id": _id(
                "Tracker ID (trk_...) from easypost.list_trackers.",
                "easypost.list_trackers",
            )
        },
        required=["tracker_id"],
        destructive=True,
    ),
]


BATCH_CAPABILITIES = [
    _cap(
        "easypost.create_batch",
        "Create a batch of shipments for bulk label buying, labels and scan forms.",
        {
            "shipments": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Shipment {id} refs or inline shipment objects to include.",
            },
            "reference": _str("Caller-defined reference string for this batch."),
        },
    ),
    _cap(
        "easypost.list_batches",
        "List batches with cursor-based pagination.",
        {
            **_page_props("batch_...", default=10),
            "sort": _str("Sort order by created_at.", enum=["asc", "desc"]),
        },
    ),
    _cap(
        "easypost.get_batch",
        "Fetch a batch by ID, including its status and shipments.",
        {"batch_id": _batch_id_prop()},
        required=["batch_id"],
    ),
    _cap(
        "easypost.add_batch_shipments",
        "Add existing shipments to a batch by shipment ID.",
        {
            "batch_id": _batch_id_prop(),
            "shipment_ids": {
                "type": "array",
                "items": {"type": "string", "x-enum-from": "easypost.list_shipments"},
                "minItems": 1,
                "description": "Shipment IDs (shp_...) from easypost.list_shipments.",
            },
        },
        required=["batch_id", "shipment_ids"],
        destructive=True,
    ),
    _cap(
        "easypost.remove_batch_shipments",
        "Remove shipments from a batch. The shipments themselves are kept.",
        {
            "batch_id": _batch_id_prop(),
            "shipment_ids": {
                "type": "array",
                "items": {"type": "string", "x-enum-from": "easypost.list_shipments"},
                "minItems": 1,
                "description": "Shipment IDs (shp_...) currently in the batch.",
            },
        },
        required=["batch_id", "shipment_ids"],
        destructive=True,
    ),
    _cap(
        "easypost.buy_batch",
        "Buy labels for every shipment in a batch. Commits funds for each label.",
        {"batch_id": _batch_id_prop()},
        required=["batch_id"],
        destructive=True,
    ),
    _cap(
        "easypost.generate_batch_label",
        "Generate one combined label file for all purchased shipments in a batch.",
        {
            "batch_id": _batch_id_prop(),
            "file_format": _str("Combined label format.", enum=["PDF", "ZPL", "EPL2"]),
        },
        required=["batch_id", "file_format"],
    ),
    _cap(
        "easypost.create_batch_scan_form",
        "Create a scan form (manifest) for all shipments in a batch.",
        {"batch_id": _batch_id_prop()},
        required=["batch_id"],
    ),
]


SCAN_FORM_CAPABILITIES = [
    _cap(
        "easypost.create_scan_form",
        "Create a scan form (manifest) so the carrier can scan many packages at once.",
        {
            "shipment_ids": {
                "type": "array",
                "items": {"type": "string", "x-enum-from": "easypost.list_shipments"},
                "minItems": 1,
                "description": "Purchased shipment IDs (shp_...) from the same origin address.",
            }
        },
        required=["shipment_ids"],
    ),
    _cap(
        "easypost.list_scan_forms",
        "List scan forms with cursor-based pagination.",
        _page_props("sf_..."),
    ),
    _cap(
        "easypost.get_scan_form",
        "Fetch a scan form by ID, with its status, tracking codes and form URL.",
        {
            "scan_form_id": _id(
                "Scan form ID (sf_...) from easypost.list_scan_forms.",
                "easypost.list_scan_forms",
            )
        },
        required=["scan_form_id"],
    ),
]


PICKUP_CAPABILITIES = [
    _cap(
        "easypost.create_pickup",
        "Request pickup rates for a purchased shipment or batch. Buy one with buy_pickup.",
        {
            "shipment_id": _shipment_id_prop(),
            "batch_id": _batch_id_prop(),
            "address": _address_input_prop("Pickup address (ID or inline object)"),
            "min_datetime": _str("Earliest pickup datetime (ISO-8601)."),
            "max_datetime": _str("Latest pickup datetime (ISO-8601)."),
            "is_account_address": _bool(
                "True if the pickup address matches the carrier account on file."
            ),
            "instructions": _str("Instructions for the driver."),
            "reference": _str("Caller-defined reference string for this pickup."),
            "carrier_accounts": _carrier_accounts_prop(
                "Carrier account IDs (ca_...) to request pickup rates from."
            ),
        },
        required=["address", "min_datetime", "max_datetime"],
    ),
    _cap(
        "easypost.buy_pickup",
        "Buy a pickup rate, dispatching a carrier driver. May charge a pickup fee.",
        {
            "pickup_id": _pickup_id_prop(),
            "carrier": _str("Carrier from pickup.pickup_rates[].carrier, e.g. UPS."),
            "service": _str(
                "Service from pickup.pickup_rates[].service, e.g. Same-day Pickup."
            ),
        },
        required=["pickup_id", "carrier", "service"],
        destructive=True,
    ),
    _cap(
        "easypost.cancel_pickup",
        "Cancel a bought pickup so the carrier does not send a driver.",
        {"pickup_id": _pickup_id_prop()},
        required=["pickup_id"],
        destructive=True,
    ),
    _cap(
        "easypost.list_pickups",
        "List pickups with cursor-based pagination.",
        _page_props("pickup_..."),
    ),
    _cap(
        "easypost.get_pickup",
        "Fetch a pickup by ID, with its status, pickup rates and confirmation.",
        {"pickup_id": _pickup_id_prop()},
        required=["pickup_id"],
    ),
]


_ORDER_BUILD_PROPS = {
    "to_address": _address_input_prop("Destination address (ID or inline object)"),
    "from_address": _address_input_prop("Origin address (ID or inline object)"),
    "return_address": _address_input_prop("Return address (ID or inline object)"),
    "shipments": {
        "type": "array",
        "items": {"type": "object"},
        "minItems": 1,
        "description": "Shipment objects, each with at least a parcel, shipped together.",
    },
    "customs_info": {
        "type": "object",
        "description": "International customs declaration object for the order.",
    },
    "carrier_accounts": _carrier_accounts_prop(
        "Carrier account IDs (ca_...) to limit rating to; omit for all enabled."
    ),
    "reference": _str("Caller-defined reference string for this order."),
}

ORDER_CAPABILITIES = [
    _cap(
        "easypost.create_order",
        "Create a multi-parcel order and get combined rates. Buy it with easypost.buy_order.",
        _ORDER_BUILD_PROPS,
        required=["to_address", "from_address", "shipments"],
    ),
    _cap(
        "easypost.create_and_buy_order",
        "Create a multi-parcel order and buy labels for all parcels. Commits funds.",
        {
            **_ORDER_BUILD_PROPS,
            "service": _str("Carrier service name to buy, e.g. Priority or GROUND."),
        },
        required=[
            "to_address",
            "from_address",
            "shipments",
            "carrier_accounts",
            "service",
        ],
        destructive=True,
    ),
    _cap(
        "easypost.get_order",
        "Fetch an order by ID, with its shipments and combined rates.",
        {"order_id": _id("Order ID (order_...) from easypost.create_order.")},
        required=["order_id"],
    ),
    _cap(
        "easypost.buy_order",
        "Buy labels for every shipment in an order at one carrier service. Commits funds.",
        {
            "order_id": _id("Order ID (order_...) from easypost.create_order."),
            "carrier": _str("Carrier from order.rates[].carrier, e.g. FedEx."),
            "service": _str("Service from order.rates[].service, e.g. FEDEX_GROUND."),
        },
        required=["order_id", "carrier", "service"],
        destructive=True,
    ),
]


REFUND_CAPABILITIES = [
    _cap(
        "easypost.create_refund",
        "Request carrier refunds for unused labels by tracking code.",
        {
            "carrier": _str("Carrier name the labels were bought from, e.g. USPS."),
            "tracking_codes": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Tracking numbers of the labels to refund.",
            },
        },
        required=["carrier", "tracking_codes"],
        destructive=True,
    ),
    _cap(
        "easypost.list_refunds",
        "List refund requests with cursor-based pagination.",
        _page_props("rfnd_..."),
    ),
    _cap(
        "easypost.get_refund",
        "Fetch a refund request by ID, with its tracking code and refund status.",
        {
            "refund_id": _id(
                "Refund ID (rfnd_...) from easypost.list_refunds.",
                "easypost.list_refunds",
            )
        },
        required=["refund_id"],
    ),
]


def _insurance_id_prop():
    return _id(
        "Insurance ID (ins_...) from easypost.list_insurances.",
        "easypost.list_insurances",
    )


INSURANCE_CAPABILITIES = [
    _cap(
        "easypost.create_insurance",
        "Insure a package shipped outside EasyPost by tracking code. Charges an insurance fee.",
        {
            "tracking_code": _str("Carrier tracking number of the package to insure."),
            "carrier": _str("Carrier name, e.g. USPS; auto-detected when omitted."),
            "amount": _str("Declared value to insure in USD, e.g. 100.00."),
            "reference": _str("Caller-defined reference string."),
            "to_address": _address_input_prop(
                "Destination address (ID or inline object)"
            ),
            "from_address": _address_input_prop("Origin address (ID or inline object)"),
        },
        required=["tracking_code", "amount"],
        destructive=True,
    ),
    _cap(
        "easypost.list_insurances",
        "List insurance records with cursor-based pagination.",
        _page_props("ins_..."),
    ),
    _cap(
        "easypost.get_insurance",
        "Fetch an insurance record by ID, with its amount, status and tracker.",
        {"insurance_id": _insurance_id_prop()},
        required=["insurance_id"],
    ),
    _cap(
        "easypost.refund_insurance",
        "Cancel and refund a standalone insurance record.",
        {"insurance_id": _insurance_id_prop()},
        required=["insurance_id"],
        destructive=True,
    ),
]


def _claim_id_prop():
    return _id("Claim ID (clm_...) from easypost.list_claims.", "easypost.list_claims")


def _base64_list(description):
    return {
        "type": "array",
        "items": {"type": "string", "contentEncoding": "base64"},
        "description": description,
    }


CLAIM_CAPABILITIES = [
    _cap(
        "easypost.create_claim",
        "File an insurance claim for a lost, stolen or damaged package.",
        {
            "tracking_code": _str("Tracking number of the insured package."),
            "type": _str("Claim type.", enum=["loss", "theft", "damage"]),
            "amount": _str("Amount claimed in USD, e.g. 100.00."),
            "description": _str("Detailed description of what happened."),
            "recipient_name": _str("Name of the person to pay the claim to."),
            "contact_email": _str("Email address for claim updates."),
            "reference": _str("Caller-defined reference string."),
            "email_evidence_attachments": _base64_list(
                "Base64 files of email evidence such as order confirmations."
            ),
            "invoice_attachments": _base64_list(
                "Base64 files of invoices for the items."
            ),
            "supporting_documentation_attachments": _base64_list(
                "Base64 files of photos or documents; required for theft and damage."
            ),
        },
        required=["tracking_code", "type", "amount", "description", "contact_email"],
        destructive=True,
    ),
    _cap(
        "easypost.list_claims",
        "List insurance claims with cursor-based pagination.",
        {
            **_page_props("clm_..."),
            "type": _str(
                "Only return claims of this type.", enum=["loss", "theft", "damage"]
            ),
            "status": _str(
                "Only return claims with this status, e.g. submitted or approved."
            ),
        },
    ),
    _cap(
        "easypost.get_claim",
        "Fetch an insurance claim by ID, with its status, amounts and history.",
        {"claim_id": _claim_id_prop()},
        required=["claim_id"],
    ),
    _cap(
        "easypost.cancel_claim",
        "Cancel an open insurance claim so EasyPost stops processing it.",
        {"claim_id": _claim_id_prop()},
        required=["claim_id"],
        destructive=True,
    ),
    _cap(
        "easypost.list_claim_messages",
        "List messages exchanged on an insurance claim.",
        {"claim_id": _claim_id_prop(), **_page_props("message", dates=False)},
        required=["claim_id"],
    ),
    _cap(
        "easypost.create_claim_message",
        "Send a message on an insurance claim. The connector requires idempotency_key.",
        {
            "claim_id": _claim_id_prop(),
            "body": _str("Message text; required when no attachments are sent."),
            "attachments": _base64_list("Base64 files, up to 10 of 10 MB each."),
            "idempotency_key": _str(
                "Unique key of up to 64 ASCII chars so a retry does not post twice.",
                maxLength=64,
            ),
        },
        required=["claim_id", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "easypost.get_claim_payout_report",
        "Fetch the claim payout report for a closed UTC month.",
        {
            "month": _str(
                "Closed UTC month in YYYY-MM format.", pattern="^[0-9]{4}-[0-9]{2}$"
            )
        },
        required=["month"],
    ),
]


def _usps_claim_id_prop():
    return _id(
        "USPS claim ID (usc_...) from easypost.list_usps_claims.",
        "easypost.list_usps_claims",
    )


_INCLUDE_CHILDREN = _bool("True to include records owned by child users.")

USPS_CLAIM_CAPABILITIES = [
    _cap(
        "easypost.list_usps_claims",
        "List USPS carrier claims on the account (requires USPS claims enrollment).",
        {
            **_page_props("usc_...", dates=False),
            "status": _str("Only return claims with this status."),
            "claim_type": _str(
                "Only return claims of this type.", enum=["lost", "damaged"]
            ),
            "tracking_code": _str("Only return claims for this tracking number."),
            "shipment_id": _shipment_id_prop(),
            "include_children": _INCLUDE_CHILDREN,
        },
    ),
    _cap(
        "easypost.list_usps_claims_needing_info",
        "List USPS claims that still need a product value before they can be submitted.",
        {**_page_props("usc_...", dates=False), "include_children": _INCLUDE_CHILDREN},
    ),
    _cap(
        "easypost.get_usps_claim",
        "Fetch a USPS carrier claim by ID, with its status and evidence state.",
        {"usps_claim_id": _usps_claim_id_prop(), "include_children": _INCLUDE_CHILDREN},
        required=["usps_claim_id"],
    ),
    _cap(
        "easypost.create_usps_claim",
        "Create a test-mode USPS claim (test API keys only).",
        {
            "tracking_code": _str("Tracking number of the test shipment."),
            "claim_type": _str(
                "Claim type; defaults to lost.", enum=["lost", "damaged"]
            ),
            "shipment_id": _shipment_id_prop(),
        },
        required=["tracking_code"],
        destructive=True,
    ),
    _cap(
        "easypost.submit_usps_claim_evidence",
        "Submit or replace the product value evidence for one USPS claim.",
        {
            "usps_claim_id": _usps_claim_id_prop(),
            "product_value": _str(
                "Value of the lost or damaged product in USD, e.g. 25.00."
            ),
            "include_children": _INCLUDE_CHILDREN,
        },
        required=["usps_claim_id", "product_value"],
        destructive=True,
    ),
    _cap(
        "easypost.submit_usps_claims_evidence_bulk",
        "Submit product value evidence for many USPS claims at once.",
        {
            "claims": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "id": _usps_claim_id_prop(),
                        "product_value": _str("Product value in USD, e.g. 25.00."),
                    },
                    "required": ["id", "product_value"],
                },
                "description": "Claims to update, each with id and product_value.",
            },
            "include_children": _INCLUDE_CHILDREN,
        },
        required=["claims"],
        destructive=True,
    ),
]


def _event_id_prop():
    return _id("Event ID (evt_...) from easypost.list_events.", "easypost.list_events")


EVENT_CAPABILITIES = [
    _cap(
        "easypost.list_events",
        "List webhook events (tracker updates, batch status, refunds, ...).",
        _page_props("evt_..."),
    ),
    _cap(
        "easypost.get_event",
        "Fetch an event by ID, with its description, status and the object it reports on.",
        {"event_id": _event_id_prop()},
        required=["event_id"],
    ),
    _cap(
        "easypost.list_event_payloads",
        "List the webhook delivery payloads sent for an event.",
        {"event_id": _event_id_prop()},
        required=["event_id"],
    ),
    _cap(
        "easypost.get_event_payload",
        "Fetch one webhook delivery payload for an event.",
        {
            "event_id": _event_id_prop(),
            "payload_id": _id(
                "Payload ID (payload_...) from easypost.list_event_payloads."
            ),
        },
        required=["event_id", "payload_id"],
    ),
]


def _webhook_id_prop():
    return _id(
        "Webhook ID (hook_...) from easypost.list_webhooks.", "easypost.list_webhooks"
    )


_CUSTOM_HEADERS = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "name": _str("Header name."),
            "value": _str("Header value; stored in plaintext by EasyPost."),
        },
        "required": ["name", "value"],
    },
    "description": "Extra headers sent with each delivery; replaces the existing list.",
}

WEBHOOK_CAPABILITIES = [
    _cap(
        "easypost.create_webhook",
        "Register a webhook URL to receive EasyPost events.",
        {
            "url": _str("HTTPS URL that will receive event POSTs."),
            "webhook_secret": _str(
                "Shared secret EasyPost uses to HMAC-sign deliveries."
            ),
            "custom_headers": _CUSTOM_HEADERS,
        },
        required=["url"],
        destructive=True,
    ),
    _cap(
        "easypost.list_webhooks",
        "List the webhooks registered on the account.",
        {},
    ),
    _cap(
        "easypost.get_webhook",
        "Fetch a webhook by ID, with its URL and disabled state. Secrets are removed.",
        {"webhook_id": _webhook_id_prop()},
        required=["webhook_id"],
    ),
    _cap(
        "easypost.update_webhook",
        "Update a webhook's secret or custom headers. Also re-enables a disabled webhook.",
        {
            "webhook_id": _webhook_id_prop(),
            "webhook_secret": _str("New shared secret for HMAC-signing deliveries."),
            "custom_headers": _CUSTOM_HEADERS,
        },
        required=["webhook_id"],
        destructive=True,
    ),
    _cap(
        "easypost.delete_webhook",
        "Delete a webhook. EasyPost stops delivering events to its URL.",
        {"webhook_id": _webhook_id_prop()},
        required=["webhook_id"],
        destructive=True,
    ),
]


_REPORT_TYPE_PROP = _str("Report type.", enum=_REPORT_TYPES)

REPORT_CAPABILITIES = [
    _cap(
        "easypost.create_report",
        "Start generating a CSV report for a date range of up to 31 days.",
        {
            "type": _REPORT_TYPE_PROP,
            "start_date": _str(f"First day of the report. {_DATE}"),
            "end_date": _str(f"Last day, under 31 days after start_date. {_DATE}"),
            "include_children": _INCLUDE_CHILDREN,
            "send_email": _bool("True to email the report when it is ready."),
            "columns": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Exact columns to include instead of the defaults.",
            },
            "additional_columns": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Extra columns to add to the defaults.",
            },
        },
        required=["type", "start_date", "end_date"],
    ),
    _cap(
        "easypost.list_reports",
        "List reports of one type with cursor-based pagination.",
        {"type": _REPORT_TYPE_PROP, **_page_props("report", dates=False)},
        required=["type"],
    ),
    _cap(
        "easypost.get_report",
        "Fetch a report by ID, including its download URL once available.",
        {
            "report_id": _id(
                "Report ID (e.g. shprep_...) from easypost.create_report or list_reports."
            )
        },
        required=["report_id"],
    ),
]


def _end_shipper_id_prop():
    return _id(
        "End shipper ID (es_...) from easypost.list_end_shippers.",
        "easypost.list_end_shippers",
    )


_END_SHIPPER_FIELDS = _address_fields()
_END_SHIPPER_FIELDS["country"] = _str("Country code; must be US.")
_END_SHIPPER_REQUIRED = ["street1", "city", "state", "zip", "country", "phone", "email"]

END_SHIPPER_CAPABILITIES = [
    _cap(
        "easypost.create_end_shipper",
        "Create an end shipper (the merchant a label is bought on behalf of). "
        "Provide name or company.",
        _END_SHIPPER_FIELDS,
        required=_END_SHIPPER_REQUIRED,
    ),
    _cap(
        "easypost.list_end_shippers",
        "List end shippers (merchants labels are bought for) with their addresses.",
        {
            "page_size": _page_props("es_...")["page_size"],
            "after_id": _page_props("es_...")["after_id"],
        },
    ),
    _cap(
        "easypost.get_end_shipper",
        "Fetch an end shipper by ID, with its address and contact details.",
        {"end_shipper_id": _end_shipper_id_prop()},
        required=["end_shipper_id"],
    ),
    _cap(
        "easypost.update_end_shipper",
        "Replace an end shipper's address. All required fields must be sent.",
        {"end_shipper_id": _end_shipper_id_prop(), **_END_SHIPPER_FIELDS},
        required=["end_shipper_id", *_END_SHIPPER_REQUIRED],
        destructive=True,
    ),
]


def _carrier_account_id_prop():
    return _id(
        "Carrier account ID (ca_...) from easypost.list_carrier_accounts.",
        "easypost.list_carrier_accounts",
    )


CARRIER_CAPABILITIES = [
    _cap(
        "easypost.list_carrier_accounts",
        "List carrier accounts (ca_...) for shipment carrier_accounts. No credentials. "
        "Production key only.",
        {},
    ),
    _cap(
        "easypost.get_carrier_account",
        "Fetch a carrier account by ID or reference. Credential values are removed. "
        "Production key only.",
        {"carrier_account_id": _carrier_account_id_prop()},
        required=["carrier_account_id"],
    ),
    _cap(
        "easypost.create_carrier_account",
        "Connect a carrier account. Not for UPS, FedEx, USPS Ship or Amazon. "
        "Production key only.",
        {
            "type": _str(
                "Carrier account type from easypost.list_carrier_types, e.g. CanadaPostAccount.",
                **{"x-enum-from": "easypost.list_carrier_types"},
            ),
            "description": _str("Human-readable label for this account."),
            "reference": _str("Alias usable in place of the account ID."),
            "credentials": {
                "type": "object",
                "description": "Production credential fields listed for this type in list_carrier_types.",
            },
            "test_credentials": {
                "type": "object",
                "description": "Test credential fields listed for this type in list_carrier_types.",
            },
        },
        required=["type", "credentials"],
        destructive=True,
    ),
    _cap(
        "easypost.update_carrier_account",
        "Update a carrier account's description, reference or credentials. "
        "Production key only.",
        {
            "carrier_account_id": _carrier_account_id_prop(),
            "description": _str("Human-readable label for this account."),
            "reference": _str("Alias usable in place of the account ID."),
            "credentials": {
                "type": "object",
                "description": "Production credential fields to change; others are kept.",
            },
            "test_credentials": {
                "type": "object",
                "description": "Test credential fields to change; others are kept.",
            },
        },
        required=["carrier_account_id"],
        destructive=True,
    ),
    _cap(
        "easypost.delete_carrier_account",
        "Delete a carrier account. Shipments can no longer be rated or bought "
        "with it. Production key only.",
        {"carrier_account_id": _carrier_account_id_prop()},
        required=["carrier_account_id"],
        destructive=True,
    ),
    _cap(
        "easypost.list_carrier_types",
        "List the carrier account types that can be connected and their credential fields.",
        {},
    ),
    _cap(
        "easypost.get_carrier_metadata",
        "Fetch carrier service levels, predefined packages, shipment options and features.",
        {
            "carriers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Single-word carrier names to filter by, e.g. usps or fedex.",
            },
            "types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "service_levels",
                        "predefined_packages",
                        "shipment_options",
                        "supported_features",
                    ],
                },
                "description": "Metadata types to include; omit for all.",
            },
        },
    ),
]


def _child_user_id_prop():
    return _id(
        "Child user ID (user_...) from easypost.list_child_users.",
        "easypost.list_child_users",
    )


def _api_key_id_prop():
    return _id(
        "API key ID (ak_...) from easypost.list_api_keys.", "easypost.list_api_keys"
    )


USER_CAPABILITIES = [
    _cap(
        "easypost.get_user",
        "Fetch the authenticated user, or a child user by ID. Production key only.",
        {"user_id": _id("Child user ID (user_...); omit for the authenticated user.")},
    ),
    _cap(
        "easypost.update_user",
        "Update the current user or a child user (name only for child users). "
        "Production key only.",
        {
            "user_id": _id(
                "Child user ID (user_...); omit for the authenticated user."
            ),
            "name": _str("Account display name."),
            "phone_number": _str("Account phone number."),
            "recharge_amount": _str("Wallet auto-recharge amount in USD."),
            "secondary_recharge_amount": _str(
                "Auto-recharge amount for the secondary method."
            ),
            "recharge_threshold": _str(
                "Wallet balance in USD that triggers auto-recharge."
            ),
        },
        destructive=True,
    ),
    _cap(
        "easypost.update_brand",
        "Update the tracking page branding of a user. Production key only.",
        {
            "user_id": _id("User ID (user_...) from easypost.get_user."),
            "background_color": _str("Background hex color, e.g. #FFFFFF."),
            "color": _str("Primary hex color, e.g. #303F9F."),
            "logo": _str("Base64 logo image (PNG, GIF, JPEG or SVG)."),
            "logo_href": _str("URL the logo links to, under 255 characters."),
            "ad": _str("Base64 ad image (PNG, GIF, JPEG or SVG)."),
            "ad_href": _str("URL the ad links to, under 255 characters."),
            "theme": _str("Theme template.", enum=["theme1", "theme2"]),
        },
        required=["user_id"],
        destructive=True,
    ),
    _cap(
        "easypost.create_child_user",
        "Create a child user. API key values are masked in the response. "
        "Production key only.",
        {"name": _str("Child user name; generated when omitted.")},
        destructive=True,
    ),
    _cap(
        "easypost.list_child_users",
        "List child users of this account. Production key only.",
        {
            "page_size": _page_props("user_...")["page_size"],
            "after_id": _page_props("user_...")["after_id"],
        },
    ),
    _cap(
        "easypost.delete_child_user",
        "Remove a child user from this account. Production key only.",
        {"user_id": _child_user_id_prop()},
        required=["user_id"],
        destructive=True,
    ),
    _cap(
        "easypost.list_api_keys",
        "List API keys for this user and its children. Key values are masked. "
        "Production key only.",
        {},
    ),
    _cap(
        "easypost.enable_api_key",
        "Re-enable a disabled API key. Production key only.",
        {"api_key_id": _api_key_id_prop()},
        required=["api_key_id"],
        destructive=True,
    ),
    _cap(
        "easypost.disable_api_key",
        "Disable an API key so requests made with it fail. Production key only.",
        {"api_key_id": _api_key_id_prop()},
        required=["api_key_id"],
        destructive=True,
    ),
    _cap(
        "easypost.delete_api_key",
        "Permanently delete an API key. Production key only.",
        {"api_key_id": _api_key_id_prop()},
        required=["api_key_id"],
        destructive=True,
    ),
]


_PRIORITY = _str("Which saved payment method to use.", enum=["primary", "secondary"])

BILLING_CAPABILITIES = [
    _cap(
        "easypost.list_payment_methods",
        "Show the primary and secondary payment methods on file. Production key only.",
        {},
    ),
    _cap(
        "easypost.fund_wallet",
        "Charge a saved payment method to add funds to the EasyPost wallet. "
        "Production key only.",
        {
            "amount": _str(
                "Amount to add in USD cents, e.g. 2000 for $20.00.", pattern="^[0-9]+$"
            ),
            "priority": _PRIORITY,
        },
        required=["amount", "priority"],
        destructive=True,
    ),
    _cap(
        "easypost.delete_payment_method",
        "Remove a saved payment method from the account. Production key only.",
        {"priority": _PRIORITY},
        required=["priority"],
        destructive=True,
    ),
]


CAPABILITIES = [
    *ADDRESS_CAPABILITIES,
    *PARCEL_CAPABILITIES,
    *CUSTOMS_CAPABILITIES,
    *SHIPMENT_CAPABILITIES,
    *SMARTRATE_CAPABILITIES,
    *LUMA_CAPABILITIES,
    *TRACKER_CAPABILITIES,
    *BATCH_CAPABILITIES,
    *SCAN_FORM_CAPABILITIES,
    *PICKUP_CAPABILITIES,
    *ORDER_CAPABILITIES,
    *REFUND_CAPABILITIES,
    *INSURANCE_CAPABILITIES,
    *CLAIM_CAPABILITIES,
    *USPS_CLAIM_CAPABILITIES,
    *EVENT_CAPABILITIES,
    *WEBHOOK_CAPABILITIES,
    *REPORT_CAPABILITIES,
    *END_SHIPPER_CAPABILITIES,
    *CARRIER_CAPABILITIES,
    *USER_CAPABILITIES,
    *BILLING_CAPABILITIES,
]
