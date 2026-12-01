"""Outlook Calendar (Microsoft Graph) provider adapter — pure business logic.

Capability map:
    outlook_calendar.list_calendars     -> GET /me/calendars
    outlook_calendar.list_events        -> GET /me/events (or /me/calendars/{id}/events)
    outlook_calendar.calendar_view      -> GET /me/calendarView (auto-expands recurrences)
    outlook_calendar.get_event          -> GET /me/events/{id}
    outlook_calendar.create_event       -> POST /me/events
    outlook_calendar.update_event       -> PATCH /me/events/{id}
    outlook_calendar.delete_event       -> DELETE /me/events/{id}
    outlook_calendar.respond_event      -> POST /me/events/{id}/{accept|tentativelyAccept|decline}
    outlook_calendar.get_schedule       -> POST /me/calendar/getSchedule (free/busy)
    outlook_calendar.delta_events       -> GET /me/calendarView/delta (incremental sync)
    outlook_calendar.list_instances     -> GET /me/events/{id}/instances
    outlook_calendar.forward_event      -> POST /me/events/{id}/forward
    outlook_calendar.cancel_event       -> POST /me/events/{id}/cancel
    outlook_calendar.find_meeting_times -> POST /me/findMeetingTimes
    outlook_calendar.permanent_delete_event -> POST /me/events/{id}/permanentDelete
    outlook_calendar.dismiss_reminder   -> POST /me/events/{id}/dismissReminder
    outlook_calendar.snooze_reminder    -> POST /me/events/{id}/snoozeReminder
    outlook_calendar.list_reminders     -> GET /me/reminderView(...)
    outlook_calendar.get_calendar       -> GET /me/calendar or /me/calendars/{id}
    outlook_calendar.create_calendar    -> POST /me/calendars
    outlook_calendar.update_calendar    -> PATCH /me/calendars/{id}
    outlook_calendar.delete_calendar    -> DELETE /me/calendars/{id}
    outlook_calendar.permanent_delete_calendar -> POST /me/calendars/{id}/permanentDelete
    outlook_calendar.delta_calendars    -> GET /me/calendars/delta
    outlook_calendar.*_calendar_group*  -> /me/calendarGroups
    outlook_calendar.*_calendar_permission* -> /me/calendar(s/{id})/calendarPermissions
    outlook_calendar.*_event_attachment* -> /me/events/{id}/attachments
    outlook_calendar.*_event_extension  -> /me/events/{id}/extensions
    outlook_calendar.*_categor*         -> /me/outlook/masterCategories
    outlook_calendar.get_mailbox_settings / update_mailbox_settings -> /me/mailboxSettings
    outlook_calendar.list_time_zones    -> GET /me/outlook/supportedTimeZones
    outlook_calendar.get_me             -> GET /me
    outlook_calendar.list_supported_languages -> GET /me/outlook/supportedLanguages
    outlook_calendar.*_shared_*         -> /users/{user_id}/calendar(s), events, calendarView
                                           and events/{id}/{accept|decline|cancel|forward}
    outlook_calendar.list_groups        -> GET /me/memberOf/microsoft.graph.group
    outlook_calendar.*_group_*          -> /groups/{group_id}/calendar, events, calendarView
    outlook_calendar.*_place*           -> /places (rooms, room lists, workspaces)

Notes:
    - Time zone is critical for calendar APIs. Pass ``timezone`` (IANA name or
      Windows TZ) on construction or per-request via params; sets
      ``Prefer: outlook.timezone`` so all dateTime fields render in that zone.
    - Recurring events: use ``calendar_view`` to get expanded instances within a
      window, or ``list_events`` for the master + exceptions.
"""

import os
import re
from typing import Any, Optional
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    probe_verify,
)
from constellation_connector.microsoft_graph import (
    GRAPH_BASE,
    TENANT_COMMON,
    graph_client_from_credentials,
)


