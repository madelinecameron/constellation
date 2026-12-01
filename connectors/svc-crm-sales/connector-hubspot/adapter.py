"""HubSpot connector adapter — pure business logic, no gRPC/proto.

HubSpot CRM v3 REST API. Auth: bearer token from either
  - OAuth 2.0 access_token, or
  - Private App access token (static, created in Settings → Integrations → Private Apps).

Both wire identically as ``Authorization: Bearer <token>``.

Pagination: cursor-based via ``paging.next.after``. Pass ``after`` on subsequent
calls to continue.

Docs: https://developers.hubspot.com/docs/api/crm/understanding-the-crm
"""

import re
from functools import partial
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.hubapi.com"
ACCOUNT_INFO_PATH = "/account-info/v3/details"

ENGAGEMENT_TYPES = {
    "calls",
    "emails",
    "notes",
    "meetings",
    "tasks",
    "communications",
    "postal_mail",
}
PIPELINE_OBJECT_TYPES = {"deals", "tickets"}
PIPELINE_WRITE_OBJECT_TYPES = {"deals"}

# capability noun -> (CRM object type path, singular result key, id param)
OBJECT_FAMILIES = {
    "products": ("products", "product", "product_id"),
    "line_items": ("line_items", "line_item", "line_item_id"),
    "quotes": ("quotes", "quote", "quote_id"),
    "leads": ("leads", "lead", "lead_id"),
    "invoices": ("invoices", "invoice", "invoice_id"),
    "orders": ("orders", "order", "order_id"),
    "carts": ("carts", "cart", "cart_id"),
    "appointments": ("0-421", "appointment", "appointment_id"),
    "courses": ("0-410", "course", "course_id"),
    "listings": ("0-420", "listing", "listing_id"),
    "services": ("0-162", "service", "service_id"),
    "projects": ("0-970", "project", "project_id"),
    "discounts": ("discounts", "discount", "discount_id"),
    "fees": ("fees", "fee", "fee_id"),
    "taxes": ("taxes", "tax", "tax_id"),
    "commerce_payments": (
        "commerce_payments",
        "commerce_payment",
        "commerce_payment_id",
    ),
    "commerce_subscriptions": (
        "subscriptions",
        "commerce_subscription",
        "commerce_subscription_id",
    ),
    "crm_users": ("users", "crm_user", "crm_user_id"),
}
READ_ONLY_OBJECT_FAMILIES = {
    "goals": ("goal_targets", "goal", "goal_id"),
    "feedback_submissions": (
        "feedback_submissions",
        "feedback_submission",
        "feedback_submission_id",
    ),
    "payments": ("payments", "payment", "payment_id"),
}
UPDATABLE_OBJECT_FAMILIES = {
    "partner_clients": ("partner_clients", "partner_client", "partner_client_id"),
    "partner_services": ("partner_services", "partner_service", "partner_service_id"),
}
BATCH_OBJECT_TYPES = ("contacts", "companies", "deals", "tickets")
MERGE_OBJECT_TYPES = {
    "contacts": "contact",
    "companies": "company",
    "deals": "deal",
    "tickets": "ticket",
}
LIST_PROCESSING_TYPES = {"MANUAL", "DYNAMIC", "SNAPSHOT"}
ASSOCIATION_CATEGORIES = {"HUBSPOT_DEFINED", "USER_DEFINED", "INTEGRATOR_DEFINED"}
MAX_BATCH = 100
LEGAL_BASES = {
    "LEGITIMATE_INTEREST_PQL",
    "LEGITIMATE_INTEREST_CLIENT",
    "PERFORMANCE_OF_CONTRACT",
    "CONSENT_WITH_NOTICE",
    "NON_GDPR",
    "PROCESS_AND_STORE",
    "LEGITIMATE_INTEREST_OTHER",
}
FILE_ACCESS_LEVELS = {
    "PUBLIC_INDEXABLE",
    "PUBLIC_NOT_INDEXABLE",
    "HIDDEN_INDEXABLE",
    "HIDDEN_NOT_INDEXABLE",
    "HIDDEN_PRIVATE",
    "PRIVATE",
    "HIDDEN_SENSITIVE",
    "SENSITIVE",
}
FILE_THUMB_SIZES = {"thumb", "icon", "medium", "preview"}
CRM_LIMIT_PATHS = {
    "records": "/crm/v3/limits/records",
    "custom_properties": "/crm/v3/limits/custom-properties",
    "calculated_properties": "/crm/v3/limits/calculated-properties",
    "custom_object_types": "/crm/v3/limits/custom-object-types",
    "pipelines": "/crm/v3/limits/pipelines",
    "association_labels": "/crm/v3/limits/associations/labels",
}
PROPERTY_RULE_TYPES = {
    "AFTER_DATETIME_DURATION",
    "AFTER_DURATION",
    "ALPHANUMERIC",
    "BEFORE_DATETIME_DURATION",
    "BEFORE_DURATION",
    "DAYS_OF_WEEK",
    "DECIMAL",
    "DOMAIN",
    "EMAIL",
    "EMAIL_ALLOWED_DOMAINS",
    "EMAIL_BLOCKED_DOMAINS",
    "END_DATE",
    "END_DATETIME",
    "FORMAT",
    "MAX_LENGTH",
    "MAX_NUMBER",
    "MIN_LENGTH",
    "MIN_NUMBER",
    "PHONE_NUMBER_WITH_EXPLICIT_COUNTRY_CODE",
    "REGEX",
    "SPECIAL_CHARACTERS",
    "START_DATE",
    "START_DATETIME",
    "URL",
    "URL_ALLOWED_DOMAINS",
    "URL_BLOCKED_DOMAINS",
    "WHITESPACE",
}
EMAIL_STAT_INTERVALS = {
    "YEAR",
    "QUARTER",
    "MONTH",
    "WEEK",
    "DAY",
    "HOUR",
    "QUARTER_HOUR",
    "MINUTE",
    "SECOND",
}
ATTRIBUTION_MODELS = {
    "LINEAR",
    "FIRST_INTERACTION",
    "LAST_INTERACTION",
    "FULL_PATH",
    "U_SHAPED",
    "W_SHAPED",
    "TIME_DECAY",
    "J_SHAPED",
    "INVERSE_J_SHAPED",
}
CAMPAIGN_CONTACT_TYPES = {"contactFirstTouch", "contactLastTouch", "influencedContacts"}
ATTENDANCE_STATES = {"register", "attend", "cancel"}
PARTICIPATION_STATES = {"REGISTERED", "CANCELLED", "ATTENDED", "NO_SHOW"}
SUBSCRIPTION_STATES = {"SUBSCRIBED", "UNSUBSCRIBED", "NOT_SPECIFIED"}
WORKFLOW_BUCKETS = {"DAY", "WEEK", "MONTH"}
WEEKDAYS = {
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
    "SUNDAY",
}
EVENT_PROPERTY_TYPES = {"string", "number", "enumeration", "datetime"}

# capability noun -> (content base path, singular, create body param, features)
_CMS_PAGE_FEATURES = frozenset(
    {
        "write",
        "language",
        "draft",
        "revisions",
        "restore",
        "restore_to_draft",
        "clone",
        "schedule",
        "ab_test",
    }
)
CMS_FAMILIES = {
    "blog_posts": (
        "/cms/v3/blogs/posts",
        "blog_post",
        "post",
        _CMS_PAGE_FEATURES - {"ab_test"},
    ),
    "blog_authors": (
        "/cms/v3/blogs/authors",
        "blog_author",
        "author",
        {"write", "language"},
    ),
    "blog_tags": ("/cms/v3/blogs/tags", "blog_tag", "tag", {"write", "language"}),
    "site_pages": ("/cms/v3/pages/site-pages", "site_page", "page", _CMS_PAGE_FEATURES),
    "landing_pages": (
        "/cms/v3/pages/landing-pages",
        "landing_page",
        "page",
        _CMS_PAGE_FEATURES,
    ),
    "landing_page_folders": (
        "/cms/v3/pages/landing-pages/folders",
        "landing_page_folder",
        "folder",
        {"write", "revisions", "restore"},
    ),
    "blogs": ("/cms/v3/blog-settings/settings", "blog", "", {"language", "revisions"}),
}

HUBDB_FILTER_KEY = re.compile(r"[A-Za-z0-9_]+(__[a-z_]+)?")

REDIRECT_STYLES = {301, 302}

ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


class HubspotAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )
        self._handlers = {**self._core_handlers(), **self._extended_handlers()}

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handler = self._handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _core_handlers(self) -> dict:
        return {
            # contacts
            "hubspot.list_contacts": self._list_contacts,
            "hubspot.get_contact": self._get_contact,
            "hubspot.create_contact": self._create_contact,
            "hubspot.update_contact": self._update_contact,
            "hubspot.delete_contact": self._delete_contact,
            "hubspot.search_contacts": self._search_contacts,
            # companies
            "hubspot.list_companies": self._list_companies,
            "hubspot.get_company": self._get_company,
            "hubspot.create_company": self._create_company,
            "hubspot.update_company": self._update_company,
            "hubspot.delete_company": self._delete_company,
            "hubspot.search_companies": self._search_companies,
            # deals
            "hubspot.list_deals": self._list_deals,
            "hubspot.get_deal": self._get_deal,
            "hubspot.create_deal": self._create_deal,
            "hubspot.update_deal": self._update_deal,
            "hubspot.delete_deal": self._delete_deal,
            "hubspot.search_deals": self._search_deals,
            "hubspot.list_pipelines": self._list_pipelines,
            # tickets
            "hubspot.list_tickets": self._list_tickets,
            "hubspot.get_ticket": self._get_ticket,
            "hubspot.create_ticket": self._create_ticket,
            "hubspot.update_ticket": self._update_ticket,
            "hubspot.delete_ticket": self._delete_ticket,
            "hubspot.search_tickets": self._search_tickets,
            # owners + properties
            "hubspot.list_owners": self._list_owners,
            "hubspot.list_object_properties": self._list_object_properties,
            # engagements
            "hubspot.list_engagements": self._list_engagements,
            "hubspot.create_engagement": self._create_engagement,
            # conversations
            "hubspot.list_conversations": self._list_conversations,
            "hubspot.get_conversation": self._get_conversation,
            "hubspot.list_conversation_messages": self._list_conversation_messages,
        }

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "hubspot.get_account_details", credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token") or credentials.get("private_app_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST,
                "missing access_token (OAuth) or private_app_token in credentials",
            )
        return self._http_factory(), {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    def _list_query(self, params: dict, default_limit: int = 50) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", default_limit), 1, 100)),
        }
        after = params.get("after")
        if after:
            query["after"] = str(after)
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        if params.get("associations"):
            query["associations"] = _csv(params["associations"])
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        return query

    @staticmethod
    def _next_after(payload: dict) -> Optional[str]:
        paging = payload.get("paging")
        if isinstance(paging, dict):
            nxt = paging.get("next")
            if isinstance(nxt, dict):
                return nxt.get("after")
        return None

    def _search_body(self, params: dict) -> dict:
        body: dict[str, Any] = {
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("after"):
            body["after"] = str(params["after"])
        if params.get("query"):
            body["query"] = str(params["query"])
        if params.get("filterGroups"):
            body["filterGroups"] = params["filterGroups"]
        if params.get("sorts"):
            body["sorts"] = params["sorts"]
        if params.get("properties"):
            body["properties"] = (
                params["properties"]
                if isinstance(params["properties"], list)
                else [str(params["properties"])]
            )
        return body

    def _get_object(
        self, params: dict, credentials: dict, object_type: str, id_field: str
    ) -> dict:
        obj_id = _required(params, id_field)
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        if params.get("associations"):
            query["associations"] = _csv(params["associations"])
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        return http.get_json(
            f"/crm/v3/objects/{_seg(object_type)}/{_seg(obj_id)}",
            params=query or None,
            headers=headers,
        )

    def _create_object(self, params: dict, credentials: dict, object_type: str) -> dict:
        properties = params.get("properties")
        if not isinstance(properties, dict) or not properties:
            raise ExecutionError(
                BAD_REQUEST,
                "create requires a non-empty 'properties' object",
            )
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"properties": properties}
        if params.get("associations"):
            body["associations"] = params["associations"]
        return (
            http.post_json(
                f"/crm/v3/objects/{_seg(object_type)}", json=body, headers=headers
            )
            or {}
        )

    def _update_object(
        self, params: dict, credentials: dict, object_type: str, id_field: str
    ) -> dict:
        obj_id = _required(params, id_field)
        properties = params.get("properties")
        if not isinstance(properties, dict) or not properties:
            raise ExecutionError(
                BAD_REQUEST,
                "update requires a non-empty 'properties' object",
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            f"/crm/v3/objects/{_seg(object_type)}/{_seg(obj_id)}",
            json={"properties": properties},
            headers=headers,
        )
        return resp.json() if resp.content else {}

    def _delete_object(
        self, params: dict, credentials: dict, object_type: str, id_field: str
    ) -> dict:
        obj_id = _required(params, id_field)
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/crm/v3/objects/{_seg(object_type)}/{_seg(obj_id)}",
            headers=headers,
        )
        return {"deleted": True, id_field: obj_id}

    def _search(
        self, params: dict, credentials: dict, object_type: str, result_key: str
    ) -> dict:
        http, headers = self._http(credentials)
        body = self._search_body(params)
        payload = http.post_json(
            f"/crm/v3/objects/{_seg(object_type)}/search", json=body, headers=headers
        )
        return {
            result_key: payload.get("results", []) if payload else [],
            "total": payload.get("total") if payload else None,
            "next_after": self._next_after(payload or {}),
        }

    def _list_objects(
        self, params: dict, credentials: dict, object_type: str, result_key: str
    ) -> dict:
        http, headers = self._http(credentials)
        query = self._list_query(params)
        payload = http.get_json(
            f"/crm/v3/objects/{_seg(object_type)}", params=query, headers=headers
        )
        return {
            result_key: payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    # -- Contacts -------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        return self._list_objects(params, credentials, "contacts", "contacts")

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        return {
            "contact": self._get_object(params, credentials, "contacts", "contact_id")
        }

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        return {"contact": self._create_object(params, credentials, "contacts")}

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        return {
            "contact": self._update_object(
                params, credentials, "contacts", "contact_id"
            )
        }

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        return self._delete_object(params, credentials, "contacts", "contact_id")

    def _search_contacts(self, params: dict, credentials: dict) -> dict:
        return self._search(params, credentials, "contacts", "contacts")

    # -- Companies ------------------------------------------------------------

    def _list_companies(self, params: dict, credentials: dict) -> dict:
        return self._list_objects(params, credentials, "companies", "companies")

    def _get_company(self, params: dict, credentials: dict) -> dict:
        return {
            "company": self._get_object(params, credentials, "companies", "company_id")
        }

    def _create_company(self, params: dict, credentials: dict) -> dict:
        return {"company": self._create_object(params, credentials, "companies")}

    def _update_company(self, params: dict, credentials: dict) -> dict:
        return {
            "company": self._update_object(
                params, credentials, "companies", "company_id"
            )
        }

    def _delete_company(self, params: dict, credentials: dict) -> dict:
        return self._delete_object(params, credentials, "companies", "company_id")

    def _search_companies(self, params: dict, credentials: dict) -> dict:
        return self._search(params, credentials, "companies", "companies")

    # -- Deals ----------------------------------------------------------------

    def _list_deals(self, params: dict, credentials: dict) -> dict:
        return self._list_objects(params, credentials, "deals", "deals")

    def _get_deal(self, params: dict, credentials: dict) -> dict:
        return {"deal": self._get_object(params, credentials, "deals", "deal_id")}

    def _create_deal(self, params: dict, credentials: dict) -> dict:
        return {"deal": self._create_object(params, credentials, "deals")}

    def _update_deal(self, params: dict, credentials: dict) -> dict:
        return {"deal": self._update_object(params, credentials, "deals", "deal_id")}

    def _delete_deal(self, params: dict, credentials: dict) -> dict:
        return self._delete_object(params, credentials, "deals", "deal_id")

    def _search_deals(self, params: dict, credentials: dict) -> dict:
        return self._search(params, credentials, "deals", "deals")

    # -- Pipelines ------------------------------------------------------------

    def _list_pipelines(self, params: dict, credentials: dict) -> dict:
        object_type = _required(params, "objectType")
        if object_type not in PIPELINE_OBJECT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"objectType must be one of {sorted(PIPELINE_OBJECT_TYPES)}",
            )
        http, headers = self._http(credentials)
        payload = http.get_json(f"/crm/v3/pipelines/{object_type}", headers=headers)
        return {"pipelines": payload.get("results", []) if payload else []}

    # -- Tickets --------------------------------------------------------------

    def _list_tickets(self, params: dict, credentials: dict) -> dict:
        return self._list_objects(params, credentials, "tickets", "tickets")

    def _get_ticket(self, params: dict, credentials: dict) -> dict:
        return {"ticket": self._get_object(params, credentials, "tickets", "ticket_id")}

    def _create_ticket(self, params: dict, credentials: dict) -> dict:
        return {"ticket": self._create_object(params, credentials, "tickets")}

    def _update_ticket(self, params: dict, credentials: dict) -> dict:
        return {
            "ticket": self._update_object(params, credentials, "tickets", "ticket_id")
        }

    def _delete_ticket(self, params: dict, credentials: dict) -> dict:
        return self._delete_object(params, credentials, "tickets", "ticket_id")

    def _search_tickets(self, params: dict, credentials: dict) -> dict:
        return self._search(params, credentials, "tickets", "tickets")

    # -- Owners ---------------------------------------------------------------

    def _list_owners(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("email"):
            query["email"] = str(params["email"])
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        payload = http.get_json("/crm/v3/owners", params=query, headers=headers)
        return {
            "owners": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    # -- Object properties (schema metadata) ----------------------------------

    def _list_object_properties(self, params: dict, credentials: dict) -> dict:
        object_type = _required(params, "object_type")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        payload = http.get_json(
            f"/crm/v3/properties/{_seg(object_type)}",
            params=query or None,
            headers=headers,
        )
        return {
            "object_type": object_type,
            "properties": payload.get("results", []) if payload else [],
        }

    # -- Engagements ----------------------------------------------------------

    def _list_engagements(self, params: dict, credentials: dict) -> dict:
        engagement_type = _required(params, "engagement_type")
        if engagement_type not in ENGAGEMENT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"engagement_type must be one of {sorted(ENGAGEMENT_TYPES)}",
            )
        http, headers = self._http(credentials)
        query = self._list_query(params)
        payload = http.get_json(
            f"/crm/v3/objects/{engagement_type}", params=query, headers=headers
        )
        return {
            "engagements": payload.get("results", []),
            "engagement_type": engagement_type,
            "next_after": self._next_after(payload),
        }

    def _create_engagement(self, params: dict, credentials: dict) -> dict:
        engagement_type = _required(params, "engagement_type")
        if engagement_type not in ENGAGEMENT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"engagement_type must be one of {sorted(ENGAGEMENT_TYPES)}",
            )
        properties = params.get("properties")
        if not isinstance(properties, dict) or not properties:
            raise ExecutionError(
                BAD_REQUEST,
                "create_engagement requires a non-empty 'properties' object",
            )
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"properties": properties}
        if params.get("associations"):
            body["associations"] = params["associations"]
        payload = http.post_json(
            f"/crm/v3/objects/{engagement_type}", json=body, headers=headers
        )
        return {"engagement": payload or {}, "engagement_type": engagement_type}

    # -- Conversations Inbox --------------------------------------------------

    def _list_conversations(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        for src, dst in (
            ("after", "after"),
            ("sort", "sort"),
            ("inbox_id", "inboxId"),
            ("status", "threadStatus"),
            ("assigned_to", "assignedTo"),
            ("associated_contact_id", "associatedContactId"),
            ("associated_ticket_id", "associatedTicketId"),
            ("latest_message_after", "latestMessageTimestampAfter"),
        ):
            if params.get(src) is not None:
                query[dst] = str(params[src])
        payload = http.get_json(
            "/conversations/v3/conversations/threads",
            params=query,
            headers=headers,
        )
        return {
            "threads": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _get_conversation(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/conversations/v3/conversations/threads/{_seg(thread_id)}",
            headers=headers,
        )
        return {"thread": payload}

    def _list_conversation_messages(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        payload = http.get_json(
            f"/conversations/v3/conversations/threads/{_seg(thread_id)}/messages",
            params=query,
            headers=headers,
        )
        return {
            "messages": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    # -- Extended capability routing ------------------------------------------

    def _extended_handlers(self) -> dict:
        h: dict = {
            # account + token
            "hubspot.get_account_details": self._get_account_details,
            "hubspot.get_token_info": self._get_token_info,
            "hubspot.get_private_app_api_usage": self._get_private_app_api_usage,
            # owners
            "hubspot.get_owner": self._get_owner,
            # engagements
            "hubspot.get_engagement": self._get_engagement,
            "hubspot.update_engagement": self._update_engagement,
            "hubspot.delete_engagement": self._delete_engagement,
            "hubspot.search_engagements": self._search_engagements,
            # gdpr
            "hubspot.gdpr_delete_contact": self._gdpr_delete_contact,
            # custom object records
            "hubspot.list_custom_records": self._list_custom_records,
            "hubspot.get_custom_record": self._get_custom_record,
            "hubspot.create_custom_record": self._create_custom_record,
            "hubspot.update_custom_record": self._update_custom_record,
            "hubspot.delete_custom_record": self._delete_custom_record,
            "hubspot.search_custom_records": self._search_custom_records,
            # associations v4
            "hubspot.list_associations": self._list_associations,
            "hubspot.create_association": self._create_association,
            "hubspot.create_default_association": self._create_default_association,
            "hubspot.delete_association": self._delete_association,
            "hubspot.batch_read_associations": self._batch_read_associations,
            "hubspot.batch_create_associations": self._batch_create_associations,
            "hubspot.batch_create_default_associations": (
                self._batch_create_default_associations
            ),
            "hubspot.batch_archive_associations": self._batch_archive_associations,
            "hubspot.batch_archive_association_labels": (
                self._batch_archive_association_labels
            ),
            "hubspot.list_association_labels": self._list_association_labels,
            "hubspot.create_association_label": self._create_association_label,
            "hubspot.update_association_label": self._update_association_label,
            "hubspot.delete_association_label": self._delete_association_label,
            # properties + property groups
            "hubspot.get_property": self._get_property,
            "hubspot.create_property": self._create_property,
            "hubspot.update_property": self._update_property,
            "hubspot.delete_property": self._delete_property,
            "hubspot.list_property_groups": self._list_property_groups,
            "hubspot.get_property_group": self._get_property_group,
            "hubspot.create_property_group": self._create_property_group,
            "hubspot.update_property_group": self._update_property_group,
            "hubspot.delete_property_group": self._delete_property_group,
            # pipelines + stages
            "hubspot.get_pipeline": self._get_pipeline,
            "hubspot.create_pipeline": self._deal_pipeline_write(self._create_pipeline),
            "hubspot.update_pipeline": self._deal_pipeline_write(self._update_pipeline),
            "hubspot.delete_pipeline": self._deal_pipeline_write(self._delete_pipeline),
            "hubspot.get_pipeline_audit": self._get_pipeline_audit,
            "hubspot.list_pipeline_stages": self._list_pipeline_stages,
            "hubspot.get_pipeline_stage": self._get_pipeline_stage,
            "hubspot.create_pipeline_stage": self._deal_pipeline_write(
                self._create_pipeline_stage
            ),
            "hubspot.update_pipeline_stage": self._deal_pipeline_write(
                self._update_pipeline_stage
            ),
            "hubspot.delete_pipeline_stage": self._deal_pipeline_write(
                self._delete_pipeline_stage
            ),
            # custom object schemas
            "hubspot.list_schemas": self._list_schemas,
            "hubspot.get_schema": self._get_schema,
            "hubspot.create_schema": self._create_schema,
            "hubspot.update_schema": self._update_schema,
            "hubspot.delete_schema": self._delete_schema,
            "hubspot.create_schema_association": self._create_schema_association,
            "hubspot.delete_schema_association": self._delete_schema_association,
            # lists
            "hubspot.search_lists": self._search_lists,
            "hubspot.get_list": self._get_list,
            "hubspot.get_list_by_name": self._get_list_by_name,
            "hubspot.create_list": self._create_list,
            "hubspot.update_list_name": self._update_list_name,
            "hubspot.update_list_filters": self._update_list_filters,
            "hubspot.delete_list": self._delete_list,
            "hubspot.restore_list": self._restore_list,
            "hubspot.list_list_memberships": self._list_list_memberships,
            "hubspot.add_list_members": self._add_list_members,
            "hubspot.remove_list_members": self._remove_list_members,
            "hubspot.remove_all_list_members": self._remove_all_list_members,
            "hubspot.add_list_members_from_list": self._add_list_members_from_list,
            "hubspot.get_record_list_memberships": self._get_record_list_memberships,
            "hubspot.list_list_folders": self._list_list_folders,
            "hubspot.create_list_folder": self._create_list_folder,
            "hubspot.rename_list_folder": self._rename_list_folder,
            "hubspot.move_list_folder": self._move_list_folder,
            "hubspot.move_list": self._move_list,
            "hubspot.delete_list_folder": self._delete_list_folder,
            # imports + exports
            "hubspot.list_imports": self._list_imports,
            "hubspot.get_import": self._get_import,
            "hubspot.cancel_import": self._cancel_import,
            "hubspot.list_import_errors": self._list_import_errors,
            "hubspot.start_export": self._start_export,
            "hubspot.get_export_status": self._get_export_status,
            # conversations
            "hubspot.update_conversation": self._update_conversation,
            "hubspot.archive_conversation": self._archive_conversation,
            "hubspot.send_conversation_message": self._send_conversation_message,
            "hubspot.get_conversation_message": self._get_conversation_message,
            "hubspot.get_message_original_content": (
                self._get_message_original_content
            ),
            "hubspot.list_inboxes": self._list_inboxes,
            "hubspot.get_inbox": self._get_inbox,
            "hubspot.list_channels": self._list_channels,
            "hubspot.get_channel": self._get_channel,
            "hubspot.list_channel_accounts": self._list_channel_accounts,
            "hubspot.get_channel_account": self._get_channel_account,
            "hubspot.get_actor": self._get_actor,
            "hubspot.batch_get_actors": self._batch_get_actors,
            # users, roles, teams, business units
            "hubspot.list_users": self._list_users,
            "hubspot.get_user": self._get_user,
            "hubspot.create_user": self._create_user,
            "hubspot.update_user": self._update_user,
            "hubspot.delete_user": self._delete_user,
            "hubspot.list_roles": self._list_roles,
            "hubspot.list_teams": self._list_teams,
            "hubspot.list_business_units": self._list_business_units,
            # marketing
            "hubspot.list_forms": self._list_forms,
            "hubspot.get_form": self._get_form,
            "hubspot.create_form": self._create_form,
            "hubspot.update_form": self._update_form,
            "hubspot.delete_form": self._delete_form,
            "hubspot.list_form_submissions": self._list_form_submissions,
            "hubspot.list_marketing_emails": self._list_marketing_emails,
            "hubspot.get_marketing_email": self._get_marketing_email,
            "hubspot.create_marketing_email": self._create_marketing_email,
            "hubspot.update_marketing_email": self._update_marketing_email,
            "hubspot.clone_marketing_email": self._clone_marketing_email,
            "hubspot.delete_marketing_email": self._delete_marketing_email,
            "hubspot.send_transactional_email": self._send_transactional_email,
            "hubspot.list_campaigns": self._list_campaigns,
            "hubspot.get_campaign": self._get_campaign,
            "hubspot.create_campaign": self._create_campaign,
            "hubspot.update_campaign": self._update_campaign,
            "hubspot.delete_campaign": self._delete_campaign,
            "hubspot.list_subscription_types": self._list_subscription_types,
            "hubspot.get_subscription_status": self._get_subscription_status,
            "hubspot.subscribe_contact": self._subscribe_contact,
            "hubspot.unsubscribe_contact": self._unsubscribe_contact,
            # automation
            "hubspot.list_workflows": self._list_workflows,
            "hubspot.get_workflow": self._get_workflow,
            "hubspot.delete_workflow": self._delete_workflow,
            "hubspot.list_sequences": self._list_sequences,
            "hubspot.get_sequence": self._get_sequence,
            "hubspot.enroll_in_sequence": self._enroll_in_sequence,
            "hubspot.get_sequence_enrollment": self._get_sequence_enrollment,
            # files
            "hubspot.search_files": self._search_files,
            "hubspot.get_file": self._get_file,
            "hubspot.get_file_signed_url": self._get_file_signed_url,
            "hubspot.import_file_from_url": self._import_file_from_url,
            "hubspot.get_file_import_status": self._get_file_import_status,
            "hubspot.delete_file": self._delete_file,
            "hubspot.search_file_folders": self._search_file_folders,
            "hubspot.create_file_folder": self._create_file_folder,
            "hubspot.delete_file_folder": self._delete_file_folder,
            # meetings
            "hubspot.list_meeting_links": self._list_meeting_links,
            # batch engagements + custom records
            "hubspot.batch_read_engagements": self._batch_read_engagements,
            "hubspot.batch_create_engagements": self._batch_create_engagements,
            "hubspot.batch_update_engagements": self._batch_update_engagements,
            "hubspot.batch_upsert_engagements": self._batch_upsert_engagements,
            "hubspot.batch_archive_engagements": self._batch_archive_engagements,
            "hubspot.batch_read_custom_records": self._batch_read_custom_records,
            "hubspot.batch_create_custom_records": self._batch_create_custom_records,
            "hubspot.batch_update_custom_records": self._batch_update_custom_records,
            "hubspot.batch_upsert_custom_records": self._batch_upsert_custom_records,
            "hubspot.batch_archive_custom_records": self._batch_archive_custom_records,
            # property batches + validations
            "hubspot.batch_read_properties": self._batch_read_properties,
            "hubspot.batch_create_properties": self._batch_create_properties,
            "hubspot.batch_archive_properties": self._batch_archive_properties,
            "hubspot.list_property_validations": self._list_property_validations,
            "hubspot.get_property_validation": self._get_property_validation,
            "hubspot.update_property_validation": self._update_property_validation,
            # association limits + CRM limits
            "hubspot.list_association_limits": self._list_association_limits,
            "hubspot.set_association_limits": self._set_association_limits,
            "hubspot.update_association_limits": self._update_association_limits,
            "hubspot.delete_association_limits": self._delete_association_limits,
            "hubspot.get_crm_limits": self._get_crm_limits,
            "hubspot.get_object_library_enablement": (
                self._get_object_library_enablement
            ),
            # deal splits, tax rates, commerce subscription lifecycle
            "hubspot.batch_read_deal_splits": self._batch_read_deal_splits,
            "hubspot.batch_upsert_deal_splits": self._batch_upsert_deal_splits,
            "hubspot.list_tax_rates": self._list_tax_rates,
            "hubspot.get_tax_rate": self._get_tax_rate,
            "hubspot.cancel_commerce_subscription": self._cancel_commerce_subscription,
            "hubspot.pause_commerce_subscription": self._pause_commerce_subscription,
            "hubspot.unpause_commerce_subscription": (
                self._unpause_commerce_subscription
            ),
            # workflows
            "hubspot.create_workflow": self._create_workflow,
            "hubspot.update_workflow": self._update_workflow,
            "hubspot.batch_read_workflows": self._batch_read_workflows,
            "hubspot.batch_read_workflow_id_mappings": self._batch_read_workflow_id_mappings,
            "hubspot.list_workflow_email_campaigns": (
                self._list_workflow_email_campaigns
            ),
            "hubspot.get_workflow_performance": self._get_workflow_performance,
            # marketing email lifecycle + stats
            "hubspot.publish_marketing_email": self._publish_marketing_email,
            "hubspot.unpublish_marketing_email": self._unpublish_marketing_email,
            "hubspot.get_marketing_email_draft": self._get_marketing_email_draft,
            "hubspot.update_marketing_email_draft": self._update_marketing_email_draft,
            "hubspot.reset_marketing_email_draft": self._reset_marketing_email_draft,
            "hubspot.list_marketing_email_revisions": (
                self._list_marketing_email_revisions
            ),
            "hubspot.get_marketing_email_revision": self._get_marketing_email_revision,
            "hubspot.restore_marketing_email_revision": (
                self._restore_marketing_email_revision
            ),
            "hubspot.restore_marketing_email_revision_to_draft": (
                self._restore_marketing_email_revision_to_draft
            ),
            "hubspot.create_marketing_email_ab_variation": (
                self._create_marketing_email_ab_variation
            ),
            "hubspot.get_marketing_email_ab_variation": (
                self._get_marketing_email_ab_variation
            ),
            "hubspot.get_marketing_email_statistics": (
                self._get_marketing_email_statistics
            ),
            "hubspot.get_marketing_email_histogram": (
                self._get_marketing_email_histogram
            ),
            "hubspot.send_marketing_email": self._send_marketing_email,
            # campaigns
            "hubspot.batch_read_campaigns": self._batch_read_campaigns,
            "hubspot.batch_create_campaigns": self._batch_create_campaigns,
            "hubspot.batch_update_campaigns": self._batch_update_campaigns,
            "hubspot.batch_archive_campaigns": self._batch_archive_campaigns,
            "hubspot.list_campaign_assets": self._list_campaign_assets,
            "hubspot.add_campaign_asset": self._add_campaign_asset,
            "hubspot.remove_campaign_asset": self._remove_campaign_asset,
            "hubspot.get_campaign_budget": self._get_campaign_budget,
            "hubspot.create_campaign_budget_item": self._create_campaign_budget_item,
            "hubspot.get_campaign_budget_item": self._get_campaign_budget_item,
            "hubspot.update_campaign_budget_item": self._update_campaign_budget_item,
            "hubspot.delete_campaign_budget_item": self._delete_campaign_budget_item,
            "hubspot.create_campaign_spend_item": self._create_campaign_spend_item,
            "hubspot.get_campaign_spend_item": self._get_campaign_spend_item,
            "hubspot.update_campaign_spend_item": self._update_campaign_spend_item,
            "hubspot.delete_campaign_spend_item": self._delete_campaign_spend_item,
            "hubspot.get_campaign_metrics": self._get_campaign_metrics,
            "hubspot.get_campaign_revenue": self._get_campaign_revenue,
            "hubspot.list_campaign_contacts": self._list_campaign_contacts,
            # marketing events
            "hubspot.list_marketing_events": self._list_marketing_events,
            "hubspot.get_marketing_event": self._get_marketing_event,
            "hubspot.create_marketing_event": self._create_marketing_event,
            "hubspot.update_marketing_event": self._update_marketing_event,
            "hubspot.delete_marketing_event": self._delete_marketing_event,
            "hubspot.search_marketing_events": self._search_marketing_events,
            "hubspot.get_marketing_events_by_external_id": (
                self._get_marketing_events_by_external_id
            ),
            "hubspot.cancel_marketing_event": self._cancel_marketing_event,
            "hubspot.complete_marketing_event": self._complete_marketing_event,
            "hubspot.record_marketing_event_attendance": (
                self._record_marketing_event_attendance
            ),
            "hubspot.record_marketing_event_attendance_by_email": (
                self._record_marketing_event_attendance_by_email
            ),
            "hubspot.get_marketing_event_participation": (
                self._get_marketing_event_participation
            ),
            "hubspot.list_marketing_event_participations": (
                self._list_marketing_event_participations
            ),
            "hubspot.list_contact_event_participations": (
                self._list_contact_event_participations
            ),
            "hubspot.list_marketing_event_lists": self._list_marketing_event_lists,
            "hubspot.add_marketing_event_list": self._add_marketing_event_list,
            "hubspot.remove_marketing_event_list": self._remove_marketing_event_list,
            # transactional SMTP tokens
            "hubspot.list_smtp_tokens": self._list_smtp_tokens,
            "hubspot.get_smtp_token": self._get_smtp_token,
            "hubspot.create_smtp_token": self._create_smtp_token,
            "hubspot.delete_smtp_token": self._delete_smtp_token,
            "hubspot.reset_smtp_token_password": self._reset_smtp_token_password,
            # communication preferences v4
            "hubspot.list_subscription_definitions": (
                self._list_subscription_definitions
            ),
            "hubspot.get_subscription_statuses": self._get_subscription_statuses,
            "hubspot.set_subscription_status": self._set_subscription_status,
            "hubspot.batch_get_subscription_statuses": (
                self._batch_get_subscription_statuses
            ),
            "hubspot.batch_set_subscription_statuses": (
                self._batch_set_subscription_statuses
            ),
            "hubspot.get_unsubscribe_all_status": self._get_unsubscribe_all_status,
            "hubspot.unsubscribe_from_all": self._unsubscribe_from_all,
            "hubspot.batch_get_unsubscribe_all_statuses": (
                self._batch_get_unsubscribe_all_statuses
            ),
            "hubspot.batch_unsubscribe_from_all": self._batch_unsubscribe_from_all,
            "hubspot.get_subscription_links": self._get_subscription_links,
            # files
            "hubspot.update_file": self._update_file,
            "hubspot.gdpr_delete_file": self._gdpr_delete_file,
            "hubspot.get_file_folder": self._get_file_folder,
            "hubspot.update_file_folder": self._update_file_folder,
            # behavioral events
            "hubspot.send_behavioral_event": self._send_behavioral_event,
            "hubspot.batch_send_behavioral_events": self._batch_send_behavioral_events,
            "hubspot.list_event_occurrences": self._list_event_occurrences,
            "hubspot.list_event_types": self._list_event_types,
            "hubspot.list_event_definitions": self._list_event_definitions,
            "hubspot.get_event_definition": self._get_event_definition,
            "hubspot.create_event_definition": self._create_event_definition,
            "hubspot.update_event_definition": self._update_event_definition,
            "hubspot.delete_event_definition": self._delete_event_definition,
            "hubspot.create_event_definition_property": (
                self._create_event_definition_property
            ),
            "hubspot.update_event_definition_property": (
                self._update_event_definition_property
            ),
            "hubspot.delete_event_definition_property": (
                self._delete_event_definition_property
            ),
            # currencies
            "hubspot.get_company_currency": self._get_company_currency,
            "hubspot.set_company_currency": self._set_company_currency,
            "hubspot.list_currency_codes": self._list_currency_codes,
            "hubspot.list_exchange_rates": self._list_exchange_rates,
            "hubspot.list_current_exchange_rates": self._list_current_exchange_rates,
            "hubspot.get_exchange_rate": self._get_exchange_rate,
            "hubspot.create_exchange_rate": self._create_exchange_rate,
            "hubspot.update_exchange_rate": self._update_exchange_rate,
            "hubspot.batch_read_exchange_rates": self._batch_read_exchange_rates,
            "hubspot.batch_create_exchange_rates": self._batch_create_exchange_rates,
            "hubspot.batch_update_exchange_rates": self._batch_update_exchange_rates,
            "hubspot.set_currency_pair_visibility": self._set_currency_pair_visibility,
            "hubspot.add_central_fx_currency": self._add_central_fx_currency,
            "hubspot.get_central_fx_info": self._get_central_fx_info,
            "hubspot.list_central_fx_unsupported_currencies": (
                self._list_central_fx_unsupported_currencies
            ),
            # account activity
            "hubspot.list_audit_logs": self._list_audit_logs,
            "hubspot.list_login_activity": self._list_login_activity,
            "hubspot.list_security_activity": self._list_security_activity,
        }
        for noun, (otype, singular, id_field) in {
            **OBJECT_FAMILIES,
            **READ_ONLY_OBJECT_FAMILIES,
        }.items():
            h[f"hubspot.list_{noun}"] = partial(
                self._list_objects, object_type=otype, result_key=noun
            )
            h[f"hubspot.get_{singular}"] = partial(
                self._family_get, otype=otype, key=singular, id_field=id_field
            )
            h[f"hubspot.search_{noun}"] = partial(
                self._search, object_type=otype, result_key=noun
            )
        for noun, (otype, singular, id_field) in OBJECT_FAMILIES.items():
            h[f"hubspot.create_{singular}"] = partial(
                self._family_create, otype=otype, key=singular
            )
            h[f"hubspot.update_{singular}"] = partial(
                self._family_update, otype=otype, key=singular, id_field=id_field
            )
            h[f"hubspot.delete_{singular}"] = partial(
                self._delete_object, object_type=otype, id_field=id_field
            )
        for noun, (otype, singular, id_field) in UPDATABLE_OBJECT_FAMILIES.items():
            h[f"hubspot.list_{noun}"] = partial(
                self._list_objects, object_type=otype, result_key=noun
            )
            h[f"hubspot.get_{singular}"] = partial(
                self._family_get, otype=otype, key=singular, id_field=id_field
            )
            h[f"hubspot.search_{noun}"] = partial(
                self._search, object_type=otype, result_key=noun
            )
            h[f"hubspot.update_{singular}"] = partial(
                self._family_update, otype=otype, key=singular, id_field=id_field
            )
            h[f"hubspot.batch_read_{noun}"] = partial(
                self._batch_read, otype=otype, key=noun
            )
            h[f"hubspot.batch_update_{noun}"] = partial(
                self._batch_update, otype=otype, key=noun
            )
        for noun, (otype, _, _) in READ_ONLY_OBJECT_FAMILIES.items():
            h[f"hubspot.batch_read_{noun}"] = partial(
                self._batch_read, otype=otype, key=noun
            )
        for noun, (otype, _, _) in OBJECT_FAMILIES.items():
            h[f"hubspot.batch_read_{noun}"] = partial(
                self._batch_read, otype=otype, key=noun
            )
            h[f"hubspot.batch_create_{noun}"] = partial(
                self._batch_create, otype=otype, key=noun
            )
            h[f"hubspot.batch_update_{noun}"] = partial(
                self._batch_update, otype=otype, key=noun
            )
            h[f"hubspot.batch_upsert_{noun}"] = partial(
                self._batch_upsert, otype=otype, key=noun
            )
            h[f"hubspot.batch_archive_{noun}"] = partial(
                self._batch_archive, otype=otype
            )
        for otype in BATCH_OBJECT_TYPES:
            h[f"hubspot.batch_read_{otype}"] = partial(
                self._batch_read, otype=otype, key=otype
            )
            h[f"hubspot.batch_create_{otype}"] = partial(
                self._batch_create, otype=otype, key=otype
            )
            h[f"hubspot.batch_update_{otype}"] = partial(
                self._batch_update, otype=otype, key=otype
            )
            h[f"hubspot.batch_upsert_{otype}"] = partial(
                self._batch_upsert, otype=otype, key=otype
            )
            h[f"hubspot.batch_archive_{otype}"] = partial(
                self._batch_archive, otype=otype
            )
        for otype, singular in MERGE_OBJECT_TYPES.items():
            h[f"hubspot.merge_{otype}"] = partial(
                self._merge, otype=otype, key=singular
            )
        h.update(self._cms_handlers())
        h.update(
            {
                "hubspot.get_lists_by_ids": self._get_lists_by_ids,
                "hubspot.get_list_id_for_legacy_id": self._get_list_id_for_legacy_id,
                "hubspot.batch_get_list_ids_for_legacy_ids": self._batch_get_list_ids_for_legacy_ids,
                "hubspot.batch_read_record_list_memberships": self._batch_read_record_list_memberships,
                "hubspot.update_list_members": self._update_list_members,
                "hubspot.list_list_memberships_by_join_order": self._list_list_memberships_by_join_order,
                "hubspot.get_list_conversion": self._get_list_conversion,
                "hubspot.schedule_list_conversion": self._schedule_list_conversion,
                "hubspot.cancel_list_conversion": self._cancel_list_conversion,
                "hubspot.get_list_size_history": self._get_list_size_history,
                "hubspot.assign_conversation": self._assign_conversation,
                "hubspot.unassign_conversation": self._unassign_conversation,
                "hubspot.get_export": self._get_export,
                "hubspot.replace_form": self._replace_form,
                "hubspot.replace_pipeline": self._deal_pipeline_write(
                    self._replace_pipeline
                ),
                "hubspot.replace_pipeline_stage": self._deal_pipeline_write(
                    self._replace_pipeline_stage
                ),
                "hubspot.get_pipeline_stage_audit": self._get_pipeline_stage_audit,
                "hubspot.batch_read_schemas": self._batch_read_schemas,
            }
        )
        h.update(
            {
                "hubspot.get_file_by_path": self._get_file_by_path,
                "hubspot.get_file_folder_by_path": self._get_file_folder_by_path,
                "hubspot.delete_file_folder_by_path": self._delete_file_folder_by_path,
                "hubspot.update_file_folder_async": self._update_file_folder_async,
                "hubspot.get_file_folder_update_status": (
                    self._get_file_folder_update_status
                ),
            }
        )
        h.update(
            {
                "hubspot.get_external_marketing_event": self._get_external_marketing_event,
                "hubspot.upsert_external_marketing_event": self._upsert_external_marketing_event,
                "hubspot.update_external_marketing_event": self._update_external_marketing_event,
                "hubspot.delete_external_marketing_event": self._delete_external_marketing_event,
                "hubspot.batch_upsert_marketing_events": self._batch_upsert_marketing_events,
                "hubspot.batch_update_marketing_events": self._batch_update_marketing_events,
                "hubspot.batch_archive_marketing_events": self._batch_archive_marketing_events,
                "hubspot.batch_delete_external_marketing_events": self._batch_delete_external_marketing_events,
                "hubspot.record_external_marketing_event_attendance": self._record_external_marketing_event_attendance,
                "hubspot.record_external_marketing_event_attendance_by_email": self._record_external_marketing_event_attendance_by_email,
                "hubspot.list_external_marketing_event_lists": self._list_external_marketing_event_lists,
                "hubspot.add_external_marketing_event_list": self._add_external_marketing_event_list,
                "hubspot.remove_external_marketing_event_list": self._remove_external_marketing_event_list,
                "hubspot.get_external_marketing_event_participation": self._get_external_marketing_event_participation,
                "hubspot.list_external_marketing_event_participations": self._list_external_marketing_event_participations,
            }
        )
        h.update(
            {
                "hubspot.list_url_redirects": self._list_url_redirects,
                "hubspot.get_url_redirect": self._get_url_redirect,
                "hubspot.create_url_redirect": self._create_url_redirect,
                "hubspot.update_url_redirect": self._update_url_redirect,
                "hubspot.delete_url_redirect": self._delete_url_redirect,
                "hubspot.list_domains": self._list_domains,
                "hubspot.get_domain": self._get_domain,
                "hubspot.list_content_audit_logs": self._list_content_audit_logs,
                "hubspot.search_site_content": self._search_site_content,
                "hubspot.get_indexed_content": self._get_indexed_content,
            }
        )
        h.update(
            {
                "hubspot.list_hubdb_tables": self._list_hubdb_tables,
                "hubspot.get_hubdb_table": self._get_hubdb_table,
                "hubspot.create_hubdb_table": self._create_hubdb_table,
                "hubspot.update_hubdb_table": self._update_hubdb_table,
                "hubspot.delete_hubdb_table": self._delete_hubdb_table,
                "hubspot.clone_hubdb_table": self._clone_hubdb_table,
                "hubspot.publish_hubdb_table": partial(
                    self._hubdb_table_action, action="draft/publish"
                ),
                "hubspot.reset_hubdb_table_draft": partial(
                    self._hubdb_table_action, action="draft/reset"
                ),
                "hubspot.unpublish_hubdb_table": partial(
                    self._hubdb_table_action, action="unpublish"
                ),
                "hubspot.delete_hubdb_table_version": self._delete_hubdb_table_version,
                "hubspot.list_hubdb_rows": self._list_hubdb_rows,
                "hubspot.get_hubdb_row": self._get_hubdb_row,
                "hubspot.create_hubdb_row": self._create_hubdb_row,
                "hubspot.update_hubdb_row": self._update_hubdb_row,
                "hubspot.replace_hubdb_row": self._replace_hubdb_row,
                "hubspot.delete_hubdb_row": self._delete_hubdb_row,
                "hubspot.clone_hubdb_row": self._clone_hubdb_row,
                "hubspot.batch_read_hubdb_rows": self._batch_read_hubdb_rows,
                "hubspot.batch_create_hubdb_rows": self._batch_create_hubdb_rows,
                "hubspot.batch_update_hubdb_rows": partial(
                    self._batch_write_hubdb_rows, action="update"
                ),
                "hubspot.batch_replace_hubdb_rows": partial(
                    self._batch_write_hubdb_rows, action="replace"
                ),
                "hubspot.batch_clone_hubdb_rows": partial(
                    self._batch_write_hubdb_rows, action="clone"
                ),
                "hubspot.batch_purge_hubdb_rows": self._batch_purge_hubdb_rows,
            }
        )
        return h

    # -- Account + token ------------------------------------------------------

    def _get_account_details(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return {"account": http.get_json(ACCOUNT_INFO_PATH, headers=headers)}

    def _get_token_info(self, params: dict, credentials: dict) -> dict:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "token introspection requires an OAuth access_token"
            )
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/oauth/v1/access-tokens/{quote(str(token), safe='')}",
            headers=headers,
        )
        # token: the bearer access token echoed back by introspection
        return {"token_info": scrub.drop(payload, ["token"])}

    def _get_private_app_api_usage(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/account-info/v3/api-usage/daily/private-apps", headers=headers
        )
        return {"usage": (payload or {}).get("results", [])}

    # -- Owners ---------------------------------------------------------------

    def _get_owner(self, params: dict, credentials: dict) -> dict:
        owner_id = _required(params, "owner_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("id_property"):
            query["idProperty"] = _one_of(
                params["id_property"], {"id", "userId"}, "id_property"
            )
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        return {
            "owner": http.get_json(
                f"/crm/v3/owners/{_seg(owner_id)}",
                params=query or None,
                headers=headers,
            )
        }

    # -- Engagements (extended) -----------------------------------------------

    def _engagement_type(self, params: dict) -> str:
        return _one_of(
            _required(params, "engagement_type"), ENGAGEMENT_TYPES, "engagement_type"
        )

    def _get_engagement(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        return {
            "engagement": self._get_object(params, credentials, etype, "engagement_id"),
            "engagement_type": etype,
        }

    def _update_engagement(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        return {
            "engagement": self._update_object(
                params, credentials, etype, "engagement_id"
            ),
            "engagement_type": etype,
        }

    def _delete_engagement(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._delete_object(params, credentials, etype, "engagement_id")
        return {**result, "engagement_type": etype}

    def _search_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._search(params, credentials, etype, "engagements")
        return {**result, "engagement_type": etype}

    # -- Object families (generic CRM objects) --------------------------------

    def _family_get(
        self, params: dict, credentials: dict, otype: str, key: str, id_field: str
    ) -> dict:
        return {key: self._get_object(params, credentials, otype, id_field)}

    def _family_create(
        self, params: dict, credentials: dict, otype: str, key: str
    ) -> dict:
        return {key: self._create_object(params, credentials, otype)}

    def _family_update(
        self, params: dict, credentials: dict, otype: str, key: str, id_field: str
    ) -> dict:
        return {key: self._update_object(params, credentials, otype, id_field)}

    def _list_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._list_objects(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    def _get_custom_record(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        return {
            "record": self._get_object(params, credentials, otype, "record_id"),
            "object_type": otype,
        }

    def _create_custom_record(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        return {
            "record": self._create_object(params, credentials, otype),
            "object_type": otype,
        }

    def _update_custom_record(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        return {
            "record": self._update_object(params, credentials, otype, "record_id"),
            "object_type": otype,
        }

    def _delete_custom_record(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._delete_object(params, credentials, otype, "record_id")
        return {**result, "object_type": otype}

    def _search_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._search(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    # -- Batch + merge + GDPR -------------------------------------------------

    def _batch_post(
        self, credentials: dict, otype: str, action: str, body: dict
    ) -> Optional[dict]:
        http, headers = self._http(credentials)
        return http.post_json(
            f"/crm/v3/objects/{_seg(otype)}/batch/{action}",
            json=body,
            headers=headers,
        )

    @staticmethod
    def _batch_result(payload: Optional[dict], key: str) -> dict:
        payload = payload or {}
        return {
            key: payload.get("results", []),
            "status": payload.get("status"),
            "errors": payload.get("errors", []),
        }

    def _batch_read(self, params: dict, credentials: dict, otype: str, key: str):
        ids = _id_list(params, "ids")
        body: dict[str, Any] = {
            "inputs": [{"id": i} for i in ids],
            "properties": _str_list(params.get("properties")),
        }
        if params.get("id_property"):
            body["idProperty"] = str(params["id_property"])
        if params.get("properties_with_history"):
            body["propertiesWithHistory"] = _str_list(params["properties_with_history"])
        payload = self._batch_post(credentials, otype, "read", body)
        return self._batch_result(payload, key)

    def _batch_create(self, params: dict, credentials: dict, otype: str, key: str):
        inputs = _inputs(params)
        for item in inputs:
            if not isinstance(item.get("properties"), dict) or not item["properties"]:
                raise ExecutionError(
                    BAD_REQUEST, "each input requires a non-empty 'properties' object"
                )
        payload = self._batch_post(credentials, otype, "create", {"inputs": inputs})
        return self._batch_result(payload, key)

    def _batch_update(self, params: dict, credentials: dict, otype: str, key: str):
        inputs = _inputs(params)
        for item in inputs:
            if not item.get("id") or not isinstance(item.get("properties"), dict):
                raise ExecutionError(
                    BAD_REQUEST, "each input requires 'id' and a 'properties' object"
                )
        if params.get("id_property"):
            inputs = [
                {**item, "idProperty": str(params["id_property"])} for item in inputs
            ]
        payload = self._batch_post(credentials, otype, "update", {"inputs": inputs})
        return self._batch_result(payload, key)

    def _batch_upsert(self, params: dict, credentials: dict, otype: str, key: str):
        id_property = str(_required(params, "id_property"))
        inputs = _inputs(params)
        for item in inputs:
            if not item.get("id") or not isinstance(item.get("properties"), dict):
                raise ExecutionError(
                    BAD_REQUEST, "each input requires 'id' and a 'properties' object"
                )
        body = {"inputs": [{**item, "idProperty": id_property} for item in inputs]}
        payload = self._batch_post(credentials, otype, "upsert", body)
        return self._batch_result(payload, key)

    def _batch_archive(self, params: dict, credentials: dict, otype: str):
        ids = _id_list(params, "ids")
        self._batch_post(
            credentials, otype, "archive", {"inputs": [{"id": i} for i in ids]}
        )
        return {"archived": True, "ids": ids}

    def _merge(self, params: dict, credentials: dict, otype: str, key: str):
        primary = str(_required(params, "primary_id"))
        merge_id = str(_required(params, "merge_id"))
        if primary == merge_id:
            raise ExecutionError(BAD_REQUEST, "primary_id and merge_id must differ")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/crm/v3/objects/{_seg(otype)}/merge",
            json={"primaryObjectId": primary, "objectIdToMerge": merge_id},
            headers=headers,
        )
        return {key: payload or {}}

    def _gdpr_delete_contact(self, params: dict, credentials: dict) -> dict:
        contact = str(_required(params, "contact_id"))
        body: dict[str, Any] = {"objectId": contact}
        if params.get("id_property"):
            body["idProperty"] = _one_of(
                params["id_property"], {"email"}, "id_property"
            )
        http, headers = self._http(credentials)
        http.post_json(
            "/crm/v3/objects/contacts/gdpr-delete", json=body, headers=headers
        )
        return {"deleted": True, "contact_id": contact}

    # -- Associations v4 ------------------------------------------------------

    @staticmethod
    def _assoc_types(params: dict) -> list[dict]:
        types = params.get("types")
        if not isinstance(types, list) or not types:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: types")
        out = []
        for t in types:
            if not isinstance(t, dict):
                raise ExecutionError(BAD_REQUEST, "each type must be an object")
            category = _one_of(
                t.get("associationCategory"),
                ASSOCIATION_CATEGORIES,
                "associationCategory",
            )
            out.append(
                {
                    "associationCategory": category,
                    "associationTypeId": _int(
                        _required(t, "associationTypeId"), "associationTypeId"
                    ),
                }
            )
        return out

    @staticmethod
    def _pair_path(params: dict) -> str:
        return (
            f"/crm/v4/associations/{_seg(_required(params, 'from_object_type'))}"
            f"/{_seg(_required(params, 'to_object_type'))}"
        )

    @staticmethod
    def _record_assoc_path(params: dict, default: bool = False) -> str:
        frm = _seg(_required(params, "from_object_type"))
        oid = _seg(_required(params, "from_object_id"))
        to = _seg(_required(params, "to_object_type"))
        mid = "/associations/default/" if default else "/associations/"
        return f"/crm/v4/objects/{frm}/{oid}{mid}{to}"

    def _list_associations(self, params: dict, credentials: dict) -> dict:
        path = self._record_assoc_path(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 500)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json(path, params=query, headers=headers)
        return {
            "associations": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _create_association(self, params: dict, credentials: dict) -> dict:
        path = self._record_assoc_path(params)
        to_id = _seg(_required(params, "to_object_id"))
        types = self._assoc_types(params)
        http, headers = self._http(credentials)
        resp = http.request("PUT", f"{path}/{to_id}", json=types, headers=headers)
        return {"association": resp.json() if resp.content else {}}

    def _create_default_association(self, params: dict, credentials: dict) -> dict:
        path = self._record_assoc_path(params, default=True)
        to_id = _seg(_required(params, "to_object_id"))
        http, headers = self._http(credentials)
        resp = http.request("PUT", f"{path}/{to_id}", headers=headers)
        payload = resp.json() if resp.content else {}
        return {
            "associations": payload.get("results", []),
            "errors": payload.get("errors", []),
        }

    def _delete_association(self, params: dict, credentials: dict) -> dict:
        path = self._record_assoc_path(params)
        to_id = _required(params, "to_object_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"{path}/{_seg(to_id)}", headers=headers)
        return {
            "deleted": True,
            "from_object_id": params["from_object_id"],
            "to_object_id": to_id,
        }

    def _assoc_batch(
        self, params: dict, credentials: dict, action: str, inputs: list
    ) -> Optional[dict]:
        path = self._pair_path(params)
        if not inputs:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: inputs")
        if len(inputs) > MAX_BATCH * 10:
            raise ExecutionError(BAD_REQUEST, "too many inputs for one batch call")
        http, headers = self._http(credentials)
        return http.post_json(
            f"{path}/batch/{action}", json={"inputs": inputs}, headers=headers
        )

    def _batch_read_associations(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "ids", limit=MAX_BATCH * 10)
        payload = self._assoc_batch(
            params, credentials, "read", [{"id": i} for i in ids]
        )
        return self._batch_result(payload, "associations")

    def _pairs(self, params: dict, with_types: bool) -> list[dict]:
        pairs = params.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: pairs")
        out = []
        for p in pairs:
            if not isinstance(p, dict):
                raise ExecutionError(BAD_REQUEST, "each pair must be an object")
            item: dict[str, Any] = {
                "from": {"id": str(_required(p, "from_id"))},
                "to": {"id": str(_required(p, "to_id"))},
            }
            if with_types:
                item["types"] = self._assoc_types(p)
            out.append(item)
        return out

    def _batch_create_associations(self, params: dict, credentials: dict) -> dict:
        payload = self._assoc_batch(
            params, credentials, "create", self._pairs(params, with_types=True)
        )
        return self._batch_result(payload, "associations")

    def _batch_create_default_associations(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._assoc_batch(
            params,
            credentials,
            "associate/default",
            self._pairs(params, with_types=False),
        )
        return self._batch_result(payload, "associations")

    def _batch_archive_associations(self, params: dict, credentials: dict) -> dict:
        pairs = self._pairs(params, with_types=False)
        inputs = [{"from": p["from"], "to": [p["to"]]} for p in pairs]
        self._assoc_batch(params, credentials, "archive", inputs)
        return {"archived": True, "count": len(inputs)}

    def _batch_archive_association_labels(
        self, params: dict, credentials: dict
    ) -> dict:
        inputs = self._pairs(params, with_types=True)
        self._assoc_batch(params, credentials, "labels/archive", inputs)
        return {"archived": True, "count": len(inputs)}

    def _list_association_labels(self, params: dict, credentials: dict) -> dict:
        path = self._pair_path(params)
        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}/labels", headers=headers)
        return {"labels": (payload or {}).get("results", [])}

    def _create_association_label(self, params: dict, credentials: dict) -> dict:
        path = self._pair_path(params)
        body: dict[str, Any] = {
            "label": str(_required(params, "label")),
            "name": str(_required(params, "name")),
        }
        if params.get("inverse_label"):
            body["inverseLabel"] = str(params["inverse_label"])
        http, headers = self._http(credentials)
        payload = http.post_json(f"{path}/labels", json=body, headers=headers)
        return {"labels": (payload or {}).get("results", [])}

    def _update_association_label(self, params: dict, credentials: dict) -> dict:
        path = self._pair_path(params)
        body: dict[str, Any] = {
            "associationTypeId": _int(
                _required(params, "association_type_id"), "association_type_id"
            ),
            "label": str(_required(params, "label")),
        }
        if params.get("inverse_label"):
            body["inverseLabel"] = str(params["inverse_label"])
        http, headers = self._http(credentials)
        http.request("PUT", f"{path}/labels", json=body, headers=headers)
        return {"updated": True, "association_type_id": body["associationTypeId"]}

    def _delete_association_label(self, params: dict, credentials: dict) -> dict:
        path = self._pair_path(params)
        type_id = _int(_required(params, "association_type_id"), "association_type_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"{path}/labels/{type_id}", headers=headers)
        return {"deleted": True, "association_type_id": type_id}

    # -- Properties + property groups -----------------------------------------

    @staticmethod
    def _props_path(params: dict) -> str:
        return f"/crm/v3/properties/{_seg(_required(params, 'object_type'))}"

    def _get_property(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "property_name")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        return {
            "property": http.get_json(
                f"{path}/{_seg(name)}", params=query or None, headers=headers
            )
        }

    @staticmethod
    def _property_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("label", "label"),
            ("type", "type"),
            ("field_type", "fieldType"),
            ("group_name", "groupName"),
            ("description", "description"),
            ("options", "options"),
            ("display_order", "displayOrder"),
            ("has_unique_value", "hasUniqueValue"),
            ("hidden", "hidden"),
            ("form_field", "formField"),
            ("calculation_formula", "calculationFormula"),
            ("external_options", "externalOptions"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        return body

    def _create_property(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        for field in ("name", "label", "type", "field_type", "group_name"):
            _required(params, field)
        http, headers = self._http(credentials)
        payload = http.post_json(
            path, json=self._property_body(params), headers=headers
        )
        return {"property": payload or {}}

    def _update_property(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "property_name")
        body = self._property_body({**params, "name": None})
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_property needs a field to change")
        http, headers = self._http(credentials)
        resp = http.request("PATCH", f"{path}/{_seg(name)}", json=body, headers=headers)
        return {"property": resp.json() if resp.content else {}}

    def _delete_property(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "property_name")
        http, headers = self._http(credentials)
        http.request("DELETE", f"{path}/{_seg(name)}", headers=headers)
        return {"deleted": True, "property_name": name}

    def _list_property_groups(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}/groups", headers=headers)
        return {"groups": (payload or {}).get("results", [])}

    def _get_property_group(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "group_name")
        http, headers = self._http(credentials)
        return {"group": http.get_json(f"{path}/groups/{_seg(name)}", headers=headers)}

    def _create_property_group(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "label": str(_required(params, "label")),
        }
        if params.get("display_order") is not None:
            body["displayOrder"] = _int(params["display_order"], "display_order")
        http, headers = self._http(credentials)
        payload = http.post_json(f"{path}/groups", json=body, headers=headers)
        return {"group": payload or {}}

    def _update_property_group(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "group_name")
        body: dict[str, Any] = {}
        if params.get("label"):
            body["label"] = str(params["label"])
        if params.get("display_order") is not None:
            body["displayOrder"] = _int(params["display_order"], "display_order")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_property_group needs label or display_order"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH", f"{path}/groups/{_seg(name)}", json=body, headers=headers
        )
        return {"group": resp.json() if resp.content else {}}

    def _delete_property_group(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        name = _required(params, "group_name")
        http, headers = self._http(credentials)
        http.request("DELETE", f"{path}/groups/{_seg(name)}", headers=headers)
        return {"deleted": True, "group_name": name}

    # -- Pipelines + stages ---------------------------------------------------

    @staticmethod
    def _deal_pipeline_write(handler):
        def run(params: dict, credentials: dict) -> dict:
            _one_of(
                _required(params, "objectType"),
                PIPELINE_WRITE_OBJECT_TYPES,
                "objectType",
            )
            return handler(params, credentials)

        return run

    @staticmethod
    def _pipeline_base(params: dict) -> str:
        object_type = _one_of(
            _required(params, "objectType"), PIPELINE_OBJECT_TYPES, "objectType"
        )
        return f"/crm/v3/pipelines/{object_type}"

    def _pipeline_path(self, params: dict) -> str:
        pid = _required(params, "pipeline_id")
        return f"{self._pipeline_base(params)}/{_seg(pid)}"

    def _stage_path(self, params: dict) -> str:
        sid = _required(params, "stage_id")
        return f"{self._pipeline_path(params)}/stages/{_seg(sid)}"

    def _get_pipeline(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        http, headers = self._http(credentials)
        return {"pipeline": http.get_json(path, headers=headers)}

    def _create_pipeline(self, params: dict, credentials: dict) -> dict:
        base = self._pipeline_base(params)
        stages = params.get("stages")
        if not isinstance(stages, list) or not stages:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: stages")
        body: dict[str, Any] = {
            "label": str(_required(params, "label")),
            "displayOrder": _int(params.get("display_order", 0), "display_order"),
            "stages": [_stage_body(s, require=True) for s in stages],
        }
        http, headers = self._http(credentials)
        return {"pipeline": http.post_json(base, json=body, headers=headers) or {}}

    def _update_pipeline(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        body: dict[str, Any] = {}
        if params.get("label"):
            body["label"] = str(params["label"])
        if params.get("display_order") is not None:
            body["displayOrder"] = _int(params["display_order"], "display_order")
        if params.get("archived") is not None:
            body["archived"] = bool(params["archived"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_pipeline needs a field to change")
        http, headers = self._http(credentials)
        resp = http.request("PATCH", path, json=body, headers=headers)
        return {"pipeline": resp.json() if resp.content else {}}

    def _delete_pipeline(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        query = {
            "validateReferencesBeforeDelete": _bool(
                params.get("validate_references", True)
            )
        }
        http, headers = self._http(credentials)
        http.request("DELETE", path, params=query, headers=headers)
        return {"deleted": True, "pipeline_id": params["pipeline_id"]}

    def _get_pipeline_audit(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}/audit", headers=headers)
        return {"audit": (payload or {}).get("results", [])}

    def _list_pipeline_stages(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}/stages", headers=headers)
        return {"stages": (payload or {}).get("results", [])}

    def _get_pipeline_stage(self, params: dict, credentials: dict) -> dict:
        path = self._stage_path(params)
        http, headers = self._http(credentials)
        return {"stage": http.get_json(path, headers=headers)}

    def _create_pipeline_stage(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        body = _stage_body(params, require=True)
        http, headers = self._http(credentials)
        payload = http.post_json(f"{path}/stages", json=body, headers=headers)
        return {"stage": payload or {}}

    def _update_pipeline_stage(self, params: dict, credentials: dict) -> dict:
        path = self._stage_path(params)
        body = _stage_body(params, require=False)
        if params.get("archived") is not None:
            body["archived"] = bool(params["archived"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_pipeline_stage needs a field to change"
            )
        http, headers = self._http(credentials)
        resp = http.request("PATCH", path, json=body, headers=headers)
        return {"stage": resp.json() if resp.content else {}}

    def _delete_pipeline_stage(self, params: dict, credentials: dict) -> dict:
        path = self._stage_path(params)
        http, headers = self._http(credentials)
        http.request("DELETE", path, headers=headers)
        return {"deleted": True, "stage_id": params["stage_id"]}

    # -- Custom object schemas ------------------------------------------------

    def _list_schemas(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        payload = http.get_json(
            "/crm/v3/schemas", params=query or None, headers=headers
        )
        return {"schemas": (payload or {}).get("results", [])}

    def _get_schema(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        http, headers = self._http(credentials)
        return {
            "schema": http.get_json(f"/crm/v3/schemas/{_seg(otype)}", headers=headers)
        }

    @staticmethod
    def _schema_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("labels", "labels"),
            ("description", "description"),
            ("primary_display_property", "primaryDisplayProperty"),
            ("secondary_display_properties", "secondaryDisplayProperties"),
            ("searchable_properties", "searchableProperties"),
            ("required_properties", "requiredProperties"),
            ("properties", "properties"),
            ("associated_objects", "associatedObjects"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        return body

    def _create_schema(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "labels", "properties", "required_properties"):
            _required(params, field)
        body = self._schema_body(params)
        body.setdefault("associatedObjects", [])
        http, headers = self._http(credentials)
        return {
            "schema": http.post_json("/crm/v3/schemas", json=body, headers=headers)
            or {}
        }

    def _update_schema(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        body = self._schema_body(
            {**params, "name": None, "properties": None, "associated_objects": None}
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_schema needs a field to change")
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH", f"/crm/v3/schemas/{_seg(otype)}", json=body, headers=headers
        )
        return {"schema": resp.json() if resp.content else {}}

    def _delete_schema(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/crm/v3/schemas/{_seg(otype)}", headers=headers)
        return {"deleted": True, "object_type": otype}

    def _create_schema_association(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        body: dict[str, Any] = {
            "fromObjectTypeId": str(_required(params, "from_object_type_id")),
            "toObjectTypeId": str(_required(params, "to_object_type_id")),
        }
        if params.get("name"):
            body["name"] = str(params["name"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/crm/v3/schemas/{_seg(otype)}/associations", json=body, headers=headers
        )
        return {"association": payload or {}}

    def _delete_schema_association(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        assoc = _required(params, "association_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/crm/v3/schemas/{_seg(otype)}/associations/{_seg(assoc)}",
            headers=headers,
        )
        return {"deleted": True, "association_id": assoc}

    # -- Lists ----------------------------------------------------------------

    @staticmethod
    def _list_path(params: dict, field: str = "list_id") -> str:
        return f"/crm/v3/lists/{_seg(_required(params, field))}"

    def _search_lists(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "count": _clamp(params.get("limit", 50), 1, 500),
            "offset": _int(params.get("offset") or 0, "offset"),
        }
        if params.get("query"):
            body["query"] = str(params["query"])
        if params.get("list_ids"):
            body["listIds"] = _str_list(params["list_ids"])
        if params.get("processing_types"):
            body["processingTypes"] = [
                _one_of(t, LIST_PROCESSING_TYPES, "processing_types")
                for t in _str_list(params["processing_types"])
            ]
        if params.get("additional_properties"):
            body["additionalProperties"] = _str_list(params["additional_properties"])
        http, headers = self._http(credentials)
        payload = http.post_json("/crm/v3/lists/search", json=body, headers=headers)
        payload = payload or {}
        return {
            "lists": payload.get("lists", []),
            "total": payload.get("total"),
            "next_offset": payload.get("offset") if payload.get("hasMore") else None,
        }

    def _get_list(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        query: dict[str, str] = {}
        if params.get("include_filters") is not None:
            query["includeFilters"] = _bool(params["include_filters"])
        http, headers = self._http(credentials)
        payload = http.get_json(path, params=query or None, headers=headers) or {}
        return {"list": payload.get("list", payload)}

    def _get_list_by_name(self, params: dict, credentials: dict) -> dict:
        otid = _seg(_required(params, "object_type_id"))
        name = _seg(_required(params, "list_name"))
        query: dict[str, str] = {}
        if params.get("include_filters") is not None:
            query["includeFilters"] = _bool(params["include_filters"])
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/crm/v3/lists/object-type-id/{otid}/name/{name}",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return {"list": payload.get("list", payload)}

    def _create_list(self, params: dict, credentials: dict) -> dict:
        processing = _one_of(
            _required(params, "processing_type"),
            LIST_PROCESSING_TYPES,
            "processing_type",
        )
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "objectTypeId": str(_required(params, "object_type_id")),
            "processingType": processing,
        }
        if params.get("filter_branch"):
            body["filterBranch"] = params["filter_branch"]
        if params.get("folder_id") is not None:
            body["listFolderId"] = _int(params["folder_id"], "folder_id")
        http, headers = self._http(credentials)
        payload = http.post_json("/crm/v3/lists", json=body, headers=headers) or {}
        return {"list": payload.get("list", payload)}

    def _update_list_name(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        query = {"listName": str(_required(params, "name"))}
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"{path}/update-list-name", params=query, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"list": payload.get("updatedList", payload)}

    def _update_list_filters(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        branch = params.get("filter_branch")
        if not isinstance(branch, dict) or not branch:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: filter_branch"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"{path}/update-list-filters",
            json={"filterBranch": branch},
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"list": payload.get("updatedList", payload)}

    def _delete_list(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        http, headers = self._http(credentials)
        http.request("DELETE", path, headers=headers)
        return {"deleted": True, "list_id": params["list_id"]}

    def _restore_list(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        http, headers = self._http(credentials)
        http.request("PUT", f"{path}/restore", headers=headers)
        return {"restored": True, "list_id": params["list_id"]}

    def _list_list_memberships(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 250)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        http, headers = self._http(credentials)
        payload = http.get_json(f"{path}/memberships", params=query, headers=headers)
        return {
            "memberships": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _membership_change(self, params: dict, credentials: dict, action: str) -> dict:
        path = self._list_path(params)
        ids = _id_list(params, "record_ids", limit=100000)
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"{path}/memberships/{action}", json=ids, headers=headers
        )
        return {"result": resp.json() if resp.content else {}}

    def _add_list_members(self, params: dict, credentials: dict) -> dict:
        return self._membership_change(params, credentials, "add")

    def _remove_list_members(self, params: dict, credentials: dict) -> dict:
        return self._membership_change(params, credentials, "remove")

    def _remove_all_list_members(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        http, headers = self._http(credentials)
        http.request("DELETE", f"{path}/memberships", headers=headers)
        return {"cleared": True, "list_id": params["list_id"]}

    def _add_list_members_from_list(self, params: dict, credentials: dict) -> dict:
        path = self._list_path(params)
        source = _seg(_required(params, "source_list_id"))
        http, headers = self._http(credentials)
        http.request("PUT", f"{path}/memberships/add-from/{source}", headers=headers)
        return {"added": True, "list_id": params["list_id"]}

    def _get_record_list_memberships(self, params: dict, credentials: dict) -> dict:
        otid = _seg(_required(params, "object_type_id"))
        rid = _seg(_required(params, "record_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/crm/v3/lists/records/{otid}/{rid}/memberships", headers=headers
        )
        return {"memberships": (payload or {}).get("results", [])}

    def _list_list_folders(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("folder_id") is not None:
            query["folderId"] = str(params["folder_id"])
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/crm/v3/lists/folders", params=query or None, headers=headers
        )
        return {"folder": (payload or {}).get("folder", payload)}

    def _create_list_folder(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        if params.get("parent_folder_id") is not None:
            body["parentFolderId"] = str(params["parent_folder_id"])
        http, headers = self._http(credentials)
        payload = http.post_json("/crm/v3/lists/folders", json=body, headers=headers)
        return {"folder": (payload or {}).get("folder", payload or {})}

    def _rename_list_folder(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "folder_id"))
        query = {"newFolderName": str(_required(params, "name"))}
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/crm/v3/lists/folders/{fid}/rename", params=query, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"folder": payload.get("folder", payload)}

    def _move_list_folder(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "folder_id"))
        parent = _seg(_required(params, "new_parent_folder_id"))
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/crm/v3/lists/folders/{fid}/move/{parent}", headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"folder": payload.get("folder", payload)}

    def _move_list(self, params: dict, credentials: dict) -> dict:
        body = {
            "listId": str(_required(params, "list_id")),
            "newFolderId": str(_required(params, "new_folder_id")),
        }
        http, headers = self._http(credentials)
        http.request(
            "PUT", "/crm/v3/lists/folders/move-list", json=body, headers=headers
        )
        return {"moved": True, "list_id": body["listId"]}

    def _delete_list_folder(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "folder_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/crm/v3/lists/folders/{_seg(fid)}", headers=headers)
        return {"deleted": True, "folder_id": fid}

    # -- Imports + exports ----------------------------------------------------

    def _list_imports(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        http, headers = self._http(credentials)
        payload = http.get_json("/crm/v3/imports", params=query, headers=headers)
        return {
            "imports": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _get_import(self, params: dict, credentials: dict) -> dict:
        iid = _seg(_required(params, "import_id"))
        http, headers = self._http(credentials)
        return {"import": http.get_json(f"/crm/v3/imports/{iid}", headers=headers)}

    def _cancel_import(self, params: dict, credentials: dict) -> dict:
        iid = _seg(_required(params, "import_id"))
        http, headers = self._http(credentials)
        payload = http.post_json(f"/crm/v3/imports/{iid}/cancel", headers=headers)
        return {"result": payload or {}}

    def _list_import_errors(self, params: dict, credentials: dict) -> dict:
        iid = _seg(_required(params, "import_id"))
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/crm/v3/imports/{iid}/errors", params=query, headers=headers
        )
        return {
            "errors": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _start_export(self, params: dict, credentials: dict) -> dict:
        export_type = _one_of(
            _required(params, "export_type"), {"VIEW", "LIST"}, "export_type"
        )
        body: dict[str, Any] = {
            "exportType": export_type,
            "exportName": str(_required(params, "export_name")),
            "format": _one_of(
                params.get("format", "CSV"), {"CSV", "XLSX", "XLS"}, "format"
            ),
            "language": str(params.get("language", "EN")),
            "objectType": str(_required(params, "object_type")),
            "objectProperties": _str_list(_required(params, "object_properties")),
        }
        if export_type == "LIST":
            body["listId"] = str(_required(params, "list_id"))
        if params.get("associated_object_types"):
            body["associatedObjectType"] = _str_list(params["associated_object_types"])
        if params.get("filter_groups"):
            body["publicCrmSearchRequest"] = {"filterGroups": params["filter_groups"]}
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/crm/v3/exports/export/async", json=body, headers=headers
        )
        return {"export": payload or {}}

    def _get_export_status(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "task_id"))
        http, headers = self._http(credentials)
        return {
            "export": http.get_json(
                f"/crm/v3/exports/export/async/tasks/{tid}/status", headers=headers
            )
        }

    # -- Conversations (extended) ---------------------------------------------

    @staticmethod
    def _thread_path(params: dict) -> str:
        tid = _seg(_required(params, "thread_id"))
        return f"/conversations/v3/conversations/threads/{tid}"

    def _update_conversation(self, params: dict, credentials: dict) -> dict:
        path = self._thread_path(params)
        body: dict[str, Any] = {}
        if params.get("status"):
            body["status"] = _one_of(params["status"], {"OPEN", "CLOSED"}, "status")
        if params.get("restore"):
            body["archived"] = False
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_conversation needs status or restore"
            )
        http, headers = self._http(credentials)
        resp = http.request("PATCH", path, json=body, headers=headers)
        return {"thread": resp.json() if resp.content else {}}

    def _archive_conversation(self, params: dict, credentials: dict) -> dict:
        path = self._thread_path(params)
        http, headers = self._http(credentials)
        http.request("DELETE", path, headers=headers)
        return {"archived": True, "thread_id": params["thread_id"]}

    def _send_conversation_message(self, params: dict, credentials: dict) -> dict:
        path = self._thread_path(params)
        msg_type = _one_of(
            params.get("type", "MESSAGE"), {"MESSAGE", "COMMENT"}, "type"
        )
        body: dict[str, Any] = {
            "type": msg_type,
            "text": str(_required(params, "text")),
        }
        if msg_type == "MESSAGE":
            body["senderActorId"] = str(_required(params, "sender_actor_id"))
            body["channelId"] = str(_required(params, "channel_id"))
            body["channelAccountId"] = str(_required(params, "channel_account_id"))
            recipients = params.get("recipients")
            if isinstance(recipients, list) and recipients:
                body["recipients"] = recipients
        elif params.get("sender_actor_id"):
            body["senderActorId"] = str(params["sender_actor_id"])
        for src, dst in (("rich_text", "richText"), ("subject", "subject")):
            if params.get(src):
                body[dst] = str(params[src])
        http, headers = self._http(credentials)
        payload = http.post_json(f"{path}/messages", json=body, headers=headers)
        return {"message": payload or {}}

    def _get_conversation_message(self, params: dict, credentials: dict) -> dict:
        path = self._thread_path(params)
        mid = _seg(_required(params, "message_id"))
        http, headers = self._http(credentials)
        return {"message": http.get_json(f"{path}/messages/{mid}", headers=headers)}

    def _get_message_original_content(self, params: dict, credentials: dict) -> dict:
        path = self._thread_path(params)
        mid = _seg(_required(params, "message_id"))
        http, headers = self._http(credentials)
        return {
            "content": http.get_json(
                f"{path}/messages/{mid}/original-content", headers=headers
            )
        }

    def _conv_list(
        self, params: dict, credentials: dict, resource: str, key: str, extra=()
    ) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        for src, dst in extra:
            if params.get(src) is not None:
                query[dst] = str(params[src])
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/conversations/v3/conversations/{resource}",
            params=query,
            headers=headers,
        )
        return {
            key: payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _conv_get(
        self, params: dict, credentials: dict, resource: str, field: str, key: str
    ) -> dict:
        rid = _seg(_required(params, field))
        http, headers = self._http(credentials)
        return {
            key: http.get_json(
                f"/conversations/v3/conversations/{resource}/{rid}", headers=headers
            )
        }

    def _list_inboxes(self, params: dict, credentials: dict) -> dict:
        return self._conv_list(params, credentials, "inboxes", "inboxes")

    def _get_inbox(self, params: dict, credentials: dict) -> dict:
        return self._conv_get(params, credentials, "inboxes", "inbox_id", "inbox")

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        return self._conv_list(params, credentials, "channels", "channels")

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        return self._conv_get(params, credentials, "channels", "channel_id", "channel")

    def _list_channel_accounts(self, params: dict, credentials: dict) -> dict:
        return self._conv_list(
            params,
            credentials,
            "channel-accounts",
            "channel_accounts",
            extra=(("channel_id", "channelId"), ("inbox_id", "inboxId")),
        )

    def _get_channel_account(self, params: dict, credentials: dict) -> dict:
        return self._conv_get(
            params,
            credentials,
            "channel-accounts",
            "channel_account_id",
            "channel_account",
        )

    def _get_actor(self, params: dict, credentials: dict) -> dict:
        return self._conv_get(params, credentials, "actors", "actor_id", "actor")

    def _batch_get_actors(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "actor_ids")
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/conversations/v3/conversations/actors/batch/read",
            json={"inputs": ids},
            headers=headers,
        )
        return self._batch_result(payload, "actors")

    # -- Users, roles, teams, business units ----------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/v3/users", params=query, headers=headers)
        return {
            "users": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        uid = _required(params, "user_id")
        query: dict[str, str] = {}
        if params.get("id_property"):
            query["idProperty"] = _one_of(
                params["id_property"], {"USER_ID", "EMAIL"}, "id_property"
            )
        http, headers = self._http(credentials)
        return {
            "user": http.get_json(
                f"/settings/v3/users/{_seg(uid)}",
                params=query or None,
                headers=headers,
            )
        }

    @staticmethod
    def _user_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        for src, dst in (
            ("first_name", "firstName"),
            ("last_name", "lastName"),
            ("role_id", "roleId"),
            ("primary_team_id", "primaryTeamId"),
            ("secondary_team_ids", "secondaryTeamIds"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        return body

    def _create_user(self, params: dict, credentials: dict) -> dict:
        body = {"email": str(_required(params, "email")), **self._user_body(params)}
        if params.get("send_welcome_email") is not None:
            body["sendWelcomeEmail"] = bool(params["send_welcome_email"])
        http, headers = self._http(credentials)
        return {
            "user": http.post_json("/settings/v3/users", json=body, headers=headers)
            or {}
        }

    def _update_user(self, params: dict, credentials: dict) -> dict:
        uid = _required(params, "user_id")
        body = self._user_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_user needs a field to change")
        query: dict[str, str] = {}
        if params.get("id_property"):
            query["idProperty"] = _one_of(
                params["id_property"], {"USER_ID", "EMAIL"}, "id_property"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/settings/v3/users/{_seg(uid)}",
            params=query or None,
            json=body,
            headers=headers,
        )
        return {"user": resp.json() if resp.content else {}}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        uid = _required(params, "user_id")
        query: dict[str, str] = {}
        if params.get("id_property"):
            query["idProperty"] = _one_of(
                params["id_property"], {"USER_ID", "EMAIL"}, "id_property"
            )
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/settings/v3/users/{_seg(uid)}",
            params=query or None,
            headers=headers,
        )
        return {"deleted": True, "user_id": uid}

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/v3/users/roles", headers=headers)
        return {"roles": (payload or {}).get("results", [])}

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/v3/users/teams", headers=headers)
        return {"teams": (payload or {}).get("results", [])}

    def _list_business_units(self, params: dict, credentials: dict) -> dict:
        uid = _seg(_required(params, "user_id"))
        query: dict[str, str] = {}
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/business-units/v3/business-units/user/{uid}",
            params=query or None,
            headers=headers,
        )
        return {"business_units": (payload or {}).get("results", [])}

    # -- Marketing: forms -----------------------------------------------------

    def _paged_get(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        extra=(),
        max_limit: int = 100,
    ) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, max_limit)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        for src, dst in extra:
            value = params.get(src)
            if value is None or value == "" or value == []:
                continue
            if isinstance(value, bool):
                query[dst] = _bool(value)
            else:
                query[dst] = _csv(value)
        http, headers = self._http(credentials)
        payload = http.get_json(path, params=query, headers=headers) or {}
        return {
            key: payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _list_forms(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/marketing/v3/forms",
            "forms",
            extra=(("archived", "archived"), ("form_types", "formTypes")),
        )

    def _get_form(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "form_id"))
        http, headers = self._http(credentials)
        return {"form": http.get_json(f"/marketing/v3/forms/{fid}", headers=headers)}

    def _create_form(self, params: dict, credentials: dict) -> dict:
        form = params.get("form")
        if not isinstance(form, dict) or not form.get("name"):
            raise ExecutionError(BAD_REQUEST, "form requires an object with a name")
        http, headers = self._http(credentials)
        payload = http.post_json("/marketing/v3/forms", json=form, headers=headers)
        return {"form": payload or {}}

    def _update_form(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "form_id"))
        changes = params.get("changes")
        if not isinstance(changes, dict) or not changes:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: changes")
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH", f"/marketing/v3/forms/{fid}", json=changes, headers=headers
        )
        return {"form": resp.json() if resp.content else {}}

    def _delete_form(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "form_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/marketing/v3/forms/{_seg(fid)}", headers=headers)
        return {"deleted": True, "form_id": fid}

    def _list_form_submissions(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "form_id"))
        return self._paged_get(
            params,
            credentials,
            f"/form-integrations/v1/submissions/forms/{fid}",
            "submissions",
            max_limit=50,
        )

    # -- Marketing: emails ----------------------------------------------------

    def _list_marketing_emails(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/marketing/v3/emails",
            "emails",
            extra=(
                ("archived", "archived"),
                ("include_stats", "includeStats"),
                ("type", "type"),
                ("is_published", "isPublished"),
            ),
        )

    def _get_marketing_email(self, params: dict, credentials: dict) -> dict:
        eid = _seg(_required(params, "email_id"))
        query: dict[str, str] = {}
        if params.get("include_stats") is not None:
            query["includeStats"] = _bool(params["include_stats"])
        http, headers = self._http(credentials)
        return {
            "email": http.get_json(
                f"/marketing/v3/emails/{eid}", params=query or None, headers=headers
            )
        }

    def _create_marketing_email(self, params: dict, credentials: dict) -> dict:
        email = params.get("email")
        if not isinstance(email, dict) or not email.get("name"):
            raise ExecutionError(BAD_REQUEST, "email requires an object with a name")
        http, headers = self._http(credentials)
        payload = http.post_json("/marketing/v3/emails", json=email, headers=headers)
        return {"email": payload or {}}

    def _update_marketing_email(self, params: dict, credentials: dict) -> dict:
        eid = _seg(_required(params, "email_id"))
        changes = params.get("changes")
        if not isinstance(changes, dict) or not changes:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: changes")
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH", f"/marketing/v3/emails/{eid}", json=changes, headers=headers
        )
        return {"email": resp.json() if resp.content else {}}

    def _clone_marketing_email(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"id": str(_required(params, "email_id"))}
        if params.get("clone_name"):
            body["cloneName"] = str(params["clone_name"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/marketing/v3/emails/clone", json=body, headers=headers
        )
        return {"email": payload or {}}

    def _delete_marketing_email(self, params: dict, credentials: dict) -> dict:
        eid = _required(params, "email_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/marketing/v3/emails/{_seg(eid)}", headers=headers)
        return {"deleted": True, "email_id": eid}

    def _send_transactional_email(self, params: dict, credentials: dict) -> dict:
        body = _single_send_body(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/marketing/v3/transactional/single-email/send",
            json=body,
            headers=headers,
        )
        return {"send": payload or {}}

    # -- Marketing: campaigns -------------------------------------------------

    def _list_campaigns(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/marketing/v3/campaigns",
            "campaigns",
            extra=(
                ("name", "name"),
                ("sort", "sort"),
                ("properties", "properties"),
            ),
        )

    def _get_campaign(self, params: dict, credentials: dict) -> dict:
        cid = _seg(_required(params, "campaign_id"))
        query: dict[str, str] = {}
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        http, headers = self._http(credentials)
        return {
            "campaign": http.get_json(
                f"/marketing/v3/campaigns/{cid}",
                params=query or None,
                headers=headers,
            )
        }

    def _create_campaign(self, params: dict, credentials: dict) -> dict:
        properties = params.get("properties")
        if not isinstance(properties, dict) or not properties.get("hs_name"):
            raise ExecutionError(
                BAD_REQUEST, "create_campaign requires properties with hs_name"
            )
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/marketing/v3/campaigns",
            json={"properties": properties},
            headers=headers,
        )
        return {"campaign": payload or {}}

    def _update_campaign(self, params: dict, credentials: dict) -> dict:
        cid = _seg(_required(params, "campaign_id"))
        properties = params.get("properties")
        if not isinstance(properties, dict) or not properties:
            raise ExecutionError(
                BAD_REQUEST, "update requires a non-empty 'properties' object"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            f"/marketing/v3/campaigns/{cid}",
            json={"properties": properties},
            headers=headers,
        )
        return {"campaign": resp.json() if resp.content else {}}

    def _delete_campaign(self, params: dict, credentials: dict) -> dict:
        cid = _required(params, "campaign_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/marketing/v3/campaigns/{_seg(cid)}", headers=headers)
        return {"deleted": True, "campaign_id": cid}

    # -- Communication preferences --------------------------------------------

    def _list_subscription_types(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/communication-preferences/v3/definitions", headers=headers
        )
        return {
            "subscription_types": (payload or {}).get("subscriptionDefinitions", [])
        }

    def _get_subscription_status(self, params: dict, credentials: dict) -> dict:
        email = _seg(_required(params, "email"))
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/communication-preferences/v3/status/email/{email}",
                headers=headers,
            )
            or {}
        )
        return {
            "recipient": payload.get("recipient"),
            "subscriptions": payload.get("subscriptionStatuses", []),
        }

    def _subscription_change(self, params: dict, credentials: dict, action: str):
        body: dict[str, Any] = {
            "emailAddress": str(_required(params, "email")),
            "subscriptionId": str(_required(params, "subscription_id")),
        }
        if params.get("legal_basis"):
            body["legalBasis"] = _one_of(
                params["legal_basis"], LEGAL_BASES, "legal_basis"
            )
        if params.get("legal_basis_explanation"):
            body["legalBasisExplanation"] = str(params["legal_basis_explanation"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/communication-preferences/v3/{action}", json=body, headers=headers
        )
        return {"subscription": payload or {}}

    def _subscribe_contact(self, params: dict, credentials: dict) -> dict:
        return self._subscription_change(params, credentials, "subscribe")

    def _unsubscribe_contact(self, params: dict, credentials: dict) -> dict:
        return self._subscription_change(params, credentials, "unsubscribe")

    # -- Automation: workflows + sequences ------------------------------------

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(params, credentials, "/automation/v4/flows", "workflows")

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "workflow_id"))
        http, headers = self._http(credentials)
        return {
            "workflow": http.get_json(f"/automation/v4/flows/{fid}", headers=headers)
        }

    def _delete_workflow(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/automation/v4/flows/{_seg(fid)}", headers=headers)
        return {"deleted": True, "workflow_id": fid}

    def _list_sequences(self, params: dict, credentials: dict) -> dict:
        _required(params, "user_id")
        return self._paged_get(
            params,
            credentials,
            "/automation/v4/sequences",
            "sequences",
            extra=(("user_id", "userId"), ("name", "name")),
        )

    def _get_sequence(self, params: dict, credentials: dict) -> dict:
        sid = _seg(_required(params, "sequence_id"))
        query = {"userId": str(_required(params, "user_id"))}
        http, headers = self._http(credentials)
        return {
            "sequence": http.get_json(
                f"/automation/v4/sequences/{sid}", params=query, headers=headers
            )
        }

    def _enroll_in_sequence(self, params: dict, credentials: dict) -> dict:
        query = {"userId": str(_required(params, "user_id"))}
        body: dict[str, Any] = {
            "contactId": str(_required(params, "contact_id")),
            "sequenceId": str(_required(params, "sequence_id")),
            "senderEmail": str(_required(params, "sender_email")),
        }
        if params.get("sender_alias_address"):
            body["senderAliasAddress"] = str(params["sender_alias_address"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/automation/v4/sequences/enrollments",
            params=query,
            json=body,
            headers=headers,
        )
        return {"enrollment": payload or {}}

    def _get_sequence_enrollment(self, params: dict, credentials: dict) -> dict:
        cid = _seg(_required(params, "contact_id"))
        http, headers = self._http(credentials)
        return {
            "enrollment": http.get_json(
                f"/automation/v4/sequences/enrollments/contact/{cid}",
                headers=headers,
            )
        }

    # -- Files ----------------------------------------------------------------

    def _search_files(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/files/v3/files/search",
            "files",
            extra=(
                ("name", "name"),
                ("path", "path"),
                ("extension", "extension"),
                ("type", "type"),
                ("parent_folder_ids", "parentFolderIds"),
                ("sort", "sort"),
            ),
        )

    def _get_file(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "file_id"))
        http, headers = self._http(credentials)
        return {"file": http.get_json(f"/files/v3/files/{fid}", headers=headers)}

    def _get_file_signed_url(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "file_id"))
        query: dict[str, str] = {}
        if params.get("expiration_seconds") is not None:
            query["expirationSeconds"] = str(
                _clamp(params["expiration_seconds"], 1, 86400, "expiration_seconds")
            )
        if params.get("size"):
            query["size"] = _one_of(params["size"], FILE_THUMB_SIZES, "size")
        http, headers = self._http(credentials)
        return {
            "signed_url": http.get_json(
                f"/files/v3/files/{fid}/signed-url",
                params=query or None,
                headers=headers,
            )
        }

    def _import_file_from_url(self, params: dict, credentials: dict) -> dict:
        url = str(_required(params, "url"))
        if not url.startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "url must be an https URL")
        body: dict[str, Any] = {
            "url": url,
            "access": _one_of(
                params.get("access", "PRIVATE"), FILE_ACCESS_LEVELS, "access"
            ),
        }
        for src, dst in (
            ("name", "name"),
            ("folder_id", "folderId"),
            ("folder_path", "folderPath"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        if params.get("overwrite") is not None:
            body["overwrite"] = bool(params["overwrite"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/files/v3/files/import-from-url/async", json=body, headers=headers
        )
        return {"task": payload or {}}

    def _get_file_import_status(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "task_id"))
        http, headers = self._http(credentials)
        return {
            "task": http.get_json(
                f"/files/v3/files/import-from-url/async/tasks/{tid}/status",
                headers=headers,
            )
        }

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "file_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/files/v3/files/{_seg(fid)}", headers=headers)
        return {"deleted": True, "file_id": fid}

    def _search_file_folders(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/files/v3/folders/search",
            "folders",
            extra=(
                ("name", "name"),
                ("path", "path"),
                ("parent_folder_ids", "parentFolderIds"),
            ),
        )

    def _create_file_folder(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        if params.get("parent_folder_id"):
            body["parentFolderId"] = str(params["parent_folder_id"])
        http, headers = self._http(credentials)
        payload = http.post_json("/files/v3/folders", json=body, headers=headers)
        return {"folder": payload or {}}

    def _delete_file_folder(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "folder_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/files/v3/folders/{_seg(fid)}", headers=headers)
        return {"deleted": True, "folder_id": fid}

    # -- Meetings scheduler ---------------------------------------------------

    def _list_meeting_links(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/scheduler/v3/meetings/meeting-links",
            "meeting_links",
            extra=(
                ("name", "name"),
                ("organizer_user_id", "organizerUserId"),
                ("type", "type"),
            ),
        )

    # -- CMS content ----------------------------------------------------------

    def _cms_handlers(self) -> dict:
        h: dict = {}
        for noun, (base, singular, body_field, features) in CMS_FAMILIES.items():
            id_field = f"{singular}_id"
            ctx = {"base": base, "key": singular, "id_field": id_field}
            h[f"hubspot.list_{noun}"] = partial(self._cms_list, base=base, key=noun)
            h[f"hubspot.get_{singular}"] = partial(self._cms_get, **ctx)
            if "write" in features:
                h[f"hubspot.create_{singular}"] = partial(
                    self._cms_create, base=base, key=singular, body_field=body_field
                )
                h[f"hubspot.update_{singular}"] = partial(
                    self._cms_update, suffix="", **ctx
                )
                h[f"hubspot.delete_{singular}"] = partial(
                    self._cms_delete, base=base, id_field=id_field
                )
                for action in ("read", "create", "update"):
                    h[f"hubspot.batch_{action}_{noun}"] = partial(
                        self._cms_batch, base=base, key=noun, action=action
                    )
                h[f"hubspot.batch_archive_{noun}"] = partial(
                    self._cms_batch_archive, base=base
                )
            if "language" in features:
                lang = {"base": base, "id_field": id_field}
                h[f"hubspot.attach_{singular}_to_language_group"] = partial(
                    self._cms_attach_language, **lang
                )
                h[f"hubspot.detach_{singular}_from_language_group"] = partial(
                    self._cms_language_op, action="detach-from-lang-group", **lang
                )
                h[f"hubspot.set_{singular}_primary_language"] = partial(
                    self._cms_language_op, action="set-new-lang-primary", **lang
                )
                h[f"hubspot.create_{singular}_language_variation"] = partial(
                    self._cms_language_variation, **ctx
                )
                h[f"hubspot.update_{singular}_languages"] = partial(
                    self._cms_update_languages, base=base
                )
            if "draft" in features:
                h[f"hubspot.get_{singular}_draft"] = partial(self._cms_get_draft, **ctx)
                h[f"hubspot.update_{singular}_draft"] = partial(
                    self._cms_update, suffix="/draft", **ctx
                )
                h[f"hubspot.publish_{singular}_draft"] = partial(
                    self._cms_draft_action, action="push-live", flag="published", **ctx
                )
                h[f"hubspot.reset_{singular}_draft"] = partial(
                    self._cms_draft_action, action="reset", flag="reset", **ctx
                )
            if "revisions" in features:
                h[f"hubspot.list_{singular}_revisions"] = partial(
                    self._cms_list_revisions, base=base, id_field=id_field
                )
                h[f"hubspot.get_{singular}_revision"] = partial(
                    self._cms_revision, action="", **ctx
                )
            if "restore" in features:
                h[f"hubspot.restore_{singular}_revision"] = partial(
                    self._cms_revision, action="restore", **ctx
                )
            if "restore_to_draft" in features:
                h[f"hubspot.restore_{singular}_revision_to_draft"] = partial(
                    self._cms_revision, action="restore-to-draft", **ctx
                )
            if "clone" in features:
                h[f"hubspot.clone_{singular}"] = partial(self._cms_clone, **ctx)
            if "schedule" in features:
                h[f"hubspot.schedule_{singular}"] = partial(self._cms_schedule, **ctx)
            if "ab_test" in features:
                h[f"hubspot.create_{singular}_ab_variation"] = partial(
                    self._cms_ab_variation, **ctx
                )
                h[f"hubspot.end_{singular}_ab_test"] = partial(
                    self._cms_ab_action,
                    base=base,
                    action="end",
                    other=("winner_id", "winnerId"),
                )
                h[f"hubspot.rerun_{singular}_ab_test"] = partial(
                    self._cms_ab_action,
                    base=base,
                    action="rerun",
                    other=("variation_id", "variationId"),
                )
        return h

    @staticmethod
    def _cms_path(params: dict, base: str, id_field: str) -> str:
        return f"{base}/{_seg(_required(params, id_field))}"

    @staticmethod
    def _cms_fields_query(params: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        if params.get("properties"):
            query["property"] = _csv(params["properties"])
        return query

    def _cms_list(self, params: dict, credentials: dict, base: str, key: str):
        return self._paged_get(
            params,
            credentials,
            base,
            key,
            extra=(
                ("sort", "sort"),
                ("created_after", "createdAfter"),
                ("created_before", "createdBefore"),
                ("updated_after", "updatedAfter"),
                ("updated_before", "updatedBefore"),
                ("archived", "archived"),
                ("properties", "property"),
            ),
        )

    def _cms_get(self, params, credentials, base: str, key: str, id_field: str):
        path = self._cms_path(params, base, id_field)
        query = self._cms_fields_query(params)
        return {key: self._call(credentials, "GET", path, query=query)}

    def _cms_create(self, params, credentials, base: str, key: str, body_field: str):
        body = _required(params, body_field)
        if not isinstance(body, dict):
            raise ExecutionError(BAD_REQUEST, f"{body_field} must be an object")
        return {key: self._call(credentials, "POST", base, body=body)}

    def _cms_update(
        self, params, credentials, base: str, key: str, id_field: str, suffix: str
    ):
        changes = _required(params, "changes")
        if not isinstance(changes, dict):
            raise ExecutionError(BAD_REQUEST, "changes must be an object")
        path = f"{self._cms_path(params, base, id_field)}{suffix}"
        return {key: self._call(credentials, "PATCH", path, body=changes)}

    def _cms_delete(self, params, credentials, base: str, id_field: str):
        self._call(credentials, "DELETE", self._cms_path(params, base, id_field))
        return {"deleted": True, id_field: params[id_field]}

    def _cms_batch(self, params, credentials, base: str, key: str, action: str):
        query = None
        if action == "read":
            inputs: list = _id_list(params, "ids")
            if params.get("archived") is not None:
                query = {"archived": _bool(params["archived"])}
        else:
            inputs = _inputs(params)
            if action == "update" and not all(i.get("id") for i in inputs):
                raise ExecutionError(BAD_REQUEST, "each input requires 'id'")
        payload = self._call(
            credentials,
            "POST",
            f"{base}/batch/{action}",
            query=query,
            body={"inputs": inputs},
        )
        return self._batch_result(payload, key)

    def _cms_batch_archive(self, params, credentials, base: str):
        ids = _id_list(params, "ids")
        self._call(credentials, "POST", f"{base}/batch/archive", body={"inputs": ids})
        return {"archived": True, "ids": ids}

    def _cms_attach_language(self, params, credentials, base: str, id_field: str):
        body = {
            "id": str(_required(params, id_field)),
            "primaryId": str(_required(params, "primary_id")),
            "language": str(_required(params, "language")),
        }
        if params.get("primary_language"):
            body["primaryLanguage"] = str(params["primary_language"])
        path = f"{base}/multi-language/attach-to-lang-group"
        return {"result": self._call(credentials, "POST", path, body=body)}

    def _cms_language_op(self, params, credentials, base: str, id_field: str, action):
        method = "PUT" if action == "set-new-lang-primary" else "POST"
        body = {"id": str(_required(params, id_field))}
        path = f"{base}/multi-language/{action}"
        return {"result": self._call(credentials, method, path, body=body)}

    def _cms_language_variation(
        self, params, credentials, base: str, key: str, id_field: str
    ):
        body: dict[str, Any] = {"id": str(_required(params, id_field))}
        for src, dst in (
            ("language", "language"),
            ("primary_language", "primaryLanguage"),
            ("name", "name"),
            ("slug", "slug"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        if params.get("use_published") is not None:
            body["usePublished"] = bool(params["use_published"])
        if key == "blog_author":
            author = _required(params, "author")
            if not isinstance(author, dict):
                raise ExecutionError(BAD_REQUEST, "author must be an object")
            body["blogAuthor"] = author
        if key == "blog_tag":
            body["name"] = str(_required(params, "name"))
        path = f"{base}/multi-language/create-language-variation"
        return {key: self._call(credentials, "POST", path, body=body)}

    def _cms_update_languages(self, params, credentials, base: str):
        languages = _required(params, "languages")
        if not isinstance(languages, dict):
            raise ExecutionError(BAD_REQUEST, "languages must be an object")
        body = {
            "primaryId": str(_required(params, "primary_id")),
            "languages": {str(k): str(v) for k, v in languages.items()},
        }
        path = f"{base}/multi-language/update-languages"
        return {"result": self._call(credentials, "POST", path, body=body)}

    def _cms_get_draft(self, params, credentials, base: str, key: str, id_field: str):
        path = f"{self._cms_path(params, base, id_field)}/draft"
        return {key: self._call(credentials, "GET", path)}

    def _cms_draft_action(
        self, params, credentials, base, key, id_field, action: str, flag: str
    ):
        path = f"{self._cms_path(params, base, id_field)}/draft/{action}"
        self._call(credentials, "POST", path)
        return {flag: True, id_field: params[id_field]}

    def _cms_list_revisions(self, params, credentials, base: str, id_field: str):
        return self._paged_get(
            params,
            credentials,
            f"{self._cms_path(params, base, id_field)}/revisions",
            "revisions",
            extra=(("before", "before"),),
        )

    def _cms_revision(self, params, credentials, base, key, id_field, action: str):
        rid = _seg(_required(params, "revision_id"))
        path = f"{self._cms_path(params, base, id_field)}/revisions/{rid}"
        if not action:
            return {"revision": self._call(credentials, "GET", path)}
        return {key: self._call(credentials, "POST", f"{path}/{action}")}

    def _cms_clone(self, params, credentials, base: str, key: str, id_field: str):
        body = {"id": str(_required(params, id_field))}
        if params.get("clone_name"):
            body["cloneName"] = str(params["clone_name"])
        return {key: self._call(credentials, "POST", f"{base}/clone", body=body)}

    def _cms_schedule(self, params, credentials, base: str, key: str, id_field: str):
        body = {
            "id": str(_required(params, id_field)),
            "publishDate": str(_required(params, "publish_date")),
        }
        self._call(credentials, "POST", f"{base}/schedule", body=body)
        return {
            "scheduled": True,
            id_field: body["id"],
            "publish_date": body["publishDate"],
        }

    def _cms_ab_variation(self, params, credentials, base, key: str, id_field: str):
        body = {
            "contentId": str(_required(params, id_field)),
            "variationName": str(_required(params, "variation_name")),
        }
        path = f"{base}/ab-test/create-variation"
        return {key: self._call(credentials, "POST", path, body=body)}

    def _cms_ab_action(self, params, credentials, base: str, action: str, other):
        src, dst = other
        body = {
            "abTestId": str(_required(params, "ab_test_id")),
            dst: str(_required(params, src)),
        }
        path = f"{base}/ab-test/{action}"
        return {"result": self._call(credentials, "POST", path, body=body)}

    # -- HubDB ----------------------------------------------------------------

    _HUBDB = "/cms/v3/hubdb/tables"

    def _hubdb_table_path(self, params: dict) -> str:
        return f"{self._HUBDB}/{_seg(_required(params, 'table'))}"

    def _hubdb_row_path(self, params: dict) -> str:
        rid = _seg(_required(params, "row_id"))
        return f"{self._hubdb_table_path(params)}/rows/{rid}"

    @staticmethod
    def _foreign_ids_query(params: dict) -> Optional[dict]:
        if params.get("include_foreign_ids") is None:
            return None
        return {"includeForeignIds": _bool(params["include_foreign_ids"])}

    @staticmethod
    def _hubdb_row_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("values") is not None:
            if not isinstance(params["values"], dict):
                raise ExecutionError(BAD_REQUEST, "values must be an object")
            body["values"] = params["values"]
        for src, dst in (("name", "name"), ("path", "path")):
            if params.get(src):
                body[dst] = str(params[src])
        for src, dst in (
            ("child_table_id", "childTableId"),
            ("display_index", "displayIndex"),
        ):
            if params.get(src) is not None:
                body[dst] = _int(params[src], src)
        return body

    def _list_hubdb_tables(self, params: dict, credentials: dict) -> dict:
        path = f"{self._HUBDB}/draft" if params.get("draft") else self._HUBDB
        return self._paged_get(
            params,
            credentials,
            path,
            "tables",
            extra=(
                ("sort", "sort"),
                ("created_after", "createdAfter"),
                ("created_before", "createdBefore"),
                ("updated_after", "updatedAfter"),
                ("updated_before", "updatedBefore"),
                ("archived", "archived"),
                ("content_type", "contentType"),
            ),
        )

    def _get_hubdb_table(self, params: dict, credentials: dict) -> dict:
        path = self._hubdb_table_path(params)
        if params.get("draft"):
            path += "/draft"
        query = self._foreign_ids_query(params) or {}
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        return {"table": self._call(credentials, "GET", path, query=query)}

    def _create_hubdb_table(self, params: dict, credentials: dict) -> dict:
        definition = _required(params, "definition")
        if not isinstance(definition, dict):
            raise ExecutionError(BAD_REQUEST, "definition must be an object")
        return {"table": self._call(credentials, "POST", self._HUBDB, body=definition)}

    def _update_hubdb_table(self, params: dict, credentials: dict) -> dict:
        changes = _required(params, "changes")
        if not isinstance(changes, dict):
            raise ExecutionError(BAD_REQUEST, "changes must be an object")
        path = f"{self._hubdb_table_path(params)}/draft"
        query = self._foreign_ids_query(params)
        payload = self._call(credentials, "PATCH", path, query=query, body=changes)
        return {"table": payload}

    def _delete_hubdb_table(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._hubdb_table_path(params))
        return {"deleted": True, "table": params["table"]}

    def _clone_hubdb_table(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "copyRows": bool(params.get("copy_rows", False)),
            "isHubspotDefined": False,
        }
        for src, dst in (("new_name", "newName"), ("new_label", "newLabel")):
            if params.get(src):
                body[dst] = str(params[src])
        path = f"{self._hubdb_table_path(params)}/draft/clone"
        return {"table": self._call(credentials, "POST", path, body=body)}

    def _hubdb_table_action(self, params: dict, credentials: dict, action: str):
        path = f"{self._hubdb_table_path(params)}/{action}"
        query = self._foreign_ids_query(params)
        return {"table": self._call(credentials, "POST", path, query=query)}

    def _delete_hubdb_table_version(self, params: dict, credentials: dict) -> dict:
        vid = _seg(_required(params, "version_id"))
        path = f"{self._hubdb_table_path(params)}/versions/{vid}"
        self._call(credentials, "DELETE", path)
        return {"deleted": True, "version_id": params["version_id"]}

    def _list_hubdb_rows(self, params: dict, credentials: dict) -> dict:
        path = f"{self._hubdb_table_path(params)}/rows"
        if params.get("draft"):
            path += "/draft"
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 1000)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        if params.get("archived") is not None:
            query["archived"] = _bool(params["archived"])
        filters = params.get("filters") or {}
        if not isinstance(filters, dict):
            raise ExecutionError(BAD_REQUEST, "filters must be an object")
        for name, value in filters.items():
            if not HUBDB_FILTER_KEY.fullmatch(str(name)) or name in query:
                raise ExecutionError(BAD_REQUEST, f"invalid HubDB filter: {name!r}")
            query[str(name)] = _csv(value)
        payload = self._call(credentials, "GET", path, query=query)
        return {
            "rows": payload.get("results", []),
            "total": payload.get("total"),
            "next_after": self._next_after(payload),
        }

    def _get_hubdb_row(self, params: dict, credentials: dict) -> dict:
        path = self._hubdb_row_path(params)
        if params.get("draft"):
            path += "/draft"
        query = None
        if params.get("archived") is not None:
            query = {"archived": _bool(params["archived"])}
        return {"row": self._call(credentials, "GET", path, query=query)}

    def _create_hubdb_row(self, params: dict, credentials: dict) -> dict:
        _required(params, "values")
        path = f"{self._hubdb_table_path(params)}/rows"
        body = self._hubdb_row_body(params)
        return {"row": self._call(credentials, "POST", path, body=body)}

    def _update_hubdb_row(self, params: dict, credentials: dict) -> dict:
        body = self._hubdb_row_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "pass at least one row field to change")
        path = f"{self._hubdb_row_path(params)}/draft"
        return {"row": self._call(credentials, "PATCH", path, body=body)}

    def _replace_hubdb_row(self, params: dict, credentials: dict) -> dict:
        _required(params, "values")
        path = f"{self._hubdb_row_path(params)}/draft"
        body = self._hubdb_row_body(params)
        return {"row": self._call(credentials, "PUT", path, body=body)}

    def _delete_hubdb_row(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", f"{self._hubdb_row_path(params)}/draft")
        return {"deleted": True, "row_id": params["row_id"]}

    def _clone_hubdb_row(self, params: dict, credentials: dict) -> dict:
        path = f"{self._hubdb_row_path(params)}/draft/clone"
        query = {"name": str(params["name"])} if params.get("name") else None
        return {"row": self._call(credentials, "POST", path, query=query)}

    def _hubdb_rows_batch(self, params, credentials, action: str, inputs: list):
        draft = "/draft" if action != "read" or params.get("draft") else ""
        path = f"{self._hubdb_table_path(params)}/rows{draft}/batch/{action}"
        payload = self._call(credentials, "POST", path, body={"inputs": inputs})
        return self._batch_result(payload, "rows")

    def _batch_read_hubdb_rows(self, params: dict, credentials: dict) -> dict:
        return self._hubdb_rows_batch(
            params, credentials, "read", _id_list(params, "ids")
        )

    def _batch_create_hubdb_rows(self, params: dict, credentials: dict) -> dict:
        inputs = _inputs(params)
        if not all(isinstance(i.get("values"), dict) for i in inputs):
            raise ExecutionError(BAD_REQUEST, "each input requires a 'values' object")
        return self._hubdb_rows_batch(params, credentials, "create", inputs)

    def _batch_write_hubdb_rows(self, params, credentials, action: str) -> dict:
        inputs = _inputs(params)
        if not all(i.get("id") for i in inputs):
            raise ExecutionError(BAD_REQUEST, "each input requires 'id'")
        return self._hubdb_rows_batch(params, credentials, action, inputs)

    def _batch_purge_hubdb_rows(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "ids")
        path = f"{self._hubdb_table_path(params)}/rows/draft/batch/purge"
        self._call(credentials, "POST", path, body={"inputs": ids})
        return {"deleted": True, "ids": ids}

    # -- Website: redirects, domains, audit, site search ----------------------

    _REDIRECT_FIELDS = (
        ("route_prefix", "routePrefix"),
        ("destination", "destination"),
    )
    _REDIRECT_FLAGS = (
        ("is_only_after_not_found", "isOnlyAfterNotFound"),
        ("is_match_full_url", "isMatchFullUrl"),
        ("is_match_query_string", "isMatchQueryString"),
        ("is_pattern", "isPattern"),
        ("is_protocol_agnostic", "isProtocolAgnostic"),
        ("is_trailing_slash_optional", "isTrailingSlashOptional"),
    )

    def _redirect_body(self, params: dict) -> dict:
        body: dict[str, Any] = {}
        for src, dst in self._REDIRECT_FIELDS:
            if params.get(src):
                body[dst] = str(params[src])
        for src, dst in self._REDIRECT_FLAGS:
            if params.get(src) is not None:
                body[dst] = bool(params[src])
        if params.get("redirect_style") is not None:
            style = _int(params["redirect_style"], "redirect_style")
            body["redirectStyle"] = _one_of(style, REDIRECT_STYLES, "redirect_style")
        if params.get("precedence") is not None:
            body["precedence"] = _int(params["precedence"], "precedence")
        return body

    @staticmethod
    def _redirect_path(params: dict) -> str:
        rid = _seg(_required(params, "url_redirect_id"))
        return f"/cms/v3/url-redirects/{rid}"

    def _list_url_redirects(self, params: dict, credentials: dict) -> dict:
        return self._cms_list(
            params, credentials, base="/cms/url-redirects/v3", key="url_redirects"
        )

    def _get_url_redirect(self, params: dict, credentials: dict) -> dict:
        path = self._redirect_path(params)
        return {"url_redirect": self._call(credentials, "GET", path)}

    def _create_url_redirect(self, params: dict, credentials: dict) -> dict:
        for field in ("route_prefix", "destination", "redirect_style"):
            _required(params, field)
        body = self._redirect_body(params)
        payload = self._call(credentials, "POST", "/cms/url-redirects/v3", body=body)
        return {"url_redirect": payload}

    def _update_url_redirect(self, params: dict, credentials: dict) -> dict:
        path = self._redirect_path(params)
        body = self._redirect_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "pass at least one field to change")
        body["id"] = str(params["url_redirect_id"])
        return {"url_redirect": self._call(credentials, "PATCH", path, body=body)}

    def _delete_url_redirect(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._redirect_path(params))
        return {"deleted": True, "url_redirect_id": params["url_redirect_id"]}

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        return self._cms_list(
            params, credentials, base="/cms/v3/domains", key="domains"
        )

    def _get_domain(self, params: dict, credentials: dict) -> dict:
        did = _seg(_required(params, "domain_id"))
        return {"domain": self._call(credentials, "GET", f"/cms/v3/domains/{did}")}

    @staticmethod
    def _multi_query(params: dict, fields) -> dict:
        query: dict[str, Any] = {}
        for src, dst in fields:
            value = params.get(src)
            if value is None or value == "" or value == []:
                continue
            if isinstance(value, bool):
                query[dst] = _bool(value)
            elif isinstance(value, list):
                query[dst] = [str(v) for v in value]
            else:
                query[dst] = str(value)
        return query

    def _list_content_audit_logs(self, params: dict, credentials: dict) -> dict:
        query = self._multi_query(
            params,
            (
                ("after", "after"),
                ("before", "before"),
                ("event_types", "eventType"),
                ("object_types", "objectType"),
                ("object_ids", "objectId"),
                ("user_ids", "userId"),
                ("sort", "sort"),
            ),
        )
        query["limit"] = str(_clamp(params.get("limit", 50), 1, 100))
        payload = self._call(credentials, "GET", "/cms/audit-logs/v3", query=query)
        return {
            "audit_logs": payload.get("results", []),
            "next_after": self._next_after(payload),
        }

    def _search_site_content(self, params: dict, credentials: dict) -> dict:
        _required(params, "query")
        if params.get("length"):
            _one_of(params["length"], {"SHORT", "LONG"}, "length")
        query = self._multi_query(
            params,
            (
                ("query", "q"),
                ("offset", "offset"),
                ("content_types", "type"),
                ("language", "language"),
                ("domains", "domain"),
                ("path_prefixes", "pathPrefix"),
                ("properties", "property"),
                ("blog_ids", "groupId"),
                ("table_id", "tableId"),
                ("hubdb_query", "hubdbQuery"),
                ("match_prefix", "matchPrefix"),
                ("autocomplete", "autocomplete"),
                ("length", "length"),
                ("popularity_boost", "popularityBoost"),
                ("boost_limit", "boostLimit"),
                ("boost_recent", "boostRecent"),
                ("analytics", "analytics"),
            ),
        )
        query["limit"] = str(_clamp(params.get("limit", 10), 1, 100))
        payload = self._call(
            credentials, "GET", "/cms/site-search/v3/search", query=query
        )
        return {
            "results": payload.get("results", []),
            "total": payload.get("total"),
            "offset": payload.get("offset"),
        }

    def _get_indexed_content(self, params: dict, credentials: dict) -> dict:
        cid = _seg(_required(params, "content_id"))
        query = None
        if params.get("content_type"):
            query = {"type": str(params["content_type"])}
        path = f"/cms/v3/site-search/indexed-data/{cid}"
        return {"indexed": self._call(credentials, "GET", path, query=query)}

    # -- Marketing events by external ID --------------------------------------

    _MEV = "/marketing/v3/marketing-events"

    @staticmethod
    def _ext_ids(params: dict) -> tuple[str, str]:
        ext = _seg(_required(params, "external_event_id"))
        acct = str(_required(params, "external_account_id"))
        return ext, acct

    def _ext_event_call(self, params, credentials, method: str, body=None):
        ext, acct = self._ext_ids(params)
        return self._call(
            credentials,
            method,
            f"{self._MEV}/events/{ext}",
            query={"externalAccountId": acct},
            body=body,
        )

    def _get_external_marketing_event(self, params: dict, credentials: dict) -> dict:
        return {"marketing_event": self._ext_event_call(params, credentials, "GET")}

    def _upsert_external_marketing_event(self, params: dict, credentials: dict) -> dict:
        ext, acct = self._ext_ids(params)
        _required(params, "event_name")
        _required(params, "event_organizer")
        body = self._event_fields(params)
        body["externalAccountId"] = acct
        body["externalEventId"] = str(params["external_event_id"])
        payload = self._call(credentials, "PUT", f"{self._MEV}/events/{ext}", body=body)
        return {"marketing_event": payload}

    def _update_external_marketing_event(self, params: dict, credentials: dict) -> dict:
        body = self._event_fields(params)
        if len(body) == 1 and not body["customProperties"]:
            raise ExecutionError(BAD_REQUEST, "pass at least one field to change")
        payload = self._ext_event_call(params, credentials, "PATCH", body)
        return {"marketing_event": payload}

    def _delete_external_marketing_event(self, params: dict, credentials: dict) -> dict:
        self._ext_event_call(params, credentials, "DELETE")
        return {"deleted": True, "external_event_id": params["external_event_id"]}

    def _mev_batch(self, credentials, path: str, inputs: list, key: str) -> dict:
        payload = self._call(credentials, "POST", path, body={"inputs": inputs})
        return self._batch_result(payload, key)

    @staticmethod
    def _require_input_keys(inputs: list, keys: tuple) -> None:
        for item in inputs:
            missing = [k for k in keys if item.get(k) in (None, "")]
            if missing:
                raise ExecutionError(
                    BAD_REQUEST, f"each input requires {', '.join(missing)}"
                )

    def _batch_upsert_marketing_events(self, params: dict, credentials: dict) -> dict:
        inputs = _inputs(params)
        self._require_input_keys(
            inputs, ("externalAccountId", "externalEventId", "eventName")
        )
        return self._mev_batch(
            credentials, f"{self._MEV}/events/upsert", inputs, "marketing_events"
        )

    def _batch_update_marketing_events(self, params: dict, credentials: dict) -> dict:
        inputs = _inputs(params)
        self._require_input_keys(inputs, ("objectId",))
        return self._mev_batch(
            credentials, f"{self._MEV}/batch/update", inputs, "marketing_events"
        )

    def _batch_archive_marketing_events(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "ids")
        body = {"inputs": [{"objectId": i} for i in ids]}
        self._call(credentials, "POST", f"{self._MEV}/batch/archive", body=body)
        return {"archived": True, "ids": ids}

    def _batch_delete_external_marketing_events(
        self, params: dict, credentials: dict
    ) -> dict:
        inputs = _inputs(params)
        self._require_input_keys(
            inputs, ("appId", "externalAccountId", "externalEventId")
        )
        self._call(
            credentials, "POST", f"{self._MEV}/events/delete", body={"inputs": inputs}
        )
        return {"deleted": True, "count": len(inputs)}

    def _ext_attendance(self, params, credentials, suffix: str, inputs: list):
        ext, acct = self._ext_ids(params)
        state = _one_of(_required(params, "state"), ATTENDANCE_STATES, "state")
        if params.get("interaction_date_time"):
            inputs = [
                {
                    **i,
                    "interactionDateTime": _int(
                        params["interaction_date_time"], "interaction_date_time"
                    ),
                }
                for i in inputs
            ]
        payload = self._call(
            credentials,
            "POST",
            f"{self._MEV}/attendance/{ext}/{state}/{suffix}",
            query={"externalAccountId": acct},
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "attendees")

    def _record_external_marketing_event_attendance(
        self, params: dict, credentials: dict
    ) -> dict:
        ids = _id_list(params, "contact_ids")
        return self._ext_attendance(
            params,
            credentials,
            "create",
            [{"vid": _int(i, "contact_ids")} for i in ids],
        )

    def _record_external_marketing_event_attendance_by_email(
        self, params: dict, credentials: dict
    ) -> dict:
        emails = _id_list(params, "emails")
        return self._ext_attendance(
            params, credentials, "email-create", [{"email": e} for e in emails]
        )

    def _ext_lists_path(self, params: dict) -> str:
        ext, _ = self._ext_ids(params)
        acct = _seg(params["external_account_id"])
        return f"{self._MEV}/associations/{acct}/{ext}/lists"

    def _list_external_marketing_event_lists(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._call(credentials, "GET", self._ext_lists_path(params))
        return {"lists": payload.get("results", [])}

    def _add_external_marketing_event_list(
        self, params: dict, credentials: dict
    ) -> dict:
        lid = _seg(_required(params, "list_id"))
        self._call(credentials, "PUT", f"{self._ext_lists_path(params)}/{lid}")
        return {"added": True, "list_id": params["list_id"]}

    def _remove_external_marketing_event_list(
        self, params: dict, credentials: dict
    ) -> dict:
        lid = _seg(_required(params, "list_id"))
        self._call(credentials, "DELETE", f"{self._ext_lists_path(params)}/{lid}")
        return {"removed": True, "list_id": params["list_id"]}

    def _ext_participations_path(self, params: dict) -> str:
        ext, _ = self._ext_ids(params)
        acct = _seg(params["external_account_id"])
        return f"{self._MEV}/participations/{acct}/{ext}"

    def _get_external_marketing_event_participation(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._ext_participations_path(params)
        return {"participation": self._call(credentials, "GET", path)}

    def _list_external_marketing_event_participations(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._paged_get(
            params,
            credentials,
            f"{self._ext_participations_path(params)}/breakdown",
            "participations",
            extra=self._participation_extra(params),
        )

    # -- Files by path + async folder updates ---------------------------------

    def _get_file_by_path(self, params: dict, credentials: dict) -> dict:
        path = _seg_path(_required(params, "path"))
        query = None
        if params.get("properties"):
            query = {"properties": _str_list(params["properties"])}
        payload = self._call(
            credentials, "GET", f"/files/v3/files/stat/{path}", query=query
        )
        return {"file": payload.get("file"), "folder": payload.get("folder")}

    def _get_file_folder_by_path(self, params: dict, credentials: dict) -> dict:
        path = _seg_path(_required(params, "folder_path"))
        return {"folder": self._call(credentials, "GET", f"/files/v3/folders/{path}")}

    def _delete_file_folder_by_path(self, params: dict, credentials: dict) -> dict:
        path = _seg_path(_required(params, "folder_path"))
        self._call(credentials, "DELETE", f"/files/v3/folders/{path}")
        return {"deleted": True, "folder_path": params["folder_path"]}

    def _update_file_folder_async(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"id": str(_required(params, "folder_id"))}
        if params.get("name"):
            body["name"] = str(params["name"])
        if params.get("parent_folder_id") is not None:
            body["parentFolderId"] = _int(
                params["parent_folder_id"], "parent_folder_id"
            )
        if len(body) == 1:
            raise ExecutionError(BAD_REQUEST, "pass name or parent_folder_id")
        payload = self._call(
            credentials, "POST", "/files/v3/folders/update/async", body=body
        )
        return {"task": payload}

    def _get_file_folder_update_status(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "task_id"))
        path = f"/files/v3/folders/update/async/tasks/{tid}/status"
        return {"task": self._call(credentials, "GET", path)}

    # -- Lists, conversations, pipelines, schemas (extended) -----------------

    def _get_lists_by_ids(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "list_ids")
        query: dict[str, Any] = {"listIds": ids}
        if params.get("include_filters") is not None:
            query["includeFilters"] = _bool(params["include_filters"])
        payload = self._call(credentials, "GET", "/crm/v3/lists", query=query)
        return {"lists": payload.get("lists", [])}

    def _get_list_id_for_legacy_id(self, params: dict, credentials: dict) -> dict:
        query = {"legacyListId": str(_required(params, "legacy_list_id"))}
        payload = self._call(credentials, "GET", "/crm/v3/lists/idmapping", query=query)
        return {"mapping": payload}

    def _batch_get_list_ids_for_legacy_ids(
        self, params: dict, credentials: dict
    ) -> dict:
        ids = _id_list(params, "legacy_list_ids", limit=10000)
        payload = self._call(credentials, "POST", "/crm/v3/lists/idmapping", body=ids)
        return {
            "mappings": payload.get("legacyListIdsToIdsMapping", []),
            "missing": payload.get("missingLegacyListIds", []),
        }

    def _batch_read_record_list_memberships(
        self, params: dict, credentials: dict
    ) -> dict:
        records = params.get("records")
        if not isinstance(records, list) or not records:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: records")
        if len(records) > MAX_BATCH:
            raise ExecutionError(
                BAD_REQUEST, f"records accepts at most {MAX_BATCH} items"
            )
        inputs = []
        for item in records:
            if (
                not isinstance(item, dict)
                or not item.get("objectTypeId")
                or not item.get("recordId")
            ):
                raise ExecutionError(
                    BAD_REQUEST, "each record requires objectTypeId and recordId"
                )
            inputs.append(
                {
                    "objectTypeId": str(item["objectTypeId"]),
                    "recordId": str(item["recordId"]),
                }
            )
        payload = self._call(
            credentials,
            "POST",
            "/crm/v3/lists/records/memberships/batch/read",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "memberships")

    def _update_list_members(self, params: dict, credentials: dict) -> dict:
        add = _str_list(params.get("add_record_ids"))
        remove = _str_list(params.get("remove_record_ids"))
        if not add and not remove:
            raise ExecutionError(
                BAD_REQUEST, "pass add_record_ids, remove_record_ids, or both"
            )
        path = f"{self._list_path(params)}/memberships/add-and-remove"
        body = {"recordIdsToAdd": add, "recordIdsToRemove": remove}
        return {"result": self._call(credentials, "PUT", path, body=body)}

    def _list_list_memberships_by_join_order(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._paged_get(
            params,
            credentials,
            f"{self._list_path(params)}/memberships/join-order",
            "memberships",
            extra=(("before", "before"),),
            max_limit=250,
        )

    def _get_list_conversion(self, params: dict, credentials: dict) -> dict:
        path = f"{self._list_path(params)}/schedule-conversion"
        return {"conversion": self._call(credentials, "GET", path)}

    def _schedule_list_conversion(self, params: dict, credentials: dict) -> dict:
        kind = _one_of(
            _required(params, "conversion_type"),
            {"CONVERSION_DATE", "INACTIVITY"},
            "conversion_type",
        )
        body: dict[str, Any] = {"conversionType": kind}
        if kind == "CONVERSION_DATE":
            raw = str(_required(params, "date"))
            match = ISO_DATE.fullmatch(raw)
            if not match:
                raise ExecutionError(BAD_REQUEST, "date must be YYYY-MM-DD")
            year, month, day = (int(g) for g in match.groups())
            body.update({"year": year, "month": month, "day": day})
        else:
            body["offset"] = _int(_required(params, "offset"), "offset")
            body["timeUnit"] = _one_of(
                _required(params, "time_unit"), {"DAY", "WEEK", "MONTH"}, "time_unit"
            )
        path = f"{self._list_path(params)}/schedule-conversion"
        return {"conversion": self._call(credentials, "PUT", path, body=body)}

    def _cancel_list_conversion(self, params: dict, credentials: dict) -> dict:
        self._call(
            credentials, "DELETE", f"{self._list_path(params)}/schedule-conversion"
        )
        return {"cancelled": True, "list_id": params["list_id"]}

    def _get_list_size_history(self, params: dict, credentials: dict) -> dict:
        query = {}
        for src, dst in (("start_date", "startDate"), ("end_date", "endDate")):
            if params.get(src):
                query[dst] = str(params[src])
        path = f"{self._list_path(params)}/size-and-edits-history/between"
        return {"history": self._call(credentials, "GET", path, query=query)}

    @staticmethod
    def _assignee_path(params: dict) -> str:
        tid = _seg(_required(params, "thread_id"))
        return f"/conversations/conversations/v3/threads/{tid}/assignee"

    def _assign_conversation(self, params: dict, credentials: dict) -> dict:
        body = {"actorId": str(_required(params, "actor_id"))}
        payload = self._call(credentials, "PUT", self._assignee_path(params), body=body)
        return {"thread": payload}

    def _unassign_conversation(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._assignee_path(params))
        return {"unassigned": True, "thread_id": params["thread_id"]}

    def _get_export(self, params: dict, credentials: dict) -> dict:
        eid = _seg(_required(params, "export_id"))
        return {
            "export": self._call(credentials, "GET", f"/crm/v3/exports/export/{eid}")
        }

    def _replace_form(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "form_id"))
        form = params.get("form")
        if not isinstance(form, dict) or not form.get("name"):
            raise ExecutionError(BAD_REQUEST, "form requires an object with a name")
        payload = self._call(
            credentials, "PUT", f"/marketing/v3/forms/{fid}", body=form
        )
        return {"form": payload}

    def _replace_pipeline(self, params: dict, credentials: dict) -> dict:
        path = self._pipeline_path(params)
        stages = params.get("stages")
        if not isinstance(stages, list) or not stages:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: stages")
        body: dict[str, Any] = {
            "label": str(_required(params, "label")),
            "displayOrder": _int(params.get("display_order", 0), "display_order"),
            "stages": [_stage_body(s, require=True) for s in stages],
        }
        query = {}
        for src, dst in (
            ("validate_references", "validateReferencesBeforeDelete"),
            ("validate_stage_usage", "validateDealStageUsagesBeforeDelete"),
        ):
            if params.get(src) is not None:
                query[dst] = _bool(params[src])
        payload = self._call(credentials, "PUT", path, query=query, body=body)
        return {"pipeline": payload}

    def _replace_pipeline_stage(self, params: dict, credentials: dict) -> dict:
        path = self._stage_path(params)
        body = _stage_body(params, require=True)
        return {"stage": self._call(credentials, "PUT", path, body=body)}

    def _get_pipeline_stage_audit(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", f"{self._stage_path(params)}/audit")
        return {"audit": payload.get("results", [])}

    def _batch_read_schemas(self, params: dict, credentials: dict) -> dict:
        body = {
            "inputs": _id_list(params, "object_types"),
            "includePropertyDefinitions": bool(params.get("include_properties", True)),
            "includeAssociationDefinitions": bool(
                params.get("include_associations", True)
            ),
            "includeAuditMetadata": bool(params.get("include_audit_metadata", False)),
        }
        payload = self._call(
            credentials, "POST", "/crm-object-schemas/v3/schemas/batch/read", body=body
        )
        return {"schemas": payload.get("results", [])}

    # -- Shared request helper ------------------------------------------------

    def _call(
        self,
        credentials: dict,
        method: str,
        path: str,
        query: Optional[dict] = None,
        body: Any = None,
    ) -> Any:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Batch: engagements + custom records ----------------------------------

    def _batch_read_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._batch_read(params, credentials, etype, "engagements")
        return {**result, "engagement_type": etype}

    def _batch_create_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._batch_create(params, credentials, etype, "engagements")
        return {**result, "engagement_type": etype}

    def _batch_update_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._batch_update(params, credentials, etype, "engagements")
        return {**result, "engagement_type": etype}

    def _batch_upsert_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._batch_upsert(params, credentials, etype, "engagements")
        return {**result, "engagement_type": etype}

    def _batch_archive_engagements(self, params: dict, credentials: dict) -> dict:
        etype = self._engagement_type(params)
        result = self._batch_archive(params, credentials, etype)
        return {**result, "engagement_type": etype}

    def _batch_read_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._batch_read(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    def _batch_create_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._batch_create(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    def _batch_update_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._batch_update(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    def _batch_upsert_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._batch_upsert(params, credentials, otype, "records")
        return {**result, "object_type": otype}

    def _batch_archive_custom_records(self, params: dict, credentials: dict) -> dict:
        otype = _required(params, "object_type")
        result = self._batch_archive(params, credentials, otype)
        return {**result, "object_type": otype}

    # -- Property batches + validations ---------------------------------------

    def _batch_read_properties(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        names = _id_list(params, "names")
        body: dict[str, Any] = {
            "inputs": [{"name": n} for n in names],
            "archived": bool(params.get("archived", False)),
        }
        if params.get("data_sensitivity"):
            body["dataSensitivity"] = _one_of(
                params["data_sensitivity"],
                {"non_sensitive", "sensitive", "highly_sensitive"},
                "data_sensitivity",
            )
        payload = self._call(credentials, "POST", f"{path}/batch/read", body=body)
        return self._batch_result(payload, "properties")

    def _batch_create_properties(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        inputs = _inputs(params)
        for item in inputs:
            for field in ("name", "label", "type", "fieldType", "groupName"):
                if not item.get(field):
                    raise ExecutionError(BAD_REQUEST, f"each input requires '{field}'")
        payload = self._call(
            credentials, "POST", f"{path}/batch/create", body={"inputs": inputs}
        )
        return self._batch_result(payload, "properties")

    def _batch_archive_properties(self, params: dict, credentials: dict) -> dict:
        path = self._props_path(params)
        names = _id_list(params, "names")
        self._call(
            credentials,
            "POST",
            f"{path}/batch/archive",
            body={"inputs": [{"name": n} for n in names]},
        )
        return {"archived": True, "names": names}

    @staticmethod
    def _validation_path(params: dict) -> str:
        return (
            f"/crm/v3/property-validations/{_seg(_required(params, 'object_type_id'))}"
        )

    def _list_property_validations(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", self._validation_path(params))
        return {"validations": payload.get("results", [])}

    def _get_property_validation(self, params: dict, credentials: dict) -> dict:
        path = f"{self._validation_path(params)}/{_seg(_required(params, 'property_name'))}"
        if params.get("rule_type"):
            rule = _one_of(params["rule_type"], PROPERTY_RULE_TYPES, "rule_type")
            payload = self._call(credentials, "GET", f"{path}/rule-type/{rule}")
            return {"validations": [payload]}
        payload = self._call(credentials, "GET", path)
        return {"validations": payload.get("results", [])}

    def _update_property_validation(self, params: dict, credentials: dict) -> dict:
        path = f"{self._validation_path(params)}/{_seg(_required(params, 'property_name'))}"
        rule = _one_of(_required(params, "rule_type"), PROPERTY_RULE_TYPES, "rule_type")
        args = params.get("rule_arguments")
        if not isinstance(args, list):
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: rule_arguments"
            )
        body: dict[str, Any] = {"ruleArguments": [str(a) for a in args]}
        if params.get("should_apply_normalization") is not None:
            body["shouldApplyNormalization"] = bool(
                params["should_apply_normalization"]
            )
        self._call(credentials, "PUT", f"{path}/rule-type/{rule}", body=body)
        return {"updated": True, "rule_type": rule}

    # -- Association limits + CRM limits --------------------------------------

    def _assoc_limit_inputs(self, params: dict, with_max: bool) -> list[dict]:
        out = []
        for item in _inputs(params):
            entry: dict[str, Any] = {
                "category": _one_of(
                    item.get("category"), ASSOCIATION_CATEGORIES, "category"
                ),
                "typeId": _int(_required(item, "type_id"), "type_id"),
            }
            if with_max:
                entry["maxToObjectIds"] = _int(
                    _required(item, "max_to_object_ids"), "max_to_object_ids"
                )
            out.append(entry)
        return out

    @staticmethod
    def _assoc_config_path(params: dict) -> str:
        return (
            "/crm/v4/associations/definitions/configurations/"
            f"{_seg(_required(params, 'from_object_type'))}/"
            f"{_seg(_required(params, 'to_object_type'))}"
        )

    def _list_association_limits(self, params: dict, credentials: dict) -> dict:
        has_from = bool(params.get("from_object_type"))
        if has_from != bool(params.get("to_object_type")):
            raise ExecutionError(
                BAD_REQUEST, "pass both from_object_type and to_object_type, or neither"
            )
        path = (
            self._assoc_config_path(params)
            if has_from
            else "/crm/v4/associations/definitions/configurations/all"
        )
        payload = self._call(credentials, "GET", path)
        return {"limits": payload.get("results", [])}

    def _set_association_limits(self, params: dict, credentials: dict) -> dict:
        path = self._assoc_config_path(params)
        body = {"inputs": self._assoc_limit_inputs(params, with_max=True)}
        payload = self._call(credentials, "POST", f"{path}/batch/create", body=body)
        return self._batch_result(payload, "limits")

    def _update_association_limits(self, params: dict, credentials: dict) -> dict:
        path = self._assoc_config_path(params)
        body = {"inputs": self._assoc_limit_inputs(params, with_max=True)}
        payload = self._call(credentials, "POST", f"{path}/batch/update", body=body)
        return self._batch_result(payload, "limits")

    def _delete_association_limits(self, params: dict, credentials: dict) -> dict:
        path = self._assoc_config_path(params)
        inputs = self._assoc_limit_inputs(params, with_max=False)
        self._call(credentials, "POST", f"{path}/batch/purge", body={"inputs": inputs})
        return {"deleted": True, "count": len(inputs)}

    def _get_crm_limits(self, params: dict, credentials: dict) -> dict:
        kind = _required(params, "limit_type")
        frm = params.get("from_object_type_id")
        to = params.get("to_object_type_id")
        query: dict[str, str] = {}
        if kind == "association_records":
            if to and not frm:
                raise ExecutionError(
                    BAD_REQUEST, "to_object_type_id requires from_object_type_id"
                )
            base = "/crm/v3/limits/associations/records"
            if frm and to:
                path = f"{base}/{_seg(frm)}/{_seg(to)}"
            elif frm:
                path = f"{base}/{_seg(frm)}/to"
            else:
                path = f"{base}/from"
        else:
            kinds = {*CRM_LIMIT_PATHS, "association_records"}
            path = CRM_LIMIT_PATHS[_one_of(kind, kinds, "limit_type")]
            if kind == "association_labels":
                if frm:
                    query["fromObjectTypeId"] = str(frm)
                if to:
                    query["toObjectTypeId"] = str(to)
        return {"limits": self._call(credentials, "GET", path, query=query)}

    def _get_object_library_enablement(self, params: dict, credentials: dict) -> dict:
        path = "/crm/v3/object-library/enablement"
        if params.get("object_type_id"):
            path = f"{path}/{_seg(params['object_type_id'])}"
        return {"enablement": self._call(credentials, "GET", path)}

    # -- Deal splits, tax rates, subscription lifecycle -----------------------

    def _batch_read_deal_splits(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "deal_ids")
        payload = self._call(
            credentials,
            "POST",
            "/crm/v3/objects/deals/splits/batch/read",
            body={"inputs": [{"id": i} for i in ids]},
        )
        return self._batch_result(payload, "deal_splits")

    def _batch_upsert_deal_splits(self, params: dict, credentials: dict) -> dict:
        inputs = []
        for item in _inputs(params):
            splits = item.get("splits")
            if not item.get("deal_id") or not isinstance(splits, list) or not splits:
                raise ExecutionError(
                    BAD_REQUEST, "each input requires 'deal_id' and a 'splits' list"
                )
            entries = [
                {
                    "ownerId": _int(_required(sp, "owner_id"), "owner_id"),
                    "percentage": _float(_required(sp, "percentage"), "percentage"),
                }
                for sp in splits
            ]
            if abs(sum(e["percentage"] for e in entries) - 1.0) > 1e-8:
                raise ExecutionError(
                    BAD_REQUEST, "split percentages for each deal must sum to 1.0"
                )
            inputs.append({"id": str(item["deal_id"]), "splits": entries})
        payload = self._call(
            credentials,
            "POST",
            "/crm/v3/objects/deals/splits/batch/upsert",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "deal_splits")

    def _list_tax_rates(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/tax-rates/v1/tax-rates",
            "tax_rates",
            extra=(("active", "active"),),
        )

    def _get_tax_rate(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "tax_rate_id"))
        return {
            "tax_rate": self._call(credentials, "GET", f"/tax-rates/v1/tax-rates/{tid}")
        }

    @staticmethod
    def _lifecycle_path(params: dict, action: str) -> str:
        sid = _seg(_required(params, "commerce_subscription_id"))
        return f"/payments-subscriptions/v1/subscriptions/crm/{sid}/{action}"

    def _cancel_commerce_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._lifecycle_path(params, "cancel")
        return {"result": self._call(credentials, "POST", path)}

    def _pause_commerce_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._lifecycle_path(params, "pause")
        body: dict[str, Any] = {}
        if params.get("pause_reason"):
            body["pauseReason"] = str(params["pause_reason"])
        return {"result": self._call(credentials, "POST", path, body=body)}

    def _unpause_commerce_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._lifecycle_path(params, "unpause")
        body = {
            "proposedNextBillingDate": _int(
                _required(params, "proposed_next_billing_date"),
                "proposed_next_billing_date",
            )
        }
        return {"result": self._call(credentials, "POST", path, body=body)}

    # -- Workflows (extended) -------------------------------------------------

    def _create_workflow(self, params: dict, credentials: dict) -> dict:
        flow = params.get("workflow")
        if not isinstance(flow, dict) or not flow.get("type"):
            raise ExecutionError(BAD_REQUEST, "workflow requires an object with a type")
        payload = self._call(credentials, "POST", "/automation/v4/flows", body=flow)
        return {"workflow": payload}

    def _update_workflow(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "workflow_id"))
        flow = params.get("workflow")
        if not isinstance(flow, dict) or not flow.get("revisionId"):
            raise ExecutionError(
                BAD_REQUEST, "workflow requires an object with the current revisionId"
            )
        payload = self._call(
            credentials, "PUT", f"/automation/v4/flows/{fid}", body=flow
        )
        return {"workflow": payload}

    def _batch_read_workflows(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "workflow_ids")
        payload = self._call(
            credentials,
            "POST",
            "/automation/v4/flows/batch/read",
            body={"inputs": [{"flowId": i, "type": "FLOW_ID"} for i in ids]},
        )
        return self._batch_result(payload, "workflows")

    def _batch_read_workflow_id_mappings(self, params: dict, credentials: dict) -> dict:
        legacy = _str_list(params.get("legacy_workflow_ids"))
        flows = _str_list(params.get("workflow_ids"))
        inputs = [{"workflowId": i, "type": "WORKFLOW_ID"} for i in legacy]
        inputs += [{"flowId": i, "type": "FLOW_ID"} for i in flows]
        if not inputs:
            raise ExecutionError(
                BAD_REQUEST, "pass legacy_workflow_ids or workflow_ids"
            )
        if len(inputs) > MAX_BATCH:
            raise ExecutionError(BAD_REQUEST, f"at most {MAX_BATCH} IDs per call")
        payload = self._call(
            credentials,
            "POST",
            "/automation/v4/workflow-id-mappings/batch/read",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "mappings")

    def _list_workflow_email_campaigns(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/automation/v4/flows/email-campaigns",
            "email_campaigns",
            extra=(("workflow_id", "flowId"), ("before", "before")),
        )

    def _get_workflow_performance(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "workflow_id"))
        query = {
            "bucketType": _one_of(
                _required(params, "bucket_type"), WORKFLOW_BUCKETS, "bucket_type"
            ),
            "start": str(_int(_required(params, "start"), "start")),
            "end": str(_int(_required(params, "end"), "end")),
        }
        if params.get("first_day"):
            query["firstDay"] = _one_of(params["first_day"], WEEKDAYS, "first_day")
        payload = self._call(
            credentials, "GET", f"/automation/v4/flows/performance/{fid}", query=query
        )
        return {"performance": payload.get("results", [])}

    # -- Marketing email lifecycle + statistics -------------------------------

    def _email_path(self, params: dict) -> str:
        return f"/marketing/v3/emails/{_seg(_required(params, 'email_id'))}"

    def _publish_marketing_email(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "POST", f"{self._email_path(params)}/publish")
        return {"published": True, "email_id": params["email_id"]}

    def _unpublish_marketing_email(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "POST", f"{self._email_path(params)}/unpublish")
        return {"unpublished": True, "email_id": params["email_id"]}

    def _get_marketing_email_draft(self, params: dict, credentials: dict) -> dict:
        path = f"{self._email_path(params)}/draft"
        return {"email": self._call(credentials, "GET", path)}

    def _update_marketing_email_draft(self, params: dict, credentials: dict) -> dict:
        path = f"{self._email_path(params)}/draft"
        changes = params.get("changes")
        if not isinstance(changes, dict) or not changes:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: changes")
        return {"email": self._call(credentials, "PATCH", path, body=changes)}

    def _reset_marketing_email_draft(self, params: dict, credentials: dict) -> dict:
        path = f"{self._email_path(params)}/draft/reset"
        return {"email": self._call(credentials, "POST", path)}

    def _list_marketing_email_revisions(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            f"{self._email_path(params)}/revisions",
            "revisions",
            extra=(("before", "before"),),
        )

    def _revision_path(self, params: dict) -> str:
        rid = _seg(_required(params, "revision_id"))
        return f"{self._email_path(params)}/revisions/{rid}"

    def _get_marketing_email_revision(self, params: dict, credentials: dict) -> dict:
        return {"revision": self._call(credentials, "GET", self._revision_path(params))}

    def _restore_marketing_email_revision(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._revision_path(params)}/restore"
        return {"email": self._call(credentials, "POST", path)}

    def _restore_marketing_email_revision_to_draft(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._revision_path(params)}/restore-to-draft"
        return {"email": self._call(credentials, "POST", path)}

    def _create_marketing_email_ab_variation(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            "contentId": str(_required(params, "email_id")),
            "variationName": str(_required(params, "variation_name")),
        }
        payload = self._call(
            credentials,
            "POST",
            "/marketing/v3/emails/ab-test/create-variation",
            body=body,
        )
        return {"email": payload}

    def _get_marketing_email_ab_variation(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._email_path(params)}/ab-test/get-variation"
        return {"email": self._call(credentials, "GET", path)}

    @staticmethod
    def _stats_query(params: dict) -> dict:
        query: dict[str, Any] = {
            "startTimestamp": str(_required(params, "start_timestamp")),
            "endTimestamp": str(_required(params, "end_timestamp")),
        }
        if params.get("email_ids"):
            query["emailIds"] = _str_list(params["email_ids"])
        return query

    def _get_marketing_email_statistics(self, params: dict, credentials: dict) -> dict:
        query = self._stats_query(params)
        if params.get("property"):
            query["property"] = str(params["property"])
        payload = self._call(
            credentials, "GET", "/marketing/v3/emails/statistics/list", query=query
        )
        return {"statistics": payload}

    def _get_marketing_email_histogram(self, params: dict, credentials: dict) -> dict:
        query = self._stats_query(params)
        query["interval"] = _one_of(
            _required(params, "interval"), EMAIL_STAT_INTERVALS, "interval"
        )
        payload = self._call(
            credentials, "GET", "/marketing/v3/emails/statistics/histogram", query=query
        )
        return {"histogram": payload.get("results", [])}

    def _send_marketing_email(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "POST",
            "/marketing/v4/email/single-send",
            body=_single_send_body(params),
        )
        return {"send": payload}

    # -- Campaigns (extended) -------------------------------------------------

    def _campaign_path(self, params: dict) -> str:
        return f"/marketing/v3/campaigns/{_seg(_required(params, 'campaign_id'))}"

    @staticmethod
    def _date_range(params: dict) -> dict:
        query: dict[str, str] = {}
        for src, dst in (("start_date", "startDate"), ("end_date", "endDate")):
            if params.get(src):
                query[dst] = str(params[src])
        return query

    def _batch_read_campaigns(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "campaign_ids", limit=50)
        query = self._date_range(params)
        if params.get("properties"):
            query["properties"] = _csv(params["properties"])
        payload = self._call(
            credentials,
            "POST",
            "/marketing/v3/campaigns/batch/read",
            query=query,
            body={"inputs": [{"id": i} for i in ids]},
        )
        return self._batch_result(payload, "campaigns")

    def _batch_create_campaigns(self, params: dict, credentials: dict) -> dict:
        inputs = _inputs(params)
        for item in inputs:
            if not isinstance(item.get("properties"), dict) or not item[
                "properties"
            ].get("hs_name"):
                raise ExecutionError(
                    BAD_REQUEST, "each input requires properties with hs_name"
                )
        payload = self._call(
            credentials,
            "POST",
            "/marketing/v3/campaigns/batch/create",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "campaigns")

    def _batch_update_campaigns(self, params: dict, credentials: dict) -> dict:
        inputs = _inputs(params)
        for item in inputs:
            if not item.get("id") or not isinstance(item.get("properties"), dict):
                raise ExecutionError(
                    BAD_REQUEST, "each input requires 'id' and a 'properties' object"
                )
        payload = self._call(
            credentials,
            "POST",
            "/marketing/v3/campaigns/batch/update",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "campaigns")

    def _batch_archive_campaigns(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "campaign_ids", limit=50)
        self._call(
            credentials,
            "POST",
            "/marketing/v3/campaigns/batch/archive",
            body={"inputs": [{"id": i} for i in ids]},
        )
        return {"archived": True, "ids": ids}

    @staticmethod
    def _asset_type(params: dict) -> str:
        value = str(_required(params, "asset_type"))
        if not value.replace("_", "").isalpha() or not value.isupper():
            raise ExecutionError(
                BAD_REQUEST, "asset_type must be an uppercase type such as BLOG_POST"
            )
        return value

    def _list_campaign_assets(self, params: dict, credentials: dict) -> dict:
        path = f"{self._campaign_path(params)}/assets/{self._asset_type(params)}"
        return self._paged_get(
            params,
            credentials,
            path,
            "assets",
            extra=(("start_date", "startDate"), ("end_date", "endDate")),
        )

    def _asset_link_path(self, params: dict) -> str:
        aid = _seg(_required(params, "asset_id"))
        return f"{self._campaign_path(params)}/assets/{self._asset_type(params)}/{aid}"

    def _add_campaign_asset(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "PUT", self._asset_link_path(params))
        return {"added": True, "asset_id": params["asset_id"]}

    def _remove_campaign_asset(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._asset_link_path(params))
        return {"removed": True, "asset_id": params["asset_id"]}

    def _get_campaign_budget(self, params: dict, credentials: dict) -> dict:
        path = f"{self._campaign_path(params)}/budget/totals"
        return {"budget": self._call(credentials, "GET", path)}

    @staticmethod
    def _money_item_body(params: dict) -> dict:
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "amount": _float(_required(params, "amount"), "amount"),
            "order": _int(params.get("order", 0), "order"),
        }
        if params.get("description"):
            body["description"] = str(params["description"])
        return body

    def _money_item(self, params, credentials, kind, method, id_field=None):
        path = f"{self._campaign_path(params)}/{kind}"
        if id_field:
            path = f"{path}/{_seg(_required(params, id_field))}"
        body = self._money_item_body(params) if method in ("POST", "PUT") else None
        return self._call(credentials, method, path, body=body)

    def _create_campaign_budget_item(self, params: dict, credentials: dict) -> dict:
        return {"budget_item": self._money_item(params, credentials, "budget", "POST")}

    def _get_campaign_budget_item(self, params: dict, credentials: dict) -> dict:
        item = self._money_item(params, credentials, "budget", "GET", "budget_item_id")
        return {"budget_item": item}

    def _update_campaign_budget_item(self, params: dict, credentials: dict) -> dict:
        item = self._money_item(params, credentials, "budget", "PUT", "budget_item_id")
        return {"budget_item": item}

    def _delete_campaign_budget_item(self, params: dict, credentials: dict) -> dict:
        self._money_item(params, credentials, "budget", "DELETE", "budget_item_id")
        return {"deleted": True, "budget_item_id": params["budget_item_id"]}

    def _create_campaign_spend_item(self, params: dict, credentials: dict) -> dict:
        return {"spend_item": self._money_item(params, credentials, "spend", "POST")}

    def _get_campaign_spend_item(self, params: dict, credentials: dict) -> dict:
        item = self._money_item(params, credentials, "spend", "GET", "spend_item_id")
        return {"spend_item": item}

    def _update_campaign_spend_item(self, params: dict, credentials: dict) -> dict:
        item = self._money_item(params, credentials, "spend", "PUT", "spend_item_id")
        return {"spend_item": item}

    def _delete_campaign_spend_item(self, params: dict, credentials: dict) -> dict:
        self._money_item(params, credentials, "spend", "DELETE", "spend_item_id")
        return {"deleted": True, "spend_item_id": params["spend_item_id"]}

    def _get_campaign_metrics(self, params: dict, credentials: dict) -> dict:
        path = f"{self._campaign_path(params)}/reports/metrics"
        payload = self._call(credentials, "GET", path, query=self._date_range(params))
        return {"metrics": payload}

    def _get_campaign_revenue(self, params: dict, credentials: dict) -> dict:
        path = f"{self._campaign_path(params)}/reports/revenue"
        query = self._date_range(params)
        if params.get("attribution_model"):
            query["attributionModel"] = _one_of(
                params["attribution_model"], ATTRIBUTION_MODELS, "attribution_model"
            )
        return {"revenue": self._call(credentials, "GET", path, query=query)}

    def _list_campaign_contacts(self, params: dict, credentials: dict) -> dict:
        ctype = _one_of(
            _required(params, "contact_type"), CAMPAIGN_CONTACT_TYPES, "contact_type"
        )
        return self._paged_get(
            params,
            credentials,
            f"{self._campaign_path(params)}/reports/contacts/{ctype}",
            "contacts",
            extra=(("start_date", "startDate"), ("end_date", "endDate")),
        )

    # -- Marketing events -----------------------------------------------------

    @staticmethod
    def _event_path(params: dict) -> str:
        eid = _seg(_required(params, "marketing_event_id"))
        return f"/marketing/v3/marketing-events/{eid}"

    @staticmethod
    def _event_fields(params: dict) -> dict:
        body: dict[str, Any] = {}
        for src, dst in (
            ("event_name", "eventName"),
            ("event_organizer", "eventOrganizer"),
            ("event_type", "eventType"),
            ("event_url", "eventUrl"),
            ("event_description", "eventDescription"),
            ("start_date_time", "startDateTime"),
            ("end_date_time", "endDateTime"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        for src, dst in (
            ("event_cancelled", "eventCancelled"),
            ("event_completed", "eventCompleted"),
        ):
            if params.get(src) is not None:
                body[dst] = bool(params[src])
        props = params.get("custom_properties") or {}
        if not isinstance(props, dict):
            raise ExecutionError(BAD_REQUEST, "custom_properties must be an object")
        body["customProperties"] = [
            {"name": str(k), "value": str(v)} for k, v in props.items()
        ]
        return body

    def _list_marketing_events(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params, credentials, "/marketing/v3/marketing-events", "marketing_events"
        )

    def _get_marketing_event(self, params: dict, credentials: dict) -> dict:
        return {
            "marketing_event": self._call(credentials, "GET", self._event_path(params))
        }

    def _create_marketing_event(self, params: dict, credentials: dict) -> dict:
        for field in (
            "event_name",
            "event_organizer",
            "external_account_id",
            "external_event_id",
        ):
            _required(params, field)
        body = self._event_fields(params)
        body["externalAccountId"] = str(params["external_account_id"])
        body["externalEventId"] = str(params["external_event_id"])
        payload = self._call(
            credentials, "POST", "/marketing/v3/marketing-events/events", body=body
        )
        return {"marketing_event": payload}

    def _update_marketing_event(self, params: dict, credentials: dict) -> dict:
        path = self._event_path(params)
        body = self._event_fields(params)
        if len(body) == 1 and not body["customProperties"]:
            raise ExecutionError(BAD_REQUEST, "pass at least one field to change")
        return {"marketing_event": self._call(credentials, "PATCH", path, body=body)}

    def _delete_marketing_event(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._event_path(params))
        return {"deleted": True, "marketing_event_id": params["marketing_event_id"]}

    def _search_marketing_events(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "GET",
            "/marketing/v3/marketing-events/events/search",
            query={"q": str(_required(params, "query"))},
        )
        return {"marketing_events": payload.get("results", [])}

    def _get_marketing_events_by_external_id(
        self, params: dict, credentials: dict
    ) -> dict:
        ext = _seg(_required(params, "external_event_id"))
        payload = self._call(
            credentials, "GET", f"/marketing/v3/marketing-events/{ext}/identifiers"
        )
        return {"marketing_events": payload.get("results", [])}

    def _external_event_call(self, params, credentials, action, body=None):
        ext = _seg(_required(params, "external_event_id"))
        query = {"externalAccountId": str(_required(params, "external_account_id"))}
        return self._call(
            credentials,
            "POST",
            f"/marketing/v3/marketing-events/events/{ext}/{action}",
            query=query,
            body=body,
        )

    def _cancel_marketing_event(self, params: dict, credentials: dict) -> dict:
        return {
            "marketing_event": self._external_event_call(params, credentials, "cancel")
        }

    def _complete_marketing_event(self, params: dict, credentials: dict) -> dict:
        body = {
            "startDateTime": str(_required(params, "start_date_time")),
            "endDateTime": str(_required(params, "end_date_time")),
        }
        return {
            "marketing_event": self._external_event_call(
                params, credentials, "complete", body
            )
        }

    def _attendance(self, params, credentials, suffix, inputs):
        state = _one_of(_required(params, "state"), ATTENDANCE_STATES, "state")
        if params.get("interaction_date_time"):
            inputs = [
                {
                    **i,
                    "interactionDateTime": _int(
                        params["interaction_date_time"], "interaction_date_time"
                    ),
                }
                for i in inputs
            ]
        path = f"{self._event_path(params)}/attendance/{state}/{suffix}"
        payload = self._call(credentials, "POST", path, body={"inputs": inputs})
        return self._batch_result(payload, "attendees")

    def _record_marketing_event_attendance(
        self, params: dict, credentials: dict
    ) -> dict:
        ids = _id_list(params, "contact_ids")
        return self._attendance(
            params,
            credentials,
            "create",
            [{"vid": _int(i, "contact_ids")} for i in ids],
        )

    def _record_marketing_event_attendance_by_email(
        self, params: dict, credentials: dict
    ) -> dict:
        emails = _id_list(params, "emails")
        return self._attendance(
            params, credentials, "email-create", [{"email": e} for e in emails]
        )

    def _get_marketing_event_participation(
        self, params: dict, credentials: dict
    ) -> dict:
        eid = _seg(_required(params, "marketing_event_id"))
        payload = self._call(
            credentials, "GET", f"/marketing/v3/marketing-events/participations/{eid}"
        )
        return {"participation": payload}

    def _participation_extra(self, params: dict) -> tuple:
        if params.get("state"):
            _one_of(params["state"], PARTICIPATION_STATES, "state")
        return (("state", "state"), ("contact_identifier", "contactIdentifier"))

    def _list_marketing_event_participations(
        self, params: dict, credentials: dict
    ) -> dict:
        eid = _seg(_required(params, "marketing_event_id"))
        return self._paged_get(
            params,
            credentials,
            f"/marketing/v3/marketing-events/participations/{eid}/breakdown",
            "participations",
            extra=self._participation_extra(params),
        )

    def _list_contact_event_participations(
        self, params: dict, credentials: dict
    ) -> dict:
        cid = _seg(_required(params, "contact_identifier"))
        extra = self._participation_extra(params)[:1]
        return self._paged_get(
            params,
            credentials,
            f"/marketing/v3/marketing-events/participations/contacts/{cid}/breakdown",
            "participations",
            extra=extra,
        )

    @staticmethod
    def _event_lists_path(params: dict) -> str:
        eid = _seg(_required(params, "marketing_event_id"))
        return f"/marketing/v3/marketing-events/associations/{eid}/lists"

    def _list_marketing_event_lists(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", self._event_lists_path(params))
        return {"lists": payload.get("results", [])}

    def _add_marketing_event_list(self, params: dict, credentials: dict) -> dict:
        lid = _seg(_required(params, "list_id"))
        self._call(credentials, "PUT", f"{self._event_lists_path(params)}/{lid}")
        return {"added": True, "list_id": params["list_id"]}

    def _remove_marketing_event_list(self, params: dict, credentials: dict) -> dict:
        lid = _seg(_required(params, "list_id"))
        self._call(credentials, "DELETE", f"{self._event_lists_path(params)}/{lid}")
        return {"removed": True, "list_id": params["list_id"]}

    # -- Transactional SMTP tokens --------------------------------------------

    _SMTP_PATH = "/marketing/v3/transactional/smtp-tokens"

    def _list_smtp_tokens(self, params: dict, credentials: dict) -> dict:
        result = self._paged_get(
            params,
            credentials,
            self._SMTP_PATH,
            "tokens",
            extra=(
                ("campaign_name", "campaignName"),
                ("email_campaign_id", "emailCampaignId"),
            ),
        )
        # password: SMTP login secret for each token
        return {
            **result,
            "tokens": [scrub.drop(t, ["password"]) for t in result["tokens"]],
        }

    def _get_smtp_token(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "token_id"))
        payload = self._call(credentials, "GET", f"{self._SMTP_PATH}/{tid}")
        # password: SMTP login secret
        return {"token": scrub.drop(payload, ["password"])}

    def _create_smtp_token(self, params: dict, credentials: dict) -> dict:
        body = {
            "campaignName": str(_required(params, "campaign_name")),
            "createContact": bool(params.get("create_contact", False)),
        }
        payload = self._call(credentials, "POST", self._SMTP_PATH, body=body)
        # password: SMTP login secret generated for the new token
        return {"token": scrub.drop(payload, ["password"])}

    def _delete_smtp_token(self, params: dict, credentials: dict) -> dict:
        tid = _required(params, "token_id")
        self._call(credentials, "DELETE", f"{self._SMTP_PATH}/{_seg(tid)}")
        return {"deleted": True, "token_id": tid}

    def _reset_smtp_token_password(self, params: dict, credentials: dict) -> dict:
        tid = _seg(_required(params, "token_id"))
        payload = self._call(
            credentials, "POST", f"{self._SMTP_PATH}/{tid}/password-reset"
        )
        # password: newly generated SMTP login secret
        return {"token": scrub.drop(payload, ["password"])}

    # -- Communication preferences v4 -----------------------------------------

    _PREFS_V4 = "/communication-preferences/v4"

    @staticmethod
    def _channel_query(params: dict) -> dict:
        query = {
            "channel": _one_of(params.get("channel", "EMAIL"), {"EMAIL"}, "channel")
        }
        if params.get("business_unit_id") is not None:
            query["businessUnitId"] = str(
                _int(params["business_unit_id"], "business_unit_id")
            )
        return query

    def _subscriber_path(self, params: dict) -> str:
        return f"{self._PREFS_V4}/statuses/{_seg(_required(params, 'subscriber'))}"

    def _list_subscription_definitions(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("business_unit_id") is not None:
            query["businessUnitId"] = str(
                _int(params["business_unit_id"], "business_unit_id")
            )
        if params.get("include_translations") is not None:
            query["includeTranslations"] = _bool(params["include_translations"])
        payload = self._call(
            credentials, "GET", f"{self._PREFS_V4}/definitions", query=query
        )
        return {"definitions": payload.get("results", [])}

    def _get_subscription_statuses(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "GET",
            self._subscriber_path(params),
            query=self._channel_query(params),
        )
        return {"statuses": payload.get("results", [])}

    @staticmethod
    def _status_request(item: dict) -> dict:
        body: dict[str, Any] = {
            "channel": _one_of(item.get("channel", "EMAIL"), {"EMAIL"}, "channel"),
            "subscriptionId": _int(
                _required(item, "subscription_id"), "subscription_id"
            ),
            "statusState": _one_of(
                _required(item, "status_state"), SUBSCRIPTION_STATES, "status_state"
            ),
        }
        if item.get("legal_basis"):
            body["legalBasis"] = _one_of(
                item["legal_basis"], LEGAL_BASES, "legal_basis"
            )
        if item.get("legal_basis_explanation"):
            body["legalBasisExplanation"] = str(item["legal_basis_explanation"])
        return body

    def _set_subscription_status(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "POST",
            self._subscriber_path(params),
            body=self._status_request(params),
        )
        return {"status": payload}

    def _batch_get_subscription_statuses(self, params: dict, credentials: dict) -> dict:
        subs = _id_list(params, "subscribers")
        payload = self._call(
            credentials,
            "POST",
            f"{self._PREFS_V4}/statuses/batch/read",
            query=self._channel_query(params),
            body={"inputs": subs},
        )
        return self._batch_result(payload, "statuses")

    def _batch_set_subscription_statuses(self, params: dict, credentials: dict) -> dict:
        inputs = [
            {
                **self._status_request(item),
                "subscriberIdString": str(_required(item, "subscriber")),
            }
            for item in _inputs(params)
        ]
        payload = self._call(
            credentials,
            "POST",
            f"{self._PREFS_V4}/statuses/batch/write",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "statuses")

    def _unsubscribe_all_query(self, params: dict) -> dict:
        query = self._channel_query(params)
        if params.get("verbose") is not None:
            query["verbose"] = _bool(params["verbose"])
        return query

    def _get_unsubscribe_all_status(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "GET",
            f"{self._subscriber_path(params)}/unsubscribe-all",
            query=self._unsubscribe_all_query(params),
        )
        return {"status": payload}

    def _unsubscribe_from_all(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "POST",
            f"{self._subscriber_path(params)}/unsubscribe-all",
            query=self._unsubscribe_all_query(params),
        )
        return {"status": payload}

    def _batch_get_unsubscribe_all_statuses(
        self, params: dict, credentials: dict
    ) -> dict:
        subs = _id_list(params, "subscribers")
        payload = self._call(
            credentials,
            "POST",
            f"{self._PREFS_V4}/statuses/batch/unsubscribe-all/read",
            query=self._channel_query(params),
            body={"inputs": subs},
        )
        return self._batch_result(payload, "statuses")

    def _batch_unsubscribe_from_all(self, params: dict, credentials: dict) -> dict:
        subs = _id_list(params, "subscribers")
        payload = self._call(
            credentials,
            "POST",
            f"{self._PREFS_V4}/statuses/batch/unsubscribe-all",
            query=self._unsubscribe_all_query(params),
            body={"inputs": subs},
        )
        return self._batch_result(payload, "statuses")

    def _get_subscription_links(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "subscriberIdString": str(_required(params, "subscriber"))
        }
        if params.get("subscription_id") is not None:
            body["subscriptionId"] = _int(params["subscription_id"], "subscription_id")
        if params.get("language"):
            body["language"] = str(params["language"])
        payload = self._call(
            credentials,
            "POST",
            f"{self._PREFS_V4}/links/generate",
            query=self._channel_query(params),
            body=body,
        )
        return {"links": payload}

    # -- Files (extended) -----------------------------------------------------

    def _update_file(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "file_id"))
        body: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("parent_folder_id", "parentFolderId"),
            ("parent_folder_path", "parentFolderPath"),
            ("expires_at", "expiresAt"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        if params.get("access"):
            body["access"] = _one_of(params["access"], FILE_ACCESS_LEVELS, "access")
        for src, dst in (
            ("is_usable_in_content", "isUsableInContent"),
            ("clear_expires", "clearExpires"),
        ):
            if params.get(src) is not None:
                body[dst] = bool(params[src])
        if not body:
            raise ExecutionError(BAD_REQUEST, "pass at least one field to change")
        payload = self._call(credentials, "PATCH", f"/files/v3/files/{fid}", body=body)
        return {"file": payload}

    def _gdpr_delete_file(self, params: dict, credentials: dict) -> dict:
        fid = _required(params, "file_id")
        self._call(credentials, "DELETE", f"/files/v3/files/{_seg(fid)}/gdpr-delete")
        return {"deleted": True, "file_id": fid}

    def _get_file_folder(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "folder_id"))
        return {"folder": self._call(credentials, "GET", f"/files/v3/folders/{fid}")}

    def _update_file_folder(self, params: dict, credentials: dict) -> dict:
        fid = _seg(_required(params, "folder_id"))
        body: dict[str, Any] = {}
        if params.get("name"):
            body["name"] = str(params["name"])
        if params.get("parent_folder_id") is not None:
            body["parentFolderId"] = _int(
                params["parent_folder_id"], "parent_folder_id"
            )
        if not body:
            raise ExecutionError(BAD_REQUEST, "pass name or parent_folder_id")
        payload = self._call(
            credentials, "PATCH", f"/files/v3/folders/{fid}", body=body
        )
        return {"folder": payload}

    # -- Behavioral events ----------------------------------------------------

    @staticmethod
    def _event_occurrence(item: dict) -> dict:
        props = item.get("properties", {})
        if not isinstance(props, dict):
            raise ExecutionError(BAD_REQUEST, "properties must be an object")
        body: dict[str, Any] = {
            "eventName": str(_required(item, "event_name")),
            "properties": props,
        }
        for src, dst in (
            ("email", "email"),
            ("object_id", "objectId"),
            ("utk", "utk"),
            ("occurred_at", "occurredAt"),
            ("uuid", "uuid"),
        ):
            if item.get(src):
                body[dst] = str(item[src])
        if not any(k in body for k in ("email", "objectId", "utk")):
            raise ExecutionError(
                BAD_REQUEST, "each event needs email, object_id, or utk"
            )
        return body

    def _send_behavioral_event(self, params: dict, credentials: dict) -> dict:
        body = self._event_occurrence(params)
        self._call(credentials, "POST", "/events/v3/send", body=body)
        return {"sent": True, "event_name": body["eventName"]}

    def _batch_send_behavioral_events(self, params: dict, credentials: dict) -> dict:
        inputs = [self._event_occurrence(i) for i in _inputs(params)]
        self._call(
            credentials, "POST", "/events/v3/send/batch", body={"inputs": inputs}
        )
        return {"sent": True, "count": len(inputs)}

    def _list_event_occurrences(self, params: dict, credentials: dict) -> dict:
        if params.get("object_id") and not params.get("object_type"):
            raise ExecutionError(BAD_REQUEST, "object_id requires object_type")
        return self._paged_get(
            params,
            credentials,
            "/events/v3/events",
            "events",
            extra=(
                ("object_type", "objectType"),
                ("object_id", "objectId"),
                ("event_type", "eventType"),
                ("occurred_after", "occurredAfter"),
                ("occurred_before", "occurredBefore"),
                ("before", "before"),
                ("sort", "sort"),
            ),
        )

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/events/v3/events/event-types")
        return {"event_types": payload.get("eventTypes", [])}

    @staticmethod
    def _definition_path(params: dict) -> str:
        name = _seg(_required(params, "event_name"))
        return f"/events/v3/event-definitions/{name}"

    def _list_event_definitions(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/events/v3/event-definitions",
            "event_definitions",
            extra=(
                ("search", "searchString"),
                ("include_properties", "includeProperties"),
                ("sort_order", "sortOrder"),
            ),
        )

    def _get_event_definition(self, params: dict, credentials: dict) -> dict:
        return {
            "event_definition": self._call(
                credentials, "GET", self._definition_path(params)
            )
        }

    def _create_event_definition(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "label": str(_required(params, "label")),
            "includeDefaultProperties": bool(
                params.get("include_default_properties", True)
            ),
            "propertyDefinitions": params.get("property_definitions") or [],
        }
        if not isinstance(body["propertyDefinitions"], list):
            raise ExecutionError(BAD_REQUEST, "property_definitions must be a list")
        for src, dst in (
            ("name", "name"),
            ("description", "description"),
            ("primary_object", "primaryObject"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        payload = self._call(
            credentials, "POST", "/events/v3/event-definitions", body=body
        )
        return {"event_definition": payload}

    def _update_event_definition(self, params: dict, credentials: dict) -> dict:
        changes = params.get("changes")
        if not isinstance(changes, dict) or not changes:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: changes")
        payload = self._call(
            credentials, "PATCH", self._definition_path(params), body=changes
        )
        return {"event_definition": payload}

    def _delete_event_definition(self, params: dict, credentials: dict) -> dict:
        self._call(credentials, "DELETE", self._definition_path(params))
        return {"deleted": True, "event_name": params["event_name"]}

    @staticmethod
    def _event_property_body(params: dict) -> dict:
        body: dict[str, Any] = {}
        for src in ("name", "label", "description"):
            if params.get(src):
                body[src] = str(params[src])
        if params.get("options") is not None:
            if not isinstance(params["options"], list):
                raise ExecutionError(BAD_REQUEST, "options must be a list")
            body["options"] = params["options"]
        return body

    def _create_event_definition_property(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "label")
        body = self._event_property_body(params)
        body["type"] = _one_of(_required(params, "type"), EVENT_PROPERTY_TYPES, "type")
        payload = self._call(
            credentials, "POST", f"{self._definition_path(params)}/property", body=body
        )
        return {"property": payload}

    def _event_property_path(self, params: dict) -> str:
        prop = _seg(_required(params, "property_name"))
        return f"{self._definition_path(params)}/property/{prop}"

    def _update_event_definition_property(
        self, params: dict, credentials: dict
    ) -> dict:
        body = self._event_property_body({**params, "name": None})
        if not body:
            raise ExecutionError(BAD_REQUEST, "pass label, description, or options")
        payload = self._call(
            credentials, "PATCH", self._event_property_path(params), body=body
        )
        return {"property": payload}

    def _delete_event_definition_property(
        self, params: dict, credentials: dict
    ) -> dict:
        self._call(credentials, "DELETE", self._event_property_path(params))
        return {"deleted": True, "property_name": params["property_name"]}

    # -- Currencies -----------------------------------------------------------

    _CURRENCIES = "/settings/v3/currencies"

    @staticmethod
    def _currency_code(params: dict, name: str) -> str:
        code = str(_required(params, name)).upper()
        if len(code) != 3 or not code.isalpha():
            raise ExecutionError(BAD_REQUEST, f"{name} must be a 3-letter ISO code")
        return code

    def _get_company_currency(self, params: dict, credentials: dict) -> dict:
        path = f"{self._CURRENCIES}/company-currency"
        return {"currency": self._call(credentials, "GET", path)}

    def _set_company_currency(self, params: dict, credentials: dict) -> dict:
        body = {"currencyCode": self._currency_code(params, "currency_code")}
        path = f"{self._CURRENCIES}/company-currency"
        return {"currency": self._call(credentials, "PUT", path, body=body)}

    def _list_currency_codes(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", f"{self._CURRENCIES}/codes")
        return {"codes": payload.get("results", [])}

    def _list_exchange_rates(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            f"{self._CURRENCIES}/exchange-rates",
            "exchange_rates",
            extra=(
                ("from_currency_code", "fromCurrencyCode"),
                ("to_currency_code", "toCurrencyCode"),
            ),
        )

    def _list_current_exchange_rates(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials, "GET", f"{self._CURRENCIES}/exchange-rates/current"
        )
        return {"exchange_rates": payload.get("results", [])}

    def _rate_path(self, params: dict) -> str:
        rid = _seg(_required(params, "exchange_rate_id"))
        return f"{self._CURRENCIES}/exchange-rates/{rid}"

    def _get_exchange_rate(self, params: dict, credentials: dict) -> dict:
        return {
            "exchange_rate": self._call(credentials, "GET", self._rate_path(params))
        }

    def _rate_body(self, params: dict, with_code: bool) -> dict:
        body: dict[str, Any] = {
            "conversionRate": _float(
                _required(params, "conversion_rate"), "conversion_rate"
            )
        }
        if body["conversionRate"] <= 0:
            raise ExecutionError(BAD_REQUEST, "conversion_rate must be positive")
        if with_code:
            body["fromCurrencyCode"] = self._currency_code(params, "from_currency_code")
        if params.get("effective_at"):
            body["effectiveAt"] = str(params["effective_at"])
        return body

    def _create_exchange_rate(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/exchange-rates",
            body=self._rate_body(params, with_code=True),
        )
        return {"exchange_rate": payload}

    def _update_exchange_rate(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "PATCH",
            self._rate_path(params),
            body=self._rate_body(params, with_code=False),
        )
        return {"exchange_rate": payload}

    def _batch_read_exchange_rates(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "exchange_rate_ids")
        payload = self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/exchange-rates/batch/read",
            body={"inputs": [{"id": i} for i in ids]},
        )
        return self._batch_result(payload, "exchange_rates")

    def _batch_create_exchange_rates(self, params: dict, credentials: dict) -> dict:
        inputs = [self._rate_body(i, with_code=True) for i in _inputs(params)]
        payload = self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/exchange-rates/batch/create",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "exchange_rates")

    def _batch_update_exchange_rates(self, params: dict, credentials: dict) -> dict:
        inputs = [
            {
                **self._rate_body(i, with_code=False),
                "id": str(_required(i, "exchange_rate_id")),
            }
            for i in _inputs(params)
        ]
        payload = self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/exchange-rates/batch/update",
            body={"inputs": inputs},
        )
        return self._batch_result(payload, "exchange_rates")

    def _set_currency_pair_visibility(self, params: dict, credentials: dict) -> dict:
        if params.get("visible") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: visible")
        body = {
            "fromCurrencyCode": self._currency_code(params, "from_currency_code"),
            "toCurrencyCode": self._currency_code(params, "to_currency_code"),
            "visibleInUI": bool(params["visible"]),
        }
        self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/exchange-rates/update-visibility",
            body=body,
        )
        return {"updated": True, **body}

    def _add_central_fx_currency(self, params: dict, credentials: dict) -> dict:
        body = {"currencyCode": self._currency_code(params, "currency_code")}
        payload = self._call(
            credentials,
            "POST",
            f"{self._CURRENCIES}/central-fx-rates/add-currency",
            body=body,
        )
        return {"currency": payload}

    def _get_central_fx_info(self, params: dict, credentials: dict) -> dict:
        path = f"{self._CURRENCIES}/central-fx-rates/information"
        return {"info": self._call(credentials, "GET", path)}

    def _list_central_fx_unsupported_currencies(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._CURRENCIES}/central-fx-rates/unsupported-currencies"
        payload = self._call(credentials, "GET", path)
        return {"codes": payload.get("results", [])}

    # -- Account activity -----------------------------------------------------

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/account-info/v3/activity/audit-logs",
            "audit_logs",
            extra=(
                ("acting_user_ids", "actingUserId"),
                ("occurred_after", "occurredAfter"),
                ("occurred_before", "occurredBefore"),
                ("sort", "sort"),
            ),
        )

    def _list_login_activity(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/account-info/v3/activity/login",
            "logins",
            extra=(("user_id", "userId"),),
        )

    def _list_security_activity(self, params: dict, credentials: dict) -> dict:
        return self._paged_get(
            params,
            credentials,
            "/account-info/v3/activity/security",
            "security_events",
            extra=(
                ("user_id", "userId"),
                ("from_timestamp", "fromTimestamp"),
                ("to_timestamp", "toTimestamp"),
            ),
        )


def _single_send_body(params: dict) -> dict:
    message: dict[str, Any] = {
        "to": str(_required(params, "to")),
        "sendId": str(_required(params, "send_id")),
    }
    if params.get("from"):
        message["from"] = str(params["from"])
    for src, dst in (("reply_to", "replyTo"), ("cc", "cc"), ("bcc", "bcc")):
        if params.get(src):
            message[dst] = _str_list(params[src])
    body: dict[str, Any] = {
        "emailId": _int(_required(params, "email_id"), "email_id"),
        "message": message,
    }
    for src, dst in (
        ("contact_properties", "contactProperties"),
        ("custom_properties", "customProperties"),
    ):
        if isinstance(params.get(src), dict):
            body[dst] = params[src]
    return body


def _stage_body(params: dict, require: bool) -> dict:
    if not isinstance(params, dict):
        raise ExecutionError(BAD_REQUEST, "each stage must be an object")
    body: dict[str, Any] = {}
    if require:
        body["label"] = str(_required(params, "label"))
        body["displayOrder"] = _int(params.get("display_order", 0), "display_order")
        body["metadata"] = params.get("metadata") or {}
    else:
        if params.get("label"):
            body["label"] = str(params["label"])
        if params.get("display_order") is not None:
            body["displayOrder"] = _int(params["display_order"], "display_order")
        if params.get("metadata"):
            body["metadata"] = params["metadata"]
    return body


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", "..") or "/" in text or "\\" in text:
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _seg_path(value: Any) -> str:
    parts = [p for p in str(value).split("/") if p]
    if not parts:
        raise ExecutionError(BAD_REQUEST, f"invalid path: {value!r}")
    return "/".join(_seg(p) for p in parts)


def _one_of(value: Any, allowed: set, name: str) -> str:
    if value not in allowed:
        raise ExecutionError(BAD_REQUEST, f"{name} must be one of {sorted(allowed)}")
    return value


def _int(value: Any, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _float(value: Any, name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a number") from None


def _bool(value: Any) -> str:
    return "true" if value else "false"


def _str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def _id_list(params: dict, name: str, limit: int = MAX_BATCH) -> list[str]:
    ids = _str_list(params.get(name))
    if not ids:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    if len(ids) > limit:
        raise ExecutionError(BAD_REQUEST, f"{name} accepts at most {limit} items")
    return ids


def _inputs(params: dict) -> list[dict]:
    inputs = params.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise ExecutionError(BAD_REQUEST, "missing required parameter: inputs")
    if len(inputs) > MAX_BATCH:
        raise ExecutionError(BAD_REQUEST, f"inputs accepts at most {MAX_BATCH} items")
    if not all(isinstance(i, dict) for i in inputs):
        raise ExecutionError(BAD_REQUEST, "each input must be an object")
    return inputs


def _clamp(value, low: int, high: int, name: str = "limit") -> int:
    n = _int(value, name) if value is not None else low
    return max(low, min(n, high))


def _csv(value) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)
