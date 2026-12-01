"""Wave provider adapter — GraphQL-only API.

Capability map (all against one endpoint):
    Identity / reference: user, currencies, currency, countries, country,
        province, accountTypes, accountSubtypes
    Businesses: businesses, business, business.invoiceEstimateSettings
    Customers: business.customers / customer, customerCreate / Patch / Delete
    Accounts: business.accounts / account, accountCreate / Patch / Archive
    Products: business.products / product, productCreate / Patch / Archive
    Sales taxes: business.salesTaxes / salesTax, salesTaxCreate / Patch / Archive
    Vendors: business.vendors / vendor
    Invoices: business.invoices / invoice, invoiceCreate / Patch / Clone /
        Delete / Approve / Send / MarkSent
    Invoice payments: business.invoicePayment, invoicePaymentCreateManual /
        Patch / Delete / ReceiptSend
    Transactions: moneyTransactionCreate, moneyTransactionsCreate
    Estimates: business.estimates / estimate / estimatePayment and the
        estimate* mutations
    wave.run_query -> raw GraphQL query/mutation passthrough

Notes:
    - Single endpoint POST ``https://gql.waveapps.com/graphql/public``.
    - Auth: Bearer (OAuth or full-access personal token).
    - Paginated reads use ``page`` / ``pageSize`` with ``pageInfo`` / ``edges``.
    - Params only ever travel as GraphQL variables; query text is fixed.
"""

import re
import uuid
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    OAuth2Token,
    UPSTREAM_ERROR,
    probe_verify,
)

GRAPHQL_ENDPOINT = "https://gql.waveapps.com/graphql/public"
EXTERNAL_ID_MAX = 255
_GQL_ERROR_CODES = {
    "UNAUTHENTICATED": INVALID_TOKEN,
    "FORBIDDEN": INVALID_TOKEN,
    "NOT_FOUND": NOT_FOUND,
}

_PAGE_INFO = "pageInfo { currentPage totalPages totalCount }"
_MONEY = "{ value currency { code } }"
_ADDRESS = (
    "address { addressLine1 addressLine2 city province { code name } "
    "postalCode country { code name } }"
)
_SHIPPING = f"shippingDetails {{ name phone instructions {_ADDRESS} }}"

_CUSTOMER_FIELDS = f"""
    id name firstName lastName displayId email mobile phone fax tollFree
    website internalNotes currency {{ code }} isArchived createdAt modifiedAt
    {_ADDRESS} {_SHIPPING}
    outstandingAmount {_MONEY} overdueAmount {_MONEY}
"""
_VENDOR_FIELDS = f"""
    id name firstName lastName displayId email mobile phone fax tollFree
    website internalNotes currency {{ code }} isArchived createdAt modifiedAt
    {_ADDRESS} {_SHIPPING}
"""
_ACCOUNT_FIELDS = """
    id name description displayId currency { code }
    type { name value normalBalanceType }
    subtype { name value archivable systemCreated }
    normalBalanceType isArchived sequence balance balanceInBusinessCurrency
"""
_SALES_TAX_FIELDS = """
    id name abbreviation description taxNumber showTaxNumberOnInvoices
    rate rates { effective rate } isCompound isRecoverable isArchived
    createdAt modifiedAt
"""
_PRODUCT_FIELDS = """
    id name description unitPrice isSold isBought isArchived createdAt modifiedAt
    incomeAccount { id name } expenseAccount { id name }
    defaultSalesTaxes { id name abbreviation }
"""
_INVOICE_PAYMENT_FIELDS = """
    id paymentDate amount memo paymentMethod exchangeRate createdAt modifiedAt
    account { id name } invoice { id invoiceNumber }
"""
_INVOICE_DETAIL_FIELDS = f"""
    id status title subhead invoiceNumber poNumber invoiceDate dueDate
    customer {{ id name }} currency {{ code }} exchangeRate
    total {_MONEY} amountDue {_MONEY} amountPaid {_MONEY} subtotal {_MONEY}
    taxTotal {_MONEY} discountTotal {_MONEY}
    memo footer pdfUrl viewUrl lastSentAt lastSentVia lastViewedAt
    createdAt modifiedAt
    items {{
        id description quantity unitPrice
        product {{ id name }} account {{ id name }}
        subtotal {_MONEY} total {_MONEY}
        taxes {{ salesTax {{ id name }} amount {_MONEY} }}
    }}
    payments {{ {_INVOICE_PAYMENT_FIELDS} }}
"""
_ESTIMATE_LIST_FIELDS = f"""
    id status title estimateNumber estimateDate dueDate
    customer {{ id name }} currency {{ code }}
    total {_MONEY} amountDue {_MONEY} createdAt modifiedAt
"""
_ESTIMATE_PAYMENT_FIELDS = """
    id paymentDate amount memo paymentAccountId paymentMethod currency { code }
    createdAt modifiedAt
"""
_ESTIMATE_DETAIL_FIELDS = f"""
    id status title subhead estimateNumber poNumber estimateDate dueDate
    customer {{ id name }} currency {{ code }} exchangeRate
    total {_MONEY} amountDue {_MONEY} amountPaid {_MONEY} subtotal {_MONEY}
    taxTotal {_MONEY} discountTotal {_MONEY}
    depositStatus depositUnit depositValue depositTotal {_MONEY}
    depositPaymentStatus memo footer dontCarryOverNotesToInvoice
    pdfUrl viewUrl lastSentAt lastSentVia lastViewedAt createdAt modifiedAt
    items {{
        id description quantity unitPrice
        product {{ id name }} account {{ id name }}
        subtotal {_MONEY} total {_MONEY}
    }}
    payments {{ {_ESTIMATE_PAYMENT_FIELDS} }}
"""
_ESTIMATE_RESULT_FIELDS = f"""
    id status title estimateNumber estimateDate dueDate
    customer {{ id name }} total {_MONEY} amountDue {_MONEY} pdfUrl viewUrl
"""