class OutlookCalendarAdapter:
    """Adapter for Microsoft Outlook Calendar via the Graph API."""

    EVENT_SELECT = (
        "id,subject,bodyPreview,organizer,attendees,start,end,location,"
        "isAllDay,isCancelled,isOrganizer,recurrence,seriesMasterId,"
        "type,showAs,sensitivity,onlineMeetingUrl,webLink,categories"
    )

    def __init__(
        self,
        tenant: str = TENANT_COMMON,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        timezone: Optional[str] = None,
    ):
        self.tenant = tenant or os.environ.get("MS_TENANT", TENANT_COMMON)
        self.client_id = client_id or os.environ.get("MS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("MS_CLIENT_SECRET")
        self.timezone = timezone or os.environ.get("MS_TIMEZONE")
        self._graph_client_factory = graph_client_from_credentials

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "outlook_calendar.list_calendars", credentials, params={"top": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "outlook_calendar.list_calendars": self._list_calendars,
            "outlook_calendar.list_events": self._list_events,
            "outlook_calendar.calendar_view": self._calendar_view,
            "outlook_calendar.get_event": self._get_event,
            "outlook_calendar.create_event": self._create_event,
            "outlook_calendar.update_event": self._update_event,
            "outlook_calendar.delete_event": self._delete_event,
            "outlook_calendar.respond_event": self._respond_event,
            "outlook_calendar.get_schedule": self._get_schedule,
            "outlook_calendar.delta_events": self._delta_events,
            "outlook_calendar.list_instances": self._list_instances,
            "outlook_calendar.forward_event": self._forward_event,
            "outlook_calendar.cancel_event": self._cancel_event,
            "outlook_calendar.find_meeting_times": self._find_meeting_times,
            "outlook_calendar.permanent_delete_event": self._permanent_delete_event,
            "outlook_calendar.dismiss_reminder": self._dismiss_reminder,
            "outlook_calendar.snooze_reminder": self._snooze_reminder,
            "outlook_calendar.list_reminders": self._list_reminders,
            "outlook_calendar.get_calendar": self._get_calendar,
            "outlook_calendar.create_calendar": self._create_calendar,
            "outlook_calendar.update_calendar": self._update_calendar,
            "outlook_calendar.delete_calendar": self._delete_calendar,
            "outlook_calendar.permanent_delete_calendar": (
                self._permanent_delete_calendar
            ),
            "outlook_calendar.delta_calendars": self._delta_calendars,
            "outlook_calendar.list_calendar_groups": self._list_calendar_groups,
            "outlook_calendar.get_calendar_group": self._get_calendar_group,
            "outlook_calendar.create_calendar_group": self._create_calendar_group,
            "outlook_calendar.update_calendar_group": self._update_calendar_group,
            "outlook_calendar.delete_calendar_group": self._delete_calendar_group,
            "outlook_calendar.list_calendar_group_calendars": (
                self._list_calendar_group_calendars
            ),
            "outlook_calendar.list_calendar_permissions": (
                self._list_calendar_permissions
            ),
            "outlook_calendar.get_calendar_permission": self._get_calendar_permission,
            "outlook_calendar.create_calendar_permission": (
                self._create_calendar_permission
            ),
            "outlook_calendar.update_calendar_permission": (
                self._update_calendar_permission
            ),
            "outlook_calendar.delete_calendar_permission": (
                self._delete_calendar_permission
            ),
            "outlook_calendar.list_event_attachments": self._list_event_attachments,
            "outlook_calendar.get_event_attachment": self._get_event_attachment,
            "outlook_calendar.add_event_attachment": self._add_event_attachment,
            "outlook_calendar.delete_event_attachment": self._delete_event_attachment,
            "outlook_calendar.create_event_extension": self._create_event_extension,
            "outlook_calendar.get_event_extension": self._get_event_extension,
            "outlook_calendar.update_event_extension": self._update_event_extension,
            "outlook_calendar.delete_event_extension": self._delete_event_extension,
            "outlook_calendar.list_categories": self._list_categories,
            "outlook_calendar.get_category": self._get_category,
            "outlook_calendar.create_category": self._create_category,
            "outlook_calendar.update_category": self._update_category,
            "outlook_calendar.delete_category": self._delete_category,
            "outlook_calendar.get_mailbox_settings": self._get_mailbox_settings,
            "outlook_calendar.update_mailbox_settings": self._update_mailbox_settings,
            "outlook_calendar.list_time_zones": self._list_time_zones,
            "outlook_calendar.get_me": self._get_me,
            "outlook_calendar.list_supported_languages": (
                self._list_supported_languages
            ),
            "outlook_calendar.list_shared_calendars": self._list_shared_calendars,
            "outlook_calendar.get_shared_calendar": self._get_shared_calendar,
            "outlook_calendar.list_shared_events": self._list_shared_events,
            "outlook_calendar.shared_calendar_view": self._shared_calendar_view,
            "outlook_calendar.get_shared_event": self._get_shared_event,
            "outlook_calendar.delta_shared_events": self._delta_shared_events,
            "outlook_calendar.create_shared_event": self._create_shared_event,
            "outlook_calendar.update_shared_event": self._update_shared_event,
            "outlook_calendar.delete_shared_event": self._delete_shared_event,
            "outlook_calendar.respond_shared_event": self._respond_shared_event,
            "outlook_calendar.cancel_shared_event": self._cancel_shared_event,
            "outlook_calendar.forward_shared_event": self._forward_shared_event,
            "outlook_calendar.list_groups": self._list_groups,
            "outlook_calendar.get_group_calendar": self._get_group_calendar,
            "outlook_calendar.list_group_events": self._list_group_events,
            "outlook_calendar.group_calendar_view": self._group_calendar_view,
            "outlook_calendar.get_group_event": self._get_group_event,
            "outlook_calendar.create_group_event": self._create_group_event,
            "outlook_calendar.update_group_event": self._update_group_event,
            "outlook_calendar.delete_group_event": self._delete_group_event,
            "outlook_calendar.list_places": self._list_places,
            "outlook_calendar.list_room_list_places": self._list_room_list_places,
            "outlook_calendar.get_place": self._get_place,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _graph(self, credentials: dict, timezone: Optional[str] = None):
        return self._graph_client_factory(
            credentials=credentials,
            tenant=self.tenant,
            client_id=self.client_id,
            client_secret=self.client_secret,
            timezone=timezone or self.timezone,
        )

    # -- Calendars ------------------------------------------------------------

    def _list_calendars(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get(
            "/me/calendars",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {"calendars": [_strip_calendar(c) for c in page.get("value", [])]}

    # -- Events ---------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials, timezone=params.get("timezone"))
        path = "/me/events"
        if params.get("calendar_id"):
            path = f"/me/calendars/{_seg(params['calendar_id'])}/events"

        query: dict[str, str] = {
            "$select": params.get("select", self.EVENT_SELECT),
            "$top": str(_clamp(params.get("top", 50), 1, 200)),
            "$orderby": params.get("orderby", "start/dateTime ASC"),
        }
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("skip"):
            query["$skip"] = str(int(params["skip"]))

        page = graph.get(path, params=query)
        return {
            "events": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _calendar_view(self, params: dict, credentials: dict) -> dict:
        """List events expanded across a time window (recurrences inflated)."""
        start = _required(params, "start_datetime")
        end = _required(params, "end_datetime")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        path = "/me/calendarView"
        if params.get("calendar_id"):
            path = f"/me/calendars/{_seg(params['calendar_id'])}/calendarView"

        query: dict[str, str] = {
            "startDateTime": start,
            "endDateTime": end,
            "$select": params.get("select", self.EVENT_SELECT),
            "$top": str(_clamp(params.get("top", 100), 1, 500)),
            "$orderby": "start/dateTime ASC",
        }
        page = graph.get(path, params=query)
        return {
            "events": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        ev = graph.get(f"/me/events/{_seg(event_id)}")
        return {"event": _strip_event(ev, full=True)}

    def _create_event(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials, timezone=params.get("timezone"))
        body = _build_event_payload(params, require_full=True)
        path = "/me/events"
        if params.get("calendar_id"):
            path = f"/me/calendars/{_seg(params['calendar_id'])}/events"
        created = graph.post(path, json=body)
        return {"event": _strip_event(created, full=True)}

    def _update_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        body = _build_event_payload(params, require_full=False)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        updated = graph.patch(f"/me/events/{_seg(event_id)}", json=body)
        return {"event": _strip_event(updated, full=True)}

    def _delete_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/events/{_seg(event_id)}")
        return {"deleted": True, "event_id": event_id}

    def _respond_event(self, params: dict, credentials: dict) -> dict:
        return self._respond_owner_event("/me", params, credentials)

    def _respond_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        response = _required(params, "response")
        action_map = {
            "accept": "accept",
            "tentative": "tentativelyAccept",
            "decline": "decline",
        }
        action = action_map.get(response)
        if not action:
            raise ExecutionError(
                BAD_REQUEST,
                "response must be one of: accept, tentative, decline",
            )
        graph = self._graph(credentials)
        body = {"sendResponse": bool(params.get("send_response", True))}
        if params.get("comment"):
            body["comment"] = params["comment"]
        proposed_start = params.get("proposed_start_datetime")
        proposed_end = params.get("proposed_end_datetime")
        if proposed_start or proposed_end:
            if response == "accept":
                raise ExecutionError(
                    BAD_REQUEST,
                    "a new time can only be proposed with tentative or decline",
                )
            if not (proposed_start and proposed_end):
                raise ExecutionError(
                    BAD_REQUEST,
                    "proposed_start_datetime and proposed_end_datetime go together",
                )
            if not body["sendResponse"]:
                raise ExecutionError(
                    BAD_REQUEST, "send_response must be true to propose a new time"
                )
            body["proposedNewTime"] = {
                "start": _datetime_field(proposed_start, params.get("timezone")),
                "end": _datetime_field(proposed_end, params.get("timezone")),
            }
        graph.post(f"{base}/events/{_seg(event_id)}/{action}", json=body)
        return {"responded": True, "response": response}

    # -- Free/busy ------------------------------------------------------------

    def _get_schedule(self, params: dict, credentials: dict) -> dict:
        """Free/busy lookup for one or more attendees."""
        emails = params.get("schedules") or []
        if not emails:
            raise ExecutionError(BAD_REQUEST, "schedules (list of emails) required")
        start = _required(params, "start_datetime")
        end = _required(params, "end_datetime")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        body = {
            "schedules": emails,
            "startTime": _datetime_field(start, params.get("timezone")),
            "endTime": _datetime_field(end, params.get("timezone")),
            "availabilityViewInterval": int(
                params.get("availability_view_interval", 30)
            ),
        }
        result = graph.post("/me/calendar/getSchedule", json=body)
        return {"schedules": result.get("value", [])}

    # -- Instances / forward / cancel / find_meeting_times -------------------

    def _list_instances(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        start = _required(params, "start_datetime")
        end = _required(params, "end_datetime")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        query: dict[str, str] = {
            "startDateTime": start,
            "endDateTime": end,
            "$select": params.get("select", self.EVENT_SELECT),
            "$top": str(_clamp(params.get("top", 100), 1, 500)),
        }
        page = graph.get(f"/me/events/{_seg(event_id)}/instances", params=query)
        return {
            "events": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _forward_event(self, params: dict, credentials: dict) -> dict:
        return self._forward_owner_event("/me", params, credentials)

    def _forward_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        recipients = params.get("to_recipients") or []
        if not recipients:
            raise ExecutionError(BAD_REQUEST, "to_recipients must not be empty")
        graph = self._graph(credentials)
        body = {
            "toRecipients": [{"emailAddress": {"address": r}} for r in recipients],
        }
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph.post(f"{base}/events/{_seg(event_id)}/forward", json=body)
        return {"forwarded": True, "event_id": event_id}

    def _cancel_event(self, params: dict, credentials: dict) -> dict:
        return self._cancel_owner_event("/me", params, credentials)

    def _cancel_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        body: dict = {}
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph.post(f"{base}/events/{_seg(event_id)}/cancel", json=body or None)
        return {"cancelled": True, "event_id": event_id}

    def _find_meeting_times(self, params: dict, credentials: dict) -> dict:
        attendees = params.get("attendees") or []
        if not attendees:
            raise ExecutionError(BAD_REQUEST, "attendees must not be empty")
        graph = self._graph(credentials)
        body: dict = {
            "attendees": [
                {
                    "emailAddress": {"address": a},
                    "type": "required",
                }
                for a in attendees
            ],
        }
        if params.get("meeting_duration"):
            body["meetingDuration"] = params["meeting_duration"]
        if params.get("max_candidates"):
            body["maxCandidates"] = int(params["max_candidates"])
        if params.get("minimum_attendee_percentage") is not None:
            body["minimumAttendeePercentage"] = float(
                params["minimum_attendee_percentage"]
            )
        if params.get("time_constraint"):
            body["timeConstraint"] = params["time_constraint"]
        if params.get("location_constraint"):
            body["locationConstraint"] = params["location_constraint"]
        result = graph.post("/me/findMeetingTimes", json=body)
        return {
            "meeting_time_suggestions": result.get("meetingTimeSuggestions", []),
        }

    # -- Delta sync -----------------------------------------------------------

    def _delta_events(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials, timezone=params.get("timezone"))
        delta_link = params.get("delta_link")
        if delta_link:
            path = _graph_link(delta_link, "/me/calendarview/delta")
        else:
            path = "/me/calendarView/delta?" + _window_query(params)
        items, next_delta = graph.delta(path)
        return {
            "events": [_strip_event(e) for e in items],
            "next_delta_link": next_delta,
        }

    # -- Event lifecycle extras -----------------------------------------------

    def _permanent_delete_event(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        graph.post(f"/me/events/{_seg(event_id)}/permanentDelete")
        return {"permanently_deleted": True, "event_id": event_id}

    def _dismiss_reminder(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        graph.post(f"/me/events/{_seg(event_id)}/dismissReminder")
        return {"dismissed": True, "event_id": event_id}

    def _snooze_reminder(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        new_time = _required(params, "new_reminder_datetime")
        graph = self._graph(credentials)
        body = {"newReminderTime": _datetime_field(new_time, params.get("timezone"))}
        graph.post(f"/me/events/{_seg(event_id)}/snoozeReminder", json=body)
        return {"snoozed": True, "event_id": event_id}

    def _list_reminders(self, params: dict, credentials: dict) -> dict:
        start = _odata_datetime(_required(params, "start_datetime"), "start_datetime")
        end = _odata_datetime(_required(params, "end_datetime"), "end_datetime")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        page = graph.get(
            f"/me/reminderView(startDateTime='{start}',endDateTime='{end}')"
        )
        return {
            "reminders": [
                {
                    "event_id": r.get("eventId"),
                    "subject": r.get("eventSubject"),
                    "web_link": r.get("eventWebLink"),
                    "start": r.get("eventStartTime"),
                    "end": r.get("eventEndTime"),
                    "location": (r.get("eventLocation") or {}).get("displayName"),
                    "fire_time": r.get("reminderFireTime"),
                }
                for r in page.get("value", [])
            ]
        }

    # -- Calendar management --------------------------------------------------

    def _get_calendar(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        cal = graph.get(_calendar_path(params.get("calendar_id")))
        return {"calendar": _strip_calendar(cal, full=True)}

    def _create_calendar(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        graph = self._graph(credentials)
        body: dict = {"name": name}
        if params.get("color"):
            body["color"] = params["color"]
        path = "/me/calendars"
        if params.get("calendar_group_id"):
            path = f"/me/calendarGroups/{_seg(params['calendar_group_id'])}/calendars"
        created = graph.post(path, json=body)
        return {"calendar": _strip_calendar(created, full=True)}

    def _update_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _required(params, "calendar_id")
        body: dict = {}
        if "name" in params:
            body["name"] = params["name"]
        if "color" in params:
            body["color"] = params["color"]
        if "is_default" in params:
            body["isDefaultCalendar"] = bool(params["is_default"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        updated = graph.patch(f"/me/calendars/{_seg(calendar_id)}", json=body)
        return {"calendar": _strip_calendar(updated, full=True)}

    def _delete_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _required(params, "calendar_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/calendars/{_seg(calendar_id)}")
        return {"deleted": True, "calendar_id": calendar_id}

    def _permanent_delete_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _required(params, "calendar_id")
        graph = self._graph(credentials)
        graph.post(f"/me/calendars/{_seg(calendar_id)}/permanentDelete")
        return {"permanently_deleted": True, "calendar_id": calendar_id}

    def _delta_calendars(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        path = (
            _graph_link(delta_link, "/me/calendars/delta")
            if delta_link
            else "/me/calendars/delta"
        )
        items, next_delta = graph.delta(path)
        return {
            "calendars": [_strip_delta_calendar(c) for c in items],
            "next_delta_link": next_delta,
        }

    # -- Calendar groups ------------------------------------------------------

    def _list_calendar_groups(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get(
            "/me/calendarGroups",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "calendar_groups": [_strip_group(g) for g in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_calendar_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "calendar_group_id")
        graph = self._graph(credentials)
        group = graph.get(f"/me/calendarGroups/{_seg(group_id)}")
        return {"calendar_group": _strip_group(group)}

    def _create_calendar_group(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        graph = self._graph(credentials)
        created = graph.post("/me/calendarGroups", json={"name": name})
        return {"calendar_group": _strip_group(created)}

    def _update_calendar_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "calendar_group_id")
        name = _required(params, "name")
        graph = self._graph(credentials)
        updated = graph.patch(
            f"/me/calendarGroups/{_seg(group_id)}", json={"name": name}
        )
        return {"calendar_group": _strip_group(updated)}

    def _delete_calendar_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "calendar_group_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/calendarGroups/{_seg(group_id)}")
        return {"deleted": True, "calendar_group_id": group_id}

    def _list_calendar_group_calendars(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "calendar_group_id")
        graph = self._graph(credentials)
        page = graph.get(
            f"/me/calendarGroups/{_seg(group_id)}/calendars",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "calendars": [_strip_calendar(c) for c in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    # -- Calendar sharing -----------------------------------------------------

    def _list_calendar_permissions(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = _calendar_path(params.get("calendar_id")) + "/calendarPermissions"
        page = graph.get(path)
        return {"permissions": [_strip_permission(p) for p in page.get("value", [])]}

    def _get_calendar_permission(self, params: dict, credentials: dict) -> dict:
        permission_id = _required(params, "permission_id")
        graph = self._graph(credentials)
        perm = graph.get(_permission_path(params.get("calendar_id"), permission_id))
        return {"permission": _strip_permission(perm)}

    def _create_calendar_permission(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "email")
        role = _required(params, "role")
        graph = self._graph(credentials)
        body: dict = {"emailAddress": {"address": email}, "role": role}
        if params.get("name"):
            body["emailAddress"]["name"] = params["name"]
        if "is_inside_organization" in params:
            body["isInsideOrganization"] = bool(params["is_inside_organization"])
        if "is_removable" in params:
            body["isRemovable"] = bool(params["is_removable"])
        path = _calendar_path(params.get("calendar_id")) + "/calendarPermissions"
        created = graph.post(path, json=body)
        return {"permission": _strip_permission(created)}

    def _update_calendar_permission(self, params: dict, credentials: dict) -> dict:
        permission_id = _required(params, "permission_id")
        role = _required(params, "role")
        graph = self._graph(credentials)
        updated = graph.patch(
            _permission_path(params.get("calendar_id"), permission_id),
            json={"role": role},
        )
        return {"permission": _strip_permission(updated)}

    def _delete_calendar_permission(self, params: dict, credentials: dict) -> dict:
        permission_id = _required(params, "permission_id")
        graph = self._graph(credentials)
        graph.delete(_permission_path(params.get("calendar_id"), permission_id))
        return {"deleted": True, "permission_id": permission_id}

    # -- Event attachments ----------------------------------------------------

    ATTACHMENT_SELECT = "id,name,contentType,size,isInline,lastModifiedDateTime"
    MAX_INLINE_ATTACHMENT_BYTES = 3 * 1024 * 1024

    def _list_event_attachments(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        page = graph.get(
            f"/me/events/{_seg(event_id)}/attachments",
            params={"$select": self.ATTACHMENT_SELECT},
        )
        return {
            "attachments": [_strip_attachment(a) for a in page.get("value", [])],
        }

    def _get_event_attachment(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        attachment_id = _required(params, "attachment_id")
        graph = self._graph(credentials)
        att = graph.get(
            f"/me/events/{_seg(event_id)}/attachments/{_seg(attachment_id)}"
        )
        return {"attachment": _strip_attachment(att, full=True)}

    def _add_event_attachment(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        name = _required(params, "name")
        content = _required(params, "content_base64")
        if len(content) * 3 // 4 > self.MAX_INLINE_ATTACHMENT_BYTES:
            raise ExecutionError(BAD_REQUEST, "file attachments are limited to 3 MB")
        body: dict = {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": name,
            "contentBytes": content,
        }
        if params.get("content_type"):
            body["contentType"] = params["content_type"]
        if "is_inline" in params:
            body["isInline"] = bool(params["is_inline"])
        graph = self._graph(credentials)
        created = graph.post(f"/me/events/{_seg(event_id)}/attachments", json=body)
        return {"attachment": _strip_attachment(created)}

    def _delete_event_attachment(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        attachment_id = _required(params, "attachment_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/events/{_seg(event_id)}/attachments/{_seg(attachment_id)}")
        return {"deleted": True, "attachment_id": attachment_id}

    # -- Open extensions ------------------------------------------------------

    def _create_event_extension(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        name = _required(params, "extension_name")
        data = params.get("data") or {}
        if not isinstance(data, dict):
            raise ExecutionError(BAD_REQUEST, "data must be an object")
        body = {
            **_extension_data(data),
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": name,
        }
        graph = self._graph(credentials)
        created = graph.post(f"/me/events/{_seg(event_id)}/extensions", json=body)
        return {"extension": _strip_extension(created)}

    def _get_event_extension(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        name = _required(params, "extension_name")
        graph = self._graph(credentials)
        ext = graph.get(f"/me/events/{_seg(event_id)}/extensions/{_seg(name)}")
        return {"extension": _strip_extension(ext)}

    def _update_event_extension(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        name = _required(params, "extension_name")
        data = params.get("data")
        if not isinstance(data, dict) or not data:
            raise ExecutionError(BAD_REQUEST, "data must be a non-empty object")
        body = {
            **_extension_data(data),
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": name,
        }
        graph = self._graph(credentials)
        updated = graph.patch(
            f"/me/events/{_seg(event_id)}/extensions/{_seg(name)}", json=body
        )
        return {"extension": _strip_extension(updated) if updated else None}

    def _delete_event_extension(self, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        name = _required(params, "extension_name")
        graph = self._graph(credentials)
        graph.delete(f"/me/events/{_seg(event_id)}/extensions/{_seg(name)}")
        return {"deleted": True, "extension_name": name}

    # -- Categories -----------------------------------------------------------

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get("/me/outlook/masterCategories")
        return {"categories": [_strip_category(c) for c in page.get("value", [])]}

    def _get_category(self, params: dict, credentials: dict) -> dict:
        category_id = _required(params, "category_id")
        graph = self._graph(credentials)
        cat = graph.get(f"/me/outlook/masterCategories/{_seg(category_id)}")
        return {"category": _strip_category(cat)}

    def _create_category(self, params: dict, credentials: dict) -> dict:
        display_name = _required(params, "display_name")
        body = {"displayName": display_name}
        if params.get("color"):
            body["color"] = params["color"]
        graph = self._graph(credentials)
        created = graph.post("/me/outlook/masterCategories", json=body)
        return {"category": _strip_category(created)}

    def _update_category(self, params: dict, credentials: dict) -> dict:
        category_id = _required(params, "category_id")
        color = _required(params, "color")
        graph = self._graph(credentials)
        updated = graph.patch(
            f"/me/outlook/masterCategories/{_seg(category_id)}",
            json={"color": color},
        )
        return {"category": _strip_category(updated)}

    def _delete_category(self, params: dict, credentials: dict) -> dict:
        category_id = _required(params, "category_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/outlook/masterCategories/{_seg(category_id)}")
        return {"deleted": True, "category_id": category_id}

    # -- Mailbox settings, time zones, profile --------------------------------

    MAILBOX_SELECT = (
        "timeZone,workingHours,dateFormat,timeFormat,language,"
        "delegateMeetingMessageDeliveryOptions"
    )

    def _get_mailbox_settings(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        settings = graph.get(
            "/me/mailboxSettings", params={"$select": self.MAILBOX_SELECT}
        )
        return {"mailbox_settings": _strip_mailbox_settings(settings)}

    def _update_mailbox_settings(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("time_zone"):
            body["timeZone"] = params["time_zone"]
        if params.get("delegate_meeting_message_delivery"):
            option = params["delegate_meeting_message_delivery"]
            if option not in _DELEGATE_DELIVERY_OPTIONS:
                raise ExecutionError(
                    BAD_REQUEST,
                    "delegate_meeting_message_delivery must be one of: "
                    + ", ".join(_DELEGATE_DELIVERY_OPTIONS),
                )
            body["delegateMeetingMessageDeliveryOptions"] = option
        hours = params.get("working_hours")
        if hours:
            working: dict = {}
            if "days_of_week" in hours:
                working["daysOfWeek"] = list(hours["days_of_week"])
            if "start_time" in hours:
                working["startTime"] = hours["start_time"]
            if "end_time" in hours:
                working["endTime"] = hours["end_time"]
            if "time_zone" in hours:
                working["timeZone"] = {"name": hours["time_zone"]}
            if working:
                body["workingHours"] = working
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        updated = graph.patch("/me/mailboxSettings", json=body)
        return {"mailbox_settings": _strip_mailbox_settings(updated)}

    def _list_time_zones(self, params: dict, credentials: dict) -> dict:
        standard = params.get("standard")
        path = "/me/outlook/supportedTimeZones"
        if standard:
            if standard not in ("Windows", "Iana"):
                raise ExecutionError(
                    BAD_REQUEST, "standard must be one of: Windows, Iana"
                )
            path = (
                "/me/outlook/supportedTimeZones("
                f"TimeZoneStandard=microsoft.graph.timeZoneStandard'{standard}')"
            )
        graph = self._graph(credentials)
        page = graph.get(path)
        return {
            "time_zones": [
                {"alias": tz.get("alias"), "display_name": tz.get("displayName")}
                for tz in page.get("value", [])
            ]
        }

    def _get_me(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        me = graph.get(
            "/me",
            params={
                "$select": "id,displayName,mail,userPrincipalName,preferredLanguage"
            },
        )
        return {
            "user": {
                "id": me.get("id"),
                "display_name": me.get("displayName"),
                "email": me.get("mail") or me.get("userPrincipalName"),
                "user_principal_name": me.get("userPrincipalName"),
                "preferred_language": me.get("preferredLanguage"),
            }
        }

    def _list_supported_languages(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get("/me/outlook/supportedLanguages")
        return {
            "languages": [
                {"locale": lang.get("locale"), "display_name": lang.get("displayName")}
                for lang in page.get("value", [])
            ]
        }

    # -- Shared and delegated calendars ---------------------------------------

    def _list_shared_calendars(self, params: dict, credentials: dict) -> dict:
        base = _user_base(params)
        graph = self._graph(credentials)
        page = graph.get(
            f"{base}/calendars",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "calendars": [_strip_calendar(c) for c in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_shared_calendar(self, params: dict, credentials: dict) -> dict:
        base = _user_base(params)
        graph = self._graph(credentials)
        cal = graph.get(_owner_calendar_path(base, params.get("calendar_id")))
        return {"calendar": _strip_calendar(cal, full=True)}

    def _list_shared_events(self, params: dict, credentials: dict) -> dict:
        return self._list_owner_events(_user_base(params), params, credentials)

    def _shared_calendar_view(self, params: dict, credentials: dict) -> dict:
        return self._owner_calendar_view(_user_base(params), params, credentials)

    def _get_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._get_owner_event(_user_base(params), params, credentials)

    def _delta_shared_events(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials, timezone=params.get("timezone"))
        delta_link = params.get("delta_link")
        if delta_link:
            path = _graph_link(delta_link, "/users/[^/]+/calendarview/delta")
        else:
            path = f"{_user_base(params)}/calendarView/delta?" + _window_query(params)
        items, next_delta = graph.delta(path)
        return {
            "events": [_strip_event(e) for e in items],
            "next_delta_link": next_delta,
        }

    def _create_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._create_owner_event(_user_base(params), params, credentials)

    def _update_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._update_owner_event(_user_base(params), params, credentials)

    def _delete_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._delete_owner_event(_user_base(params), params, credentials)

    def _respond_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._respond_owner_event(_user_base(params), params, credentials)

    def _cancel_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._cancel_owner_event(_user_base(params), params, credentials)

    def _forward_shared_event(self, params: dict, credentials: dict) -> dict:
        return self._forward_owner_event(_user_base(params), params, credentials)

    # -- Microsoft 365 group calendars ----------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get(
            "/me/memberOf/microsoft.graph.group",
            params={
                "$select": "id,displayName,mail,description,groupTypes",
                "$top": str(_clamp(params.get("top", 100), 1, 999)),
                "$count": "true",
            },
            headers={"ConsistencyLevel": "eventual"},
        )
        return {
            "groups": [
                {
                    "id": g.get("id"),
                    "display_name": g.get("displayName"),
                    "mail": g.get("mail"),
                    "description": g.get("description"),
                }
                for g in page.get("value", [])
                if "Unified" in (g.get("groupTypes") or [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_group_calendar(self, params: dict, credentials: dict) -> dict:
        base = _group_base(params)
        graph = self._graph(credentials)
        cal = graph.get(f"{base}/calendar")
        return {"calendar": _strip_calendar(cal, full=True)}

    def _list_group_events(self, params: dict, credentials: dict) -> dict:
        return self._list_owner_events(
            _group_base(params), params, credentials, by_calendar=False
        )

    def _group_calendar_view(self, params: dict, credentials: dict) -> dict:
        return self._owner_calendar_view(
            _group_base(params), params, credentials, by_calendar=False
        )

    def _get_group_event(self, params: dict, credentials: dict) -> dict:
        return self._get_owner_event(_group_base(params), params, credentials)

    def _create_group_event(self, params: dict, credentials: dict) -> dict:
        return self._create_owner_event(
            _group_base(params), params, credentials, by_calendar=False
        )

    def _update_group_event(self, params: dict, credentials: dict) -> dict:
        return self._update_owner_event(_group_base(params), params, credentials)

    def _delete_group_event(self, params: dict, credentials: dict) -> dict:
        return self._delete_owner_event(_group_base(params), params, credentials)

    # -- Owner-scoped event helpers (shared users and groups) -----------------

    def _events_root(self, base: str, params: dict, by_calendar: bool) -> str:
        if by_calendar:
            return _owner_calendar_path(base, params.get("calendar_id"))
        return base

    def _list_owner_events(
        self, base: str, params: dict, credentials: dict, by_calendar: bool = True
    ) -> dict:
        graph = self._graph(credentials, timezone=params.get("timezone"))
        query: dict[str, str] = {
            "$select": self.EVENT_SELECT,
            "$top": str(_clamp(params.get("top", 50), 1, 200)),
            "$orderby": "start/dateTime ASC",
        }
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("skip"):
            query["$skip"] = str(int(params["skip"]))
        page = graph.get(
            f"{self._events_root(base, params, by_calendar)}/events", params=query
        )
        return {
            "events": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _owner_calendar_view(
        self, base: str, params: dict, credentials: dict, by_calendar: bool = True
    ) -> dict:
        start = _required(params, "start_datetime")
        end = _required(params, "end_datetime")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        query: dict[str, str] = {
            "startDateTime": start,
            "endDateTime": end,
            "$select": self.EVENT_SELECT,
            "$top": str(_clamp(params.get("top", 100), 1, 500)),
            "$orderby": "start/dateTime ASC",
        }
        page = graph.get(
            f"{self._events_root(base, params, by_calendar)}/calendarView",
            params=query,
        )
        return {
            "events": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        ev = graph.get(f"{base}/events/{_seg(event_id)}")
        return {"event": _strip_event(ev, full=True)}

    def _create_owner_event(
        self, base: str, params: dict, credentials: dict, by_calendar: bool = True
    ) -> dict:
        body = _build_event_payload(params, require_full=True)
        graph = self._graph(credentials, timezone=params.get("timezone"))
        created = graph.post(
            f"{self._events_root(base, params, by_calendar)}/events", json=body
        )
        return {"event": _strip_event(created, full=True)}

    def _update_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        body = _build_event_payload(params, require_full=False)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials, timezone=params.get("timezone"))
        updated = graph.patch(f"{base}/events/{_seg(event_id)}", json=body)
        return {"event": _strip_event(updated, full=True)}

    def _delete_owner_event(self, base: str, params: dict, credentials: dict) -> dict:
        event_id = _required(params, "event_id")
        graph = self._graph(credentials)
        graph.delete(f"{base}/events/{_seg(event_id)}")
        return {"deleted": True, "event_id": event_id}

    # -- Places (rooms and workspaces) ----------------------------------------

    def _list_places(self, params: dict, credentials: dict) -> dict:
        place_type = params.get("place_type", "room")
        if place_type not in _PLACE_TYPES:
            raise ExecutionError(
                BAD_REQUEST, "place_type must be one of: " + ", ".join(_PLACE_TYPES)
            )
        graph = self._graph(credentials)
        page = graph.get(
            f"/places/microsoft.graph.{_PLACE_TYPES[place_type]}",
            params=_places_query(params),
        )
        return {
            "places": [_strip_place(p) for p in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_room_list_places(self, params: dict, credentials: dict) -> dict:
        room_list = _required(params, "room_list_email")
        kind = params.get("kind", "rooms")
        if kind not in ("rooms", "workspaces"):
            raise ExecutionError(BAD_REQUEST, "kind must be one of: rooms, workspaces")
        graph = self._graph(credentials)
        page = graph.get(
            f"/places/{_seg(room_list)}/microsoft.graph.roomlist/{kind}",
            params=_places_query(params),
        )
        return {
            "places": [_strip_place(p) for p in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_place(self, params: dict, credentials: dict) -> dict:
        place_id = _required(params, "place_id")
        graph = self._graph(credentials)
        place = graph.get(f"/places/{_seg(place_id)}")
        return {"place": _strip_place(place)}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value: int | None, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


_ODATA_DATETIME = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9:.]+)?(Z|[+-][0-9:]+)?$"
)


def _seg(value: Any) -> str:
    """Escape a param for use as one URL path segment."""
    text = str(value)
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, "invalid identifier")
    return quote(text, safe="=")


_GRAPH_ORIGIN = urlsplit(GRAPH_BASE)
_DELTA_QUERY_KEYS = {"$deltatoken", "$skiptoken", "startDateTime", "endDateTime"}


def _graph_link(link: str, path_pattern: str) -> str:
    """Accept only a Graph delta link for the endpoint this capability syncs."""
    parts = urlsplit(link) if isinstance(link, str) else None
    if (
        parts is None
        or parts.scheme != _GRAPH_ORIGIN.scheme
        or parts.netloc != _GRAPH_ORIGIN.netloc
        or parts.fragment
        or not re.fullmatch(
            re.escape(_GRAPH_ORIGIN.path) + path_pattern, parts.path, re.IGNORECASE
        )
        or any(
            unquote(seg) in (".", "..") or "/" in unquote(seg)
            for seg in parts.path.split("/")
        )
        or any(
            key not in _DELTA_QUERY_KEYS
            for key, _ in parse_qsl(parts.query, keep_blank_values=True)
        )
    ):
        raise ExecutionError(
            BAD_REQUEST, "delta_link must be a next_delta_link from this capability"
        )
    return link


def _window_query(params: dict) -> str:
    start = _odata_datetime(_required(params, "start_datetime"), "start_datetime")
    end = _odata_datetime(_required(params, "end_datetime"), "end_datetime")
    return urlencode({"startDateTime": start, "endDateTime": end})


def _odata_datetime(value: str, name: str) -> str:
    if not isinstance(value, str) or not _ODATA_DATETIME.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an ISO 8601 datetime")
    return value


_DELEGATE_DELIVERY_OPTIONS = (
    "sendToDelegateAndInformationToPrincipal",
    "sendToDelegateAndPrincipal",
    "sendToDelegateOnly",
)

_PLACE_TYPES = {
    "room": "room",
    "room_list": "roomlist",
    "workspace": "workspace",
    "building": "building",
    "floor": "floor",
    "section": "section",
    "desk": "desk",
}


def _user_base(params: dict) -> str:
    return f"/users/{_seg(_required(params, 'user_id'))}"


def _group_base(params: dict) -> str:
    return f"/groups/{_seg(_required(params, 'group_id'))}"


def _owner_calendar_path(base: str, calendar_id: Optional[str]) -> str:
    if calendar_id:
        return f"{base}/calendars/{_seg(calendar_id)}"
    return f"{base}/calendar"


def _places_query(params: dict) -> dict:
    query = {"$top": str(_clamp(params.get("top", 100), 1, 500))}
    if params.get("skip"):
        query["$skip"] = str(int(params["skip"]))
    return query


def _strip_place(place: dict) -> dict:
    odata_type = place.get("@odata.type") or ""
    address = place.get("address") or {}
    return {
        "id": place.get("id"),
        "kind": odata_type.rsplit(".", 1)[-1] or None,
        "display_name": place.get("displayName"),
        "email": place.get("emailAddress"),
        "capacity": place.get("capacity"),
        "building": place.get("building"),
        "floor_number": place.get("floorNumber"),
        "floor_label": place.get("floorLabel"),
        "booking_type": place.get("bookingType"),
        "is_wheelchair_accessible": place.get("isWheelChairAccessible"),
        "audio_device": place.get("audioDeviceName"),
        "video_device": place.get("videoDeviceName"),
        "display_device": place.get("displayDeviceName"),
        "phone": place.get("phone"),
        "tags": place.get("tags", []),
        "parent_id": place.get("parentId"),
        "city": address.get("city"),
        "country": address.get("countryOrRegion"),
    }


def _calendar_path(calendar_id: Optional[str]) -> str:
    if calendar_id:
        return f"/me/calendars/{_seg(calendar_id)}"
    return "/me/calendar"


def _permission_path(calendar_id: Optional[str], permission_id: str) -> str:
    return f"{_calendar_path(calendar_id)}/calendarPermissions/{_seg(permission_id)}"


def _strip_calendar(cal: dict, full: bool = False) -> dict:
    out = {
        "id": cal.get("id"),
        "name": cal.get("name"),
        "color": cal.get("color"),
        "is_default": cal.get("isDefaultCalendar"),
        "can_edit": cal.get("canEdit"),
        "owner": (cal.get("owner") or {}).get("address"),
    }
    if full:
        out.update(
            {
                "hex_color": cal.get("hexColor"),
                "can_share": cal.get("canShare"),
                "can_view_private_items": cal.get("canViewPrivateItems"),
                "is_removable": cal.get("isRemovable"),
                "is_tallying_responses": cal.get("isTallyingResponses"),
                "allowed_online_meeting_providers": cal.get(
                    "allowedOnlineMeetingProviders", []
                ),
                "default_online_meeting_provider": cal.get(
                    "defaultOnlineMeetingProvider"
                ),
            }
        )
    return out


def _strip_delta_calendar(cal: dict) -> dict:
    if "@removed" in cal:
        return {"id": cal.get("id"), "removed": True}
    return _strip_calendar(cal)


def _strip_group(group: dict) -> dict:
    return {
        "id": group.get("id"),
        "name": group.get("name"),
        "class_id": group.get("classId"),
    }


def _strip_permission(perm: dict) -> dict:
    return {
        "id": perm.get("id"),
        "email": _email(perm.get("emailAddress")),
        "role": perm.get("role"),
        "allowed_roles": perm.get("allowedRoles", []),
        "is_inside_organization": perm.get("isInsideOrganization"),
        "is_removable": perm.get("isRemovable"),
    }


def _strip_attachment(att: dict, full: bool = False) -> dict:
    odata_type = att.get("@odata.type") or ""
    out = {
        "id": att.get("id"),
        "name": att.get("name"),
        "kind": odata_type.rsplit(".", 1)[-1] or None,
        "content_type": att.get("contentType"),
        "size": att.get("size"),
        "is_inline": att.get("isInline"),
        "last_modified": att.get("lastModifiedDateTime"),
    }
    if full:
        out["content_base64"] = att.get("contentBytes")
    return out


_EXTENSION_RESERVED = {"@odata.type", "@odata.context", "id", "extensionName"}


def _extension_data(data: dict) -> dict:
    return {k: v for k, v in data.items() if k not in _EXTENSION_RESERVED}


def _strip_extension(ext: dict) -> dict:
    return {
        "id": ext.get("id"),
        "extension_name": ext.get("extensionName"),
        "data": {
            k: v
            for k, v in ext.items()
            if k not in _EXTENSION_RESERVED and not k.startswith("@odata")
        },
    }


def _strip_category(cat: dict) -> dict:
    return {
        "id": cat.get("id"),
        "display_name": cat.get("displayName"),
        "color": cat.get("color"),
    }


def _strip_mailbox_settings(settings: dict) -> dict:
    hours = settings.get("workingHours") or {}
    return {
        "time_zone": settings.get("timeZone"),
        "date_format": settings.get("dateFormat"),
        "time_format": settings.get("timeFormat"),
        "language": (settings.get("language") or {}).get("locale"),
        "delegate_meeting_message_delivery": settings.get(
            "delegateMeetingMessageDeliveryOptions"
        ),
        "working_hours": {
            "days_of_week": hours.get("daysOfWeek", []),
            "start_time": hours.get("startTime"),
            "end_time": hours.get("endTime"),
            "time_zone": (hours.get("timeZone") or {}).get("name"),
        },
    }


def _datetime_field(value: str, timezone: Optional[str]) -> dict:
    """Build a Graph dateTimeTimeZone object."""
    return {"dateTime": value, "timeZone": timezone or "UTC"}


def _build_event_payload(params: dict, *, require_full: bool) -> dict:
    """Build the Graph event payload for create/update.

    On create, subject/start/end are required. On update, only the supplied
    fields are sent (PATCH semantics).
    """
    body: dict = {}
    timezone = params.get("timezone")

    if "subject" in params:
        body["subject"] = params["subject"]
    if "body" in params:
        body["body"] = {
            "contentType": params.get("body_type", "Text"),
            "content": params["body"],
        }
    if "start_datetime" in params:
        body["start"] = _datetime_field(params["start_datetime"], timezone)
    if "end_datetime" in params:
        body["end"] = _datetime_field(params["end_datetime"], timezone)
    if "is_all_day" in params:
        body["isAllDay"] = bool(params["is_all_day"])
    if "location" in params:
        body["location"] = {"displayName": params["location"]}
    if "attendees" in params:
        body["attendees"] = [
            {
                "emailAddress": {
                    "address": a if isinstance(a, str) else a.get("email")
                },
                "type": (
                    "required"
                    if isinstance(a, str) or a.get("type", "required") == "required"
                    else a.get("type")
                ),
            }
            for a in params["attendees"]
        ]
    if "categories" in params:
        body["categories"] = list(params["categories"])
    if "show_as" in params:
        body["showAs"] = params["show_as"]
    if "sensitivity" in params:
        body["sensitivity"] = params["sensitivity"]
    if "online_meeting" in params:
        body["isOnlineMeeting"] = bool(params["online_meeting"])
        if params["online_meeting"]:
            body.setdefault("onlineMeetingProvider", "teamsForBusiness")

    if "recurrence" in params:
        body["recurrence"] = params["recurrence"]
    if "importance" in params:
        body["importance"] = params["importance"]
    if "is_reminder_on" in params:
        body["isReminderOn"] = bool(params["is_reminder_on"])
    if "reminder_minutes_before_start" in params:
        body["reminderMinutesBeforeStart"] = int(
            params["reminder_minutes_before_start"]
        )
    if "allow_new_time_proposals" in params:
        body["allowNewTimeProposals"] = bool(params["allow_new_time_proposals"])
    if "response_requested" in params:
        body["responseRequested"] = bool(params["response_requested"])
    if "hide_attendees" in params:
        body["hideAttendees"] = bool(params["hide_attendees"])
    if require_full and params.get("transaction_id"):
        body["transactionId"] = params["transaction_id"]

    if require_full:
        for required in ("subject", "start", "end"):
            if required not in body:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"missing required field for create_event: {required}",
                )
    return body


def _strip_event(event: dict, full: bool = False) -> dict:
    out = {
        "id": event.get("id"),
        "subject": event.get("subject"),
        "preview": event.get("bodyPreview"),
        "organizer": _email((event.get("organizer") or {}).get("emailAddress")),
        "start": event.get("start"),
        "end": event.get("end"),
        "is_all_day": event.get("isAllDay"),
        "is_cancelled": event.get("isCancelled"),
        "is_organizer": event.get("isOrganizer"),
        "type": event.get("type"),
        "show_as": event.get("showAs"),
        "sensitivity": event.get("sensitivity"),
        "online_meeting_url": event.get("onlineMeetingUrl"),
        "web_link": event.get("webLink"),
        "categories": event.get("categories", []),
        "series_master_id": event.get("seriesMasterId"),
        "location": (event.get("location") or {}).get("displayName"),
        "attendees": [
            {
                "email": _email(a.get("emailAddress")) or {"email": None, "name": None},
                "type": a.get("type"),
                "status": (a.get("status") or {}).get("response"),
            }
            for a in event.get("attendees", [])
        ],
    }
    if full:
        body = event.get("body") or {}
        out["body"] = {
            "content_type": body.get("contentType"),
            "content": body.get("content"),
        }
        out["recurrence"] = event.get("recurrence")
    return out


def _email(addr: Optional[dict]) -> Optional[dict]:
    if not addr:
        return None
    return {"name": addr.get("name"), "email": addr.get("address")}
