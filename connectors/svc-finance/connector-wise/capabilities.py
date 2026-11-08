"""Wise capability declarations.

Wise's OAuth flow doesn't take a scope parameter — what an app can do is
pre-negotiated with Wise during partner onboarding. We expose a single
empty-scope option so the backend joins to ``scope=`` (ignored by Wise).
"""

_SCOPE_OPTIONS = [
    {
        "scope": "",
        "label": "Access Wise on your behalf (capabilities set by partner onboarding)",
        "capabilities": [
            "wise.list_profiles",
            "wise.get_profile",
            "wise.list_balances",
            "wise.get_balance_statement",
            "wise.create_quote",
            "wise.get_quote",
            "wise.list_recipients",
            "wise.get_recipient",
            "wise.get_recipient_requirements",
            "wise.create_recipient",
            "wise.list_transfers",
            "wise.get_transfer",
            "wise.list_transfer_requirements",
            "wise.create_transfer",
            "wise.fund_transfer",
            "wise.cancel_transfer",
            "wise.list_currencies",
            "wise.get_balance",
            "wise.create_balance",
            "wise.delete_balance",
            "wise.move_balance",
            "wise.get_balance_capacity",
            "wise.get_total_funds",
            "wise.set_excess_money_account",
            "wise.list_hold_limit_breaches",
            "wise.close_hold_limit_breach",
            "wise.list_activities",
            "wise.get_multi_currency_account",
            "wise.get_multi_currency_account_eligibility",
            "wise.list_available_balance_currencies",
            "wise.list_payin_currencies",
            "wise.list_account_details",
            "wise.list_account_details_orders",
            "wise.create_account_details_order",
            "wise.create_bank_details",
            "wise.return_account_details_payment",
            "wise.get_rates",
            "wise.get_comparison",
            "wise.update_quote",
            "wise.get_quote_account_requirements",
            "wise.refresh_quote_account_requirements",
            "wise.check_recipient_compatibility",
            "wise.accept_recipient_confirmations",
            "wise.deactivate_recipient",
            "wise.list_transfer_payments",
            "wise.get_delivery_estimate",
            "wise.get_transfer_payout_info",
            "wise.get_transfer_deposit_details",
            "wise.get_transfer_receipt",
            "wise.get_transfer_us_combined_receipt",
            "wise.get_transfer_noc",
            "wise.create_third_party_transfer",
            "wise.get_third_party_transfer",
            "wise.create_paynow_payment",
            "wise.create_batch_group",
            "wise.get_batch_group",
            "wise.update_batch_group",
            "wise.create_batch_transfer",
            "wise.fund_batch_group",
            "wise.create_batch_payment_initiation",
            "wise.get_batch_payment_initiation",
            "wise.list_direct_debit_accounts",
            "wise.create_direct_debit_account",
            "wise.get_me",
            "wise.get_user",
            "wise.get_user_contact_email",
            "wise.set_user_contact_email",
            "wise.list_addresses",
            "wise.get_address",
            "wise.create_address",
            "wise.get_address_requirements",
            "wise.list_profile_webhooks",
            "wise.get_profile_webhook",
            "wise.create_profile_webhook",
            "wise.delete_profile_webhook",
            "wise.list_cards",
            "wise.get_card",
            "wise.update_card_status",
            "wise.reset_card_pin_count",
            "wise.get_card_permissions",
            "wise.update_card_permissions",
            "wise.get_card_production",
            "wise.produce_card",
            "wise.list_card_payment_tokens",
            "wise.activate_card_payment_token",
            "wise.list_card_orders",
            "wise.get_card_order",
            "wise.create_card_order",
            "wise.list_card_programs",
            "wise.get_card_order_requirements",
            "wise.cancel_card_order",
            "wise.validate_card_address",
            "wise.list_card_transactions",
            "wise.get_card_transaction",
            "wise.get_card_spend_limits",
            "wise.update_card_spend_limits",
            "wise.delete_card_spend_limit",
            "wise.get_profile_spend_limits",
            "wise.update_profile_spend_limits",
            "wise.list_dispute_reasons",
            "wise.list_disputes",
            "wise.get_dispute",
            "wise.submit_dispute",
            "wise.withdraw_dispute",
            "wise.submit_3ds_challenge_result",
            "wise.create_personal_profile",
            "wise.update_personal_profile",
            "wise.create_business_profile",
            "wise.update_business_profile",
            "wise.get_business_representative",
            "wise.update_business_representative",
            "wise.list_directors",
            "wise.add_directors",
            "wise.replace_directors",
            "wise.list_ubos",
            "wise.add_ubos",
            "wise.replace_ubos",
            "wise.open_profile_update_window",
            "wise.close_profile_update_window",
            "wise.create_verification_document",
            "wise.update_verification_document",
            "wise.check_verification_status",
            "wise.list_required_evidences",
            "wise.submit_verification_evidences",
            "wise.list_kyc_reviews",
            "wise.get_kyc_review",
            "wise.create_kyc_review",
            "wise.update_kyc_review",
            "wise.simulate_balance_topup",
            "wise.simulate_transfer_state",
            "wise.simulate_transfer_payout_failure",
            "wise.simulate_incoming_bank_transfer",
            "wise.simulate_incoming_swift",
            "wise.simulate_profile_verification",
            "wise.simulate_verify_all_profiles",
            "wise.simulate_card_production",
            "wise.simulate_card_authorisation",
            "wise.simulate_card_clearing",
            "wise.simulate_card_reversal",
            "wise.list_simulated_card_transactions",
            "wise.list_simulated_kyc_requirements",
            "wise.simulate_kyc_requirement_add",
            "wise.simulate_kyc_requirement_submit",
            "wise.simulate_kyc_review_verify",
            "wise.get_account_details",
            "wise.get_cardholder_spend_limits",
            "wise.update_cardholder_spend_limits",
            "wise.delete_cardholder_spend_limits",
            "wise.create_payment_instrument",
            "wise.get_payment_instrument",
            "wise.confirm_payment_instrument",
            "wise.list_payment_instrument_payins",
            "wise.create_payment_instrument_payin",
            "wise.simulate_payment_instrument_status",
            "wise.simulate_payin_status",
            "wise.create_recipient_link_request",
            "wise.create_payment_instrument_link_request",
            "wise.create_kyc_review_link_request",
            "wise.get_embedded_link_request",
            "wise.simulate_transfer_delivery_update",
            "wise.simulate_sanction_case",
        ],
        "default": True,
    },
]


_ACTIVITY_RESOURCE_TYPES = [
    "ACCRUAL_CHARGE",
    "ACQUIRING_PAYMENT",
    "ASSETS_WITHDRAWAL",
    "BALANCE_CASHBACK",
    "BALANCE_INTEREST",
    "BALANCE_TRANSACTION",
    "BANK_DETAILS_ORDER",
    "BATCH_TRANSFER",
    "CARD_CASHBACK",
    "CARD_ORDER",
    "CARD_TRANSACTION",
    "DIRECT_DEBIT_INSTRUCTION",
    "DIRECT_DEBIT_TRANSACTION",
    "FEE_REFUND",
    "INCIDENT_REFUND",
    "INCORPORATION_ORDER",
    "OPERATIONAL_TRANSACTION",
    "PAYMENT_REQUEST",
    "REWARD",
    "REWARDS_REDEMPTION",
    "SEND_ORDER",
    "SEND_ORDER_EXECUTION",
    "TRANSFER",
]


def _env():
    return {"type": "string", "enum": ["sandbox", "live"], "default": "sandbox"}


def _profile_ref():
    return {"type": ["string", "integer"], "x-enum-from": "wise.list_profiles"}


def _balance_ref():
    return {"type": ["string", "integer"], "x-enum-from": "wise.list_balances"}


def _recipient_ref():
    return {"type": ["string", "integer"], "x-enum-from": "wise.list_recipients"}


def _transfer_ref():
    return {"type": ["string", "integer"], "x-enum-from": "wise.list_transfers"}


def _confirm():
    return {"type": "boolean", "enum": [True, False]}


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _num(description, **extra):
    return {"type": "number", "description": description, **extra}


def _bool(description, **extra):
    return {"type": "boolean", "description": description, **extra}