_INVOICE_DISPLAY_FIELDS = (
    "title",
    "subhead",
    "po_number",
    "currency",
    "exchange_rate",
    "memo",
    "footer",
    "disable_amex_payments",
    "disable_credit_card_payments",
    "disable_bank_payments",
    "item_title",
    "unit_title",
    "price_title",
    "amount_title",
    "hide_name",
    "hide_description",
    "hide_unit",
    "hide_price",
    "hide_amount",
    "require_terms_of_service_agreement",
)
_INVOICE_PATCH_FIELDS = (
    "customer_id",
    "status",
    "invoice_date",
    "due_date",
    "invoice_number",
    *_INVOICE_DISPLAY_FIELDS,
)
_ESTIMATE_FIELDS = (
    "status",
    "estimate_number",
    "estimate_date",
    "due_date",
    "attachment_ids",
    "deposit_status",
    "deposit_value",
    "deposit_unit",
    "dont_carry_over_notes_to_invoice",
    *_INVOICE_DISPLAY_FIELDS,
)
_CONTACT_FIELDS = (
    "first_name",
    "last_name",
    "display_id",
    "email",
    "mobile",
    "phone",
    "fax",
    "toll_free",
    "website",
    "internal_notes",
    "currency",
    "address",
    "shipping_details",
)
_SEND_FIELDS = ("subject", "message", "from_address", "cc_myself")


class WaveAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "wave.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "wave.list_businesses": self._list_businesses,
            "wave.get_business": self._get_business,
            "wave.list_customers": self._list_customers,
            "wave.create_customer": self._create_customer,
            "wave.list_invoices": self._list_invoices,
            "wave.create_invoice": self._create_invoice,
            "wave.run_query": self._run_query,
            "wave.get_me": self._get_me,
            "wave.list_currencies": self._list_currencies,
            "wave.get_currency": self._get_currency,
            "wave.list_countries": self._list_countries,
            "wave.get_country": self._get_country,
            "wave.get_province": self._get_province,
            "wave.list_account_types": self._list_account_types,
            "wave.list_account_subtypes": self._list_account_subtypes,
            "wave.get_invoice_estimate_settings": self._get_invoice_estimate_settings,
            "wave.get_customer": self._get_customer,
            "wave.update_customer": self._update_customer,
            "wave.delete_customer": self._delete_customer,
            "wave.list_accounts": self._list_accounts,
            "wave.get_account": self._get_account,
            "wave.create_account": self._create_account,
            "wave.update_account": self._update_account,
            "wave.archive_account": self._archive_account,
            "wave.list_products": self._list_products,
            "wave.get_product": self._get_product,
            "wave.create_product": self._create_product,
            "wave.update_product": self._update_product,
            "wave.archive_product": self._archive_product,
            "wave.list_sales_taxes": self._list_sales_taxes,
            "wave.get_sales_tax": self._get_sales_tax,
            "wave.create_sales_tax": self._create_sales_tax,
            "wave.update_sales_tax": self._update_sales_tax,
            "wave.archive_sales_tax": self._archive_sales_tax,
            "wave.list_vendors": self._list_vendors,
            "wave.get_vendor": self._get_vendor,
            "wave.get_invoice": self._get_invoice,
            "wave.update_invoice": self._update_invoice,
            "wave.clone_invoice": self._clone_invoice,
            "wave.delete_invoice": self._delete_invoice,
            "wave.approve_invoice": self._approve_invoice,
            "wave.send_invoice": self._send_invoice,
            "wave.mark_invoice_sent": self._mark_invoice_sent,
            "wave.get_invoice_payment": self._get_invoice_payment,
            "wave.record_invoice_payment": self._record_invoice_payment,
            "wave.update_invoice_payment": self._update_invoice_payment,
            "wave.delete_invoice_payment": self._delete_invoice_payment,
            "wave.send_invoice_payment_receipt": self._send_invoice_payment_receipt,
            "wave.create_money_transaction": self._create_money_transaction,
            "wave.create_money_transactions": self._create_money_transactions,
            "wave.list_estimates": self._list_estimates,
            "wave.get_estimate": self._get_estimate,
            "wave.get_estimate_payment": self._get_estimate_payment,
            "wave.create_estimate": self._create_estimate,
            "wave.update_estimate": self._update_estimate,
            "wave.delete_estimate": self._delete_estimate,
            "wave.clone_estimate": self._clone_estimate,
            "wave.approve_estimate": self._approve_estimate,
            "wave.convert_estimate_to_invoice": self._convert_estimate_to_invoice,
            "wave.mark_estimate_sent": self._mark_estimate_sent,
            "wave.mark_estimate_accepted": self._mark_estimate_accepted,
            "wave.reset_estimate_acceptance": self._reset_estimate_acceptance,
            "wave.send_estimate": self._send_estimate,
            "wave.generate_estimate_pdf": self._generate_estimate_pdf,
            "wave.send_estimate_acceptance_email": self._send_estimate_acceptance_email,
            "wave.delete_estimate_payment": self._delete_estimate_payment,
            "wave.record_estimate_deposit_payment": self._record_estimate_deposit_payment,
            "wave.update_estimate_deposit_payment": self._update_estimate_deposit_payment,
            "wave.send_estimate_deposit_receipt": self._send_estimate_deposit_receipt,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- GraphQL helpers ------------------------------------------------------

    def _gql(
        self,
        credentials: dict,
        query: str,
        variables: Optional[dict] = None,
        retry: bool = True,
    ) -> dict:
        """``retry=False`` for writes Wave cannot dedupe: a resend could apply twice."""
        token = OAuth2Token(access_token=credentials.get("access_token", ""))
        if not token.access_token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        http = self._http_factory()
        if not retry:
            http.max_retries = 0
        body: dict = {"query": query}
        if variables:
            body["variables"] = variables
        try:
            resp = http.post(
                GRAPHQL_ENDPOINT,
                json=body,
                headers={**token.auth_header(), "Content-Type": "application/json"},
            )
        except ExecutionError as e:
            if retry or e.code != UPSTREAM_ERROR:
                raise
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"{e.message}; the write may have been applied, check before retrying",
            ) from e
        try:
            payload = resp.json()
        except Exception as e:
            raise ExecutionError(UPSTREAM_ERROR, f"non-JSON response: {e}") from e
        errors = payload.get("errors")
        if errors:
            code = (errors[0].get("extensions") or {}).get("code")
            raise ExecutionError(
                _GQL_ERROR_CODES.get(code, UPSTREAM_ERROR),
                f"GraphQL error: {errors[0].get('message', '')}",
            )
        return payload.get("data") or {}

    def _mutate(
        self,
        credentials: dict,
        mutation: str,
        input_type: str,
        input_obj: dict,
        selection: str = "",
        retry: bool = False,
    ) -> dict:
        query = f"""
        mutation Op($input: {input_type}!) {{
          {mutation}(input: $input) {{
            didSucceed
            inputErrors {{ path message code }}
            {selection}
          }}
        }}
        """
        data = self._gql(credentials, query, {"input": input_obj}, retry=retry)
        result = data.get(mutation) or {}
        if not result.get("didSucceed"):
            errs = result.get("inputErrors") or []
            raise ExecutionError(BAD_REQUEST, f"{mutation} failed: {errs}")
        return result

    def _business_list(
        self,
        params: dict,
        credentials: dict,
        field: str,
        node_fields: str,
        filters: tuple = (),
        shape=None,
    ) -> dict:
        """Page through ``business.<field>``; ``filters`` is (param, arg, type)."""
        shape = shape or _shape
        business_id = _required(params, "business_id")
        variables: dict = {
            "id": business_id,
            "page": int(params.get("page", 1)),
            "pageSize": _clamp(params.get("page_size", 20), 1, 50),
        }
        decls = ["$id: ID!", "$page: Int!", "$pageSize: Int!"]
        args = ["page: $page", "pageSize: $pageSize"]
        for param, arg, gql_type in filters:
            if params.get(param) is not None:
                value = params[param]
                variables[arg] = _decimal(value) if gql_type == "Decimal" else value
                decls.append(f"${arg}: {gql_type}")
                args.append(f"{arg}: ${arg}")
        query = f"""
        query List({", ".join(decls)}) {{
          business(id: $id) {{
            {field}({", ".join(args)}) {{
              {_PAGE_INFO}
              edges {{ node {{ {node_fields} }} }}
            }}
          }}
        }}
        """
        data = self._gql(credentials, query, variables)
        conn = (data.get("business") or {}).get(field) or {}
        return {
            "items": [shape(e["node"]) for e in conn.get("edges") or []],
            "page_info": conn.get("pageInfo"),
        }

    def _business_get(
        self,
        params: dict,
        credentials: dict,
        field: str,
        id_param: str,
        node_fields: str,
        extra_args: str = "",
    ) -> dict:
        business_id = _required(params, "business_id")
        item_id = _required(params, id_param)
        query = f"""
        query Get($businessId: ID!, $id: ID!) {{
          business(id: $businessId) {{
            {field}(id: $id{extra_args}) {{ {node_fields} }}
          }}
        }}
        """
        data = self._gql(credentials, query, {"businessId": business_id, "id": item_id})
        node = (data.get("business") or {}).get(field)
        if not node:
            raise ExecutionError(NOT_FOUND, f"{field} {item_id} not found")
        return _shape(node)

    # -- Identity and reference data -----------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        query = (
            "query { user { id defaultEmail firstName lastName createdAt modifiedAt } }"
        )
        data = self._gql(credentials, query)
        return {"user": _shape(data.get("user") or {})}

    def _list_currencies(self, params: dict, credentials: dict) -> dict:
        query = "query { currencies { code symbol name plural exponent } }"
        data = self._gql(credentials, query)
        return {"currencies": [_shape(c) for c in data.get("currencies") or []]}

    def _get_currency(self, params: dict, credentials: dict) -> dict:
        code = _required(params, "code")
        query = """
        query Currency($code: CurrencyCode!) {
          currency(code: $code) { code symbol name plural exponent }
        }
        """
        data = self._gql(credentials, query, {"code": code})
        return {"currency": _found(data.get("currency"), "currency", code)}

    def _list_countries(self, params: dict, credentials: dict) -> dict:
        query = "query { countries { code name nameWithArticle currency { code } } }"
        data = self._gql(credentials, query)
        return {"countries": [_shape(c) for c in data.get("countries") or []]}

    def _get_country(self, params: dict, credentials: dict) -> dict:
        code = _required(params, "code")
        query = """
        query Country($code: CountryCode!) {
          country(code: $code) {
            code name nameWithArticle currency { code }
            provinces { code name }
          }
        }
        """
        data = self._gql(credentials, query, {"code": code})
        return {"country": _found(data.get("country"), "country", code)}

    def _get_province(self, params: dict, credentials: dict) -> dict:
        code = _required(params, "code")
        query = """
        query Province($code: String!) { province(code: $code) { code name } }
        """
        data = self._gql(credentials, query, {"code": code})
        return {"province": _found(data.get("province"), "province", code)}

    def _list_account_types(self, params: dict, credentials: dict) -> dict:
        query = "query { accountTypes { name value normalBalanceType } }"
        data = self._gql(credentials, query)
        return {"account_types": [_shape(t) for t in data.get("accountTypes") or []]}

    def _list_account_subtypes(self, params: dict, credentials: dict) -> dict:
        query = """
        query {
          accountSubtypes {
            name value description archivable systemCreated type { value }
          }
        }
        """
        data = self._gql(credentials, query)
        return {
            "account_subtypes": [_shape(t) for t in data.get("accountSubtypes") or []]
        }

    # -- Businesses -----------------------------------------------------------

    _BUSINESS_FIELDS = f"""
        id name isClassicAccounting isPersonal isClassicInvoicing isArchived
        organizationalType currency {{ code symbol }} timezone phone website
        type {{ name value }} subtype {{ name value }} {_ADDRESS}
        createdAt modifiedAt
    """

    def _list_businesses(self, params: dict, credentials: dict) -> dict:
        page = int(params.get("page", 1))
        page_size = _clamp(params.get("page_size", 20), 1, 50)
        variables: dict = {"page": page, "pageSize": page_size}
        decl, arg = "", ""
        if params.get("is_archived") is not None:
            variables["isArchived"] = bool(params["is_archived"])
            decl, arg = ", $isArchived: Boolean", ", isArchived: $isArchived"
        query = f"""
        query Businesses($page: Int!, $pageSize: Int!{decl}) {{
          businesses(page: $page, pageSize: $pageSize{arg}) {{
            pageInfo {{ currentPage totalPages totalCount }}
            edges {{ node {{ {self._BUSINESS_FIELDS} }} }}
          }}
        }}
        """
        data = self._gql(credentials, query, variables)
        b = data.get("businesses") or {}
        return {
            "businesses": [_strip_business(e["node"]) for e in b.get("edges") or []],
            "page_info": b.get("pageInfo"),
        }

    def _get_business(self, params: dict, credentials: dict) -> dict:
        business_id = _required(params, "business_id")
        query = f"""
        query Business($id: ID!) {{
          business(id: $id) {{ {self._BUSINESS_FIELDS} }}
        }}
        """
        data = self._gql(credentials, query, {"id": business_id})
        return {"business": _strip_business(data.get("business") or {})}

    def _get_invoice_estimate_settings(self, params: dict, credentials: dict) -> dict:
        business_id = _required(params, "business_id")
        query = """
        query Settings($id: ID!) {
          business(id: $id) {
            emailSendEnabled
            invoiceEstimateSettings { generalSettings { accentColor logoUrl } }
          }
        }
        """
        data = self._gql(credentials, query, {"id": business_id})
        biz = data.get("business") or {}
        general = (biz.get("invoiceEstimateSettings") or {}).get("generalSettings")
        return {
            "email_send_enabled": biz.get("emailSendEnabled"),
            "general_settings": _shape(general or {}),
        }

    # -- Customers ------------------------------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "customers",
            """
            id name email phone mobile firstName lastName
            address { addressLine1 city province { code name } postalCode country { code name } }
            """,
            (
                ("email", "email", "String"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
                ("sort", "sort", "[CustomerSort!]!"),
            ),
            _strip_customer,
        )
        return {"customers": page["items"], "page_info": page["page_info"]}

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "customer", "customer_id", _CUSTOMER_FIELDS
        )
        return {"customer": node}

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        business_id = _required(params, "business_id")
        name = _required(params, "name")
        input_obj: dict = {"businessId": business_id, "name": name}
        input_obj.update(_input_from(params, _CONTACT_FIELDS))
        query = """
        mutation CustomerCreate($input: CustomerCreateInput!) {
          customerCreate(input: $input) {
            didSucceed
            inputErrors { path message code }
            customer { id name email phone mobile firstName lastName }
          }
        }
        """
        data = self._gql(credentials, query, {"input": input_obj}, retry=False)
        result = data.get("customerCreate") or {}
        if not result.get("didSucceed"):
            errs = result.get("inputErrors") or []
            raise ExecutionError(
                BAD_REQUEST,
                f"customerCreate failed: {errs}",
            )
        return {"customer": _strip_customer(result.get("customer") or {})}

    def _update_customer(self, params: dict, credentials: dict) -> dict:
        input_obj = {"id": _required(params, "customer_id")}
        input_obj.update(_input_from(params, ("name", *_CONTACT_FIELDS)))
        _require_changes(input_obj, "update_customer")
        result = self._mutate(
            credentials,
            "customerPatch",
            "CustomerPatchInput",
            input_obj,
            f"customer {{ {_CUSTOMER_FIELDS} }}",
        )
        return {"customer": _shape(result.get("customer") or {})}

    def _delete_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _required(params, "customer_id")
        self._mutate(
            credentials, "customerDelete", "CustomerDeleteInput", {"id": customer_id}
        )
        return {"deleted": True, "customer_id": customer_id}

    # -- Accounts -------------------------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "accounts",
            _ACCOUNT_FIELDS,
            (
                ("types", "types", "[AccountTypeValue!]"),
                ("subtypes", "subtypes", "[AccountSubtypeValue!]"),
                ("excluded_subtypes", "excludedSubtypes", "[AccountSubtypeValue!]"),
                ("is_archived", "isArchived", "Boolean"),
            ),
        )
        return {"accounts": page["items"], "page_info": page["page_info"]}

    def _get_account(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "account", "account_id", _ACCOUNT_FIELDS
        )
        return {"account": node}

    def _create_account(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "businessId": _required(params, "business_id"),
            "name": _required(params, "name"),
            "subtype": _required(params, "subtype"),
        }
        input_obj.update(_input_from(params, ("currency", "description", "display_id")))
        result = self._mutate(
            credentials,
            "accountCreate",
            "AccountCreateInput",
            input_obj,
            f"account {{ {_ACCOUNT_FIELDS} }}",
        )
        return {"account": _shape(result.get("account") or {})}

    def _update_account(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "id": _required(params, "account_id"),
            "sequence": int(_required(params, "sequence")),
        }
        input_obj.update(_input_from(params, ("name", "description", "display_id")))
        result = self._mutate(
            credentials,
            "accountPatch",
            "AccountPatchInput",
            input_obj,
            f"account {{ {_ACCOUNT_FIELDS} }}",
        )
        return {"account": _shape(result.get("account") or {})}

    def _archive_account(self, params: dict, credentials: dict) -> dict:
        account_id = _required(params, "account_id")
        self._mutate(
            credentials, "accountArchive", "AccountArchiveInput", {"id": account_id}
        )
        return {"archived": True, "account_id": account_id}

    # -- Products -------------------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "products",
            _PRODUCT_FIELDS,
            (
                ("is_sold", "isSold", "Boolean"),
                ("is_bought", "isBought", "Boolean"),
                ("is_archived", "isArchived", "Boolean"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
                ("sort", "sort", "[ProductSort!]!"),
            ),
        )
        return {"products": page["items"], "page_info": page["page_info"]}

    def _get_product(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "product", "product_id", _PRODUCT_FIELDS
        )
        return {"product": node}

    _PRODUCT_INPUT_FIELDS = (
        "description",
        "default_sales_tax_ids",
        "income_account_id",
        "expense_account_id",
    )

    def _create_product(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "businessId": _required(params, "business_id"),
            "name": _required(params, "name"),
            "unitPrice": _decimal(_required(params, "unit_price")),
        }
        input_obj.update(_input_from(params, self._PRODUCT_INPUT_FIELDS))
        result = self._mutate(
            credentials,
            "productCreate",
            "ProductCreateInput",
            input_obj,
            f"product {{ {_PRODUCT_FIELDS} }}",
        )
        return {"product": _shape(result.get("product") or {})}

    def _update_product(self, params: dict, credentials: dict) -> dict:
        input_obj = {"id": _required(params, "product_id")}
        input_obj.update(_input_from(params, ("name", *self._PRODUCT_INPUT_FIELDS)))
        if params.get("unit_price") is not None:
            input_obj["unitPrice"] = _decimal(params["unit_price"])
        _require_changes(input_obj, "update_product")
        result = self._mutate(
            credentials,
            "productPatch",
            "ProductPatchInput",
            input_obj,
            f"product {{ {_PRODUCT_FIELDS} }}",
        )
        return {"product": _shape(result.get("product") or {})}

    def _archive_product(self, params: dict, credentials: dict) -> dict:
        result = self._mutate(
            credentials,
            "productArchive",
            "ProductArchiveInput",
            {"id": _required(params, "product_id")},
            f"product {{ {_PRODUCT_FIELDS} }}",
        )
        return {"product": _shape(result.get("product") or {})}

    # -- Sales taxes ----------------------------------------------------------

    def _list_sales_taxes(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "salesTaxes",
            _SALES_TAX_FIELDS,
            (
                ("is_archived", "isArchived", "Boolean"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
            ),
        )
        return {"sales_taxes": page["items"], "page_info": page["page_info"]}

    def _get_sales_tax(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "salesTax", "sales_tax_id", _SALES_TAX_FIELDS
        )
        return {"sales_tax": node}

    def _create_sales_tax(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "businessId": _required(params, "business_id"),
            "name": _required(params, "name"),
            "abbreviation": _required(params, "abbreviation"),
            "rate": _decimal(_required(params, "rate")),
        }
        input_obj.update(
            _input_from(
                params,
                (
                    "description",
                    "tax_number",
                    "show_tax_number_on_invoices",
                    "is_compound",
                    "is_recoverable",
                ),
            )
        )
        result = self._mutate(
            credentials,
            "salesTaxCreate",
            "SalesTaxCreateInput",
            input_obj,
            f"salesTax {{ {_SALES_TAX_FIELDS} }}",
        )
        return {"sales_tax": _shape(result.get("salesTax") or {})}

    def _update_sales_tax(self, params: dict, credentials: dict) -> dict:
        input_obj = {"id": _required(params, "sales_tax_id")}
        input_obj.update(
            _input_from(
                params,
                (
                    "name",
                    "abbreviation",
                    "description",
                    "tax_number",
                    "show_tax_number_on_invoices",
                    "rates",
                ),
            )
        )
        _require_changes(input_obj, "update_sales_tax")
        result = self._mutate(
            credentials,
            "salesTaxPatch",
            "SalesTaxPatchInput",
            input_obj,
            f"salesTax {{ {_SALES_TAX_FIELDS} }}",
        )
        return {"sales_tax": _shape(result.get("salesTax") or {})}

    def _archive_sales_tax(self, params: dict, credentials: dict) -> dict:
        result = self._mutate(
            credentials,
            "salesTaxArchive",
            "SalesTaxArchiveInput",
            {"id": _required(params, "sales_tax_id")},
            f"salesTax {{ {_SALES_TAX_FIELDS} }}",
        )
        return {"sales_tax": _shape(result.get("salesTax") or {})}

    # -- Vendors --------------------------------------------------------------

    def _list_vendors(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "vendors",
            _VENDOR_FIELDS,
            (
                ("email", "email", "String"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
            ),
        )
        return {"vendors": page["items"], "page_info": page["page_info"]}

    def _get_vendor(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "vendor", "vendor_id", _VENDOR_FIELDS
        )
        return {"vendor": node}

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "invoices",
            f"""
            id status invoiceNumber invoiceDate dueDate
            customer {{ id name }} total {_MONEY} amountDue {_MONEY}
            """,
            (
                ("status", "status", "InvoiceStatus"),
                ("customer_id", "customerId", "ID"),
                ("currency", "currency", "CurrencyCode"),
                ("source_id", "sourceId", "ID"),
                ("invoice_number", "invoiceNumber", "String"),
                ("invoice_date_start", "invoiceDateStart", "Date"),
                ("invoice_date_end", "invoiceDateEnd", "Date"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
                ("amount_due", "amountDue", "Decimal"),
                ("sort", "sort", "[InvoiceSort!]!"),
            ),
            _strip_invoice,
        )
        return {"invoices": page["items"], "page_info": page["page_info"]}

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params, credentials, "invoice", "invoice_id", _INVOICE_DETAIL_FIELDS
        )
        return {"invoice": node}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        business_id = _required(params, "business_id")
        customer_id = _required(params, "customer_id")
        items = params.get("items") or []
        if not items:
            raise ExecutionError(BAD_REQUEST, "create_invoice requires items")
        input_obj: dict = {
            "businessId": business_id,
            "customerId": customer_id,
            "items": _line_items(items, default_taxes=[]),
        }
        for src, dst in (
            ("invoice_date", "invoiceDate"),
            ("due_date", "dueDate"),
            ("invoice_number", "invoiceNumber"),
        ):
            if src in params:
                input_obj[dst] = params[src]
        input_obj.update(_input_from(params, ("status", "discounts")))
        input_obj.update(_input_from(params, _INVOICE_DISPLAY_FIELDS))

        query = """
        mutation InvoiceCreate($input: InvoiceCreateInput!) {
          invoiceCreate(input: $input) {
            didSucceed
            inputErrors { path message code }
            invoice {
              id status invoiceNumber invoiceDate dueDate
              total { value currency { code } }
              amountDue { value currency { code } }
            }
          }
        }
        """
        data = self._gql(credentials, query, {"input": input_obj}, retry=False)
        result = data.get("invoiceCreate") or {}
        if not result.get("didSucceed"):
            errs = result.get("inputErrors") or []
            raise ExecutionError(BAD_REQUEST, f"invoiceCreate failed: {errs}")
        return {"invoice": _strip_invoice(result.get("invoice") or {})}

    def _update_invoice(self, params: dict, credentials: dict) -> dict:
        input_obj = {"id": _required(params, "invoice_id")}
        input_obj.update(_input_from(params, (*_INVOICE_PATCH_FIELDS, "discounts")))
        if params.get("items"):
            input_obj["items"] = _line_items(params["items"])
        _require_changes(input_obj, "update_invoice")
        result = self._mutate(
            credentials,
            "invoicePatch",
            "InvoicePatchInput",
            input_obj,
            f"invoice {{ {_INVOICE_DETAIL_FIELDS} }}",
        )
        return {"invoice": _shape(result.get("invoice") or {})}

    def _invoice_action(
        self, params: dict, credentials: dict, mutation: str, input_type: str
    ) -> dict:
        result = self._mutate(
            credentials,
            mutation,
            input_type,
            {"invoiceId": _required(params, "invoice_id")},
            f"invoice {{ {_INVOICE_DETAIL_FIELDS} }}",
        )
        return {"invoice": _shape(result.get("invoice") or {})}

    def _clone_invoice(self, params: dict, credentials: dict) -> dict:
        return self._invoice_action(
            params, credentials, "invoiceClone", "InvoiceCloneInput"
        )

    def _approve_invoice(self, params: dict, credentials: dict) -> dict:
        return self._invoice_action(
            params, credentials, "invoiceApprove", "InvoiceApproveInput"
        )

    def _delete_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _required(params, "invoice_id")
        self._mutate(
            credentials,
            "invoiceDelete",
            "InvoiceDeleteInput",
            {"invoiceId": invoice_id},
        )
        return {"deleted": True, "invoice_id": invoice_id}

    def _send_invoice(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "invoiceId": _required(params, "invoice_id"),
            "to": _recipients(params),
            "attachPDF": bool(params.get("attach_pdf", False)),
        }
        input_obj.update(_input_from(params, _SEND_FIELDS))
        result = self._mutate(
            credentials,
            "invoiceSend",
            "InvoiceSendInput",
            input_obj,
            "invoice { id status lastSentAt lastSentVia }",
        )
        return {"invoice": _shape(result.get("invoice") or {})}

    def _mark_invoice_sent(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "invoiceId": _required(params, "invoice_id"),
            "sendMethod": _required(params, "send_method"),
        }
        input_obj.update(_input_from(params, ("sent_at",)))
        result = self._mutate(
            credentials,
            "invoiceMarkSent",
            "InvoiceMarkSentInput",
            input_obj,
            "invoice { id status lastSentAt lastSentVia }",
        )
        return {"invoice": _shape(result.get("invoice") or {})}

    # -- Invoice payments -----------------------------------------------------

    def _get_invoice_payment(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params,
            credentials,
            "invoicePayment",
            "invoice_payment_id",
            _INVOICE_PAYMENT_FIELDS,
        )
        return {"invoice_payment": node}

    def _record_invoice_payment(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "invoiceId": _required(params, "invoice_id"),
            "paymentAccountId": _required(params, "payment_account_id"),
            "amount": _decimal(_required(params, "amount")),
            "paymentDate": _required(params, "payment_date"),
            "paymentMethod": _required(params, "payment_method"),
            "exchangeRate": _decimal(_required(params, "exchange_rate")),
        }
        input_obj.update(_input_from(params, ("memo",)))
        result = self._mutate(
            credentials,
            "invoicePaymentCreateManual",
            "InvoicePaymentCreateManualInput",
            input_obj,
            f"invoicePayment {{ {_INVOICE_PAYMENT_FIELDS} }}",
        )
        return {"invoice_payment": _shape(result.get("invoicePayment") or {})}

    def _update_invoice_payment(self, params: dict, credentials: dict) -> dict:
        input_obj = {"id": _required(params, "invoice_payment_id")}
        input_obj.update(
            _input_from(
                params,
                ("payment_account_id", "payment_date", "payment_method", "memo"),
            )
        )
        for name in ("amount", "exchange_rate"):
            if params.get(name) is not None:
                input_obj[_camel(name)] = _decimal(params[name])
        _require_changes(input_obj, "update_invoice_payment")
        result = self._mutate(
            credentials,
            "invoicePaymentPatch",
            "InvoicePaymentPatchInput",
            input_obj,
            f"invoicePayment {{ {_INVOICE_PAYMENT_FIELDS} }}",
        )
        return {"invoice_payment": _shape(result.get("invoicePayment") or {})}

    def _delete_invoice_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _required(params, "invoice_payment_id")
        self._mutate(
            credentials,
            "invoicePaymentDelete",
            "InvoicePaymentDeleteInput",
            {"id": payment_id},
        )
        return {"deleted": True, "invoice_payment_id": payment_id}

    def _send_invoice_payment_receipt(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "invoiceId": _required(params, "invoice_id"),
            "invoicePaymentId": _required(params, "invoice_payment_id"),
            "to": _recipients(params),
        }
        input_obj.update(_input_from(params, ("attach_pdf", *_SEND_FIELDS)))
        self._mutate(
            credentials,
            "invoicePaymentReceiptSend",
            "InvoicePaymentReceiptSendInput",
            input_obj,
        )
        return {"sent": True, "invoice_payment_id": input_obj["invoicePaymentId"]}

    # -- Money transactions ---------------------------------------------------

    def _create_money_transaction(self, params: dict, credentials: dict) -> dict:
        input_obj = {"businessId": _required(params, "business_id")}
        input_obj.update(_money_transaction(params))
        result = self._mutate(
            credentials,
            "moneyTransactionCreate",
            "MoneyTransactionCreateInput",
            input_obj,
            "transaction { id }",
            retry=True,
        )
        return {
            "transaction_id": (result.get("transaction") or {}).get("id"),
            "external_id": input_obj["externalId"],
        }

    def _create_money_transactions(self, params: dict, credentials: dict) -> dict:
        business_id = _required(params, "business_id")
        transactions = params.get("transactions") or []
        if not transactions:
            raise ExecutionError(
                BAD_REQUEST, "create_money_transactions requires transactions"
            )
        details = [_money_transaction(t) for t in transactions]
        result = self._mutate(
            credentials,
            "moneyTransactionsCreate",
            "MoneyTransactionsCreateInput",
            {"businessId": business_id, "transactions": details},
            "transactions { id }",
            retry=True,
        )
        created = result.get("transactions") or []
        return {
            "transactions": [
                {
                    "transaction_id": (
                        (created[i] or {}).get("id") if i < len(created) else None
                    ),
                    "external_id": detail["externalId"],
                }
                for i, detail in enumerate(details)
            ]
        }

    # -- Estimates ------------------------------------------------------------

    def _list_estimates(self, params: dict, credentials: dict) -> dict:
        page = self._business_list(
            params,
            credentials,
            "estimates",
            _ESTIMATE_LIST_FIELDS,
            (
                ("status", "status", "EstimateListStatusFilter"),
                ("customer_id", "customerId", "ID"),
                ("currency", "currency", "CurrencyCode"),
                ("estimate_number", "estimateNumber", "String"),
                ("estimate_date_start", "estimateDateStart", "Date"),
                ("estimate_date_end", "estimateDateEnd", "Date"),
                ("modified_at_after", "modifiedAtAfter", "DateTime"),
                ("modified_at_before", "modifiedAtBefore", "DateTime"),
                ("amount_due", "amountDue", "Decimal"),
                ("sort", "sort", "EstimateSort!"),
            ),
        )
        return {"estimates": page["items"], "page_info": page["page_info"]}

    def _get_estimate(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params,
            credentials,
            "estimate",
            "estimate_id",
            _ESTIMATE_DETAIL_FIELDS,
            ", embedDepositPayments: true",
        )
        return {"estimate": node}

    def _get_estimate_payment(self, params: dict, credentials: dict) -> dict:
        node = self._business_get(
            params,
            credentials,
            "estimatePayment",
            "estimate_payment_id",
            _ESTIMATE_PAYMENT_FIELDS,
        )
        return {"estimate_payment": node}

    def _create_estimate(self, params: dict, credentials: dict) -> dict:
        items = params.get("items") or []
        if not items:
            raise ExecutionError(BAD_REQUEST, "create_estimate requires items")
        input_obj = {
            "businessId": _required(params, "business_id"),
            "customerId": _required(params, "customer_id"),
            "items": _line_items(items, with_name=True),
        }
        input_obj.update(_input_from(params, (*_ESTIMATE_FIELDS, "discounts")))
        result = self._mutate(
            credentials,
            "estimateCreate",
            "EstimateCreateInput",
            input_obj,
            f"estimate {{ {_ESTIMATE_RESULT_FIELDS} }}",
        )
        return {"estimate": _shape(result.get("estimate") or {})}

    def _update_estimate(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "id": _required(params, "estimate_id"),
            "customerId": _required(params, "customer_id"),
            "status": _required(params, "status"),
            "title": _required(params, "title"),
            "estimateDate": _required(params, "estimate_date"),
            "dueDate": _required(params, "due_date"),
            "currency": _required(params, "currency"),
            "exchangeRate": _decimal(_required(params, "exchange_rate")),
        }
        input_obj.update(_input_from(params, (*_ESTIMATE_FIELDS, "discounts")))
        if params.get("items"):
            input_obj["items"] = _line_items(params["items"], with_name=True)
        result = self._mutate(
            credentials,
            "estimatePatch",
            "EstimatePatchInput",
            input_obj,
            f"estimate {{ {_ESTIMATE_RESULT_FIELDS} }}",
        )
        return {"estimate": _shape(result.get("estimate") or {})}

    def _estimate_action(
        self,
        params: dict,
        credentials: dict,
        mutation: str,
        input_type: str,
        returns_estimate: bool = True,
    ) -> dict:
        estimate_id = _required(params, "estimate_id")
        result = self._mutate(
            credentials,
            mutation,
            input_type,
            {"estimateId": estimate_id},
            f"estimate {{ {_ESTIMATE_RESULT_FIELDS} }}" if returns_estimate else "",
        )
        if not returns_estimate:
            return {"estimate_id": estimate_id}
        return {"estimate": _shape(result.get("estimate") or {})}

    def _delete_estimate(self, params: dict, credentials: dict) -> dict:
        out = self._estimate_action(
            params, credentials, "estimateDelete", "EstimateDeleteInput", False
        )
        return {"deleted": True, **out}

    def _clone_estimate(self, params: dict, credentials: dict) -> dict:
        return self._estimate_action(
            params, credentials, "estimateClone", "EstimateCloneInput"
        )

    def _approve_estimate(self, params: dict, credentials: dict) -> dict:
        return self._estimate_action(
            params, credentials, "estimateApprove", "EstimateApproveInput"
        )

    def _mark_estimate_accepted(self, params: dict, credentials: dict) -> dict:
        return self._estimate_action(
            params, credentials, "estimateMarkAccepted", "EstimateMarkAcceptedInput"
        )

    def _reset_estimate_acceptance(self, params: dict, credentials: dict) -> dict:
        return self._estimate_action(
            params,
            credentials,
            "estimateResetAcceptance",
            "EstimateResetAcceptanceInput",
        )

    def _send_estimate_acceptance_email(self, params: dict, credentials: dict) -> dict:
        return self._estimate_action(
            params,
            credentials,
            "estimateSendAcceptanceCustomerEmail",
            "EstimateSendAcceptanceCustomerEmailInput",
        )

    def _convert_estimate_to_invoice(self, params: dict, credentials: dict) -> dict:
        estimate_id = _required(params, "estimate_id")
        result = self._mutate(
            credentials,
            "convertEstimateToInvoice",
            "ConvertEstimateToInvoiceInput",
            {"estimateId": estimate_id},
            "invoiceId",
        )
        return {"estimate_id": estimate_id, "invoice_id": result.get("invoiceId")}

    def _generate_estimate_pdf(self, params: dict, credentials: dict) -> dict:
        estimate_id = _required(params, "estimate_id")
        result = self._mutate(
            credentials,
            "estimateGeneratePdf",
            "EstimateGeneratePdfInput",
            {"estimateId": estimate_id},
            "pdfUrl",
        )
        return {"estimate_id": estimate_id, "pdf_url": result.get("pdfUrl")}

    def _mark_estimate_sent(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "estimateId": _required(params, "estimate_id"),
            "sendMethod": _required(params, "send_method"),
        }
        input_obj.update(_input_from(params, ("sent_at",)))
        result = self._mutate(
            credentials,
            "estimateMarkSent",
            "EstimateMarkSentInput",
            input_obj,
            f"estimate {{ {_ESTIMATE_RESULT_FIELDS} }}",
        )
        return {"estimate": _shape(result.get("estimate") or {})}

    def _send_estimate(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "estimateId": _required(params, "estimate_id"),
            "to": _recipients(params),
            "attachPDF": bool(params.get("attach_pdf", False)),
        }
        input_obj.update(
            _input_from(
                params, (*_SEND_FIELDS, "hide_grand_total", "include_attachments")
            )
        )
        result = self._mutate(
            credentials,
            "estimateSend",
            "EstimateSendInput",
            input_obj,
            f"estimate {{ {_ESTIMATE_RESULT_FIELDS} }}",
        )
        return {"estimate": _shape(result.get("estimate") or {})}

    def _delete_estimate_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _required(params, "estimate_payment_id")
        self._mutate(
            credentials,
            "estimatePaymentDelete",
            "EstimatePaymentDeleteInput",
            {"id": payment_id},
        )
        return {"deleted": True, "estimate_payment_id": payment_id}

    def _record_estimate_deposit_payment(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "estimateId": _required(params, "estimate_id"),
            "amount": _decimal(_required(params, "amount")),
            "paymentDate": _required(params, "payment_date"),
            "paymentMethod": _required(params, "payment_method"),
        }
        input_obj.update(_input_from(params, ("payment_account_id", "memo")))
        result = self._mutate(
            credentials,
            "estimateDepositPaymentCreateManual",
            "EstimateDepositPaymentCreateManualInput",
            input_obj,
            f"estimatePayment {{ {_ESTIMATE_PAYMENT_FIELDS} }}",
        )
        return {"estimate_payment": _shape(result.get("estimatePayment") or {})}

    def _update_estimate_deposit_payment(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "id": _required(params, "estimate_payment_id"),
            "estimateId": _required(params, "estimate_id"),
        }
        input_obj.update(
            _input_from(
                params,
                ("payment_date", "payment_method", "payment_account_id", "memo"),
            )
        )
        if params.get("amount") is not None:
            input_obj["amount"] = _decimal(params["amount"])
        _require_changes(input_obj, "update_estimate_deposit_payment", base=2)
        result = self._mutate(
            credentials,
            "estimateDepositPaymentUpdateManual",
            "EstimateDepositPaymentUpdateManualInput",
            input_obj,
            f"estimatePayment {{ {_ESTIMATE_PAYMENT_FIELDS} }}",
        )
        return {"estimate_payment": _shape(result.get("estimatePayment") or {})}

    def _send_estimate_deposit_receipt(self, params: dict, credentials: dict) -> dict:
        input_obj = {
            "estimateId": _required(params, "estimate_id"),
            "estimatePaymentId": _required(params, "estimate_payment_id"),
            "to": _recipients(params),
        }
        input_obj.update(_input_from(params, ("attach_pdf", *_SEND_FIELDS)))
        self._mutate(
            credentials,
            "estimateDepositPaymentReceiptSend",
            "EstimateDepositPaymentReceiptSendInput",
            input_obj,
        )
        return {"sent": True, "estimate_payment_id": input_obj["estimatePaymentId"]}

    # -- Raw passthrough -----------------------------------------------------

    def _run_query(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        variables = params.get("variables")
        data = self._gql(credentials, query, variables, retry=False)
        return {"data": data}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in rest)


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _camel_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {_camel(k): _camel_keys(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_camel_keys(v) for v in value]
    return value


def _shape(value: Any) -> Any:
    if isinstance(value, dict):
        return {_snake(k): _shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(v) for v in value]
    return value


def _found(node: Optional[dict], kind: str, key: str) -> dict:
    if not node:
        raise ExecutionError(NOT_FOUND, f"{kind} {key} not found")
    return _shape(node)


_DECIMAL_PARAMS = {"exchange_rate", "deposit_value"}


def _input_from(params: dict, fields: tuple) -> dict:
    return {
        _camel(name): _decimal(params[name])
        if name in _DECIMAL_PARAMS
        else _camel_keys(params[name])
        for name in fields
        if params.get(name) is not None
    }


def _require_changes(input_obj: dict, capability: str, base: int = 1) -> None:
    if len(input_obj) <= base:
        raise ExecutionError(BAD_REQUEST, f"{capability} requires at least one field")


def _decimal(value: Any) -> str:
    return str(value)


def _recipients(params: dict) -> list:
    to = params.get("to")
    if isinstance(to, str):
        to = [to]
    if not to or not all(isinstance(a, str) and a for a in to):
        raise ExecutionError(BAD_REQUEST, "to must list at least one email address")
    return to


def _line_items(
    items: list, with_name: bool = False, default_taxes: Optional[list] = None
) -> list:
    """Omitted ``taxes`` stay unset so Wave applies product defaults, unless
    ``default_taxes`` is given; an explicit empty list always means no tax."""
    out = []
    for it in items:
        line = {
            "productId": it.get("product_id"),
            "description": it.get("description"),
            "quantity": it.get("quantity", 1),
            "unitPrice": str(it["unit_price"]) if "unit_price" in it else None,
        }
        if with_name and it.get("name") is not None:
            line["name"] = it["name"]
        taxes = it.get("taxes", default_taxes)
        if taxes is not None:
            line["taxes"] = _camel_keys(taxes)
        out.append({k: v for k, v in line.items() if v is not None})
    return out


def _external_id(params: dict) -> str:
    key = params.get("external_id")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "external_id must be a non-empty string")
    if len(key) > EXTERNAL_ID_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"external_id must be at most {EXTERNAL_ID_MAX} characters"
        )
    return key


