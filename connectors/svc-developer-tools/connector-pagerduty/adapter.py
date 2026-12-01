"""PagerDuty adapter: pure business logic for the PagerDuty REST API v2.

Handlers with bespoke response shaping live on ``PagerDutyAdapter``; the rest
of the REST surface is routed through the declarative table in
``operations.py``. Responses that echo credential material (integration keys,
webhook signing secrets, OAuth client secrets, workflow connection secrets)
are masked before they are returned.
Auth: OAuth 2.0 Bearer token via access_token (classic read/write scopes).
"""

import re
from typing import Any, Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

from operations import OPS

BASE_URL = "https://api.pagerduty.com"

_PAGE_KEYS = ("limit", "offset", "more", "total", "next_cursor", "first", "last")
_MAX_CSV_BYTES = 1_000_000


class _PagerDutyHTTPClient(HTTPClient):
    """HTTPClient with PagerDuty-specific 400 error.message parsing."""

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 400:
            try:
                body = resp.json()
                msg = (
                    body.get("error", {}).get("message")
                    or body.get("message")
                    or "bad request"
                )
            except ValueError:
                msg = "bad request"
            return ExecutionError(BAD_REQUEST, msg)
        return super()._classify_response(resp, extra_ok)


class PagerDutyAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = _PagerDutyHTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "pagerduty.get_current_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Identity / Verify
            "pagerduty.get_current_user": self._get_current_user,
            # Incidents
            "pagerduty.incidents.list": self._list_incidents,
            "pagerduty.incidents.get": self._get_incident,
            "pagerduty.incidents.create": self._create_incident,
            "pagerduty.incidents.update": self._update_incident,
            "pagerduty.incidents.add_note": self._add_note,
            # Services
            "pagerduty.services.list": self._list_services,
            "pagerduty.services.get": self._get_service,
            # Escalation Policies
            "pagerduty.escalation_policies.list": self._list_escalation_policies,
            "pagerduty.escalation_policies.get": self._get_escalation_policy,
            # Schedules / On-Call
            "pagerduty.schedules.list": self._list_schedules,
            "pagerduty.schedules.get_on_call": self._get_on_call,
            # Change Events
            "pagerduty.change_events.create": self._create_change_event,
            # Users
            "pagerduty.users.list": self._list_users,
            "pagerduty.users.get": self._get_user,
            # Teams
            "pagerduty.teams.list": self._list_teams,
            "pagerduty.teams.get": self._get_team,
            # On-Call
            "pagerduty.oncalls.list": self._list_oncalls,
            # Log entries
            "pagerduty.log_entries.list": self._list_log_entries,
            "pagerduty.log_entries.get": self._get_log_entry,
            # Notifications
            "pagerduty.notifications.list": self._list_notifications,
            # Priorities
            "pagerduty.priorities.list": self._list_priorities,
            # Incidents extras
            "pagerduty.incidents.snooze": self._snooze_incident,
            "pagerduty.incidents.list_alerts": self._list_incident_alerts,
            # Maintenance windows
            "pagerduty.maintenance_windows.list": self._list_maintenance_windows,
            "pagerduty.maintenance_windows.create": self._create_maintenance_window,
            # Composite request bodies
            "pagerduty.incidents.bulk_update": self._bulk_update_incidents,
            "pagerduty.incidents.bulk_update_alerts": self._bulk_update_alerts,
            "pagerduty.incidents.create_responder_request": self._create_responder_request,
            "pagerduty.incidents.cancel_responder_requests": (
                self._cancel_responder_requests
            ),
            "pagerduty.service_dependencies.associate": self._associate_dependencies,
            "pagerduty.service_dependencies.disassociate": (
                self._disassociate_dependencies
            ),
            "pagerduty.tags.change_entity_tags": self._change_entity_tags,
            "pagerduty.webhook_subscriptions.create": self._create_webhook_subscription,
            "pagerduty.templates.render": self._render_template,
            "pagerduty.automation_actions.invoke": self._invoke_automation_action,
            "pagerduty.enrichment.upload_records_csv": self._upload_enrichment_csv,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        op = OPS.get(capability)
        if op:
            return self._run(op, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def _run(self, op, params: dict, credentials: dict) -> dict:
        path = _PATH_PARAM.sub(lambda m: _seg(_required(params, m.group(1))), op.path)
        query = _build_query(op, params)
        body = _build_body(op, params)
        kwargs: dict[str, Any] = {}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
        if op.actor:
            kwargs["from_email"] = self._resolve_from_email(credentials)
        data = self._do_request(op.method, path, credentials, **kwargs)
        return _shape(op, data)

    def _do_request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Make an authenticated request to the PagerDuty API v2.

        Writes against /incidents (POST/PUT/DELETE) require a ``From: <email>``
        header to identify the actor for audit. The caller passes
        ``from_email=<addr>`` to inject it; we never inject implicitly so the
        helper stays a thin transport.
        """
        from_email = kwargs.pop("from_email", None)
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        if from_email:
            headers["From"] = from_email
        resp = self.http.request(method, path, headers=headers, **kwargs)

        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _resolve_from_email(self, credentials: dict) -> Optional[str]:
        """Resolve the ``From`` header value for write operations.

        Priority:
        1. Explicit ``credentials['from_email']`` if present.
        2. ``email`` from ``GET /users/me`` (cached on the adapter instance for
           the duration of a single ``execute()`` to avoid re-fetching across
           chained writes — but adapters are short-lived per gRPC call so the
           cache is per-call in practice).

        Returns ``None`` if neither source yields an email; the caller writes
        without a ``From`` header and PagerDuty will return its own 400.
        """
        explicit = credentials.get("from_email")
        if explicit:
            return explicit
        try:
            data = self._do_request("GET", "/users/me", credentials)
            return data.get("user", {}).get("email")
        except ExecutionError:
            # If /users/me fails, surface the original write error instead of
            # this lookup error. Returning None lets the write proceed and
            # PagerDuty reject with a clearer message.
            return None

    # --- Identity / Verify ---

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        """Return the authenticated user (GET /users/me)."""
        data = self._do_request("GET", "/users/me", credentials)
        u = data.get("user", {})
        return {
            "user": {
                "id": u.get("id"),
                "name": u.get("name"),
                "email": u.get("email"),
                "role": u.get("role"),
                "time_zone": u.get("time_zone"),
                "html_url": u.get("html_url"),
            }
        }

    # --- Incidents ---

    def _list_incidents(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("statuses"):
            query["statuses[]"] = params["statuses"]
        if params.get("service_ids"):
            query["service_ids[]"] = params["service_ids"]
        if params.get("urgencies"):
            query["urgencies[]"] = params["urgencies"]
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("sort_by"):
            query["sort_by"] = params["sort_by"]

        data = self._do_request("GET", "/incidents", credentials, params=query)

        incidents = []
        for i in data.get("incidents", []):
            incidents.append(
                {
                    "id": i.get("id"),
                    "incident_number": i.get("incident_number"),
                    "title": i.get("title"),
                    "status": i.get("status"),
                    "urgency": i.get("urgency"),
                    "created_at": i.get("created_at"),
                    "updated_at": i.get("updated_at"),
                    "service": self._extract_ref(i.get("service")),
                    "assigned_to": [
                        self._extract_ref(a.get("assignee"))
                        for a in i.get("assignments", [])
                    ],
                    "escalation_policy": self._extract_ref(i.get("escalation_policy")),
                }
            )
        return {"incidents": incidents}

    def _get_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")

        data = self._do_request("GET", f"/incidents/{_seg(incident_id)}", credentials)
        i = data.get("incident", {})

        return {
            "incident": {
                "id": i.get("id"),
                "incident_number": i.get("incident_number"),
                "title": i.get("title"),
                "description": i.get("description"),
                "status": i.get("status"),
                "urgency": i.get("urgency"),
                "created_at": i.get("created_at"),
                "updated_at": i.get("updated_at"),
                "service": self._extract_ref(i.get("service")),
                "assigned_to": [
                    self._extract_ref(a.get("assignee"))
                    for a in i.get("assignments", [])
                ],
                "escalation_policy": self._extract_ref(i.get("escalation_policy")),
                "teams": [self._extract_ref(t) for t in i.get("teams", [])],
                "priority": self._extract_ref(i.get("priority")),
                "resolve_reason": i.get("resolve_reason"),
                "alert_counts": i.get("alert_counts"),
            }
        }

    def _create_incident(self, params: dict, credentials: dict) -> dict:
        title = params.get("title")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")
        service_id = params.get("service_id")
        if not service_id:
            raise ExecutionError(BAD_REQUEST, "service_id is required")

        body = {
            "incident": {
                "type": "incident",
                "title": title,
                "service": {"id": service_id, "type": "service_reference"},
            }
        }
        incident = body["incident"]
        if params.get("urgency"):
            incident["urgency"] = params["urgency"]
        if params.get("body"):
            incident["body"] = {"type": "incident_body", "details": params["body"]}
        if params.get("escalation_policy_id"):
            incident["escalation_policy"] = {
                "id": params["escalation_policy_id"],
                "type": "escalation_policy_reference",
            }
        if params.get("priority_id"):
            incident["priority"] = {
                "id": params["priority_id"],
                "type": "priority_reference",
            }

        data = self._do_request(
            "POST",
            "/incidents",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        i = data.get("incident", {})

        return {
            "incident": {
                "id": i.get("id"),
                "incident_number": i.get("incident_number"),
                "title": i.get("title"),
                "status": i.get("status"),
            }
        }

    def _update_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")

        incident = {"id": incident_id, "type": "incident_reference"}
        if params.get("status"):
            incident["status"] = params["status"]
        if params.get("urgency"):
            incident["urgency"] = params["urgency"]
        if params.get("title"):
            incident["title"] = params["title"]
        if params.get("escalation_policy_id"):
            incident["escalation_policy"] = {
                "id": params["escalation_policy_id"],
                "type": "escalation_policy_reference",
            }
        if params.get("assignee_ids"):
            incident["assignments"] = [
                {"assignee": {"id": uid, "type": "user_reference"}}
                for uid in params["assignee_ids"]
            ]

        body = {"incident": incident}
        data = self._do_request(
            "PUT",
            f"/incidents/{_seg(incident_id)}",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        i = data.get("incident", {})

        return {
            "incident": {
                "id": i.get("id"),
                "status": i.get("status"),
                "title": i.get("title"),
                "urgency": i.get("urgency"),
            }
        }

    def _add_note(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")
        content = params.get("content")
        if not content:
            raise ExecutionError(BAD_REQUEST, "content is required")

        body = {"note": {"content": content}}
        data = self._do_request(
            "POST",
            f"/incidents/{_seg(incident_id)}/notes",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        note = data.get("note", {})

        return {
            "note": {
                "id": note.get("id"),
                "content": note.get("content"),
                "created_at": note.get("created_at"),
            }
        }

    # --- Services ---

    def _list_services(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]

        data = self._do_request("GET", "/services", credentials, params=query)

        services = []
        for s in data.get("services", []):
            services.append(
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "status": s.get("status"),
                    "created_at": s.get("created_at"),
                    "escalation_policy": self._extract_ref(s.get("escalation_policy")),
                }
            )
        return {"services": services}

    def _get_service(self, params: dict, credentials: dict) -> dict:
        service_id = params.get("service_id")
        if not service_id:
            raise ExecutionError(BAD_REQUEST, "service_id is required")

        data = self._do_request("GET", f"/services/{_seg(service_id)}", credentials)
        s = data.get("service", {})

        return {
            "service": {
                "id": s.get("id"),
                "name": s.get("name"),
                "description": s.get("description"),
                "status": s.get("status"),
                "created_at": s.get("created_at"),
                "updated_at": s.get("updated_at"),
                "escalation_policy": self._extract_ref(s.get("escalation_policy")),
                "teams": [self._extract_ref(t) for t in s.get("teams", [])],
                "alert_creation": s.get("alert_creation"),
                "incident_urgency_rule": s.get("incident_urgency_rule"),
            }
        }

    # --- Escalation Policies ---

    def _list_escalation_policies(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]

        data = self._do_request(
            "GET", "/escalation_policies", credentials, params=query
        )

        policies = []
        for ep in data.get("escalation_policies", []):
            policies.append(
                {
                    "id": ep.get("id"),
                    "name": ep.get("name"),
                    "description": ep.get("description"),
                    "num_loops": ep.get("num_loops"),
                    "teams": [self._extract_ref(t) for t in ep.get("teams", [])],
                }
            )
        return {"escalation_policies": policies}

    def _get_escalation_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = params.get("policy_id")
        if not policy_id:
            raise ExecutionError(BAD_REQUEST, "policy_id is required")

        data = self._do_request(
            "GET", f"/escalation_policies/{_seg(policy_id)}", credentials
        )
        ep = data.get("escalation_policy", {})

        return {
            "escalation_policy": {
                "id": ep.get("id"),
                "name": ep.get("name"),
                "description": ep.get("description"),
                "num_loops": ep.get("num_loops"),
                "escalation_rules": ep.get("escalation_rules", []),
                "teams": [self._extract_ref(t) for t in ep.get("teams", [])],
            }
        }

    # --- Schedules / On-Call ---

    def _list_schedules(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]

        data = self._do_request("GET", "/schedules", credentials, params=query)

        schedules = []
        for s in data.get("schedules", []):
            schedules.append(
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "time_zone": s.get("time_zone"),
                    "escalation_policies": [
                        self._extract_ref(ep) for ep in s.get("escalation_policies", [])
                    ],
                }
            )
        return {"schedules": schedules}

    def _get_on_call(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("schedule_ids"):
            query["schedule_ids[]"] = params["schedule_ids"]
        if params.get("escalation_policy_ids"):
            query["escalation_policy_ids[]"] = params["escalation_policy_ids"]
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]

        data = self._do_request("GET", "/oncalls", credentials, params=query)

        oncalls = []
        for oc in data.get("oncalls", []):
            oncalls.append(
                {
                    "user": self._extract_ref(oc.get("user")),
                    "schedule": self._extract_ref(oc.get("schedule")),
                    "escalation_policy": self._extract_ref(oc.get("escalation_policy")),
                    "escalation_level": oc.get("escalation_level"),
                    "start": oc.get("start"),
                    "end": oc.get("end"),
                }
            )
        return {"oncalls": oncalls}

    # --- Change Events ---

    def _create_change_event(self, params: dict, credentials: dict) -> dict:
        summary = params.get("summary")
        if not summary:
            raise ExecutionError(BAD_REQUEST, "summary is required")
        routing_key = params.get("routing_key")
        if not routing_key:
            raise ExecutionError(BAD_REQUEST, "routing_key is required")

        body = {
            "routing_key": routing_key,
            "payload": {
                "summary": summary,
                "timestamp": params.get("timestamp"),
                "source": params.get("source"),
                "custom_details": params.get("custom_details", {}),
            },
        }
        # Remove None values from payload
        body["payload"] = {k: v for k, v in body["payload"].items() if v is not None}

        # Change events go to the Events API v2 (unauthenticated; uses routing_key in body).
        events_url = "https://events.pagerduty.com/v2/change/enqueue"
        resp = self.http.post(
            events_url,
            headers={"Content-Type": "application/json"},
            json=body,
        )
        return {
            "status": "success",
            "message": resp.json().get("message", "Event processed"),
        }

    # --- Users ---

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("team_ids"):
            query["team_ids[]"] = params["team_ids"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request("GET", "/users", credentials, params=query)
        users = []
        for u in data.get("users", []):
            users.append(
                {
                    "id": u.get("id"),
                    "name": u.get("name"),
                    "email": u.get("email"),
                    "role": u.get("role"),
                    "time_zone": u.get("time_zone"),
                    "teams": [self._extract_ref(t) for t in u.get("teams", [])],
                }
            )
        return {"users": users}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        if not user_id:
            raise ExecutionError(BAD_REQUEST, "user_id is required")
        data = self._do_request("GET", f"/users/{_seg(user_id)}", credentials)
        u = data.get("user", {})
        return {
            "user": {
                "id": u.get("id"),
                "name": u.get("name"),
                "email": u.get("email"),
                "role": u.get("role"),
                "time_zone": u.get("time_zone"),
                "html_url": u.get("html_url"),
                "teams": [self._extract_ref(t) for t in u.get("teams", [])],
            }
        }

    # --- Teams ---

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request("GET", "/teams", credentials, params=query)
        teams = []
        for t in data.get("teams", []):
            teams.append(
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "description": t.get("description"),
                }
            )
        return {"teams": teams}

    def _get_team(self, params: dict, credentials: dict) -> dict:
        team_id = params.get("team_id")
        if not team_id:
            raise ExecutionError(BAD_REQUEST, "team_id is required")
        data = self._do_request("GET", f"/teams/{_seg(team_id)}", credentials)
        t = data.get("team", {})
        return {
            "team": {
                "id": t.get("id"),
                "name": t.get("name"),
                "description": t.get("description"),
                "html_url": t.get("html_url"),
            }
        }

    # --- On-Call ---

    def _list_oncalls(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("schedule_ids"):
            query["schedule_ids[]"] = params["schedule_ids"]
        if params.get("escalation_policy_ids"):
            query["escalation_policy_ids[]"] = params["escalation_policy_ids"]
        if params.get("user_ids"):
            query["user_ids[]"] = params["user_ids"]
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("earliest") is not None:
            query["earliest"] = params["earliest"]
        data = self._do_request("GET", "/oncalls", credentials, params=query)
        oncalls = []
        for oc in data.get("oncalls", []):
            oncalls.append(
                {
                    "user": self._extract_ref(oc.get("user")),
                    "schedule": self._extract_ref(oc.get("schedule")),
                    "escalation_policy": self._extract_ref(oc.get("escalation_policy")),
                    "escalation_level": oc.get("escalation_level"),
                    "start": oc.get("start"),
                    "end": oc.get("end"),
                }
            )
        return {"oncalls": oncalls}

    # --- Log entries ---

    def _list_log_entries(self, params: dict, credentials: dict) -> dict:
        query = {}
        for k, q in (
            ("since", "since"),
            ("until", "until"),
            ("time_zone", "time_zone"),
        ):
            if params.get(k):
                query[q] = params[k]
        if params.get("is_overview") is not None:
            query["is_overview"] = params["is_overview"]
        if params.get("team_ids"):
            query["team_ids[]"] = params["team_ids"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request("GET", "/log_entries", credentials, params=query)
        return {
            "log_entries": [
                {
                    "id": e.get("id"),
                    "type": e.get("type"),
                    "summary": e.get("summary"),
                    "created_at": e.get("created_at"),
                    "incident": self._extract_ref(e.get("incident")),
                    "agent": self._extract_ref(e.get("agent")),
                    "channel": (e.get("channel") or {}).get("type"),
                }
                for e in data.get("log_entries", [])
            ]
        }

    def _get_log_entry(self, params: dict, credentials: dict) -> dict:
        log_entry_id = params.get("log_entry_id")
        if not log_entry_id:
            raise ExecutionError(BAD_REQUEST, "log_entry_id is required")
        data = self._do_request(
            "GET", f"/log_entries/{_seg(log_entry_id)}", credentials
        )
        e = data.get("log_entry", {})
        return {
            "log_entry": {
                "id": e.get("id"),
                "type": e.get("type"),
                "summary": e.get("summary"),
                "created_at": e.get("created_at"),
                "incident": self._extract_ref(e.get("incident")),
                "agent": self._extract_ref(e.get("agent")),
                "channel": e.get("channel"),
                "event_details": e.get("event_details"),
            }
        }

    # --- Notifications ---

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        since = params.get("since")
        until = params.get("until")
        if not since or not until:
            raise ExecutionError(BAD_REQUEST, "since and until are required")
        query = {"since": since, "until": until}
        if params.get("filter"):
            query["filter"] = params["filter"]
        if params.get("time_zone"):
            query["time_zone"] = params["time_zone"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request("GET", "/notifications", credentials, params=query)
        return {
            "notifications": [
                {
                    "id": n.get("id"),
                    "type": n.get("type"),
                    "started_at": n.get("started_at"),
                    "address": n.get("address"),
                    "status": n.get("status"),
                    "user": self._extract_ref(n.get("user")),
                }
                for n in data.get("notifications", [])
            ]
        }

    # --- Priorities ---

    def _list_priorities(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/priorities", credentials)
        return {
            "priorities": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "description": p.get("description"),
                    "color": p.get("color"),
                    "order": p.get("order"),
                }
                for p in data.get("priorities", [])
            ]
        }

    # --- Incidents (extras) ---

    def _snooze_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        duration = params.get("duration")
        if not incident_id or not duration:
            raise ExecutionError(BAD_REQUEST, "incident_id and duration are required")
        data = self._do_request(
            "POST",
            f"/incidents/{_seg(incident_id)}/snooze",
            credentials,
            json={"duration": int(duration)},
            from_email=self._resolve_from_email(credentials),
        )
        i = data.get("incident", {})
        return {
            "incident": {
                "id": i.get("id"),
                "status": i.get("status"),
                "snooze_duration": duration,
            }
        }

    def _list_incident_alerts(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")
        query = {}
        if params.get("statuses"):
            query["statuses[]"] = params["statuses"]
        if params.get("alert_key"):
            query["alert_key"] = params["alert_key"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request(
            "GET", f"/incidents/{_seg(incident_id)}/alerts", credentials, params=query
        )
        return {
            "alerts": [
                {
                    "id": a.get("id"),
                    "alert_key": a.get("alert_key"),
                    "status": a.get("status"),
                    "created_at": a.get("created_at"),
                    "service": self._extract_ref(a.get("service")),
                    "summary": a.get("summary"),
                }
                for a in data.get("alerts", [])
            ]
        }

    # --- Maintenance Windows ---

    def _list_maintenance_windows(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("filter"):
            query["filter"] = params["filter"]
        if params.get("service_ids"):
            query["service_ids[]"] = params["service_ids"]
        if params.get("team_ids"):
            query["team_ids[]"] = params["team_ids"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        data = self._do_request(
            "GET", "/maintenance_windows", credentials, params=query
        )
        return {
            "maintenance_windows": [
                {
                    "id": w.get("id"),
                    "start_time": w.get("start_time"),
                    "end_time": w.get("end_time"),
                    "description": w.get("description"),
                    "services": [self._extract_ref(s) for s in w.get("services", [])],
                    "created_by": self._extract_ref(w.get("created_by")),
                }
                for w in data.get("maintenance_windows", [])
            ]
        }

    def _create_maintenance_window(self, params: dict, credentials: dict) -> dict:
        start_time = params.get("start_time")
        end_time = params.get("end_time")
        services = params.get("services")
        if not start_time or not end_time or not services:
            raise ExecutionError(
                BAD_REQUEST, "start_time, end_time, and services are required"
            )
        window = {
            "type": "maintenance_window",
            "start_time": start_time,
            "end_time": end_time,
            "services": [{"id": sid, "type": "service_reference"} for sid in services],
        }
        if params.get("description"):
            window["description"] = params["description"]
        data = self._do_request(
            "POST",
            "/maintenance_windows",
            credentials,
            json={"maintenance_window": window},
            from_email=self._resolve_from_email(credentials),
        )
        w = data.get("maintenance_window", {})
        return {
            "maintenance_window": {
                "id": w.get("id"),
                "start_time": w.get("start_time"),
                "end_time": w.get("end_time"),
                "description": w.get("description"),
            }
        }

    # --- Composite request bodies ---

    def _bulk_update_incidents(self, params: dict, credentials: dict) -> dict:
        incident_ids = _required(params, "incident_ids")
        changes = {
            k: params[k]
            for k in ("status", "urgency", "resolution", "escalation_level")
            if params.get(k) is not None
        }
        if not changes:
            raise ExecutionError(BAD_REQUEST, "at least one change is required")
        body = {
            "incidents": [
                {"id": iid, "type": "incident_reference", **changes}
                for iid in incident_ids
            ]
        }
        data = self._do_request(
            "PUT",
            "/incidents",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        return {"incidents": data.get("incidents", [])}

    def _bulk_update_alerts(self, params: dict, credentials: dict) -> dict:
        incident_id = _required(params, "incident_id")
        alert_ids = _required(params, "alert_ids")
        alert = {"type": "alert_reference", "status": _required(params, "status")}
        body = {"alerts": [{"id": aid, **alert} for aid in alert_ids]}
        data = self._do_request(
            "PUT",
            f"/incidents/{_seg(incident_id)}/alerts",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        return {"alerts": data.get("alerts", [])}

    @staticmethod
    def _responder_targets(params: dict) -> list:
        targets = [
            {"id": uid, "type": "user_reference"}
            for uid in params.get("user_ids") or []
        ] + [
            {"id": pid, "type": "escalation_policy_reference"}
            for pid in params.get("escalation_policy_ids") or []
        ]
        if not targets:
            raise ExecutionError(
                BAD_REQUEST, "user_ids or escalation_policy_ids is required"
            )
        return targets

    def _create_responder_request(self, params: dict, credentials: dict) -> dict:
        incident_id = _required(params, "incident_id")
        body = {
            "requester_id": _required(params, "requester_id"),
            "message": _required(params, "message"),
            "responder_request_targets": [
                {"responder_request_target": t} for t in self._responder_targets(params)
            ],
        }
        data = self._do_request(
            "POST",
            f"/incidents/{_seg(incident_id)}/responder_requests",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        return {"responder_request": data.get("responder_request")}

    def _cancel_responder_requests(self, params: dict, credentials: dict) -> dict:
        incident_id = _required(params, "incident_id")
        body = {
            "requester_id": _required(params, "requester_id"),
            "responder_request_targets": self._responder_targets(params),
        }
        data = self._do_request(
            "PUT",
            f"/incidents/{_seg(incident_id)}/responder_requests/cancel",
            credentials,
            json=body,
            from_email=self._resolve_from_email(credentials),
        )
        return {"responder_request_targets": data.get("responder_request_targets")}

    @staticmethod
    def _relationships(params: dict) -> dict:
        relationships = []
        for rel in _required(params, "relationships"):
            supporting = rel.get("supporting_service_id")
            dependent = rel.get("dependent_service_id")
            if not supporting or not dependent:
                raise ExecutionError(
                    BAD_REQUEST,
                    "each relationship needs supporting_service_id and "
                    "dependent_service_id",
                )
            relationships.append(
                {
                    "supporting_service": {
                        "id": supporting,
                        "type": rel.get("supporting_service_type", "service"),
                    },
                    "dependent_service": {
                        "id": dependent,
                        "type": rel.get("dependent_service_type", "business_service"),
                    },
                }
            )
        return {"relationships": relationships}

    def _associate_dependencies(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "POST",
            "/service_dependencies/associate",
            credentials,
            json=self._relationships(params),
        )
        return {"relationships": data.get("relationships", [])}

    def _disassociate_dependencies(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "POST",
            "/service_dependencies/disassociate",
            credentials,
            json=self._relationships(params),
        )
        return {"relationships": data.get("relationships", [])}

    def _change_entity_tags(self, params: dict, credentials: dict) -> dict:
        entity_type = _seg(_required(params, "entity_type"))
        entity_id = _seg(_required(params, "entity_id"))
        add = [
            {"type": "tag", "label": label} for label in params.get("add_labels") or []
        ]
        add += [
            {"type": "tag_reference", "id": tid}
            for tid in params.get("add_tag_ids") or []
        ]
        remove = [
            {"type": "tag_reference", "id": tid}
            for tid in params.get("remove_tag_ids") or []
        ]
        if not add and not remove:
            raise ExecutionError(
                BAD_REQUEST, "add_labels, add_tag_ids, or remove_tag_ids is required"
            )
        body = {}
        if add:
            body["add"] = add
        if remove:
            body["remove"] = remove
        self._do_request(
            "POST", f"/{entity_type}/{entity_id}/change_tags", credentials, json=body
        )
        return {"success": True}

    def _create_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        delivery = {"type": "http_delivery_method", "url": _required(params, "url")}
        if params.get("custom_headers"):
            delivery["custom_headers"] = params["custom_headers"]
        filter_type = _required(params, "filter_type")
        subscription = {
            "type": "webhook_subscription",
            "delivery_method": delivery,
            "events": _required(params, "events"),
            "filter": {"type": filter_type},
        }
        if filter_type != "account_reference":
            subscription["filter"]["id"] = _required(params, "filter_id")
        for k in ("description", "active", "oauth_client_id"):
            if params.get(k) is not None:
                subscription[k] = params[k]
        data = self._do_request(
            "POST",
            "/webhook_subscriptions",
            credentials,
            json={"webhook_subscription": subscription},
        )
        # delivery_method.secret is the webhook signing secret.
        return {
            "webhook_subscription": _mask_path(
                data.get("webhook_subscription"), "delivery_method.secret"
            )
        }

    def _render_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(_required(params, "template_id"))
        body: dict = {"incident_id": _required(params, "incident_id")}
        if params.get("status_update_message"):
            body["status_update"] = {"message": params["status_update_message"]}
        if params.get("external") is not None:
            body["external"] = params["external"]
        data = self._do_request(
            "POST", f"/templates/{template_id}/render", credentials, json=body
        )
        return {
            "templated_fields": data.get("templated_fields"),
            "warnings": data.get("warnings"),
            "errors": data.get("errors"),
        }

    def _invoke_automation_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(_required(params, "action_id"))
        metadata = {"incident_id": _required(params, "incident_id")}
        if params.get("alert_id"):
            metadata["alert_id"] = params["alert_id"]
        data = self._do_request(
            "POST",
            f"/automation_actions/actions/{action_id}/invocations",
            credentials,
            json={"invocation": {"metadata": metadata}},
        )
        return {"invocation": data.get("invocation")}

    def _upload_enrichment_csv(self, params: dict, credentials: dict) -> dict:
        schema_id = _seg(_required(params, "schema_id"))
        payload = str(_required(params, "csv")).encode("utf-8")
        if len(payload) > _MAX_CSV_BYTES:
            raise ExecutionError(
                BAD_REQUEST, f"csv is larger than {_MAX_CSV_BYTES} bytes"
            )
        kwargs: dict[str, Any] = {
            "data": payload,
            "headers": {"Content-Type": "text/csv"},
        }
        if params.get("filename"):
            kwargs["params"] = {"filename": params["filename"]}
        return self._do_request(
            "POST", f"/enrichment/schemas/{schema_id}/records", credentials, **kwargs
        )

    # --- Helpers ---

    @staticmethod
    def _extract_ref(obj):
        """Extract id and name/summary from a PagerDuty reference object."""
        if not obj:
            return None
        return {
            "id": obj.get("id"),
            "name": obj.get("summary") or obj.get("name"),
        }


_PATH_PARAM = re.compile(r"{(\w+)}")


def _required(params: dict, name: str) -> Any:
    value = params.get(name)
    if value is None or value == "" or value == []:
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return value


def _seg(value: Any) -> str:
    """Percent-encode one URL path segment so a param can't add path or query."""
    text = str(value)
    if not text.strip() or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _wire(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def _build_query(op, params: dict) -> dict:
    query = {}
    for spec in op.query:
        name, _, wire = spec.partition(":")
        value = params.get(name)
        if value is None or value == "" or value == []:
            continue
        if not wire:
            wire = f"{name}[]" if isinstance(value, list) else name
        query[wire] = (
            [_wire(v) for v in value] if isinstance(value, list) else _wire(value)
        )
    if op.page or op.offset_page:
        if params.get("limit"):
            query["limit"] = min(int(params["limit"]), 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
    if op.page:
        if params.get("total") is not None:
            query["total"] = _wire(params["total"])
    for name in op.required_query:
        if name not in query and f"{name}[]" not in query:
            raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return query


def _ref(value: Any, ref_type: str) -> dict:
    return {"id": value, "type": ref_type}


def _build_body(op, params: dict) -> Optional[dict]:
    if op.body is None and not op.top and not op.top_refs and not op.defaults:
        return None
    for name in op.required_body:
        _required(params, name)
    obj: dict = {}
    if op.obj_type:
        obj["type"] = op.obj_type
    for spec in op.fields:
        name, _, field = spec.partition(":")
        if params.get(name) is not None:
            obj[field or name] = params[name]
    for name, field, ref_type in op.refs:
        value = params.get(name)
        if value is None or value == "":
            continue
        obj[field] = (
            [_ref(v, ref_type) for v in value]
            if isinstance(value, list)
            else _ref(value, ref_type)
        )
    body: dict = {op.body: obj} if op.body else {}
    for field, value in op.defaults:
        (obj if op.body else body).setdefault(field, value)
    for spec in op.top:
        name, _, field = spec.partition(":")
        if params.get(name) is not None:
            body[field or name] = params[name]
    for name, field, ref_type in op.top_refs:
        value = params.get(name)
        if value is None or value == "":
            continue
        body[field] = (
            [_ref(v, ref_type) for v in value]
            if isinstance(value, list)
            else _ref(value, ref_type)
        )
    return body


def _mask_path(obj: Any, dotted: str) -> Any:
    if isinstance(obj, list):
        return [_mask_path(o, dotted) for o in obj]
    if not isinstance(obj, dict):
        return obj
    head, _, rest = dotted.partition(".")
    if head not in obj:
        return obj
    if rest:
        return {**obj, head: _mask_path(obj[head], rest)}
    if obj[head] in (None, ""):
        return obj
    return scrub.mask(obj, head)


def _shape(op, data: Any) -> dict:
    if not data:
        return {"success": True}
    if op.key and isinstance(data, dict) and op.key in data:
        result = {op.key: data[op.key]}
        for k in _PAGE_KEYS:
            if k in data and k != op.key:
                result[k] = data[k]
    elif isinstance(data, dict):
        result = dict(data)
    else:
        result = {op.key or "result": data}
    for dotted in op.mask:
        if op.key and op.key in result:
            result[op.key] = _mask_path(result[op.key], dotted)
        else:
            result = _mask_path(result, dotted)
    return result