def _obj(description):
    return {"type": "object", "description": description}


def _arr(description, items=None):
    return {"type": "array", "description": description, "items": items or {}}


def _ref(source, description):
    return {
        "type": ["string", "integer"],
        "x-enum-from": source,
        "description": description,
    }


def _profile_id():
    return _ref("wise.list_profiles", "Profile ID from wise.list_profiles")


def _balance_id():
    return _ref("wise.list_balances", "Balance ID from wise.list_balances")


def _recipient_id(description="Recipient account ID from wise.list_recipients"):
    return _ref("wise.list_recipients", description)


def _transfer_id():
    return _ref("wise.list_transfers", "Transfer ID from wise.list_transfers")


def _idempotency():
    return _str("Dedup token sent as X-idempotence-uuid; UUID4 generated when omitted")


def _cap(capability_id, description, properties, required=(), destructive=False):
    cap = {
        "capability_id": capability_id,
        "provider": "wise",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **properties,
                "environment": {
                    **_env(),
                    "description": "Wise environment to call; sandbox unless set to live",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


def _card_token():
    return _ref("wise.list_cards", "Card token from wise.list_cards")


def _card_order_id():
    return _ref("wise.list_card_orders", "Card order ID from wise.list_card_orders")


def _dispute_id():
    return _ref("wise.list_disputes", "Dispute ID from wise.list_disputes")


def _kyc_review_id():
    return _ref("wise.list_kyc_reviews", "KYC review ID from wise.list_kyc_reviews")


def _people_prop(description):
    return _arr(
        f"{description}: name or first/last name, dateOfBirth, country fields",
        {"type": "object"},
    )


def _personal_props():
    return {
        "first_name": _str("First and middle names"),
        "last_name": _str("Last name"),
        "preferred_name": _str("Preferred name"),
        "first_name_in_kana": _str("First name in Katakana, Japan only"),
        "last_name_in_kana": _str("Last name in Katakana, Japan only"),
        "date_of_birth": _str("Date of birth, YYYY-MM-DD"),
        "address": _obj("Address: country, firstLine, postCode, city, state"),
        "contact_details": _obj("Contact details: email and phoneNumber"),
        "nationality": _str("ISO 3166-1 alpha-3 nationality"),
        "external_customer_id": _str("Your own ID for this customer"),
        "occupations": _arr(
            "Occupations, each with code and format", {"type": "object"}
        ),
    }


def _business_props():
    return {
        "business_name": _str("Registered business name"),
        "business_name_in_katakana": _str("Business name in Katakana, Japan only"),
        "business_free_form_description": _str("What the business does"),
        "registration_number": _str("Company registration number"),
        "acn": _str("Australian Company Number, Australia only"),
        "abn": _str("Australian Business Number, Australia only"),
        "arbn": _str("Australian Registered Body Number, Australia only"),
        "company_type": _str("Legal form, e.g. LIMITED, LLC, SOLE_TRADER"),
        "company_role": _str("User's role, e.g. OWNER or DIRECTOR"),
        "address": _obj("Registered address: country, firstLine, postCode, city"),
        "contact_details": _obj("Contact details: email and phoneNumber"),
        "external_customer_id": _str("Your own ID for this customer"),
        "first_level_category": _str(
            "Industry category, e.g. CONSULTING_IT_BUSINESS_SERVICES"
        ),
        "second_level_category": _str("Industry subcategory"),
        "operational_addresses": _arr(
            "Addresses where the business operates", {"type": "object"}
        ),
        "webpage": _str("Business website URL"),
    }


def _document_props():
    return {
        "type": _str("Document type, e.g. PASSPORT, IDENTITY_CARD, DRIVERS_LICENCE"),
        "first_name": _str("First name as on the document"),
        "last_name": _str("Last name as on the document"),
        "unique_identifier": _str("Document number"),
        "issue_date": _str("Issue date, YYYY-MM-DD"),
        "issuer_country": _str("ISO 3166-1 alpha-2 issuing country"),
        "issuer_state": _str("Issuing state where relevant"),
        "expiry_date": _str("Expiry date, YYYY-MM-DD"),
        "nationality": _str("ISO 3166-1 alpha-2 nationality"),
    }


def _settlement_props():
    return {
        "profile_id": _profile_id(),
        "card_token": _card_token(),
        "amount": _num("Amount to settle; may differ from the authorisation"),
        "currency": _str("Transaction currency code"),
        "ref": _obj(
            "reference object from the wise.simulate_card_authorisation result"
        ),
        "transaction_type": _str("Kind of transaction, same as the authorisation"),
    }


def _card_holder_profile_id():
    return _int("Cardholder's personal profile ID, as used on the business card order")


def _payment_instrument_id():
    return _str("Payment instrument ID from wise.create_payment_instrument")


def _redirect_url():
    return _str("Your URL Wise sends the user back to when the flow ends")


CAPABILITIES = [
    {
        "capability_id": "wise.list_profiles",
        "provider": "wise",
        "description": "List the user's Wise profiles (personal/business)",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_profile",
        "provider": "wise",
        "description": "Fetch a single profile",
        "parameter_schema": {
            "type": "object",
            "properties": {"profile_id": _profile_ref(), "environment": _env()},
            "required": ["profile_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.list_balances",
        "provider": "wise",
        "description": "List multi-currency balances for a profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "types": {"type": "string", "default": "STANDARD"},
                "environment": _env(),
            },
            "required": ["profile_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_balance_statement",
        "provider": "wise",
        "description": "Balance statement (transactions for a balance)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "balance_id": _balance_ref(),
                "interval_start": {"type": "string"},
                "interval_end": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": ["FLAT", "COMPACT", "PDF"],
                    "default": "FLAT",
                },
                "environment": _env(),
            },
            "required": ["profile_id", "balance_id", "interval_start", "interval_end"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.create_quote",
        "provider": "wise",
        "description": "Create an exchange quote (source or target amount)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "source_currency": {"type": "string"},
                "target_currency": {"type": "string"},
                "source_amount": {"type": "number"},
                "target_amount": {"type": "number"},
                "pay_out": {"type": "string", "default": "BANK_TRANSFER"},
                "preferred_pay_in": {"type": "string"},
                "target_account": _recipient_id(),
                "payment_metadata": _obj(
                    "Extra metadata such as transferNature for BRL"
                ),
                "environment": _env(),
            },
            "required": ["profile_id", "source_currency", "target_currency"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_quote",
        "provider": "wise",
        "description": "Fetch a single quote",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "quote_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["profile_id", "quote_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.list_recipients",
        "provider": "wise",
        "description": "List recipients (target accounts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "currency": {"type": "string"},
                "environment": _env(),
            },
            "required": ["profile_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_recipient",
        "provider": "wise",
        "description": "Fetch a single recipient",
        "parameter_schema": {
            "type": "object",
            "properties": {"recipient_id": _recipient_ref(), "environment": _env()},
            "required": ["recipient_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_recipient_requirements",
        "provider": "wise",
        "description": "Required fields per currency/recipient type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_currency": {"type": "string"},
                "target_currency": {"type": "string"},
                "source_amount": {"type": "number"},
                "environment": _env(),
            },
            "required": ["source_currency", "target_currency", "source_amount"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.create_recipient",
        "provider": "wise",
        "description": "Create a recipient account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "currency": {"type": "string"},
                "type": {"type": "string"},
                "account_holder_name": {"type": "string"},
                "details": {"type": "object"},
                "environment": _env(),
            },
            "required": [
                "profile_id",
                "currency",
                "type",
                "account_holder_name",
                "details",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.list_transfers",
        "provider": "wise",
        "description": "List transfers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile": _profile_ref(),
                "status": {"type": "string"},
                "source_currency": {"type": "string"},
                "target_currency": {"type": "string"},
                "created_date_start": {"type": "string"},
                "created_date_end": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "environment": _env(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.get_transfer",
        "provider": "wise",
        "description": "Fetch a single transfer",
        "parameter_schema": {
            "type": "object",
            "properties": {"transfer_id": _transfer_ref(), "environment": _env()},
            "required": ["transfer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.list_transfer_requirements",
        "provider": "wise",
        "description": "Transfer-time required fields for a target account / quote",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_account": {"type": ["string", "integer"]},
                "quote_uuid": {"type": "string"},
                "environment": _env(),
            },
            "required": ["target_account", "quote_uuid"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.create_transfer",
        "provider": "wise",
        "description": "Create a transfer (money movement)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_account": _recipient_ref(),
                "quote_uuid": {"type": "string"},
                "customer_transaction_id": {"type": "string"},
                "details": {"type": "object"},
                "environment": _env(),
            },
            "required": [
                "target_account",
                "quote_uuid",
                "customer_transaction_id",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.fund_transfer",
        "provider": "wise",
        "description": "Fund a created transfer from balance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _profile_ref(),
                "transfer_id": _transfer_ref(),
                "type": {"type": "string", "enum": ["BALANCE"], "default": "BALANCE"},
                "environment": _env(),
            },
            "required": ["profile_id", "transfer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.cancel_transfer",
        "provider": "wise",
        "description": "Cancel a pending transfer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transfer_id": _transfer_ref(),
                "environment": _env(),
            },
            "required": ["transfer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wise.list_currencies",
        "provider": "wise",
        "description": "Supported currencies",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    _cap(
        "wise.get_balance",
        "Fetch a single balance account",
        {"profile_id": _profile_id(), "balance_id": _balance_id()},
        required=["profile_id", "balance_id"],
    ),
    _cap(
        "wise.create_balance",
        "Open a currency balance or savings jar",
        {
            "profile_id": _profile_id(),
            "currency": _str("ISO 4217 currency code for the new balance, e.g. EUR"),
            "type": _str(
                "STANDARD for a currency balance or SAVINGS for a jar",
                enum=["STANDARD", "SAVINGS"],
                default="STANDARD",
            ),
            "name": _str("Jar name; required when type is SAVINGS"),
            "idempotency_key": _idempotency(),
        },
        required=["profile_id", "currency", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "wise.delete_balance",
        "Close an empty balance account",
        {"profile_id": _profile_id(), "balance_id": _balance_id()},
        required=["profile_id", "balance_id"],
        destructive=True,
    ),
    _cap(
        "wise.move_balance",
        "Convert or move money between balances (money movement)",
        {
            "profile_id": _profile_id(),
            "quote_id": _str("Quote ID with payOut BALANCE from wise.create_quote"),
            "source_balance_id": _balance_id(),
            "target_balance_id": _balance_id(),
            "amount": _num("Amount to move for same-currency movements"),
            "currency": _str("ISO 4217 currency code of amount"),
            "idempotency_key": _idempotency(),
        },
        required=["profile_id", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "wise.get_balance_capacity",
        "Deposit limit remaining for a profile",
        {
            "profile_id": _profile_id(),
            "currency": _str("ISO 4217 currency code to express the limit in"),
        },
        required=["profile_id", "currency"],
    ),
    _cap(
        "wise.get_total_funds",
        "Total funds across balances in one currency",
        {
            "profile_id": _profile_id(),
            "currency": _str("ISO 4217 currency code to total in, e.g. GBP"),
        },
        required=["profile_id", "currency"],
    ),
    _cap(
        "wise.set_excess_money_account",
        "Set the recipient that receives funds above the hold limit",
        {
            "profile_id": _profile_id(),
            "recipient_id": _recipient_id(),
        },
        required=["profile_id", "recipient_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_hold_limit_breaches",
        "Balances over the regulatory hold limit for the profile's country, with state",
        {
            "profile_id": _profile_id(),
            "state": _str("Filter by breach state", enum=["OPEN", "CLOSED"]),
            "closing_reason": _str(
                "Filter by closing reason",
                enum=["AUTOMATICALLY_RESOLVED", "MANUALLY_RESOLVED"],
            ),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.close_hold_limit_breach",
        "Close a hold limit breach by refunding excess funds to a recipient",
        {
            "profile_id": _profile_id(),
            "hold_limit_breach_id": _ref(
                "wise.list_hold_limit_breaches",
                "Breach ID from wise.list_hold_limit_breaches",
            ),
            "target_recipient_id": _recipient_id(
                "Recipient ID from wise.list_recipients that receives the excess"
            ),
        },
        required=["profile_id", "hold_limit_breach_id", "target_recipient_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_activities",
        "List account activity for a profile (cursor paginated)",
        {
            "profile_id": _profile_id(),
            "monetary_resource_type": _str(
                "Filter by the kind of resource behind the activity",
                enum=_ACTIVITY_RESOURCE_TYPES,
            ),
            "status": _str(
                "Filter by activity status",
                enum=[
                    "REQUIRES_ATTENTION",
                    "IN_PROGRESS",
                    "UPCOMING",
                    "COMPLETED",
                    "CANCELLED",
                ],
            ),
            "since": _str("Only activity after this ISO 8601 timestamp"),
            "until": _str("Only activity before this ISO 8601 timestamp"),
            "next_cursor": _str("Cursor from a previous wise.list_activities call"),
            "size": _int("Page size", minimum=1, maximum=100, default=10),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.get_multi_currency_account",
        "Fetch the multi-currency account for a profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.get_multi_currency_account_eligibility",
        "Check whether a profile or location can open a multi-currency account",
        {
            "profile_id": _profile_id(),
            "country": _str("ISO 3166-1 alpha-2 country code to check instead"),
            "state": _str("State code when country is US"),
        },
    ),
    _cap(
        "wise.list_available_balance_currencies",
        "Currencies a profile can open balances in",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.list_payin_currencies",
        "Currencies a profile can receive into with account details",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.list_account_details",
        "Bank account details (IBAN, routing) issued to a profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.list_account_details_orders",
        "List bank account details orders for a currency",
        {
            "profile_id": _profile_id(),
            "currency": _str("ISO 4217 currency code of the orders"),
        },
        required=["profile_id", "currency"],
    ),
    _cap(
        "wise.create_account_details_order",
        "Order bank account details for a currency",
        {
            "profile_id": _profile_id(),
            "currency": _str("ISO 4217 currency code to get account details for"),
        },
        required=["profile_id", "currency"],
        destructive=True,
    ),
    _cap(
        "wise.create_bank_details",
        "Issue bank account details on an existing balance",
        {"profile_id": _profile_id(), "balance_id": _balance_id()},
        required=["profile_id", "balance_id"],
        destructive=True,
    ),
    _cap(
        "wise.return_account_details_payment",
        "Return an incoming payment to its sender (money movement)",
        {
            "profile_id": _profile_id(),
            "payment_id": _str("Incoming payment ID from the account details webhook"),
            "reason": _str(
                "Return reason; required for SWIFT payments",
                enum=[
                    "INCORRECT_ACCOUNT_NUMBER",
                    "CLOSED_ACCOUNT",
                    "BLOCKED_ACCOUNT",
                    "CANCELLATION_REQUEST",
                    "REGULATORY",
                    "CUSTOMER_REQUEST",
                ],
            ),
        },
        required=["profile_id", "payment_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_rates",
        "Current or historical exchange rates",
        {
            "source": _str("Source currency code, e.g. USD"),
            "target": _str("Target currency code, e.g. EUR"),
            "time": _str(
                "Timestamp for a single historic rate, e.g. 2024-03-13T14:53:01"
            ),
            "from": _str("Start of a rate history period (date or timestamp)"),
            "to": _str("End of a rate history period (date or timestamp)"),
            "group": _str(
                "Grouping interval for history", enum=["day", "hour", "minute"]
            ),
        },
    ),
    _cap(
        "wise.get_comparison",
        "Compare Wise price and speed against other providers",
        {
            "source_currency": _str("Currency to send, e.g. GBP"),
            "target_currency": _str("Currency to receive, e.g. EUR"),
            "send_amount": _num("Amount to send; give this or recipient_gets_amount"),
            "recipient_gets_amount": _num("Amount the recipient should receive"),
            "source_country": _str("ISO 3166-1 alpha-2 country the money is sent from"),
            "target_country": _str("ISO 3166-1 alpha-2 country the money is sent to"),
            "provider_country": _str("Country of the providers to compare"),
            "pay_in_method": _str("Pay-in method to price, e.g. BANK_TRANSFER"),
            "filter": _str("Limit to popular providers", enum=["POPULAR"]),
            "providers": _str("Comma-separated provider aliases to include"),
            "number_of_providers": _int("Maximum providers to return", minimum=1),
            "include_wise": _bool("Include Wise itself in the comparison"),
        },
        required=["source_currency", "target_currency"],
    ),
    _cap(
        "wise.update_quote",
        "Attach a recipient or payout method to an existing quote",
        {
            "profile_id": _profile_id(),
            "quote_id": _str("Quote ID from wise.create_quote"),
            "target_account": _recipient_id(),
            "pay_out": _str("Payout method, e.g. BANK_TRANSFER, SWIFT_OUR, BALANCE"),
            "payment_metadata": _obj("Extra metadata such as transferNature for BRL"),
        },
        required=["profile_id", "quote_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_quote_account_requirements",
        "Recipient fields required for a quote",
        {
            "quote_id": _str("Quote ID from wise.create_quote"),
            "originator_legal_entity_type": _str(
                "Sender entity type", enum=["PRIVATE", "BUSINESS"]
            ),
            "address_required": _bool("Include recipient address fields"),
        },
        required=["quote_id"],
    ),
    _cap(
        "wise.refresh_quote_account_requirements",
        "Re-check recipient requirements with partly filled details",
        {
            "quote_id": _str("Quote ID from wise.create_quote"),
            "profile_id": _profile_id(),
            "currency": _str("Recipient currency code, e.g. EUR"),
            "type": _str("Recipient type from wise.get_quote_account_requirements"),
            "account_holder_name": _str("Recipient full name"),
            "owned_by_customer": _bool("Whether the account belongs to the sender"),
            "details": _obj("Recipient details filled so far"),
            "originator_legal_entity_type": _str(
                "Sender entity type", enum=["PRIVATE", "BUSINESS"]
            ),
        },
        required=["quote_id"],
    ),
    _cap(
        "wise.check_recipient_compatibility",
        "Check a recipient can receive a quote's payout",
        {
            "recipient_id": _recipient_id(),
            "quote_id": _str("Quote ID from wise.create_quote"),
        },
        required=["recipient_id", "quote_id"],
    ),
    _cap(
        "wise.accept_recipient_confirmations",
        "Accept name-check confirmation outcomes for a recipient",
        {
            "recipient_id": _recipient_id(),
            "quote_id": _str("Quote ID, if the confirmation result returned one"),
            "accepted_outcomes": _bool("Accept the outcomes shown", default=True),
        },
        required=["recipient_id"],
        destructive=True,
    ),
    _cap(
        "wise.deactivate_recipient",
        "Deactivate a recipient account",
        {"recipient_id": _recipient_id()},
        required=["recipient_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_transfer_payments",
        "Completed pay-in payments for a transfer",
        {"transfer_id": _transfer_id()},
        required=["transfer_id"],
    ),
    _cap(
        "wise.get_delivery_estimate",
        "Estimated delivery time for a transfer",
        {
            "transfer_id": _transfer_id(),
            "timezone": _str("Timezone ID for formatted text, e.g. Europe/London"),
        },
        required=["transfer_id"],
    ),
    _cap(
        "wise.get_transfer_payout_info",
        "Banking partner payout details for a transfer",
        {"transfer_id": _transfer_id()},
        required=["transfer_id"],
    ),
    _cap(
        "wise.get_transfer_deposit_details",
        "Bank details to fund a transfer by bank transfer",
        {"profile_id": _profile_id(), "transfer_id": _transfer_id()},
        required=["profile_id", "transfer_id"],
    ),
    _cap(
        "wise.get_transfer_receipt",
        "Transfer receipt PDF (base64)",
        {"transfer_id": _transfer_id()},
        required=["transfer_id"],
    ),
    _cap(
        "wise.get_transfer_us_combined_receipt",
        "US combined disclosure receipt PDF (base64)",
        {"transfer_id": _transfer_id()},
        required=["transfer_id"],
    ),
    _cap(
        "wise.get_transfer_noc",
        "Non objection certificate PDF for an INR transfer (base64)",
        {"transfer_id": _transfer_id()},
        required=["transfer_id"],
    ),
    _cap(
        "wise.create_third_party_transfer",
        "Create a transfer on behalf of a third party (money movement)",
        {
            "profile_id": _profile_id(),
            "original_transfer_id": _str(
                "Your unique transfer ID; Wise uses it to drop duplicate requests"
            ),
            "target_account": _recipient_id(),
            "source_account": _recipient_id(
                "Refund recipient ID from wise.list_recipients"
            ),
            "quote_id": _str("Quote ID from wise.create_quote; one transfer per quote"),
            "details": _obj("Transfer details such as reference"),
            "originator": _obj("Ultimate sender of funds (legal entity details)"),
        },
        required=[
            "profile_id",
            "original_transfer_id",
            "target_account",
            "quote_id",
            "details",
            "originator",
        ],
        destructive=True,
    ),
    _cap(
        "wise.get_third_party_transfer",
        "Fetch a third party transfer",
        {
            "profile_id": _profile_id(),
            "transfer_id": _str("Transfer ID from wise.create_third_party_transfer"),
        },
        required=["profile_id", "transfer_id"],
    ),
    _cap(
        "wise.create_paynow_payment",
        "Generate PayNow QR details to fund an SGD payin session",
        {
            "profile_id": _profile_id(),
            "payin_session_id": _str("Payin session ID from the Wise payin flow"),
        },
        required=["profile_id", "payin_session_id"],
        destructive=True,
    ),
    _cap(
        "wise.create_batch_group",
        "Create a batch group to send up to 1000 transfers together",
        {
            "profile_id": _profile_id(),
            "source_currency": _str(
                "Currency every transfer in the batch is paid from"
            ),
            "name": _str("Your label for the batch"),
        },
        required=["profile_id", "source_currency", "name"],
        destructive=True,
    ),
    _cap(
        "wise.get_batch_group",
        "Fetch a batch group with its status and version",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
        },
        required=["profile_id", "batch_group_id"],
    ),
    _cap(
        "wise.update_batch_group",
        "Complete (close for funding) or cancel a batch group",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
            "status": _str(
                "COMPLETED closes the group; CANCELLED cancels every transfer",
                enum=["COMPLETED", "CANCELLED"],
            ),
            "version": _int("Current batch group version from wise.get_batch_group"),
        },
        required=["profile_id", "batch_group_id", "status", "version"],
        destructive=True,
    ),
    _cap(
        "wise.create_batch_transfer",
        "Add a transfer to a batch group",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
            "target_account": _recipient_id(),
            "source_account": _recipient_id(
                "Refund recipient ID from wise.list_recipients"
            ),
            "quote_uuid": _str("Quote ID from wise.create_quote"),
            "customer_transaction_id": _str(
                "Your unique UUID for this transfer; Wise uses it to drop duplicates"
            ),
            "details": _obj("Transfer details such as reference and transferPurpose"),
        },
        required=[
            "profile_id",
            "batch_group_id",
            "target_account",
            "quote_uuid",
            "customer_transaction_id",
        ],
        destructive=True,
    ),
    _cap(
        "wise.fund_batch_group",
        "Fund a completed batch group from balance (money movement)",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
        },
        required=["profile_id", "batch_group_id"],
        destructive=True,
    ),
    _cap(
        "wise.create_batch_payment_initiation",
        "Fund a completed batch group by direct debit (money movement)",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
            "direct_debit_account_id": _ref(
                "wise.list_direct_debit_accounts",
                "Direct debit account ID from wise.list_direct_debit_accounts",
            ),
            "reference": _str("Payment reference, up to 10 characters", maxLength=10),
        },
        required=["profile_id", "batch_group_id", "direct_debit_account_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_batch_payment_initiation",
        "Fetch a batch group direct debit payment initiation",
        {
            "profile_id": _profile_id(),
            "batch_group_id": _str("Batch group ID from wise.create_batch_group"),
            "payment_initiation_id": _str(
                "Payment initiation ID from wise.create_batch_payment_initiation"
            ),
        },
        required=["profile_id", "batch_group_id", "payment_initiation_id"],
    ),
    _cap(
        "wise.list_direct_debit_accounts",
        "List linked direct debit bank accounts",
        {
            "profile_id": _profile_id(),
            "type": _str(
                "Direct debit scheme: ACH for USD, EFT for CAD",
                enum=["ACH", "EFT"],
                default="ACH",
            ),
            "currency": _str(
                "Account currency code: USD for ACH, CAD for EFT", default="USD"
            ),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.create_direct_debit_account",
        "Link a bank account for direct debit funding",
        {
            "profile_id": _profile_id(),
            "type": _str(
                "Direct debit scheme: ACH for USD, EFT for CAD",
                enum=["ACH", "EFT"],
                default="ACH",
            ),
            "currency": _str(
                "Account currency code: USD for ACH, CAD for EFT", default="USD"
            ),
            "details": _obj("Bank details: accountNumber, routingNumber, accountType"),
        },
        required=["profile_id", "details"],
        destructive=True,
    ),
    _cap("wise.get_me", "Fetch the user who owns the access token", {}),
    _cap(
        "wise.get_user",
        "Fetch a Wise user by ID",
        {"user_id": _str("User ID from wise.get_me or a profile's userId")},
        required=["user_id"],
    ),
    _cap(
        "wise.get_user_contact_email",
        "Fetch the contact email set for a user",
        {"user_id": _str("User ID from wise.get_me or a profile's userId")},
        required=["user_id"],
    ),
    _cap(
        "wise.set_user_contact_email",
        "Set the email Wise uses to contact a user",
        {
            "user_id": _str("User ID from wise.get_me or a profile's userId"),
            "email": _str("New contact email address"),
        },
        required=["user_id", "email"],
        destructive=True,
    ),
    _cap(
        "wise.list_addresses",
        "List addresses saved on the user's profiles",
        {"profile_id": _profile_id()},
    ),
    _cap(
        "wise.get_address",
        "Fetch a single address",
        {
            "address_id": _ref(
                "wise.list_addresses", "Address ID from wise.list_addresses"
            )
        },
        required=["address_id"],
    ),
    _cap(
        "wise.create_address",
        "Create or update a profile address",
        {
            "profile_id": _profile_id(),
            "details": _obj("Address: country, firstLine, postCode, city, state"),
        },
        required=["profile_id", "details"],
        destructive=True,
    ),
    _cap(
        "wise.get_address_requirements",
        "Address fields required per country (pass details for follow-up fields)",
        {
            "profile_id": _profile_id(),
            "details": _obj(
                "Partial address, e.g. country and state, to refine fields"
            ),
        },
    ),
    _cap(
        "wise.list_profile_webhooks",
        "List webhook subscriptions on a profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.get_profile_webhook",
        "Fetch a profile webhook subscription",
        {
            "profile_id": _profile_id(),
            "subscription_id": _ref(
                "wise.list_profile_webhooks",
                "Subscription ID from wise.list_profile_webhooks",
            ),
        },
        required=["profile_id", "subscription_id"],
    ),
    _cap(
        "wise.create_profile_webhook",
        "Subscribe an HTTPS URL to a profile event",
        {
            "profile_id": _profile_id(),
            "name": _str("Your label for the subscription"),
            "trigger_on": _str("Event type, e.g. transfers#state-change"),
            "url": _str("HTTPS URL that receives the events"),
            "version": _str("Event payload version, e.g. 2.0.0", default="2.0.0"),
        },
        required=["profile_id", "name", "trigger_on", "url"],
        destructive=True,
    ),
    _cap(
        "wise.delete_profile_webhook",
        "Delete a profile webhook subscription",
        {
            "profile_id": _profile_id(),
            "subscription_id": _ref(
                "wise.list_profile_webhooks",
                "Subscription ID from wise.list_profile_webhooks",
            ),
        },
        required=["profile_id", "subscription_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_cards",
        "Cards on a profile with status and holder (page_number paginated)",
        {
            "profile_id": _profile_id(),
            "page_size": _int("Cards per page", minimum=10, maximum=100, default=10),
            "page_number": _int("Page number, starting at 1", minimum=1, default=1),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.get_card",
        "Fetch card details (no PAN or CVV)",
        {"profile_id": _profile_id(), "card_token": _card_token()},
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.update_card_status",
        "Freeze, unfreeze or permanently block a card",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "status": _str(
                "ACTIVE or FROZEN; BLOCKED is permanent",
                enum=["ACTIVE", "FROZEN", "BLOCKED"],
            ),
        },
        required=["profile_id", "card_token", "status"],
        destructive=True,
    ),
    _cap(
        "wise.reset_card_pin_count",
        "Reset wrong PIN attempts so the card works again",
        {"profile_id": _profile_id(), "card_token": _card_token()},
        required=["profile_id", "card_token"],
        destructive=True,
    ),
    _cap(
        "wise.get_card_permissions",
        "Spending permissions (online, ATM, contactless) on a card",
        {"profile_id": _profile_id(), "card_token": _card_token()},
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.update_card_permissions",
        "Enable or disable card spending permissions",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "permissions": _arr(
                "Permissions to change, each with type and is_enabled",
                {
                    "type": "object",
                    "properties": {
                        "type": _str(
                            "Permission type",
                            enum=[
                                "ECOM",
                                "POS_CHIP",
                                "POS_MAGSTRIPE",
                                "POS_CONTACTLESS",
                                "ATM_WITHDRAWAL",
                                "MOBILE_WALLETS",
                            ],
                        ),
                        "is_enabled": _bool("Whether the permission is on"),
                    },
                    "required": ["type", "is_enabled"],
                },
            ),
        },
        required=["profile_id", "card_token", "permissions"],
        destructive=True,
    ),
    _cap(
        "wise.get_card_production",
        "Kiosk production status of a card",
        {"profile_id": _profile_id(), "card_token": _card_token()},
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.produce_card",
        "Send a card to a kiosk machine for printing",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "kiosk_id": _str("Kiosk identifier, e.g. WIS00001"),
        },
        required=["profile_id", "card_token", "kiosk_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_card_payment_tokens",
        "Digital wallet tokens (Apple Pay, Google Pay) linked to a card",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "wallet_names": _arr(
                "Wallets to check; both when omitted",
                {"type": "string", "enum": ["APPLE_PAY", "GOOGLE_PAY"]},
            ),
        },
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.activate_card_payment_token",
        "Approve or decline a manually provisioned wallet token",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "payment_token_reference": _str(
                "Payment token unique reference from wise.list_card_payment_tokens"
            ),
            "activation": _str("Decision", enum=["APPROVE", "DECLINE"]),
        },
        required=[
            "profile_id",
            "card_token",
            "payment_token_reference",
            "activation",
        ],
        destructive=True,
    ),
    _cap(
        "wise.list_card_orders",
        "Card orders with status and delivery details (page_number paginated)",
        {
            "profile_id": _profile_id(),
            "page_size": _int("Orders per page", minimum=10, maximum=100, default=10),
            "page_number": _int("Page number, starting at 1", minimum=1, default=1),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.get_card_order",
        "Fetch a card order",
        {"profile_id": _profile_id(), "card_order_id": _card_order_id()},
        required=["profile_id", "card_order_id"],
    ),
    _cap(
        "wise.create_card_order",
        "Order a virtual or physical card",
        {
            "profile_id": _profile_id(),
            "program": _str("Card program name from wise.list_card_programs"),
            "card_holder_name": _str("Cardholder full name"),
            "embossed_name": _str(
                "Name printed on a physical card, up to 22 characters"
            ),
            "phone_number": _str("Cardholder phone with + and country code"),
            "address": _obj("Billing or delivery address; required for physical cards"),
            "delivery_option": _str(
                "Physical card delivery method",
                enum=[
                    "POSTAL_SERVICE_STANDARD",
                    "POSTAL_SERVICE_WITH_TRACKING",
                    "KIOSK_COLLECTION",
                ],
            ),
            "lifetime_limit": _num(
                "Optional lifetime spending limit; 0 blocks spending"
            ),
            "card_holder_profile_id": _int("Cardholder profile ID for business cards"),
            "replacement_details": _obj("Card being replaced, with reason"),
            "idempotency_key": _idempotency(),
        },
        required=["profile_id", "program", "card_holder_name", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "wise.list_card_programs",
        "Card programs a profile can order",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.get_card_order_requirements",
        "Outstanding requirements (KYC, PIN) for a card order",
        {"profile_id": _profile_id(), "card_order_id": _card_order_id()},
        required=["profile_id", "card_order_id"],
    ),
    _cap(
        "wise.cancel_card_order",
        "Cancel a card order",
        {"profile_id": _profile_id(), "card_order_id": _card_order_id()},
        required=["profile_id", "card_order_id"],
        destructive=True,
    ),
    _cap(
        "wise.validate_card_address",
        "Check a card delivery address is valid",
        {
            "first_line": _str("Street and house number"),
            "second_line": _str("Second address line"),
            "third_line": _str("Third address line"),
            "city": _str("City"),
            "post_code": _str("Postal code"),
            "state": _str("State code where the country uses states"),
            "country": _str("ISO 3166-1 alpha-2 country code"),
        },
        required=["country"],
    ),
    _cap(
        "wise.list_card_transactions",
        "List transactions on a card (pass last_id for the next page)",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "from_creation_time": _str("Range start, ISO 8601 UTC timestamp"),
            "to_creation_time": _str("Range end, ISO 8601 UTC timestamp"),
            "page_size": _int(
                "Transactions per page", minimum=10, maximum=100, default=20
            ),
            "last_id": _int(
                "last_id from the previous wise.list_card_transactions call"
            ),
        },
        required=[
            "profile_id",
            "card_token",
            "from_creation_time",
            "to_creation_time",
        ],
    ),
    _cap(
        "wise.get_card_transaction",
        "Fetch a card transaction",
        {
            "profile_id": _profile_id(),
            "transaction_id": _str(
                "Card transaction ID from wise.list_card_transactions"
            ),
        },
        required=["profile_id", "transaction_id"],
    ),
    _cap(
        "wise.get_card_spend_limits",
        "Spending limits set on a card",
        {"profile_id": _profile_id(), "card_token": _card_token()},
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.update_card_spend_limits",
        "Set per-transaction, daily, monthly or lifetime limits on a card",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "currency": _str("Currency code the limits are expressed in"),
            "transaction": _num("Maximum per transaction"),
            "daily": _num("Maximum per day"),
            "monthly": _num("Maximum per month"),
            "lifetime": _num("Maximum over the card's lifetime"),
        },
        required=["profile_id", "card_token", "currency"],
        destructive=True,
    ),
    _cap(
        "wise.delete_card_spend_limit",
        "Remove one spending limit from a card",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "granularity": _str("Limit window to remove, e.g. DAILY or MONTHLY"),
        },
        required=["profile_id", "card_token", "granularity"],
        destructive=True,
    ),
    _cap(
        "wise.get_profile_spend_limits",
        "Spending limits that apply to every card on a profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.update_profile_spend_limits",
        "Set profile-wide daily and monthly card limits; Wise needs both",
        {
            "profile_id": _profile_id(),
            "type": _str("Transaction kind", enum=["PURCHASE", "ATM_WITHDRAWAL"]),
            "currency": _str("Currency code the limits are expressed in"),
            "daily": _num("Maximum per day"),
            "monthly": _num("Maximum per month"),
        },
        required=["profile_id", "type", "currency", "daily", "monthly"],
        destructive=True,
    ),
    _cap(
        "wise.list_dispute_reasons",
        "Reasons available when disputing a card transaction",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.list_disputes",
        "List card transaction disputes",
        {
            "profile_id": _profile_id(),
            "status": _str("Filter by dispute status", enum=["ACTIVE", "CLOSED"]),
            "transaction_id": _int("Filter by card transaction ID"),
            "page_size": _int("Disputes per page", minimum=10, maximum=100, default=10),
            "page_number": _int("Page number, starting at 1", minimum=1, default=1),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.get_dispute",
        "Fetch a card dispute",
        {"profile_id": _profile_id(), "dispute_id": _dispute_id()},
        required=["profile_id", "dispute_id"],
    ),
    _cap(
        "wise.submit_dispute",
        "Dispute a card transaction",
        {
            "profile_id": _profile_id(),
            "scheme": _str(
                "Card network of the transaction", enum=["MASTERCARD", "VISA"]
            ),
            "reason": _str("Reason code from wise.list_dispute_reasons"),
            "transaction_id": _str(
                "Card transaction ID from wise.list_card_transactions"
            ),
            "support_email": _str("Your support team email Wise should contact"),
            "form": _obj("Reason-specific form fields"),
            "disclaimer": _obj("Acknowledgement fields"),
            "files": _obj("File field names mapped to uploaded dispute file IDs"),
        },
        required=["profile_id", "scheme", "reason", "transaction_id"],
        destructive=True,
    ),
    _cap(
        "wise.withdraw_dispute",
        "Withdraw an open card dispute",
        {"profile_id": _profile_id(), "dispute_id": _dispute_id()},
        required=["profile_id", "dispute_id"],
        destructive=True,
    ),
    _cap(
        "wise.submit_3ds_challenge_result",
        "Report the cardholder's answer to a 3DS challenge",
        {
            "profile_id": _profile_id(),
            "transaction_reference": _str("transactionReference from the 3DS webhook"),
            "challenge_status": _str(
                "Cardholder decision", enum=["APPROVED", "REJECTED"]
            ),
        },
        required=["profile_id", "transaction_reference", "challenge_status"],
        destructive=True,
    ),
    _cap(
        "wise.create_personal_profile",
        "Create a personal profile for the user",
        {
            **_personal_props(),
            "idempotency_key": _idempotency(),
        },
        required=[
            "first_name",
            "last_name",
            "date_of_birth",
            "address",
            "contact_details",
            "idempotency_key",
        ],
        destructive=True,
    ),
    _cap(
        "wise.update_personal_profile",
        "Update a personal profile (open an update window first if verified)",
        {"profile_id": _profile_id(), **_personal_props()},
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.create_business_profile",
        "Create a business profile for the user",
        {
            **_business_props(),
            "actor_email": _str("Email of the person creating the business profile"),
            "business_representative": _obj(
                "Representative details: firstName, lastName, dateOfBirth, address"
            ),
            "idempotency_key": _idempotency(),
        },
        required=["business_name", "company_type", "address", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "wise.update_business_profile",
        "Update a business profile (open an update window first if verified)",
        {"profile_id": _profile_id(), **_business_props()},
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_business_representative",
        "Fetch the person representing a business profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.update_business_representative",
        "Update or transfer the business representative",
        {
            "profile_id": _profile_id(),
            "update_context": _str(
                "UPDATE_DETAILS edits the person; TRANSFER_OF_AUTHORISATION replaces them",
                enum=["UPDATE_DETAILS", "TRANSFER_OF_AUTHORISATION"],
            ),
            "first_name": _str("First and middle names"),
            "last_name": _str("Last name"),
            "preferred_name": _str("Preferred name"),
            "address": _obj("Address: country, firstLine, postCode, city, state"),
            "contact_details": _obj("Contact details: email and phoneNumber"),
            "date_of_birth": _str("Date of birth, YYYY-MM-DD"),
            "actor_email": _str("Email of the person making the change"),
        },
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_directors",
        "Directors on a business profile with name, birth date and country",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.add_directors",
        "Append directors to a business profile; returns the full director list",
        {"profile_id": _profile_id(), "directors": _people_prop("Directors to add")},
        required=["profile_id", "directors"],
        destructive=True,
    ),
    _cap(
        "wise.replace_directors",
        "Replace the full list of directors on a business profile",
        {
            "profile_id": _profile_id(),
            "directors": _people_prop("Complete director list to store"),
        },
        required=["profile_id", "directors"],
        destructive=True,
    ),
    _cap(
        "wise.list_ubos",
        "List ultimate beneficial owners of a business profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.add_ubos",
        "Add ultimate beneficial owners to a business profile",
        {"profile_id": _profile_id(), "ubos": _people_prop("Owners to add")},
        required=["profile_id", "ubos"],
        destructive=True,
    ),
    _cap(
        "wise.replace_ubos",
        "Replace the full list of ultimate beneficial owners",
        {"profile_id": _profile_id(), "ubos": _people_prop("Complete owner list")},
        required=["profile_id", "ubos"],
        destructive=True,
    ),
    _cap(
        "wise.open_profile_update_window",
        "Open a window to edit a verified profile's details",
        {"profile_id": _profile_id()},
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.close_profile_update_window",
        "Close the profile update window and resubmit for checks",
        {"profile_id": _profile_id()},
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.create_verification_document",
        "Add an identity document to a profile",
        {"profile_id": _profile_id(), **_document_props()},
        required=["profile_id", "type"],
        destructive=True,
    ),
    _cap(
        "wise.update_verification_document",
        "Update an identity document on a profile",
        {
            "profile_id": _profile_id(),
            "client_id": _str("Your Wise API client ID"),
            **_document_props(),
            "sex": _str("Sex as stated on the document", enum=["MALE", "FEMALE"]),
            "place_of_birth": _str("Place of birth as stated on the document"),
        },
        required=["profile_id", "client_id", "type"],
        destructive=True,
    ),
    _cap(
        "wise.check_verification_status",
        "Check whether a profile is verified to send from given currencies",
        {
            "profile_id": _profile_id(),
            "source_currencies": _arr(
                "ISO 4217 codes to check, e.g. GBP and EUR", {"type": "string"}
            ),
        },
        required=["profile_id", "source_currencies"],
    ),
    _cap(
        "wise.list_required_evidences",
        "Additional verification evidence Wise needs from a profile",
        {"profile_id": _profile_id()},
        required=["profile_id"],
    ),
    _cap(
        "wise.submit_verification_evidences",
        "Answer additional verification questions for a profile",
        {
            "profile_id": _profile_id(),
            "account_purpose": _str("Main reason for the account, e.g. PAYING_BILLS"),
            "account_purpose_explanation": _str("Free-text detail on account purpose"),
            "intended_countries": _arr(
                "ISO 3166-1 alpha-3 countries money goes to", {"type": "string"}
            ),
            "yearly_anticipated_volume": _str("Expected yearly volume band"),
            "monthly_anticipated_volume": _str("Expected monthly volume band"),
            "main_source_of_income": _str("Main income source, e.g. SALARY"),
            "annual_income": _str("Annual income band"),
            "income_explanation": _str("Free-text detail on income"),
            "business_use_case": _arr(
                "Business use cases for the account", {"type": "string"}
            ),
            "main_source_of_funding": _str("Main funding source for a business"),
        },
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_kyc_reviews",
        "Active KYC reviews on a profile with status, due date and requirements",
        {
            "profile_id": _profile_id(),
            "page_number": _int("Page number, starting at 1", minimum=1, default=1),
            "page_size": _int("Reviews per page", minimum=1, maximum=100, default=10),
        },
        required=["profile_id"],
    ),
    _cap(
        "wise.get_kyc_review",
        "Fetch a KYC review with its requirements",
        {"profile_id": _profile_id(), "kyc_review_id": _kyc_review_id()},
        required=["profile_id", "kyc_review_id"],
    ),
    _cap(
        "wise.create_kyc_review",
        "Start a KYC review for a product action",
        {
            "profile_id": _profile_id(),
            "type": _str(
                "Action the review is for",
                enum=["QUOTE", "PROACTIVE_SEND_MONEY", "CARD"],
            ),
            "trigger_id": _str("ID of the quote or card order that needs KYC"),
        },
        required=["profile_id", "type"],
        destructive=True,
    ),
    _cap(
        "wise.update_kyc_review",
        "Get a hosted KYC link by setting the return URL",
        {
            "profile_id": _profile_id(),
            "kyc_review_id": _kyc_review_id(),
            "redirect_url": _str("HTTPS URL Wise sends the user back to"),
        },
        required=["profile_id", "kyc_review_id", "redirect_url"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_balance_topup",
        "Sandbox only: add test money to a balance",
        {
            "profile_id": _profile_id(),
            "balance_id": _balance_id(),
            "currency": _str("Balance currency code"),
            "amount": _num("Amount to add"),
            "channel": _str("Top-up channel", enum=["TRANSFER", "CARD"]),
        },
        required=["profile_id", "balance_id", "currency", "amount"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_transfer_state",
        "Sandbox only: move a transfer to the next status",
        {
            "transfer_id": _transfer_id(),
            "status": _str(
                "Target status, applied in order",
                enum=[
                    "processing",
                    "funds_converted",
                    "outgoing_payment_sent",
                    "bounced_back",
                    "funds_refunded",
                ],
            ),
        },
        required=["transfer_id", "status"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_transfer_payout_failure",
        "Sandbox only: make a sent transfer fail at payout",
        {
            "transfer_id": _transfer_id(),
            "failure_reason_code": _str("Failure reason; random when omitted"),
        },
        required=["transfer_id"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_incoming_bank_transfer",
        "Sandbox only: receive a test bank transfer into account details",
        {
            "profile_id": _profile_id(),
            "currency": _str("Currency of the incoming payment, e.g. USD"),
            "amount": _num("Amount received"),
            "reference": _str("Payment reference"),
            "sender_name": _str("Sender name"),
            "sender_bank_code": _str("Sender bank code"),
            "sender_account_number": _str("Sender account number"),
            "beneficiary_name": _str("Beneficiary name"),
            "sender_address": _obj("Sender address"),
            "beneficiary_address": _obj(
                "Beneficiary address: addressFirstLine, city, postalCode, country"
            ),
        },
        required=["profile_id", "currency", "amount"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_incoming_swift",
        "Sandbox only: receive a test SWIFT payment",
        {
            "profile_id": _profile_id(),
            "currency": _str("Currency of the payment, e.g. USD"),
            "amount": _num("Amount received"),
            "beneficiary_name": _str("Beneficiary name"),
            "beneficiary_account": _str("Beneficiary account number"),
            "sender_name": _str("Sender name"),
            "sender_bic": _str("Sender bank BIC"),
            "sender_account": _str("Sender account number"),
            "payment_reference": _str("Payment reference"),
        },
        required=["profile_id", "currency", "amount"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_profile_verification",
        "Sandbox only: mark one profile as verified",
        {"profile_id": _profile_id()},
        required=["profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_verify_all_profiles",
        "Sandbox only: mark all of the user's profiles as verified",
        {},
        destructive=True,
    ),
    _cap(
        "wise.simulate_card_production",
        "Sandbox only: set the kiosk production result for a card",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "status": _str("Production result", enum=["PRODUCED", "PRODUCTION_ERROR"]),
            "error_code": _str("Error code when status is PRODUCTION_ERROR"),
        },
        required=["profile_id", "card_token"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_card_authorisation",
        "Sandbox only: authorise a test card payment",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "amount": _num("Transaction amount"),
            "currency": _str("Transaction currency code"),
            "transaction_type": _str("Kind of transaction, e.g. PURCHASE or REFUND"),
            "pos": _str("Point of sale, e.g. CHIP_AND_PIN or E_COMMERCE_NO_3DS"),
            "mcc": _int("Merchant category code"),
        },
        required=["profile_id", "card_token", "amount", "currency"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_card_clearing",
        "Sandbox only: clear an authorised test card payment",
        _settlement_props(),
        required=["profile_id", "card_token", "amount", "currency", "ref"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_card_reversal",
        "Sandbox only: reverse an authorised test card payment",
        _settlement_props(),
        required=["profile_id", "card_token", "amount", "currency", "ref"],
        destructive=True,
    ),
    _cap(
        "wise.list_simulated_card_transactions",
        "Sandbox only: list simulated card transactions",
        {
            "profile_id": _profile_id(),
            "card_token": _card_token(),
            "limit": _int(
                "Maximum transactions to return", minimum=1, maximum=100, default=10
            ),
        },
        required=["profile_id", "card_token"],
    ),
    _cap(
        "wise.list_simulated_kyc_requirements",
        "Sandbox only: requirements that can be simulated on a KYC review",
        {"profile_id": _profile_id(), "kyc_review_id": _kyc_review_id()},
        required=["profile_id", "kyc_review_id"],
    ),
    _cap(
        "wise.simulate_kyc_requirement_add",
        "Sandbox only: add a requirement to a KYC review",
        {
            "profile_id": _profile_id(),
            "kyc_review_id": _kyc_review_id(),
            "requirement": _str(
                "Requirement key from wise.list_simulated_kyc_requirements"
            ),
            "requested_action": _str("Simulated outcome", enum=["APPROVE", "REJECT"]),
        },
        required=["profile_id", "kyc_review_id"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_kyc_requirement_submit",
        "Sandbox only: submit a KYC requirement as if the user completed it",
        {
            "profile_id": _profile_id(),
            "kyc_review_id": _kyc_review_id(),
            "requirement": _str(
                "Requirement key from wise.list_simulated_kyc_requirements"
            ),
        },
        required=["profile_id", "kyc_review_id", "requirement"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_kyc_review_verify",
        "Sandbox only: approve or reject a KYC review",
        {
            "profile_id": _profile_id(),
            "kyc_review_id": _kyc_review_id(),
            "requested_action": _str("Simulated outcome", enum=["APPROVE", "REJECT"]),
            "requirements": _arr(
                "Requirement keys to apply the outcome to", {"type": "string"}
            ),
        },
        required=["profile_id", "kyc_review_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_account_details",
        "Fetch one set of GB, US or BE account details by ID",
        {
            "account_details_id": _ref(
                "wise.list_account_details",
                "Account details ID from wise.list_account_details",
            ),
        },
        required=["account_details_id"],
    ),
    _cap(
        "wise.get_cardholder_spend_limits",
        "Purchase limits shared by all of one cardholder's business cards",
        {
            "profile_id": _profile_id(),
            "card_holder_profile_id": _card_holder_profile_id(),
        },
        required=["profile_id", "card_holder_profile_id"],
    ),
    _cap(
        "wise.update_cardholder_spend_limits",
        "Set daily or monthly purchase limits for a cardholder",
        {
            "profile_id": _profile_id(),
            "card_holder_profile_id": _card_holder_profile_id(),
            "currency": _str("Currency code the limits are expressed in"),
            "daily": _num(
                "Maximum purchases per day; needed with monthly on first set"
            ),
            "monthly": _num(
                "Maximum purchases per month; needed with daily on first set"
            ),
        },
        required=["profile_id", "card_holder_profile_id", "currency"],
        destructive=True,
    ),
    _cap(
        "wise.delete_cardholder_spend_limits",
        "Remove both daily and monthly limits from a cardholder",
        {
            "profile_id": _profile_id(),
            "card_holder_profile_id": _card_holder_profile_id(),
        },
        required=["profile_id", "card_holder_profile_id"],
        destructive=True,
    ),
    _cap(
        "wise.create_payment_instrument",
        "Save a bank account for direct debit funding; starts PENDING",
        {
            "profile_id": _profile_id(),
            "type": _str("Direct debit scheme", enum=["BACS", "SEPA", "ACH", "EFT"]),
            "account_number": _str("Payer's bank account number; the IBAN for SEPA"),
            "account_holder_name": _str(
                "Account holder name; profile name when omitted"
            ),
            "branch_code": _str("UK sort code as XX-XX-XX; BACS only"),
            "bank_code": _str("Routing number; required for ACH and EFT"),
            "account_type": _str(
                "Account type; required for ACH and EFT", enum=["CHECKING", "SAVINGS"]
            ),
            "reference": _str("Mandate reference shown to the payer; BACS and SEPA"),
            "account_owner_details": _obj(
                "Owner email and address; email required for BACS and SEPA"
            ),
        },
        required=["profile_id", "type", "account_number"],
        destructive=True,
    ),
    _cap(
        "wise.get_payment_instrument",
        "Fetch a direct debit payment instrument and its status",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
        },
        required=["profile_id", "payment_instrument_id"],
    ),
    _cap(
        "wise.confirm_payment_instrument",
        "Activate a payment instrument after the payer authorised it",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
        },
        required=["profile_id", "payment_instrument_id"],
        destructive=True,
    ),
    _cap(
        "wise.list_payment_instrument_payins",
        "Direct debit payins taken from a payment instrument",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
        },
        required=["profile_id", "payment_instrument_id"],
    ),
    _cap(
        "wise.create_payment_instrument_payin",
        "Pull money by direct debit to fund a transfer",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
            "payin_session_id": _str(
                "payin_session_id from the wise.create_transfer result"
            ),
            "reference": _str("Extra statement reference; BACS and SEPA only"),
        },
        required=["profile_id", "payment_instrument_id", "payin_session_id"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_payment_instrument_status",
        "Sandbox only: mark a payment instrument as disconnected",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
            "scenario": _str("Simulated status", enum=["DISCONNECTED"]),
        },
        required=["profile_id", "payment_instrument_id", "scenario"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_payin_status",
        "Sandbox only: move a direct debit payin to FAILED or SETTLED",
        {
            "profile_id": _profile_id(),
            "payment_instrument_id": _payment_instrument_id(),
            "payin_id": _ref(
                "wise.list_payment_instrument_payins",
                "Payin ID from wise.list_payment_instrument_payins",
            ),
            "scenario": _str("Simulated outcome", enum=["FAILED", "SETTLED"]),
        },
        required=["profile_id", "payment_instrument_id", "payin_id", "scenario"],
        destructive=True,
    ),
    _cap(
        "wise.create_recipient_link_request",
        "Get a short-lived Wise-hosted link where the user adds a recipient",
        {
            "profile_id": _profile_id(),
            "redirect_url": _redirect_url(),
            "target_currency": _str(
                "Currency to start the recipient form in, e.g. USD"
            ),
        },
        required=["profile_id", "redirect_url"],
        destructive=True,
    ),
    _cap(
        "wise.create_payment_instrument_link_request",
        "Get a short-lived Wise-hosted link where the user sets up a direct debit",
        {
            "profile_id": _profile_id(),
            "redirect_url": _redirect_url(),
            "method": _str("Direct debit scheme", enum=["BACS", "SEPA", "ACH", "EFT"]),
        },
        required=["profile_id", "redirect_url", "method"],
        destructive=True,
    ),
    _cap(
        "wise.create_kyc_review_link_request",
        "Get a short-lived Wise-hosted link where the user completes a KYC review",
        {
            "profile_id": _profile_id(),
            "redirect_url": _redirect_url(),
            "kyc_review_id": _kyc_review_id(),
        },
        required=["profile_id", "redirect_url", "kyc_review_id"],
        destructive=True,
    ),
    _cap(
        "wise.get_embedded_link_request",
        "Fetch the configuration behind an embedded flow link",
        {
            "link_request_id": _str(
                "embeddedLinkRequestId query value from the link request URL"
            ),
        },
        required=["link_request_id"],
    ),
    _cap(
        "wise.simulate_transfer_delivery_update",
        "Sandbox only: send a test transfers#delivery-update webhook",
        {
            "transfer_id": _transfer_id(),
            "delivery_update": _str(
                "Delivery signal to simulate",
                enum=[
                    "partner_accepted",
                    "recipient_provider_accepted",
                    "scheme_settled",
                    "account_credited",
                    "funds_available",
                ],
            ),
            "delivery_update_path": _arr(
                "Signals the route supports, in order; defaults up to delivery_update",
                {"type": "string"},
            ),
            "scheme": _str(
                "Payment scheme to report", enum=["sepa_instant_credit_transfer"]
            ),
            "estimated_delivery_at": _str("Estimated delivery time, ISO 8601"),
        },
        required=["transfer_id", "delivery_update"],
        destructive=True,
    ),
    _cap(
        "wise.simulate_sanction_case",
        "Sandbox only: open or close a sanction case on a transfer",
        {
            "transfer_id": _transfer_id(),
            "profile_id": _profile_id(),
            "status": _str("Open a new case or close one", enum=["OPEN", "CLOSE"]),
            "sub_type": _str(
                "Kind of sanction hit; required to open",
                enum=[
                    "REFERENCE_SANCTION_HIT",
                    "RECIPIENT_SANCTION_HIT",
                    "REFERENCE_LOCATION_HIT",
                    "RECIPIENT_LOCATION_HIT",
                    "DEPOSIT_SANCTION_HIT",
                ],
            ),
            "case_id": _int("Case ID from an earlier open; required to close"),
            "closing_reason": _str(
                "Why the case closed; required to close",
                enum=["EXPIRED", "INVALIDATED", "ABORTED", "COMPLETED"],
            ),
        },
        required=["transfer_id", "profile_id", "status"],
        destructive=True,
    ),
]
