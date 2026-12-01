"""OpsGenie adapter: pure business logic for the OpsGenie REST API.

Handlers with bespoke response shaping live on ``OpsGenieAdapter``; the rest
of the API is routed through the declarative table in ``operations.py``.
Alert, user, team and schedule APIs are on /v2; incident, service and
maintenance APIs are on /v1. Integration API keys are dropped from responses.
Auth: API Key via GenieKey header.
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

from operations import OPS, Op

BASE_URL = "https://api.opsgenie.com/v2"


class _OpsGenieHTTPClient(HTTPClient):
    """HTTPClient with OpsGenie-specific 422 parsing."""

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 422:
            try:
                msg = resp.json().get("message", "validation error")
            except ValueError:
                msg = "validation error"
            return ExecutionError(BAD_REQUEST, msg)
        return super()._classify_response(resp, extra_ok)


class OpsGenieAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = _OpsGenieHTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "opsgenie.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Identity / Verify
            "opsgenie.get_account": self._get_account,
            # Alerts
            "opsgenie.alerts.list": self._list_alerts,
            "opsgenie.alerts.get": self._get_alert,
            "opsgenie.alerts.create": self._create_alert,
            "opsgenie.alerts.acknowledge": self._acknowledge_alert,
            "opsgenie.alerts.close": self._close_alert,
            "opsgenie.alerts.add_note": self._add_note_to_alert,
            # Incidents
            "opsgenie.incidents.list": self._list_incidents,
            "opsgenie.incidents.get": self._get_incident,
            "opsgenie.incidents.create": self._create_incident,
            "opsgenie.incidents.close": self._close_incident,
            # Schedules
            "opsgenie.schedules.list": self._list_schedules,
            "opsgenie.schedules.get_on_call": self._get_on_call,
            # Heartbeats
            "opsgenie.heartbeats.list": self._list_heartbeats,
            "opsgenie.heartbeats.get": self._get_heartbeat,
            "opsgenie.heartbeats.create": self._create_heartbeat,
            "opsgenie.heartbeats.ping": self._ping_heartbeat,
            # Teams
            "opsgenie.teams.list": self._list_teams,
            "opsgenie.teams.get": self._get_team,
            "opsgenie.teams.list_members": self._list_team_members,
            # Users
            "opsgenie.users.list": self._list_users,
            "opsgenie.users.get": self._get_user,
            # Escalations
            "opsgenie.escalations.list": self._list_escalations,
            "opsgenie.escalations.get": self._get_escalation,
            # Alerts (extras)
            "opsgenie.alerts.snooze": self._snooze_alert,
            "opsgenie.alerts.assign": self._assign_alert,
            "opsgenie.alerts.add_responder": self._add_alert_responder,
            "opsgenie.alerts.list_logs": self._list_alert_logs,
            "opsgenie.alerts.list_notes": self._list_alert_notes,
            "opsgenie.alerts.count": self._count_alerts,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        op = OPS.get(capability)
        if op:
            return self._run_op(op, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def _send(
        self, method: str, path: str, credentials: dict, version: str = "v2", **kwargs
    ) -> requests.Response:
        headers = {
            "Authorization": f"GenieKey {credentials['api_key']}",
            **(kwargs.pop("headers", None) or {}),
        }
        root = self.base_url.removesuffix("/v2")
        return self.http.request(
            method, f"{root}/{version}{path}", headers=headers, **kwargs
        )

    def _do_request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Make an authenticated request to the OpsGenie API."""
        resp = self._send(method, path, credentials, **kwargs)

        if resp.status_code == 202:
            data = resp.json()
            return {"requestId": data.get("requestId", "")}

        if resp.status_code == 204 or not resp.content:
            return {}

        return resp.json().get("data", resp.json())

    # --- Identity / Verify ---

    def _get_account(self, params: dict, credentials: dict) -> dict:
        """Get the authenticated account info (GET /account)."""
        data = self._do_request("GET", "/account", credentials)
        # OpsGenie wraps responses in `data`; _do_request unwraps it.
        return {
            "account": {
                "name": data.get("name"),
                "plan": data.get("plan"),
                "user_count": data.get("userCount"),
            }
        }

    # --- Alerts ---

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("order"):
            query["order"] = params["order"]

        data = self._do_request("GET", "/alerts", credentials, params=query)

        alerts = []
        for a in data.get("data", data) if isinstance(data, dict) else data:
            alerts.append(
                {
                    "id": a.get("id"),
                    "tiny_id": a.get("tinyId"),
                    "message": a.get("message"),
                    "status": a.get("status"),
                    "priority": a.get("priority"),
                    "acknowledged": a.get("acknowledged"),
                    "created_at": a.get("createdAt"),
                    "updated_at": a.get("updatedAt"),
                    "source": a.get("source"),
                    "tags": a.get("tags", []),
                }
            )
        return {"alerts": alerts}

    def _get_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")

        identifier_type = params.get("identifier_type", "id")
        query = {"identifierType": identifier_type}

        a = self._do_request(
            "GET", f"/alerts/{_seg(alert_id)}", credentials, params=query
        )
        alert_data = a.get("data", a) if isinstance(a, dict) else a

        return {
            "alert": {
                "id": alert_data.get("id"),
                "tiny_id": alert_data.get("tinyId"),
                "message": alert_data.get("message"),
                "description": alert_data.get("description"),
                "status": alert_data.get("status"),
                "priority": alert_data.get("priority"),
                "acknowledged": alert_data.get("acknowledged"),
                "created_at": alert_data.get("createdAt"),
                "updated_at": alert_data.get("updatedAt"),
                "source": alert_data.get("source"),
                "tags": alert_data.get("tags", []),
                "responders": alert_data.get("responders", []),
                "actions": alert_data.get("actions", []),
            }
        }

    def _create_alert(self, params: dict, credentials: dict) -> dict:
        message = params.get("message")
        if not message:
            raise ExecutionError(BAD_REQUEST, "message is required")

        body = {"message": message}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("priority"):
            body["priority"] = params["priority"]
        if params.get("responders"):
            body["responders"] = params["responders"]
        if params.get("tags"):
            body["tags"] = params["tags"]
        if params.get("alias"):
            body["alias"] = params["alias"]
        if params.get("source"):
            body["source"] = params["source"]
        if params.get("note"):
            body["note"] = params["note"]

        result = self._do_request("POST", "/alerts", credentials, json=body)

        return {"requestId": result.get("requestId", "")}

    def _acknowledge_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")

        identifier_type = params.get("identifier_type", "id")
        body = {}
        if params.get("note"):
            body["note"] = params["note"]
        if params.get("user"):
            body["user"] = params["user"]

        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/acknowledge",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )

        return {"requestId": result.get("requestId", "")}

    def _close_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")

        identifier_type = params.get("identifier_type", "id")
        body = {}
        if params.get("note"):
            body["note"] = params["note"]
        if params.get("user"):
            body["user"] = params["user"]

        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/close",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )

        return {"requestId": result.get("requestId", "")}

    def _add_note_to_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")
        note = params.get("note")
        if not note:
            raise ExecutionError(BAD_REQUEST, "note is required")

        identifier_type = params.get("identifier_type", "id")
        body = {"note": note}
        if params.get("user"):
            body["user"] = params["user"]

        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/notes",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )

        return {"requestId": result.get("requestId", "")}

    # --- Incidents ---

    def _list_incidents(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("order"):
            query["order"] = params["order"]

        data = self._do_request(
            "GET", "/incidents", credentials, params=query, version="v1"
        )

        incidents = []
        for i in data.get("data", data) if isinstance(data, dict) else data:
            incidents.append(
                {
                    "id": i.get("id"),
                    "tiny_id": i.get("tinyId"),
                    "message": i.get("message"),
                    "status": i.get("status"),
                    "priority": i.get("priority"),
                    "created_at": i.get("createdAt"),
                    "updated_at": i.get("updatedAt"),
                    "tags": i.get("tags", []),
                }
            )
        return {"incidents": incidents}

    def _get_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")

        identifier_type = params.get("identifier_type", "id")
        query = {"identifierType": identifier_type}

        i = self._do_request(
            "GET",
            f"/incidents/{_seg(incident_id)}",
            credentials,
            params=query,
            version="v1",
        )
        incident_data = i.get("data", i) if isinstance(i, dict) else i

        return {
            "incident": {
                "id": incident_data.get("id"),
                "tiny_id": incident_data.get("tinyId"),
                "message": incident_data.get("message"),
                "description": incident_data.get("description"),
                "status": incident_data.get("status"),
                "priority": incident_data.get("priority"),
                "created_at": incident_data.get("createdAt"),
                "updated_at": incident_data.get("updatedAt"),
                "tags": incident_data.get("tags", []),
                "responders": incident_data.get("responders", []),
                "impacted_services": incident_data.get("impactedServices", []),
            }
        }

    def _create_incident(self, params: dict, credentials: dict) -> dict:
        message = params.get("message")
        if not message:
            raise ExecutionError(BAD_REQUEST, "message is required")
        service_id = params.get("service_id")
        if not service_id:
            raise ExecutionError(BAD_REQUEST, "service_id is required")

        body = {
            "message": message,
            "serviceId": service_id,
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("priority"):
            body["priority"] = params["priority"]
        if params.get("responders"):
            body["responders"] = params["responders"]
        if params.get("tags"):
            body["tags"] = params["tags"]
        if params.get("note"):
            body["note"] = params["note"]

        result = self._do_request(
            "POST", "/incidents/create", credentials, json=body, version="v1"
        )

        return {"requestId": result.get("requestId", "")}

    def _close_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            raise ExecutionError(BAD_REQUEST, "incident_id is required")

        identifier_type = params.get("identifier_type", "id")
        body = {}
        if params.get("note"):
            body["note"] = params["note"]

        result = self._do_request(
            "POST",
            f"/incidents/{_seg(incident_id)}/close",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
            version="v1",
        )

        return {"requestId": result.get("requestId", "")}

    # --- Schedules ---

    def _list_schedules(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/schedules", credentials)

        schedules = []
        for s in data.get("data", data) if isinstance(data, dict) else data:
            schedules.append(
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "enabled": s.get("enabled"),
                    "owner_team": s.get("ownerTeam", {}).get("name")
                    if s.get("ownerTeam")
                    else None,
                }
            )
        return {"schedules": schedules}

    def _get_on_call(self, params: dict, credentials: dict) -> dict:
        schedule_id = params.get("schedule_id")
        if not schedule_id:
            raise ExecutionError(BAD_REQUEST, "schedule_id is required")

        identifier_type = params.get("identifier_type", "id")
        query = {"scheduleIdentifierType": identifier_type}
        if params.get("flat"):
            query["flat"] = "true"
        if params.get("date"):
            query["date"] = params["date"]

        data = self._do_request(
            "GET",
            f"/schedules/{_seg(schedule_id)}/on-calls",
            credentials,
            params=query,
        )
        on_call_data = data.get("data", data) if isinstance(data, dict) else data

        return {
            "on_call": {
                "parent": on_call_data.get("parent", {}),
                "on_call_recipients": on_call_data.get("onCallRecipients", []),
            }
        }

    # --- Heartbeats ---

    def _list_heartbeats(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/heartbeats", credentials)

        heartbeats = []
        raw = data.get("data", data) if isinstance(data, dict) else data
        if isinstance(raw, dict) and "heartbeats" in raw:
            raw = raw["heartbeats"]
        for h in raw if isinstance(raw, list) else []:
            heartbeats.append(
                {
                    "name": h.get("name"),
                    "description": h.get("description"),
                    "interval": h.get("interval"),
                    "interval_unit": h.get("intervalUnit"),
                    "enabled": h.get("enabled"),
                    "expired": h.get("expired"),
                }
            )
        return {"heartbeats": heartbeats}

    def _get_heartbeat(self, params: dict, credentials: dict) -> dict:
        heartbeat_name = params.get("heartbeat_name")
        if not heartbeat_name:
            raise ExecutionError(BAD_REQUEST, "heartbeat_name is required")

        data = self._do_request(
            "GET", f"/heartbeats/{_seg(heartbeat_name)}", credentials
        )
        hb = data.get("data", data) if isinstance(data, dict) else data

        return {
            "heartbeat": {
                "name": hb.get("name"),
                "description": hb.get("description"),
                "interval": hb.get("interval"),
                "interval_unit": hb.get("intervalUnit"),
                "enabled": hb.get("enabled"),
                "expired": hb.get("expired"),
            }
        }

    def _create_heartbeat(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        interval = params.get("interval")
        if not interval:
            raise ExecutionError(BAD_REQUEST, "interval is required")
        interval_unit = params.get("interval_unit")
        if not interval_unit:
            raise ExecutionError(BAD_REQUEST, "interval_unit is required")

        body = {
            "name": name,
            "interval": interval,
            "intervalUnit": interval_unit,
            "enabled": params.get("enabled", True),
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("owner_team"):
            body["ownerTeam"] = {"name": params["owner_team"]}

        result = self._do_request("POST", "/heartbeats", credentials, json=body)

        return {
            "heartbeat": {
                "name": result.get("data", result).get("name", name)
                if isinstance(result, dict)
                else name,
            }
        }

    def _ping_heartbeat(self, params: dict, credentials: dict) -> dict:
        heartbeat_name = params.get("heartbeat_name")
        if not heartbeat_name:
            raise ExecutionError(BAD_REQUEST, "heartbeat_name is required")

        self._do_request("GET", f"/heartbeats/{_seg(heartbeat_name)}/ping", credentials)

        return {"pinged": True, "heartbeat_name": heartbeat_name}

    # --- Teams ---

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/teams", credentials)
        raw = data.get("data", data) if isinstance(data, dict) else data
        teams = []
        for t in raw if isinstance(raw, list) else []:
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
        identifier_type = params.get("identifier_type", "id")
        data = self._do_request(
            "GET",
            f"/teams/{_seg(team_id)}",
            credentials,
            params={"identifierType": identifier_type},
        )
        t = data.get("data", data) if isinstance(data, dict) else data
        return {
            "team": {
                "id": t.get("id"),
                "name": t.get("name"),
                "description": t.get("description"),
                "members": t.get("members", []),
            }
        }

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = params.get("team_id")
        if not team_id:
            raise ExecutionError(BAD_REQUEST, "team_id is required")
        identifier_type = params.get("identifier_type", "id")
        data = self._do_request(
            "GET",
            f"/teams/{_seg(team_id)}",
            credentials,
            params={"identifierType": identifier_type},
        )
        t = data.get("data", data) if isinstance(data, dict) else data
        return {
            "members": [
                {
                    "user_id": m.get("user", {}).get("id"),
                    "username": m.get("user", {}).get("username"),
                    "role": m.get("role"),
                }
                for m in t.get("members", []) or []
            ]
        }

    # --- Users ---

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("order"):
            query["order"] = params["order"]
        data = self._do_request("GET", "/users", credentials, params=query)
        raw = data.get("data", data) if isinstance(data, dict) else data
        users = []
        for u in raw if isinstance(raw, list) else []:
            users.append(
                {
                    "id": u.get("id"),
                    "username": u.get("username"),
                    "full_name": u.get("fullName"),
                    "role": (u.get("role") or {}).get("name"),
                    "time_zone": u.get("timeZone"),
                    "verified": u.get("verified"),
                    "blocked": u.get("blocked"),
                }
            )
        return {"users": users}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        if not user_id:
            raise ExecutionError(BAD_REQUEST, "user_id is required")
        identifier_type = params.get("identifier_type", "id")
        data = self._do_request(
            "GET",
            f"/users/{_seg(user_id)}",
            credentials,
            params={"identifierType": identifier_type},
        )
        u = data.get("data", data) if isinstance(data, dict) else data
        return {
            "user": {
                "id": u.get("id"),
                "username": u.get("username"),
                "full_name": u.get("fullName"),
                "role": (u.get("role") or {}).get("name"),
                "time_zone": u.get("timeZone"),
                "verified": u.get("verified"),
                "blocked": u.get("blocked"),
            }
        }

    # --- Escalations ---

    def _list_escalations(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/escalations", credentials)
        raw = data.get("data", data) if isinstance(data, dict) else data
        escalations = []
        for e in raw if isinstance(raw, list) else []:
            escalations.append(
                {
                    "id": e.get("id"),
                    "name": e.get("name"),
                    "description": e.get("description"),
                    "owner_team": (e.get("ownerTeam") or {}).get("name"),
                    "rule_count": len(e.get("rules", [])),
                }
            )
        return {"escalations": escalations}

    def _get_escalation(self, params: dict, credentials: dict) -> dict:
        escalation_id = params.get("escalation_id")
        if not escalation_id:
            raise ExecutionError(BAD_REQUEST, "escalation_id is required")
        identifier_type = params.get("identifier_type", "id")
        data = self._do_request(
            "GET",
            f"/escalations/{_seg(escalation_id)}",
            credentials,
            params={"identifierType": identifier_type},
        )
        e = data.get("data", data) if isinstance(data, dict) else data
        return {
            "escalation": {
                "id": e.get("id"),
                "name": e.get("name"),
                "description": e.get("description"),
                "owner_team": (e.get("ownerTeam") or {}).get("name"),
                "rules": e.get("rules", []),
            }
        }

    # --- Alerts (extras) ---

    def _snooze_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        end_time = params.get("end_time")
        if not alert_id or not end_time:
            raise ExecutionError(BAD_REQUEST, "alert_id and end_time are required")
        identifier_type = params.get("identifier_type", "id")
        body = {"endTime": end_time}
        if params.get("user"):
            body["user"] = params["user"]
        if params.get("note"):
            body["note"] = params["note"]
        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/snooze",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )
        return {"requestId": result.get("requestId", "")}

    def _assign_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        owner = params.get("owner")
        if not alert_id or not owner:
            raise ExecutionError(BAD_REQUEST, "alert_id and owner are required")
        identifier_type = params.get("identifier_type", "id")
        # OpsGenie owner schema: { username: "..." } or { id: "..." }.
        # Heuristic: emails / non-UUID strings get sent as username; UUID-shaped
        # values are passed as id.
        if len(owner) == 36 and owner.count("-") == 4 and "@" not in owner:
            owner_obj = {"id": owner}
        else:
            owner_obj = {"username": owner}
        body = {"owner": owner_obj}
        if params.get("user"):
            body["user"] = params["user"]
        if params.get("note"):
            body["note"] = params["note"]
        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/assign",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )
        return {"requestId": result.get("requestId", "")}

    def _add_alert_responder(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        responder = params.get("responder")
        if not alert_id or not responder:
            raise ExecutionError(BAD_REQUEST, "alert_id and responder are required")
        identifier_type = params.get("identifier_type", "id")
        body = {"responder": responder}
        if params.get("user"):
            body["user"] = params["user"]
        if params.get("note"):
            body["note"] = params["note"]
        result = self._do_request(
            "POST",
            f"/alerts/{_seg(alert_id)}/responders",
            credentials,
            params={"identifierType": identifier_type},
            json=body,
        )
        return {"requestId": result.get("requestId", "")}

    def _list_alert_logs(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")
        identifier_type = params.get("identifier_type", "id")
        query = {"identifierType": identifier_type}
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("direction"):
            query["direction"] = params["direction"]
        data = self._do_request(
            "GET", f"/alerts/{_seg(alert_id)}/logs", credentials, params=query
        )
        raw = data.get("data", data) if isinstance(data, dict) else data
        entries = raw if isinstance(raw, list) else []
        return {
            "logs": [
                {
                    "log": entry.get("log"),
                    "type": entry.get("type"),
                    "owner": entry.get("owner"),
                    "created_at": entry.get("createdAt"),
                    "offset": entry.get("offset"),
                }
                for entry in entries
            ]
        }

    def _list_alert_notes(self, params: dict, credentials: dict) -> dict:
        alert_id = params.get("alert_id")
        if not alert_id:
            raise ExecutionError(BAD_REQUEST, "alert_id is required")
        identifier_type = params.get("identifier_type", "id")
        query = {"identifierType": identifier_type}
        if params.get("limit"):
            query["limit"] = min(params["limit"], 100)
        if params.get("offset"):
            query["offset"] = params["offset"]
        if params.get("direction"):
            query["direction"] = params["direction"]
        data = self._do_request(
            "GET", f"/alerts/{_seg(alert_id)}/notes", credentials, params=query
        )
        raw = data.get("data", data) if isinstance(data, dict) else data
        entries = raw if isinstance(raw, list) else []
        return {
            "notes": [
                {
                    "note": n.get("note"),
                    "owner": n.get("owner"),
                    "created_at": n.get("createdAt"),
                    "offset": n.get("offset"),
                }
                for n in entries
            ]
        }

    def _count_alerts(self, params: dict, credentials: dict) -> dict:
        query = {}
        for name, wire in (
            ("query", "query"),
            ("search_identifier", "searchIdentifier"),
            ("search_identifier_type", "searchIdentifierType"),
        ):
            if params.get(name):
                query[wire] = params[name]
        data = self._do_request("GET", "/alerts/count", credentials, params=query)
        return {"count": data.get("count")}

    # --- Declarative operations ---

    def _run_op(self, op: Op, params: dict, credentials: dict) -> dict:
        path = _PATH_PARAM.sub(lambda m: _seg(_required(params, m.group(1))), op.path)
        for name in op.required:
            _required(params, name)

        query = {}
        for spec in op.query:
            name, wire = _spec(spec)
            value = params.get(name)
            if _present(value):
                query[wire] = _query_value(value)

        body: dict = {}
        for spec in op.body:
            name, wire = _spec(spec)
            value = params.get(name)
            if _present(value):
                _assign(body, wire, value)

        kwargs: dict = {"version": op.version}
        if query:
            kwargs["params"] = query
        if op.method in ("POST", "PUT", "PATCH"):
            kwargs["json"] = body

        resp = self._send(op.method, path, credentials, **kwargs)

        if op.text_key:
            return {op.text_key: resp.text.strip()}
        if resp.status_code == 204 or not resp.content:
            return {"success": True}
        payload = resp.json()
        if not isinstance(payload, dict):
            return {op.key or "data": payload}
        if resp.status_code == 202:
            return {"requestId": payload.get("requestId", "")}

        result: dict = {}
        if "data" in payload:
            result[op.key or "data"] = _drop(payload["data"], op.scrub)
        for wire, out in (
            ("paging", "paging"),
            ("totalCount", "total_count"),
            ("result", "result"),
            ("requestId", "requestId"),
        ):
            if payload.get(wire) is not None:
                result[out] = payload[wire]
        return result


_PATH_PARAM = re.compile(r"{(\w+)}")


def _present(value: Any) -> bool:
    return value is not None and value != "" and value != []


def _required(params: dict, name: str) -> Any:
    value = params.get(name)
    if not _present(value):
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return value


def _seg(value: Any) -> str:
    """Percent-encode one URL path segment so a param can't add path or query."""
    text = str(value)
    if not text.strip() or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _spec(spec: str) -> tuple:
    name, _, wire = spec.partition(":")
    return name, wire or name


def _query_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return value


def _assign(body: dict, wire: str, value: Any) -> None:
    *parents, leaf = wire.split(".")
    node = body
    for part in parents:
        node = node.setdefault(part, {})
    node[leaf] = value


def _drop(data: Any, keys: tuple) -> Any:
    if not keys:
        return data
    if isinstance(data, list):
        return [scrub.drop(item, keys) for item in data]
    return scrub.drop(data, keys)