def _money_transaction(params: dict) -> dict:
    anchor = _required(params, "anchor")
    line_items = params.get("line_items") or []
    if not line_items:
        raise ExecutionError(BAD_REQUEST, "money transaction requires line_items")
    if not isinstance(anchor, dict) or not all(
        isinstance(li, dict) for li in line_items
    ):
        raise ExecutionError(BAD_REQUEST, "anchor and line_items must be objects")
    details = {
        "externalId": _external_id(params),
        "date": _required(params, "date"),
        "description": _required(params, "description"),
        "anchor": _camel_keys(
            {**anchor, "amount": _decimal(_required(anchor, "amount"))}
        ),
        "lineItems": [
            _camel_keys({**li, "amount": _decimal(_required(li, "amount"))})
            for li in line_items
        ],
    }
    if params.get("notes") is not None:
        details["notes"] = params["notes"]
    return details


def _strip_business(b: dict) -> dict:
    currency = b.get("currency") or {}
    return {
        "id": b.get("id"),
        "name": b.get("name"),
        "is_personal": b.get("isPersonal"),
        "is_classic_accounting": b.get("isClassicAccounting"),
        "is_classic_invoicing": b.get("isClassicInvoicing"),
        "organizational_type": b.get("organizationalType"),
        "currency_code": currency.get("code"),
        "currency_symbol": currency.get("symbol"),
        "is_archived": b.get("isArchived"),
        "timezone": b.get("timezone"),
        "phone": b.get("phone"),
        "website": b.get("website"),
        "type": _shape(b.get("type")),
        "subtype": _shape(b.get("subtype")),
        "address": _shape(b.get("address")),
        "created_at": b.get("createdAt"),
        "modified_at": b.get("modifiedAt"),
    }


