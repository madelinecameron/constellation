"""Google Calendar (v3) provider adapter — pure business logic.

Capability map:
    google_calendar.list_calendars      -> GET /users/me/calendarList
    google_calendar.list_events         -> GET /calendars/{id}/events
    google_calendar.get_event           -> GET /calendars/{id}/events/{event_id}
    google_calendar.create_event        -> POST /calendars/{id}/events
    google_calendar.update_event        -> PATCH /calendars/{id}/events/{event_id}
    google_calendar.delete_event        -> DELETE /calendars/{id}/events/{event_id}
    google_calendar.move_event          -> POST /calendars/{src}/events/{event_id}/move
    google_calendar.respond_event       -> PATCH /calendars/{id}/events/{event_id} (attendees)
    google_calendar.free_busy           -> POST /freeBusy
    google_calendar.events_delta        -> GET /calendars/{id}/events with syncToken
    google_calendar.list_instances      -> GET /calendars/{id}/events/{event_id}/instances
    google_calendar.quick_add_event     -> POST /calendars/{id}/events/quickAdd
    google_calendar.import_event        -> POST /calendars/{id}/events/import
    google_calendar.watch_events        -> POST /calendars/{id}/events/watch
    google_calendar.get_calendar_list_entry -> GET /users/me/calendarList/{id}
    google_calendar.subscribe_calendar  -> POST /users/me/calendarList
    google_calendar.update_calendar_list_entry -> PATCH /users/me/calendarList/{id}
    google_calendar.unsubscribe_calendar -> DELETE /users/me/calendarList/{id}
    google_calendar.watch_calendar_list -> POST /users/me/calendarList/watch
    google_calendar.get_calendar        -> GET /calendars/{id}
    google_calendar.create_calendar     -> POST /calendars
    google_calendar.update_calendar     -> PATCH /calendars/{id}
    google_calendar.delete_calendar     -> DELETE /calendars/{id}
    google_calendar.clear_calendar      -> POST /calendars/{id}/clear
    google_calendar.transfer_calendar_ownership -> POST /calendars/{id}/transferOwnership
    google_calendar.list_acl            -> GET /calendars/{id}/acl
    google_calendar.get_acl_rule        -> GET /calendars/{id}/acl/{rule_id}
    google_calendar.create_acl_rule     -> POST /calendars/{id}/acl
    google_calendar.update_acl_rule     -> PATCH /calendars/{id}/acl/{rule_id}
    google_calendar.delete_acl_rule     -> DELETE /calendars/{id}/acl/{rule_id}
    google_calendar.watch_acl           -> POST /calendars/{id}/acl/watch
    google_calendar.list_settings       -> GET /users/me/settings
    google_calendar.get_setting         -> GET /users/me/settings/{setting}
    google_calendar.watch_settings      -> POST /users/me/settings/watch
    google_calendar.list_colors         -> GET /colors
    google_calendar.stop_channel        -> POST /channels/stop

Notes:
    - Auth: OAuth 2.0 Bearer. Set ``GOOGLE_CLIENT_ID`` / ``GOOGLE_CLIENT_SECRET``
      env vars to enable token refresh on expiry.
    - All datetimes are ISO 8601. For all-day events use ``date`` (YYYY-MM-DD);
      for timed events use ``dateTime`` with timezone.
    - Recurring events: ``list_events`` defaults to ``singleEvents=True`` (Go
      adapter parity), expanding recurrences. Pass ``single_events=False`` to
      get the master series + exceptions.
    - Delta sync: pass ``sync_token`` from the previous response to fetch only
      changes. The first call without a sync token must use a time window.
"""

import os
import uuid
from typing import Any, Optional
from urllib.parse import quote


from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)
from constellation_connector.google import build_oauth_client

API_BASE = "https://www.googleapis.com/calendar/v3"


class GoogleCalendarAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("GOOGLE_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "google_calendar.list_calendars",
            credentials,
            params={"max_results": 1},
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "google_calendar.list_calendars": self._list_calendars,
            "google_calendar.list_events": self._list_events,
            "google_calendar.get_event": self._get_event,
            "google_calendar.create_event": self._create_event,
            "google_calendar.update_event": self._update_event,
            "google_calendar.delete_event": self._delete_event,
            "google_calendar.move_event": self._move_event,
            "google_calendar.respond_event": self._respond_event,
            "google_calendar.free_busy": self._free_busy,
            "google_calendar.events_delta": self._events_delta,
            "google_calendar.list_instances": self._list_instances,
            "google_calendar.quick_add_event": self._quick_add_event,
            "google_calendar.list_acl": self._list_acl,
            "google_calendar.list_settings": self._list_settings,
            "google_calendar.list_colors": self._list_colors,
            "google_calendar.get_calendar": self._get_calendar,
            "google_calendar.create_calendar": self._create_calendar,
            "google_calendar.update_calendar": self._update_calendar,
            "google_calendar.delete_calendar": self._delete_calendar,
            "google_calendar.clear_calendar": self._clear_calendar,
            "google_calendar.transfer_calendar_ownership": (
                self._transfer_calendar_ownership
            ),
            "google_calendar.get_calendar_list_entry": self._get_calendar_list_entry,
            "google_calendar.subscribe_calendar": self._subscribe_calendar,
            "google_calendar.update_calendar_list_entry": (
                self._update_calendar_list_entry
            ),
            "google_calendar.unsubscribe_calendar": self._unsubscribe_calendar,
            "google_calendar.watch_calendar_list": self._watch_calendar_list,
            "google_calendar.import_event": self._import_event,
            "google_calendar.watch_events": self._watch_events,
            "google_calendar.get_acl_rule": self._get_acl_rule,
            "google_calendar.create_acl_rule": self._create_acl_rule,
            "google_calendar.update_acl_rule": self._update_acl_rule,
            "google_calendar.delete_acl_rule": self._delete_acl_rule,
            "google_calendar.watch_acl": self._watch_acl,
            "google_calendar.get_setting": self._get_setting,
            "google_calendar.watch_settings": self._watch_settings,
            "google_calendar.stop_channel": self._stop_channel,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        return self._http_factory(), oauth.auth_header()

    @staticmethod
    def _calendar_id(params: dict) -> str:
        return params.get("calendar_id") or "primary"

    # -- Calendars ------------------------------------------------------------

    def _list_calendars(self, params: dict, credentials: dict) -> dict:
        if params.get("sync_token") and params.get("min_access_role"):
            raise ExecutionError(
                BAD_REQUEST, "min_access_role cannot be combined with sync_token"
            )
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 100), 1, 250)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("show_hidden"):
            query["showHidden"] = "true"
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        if params.get("min_access_role"):
            query["minAccessRole"] = params["min_access_role"]
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
        resp = http.get_json("/users/me/calendarList", params=query, headers=headers)
        return {
            "calendars": [
                _strip_calendar_list_entry(c) for c in resp.get("items") or []
            ],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    def _get_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/users/me/calendarList/{_seg(cal_id)}", headers=headers)
        return {"calendar": _strip_calendar_list_entry(resp)}

    def _subscribe_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        body = {"id": cal_id, **_calendar_list_entry_payload(params)}
        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/calendarList",
            json=body,
            params=_color_rgb_query(body),
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"calendar": _strip_calendar_list_entry(resp)}

    def _update_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        body = _calendar_list_entry_payload(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/users/me/calendarList/{_seg(cal_id)}",
            json=body,
            params=_color_rgb_query(body),
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"calendar": _strip_calendar_list_entry(resp)}

    def _unsubscribe_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/calendarList/{_seg(cal_id)}", headers=headers)
        return {"removed": True, "calendar_id": cal_id}

    def _watch_calendar_list(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("min_access_role"):
            query["minAccessRole"] = params["min_access_role"]
        if params.get("show_hidden"):
            query["showHidden"] = "true"
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        return self._watch("/users/me/calendarList/watch", query, params, credentials)

    def _get_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        resp = http.get_json(f"/calendars/{_seg(cal_id)}", headers=headers)
        return {"calendar": _strip_calendar(resp)}

    def _create_calendar(self, params: dict, credentials: dict) -> dict:
        _required(params, "summary")
        body = _calendar_payload(params)
        http, headers = self._http(credentials)
        resp = http.post(
            "/calendars",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"calendar": _strip_calendar(resp)}

    def _update_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        body = _calendar_payload(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/calendars/{_seg(cal_id)}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"calendar": _strip_calendar(resp)}

    def _delete_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        if cal_id == "primary":
            raise ExecutionError(
                BAD_REQUEST,
                "the primary calendar cannot be deleted; use clear_calendar",
            )
        http, headers = self._http(credentials)
        http.delete(f"/calendars/{_seg(cal_id)}", headers=headers)
        return {"deleted": True, "calendar_id": cal_id}

    def _clear_calendar(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        http.post(f"/calendars/{_seg(cal_id)}/clear", headers=headers)
        return {"cleared": True, "calendar_id": cal_id}

    def _transfer_calendar_ownership(self, params: dict, credentials: dict) -> dict:
        cal_id = _required(params, "calendar_id")
        new_owner = _required(params, "new_data_owner")
        http, headers = self._http(credentials)
        http.post(
            f"/calendars/{_seg(cal_id)}/transferOwnership",
            params={"newDataOwner": new_owner, "useAdminAccess": "true"},
            headers=headers,
        )
        return {"transferred": True, "calendar_id": cal_id, "new_data_owner": new_owner}

    # -- Events: list / get ---------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        cal_id = self._calendar_id(params)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 250), 1, 2500)),
            "singleEvents": "true" if params.get("single_events", True) else "false",
        }
        if query["singleEvents"] == "true":
            query["orderBy"] = params.get("order_by", "startTime")
        if params.get("time_min"):
            query["timeMin"] = params["time_min"]
        if params.get("time_max"):
            query["timeMax"] = params["time_max"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        if params.get("updated_min"):
            query["updatedMin"] = params["updated_min"]
        if params.get("timezone"):
            query["timeZone"] = params["timezone"]
        _apply_event_filters(query, params)

        resp = http.get_json(
            f"/calendars/{_seg(cal_id)}/events", params=query, headers=headers
        )
        return {
            "events": [_strip_event(e) for e in resp.get("items") or []],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
            "summary": resp.get("summary"),
            "default_timezone": resp.get("timeZone"),
        }

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("timezone"):
            query["timeZone"] = params["timezone"]
        ev = http.get_json(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}",
            params=query,
            headers=headers,
        )
        return {"event": _strip_event(ev)}

    # -- Events: writes -------------------------------------------------------

    def _create_event(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        body = _build_event_payload(params, require_full=True)
        if params.get("event_id"):
            body["id"] = params["event_id"]
        http, headers = self._http(credentials)

        query: dict[str, str] = {}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        if params.get("conference_data_version"):
            query["conferenceDataVersion"] = str(params["conference_data_version"])
        if "attachments" in body:
            query["supportsAttachments"] = "true"
        if "eventLabelId" in body:
            query["eventLabelVersion"] = "1"

        resp = http.post(
            f"/calendars/{_seg(cal_id)}/events",
            json=body,
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    def _update_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        for immutable in ("event_type", "birthday_properties"):
            if immutable in params:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"{immutable} cannot be changed after the event is created",
                )
        cal_id = self._calendar_id(params)
        body = _build_event_payload(params, require_full=False)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        if "conferenceData" in body:
            query["conferenceDataVersion"] = "1"
        if "attachments" in body:
            query["supportsAttachments"] = "true"
        if "eventLabelId" in body:
            query["eventLabelVersion"] = "1"
        resp = http.patch(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}",
            json=body,
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    def _delete_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        http.delete(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}",
            params=query,
            headers=headers,
        )
        return {"deleted": True, "event_id": event_id}

    def _move_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        destination = _required(params, "destination_calendar_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query = {"destination": destination}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        resp = http.post(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}/move",
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    def _respond_event(self, params: dict, credentials: dict) -> dict:
        """Set *your* response on an invitation by patching attendees[].

        Pass ``response`` as ``accepted``, ``tentative``, or ``declined``.
        Optionally pass ``email`` for the attendee row to update (defaults to
        the signed-in user — caller should usually fill this in).
        """
        event_id = _required(params, "event_id")
        cal_id = self._calendar_id(params)
        response = _required(params, "response")
        if response not in ("accepted", "tentative", "declined", "needsAction"):
            raise ExecutionError(
                BAD_REQUEST,
                "response must be accepted | tentative | declined | needsAction",
            )

        http, headers = self._http(credentials)
        # Fetch the current event to merge attendees.
        existing = http.get_json(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}", headers=headers
        )
        attendees = list(existing.get("attendees") or [])
        target_email = (
            params.get("email")
            or params.get("attendee_email")
            or _self_email_from_event(existing)
        )
        if not target_email:
            raise ExecutionError(
                BAD_REQUEST,
                "could not determine which attendee to update; pass email param",
            )

        found = False
        for attendee in attendees:
            if (attendee.get("email") or "").lower() == target_email.lower():
                attendee["responseStatus"] = response
                if params.get("comment"):
                    attendee["comment"] = params["comment"]
                found = True
                break
        if not found:
            attendees.append(
                {
                    "email": target_email,
                    "responseStatus": response,
                    **({"comment": params["comment"]} if params.get("comment") else {}),
                }
            )

        body = {"attendees": attendees}
        query: dict[str, str] = {}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        resp = http.patch(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}",
            json=body,
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    def _import_event(self, params: dict, credentials: dict) -> dict:
        ical_uid = _required(params, "ical_uid")
        cal_id = self._calendar_id(params)
        body = _build_event_payload(params, require_full=False)
        if "start" not in body or "end" not in body:
            raise ExecutionError(
                BAD_REQUEST,
                "import_event requires start_datetime+end_datetime or start_date+end_date",
            )
        body["iCalUID"] = ical_uid
        if params.get("organizer_email"):
            body["organizer"] = {"email": params["organizer_email"]}
        query: dict[str, str] = {}
        if "conferenceData" in body:
            query["conferenceDataVersion"] = "1"
        if "attachments" in body:
            query["supportsAttachments"] = "true"
        if "eventLabelId" in body:
            query["eventLabelVersion"] = "1"
        http, headers = self._http(credentials)
        resp = http.post(
            f"/calendars/{_seg(cal_id)}/events/import",
            json=body,
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    def _watch_events(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        query: dict = {}
        if params.get("single_events"):
            query["singleEvents"] = "true"
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        _apply_event_filters(query, params)
        return self._watch(
            f"/calendars/{_seg(cal_id)}/events/watch", query, params, credentials
        )

    # -- Free/busy ------------------------------------------------------------

    def _free_busy(self, params: dict, credentials: dict) -> dict:
        time_min = _required(params, "time_min")
        time_max = _required(params, "time_max")
        items = params.get("items") or [{"id": "primary"}]
        normalized_items = [
            ({"id": i} if isinstance(i, str) else {"id": i.get("id")})
            for i in items
            if i
        ]
        body = {
            "timeMin": time_min,
            "timeMax": time_max,
            "items": normalized_items,
        }
        if params.get("timezone"):
            body["timeZone"] = params["timezone"]
        if params.get("calendar_expansion_max"):
            body["calendarExpansionMax"] = int(params["calendar_expansion_max"])

        http, headers = self._http(credentials)
        resp = http.post(
            "/freeBusy",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        calendars = resp.get("calendars") or {}
        return {
            "calendars": {
                cal_id: {
                    "busy": entry.get("busy") or [],
                    "errors": entry.get("errors") or [],
                }
                for cal_id, entry in calendars.items()
            },
        }

    # -- Delta ----------------------------------------------------------------

    def _events_delta(self, params: dict, credentials: dict) -> dict:
        """Incremental sync via syncToken.

        First call: pass ``time_min`` (and optionally ``time_max``); the
        response includes ``next_sync_token``.
        Subsequent calls: pass ``sync_token`` from the prior response.
        """
        cal_id = self._calendar_id(params)
        sync_token = params.get("sync_token")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 250), 1, 2500)),
            "singleEvents": "true",
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if sync_token:
            query["syncToken"] = sync_token
        else:
            time_min = _required(params, "time_min")
            query["timeMin"] = time_min
            if params.get("time_max"):
                query["timeMax"] = params["time_max"]

        resp = http.get_json(
            f"/calendars/{_seg(cal_id)}/events", params=query, headers=headers
        )
        return {
            "events": [_strip_event(e) for e in resp.get("items") or []],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    # -- Instances / quick add ------------------------------------------------

    def _list_instances(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 250), 1, 2500)),
        }
        if params.get("time_min"):
            query["timeMin"] = params["time_min"]
        if params.get("time_max"):
            query["timeMax"] = params["time_max"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        if params.get("original_start"):
            query["originalStart"] = params["original_start"]
        if params.get("timezone"):
            query["timeZone"] = params["timezone"]
        resp = http.get_json(
            f"/calendars/{_seg(cal_id)}/events/{_seg(event_id)}/instances",
            params=query,
            headers=headers,
        )
        return {
            "instances": [_strip_event(e) for e in resp.get("items") or []],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _quick_add_event(self, params: dict, credentials: dict) -> dict:
        text = _required(params, "text")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {"text": text}
        if params.get("send_updates"):
            query["sendUpdates"] = params["send_updates"]
        resp = http.post(
            f"/calendars/{_seg(cal_id)}/events/quickAdd",
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"event": _strip_event(resp)}

    # -- ACL / settings / colors ----------------------------------------------

    def _list_acl(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 100), 1, 250)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
        resp = http.get_json(
            f"/calendars/{_seg(cal_id)}/acl", params=query, headers=headers
        )
        return {
            "rules": resp.get("items") or [],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    def _get_acl_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/calendars/{_seg(cal_id)}/acl/{_seg(rule_id)}", headers=headers
        )
        return {"rule": _strip_acl_rule(resp)}

    def _create_acl_rule(self, params: dict, credentials: dict) -> dict:
        role = _required(params, "role")
        scope_type = _required(params, "scope_type")
        cal_id = self._calendar_id(params)
        scope: dict = {"type": scope_type}
        if scope_type != "default":
            scope["value"] = _required(params, "scope_value")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/calendars/{_seg(cal_id)}/acl",
            json={"role": role, "scope": scope},
            params=_send_notifications_query(params),
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"rule": _strip_acl_rule(resp)}

    def _update_acl_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        role = _required(params, "role")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/calendars/{_seg(cal_id)}/acl/{_seg(rule_id)}",
            json={"role": role},
            params=_send_notifications_query(params),
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"rule": _strip_acl_rule(resp)}

    def _delete_acl_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        cal_id = self._calendar_id(params)
        http, headers = self._http(credentials)
        http.delete(f"/calendars/{_seg(cal_id)}/acl/{_seg(rule_id)}", headers=headers)
        return {"deleted": True, "rule_id": rule_id}

    def _watch_acl(self, params: dict, credentials: dict) -> dict:
        cal_id = self._calendar_id(params)
        query: dict[str, str] = {}
        if params.get("show_deleted"):
            query["showDeleted"] = "true"
        return self._watch(
            f"/calendars/{_seg(cal_id)}/acl/watch", query, params, credentials
        )

    def _get_setting(self, params: dict, credentials: dict) -> dict:
        setting = _required(params, "setting")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/users/me/settings/{_seg(setting)}", headers=headers)
        return {"setting": {"id": resp.get("id"), "value": resp.get("value")}}

    def _watch_settings(self, params: dict, credentials: dict) -> dict:
        return self._watch("/users/me/settings/watch", {}, params, credentials)

    # -- Push notification channels -------------------------------------------

    def _watch(self, path: str, query: dict, params: dict, credentials: dict) -> dict:
        body: dict = {
            "id": _required(params, "channel_id"),
            "type": "web_hook",
            "address": _required(params, "address"),
        }
        if not body["address"].startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "address must be an https:// URL")
        if params.get("token"):
            body["token"] = params["token"]
        if params.get("ttl_seconds"):
            body["params"] = {"ttl": str(int(params["ttl_seconds"]))}
        http, headers = self._http(credentials)
        resp = http.post(
            path,
            json=body,
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"channel": _strip_channel(resp)}

    def _stop_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _required(params, "channel_id")
        resource_id = _required(params, "resource_id")
        http, headers = self._http(credentials)
        http.post(
            "/channels/stop",
            json={"id": channel_id, "resourceId": resource_id},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"stopped": True, "channel_id": channel_id}

    def _list_settings(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 100), 1, 250)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
        resp = http.get_json("/users/me/settings", params=query, headers=headers)
        return {
            "settings": resp.get("items") or [],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    def _list_colors(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/colors", headers=headers)
        return {
            "calendar": resp.get("calendar") or {},
            "event": resp.get("event") or {},
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="@:")


def _apply_event_filters(query: dict, params: dict) -> None:
    if params.get("event_types"):
        query["eventTypes"] = list(params["event_types"])
    if params.get("ical_uid"):
        query["iCalUID"] = params["ical_uid"]
    if params.get("private_extended_property"):
        query["privateExtendedProperty"] = list(params["private_extended_property"])
    if params.get("shared_extended_property"):
        query["sharedExtendedProperty"] = list(params["shared_extended_property"])
    if params.get("show_hidden_invitations"):
        query["showHiddenInvitations"] = "true"


def _send_notifications_query(params: dict) -> dict:
    if "send_notifications" in params:
        return {
            "sendNotifications": "true" if params["send_notifications"] else "false"
        }
    return {}


def _calendar_payload(params: dict) -> dict:
    body: dict = {}
    for src, dst in (
        ("summary", "summary"),
        ("description", "description"),
        ("location", "location"),
        ("timezone", "timeZone"),
        ("label_properties", "labelProperties"),
        ("auto_accept_invitations", "autoAcceptInvitations"),
    ):
        if src in params:
            body[dst] = params[src]
    return body


def _calendar_list_entry_payload(params: dict) -> dict:
    body: dict = {}
    for src, dst in (
        ("summary_override", "summaryOverride"),
        ("color_id", "colorId"),
        ("background_color", "backgroundColor"),
        ("foreground_color", "foregroundColor"),
        ("hidden", "hidden"),
        ("selected", "selected"),
        ("default_reminders", "defaultReminders"),
    ):
        if src in params:
            body[dst] = params[src]
    return body


def _color_rgb_query(body: dict) -> dict:
    if "backgroundColor" in body or "foregroundColor" in body:
        return {"colorRgbFormat": "true"}
    return {}


def _strip_calendar(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "summary": c.get("summary"),
        "description": c.get("description"),
        "location": c.get("location"),
        "timezone": c.get("timeZone"),
        "data_owner": c.get("dataOwner"),
        "conference_properties": c.get("conferenceProperties"),
        "label_properties": c.get("labelProperties"),
        "auto_accept_invitations": c.get("autoAcceptInvitations"),
    }


def _strip_acl_rule(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "role": r.get("role"),
        "scope": r.get("scope"),
    }


def _strip_channel(ch: dict) -> dict:
    # token: caller-chosen secret used to authenticate incoming notifications.
    ch = scrub.drop(ch, ["token"])
    return {
        "id": ch.get("id"),
        "resource_id": ch.get("resourceId"),
        "resource_uri": ch.get("resourceUri"),
        "expiration": ch.get("expiration"),
    }


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _self_email_from_event(event: dict) -> Optional[str]:
    """Pick the attendee row marked ``self`` (Google sets this for the signed-in user)."""
    for a in event.get("attendees") or []:
        if a.get("self"):
            return a.get("email")
    return None


def _build_event_payload(params: dict, *, require_full: bool) -> dict:
    body: dict = {}
    timezone = params.get("timezone")

    for src, dst in (
        ("summary", "summary"),
        ("description", "description"),
        ("location", "location"),
        ("status", "status"),
        ("transparency", "transparency"),
        ("visibility", "visibility"),
        ("color_id", "colorId"),
    ):
        if src in params:
            body[dst] = params[src]

    # Handle datetime / all-day variants.
    if "start_datetime" in params:
        body["start"] = {
            "dateTime": params["start_datetime"],
            **({"timeZone": timezone} if timezone else {}),
        }
    if "end_datetime" in params:
        body["end"] = {
            "dateTime": params["end_datetime"],
            **({"timeZone": timezone} if timezone else {}),
        }
    if "start_date" in params:
        body["start"] = {"date": params["start_date"]}
    if "end_date" in params:
        body["end"] = {"date": params["end_date"]}

    if "attendees" in params:
        body["attendees"] = [
            {"email": a} if isinstance(a, str) else _attendee_payload(a)
            for a in params["attendees"]
        ]
    if "recurrence" in params:
        body["recurrence"] = list(params["recurrence"])
    if "reminders" in params:
        body["reminders"] = params["reminders"]
    if "guests_can_invite_others" in params:
        body["guestsCanInviteOthers"] = bool(params["guests_can_invite_others"])
    if "guests_can_modify" in params:
        body["guestsCanModify"] = bool(params["guests_can_modify"])
    if "guests_can_see_other_guests" in params:
        body["guestsCanSeeOtherGuests"] = bool(params["guests_can_see_other_guests"])
    if "conference_data" in params:
        body["conferenceData"] = params["conference_data"]
    for src, dst in (
        ("event_type", "eventType"),
        ("birthday_properties", "birthdayProperties"),
        ("focus_time_properties", "focusTimeProperties"),
        ("out_of_office_properties", "outOfOfficeProperties"),
        ("working_location_properties", "workingLocationProperties"),
        ("extended_properties", "extendedProperties"),
        ("attachments", "attachments"),
        ("source", "source"),
        ("event_label_id", "eventLabelId"),
    ):
        if src in params:
            body[dst] = params[src]
    if params.get("create_meet"):
        # Convenience: synthesize a request to create a Google Meet conference.
        body["conferenceData"] = {
            "createRequest": {
                "requestId": params.get("conference_request_id") or uuid.uuid4().hex,
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        }

    if require_full:
        for required in ("summary",):
            if required not in body:
                raise ExecutionError(
                    BAD_REQUEST, f"missing required field for create_event: {required}"
                )
        if "start" not in body or "end" not in body:
            raise ExecutionError(
                BAD_REQUEST,
                "create_event requires start_datetime+end_datetime or start_date+end_date",
            )
    return body


def _attendee_payload(a: dict) -> dict:
    out = {}
    for src, dst in (
        ("email", "email"),
        ("display_name", "displayName"),
        ("optional", "optional"),
        ("response_status", "responseStatus"),
        ("comment", "comment"),
        ("organizer", "organizer"),
    ):
        if src in a:
            out[dst] = a[src]
    return out


def _strip_calendar_list_entry(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "summary": c.get("summary"),
        "description": c.get("description"),
        "timezone": c.get("timeZone"),
        "color_id": c.get("colorId"),
        "background_color": c.get("backgroundColor"),
        "foreground_color": c.get("foregroundColor"),
        "primary": c.get("primary", False),
        "selected": c.get("selected"),
        "access_role": c.get("accessRole"),
        "default_reminders": c.get("defaultReminders", []),
        "deleted": c.get("deleted", False),
        "hidden": c.get("hidden", False),
        "summary_override": c.get("summaryOverride"),
        "location": c.get("location"),
    }


def _strip_event(ev: dict) -> dict:
    return {
        "id": ev.get("id"),
        "ical_uid": ev.get("iCalUID"),
        "status": ev.get("status"),
        "summary": ev.get("summary"),
        "description": ev.get("description"),
        "location": ev.get("location"),
        "html_link": ev.get("htmlLink"),
        "hangout_link": ev.get("hangoutLink"),
        "start": ev.get("start"),
        "end": ev.get("end"),
        "all_day": _is_all_day(ev),
        "creator": ev.get("creator"),
        "organizer": ev.get("organizer"),
        "attendees": [
            {
                "email": a.get("email"),
                "display_name": a.get("displayName"),
                "response_status": a.get("responseStatus"),
                "optional": a.get("optional", False),
                "self": a.get("self", False),
                "organizer": a.get("organizer", False),
                "comment": a.get("comment"),
            }
            for a in ev.get("attendees") or []
        ],
        "recurrence": ev.get("recurrence", []),
        "recurring_event_id": ev.get("recurringEventId"),
        "original_start_time": ev.get("originalStartTime"),
        "transparency": ev.get("transparency"),
        "visibility": ev.get("visibility"),
        "color_id": ev.get("colorId"),
        "conference_data": ev.get("conferenceData"),
        "reminders": ev.get("reminders"),
        "event_type": ev.get("eventType"),
        "event_label_id": ev.get("eventLabelId"),
        "birthday_properties": ev.get("birthdayProperties"),
        "attachments": ev.get("attachments", []),
        "extended_properties": ev.get("extendedProperties"),
        "focus_time_properties": ev.get("focusTimeProperties"),
        "out_of_office_properties": ev.get("outOfOfficeProperties"),
        "working_location_properties": ev.get("workingLocationProperties"),
        "created": ev.get("created"),
        "updated": ev.get("updated"),
    }


def _is_all_day(ev: dict) -> bool:
    start = ev.get("start") or {}
    end = ev.get("end") or {}
    return "date" in start or "date" in end
