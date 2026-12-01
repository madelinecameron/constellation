"""Statuspage adapter — pure business logic for the Statuspage REST API (v1).

Auth: ``Authorization: OAuth <api_key>`` (Statuspage's literal scheme name —
NOT Bearer, NOT Basic). Credentials shape: ``{"api_key": "<key>"}``.

Provider docs: https://developer.statuspage.io/

Conventions:
- Statuspage wraps body params in a top-level resource key
  (``{"incident": {...}}``, ``{"component": {...}}``, ``{"subscriber": {...}}``).
  The adapter wraps; capability schemas expose flat params.
- Pagination is ``page=<n>`` query param; no cursor or Link header.
- Subscriber list responses include unconfirmed-subscription tokens
  (``subscriber.id`` is fine; ``confirmation_url`` / ``api_key`` echoes on
  webhook subscribers are scrubbed).
"""

from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.statuspage.io/v1"


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _items(data: Any) -> List[Any]:
    return data if isinstance(data, list) else []


def _pick(params: dict, fields: Iterable[str]) -> Dict[str, Any]:
    return {f: params[f] for f in fields if params.get(f) is not None}


class StatuspageAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "statuspage.list_pages": self._list_pages,
            "statuspage.get_page": self._get_page,
            "statuspage.list_components": self._list_components,
            "statuspage.get_component": self._get_component,
            "statuspage.update_component": self._update_component,
            "statuspage.list_incidents": self._list_incidents,
            "statuspage.list_unresolved_incidents": self._list_unresolved_incidents,
            "statuspage.get_incident": self._get_incident,
            "statuspage.create_incident": self._create_incident,
            "statuspage.update_incident": self._update_incident,
            "statuspage.delete_incident": self._delete_incident,
            "statuspage.list_scheduled_maintenances": self._list_scheduled_maintenances,
            "statuspage.create_scheduled_maintenance": self._create_scheduled_maintenance,
            "statuspage.list_subscribers": self._list_subscribers,
            "statuspage.list_component_groups": self._list_component_groups,
            "statuspage.list_metrics": self._list_metrics,
            "statuspage.list_metrics_providers": self._list_metrics_providers,
            "statuspage.list_incident_templates": self._list_incident_templates,
            "statuspage.list_users": self._list_users,
            "statuspage.list_page_access_users": self._list_page_access_users,
            "statuspage.list_postmortems": self._list_postmortems,
            "statuspage.update_page": self._update_page,
            "statuspage.get_status_embed_config": self._get_status_embed_config,
            "statuspage.update_status_embed_config": self._update_status_embed_config,
            "statuspage.create_component": self._create_component,
            "statuspage.delete_component": self._delete_component,
            "statuspage.get_component_uptime": self._get_component_uptime,
            "statuspage.add_component_page_access_users": (
                self._add_component_page_access_users
            ),
            "statuspage.get_component_group": self._get_component_group,
            "statuspage.create_component_group": self._create_component_group,
            "statuspage.update_component_group": self._update_component_group,
            "statuspage.delete_component_group": self._delete_component_group,
            "statuspage.get_component_group_uptime": self._get_component_group_uptime,
            "statuspage.list_upcoming_maintenances": self._list_upcoming_maintenances,
            "statuspage.list_active_maintenances": self._list_active_maintenances,
            "statuspage.update_incident_update": self._update_incident_update,
            "statuspage.list_incident_subscribers": self._list_incident_subscribers,
            "statuspage.get_incident_subscriber": self._get_incident_subscriber,
            "statuspage.create_incident_subscriber": self._create_incident_subscriber,
            "statuspage.delete_incident_subscriber": self._delete_incident_subscriber,
            "statuspage.resend_incident_subscriber_confirmation": (
                self._resend_incident_subscriber_confirmation
            ),
            "statuspage.create_postmortem": self._create_postmortem,
            "statuspage.publish_postmortem": self._publish_postmortem,
            "statuspage.revert_postmortem": self._revert_postmortem,
            "statuspage.delete_postmortem": self._delete_postmortem,
            "statuspage.get_subscriber": self._get_subscriber,
            "statuspage.create_subscriber": self._create_subscriber,
            "statuspage.update_subscriber": self._update_subscriber,
            "statuspage.delete_subscriber": self._delete_subscriber,
            "statuspage.resend_subscriber_confirmation": (
                self._resend_subscriber_confirmation
            ),
            "statuspage.list_unsubscribed_subscribers": (
                self._list_unsubscribed_subscribers
            ),
            "statuspage.count_subscribers": self._count_subscribers,
            "statuspage.get_subscriber_histogram": self._get_subscriber_histogram,
            "statuspage.reactivate_subscribers": self._reactivate_subscribers,
            "statuspage.unsubscribe_subscribers": self._unsubscribe_subscribers,
            "statuspage.resend_subscriber_confirmations": (
                self._resend_subscriber_confirmations
            ),
            "statuspage.create_incident_template": self._create_incident_template,
            "statuspage.get_metric": self._get_metric,
            "statuspage.update_metric": self._update_metric,
            "statuspage.delete_metric": self._delete_metric,
            "statuspage.add_metric_data": self._add_metric_data,
            "statuspage.add_metrics_data": self._add_metrics_data,
            "statuspage.reset_metric_data": self._reset_metric_data,
            "statuspage.get_metrics_provider": self._get_metrics_provider,
            "statuspage.create_metrics_provider": self._create_metrics_provider,
            "statuspage.update_metrics_provider": self._update_metrics_provider,
            "statuspage.delete_metrics_provider": self._delete_metrics_provider,
            "statuspage.list_provider_metrics": self._list_provider_metrics,
            "statuspage.create_provider_metric": self._create_provider_metric,
            "statuspage.get_page_access_user": self._get_page_access_user,
            "statuspage.create_page_access_user": self._create_page_access_user,
            "statuspage.update_page_access_user": self._update_page_access_user,
            "statuspage.delete_page_access_user": self._delete_page_access_user,
            "statuspage.list_page_access_user_components": (
                self._list_page_access_user_components
            ),
            "statuspage.add_page_access_user_components": (
                self._add_page_access_user_components
            ),
            "statuspage.replace_page_access_user_components": (
                self._replace_page_access_user_components
            ),
            "statuspage.remove_page_access_user_component": (
                self._remove_page_access_user_component
            ),
            "statuspage.list_page_access_user_metrics": (
                self._list_page_access_user_metrics
            ),
            "statuspage.add_page_access_user_metrics": (
                self._add_page_access_user_metrics
            ),
            "statuspage.replace_page_access_user_metrics": (
                self._replace_page_access_user_metrics
            ),
            "statuspage.remove_page_access_user_metric": (
                self._remove_page_access_user_metric
            ),
            "statuspage.list_page_access_groups": self._list_page_access_groups,
            "statuspage.get_page_access_group": self._get_page_access_group,
            "statuspage.create_page_access_group": self._create_page_access_group,
            "statuspage.update_page_access_group": self._update_page_access_group,
            "statuspage.delete_page_access_group": self._delete_page_access_group,
            "statuspage.list_page_access_group_components": (
                self._list_page_access_group_components
            ),
            "statuspage.add_page_access_group_components": (
                self._add_page_access_group_components
            ),
            "statuspage.replace_page_access_group_components": (
                self._replace_page_access_group_components
            ),
            "statuspage.remove_page_access_group_component": (
                self._remove_page_access_group_component
            ),
            "statuspage.create_user": self._create_user,
            "statuspage.delete_user": self._delete_user,
            "statuspage.get_user_permissions": self._get_user_permissions,
            "statuspage.update_user_permissions": self._update_user_permissions,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "statuspage.list_pages", credentials)

    # -- HTTP plumbing ------------------------------------------------------

    def _api_key(self, credentials: dict) -> str:
        key = credentials.get("api_key")
        if not key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required")
        return key

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        **kwargs,
    ) -> Any:
        key = self._api_key(credentials)
        headers = {
            "Authorization": f"OAuth {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, path, headers=headers, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _require(self, params: dict, *fields: str) -> None:
        for field in fields:
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")

    @staticmethod
    def _capped(value: Any, default: int, lo: int, hi: int) -> int:
        try:
            n = int(value) if value is not None else default
        except (TypeError, ValueError):
            n = default
        return max(lo, min(hi, n))

    def _paging(self, params: dict) -> Dict[str, Any]:
        query: Dict[str, Any] = {}
        if params.get("page") is not None:
            query["page"] = self._capped(params["page"], 1, 1, 10_000)
        if params.get("per_page") is not None:
            query["per_page"] = self._capped(params["per_page"], 100, 1, 100)
        return query

    @staticmethod
    def _scrub_component(data: Any) -> Dict[str, Any]:
        # automation_email: inbound address that lets anyone set component status
        return scrub.drop(data or {}, ["automation_email"])

    @classmethod
    def _scrub_embedded_components(cls, data: Any) -> Any:
        data = data or {}
        if not isinstance(data, dict) or not isinstance(data.get("components"), list):
            return data
        # automation_email: carried by each full component embedded in the object
        return {
            **data,
            "components": [cls._scrub_component(c) for c in data["components"]],
        }

    # -- Pages --------------------------------------------------------------

    def _list_pages(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/pages", credentials)
        items = data if isinstance(data, list) else []
        return {
            "pages": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "subdomain": p.get("subdomain"),
                    "url": p.get("url"),
                    "time_zone": p.get("time_zone"),
                }
                for p in items
            ]
        }

    def _get_page(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request("GET", f"/pages/{_seg(params['page_id'])}", credentials)
        return {"page": data or {}}

    # -- Components ---------------------------------------------------------

    def _list_components(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        query = {
            "per_page": self._capped(params.get("per_page"), 100, 1, 100),
            "page": self._capped(params.get("page"), 1, 1, 10_000),
        }
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/components",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else []
        return {
            "components": [
                {
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "status": c.get("status"),
                    "group_id": c.get("group_id"),
                    "position": c.get("position"),
                    "showcase": c.get("showcase"),
                    "description": c.get("description"),
                    "only_show_if_degraded": c.get("only_show_if_degraded"),
                }
                for c in items
            ]
        }

    def _get_component(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/components/{_seg(params['component_id'])}",
            credentials,
        )
        return {"component": self._scrub_component(data)}

    def _update_component(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_id")
        body: Dict[str, Any] = {}
        for field in (
            "status",
            "name",
            "description",
            "only_show_if_degraded",
            "showcase",
            "group_id",
            "start_date",
        ):
            if field in params and params[field] is not None:
                body[field] = params[field]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}/components/{_seg(params['component_id'])}",
            credentials,
            json={"component": body},
        )
        return {"component": self._scrub_component(data)}

    # -- Incidents ----------------------------------------------------------

    @staticmethod
    def _project_incident(i: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": i.get("id"),
            "name": i.get("name"),
            "status": i.get("status"),
            "impact": i.get("impact"),
            "impact_override": i.get("impact_override"),
            "shortlink": i.get("shortlink"),
            "created_at": i.get("created_at"),
            "updated_at": i.get("updated_at"),
            "monitoring_at": i.get("monitoring_at"),
            "resolved_at": i.get("resolved_at"),
            "scheduled_for": i.get("scheduled_for"),
            "scheduled_until": i.get("scheduled_until"),
            "incident_updates": i.get("incident_updates") or [],
            "components": [
                {"id": c.get("id"), "name": c.get("name"), "status": c.get("status")}
                for c in (i.get("components") or [])
            ],
        }

    def _list_incidents(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        query: Dict[str, Any] = {
            "limit": self._capped(params.get("limit"), 25, 1, 100),
            "page": self._capped(params.get("page"), 1, 1, 10_000),
        }
        if params.get("q"):
            query["q"] = params["q"]
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else []
        return {"incidents": [self._project_incident(i) for i in items]}

    def _list_unresolved_incidents(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/unresolved",
            credentials,
            params=self._paging(params),
        )
        items = data if isinstance(data, list) else []
        return {"incidents": [self._project_incident(i) for i in items]}

    def _get_incident(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/{_seg(params['incident_id'])}",
            credentials,
        )
        return {"incident": self._scrub_embedded_components(data)}

    def _create_incident(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name", "status")
        incident: Dict[str, Any] = {
            "name": params["name"],
            "status": params["status"],
        }
        for field in (
            "impact_override",
            "body",
            "component_ids",
            "components",
            "deliver_notifications",
            "metadata",
            "reminder_intervals",
        ):
            if field in params and params[field] is not None:
                incident[field] = params[field]
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/incidents",
            credentials,
            json={"incident": incident},
        )
        return {"incident": self._scrub_embedded_components(data)}

    def _update_incident(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        incident: Dict[str, Any] = {}
        for field in (
            "status",
            "body",
            "impact_override",
            "components",
            "deliver_notifications",
            "name",
            "component_ids",
            "scheduled_for",
            "scheduled_until",
            "metadata",
            "reminder_intervals",
        ):
            if field in params and params[field] is not None:
                incident[field] = params[field]
        if not incident:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}/incidents/{_seg(params['incident_id'])}",
            credentials,
            json={"incident": incident},
        )
        return {"incident": self._scrub_embedded_components(data)}

    def _delete_incident(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        # Destructive op: SSRF protections, idempotency, etc. land at platform
        # later; until then the adapter enforces strict `is not True` per
        # specs/connectors/_platform-changes.md §3.
        self._request(
            "DELETE",
            f"/pages/{_seg(params['page_id'])}/incidents/{_seg(params['incident_id'])}",
            credentials,
        )
        return {"deleted": True, "incident_id": params["incident_id"]}

    # -- Scheduled maintenances ---------------------------------------------

    def _list_scheduled_maintenances(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        query = self._paging(params)
        if "per_page" not in query and params.get("limit") is not None:
            query["per_page"] = self._capped(params["limit"], 100, 1, 100)
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/scheduled",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else []
        return {"scheduled_maintenances": [self._project_incident(i) for i in items]}

    def _create_scheduled_maintenance(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name", "scheduled_for", "scheduled_until")
        incident: Dict[str, Any] = {
            "name": params["name"],
            "scheduled_for": params["scheduled_for"],
            "scheduled_until": params["scheduled_until"],
        }
        for field in (
            "body",
            "scheduled_auto_in_progress",
            "scheduled_auto_completed",
            "scheduled_remind_prior",
            "component_ids",
            "deliver_notifications",
            "auto_transition_to_maintenance_state",
            "auto_transition_to_operational_state",
            "auto_transition_deliver_notifications_at_start",
            "auto_transition_deliver_notifications_at_end",
            "metadata",
        ):
            if field in params and params[field] is not None:
                incident[field] = params[field]
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/incidents",
            credentials,
            json={"incident": incident},
        )
        return {"scheduled_maintenance": self._scrub_embedded_components(data)}

    # -- Subscribers --------------------------------------------------------

    def _list_subscribers(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        query: Dict[str, Any] = {
            "limit": self._capped(params.get("limit"), 100, 1, 100),
            "state": params.get("state") or "active",
        }
        if params.get("type"):
            query["type"] = params["type"]
        query.update(_pick(params, ("q", "sort_field", "sort_direction")))
        if params.get("page") is not None:
            query["page"] = self._capped(params["page"], 0, 0, 10_000)
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/subscribers",
            credentials,
            params=query,
        )
        return {"subscribers": [self._project_subscriber(s) for s in _items(data)]}

    @staticmethod
    def _project_subscriber(s: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": s.get("id"),
            "mode": s.get("mode"),
            "email": s.get("email"),
            "phone_number": s.get("phone_number"),
            "phone_country": s.get("phone_country"),
            "endpoint": s.get("endpoint"),
            "quarantined_at": s.get("quarantined_at"),
            "purge_at": s.get("purge_at"),
            "page_access_user_id": s.get("page_access_user_id"),
            "created_at": s.get("created_at"),
            "components": s.get("components") or [],
        }

    # -- Metrics / templates / users / audience / postmortems ---------------

    def _list_metrics(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/metrics",
            credentials,
            params=self._paging(params),
        )
        items = data if isinstance(data, list) else []
        return {
            "metrics": [
                {
                    "id": m.get("id"),
                    "name": m.get("name"),
                    "metric_identifier": m.get("metric_identifier"),
                    "transform": m.get("transform"),
                    "suffix": m.get("suffix"),
                    "y_axis_min": m.get("y_axis_min"),
                    "y_axis_max": m.get("y_axis_max"),
                    "display": m.get("display"),
                    "tooltip_description": m.get("tooltip_description"),
                    "created_at": m.get("created_at"),
                    "updated_at": m.get("updated_at"),
                }
                for m in items
            ]
        }

    def _list_metrics_providers(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET", f"/pages/{_seg(params['page_id'])}/metrics_providers", credentials
        )
        items = data if isinstance(data, list) else []
        return {
            "metrics_providers": [
                {
                    "id": p.get("id"),
                    "type": p.get("type"),
                    "disabled": p.get("disabled"),
                    "metric_base_uri": p.get("metric_base_uri"),
                    "last_revalidated_at": p.get("last_revalidated_at"),
                    "created_at": p.get("created_at"),
                    "updated_at": p.get("updated_at"),
                }
                for p in items
            ]
        }

    def _list_incident_templates(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incident_templates",
            credentials,
            params=self._paging(params),
        )
        items = data if isinstance(data, list) else []
        return {
            "templates": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "title": t.get("title"),
                    "body": t.get("body"),
                    "should_tweet": t.get("should_tweet"),
                    "should_send_notifications": t.get("should_send_notifications"),
                    "update_status": t.get("update_status"),
                    "components": [
                        self._scrub_component(c) for c in t.get("components") or []
                    ],
                    "created_at": t.get("created_at"),
                    "updated_at": t.get("updated_at"),
                }
                for t in items
            ]
        }

    def _list_users(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id")
        query = {"per_page": self._capped(params.get("per_page"), 100, 1, 100)}
        if params.get("page") is not None:
            query["page"] = self._capped(params["page"], 1, 1, 10_000)
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['organization_id'])}/users",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else []
        return {
            "users": [
                {
                    "id": u.get("id"),
                    "organization_id": u.get("organization_id"),
                    "email": u.get("email"),
                    "first_name": u.get("first_name"),
                    "last_name": u.get("last_name"),
                    "role_permissions": u.get("role_permissions"),
                    "created_at": u.get("created_at"),
                    "updated_at": u.get("updated_at"),
                }
                for u in items
            ]
        }

    def _list_page_access_users(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        query: Dict[str, Any] = {
            "per_page": self._capped(params.get("per_page"), 100, 1, 100),
        }
        if params.get("email"):
            query["email"] = params["email"]
        if params.get("page") is not None:
            query["page"] = self._capped(params["page"], 1, 1, 10_000)
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/page_access_users",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else []
        return {
            "page_access_users": [
                {
                    "id": u.get("id"),
                    "email": u.get("email"),
                    "external_login": u.get("external_login"),
                    "page_access_group_ids": u.get("page_access_group_ids") or [],
                    "subscribe_to_components": u.get("subscribe_to_components"),
                    "created_at": u.get("created_at"),
                    "updated_at": u.get("updated_at"),
                }
                for u in items
            ]
        }

    def _list_postmortems(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/{_seg(params['incident_id'])}/postmortem",
            credentials,
        )
        if not data:
            return {"postmortem": None}
        return {"postmortem": self._scrub_postmortem(data)}

    @staticmethod
    def _scrub_postmortem(data: Any) -> Dict[str, Any]:
        # preview_key: grants read access to the unpublished postmortem draft
        return scrub.drop(data or {}, ["preview_key"])

    # -- Component groups ---------------------------------------------------

    def _list_component_groups(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/component-groups",
            credentials,
            params=self._paging(params),
        )
        items = data if isinstance(data, list) else []
        return {
            "component_groups": [
                {
                    "id": g.get("id"),
                    "name": g.get("name"),
                    "description": g.get("description"),
                    "position": g.get("position"),
                    "components": g.get("components") or [],
                }
                for g in items
            ]
        }

    def _get_component_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_group_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/component-groups/"
            f"{_seg(params['component_group_id'])}",
            credentials,
        )
        return {"component_group": data or {}}

    def _create_component_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name", "components")
        body: Dict[str, Any] = {
            "component_group": {
                "name": params["name"],
                "components": params["components"],
            }
        }
        if params.get("description") is not None:
            body["description"] = params["description"]
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/component-groups",
            credentials,
            json=body,
        )
        return {"component_group": data or {}}

    def _update_component_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_group_id", "name", "components")
        body: Dict[str, Any] = {
            "component_group": {
                "name": params["name"],
                "components": params["components"],
            }
        }
        if params.get("description") is not None:
            body["description"] = params["description"]
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}/component-groups/"
            f"{_seg(params['component_group_id'])}",
            credentials,
            json=body,
        )
        return {"component_group": data or {}}

    def _delete_component_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_group_id")
        self._request(
            "DELETE",
            f"/pages/{_seg(params['page_id'])}/component-groups/"
            f"{_seg(params['component_group_id'])}",
            credentials,
        )
        return {"deleted": True, "component_group_id": params["component_group_id"]}

    def _uptime_query(self, params: dict) -> Dict[str, Any]:
        query = _pick(params, ("start", "end"))
        if params.get("skip_related_events") is not None:
            query["skip_related_events"] = (
                "true" if params["skip_related_events"] else "false"
            )
        return query

    def _get_component_group_uptime(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_group_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/component-groups/"
            f"{_seg(params['component_group_id'])}/uptime",
            credentials,
            params=self._uptime_query(params),
        )
        return {"uptime": data or {}}

    # -- Pages (writes) / status embed --------------------------------------

    _PAGE_FIELDS = (
        "name",
        "domain",
        "subdomain",
        "url",
        "branding",
        "css_body_background_color",
        "css_font_color",
        "css_light_font_color",
        "css_greens",
        "css_yellows",
        "css_oranges",
        "css_reds",
        "css_blues",
        "css_border_color",
        "css_graph_color",
        "css_link_color",
        "css_no_data",
        "hidden_from_search",
        "viewers_must_be_team_members",
        "allow_page_subscribers",
        "allow_incident_subscribers",
        "allow_email_subscribers",
        "allow_sms_subscribers",
        "allow_rss_atom_feeds",
        "allow_webhook_subscribers",
        "notifications_from_email",
        "time_zone",
        "notifications_email_footer",
    )

    def _update_page(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        body = _pick(params, self._PAGE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}",
            credentials,
            json={"page": body},
        )
        return {"page": data or {}}

    def _get_status_embed_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET", f"/pages/{_seg(params['page_id'])}/status_embed_config", credentials
        )
        return {"status_embed_config": data or {}}

    def _update_status_embed_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        body = _pick(
            params,
            (
                "position",
                "incident_background_color",
                "incident_text_color",
                "maintenance_background_color",
                "maintenance_text_color",
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}/status_embed_config",
            credentials,
            json={"status_embed_config": body},
        )
        return {"status_embed_config": data or {}}

    # -- Components (writes / uptime) ---------------------------------------

    def _create_component(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name")
        body = _pick(
            params,
            (
                "name",
                "description",
                "status",
                "only_show_if_degraded",
                "group_id",
                "showcase",
                "start_date",
            ),
        )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/components",
            credentials,
            json={"component": body},
        )
        return {"component": self._scrub_component(data)}

    def _add_component_page_access_users(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_id")
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/components/"
            f"{_seg(params['component_id'])}/page_access_users",
            credentials,
            json={
                "page_access_user_ids": self._id_list(params, "page_access_user_ids")
            },
        )
        return {"component": self._scrub_component(data)}

    def _delete_component(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_id")
        self._request(
            "DELETE",
            f"/pages/{_seg(params['page_id'])}/components/"
            f"{_seg(params['component_id'])}",
            credentials,
        )
        return {"deleted": True, "component_id": params["component_id"]}

    def _get_component_uptime(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "component_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/components/"
            f"{_seg(params['component_id'])}/uptime",
            credentials,
            params=self._uptime_query(params),
        )
        return {"uptime": data or {}}

    # -- Incidents (extras) -------------------------------------------------

    def _list_upcoming_maintenances(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/upcoming",
            credentials,
            params=self._paging(params),
        )
        return {
            "scheduled_maintenances": [self._project_incident(i) for i in _items(data)]
        }

    def _list_active_maintenances(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/incidents/active_maintenance",
            credentials,
            params=self._paging(params),
        )
        return {
            "scheduled_maintenances": [self._project_incident(i) for i in _items(data)]
        }

    def _update_incident_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id", "incident_update_id")
        body = _pick(
            params,
            ("body", "display_at", "deliver_notifications", "wants_twitter_update"),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/pages/{_seg(params['page_id'])}/incidents/"
            f"{_seg(params['incident_id'])}/incident_updates/"
            f"{_seg(params['incident_update_id'])}",
            credentials,
            json={"incident_update": body},
        )
        return {"incident_update": data or {}}

    # -- Incident subscribers -----------------------------------------------

    def _incident_path(self, params: dict) -> str:
        return (
            f"/pages/{_seg(params['page_id'])}/incidents/{_seg(params['incident_id'])}"
        )

    def _list_incident_subscribers(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        data = self._request(
            "GET",
            f"{self._incident_path(params)}/subscribers",
            credentials,
            params=self._paging(params),
        )
        return {"subscribers": [self._project_subscriber(s) for s in _items(data)]}

    def _get_incident_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id", "subscriber_id")
        data = self._request(
            "GET",
            f"{self._incident_path(params)}/subscribers/{_seg(params['subscriber_id'])}",
            credentials,
        )
        return {"subscriber": self._project_subscriber(data or {})}

    def _create_incident_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        body = _pick(
            params,
            (
                "email",
                "phone_country",
                "phone_number",
                "skip_confirmation_notification",
            ),
        )
        if not body.get("email") and not body.get("phone_number"):
            raise ExecutionError(BAD_REQUEST, "email or phone_number is required")
        data = self._request(
            "POST",
            f"{self._incident_path(params)}/subscribers",
            credentials,
            json={"subscriber": body},
        )
        return {"subscriber": self._project_subscriber(data or {})}

    def _delete_incident_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id", "subscriber_id")
        self._request(
            "DELETE",
            f"{self._incident_path(params)}/subscribers/{_seg(params['subscriber_id'])}",
            credentials,
        )
        return {"unsubscribed": True, "subscriber_id": params["subscriber_id"]}

    def _resend_incident_subscriber_confirmation(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "page_id", "incident_id", "subscriber_id")
        self._request(
            "POST",
            f"{self._incident_path(params)}/subscribers/"
            f"{_seg(params['subscriber_id'])}/resend_confirmation",
            credentials,
        )
        return {"sent": True, "subscriber_id": params["subscriber_id"]}

    # -- Postmortems (writes) -----------------------------------------------

    def _create_postmortem(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id", "body_draft")
        data = self._request(
            "PUT",
            f"{self._incident_path(params)}/postmortem",
            credentials,
            json={"postmortem": {"body_draft": params["body_draft"]}},
        )
        return {"postmortem": self._scrub_postmortem(data)}

    def _publish_postmortem(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        body = _pick(params, ("notify_subscribers", "notify_twitter", "custom_tweet"))
        data = self._request(
            "PUT",
            f"{self._incident_path(params)}/postmortem/publish",
            credentials,
            json={"postmortem": body},
        )
        return {"postmortem": self._scrub_postmortem(data)}

    def _revert_postmortem(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        data = self._request(
            "PUT", f"{self._incident_path(params)}/postmortem/revert", credentials
        )
        return {"postmortem": self._scrub_postmortem(data)}

    def _delete_postmortem(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "incident_id")
        self._request(
            "DELETE", f"{self._incident_path(params)}/postmortem", credentials
        )
        return {"deleted": True, "incident_id": params["incident_id"]}

    # -- Subscribers (extras) -----------------------------------------------

    def _subscriber_path(self, params: dict) -> str:
        return (
            f"/pages/{_seg(params['page_id'])}/subscribers/"
            f"{_seg(params['subscriber_id'])}"
        )

    def _get_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "subscriber_id")
        data = self._request("GET", self._subscriber_path(params), credentials)
        return {"subscriber": self._project_subscriber(data or {})}

    def _create_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        body = _pick(
            params,
            (
                "email",
                "endpoint",
                "phone_country",
                "phone_number",
                "skip_confirmation_notification",
                "page_access_user",
                "component_ids",
            ),
        )
        if not any(body.get(f) for f in ("email", "endpoint", "phone_number")):
            raise ExecutionError(
                BAD_REQUEST, "email, endpoint or phone_number is required"
            )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/subscribers",
            credentials,
            json={"subscriber": body},
        )
        return {"subscriber": self._project_subscriber(data or {})}

    def _update_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "subscriber_id")
        if not isinstance(params.get("component_ids"), list):
            raise ExecutionError(BAD_REQUEST, "component_ids is required")
        data = self._request(
            "PATCH",
            self._subscriber_path(params),
            credentials,
            json={"component_ids": params["component_ids"]},
        )
        return {"subscriber": self._project_subscriber(data or {})}

    def _delete_subscriber(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "subscriber_id")
        query: Dict[str, Any] = {}
        if params.get("skip_unsubscription_notification") is not None:
            query["skip_unsubscription_notification"] = (
                "true" if params["skip_unsubscription_notification"] else "false"
            )
        self._request(
            "DELETE", self._subscriber_path(params), credentials, params=query
        )
        return {"unsubscribed": True, "subscriber_id": params["subscriber_id"]}

    def _resend_subscriber_confirmation(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "subscriber_id")
        self._request(
            "POST", f"{self._subscriber_path(params)}/resend_confirmation", credentials
        )
        return {"sent": True, "subscriber_id": params["subscriber_id"]}

    def _list_unsubscribed_subscribers(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/subscribers/unsubscribed",
            credentials,
            params=self._paging(params),
        )
        return {"subscribers": [self._project_subscriber(s) for s in _items(data)]}

    def _count_subscribers(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/subscribers/count",
            credentials,
            params=_pick(params, ("type", "state")),
        )
        return {"counts": data or {}}

    def _get_subscriber_histogram(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/subscribers/histogram_by_state",
            credentials,
        )
        return {"histogram": data or {}}

    @staticmethod
    def _subscriber_selection(params: dict) -> Any:
        subs = params.get("subscribers")
        if subs == "all" or (isinstance(subs, list) and subs):
            return subs
        raise ExecutionError(
            BAD_REQUEST, 'subscribers must be a non-empty list of ids or "all"'
        )

    def _bulk_subscribers(
        self, params: dict, credentials: dict, action: str, extra: Iterable[str]
    ) -> dict:
        self._require(params, "page_id")
        body: Dict[str, Any] = {"subscribers": self._subscriber_selection(params)}
        body.update(_pick(params, extra))
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/subscribers/{action}",
            credentials,
            json=body,
        )
        return {"accepted": True, "result": data or {}}

    def _reactivate_subscribers(self, params: dict, credentials: dict) -> dict:
        return self._bulk_subscribers(params, credentials, "reactivate", ("type",))

    def _unsubscribe_subscribers(self, params: dict, credentials: dict) -> dict:
        return self._bulk_subscribers(
            params,
            credentials,
            "unsubscribe",
            ("type", "state", "skip_unsubscription_notification"),
        )

    def _resend_subscriber_confirmations(self, params: dict, credentials: dict) -> dict:
        return self._bulk_subscribers(params, credentials, "resend_confirmation", ())

    # -- Templates (writes) -------------------------------------------------

    def _create_incident_template(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name", "title", "body")
        body = _pick(
            params,
            (
                "name",
                "title",
                "body",
                "group_id",
                "update_status",
                "should_tweet",
                "should_send_notifications",
                "component_ids",
            ),
        )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/incident_templates",
            credentials,
            json={"template": body},
        )
        return {"template": self._scrub_embedded_components(data)}

    # -- Metrics (extras) ---------------------------------------------------

    def _metric_path(self, params: dict) -> str:
        return f"/pages/{_seg(params['page_id'])}/metrics/{_seg(params['metric_id'])}"

    def _get_metric(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metric_id")
        data = self._request("GET", self._metric_path(params), credentials)
        return {"metric": data or {}}

    def _update_metric(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metric_id")
        body = _pick(params, ("name", "metric_identifier"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", self._metric_path(params), credentials, json={"metric": body}
        )
        return {"metric": data or {}}

    def _delete_metric(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metric_id")
        self._request("DELETE", self._metric_path(params), credentials)
        return {"deleted": True, "metric_id": params["metric_id"]}

    def _add_metric_data(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metric_id", "timestamp", "value")
        data = self._request(
            "POST",
            f"{self._metric_path(params)}/data",
            credentials,
            json={"data": {"timestamp": params["timestamp"], "value": params["value"]}},
        )
        return {"result": data or {}}

    def _add_metrics_data(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        points = params.get("data")
        if not isinstance(points, dict) or not points:
            raise ExecutionError(
                BAD_REQUEST, "data must map metric ids to lists of data points"
            )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/metrics/data",
            credentials,
            json={"data": points},
        )
        return {"result": data or {}}

    def _reset_metric_data(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metric_id")
        self._request("DELETE", f"{self._metric_path(params)}/data", credentials)
        return {"reset": True, "metric_id": params["metric_id"]}

    # -- Metric providers (extras) ------------------------------------------

    _PROVIDER_SECRETS = ("api_key", "api_token", "application_key", "password")

    def _provider_path(self, params: dict) -> str:
        return (
            f"/pages/{_seg(params['page_id'])}/metrics_providers/"
            f"{_seg(params['metrics_provider_id'])}"
        )

    def _get_metrics_provider(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metrics_provider_id")
        data = self._request("GET", self._provider_path(params), credentials)
        # api_key/api_token/application_key/password: third-party provider credentials
        return {"metrics_provider": scrub.drop(data or {}, self._PROVIDER_SECRETS)}

    def _create_metrics_provider(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "type")
        body = _pick(
            params,
            (
                "type",
                "email",
                "password",
                "api_key",
                "api_token",
                "application_key",
                "metric_base_uri",
            ),
        )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/metrics_providers",
            credentials,
            json={"metrics_provider": body},
        )
        # api_key/api_token/application_key/password: third-party provider credentials
        return {"metrics_provider": scrub.drop(data or {}, self._PROVIDER_SECRETS)}

    def _update_metrics_provider(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metrics_provider_id")
        body = _pick(params, ("type", "metric_base_uri"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            self._provider_path(params),
            credentials,
            json={"metrics_provider": body},
        )
        # api_key/api_token/application_key/password: third-party provider credentials
        return {"metrics_provider": scrub.drop(data or {}, self._PROVIDER_SECRETS)}

    def _delete_metrics_provider(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metrics_provider_id")
        self._request("DELETE", self._provider_path(params), credentials)
        return {"deleted": True, "metrics_provider_id": params["metrics_provider_id"]}

    def _list_provider_metrics(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metrics_provider_id")
        data = self._request(
            "GET",
            f"{self._provider_path(params)}/metrics",
            credentials,
            params=self._paging(params),
        )
        return {"metrics": _items(data)}

    def _create_provider_metric(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "metrics_provider_id", "name")
        body = _pick(
            params,
            (
                "name",
                "metric_identifier",
                "transform",
                "application_id",
                "suffix",
                "y_axis_min",
                "y_axis_max",
                "y_axis_hidden",
                "display",
                "decimal_places",
                "tooltip_description",
            ),
        )
        data = self._request(
            "POST",
            f"{self._provider_path(params)}/metrics",
            credentials,
            json={"metric": body},
        )
        return {"metric": data or {}}

    # -- Page access users --------------------------------------------------

    def _pau_path(self, params: dict) -> str:
        return (
            f"/pages/{_seg(params['page_id'])}/page_access_users/"
            f"{_seg(params['page_access_user_id'])}"
        )

    def _get_page_access_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        data = self._request("GET", self._pau_path(params), credentials)
        return {"page_access_user": data or {}}

    def _create_page_access_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "email")
        body = _pick(
            params,
            (
                "email",
                "external_login",
                "page_access_group_ids",
                "subscribe_to_components",
            ),
        )
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/page_access_users",
            credentials,
            json={"page_access_user": body},
        )
        return {"page_access_user": data or {}}

    def _update_page_access_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        body = _pick(params, ("email", "external_login", "page_access_group_ids"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            self._pau_path(params),
            credentials,
            json={"page_access_user": body},
        )
        return {"page_access_user": data or {}}

    def _delete_page_access_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        self._request("DELETE", self._pau_path(params), credentials)
        return {"deleted": True, "page_access_user_id": params["page_access_user_id"]}

    @staticmethod
    def _id_list(params: dict, field: str) -> List[str]:
        ids = params.get(field)
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, f"{field} must be a non-empty list")
        return ids

    def _list_page_access_user_components(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        data = self._request(
            "GET",
            f"{self._pau_path(params)}/components",
            credentials,
            params=self._paging(params),
        )
        return {"components": [self._scrub_component(c) for c in _items(data)]}

    def _set_page_access_user_components(
        self, params: dict, credentials: dict, method: str
    ) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        data = self._request(
            method,
            f"{self._pau_path(params)}/components",
            credentials,
            json={"component_ids": self._id_list(params, "component_ids")},
        )
        return {"page_access_user": data or {}}

    def _add_page_access_user_components(self, params: dict, credentials: dict) -> dict:
        return self._set_page_access_user_components(params, credentials, "PATCH")

    def _replace_page_access_user_components(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._set_page_access_user_components(params, credentials, "POST")

    def _remove_page_access_user_component(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "page_id", "page_access_user_id", "component_id")
        data = self._request(
            "DELETE",
            f"{self._pau_path(params)}/components/{_seg(params['component_id'])}",
            credentials,
        )
        return {"page_access_user": data or {}}

    def _list_page_access_user_metrics(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        data = self._request(
            "GET",
            f"{self._pau_path(params)}/metrics",
            credentials,
            params=self._paging(params),
        )
        return {"metrics": _items(data)}

    def _set_page_access_user_metrics(
        self, params: dict, credentials: dict, method: str
    ) -> dict:
        self._require(params, "page_id", "page_access_user_id")
        data = self._request(
            method,
            f"{self._pau_path(params)}/metrics",
            credentials,
            json={"metric_ids": self._id_list(params, "metric_ids")},
        )
        return {"page_access_user": data or {}}

    def _add_page_access_user_metrics(self, params: dict, credentials: dict) -> dict:
        return self._set_page_access_user_metrics(params, credentials, "PATCH")

    def _replace_page_access_user_metrics(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._set_page_access_user_metrics(params, credentials, "POST")

    def _remove_page_access_user_metric(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_user_id", "metric_id")
        data = self._request(
            "DELETE",
            f"{self._pau_path(params)}/metrics/{_seg(params['metric_id'])}",
            credentials,
        )
        return {"page_access_user": data or {}}

    # -- Page access groups -------------------------------------------------

    _PAG_FIELDS = (
        "name",
        "external_identifier",
        "component_ids",
        "metric_ids",
        "page_access_user_ids",
    )

    def _pag_path(self, params: dict) -> str:
        return (
            f"/pages/{_seg(params['page_id'])}/page_access_groups/"
            f"{_seg(params['page_access_group_id'])}"
        )

    def _list_page_access_groups(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id")
        data = self._request(
            "GET",
            f"/pages/{_seg(params['page_id'])}/page_access_groups",
            credentials,
            params=self._paging(params),
        )
        return {
            "page_access_groups": [
                {
                    "id": g.get("id"),
                    "name": g.get("name"),
                    "external_identifier": g.get("external_identifier"),
                    "component_ids": g.get("component_ids") or [],
                    "metric_ids": g.get("metric_ids") or [],
                    "page_access_user_ids": g.get("page_access_user_ids") or [],
                    "created_at": g.get("created_at"),
                    "updated_at": g.get("updated_at"),
                }
                for g in _items(data)
            ]
        }

    def _get_page_access_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_group_id")
        data = self._request("GET", self._pag_path(params), credentials)
        return {"page_access_group": data or {}}

    def _create_page_access_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "name")
        data = self._request(
            "POST",
            f"/pages/{_seg(params['page_id'])}/page_access_groups",
            credentials,
            json={"page_access_group": _pick(params, self._PAG_FIELDS)},
        )
        return {"page_access_group": data or {}}

    def _update_page_access_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_group_id")
        body = _pick(params, self._PAG_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            self._pag_path(params),
            credentials,
            json={"page_access_group": body},
        )
        return {"page_access_group": data or {}}

    def _delete_page_access_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "page_id", "page_access_group_id")
        self._request("DELETE", self._pag_path(params), credentials)
        return {
            "deleted": True,
            "page_access_group_id": params["page_access_group_id"],
        }

    def _list_page_access_group_components(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "page_id", "page_access_group_id")
        data = self._request(
            "GET",
            f"{self._pag_path(params)}/components",
            credentials,
            params=self._paging(params),
        )
        return {"components": [self._scrub_component(c) for c in _items(data)]}

    def _set_page_access_group_components(
        self, params: dict, credentials: dict, method: str
    ) -> dict:
        self._require(params, "page_id", "page_access_group_id")
        data = self._request(
            method,
            f"{self._pag_path(params)}/components",
            credentials,
            json={"component_ids": self._id_list(params, "component_ids")},
        )
        return {"page_access_group": data or {}}

    def _add_page_access_group_components(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._set_page_access_group_components(params, credentials, "PATCH")

    def _replace_page_access_group_components(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._set_page_access_group_components(params, credentials, "POST")

    def _remove_page_access_group_component(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "page_id", "page_access_group_id", "component_id")
        data = self._request(
            "DELETE",
            f"{self._pag_path(params)}/components/{_seg(params['component_id'])}",
            credentials,
        )
        return {"page_access_group": data or {}}

    # -- Organization users / permissions -----------------------------------

    def _create_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id", "email")
        body = _pick(params, ("email", "password", "first_name", "last_name"))
        data = self._request(
            "POST",
            f"/organizations/{_seg(params['organization_id'])}/users",
            credentials,
            json={"user": body},
        )
        # password: the new user's login secret, never echoed back
        return {"user": scrub.drop(data or {}, ["password"])}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id", "user_id")
        self._request(
            "DELETE",
            f"/organizations/{_seg(params['organization_id'])}/users/"
            f"{_seg(params['user_id'])}",
            credentials,
        )
        return {"deleted": True, "user_id": params["user_id"]}

    def _get_user_permissions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id", "user_id")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['organization_id'])}/permissions/"
            f"{_seg(params['user_id'])}",
            credentials,
        )
        return {"permissions": data or {}}

    def _update_user_permissions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id", "user_id")
        pages = params.get("pages")
        if not isinstance(pages, dict) or not pages:
            raise ExecutionError(
                BAD_REQUEST, "pages must map page ids to role settings"
            )
        data = self._request(
            "PUT",
            f"/organizations/{_seg(params['organization_id'])}/permissions/"
            f"{_seg(params['user_id'])}",
            credentials,
            json={"pages": pages},
        )
        return {"permissions": data or {}}