def _strip_customer(c: dict) -> dict:
    addr = c.get("address") or {}
    province = addr.get("province") or {}
    country = addr.get("country") or {}
    return {
        "id": c.get("id"),
        "name": c.get("name"),
        "first_name": c.get("firstName"),
        "last_name": c.get("lastName"),
        "email": c.get("email"),
        "phone": c.get("phone"),
        "mobile": c.get("mobile"),
        "address": {
            "line1": addr.get("addressLine1"),
            "city": addr.get("city"),
            "province_code": province.get("code"),
            "province_name": province.get("name"),
            "postal_code": addr.get("postalCode"),
            "country_code": country.get("code"),
            "country_name": country.get("name"),
        }
        if addr
        else None,
    }


def _strip_invoice(i: dict) -> dict:
    customer = i.get("customer") or {}
    total = i.get("total") or {}
    amount_due = i.get("amountDue") or {}
    return {
        "id": i.get("id"),
        "invoice_number": i.get("invoiceNumber"),
        "status": i.get("status"),
        "invoice_date": i.get("invoiceDate"),
        "due_date": i.get("dueDate"),
        "customer_id": customer.get("id"),
        "customer_name": customer.get("name"),
        "total_value": total.get("value"),
        "total_currency": (total.get("currency") or {}).get("code"),
        "amount_due_value": amount_due.get("value"),
        "amount_due_currency": (amount_due.get("currency") or {}).get("code"),
    }
