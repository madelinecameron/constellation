"""Calendly v2 connector adapter — pure business logic, no gRPC/proto."""

import re

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    scrub,
    probe_verify,
)

API_BASE = "https://api.calendly.com"

_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class CalendlyHTTPClient(HTTPClient):
    """Maps Calendly's plan and role 403s to BAD_REQUEST.

    Calendly answers a missing plan feature or admin role with 403
    "Permission Denied". The token is still valid, so it must not flag the
    integration for reconnect. 401 and 403 "Insufficient scope" stay
    INVALID_TOKEN.
    """

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 403:
            try:
                body = resp.json()
            except ValueError:
                body = None
            if isinstance(body, dict) and body.get("title") == "Permission Denied":
                detail = body.get("message") or "permission denied"
                return ExecutionError(
                    BAD_REQUEST,
                    f"Calendly permission denied; this needs a higher plan or an "
                    f"admin role: {detail}",
                )
        return super()._classify_response(resp, extra_ok)


class CalendlyAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: CalendlyHTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "calendly.get_current_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "calendly.get_current_user": self._get_current_user,
            "calendly.list_event_types": self._list_event_types,
            "calendly.get_event_type": self._get_event_type,
            "calendly.list_scheduled_events": self._list_scheduled_events,
            "calendly.get_scheduled_event": self._get_scheduled_event,
            "calendly.list_event_invitees": self._list_event_invitees,
            "calendly.cancel_event": self._cancel_event,
            "calendly.list_organization_memberships": self._list_organization_memberships,
            "calendly.create_single_use_scheduling_link": self._create_single_use_scheduling_link,
            "calendly.list_webhook_subscriptions": self._list_webhook_subscriptions,
            "calendly.create_webhook_subscription": self._create_webhook_subscription,
            "calendly.delete_webhook_subscription": self._delete_webhook_subscription,
            "calendly.get_user": self._get_user,
            "calendly.get_organization": self._get_organization,
            "calendly.list_teams": self._list_teams,
            "calendly.get_team": self._get_team,
            "calendly.get_organization_membership": self._get_organization_membership,
            "calendly.remove_organization_membership": self._remove_organization_membership,
            "calendly.list_organization_invitations": self._list_organization_invitations,
            "calendly.get_organization_invitation": self._get_organization_invitation,
            "calendly.create_organization_invitation": self._create_organization_invitation,
            "calendly.revoke_organization_invitation": self._revoke_organization_invitation,
            "calendly.create_event_type": self._create_event_type,
            "calendly.update_event_type": self._update_event_type,
            "calendly.list_event_type_available_times": self._list_event_type_available_times,
            "calendly.list_event_type_hosts": self._list_event_type_hosts,
            "calendly.create_one_off_event_type": self._create_one_off_event_type,
            "calendly.create_share": self._create_share,
            "calendly.list_user_availability_schedules": self._list_user_availability_schedules,
            "calendly.get_user_availability_schedule": self._get_user_availability_schedule,
            "calendly.list_user_busy_times": self._list_user_busy_times,
            "calendly.list_event_type_availability_schedules": self._list_event_type_availability_schedules,
            "calendly.update_event_type_availability_schedules": self._update_event_type_availability_schedules,
            "calendly.get_event_invitee": self._get_event_invitee,
            "calendly.create_event_invitee": self._create_event_invitee,
            "calendly.create_invitee_no_show": self._create_invitee_no_show,
            "calendly.get_invitee_no_show": self._get_invitee_no_show,
            "calendly.delete_invitee_no_show": self._delete_invitee_no_show,
            "calendly.list_groups": self._list_groups,
            "calendly.get_group": self._get_group,
            "calendly.list_group_relationships": self._list_group_relationships,
            "calendly.get_group_relationship": self._get_group_relationship,
            "calendly.list_routing_forms": self._list_routing_forms,
            "calendly.get_routing_form": self._get_routing_form,
            "calendly.list_routing_form_submissions": self._list_routing_form_submissions,
            "calendly.get_routing_form_submission": self._get_routing_form_submission,
            "calendly.list_user_meeting_locations": self._list_user_meeting_locations,
            "calendly.get_webhook_subscription": self._get_webhook_subscription,
            "calendly.get_sample_webhook_data": self._get_sample_webhook_data,
            "calendly.list_activity_log_entries": self._list_activity_log_entries,
            "calendly.list_outgoing_communications": self._list_outgoing_communications,
            "calendly.delete_invitee_data": self._delete_invitee_data,
            "calendly.delete_scheduled_event_data": self._delete_scheduled_event_data,
            "calendly.list_meeting_recaps": self._list_meeting_recaps,
            "calendly.get_meeting_recap": self._get_meeting_recap,
            "calendly.get_meeting_recap_transcript": self._get_meeting_recap_transcript,
            "calendly.update_meeting_recap": self._update_meeting_recap,
            "calendly.delete_meeting_recap": self._delete_meeting_recap,
            "calendly.list_contacts": self._list_contacts,
            "calendly.get_contact": self._get_contact,
            "calendly.create_contact": self._create_contact,
            "calendly.update_contact": self._update_contact,
            "calendly.delete_contact": self._delete_contact,
            "calendly.list_contact_custom_field_definitions": self._list_contact_custom_field_definitions,
            "calendly.get_contact_custom_field_definition": self._get_contact_custom_field_definition,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "missing access_token")
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    @staticmethod
    def _uuid_from_uri(uri: str) -> str:
        uuid = str(uri).rstrip("/").rsplit("/", 1)[-1]
        if not _ID_RE.fullmatch(uuid):
            raise ExecutionError(BAD_REQUEST, f"invalid Calendly identifier: {uri}")
        return uuid

    def _required_uuid(self, params: dict, key: str) -> str:
        uri = params.get(key)
        if not uri:
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        return self._uuid_from_uri(uri)

    @staticmethod
    def _require(params: dict, *keys: str) -> None:
        for key in keys:
            if params.get(key) in (None, "", []):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")

    def _nested_uuids(
        self, uri: str, parent: str, child: str, key: str
    ) -> tuple[str, str]:
        parts = str(uri or "").rstrip("/").split("/")
        try:
            i = parts.index(parent)
        except ValueError:
            i = -1
        if i < 0 or len(parts) != i + 4 or parts[i + 2] != child:
            raise ExecutionError(
                BAD_REQUEST, f"{key} must be a {parent}/<id>/{child}/<id> URI"
            )
        return self._uuid_from_uri(parts[i + 1]), self._uuid_from_uri(parts[i + 3])

    @staticmethod
    def _paged_query(params: dict, keys: tuple) -> dict:
        query: dict = {"count": params.get("count", 25)}
        for k in keys + ("page_token",):
            if params.get(k):
                query[k] = params[k]
        return query

    @staticmethod
    def _pick(params: dict, keys: tuple) -> dict:
        return {k: params[k] for k in keys if params.get(k) is not None}

    @staticmethod
    def _page(data: dict, key: str) -> dict:
        return {
            key: data.get("collection", []),
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    def _get_resource(self, path: str, key: str, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json(path, headers=headers)
        return {key: data.get("resource", {})}

    def _post_resource(self, path: str, body: dict, key: str, credentials: dict):
        http, headers = self._http(credentials)
        data = http.post_json(path, json=body, headers=headers) or {}
        return {key: data.get("resource", {})}

    def _patch_resource(self, path: str, body: dict, key: str, credentials: dict):
        http, headers = self._http(credentials)
        resp = http.patch(path, json=body, headers=headers)
        data = resp.json() if resp.content else {}
        return {key: data.get("resource", {})}

    def _delete(self, path: str, credentials: dict) -> None:
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)

    # ── Capabilities ──────────────────────────────────────────────

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json("/users/me", headers=headers)
        return {"user": data.get("resource", {})}

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        user_uri = params.get("user")
        organization_uri = params.get("organization")
        if not user_uri and not organization_uri:
            raise ExecutionError(
                BAD_REQUEST, "either 'user' or 'organization' URI is required"
            )
        query: dict = {"count": params.get("count", 25)}
        if user_uri:
            query["user"] = user_uri
        if organization_uri:
            query["organization"] = organization_uri
        if params.get("active") is not None:
            query["active"] = "true" if params["active"] else "false"
        if params.get("admin_managed") is not None:
            query["admin_managed"] = "true" if params["admin_managed"] else "false"
        for k in ("user_availability_schedule", "sort", "page_token"):
            if params.get(k):
                query[k] = params[k]

        http, headers = self._http(credentials)
        data = http.get_json("/event_types", params=query, headers=headers)
        return {
            "event_types": data.get("collection", []),
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    def _get_event_type(self, params: dict, credentials: dict) -> dict:
        uri = params.get("event_type")
        if not uri:
            raise ExecutionError(BAD_REQUEST, "event_type URI is required")
        uuid = self._uuid_from_uri(uri)
        http, headers = self._http(credentials)
        data = http.get_json(f"/event_types/{uuid}", headers=headers)
        return {"event_type": data.get("resource", {})}

    def _list_scheduled_events(self, params: dict, credentials: dict) -> dict:
        user_uri = params.get("user")
        organization_uri = params.get("organization")
        if not user_uri and not organization_uri:
            raise ExecutionError(
                BAD_REQUEST, "either 'user' or 'organization' URI is required"
            )
        query: dict = {"count": params.get("count", 25)}
        if user_uri:
            query["user"] = user_uri
        if organization_uri:
            query["organization"] = organization_uri
        for k in (
            "status",
            "min_start_time",
            "max_start_time",
            "invitee_email",
            "group",
            "sort",
            "page_token",
        ):
            if params.get(k):
                query[k] = params[k]

        http, headers = self._http(credentials)
        data = http.get_json("/scheduled_events", params=query, headers=headers)
        return {
            "scheduled_events": data.get("collection", []),
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    def _get_scheduled_event(self, params: dict, credentials: dict) -> dict:
        uri = params.get("scheduled_event")
        if not uri:
            raise ExecutionError(BAD_REQUEST, "scheduled_event URI is required")
        uuid = self._uuid_from_uri(uri)
        http, headers = self._http(credentials)
        data = http.get_json(f"/scheduled_events/{uuid}", headers=headers)
        return {"scheduled_event": data.get("resource", {})}

    def _list_event_invitees(self, params: dict, credentials: dict) -> dict:
        uri = params.get("scheduled_event")
        if not uri:
            raise ExecutionError(BAD_REQUEST, "scheduled_event URI is required")
        uuid = self._uuid_from_uri(uri)
        query: dict = {"count": params.get("count", 25)}
        for k in ("status", "email", "sort", "page_token"):
            if params.get(k):
                query[k] = params[k]

        http, headers = self._http(credentials)
        data = http.get_json(
            f"/scheduled_events/{uuid}/invitees", params=query, headers=headers
        )
        return {
            "invitees": data.get("collection", []),
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    def _cancel_event(self, params: dict, credentials: dict) -> dict:
        uri = params.get("scheduled_event")
        if not uri:
            raise ExecutionError(BAD_REQUEST, "scheduled_event URI is required")
        uuid = self._uuid_from_uri(uri)
        body: dict = {}
        if params.get("reason"):
            body["reason"] = params["reason"]

        http, headers = self._http(credentials)
        resp = http.post(
            f"/scheduled_events/{uuid}/cancellation",
            json=body,
            headers=headers,
        )
        data = resp.json() if resp.content else {}
        return {"cancellation": data.get("resource", {})}

    def _list_organization_memberships(self, params: dict, credentials: dict) -> dict:
        query: dict = {"count": params.get("count", 25)}
        for k in ("organization", "user", "email", "role", "page_token"):
            if params.get(k):
                query[k] = params[k]

        http, headers = self._http(credentials)
        data = http.get_json("/organization_memberships", params=query, headers=headers)
        return {
            "memberships": data.get("collection", []),
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    def _create_single_use_scheduling_link(
        self, params: dict, credentials: dict
    ) -> dict:
        owner = params.get("owner")
        if not owner:
            raise ExecutionError(BAD_REQUEST, "owner URI (event_type) is required")

        body = {
            "max_event_count": params.get("max_event_count", 1),
            "owner": owner,
            "owner_type": params.get("owner_type", "EventType"),
        }
        http, headers = self._http(credentials)
        resp = http.post("/scheduling_links", json=body, headers=headers)
        data = resp.json() if resp.content else {}
        return {"scheduling_link": data.get("resource", {})}

    def _require_confirm(self, params: dict) -> None:
        if params.get("confirm") is not True:
            raise ExecutionError(
                BAD_REQUEST, "destructive operation requires confirm=true"
            )

    def _create_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        url = params.get("url")
        events = params.get("events")
        organization = params.get("organization")
        if not url:
            raise ExecutionError(BAD_REQUEST, "url is required")
        if not events:
            raise ExecutionError(BAD_REQUEST, "events is required")
        if not organization:
            raise ExecutionError(BAD_REQUEST, "organization URI is required")

        body: dict = {
            "url": url,
            "events": events,
            "organization": organization,
            "scope": params.get("scope", "organization"),
        }
        for k in ("user", "group", "signing_key"):
            if params.get(k):
                body[k] = params[k]

        http, headers = self._http(credentials)
        resp = http.post("/webhook_subscriptions", json=body, headers=headers)
        data = resp.json() if resp.content else {}
        # signing_key is the callback HMAC secret; never hand it back to the agent.
        return {
            "webhook_subscription": scrub.drop(
                data.get("resource", {}), ["signing_key"]
            )
        }

    def _delete_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        webhook_id = params.get("webhook_id")
        if not webhook_id:
            raise ExecutionError(BAD_REQUEST, "webhook_id is required")
        uuid = self._uuid_from_uri(webhook_id)

        http, headers = self._http(credentials)
        http.delete(f"/webhook_subscriptions/{uuid}", headers=headers)
        return {"deleted": True, "webhook_id": webhook_id}

    def _list_webhook_subscriptions(self, params: dict, credentials: dict) -> dict:
        organization_uri = params.get("organization")
        if not organization_uri:
            raise ExecutionError(BAD_REQUEST, "organization URI is required")

        query: dict = {
            "organization": organization_uri,
            "scope": params.get("scope", "organization"),
            "count": params.get("count", 25),
        }
        for k in ("user", "group", "sort", "page_token"):
            if params.get(k):
                query[k] = params[k]

        http, headers = self._http(credentials)
        data = http.get_json("/webhook_subscriptions", params=query, headers=headers)
        # signing_key is the callback HMAC secret; never hand it back to the agent.
        return {
            "webhook_subscriptions": [
                scrub.drop(w, ["signing_key"]) for w in data.get("collection", [])
            ],
            "next_page_token": data.get("pagination", {}).get("next_page_token"),
        }

    # ── Users & organizations ─────────────────────────────────────

    def _get_user(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "user")
        return self._get_resource(f"/users/{uuid}", "user", credentials)

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "organization")
        return self._get_resource(f"/organizations/{uuid}", "organization", credentials)

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        query = self._paged_query(params, ("user",))
        http, headers = self._http(credentials)
        data = http.get_json("/teams", params=query, headers=headers)
        return self._page(data, "teams")

    def _get_team(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "team")
        return self._get_resource(f"/teams/{uuid}", "team", credentials)

    def _get_organization_membership(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "membership")
        return self._get_resource(
            f"/organization_memberships/{uuid}", "membership", credentials
        )

    def _remove_organization_membership(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        uuid = self._required_uuid(params, "membership")
        self._delete(f"/organization_memberships/{uuid}", credentials)
        return {"removed": True, "membership": params["membership"]}

    def _list_organization_invitations(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "organization")
        query = self._paged_query(params, ("status", "email", "sort"))
        http, headers = self._http(credentials)
        data = http.get_json(
            f"/organizations/{uuid}/invitations", params=query, headers=headers
        )
        return self._page(data, "invitations")

    def _get_organization_invitation(self, params: dict, credentials: dict) -> dict:
        org, inv = self._nested_uuids(
            params.get("invitation"), "organizations", "invitations", "invitation"
        )
        return self._get_resource(
            f"/organizations/{org}/invitations/{inv}", "invitation", credentials
        )

    def _create_organization_invitation(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "organization")
        self._require(params, "email")
        return self._post_resource(
            f"/organizations/{uuid}/invitations",
            {"email": params["email"]},
            "invitation",
            credentials,
        )

    def _revoke_organization_invitation(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        org, inv = self._nested_uuids(
            params.get("invitation"), "organizations", "invitations", "invitation"
        )
        self._delete(f"/organizations/{org}/invitations/{inv}", credentials)
        return {"revoked": True, "invitation": params["invitation"]}

    # ── Event types & availability ────────────────────────────────

    _EVENT_TYPE_FIELDS = (
        "active",
        "name",
        "description",
        "duration",
        "duration_options",
        "locations",
        "color",
        "locale",
    )

    def _create_event_type(self, params: dict, credentials: dict) -> dict:
        self._require(params, "owner", "name")
        body = {"owner": params["owner"], **self._pick(params, self._EVENT_TYPE_FIELDS)}
        return self._post_resource("/event_types", body, "event_type", credentials)

    def _update_event_type(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "event_type")
        body = self._pick(params, self._EVENT_TYPE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return self._patch_resource(
            f"/event_types/{uuid}", body, "event_type", credentials
        )

    def _list_event_type_available_times(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event_type", "start_time", "end_time")
        query = self._pick(params, ("event_type", "start_time", "end_time"))
        http, headers = self._http(credentials)
        data = http.get_json(
            "/event_type_available_times", params=query, headers=headers
        )
        return {"available_times": data.get("collection", [])}

    def _list_event_type_hosts(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event_type")
        query = self._paged_query(params, ("event_type",))
        http, headers = self._http(credentials)
        data = http.get_json("/event_type_memberships", params=query, headers=headers)
        return self._page(data, "hosts")

    def _create_one_off_event_type(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "host", "duration", "date_setting")
        body = self._pick(
            params,
            (
                "name",
                "host",
                "co_hosts",
                "duration",
                "timezone",
                "date_setting",
                "location",
            ),
        )
        return self._post_resource(
            "/one_off_event_types", body, "event_type", credentials
        )

    def _create_share(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event_type")
        body = self._pick(
            params,
            (
                "event_type",
                "name",
                "duration",
                "duration_options",
                "period_type",
                "start_date",
                "end_date",
                "max_booking_time",
                "hide_location",
                "location_configurations",
                "availability_rule",
            ),
        )
        return self._post_resource("/shares", body, "share", credentials)

    def _list_user_availability_schedules(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "user")
        http, headers = self._http(credentials)
        data = http.get_json(
            "/user_availability_schedules",
            params={"user": params["user"]},
            headers=headers,
        )
        return {"availability_schedules": data.get("collection", [])}

    def _get_user_availability_schedule(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "availability_schedule")
        return self._get_resource(
            f"/user_availability_schedules/{uuid}",
            "availability_schedule",
            credentials,
        )

    def _list_user_busy_times(self, params: dict, credentials: dict) -> dict:
        self._require(params, "user", "start_time", "end_time")
        query = self._pick(params, ("user", "start_time", "end_time"))
        http, headers = self._http(credentials)
        data = http.get_json("/user_busy_times", params=query, headers=headers)
        return {"busy_times": data.get("collection", [])}

    def _list_event_type_availability_schedules(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "event_type")
        http, headers = self._http(credentials)
        data = http.get_json(
            "/event_type_availability_schedules",
            params={"event_type": params["event_type"]},
            headers=headers,
        )
        return self._page(data, "availability_schedules")

    def _update_event_type_availability_schedules(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "event_type", "availability_rule")
        body = self._pick(params, ("availability_rule", "availability_setting"))
        http, headers = self._http(credentials)
        resp = http.patch(
            "/event_type_availability_schedules",
            params={"event_type": params["event_type"]},
            json=body,
            headers=headers,
        )
        data = resp.json() if resp.content else {}
        return {"availability_schedule": data.get("resource", {})}

    # ── Invitees & no-shows ───────────────────────────────────────

    def _get_event_invitee(self, params: dict, credentials: dict) -> dict:
        event, invitee = self._nested_uuids(
            params.get("invitee"), "scheduled_events", "invitees", "invitee"
        )
        return self._get_resource(
            f"/scheduled_events/{event}/invitees/{invitee}", "invitee", credentials
        )

    def _create_event_invitee(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event_type", "start_time", "invitee")
        invitee = params["invitee"]
        if not isinstance(invitee, dict) or not invitee.get("email"):
            raise ExecutionError(BAD_REQUEST, "invitee.email is required")
        if not invitee.get("timezone"):
            raise ExecutionError(BAD_REQUEST, "invitee.timezone is required")
        body = self._pick(
            params,
            (
                "event_type",
                "start_time",
                "invitee",
                "location",
                "questions_and_answers",
                "tracking",
                "event_guests",
            ),
        )
        return self._post_resource("/invitees", body, "invitee", credentials)

    def _create_invitee_no_show(self, params: dict, credentials: dict) -> dict:
        self._require(params, "invitee")
        self._nested_uuids(params["invitee"], "scheduled_events", "invitees", "invitee")
        return self._post_resource(
            "/invitee_no_shows", {"invitee": params["invitee"]}, "no_show", credentials
        )

    def _get_invitee_no_show(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "no_show")
        return self._get_resource(f"/invitee_no_shows/{uuid}", "no_show", credentials)

    def _delete_invitee_no_show(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        uuid = self._required_uuid(params, "no_show")
        self._delete(f"/invitee_no_shows/{uuid}", credentials)
        return {"deleted": True, "no_show": params["no_show"]}

    # ── Groups, routing forms & locations ─────────────────────────

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization")
        query = self._paged_query(params, ("organization",))
        http, headers = self._http(credentials)
        data = http.get_json("/groups", params=query, headers=headers)
        return self._page(data, "groups")

    def _get_group(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "group")
        return self._get_resource(f"/groups/{uuid}", "group", credentials)

    def _list_group_relationships(self, params: dict, credentials: dict) -> dict:
        if not any(params.get(k) for k in ("organization", "owner", "group")):
            raise ExecutionError(
                BAD_REQUEST, "one of organization, owner or group is required"
            )
        query = self._paged_query(params, ("organization", "owner", "group"))
        http, headers = self._http(credentials)
        data = http.get_json("/group_relationships", params=query, headers=headers)
        return self._page(data, "group_relationships")

    def _get_group_relationship(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "group_relationship")
        return self._get_resource(
            f"/group_relationships/{uuid}", "group_relationship", credentials
        )

    def _list_routing_forms(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization")
        query = self._paged_query(params, ("organization", "sort"))
        http, headers = self._http(credentials)
        data = http.get_json("/routing_forms", params=query, headers=headers)
        return self._page(data, "routing_forms")

    def _get_routing_form(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "routing_form")
        return self._get_resource(f"/routing_forms/{uuid}", "routing_form", credentials)

    def _list_routing_form_submissions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "routing_form")
        query = self._paged_query(params, ("sort",))
        query["form"] = params["routing_form"]
        http, headers = self._http(credentials)
        data = http.get_json("/routing_form_submissions", params=query, headers=headers)
        return self._page(data, "submissions")

    def _get_routing_form_submission(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "submission")
        return self._get_resource(
            f"/routing_form_submissions/{uuid}", "submission", credentials
        )

    def _list_user_meeting_locations(self, params: dict, credentials: dict) -> dict:
        self._require(params, "user")
        http, headers = self._http(credentials)
        data = http.get_json(
            "/locations", params={"user": params["user"]}, headers=headers
        )
        return {"locations": data.get("collection", [])}

    # ── Webhooks ──────────────────────────────────────────────────

    def _get_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "webhook_id")
        http, headers = self._http(credentials)
        data = http.get_json(f"/webhook_subscriptions/{uuid}", headers=headers)
        # signing_key is the callback HMAC secret; never hand it back to the agent.
        return {
            "webhook_subscription": scrub.drop(
                data.get("resource", {}), ["signing_key"]
            )
        }

    def _get_sample_webhook_data(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event", "organization")
        query = {
            "event": params["event"],
            "organization": params["organization"],
            "scope": params.get("scope", "organization"),
            **self._pick(params, ("user", "group")),
        }
        http, headers = self._http(credentials)
        data = http.get_json("/sample_webhook_data", params=query, headers=headers)
        return {"sample": data}

    # ── Audit & data compliance (Enterprise) ──────────────────────

    def _list_activity_log_entries(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization")
        query = self._paged_query(
            params,
            ("organization", "search_term", "min_occurred_at", "max_occurred_at"),
        )
        for k in ("actor", "sort", "namespace", "action"):
            value = params.get(k)
            if value:
                query[k] = value if isinstance(value, str) else ",".join(value)
        http, headers = self._http(credentials)
        data = http.get_json("/activity_log_entries", params=query, headers=headers)
        return {
            **self._page(data, "entries"),
            "total_count": data.get("total_count"),
            "exceeds_max_total_count": data.get("exceeds_max_total_count"),
            "last_event_time": data.get("last_event_time"),
        }

    def _list_outgoing_communications(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization")
        query = self._paged_query(
            params, ("organization", "min_created_at", "max_created_at")
        )
        http, headers = self._http(credentials)
        data = http.get_json("/outgoing_communications", params=query, headers=headers)
        return {
            **self._page(data, "communications"),
            "total_count": data.get("total_count"),
        }

    def _delete_invitee_data(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        self._require(params, "emails")
        http, headers = self._http(credentials)
        http.post(
            "/data_compliance/deletion/invitees",
            json={"emails": params["emails"]},
            headers=headers,
        )
        return {"accepted": True, "emails": params["emails"]}

    def _delete_scheduled_event_data(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        self._require(params, "start_time", "end_time")
        body = {"start_time": params["start_time"], "end_time": params["end_time"]}
        http, headers = self._http(credentials)
        http.post("/data_compliance/deletion/events", json=body, headers=headers)
        return {"accepted": True, **body}

    # ── Notetaker meeting recaps ──────────────────────────────────

    def _list_meeting_recaps(self, params: dict, credentials: dict) -> dict:
        query = self._paged_query(
            params, ("event", "start_time", "end_time", "status", "attendee")
        )
        http, headers = self._http(credentials)
        data = http.get_json("/meeting_recaps", params=query, headers=headers)
        return self._page(data, "recaps")

    def _get_meeting_recap(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "recap")
        return self._get_resource(f"/meeting_recaps/{uuid}", "recap", credentials)

    def _get_meeting_recap_transcript(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "recap")
        return self._get_resource(
            f"/meeting_recaps/{uuid}/transcript", "transcript", credentials
        )

    def _update_meeting_recap(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "recap")
        body = {
            k: params[k]
            for k in ("summary_md", "action_items_md", "discussion_md")
            if k in params
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return self._patch_resource(
            f"/meeting_recaps/{uuid}", body, "recap", credentials
        )

    def _delete_meeting_recap(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        uuid = self._required_uuid(params, "recap")
        self._delete(f"/meeting_recaps/{uuid}", credentials)
        return {"deleted": True, "recap": params["recap"]}

    # ── Contacts ──────────────────────────────────────────────────

    _CONTACT_FIELDS = (
        "name",
        "emails",
        "phone_numbers",
        "timezone",
        "job_title",
        "company",
        "country",
        "state",
        "city",
        "linkedin",
        "custom_fields",
    )

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        query = self._paged_query(
            params,
            (
                "email",
                "phone_number",
                "name",
                "company",
                "job_title",
                "timezone",
                "country",
                "state",
                "city",
                "sort",
                "exclude",
            ),
        )
        http, headers = self._http(credentials)
        data = http.get_json("/contacts", params=query, headers=headers)
        return self._page(data, "contacts")

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "contact")
        query = self._pick(params, ("exclude",))
        http, headers = self._http(credentials)
        data = http.get_json(f"/contacts/{uuid}", params=query, headers=headers)
        return {"contact": data.get("resource", {})}

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "emails")
        body = self._pick(params, self._CONTACT_FIELDS)
        return self._post_resource("/contacts", body, "contact", credentials)

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        uuid = self._required_uuid(params, "contact")
        body = self._pick(params, self._CONTACT_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return self._patch_resource(f"/contacts/{uuid}", body, "contact", credentials)

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        self._require_confirm(params)
        uuid = self._required_uuid(params, "contact")
        self._delete(f"/contacts/{uuid}", credentials)
        return {"deleted": True, "contact": params["contact"]}

    def _list_contact_custom_field_definitions(
        self, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json("/contacts/custom_field_definitions", headers=headers)
        return {"custom_field_definitions": data.get("collection", [])}

    def _get_contact_custom_field_definition(
        self, params: dict, credentials: dict
    ) -> dict:
        uuid = self._required_uuid(params, "custom_field_definition")
        return self._get_resource(
            f"/contacts/custom_field_definitions/{uuid}",
            "custom_field_definition",
            credentials,
        )
