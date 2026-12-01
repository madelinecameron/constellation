"""Apple Calendar (iCloud CalDAV) provider adapter — pure business logic.

Capability map:
    apple_calendar.list_calendars          -> PROPFIND on calendar-home-set
    apple_calendar.get_calendar            -> PROPFIND on a collection (Depth 0)
    apple_calendar.create_calendar         -> MKCALENDAR
    apple_calendar.update_calendar         -> PROPPATCH
    apple_calendar.delete_calendar         -> DELETE collection
    apple_calendar.get_principal           -> PROPFIND on current-user-principal
    apple_calendar.list_events             -> REPORT calendar-query (time-range filter)
    apple_calendar.search_events           -> REPORT calendar-query (text-match)
    apple_calendar.get_event               -> GET on event URL
    apple_calendar.create_event            -> PUT iCalendar body
    apple_calendar.import_event_ics        -> PUT caller iCalendar body
    apple_calendar.update_event            -> GET -> mutate -> PUT (If-Match: <etag>)
    apple_calendar.move_event              -> MOVE with Destination
    apple_calendar.delete_event            -> DELETE (optional If-Match)
    apple_calendar.sync_events             -> REPORT sync-collection (sync-token delta)
    apple_calendar.multiget_events         -> REPORT calendar-multiget
    apple_calendar.freebusy_query          -> REPORT free-busy-query
    apple_calendar.query_attendee_freebusy -> POST VFREEBUSY to schedule outbox
    apple_calendar.list_todos / create_todo / update_todo / delete_todo -> VTODO
    apple_calendar.list_inbox / delete_inbox_item -> schedule inbox (RFC 6638)
    apple_calendar.respond_to_invitation   -> PUT own ATTENDEE PARTSTAT
    apple_calendar.list_calendar_shares    -> PROPFIND cs:invite
    apple_calendar.share_calendar / unshare_calendar -> POST cs:share
    apple_calendar.publish_calendar / unpublish_calendar -> POST cs:(un)publish-calendar
    apple_calendar.list_notifications      -> PROPFIND + GET notification collection
    apple_calendar.reply_share_invite      -> POST cs:invite-reply to home set
    apple_calendar.delete_notification     -> DELETE notification item

Notes:
    - Transport: HTTP/1.1 + WebDAV extension verbs. Bodies are XML; resource
      bodies are iCalendar (RFC 5545).
    - Auth: HTTP Basic with Apple ID + app-specific password. iCloud accounts
      with two-factor auth require an app-specific password generated at
      https://account.apple.com/. Regular Apple ID passwords are rejected.
    - Discovery: PROPFIND /.well-known/caldav -> current-user-principal ->
      calendar-home-set -> PROPFIND on home-set lists the collections.
      The adapter accepts either a pre-resolved ``calendar_url`` (preferred
      for permissioning) or runs discovery on demand.
    - ETags: every REPORT/GET response carries a ``getetag``. ``update_event``
      and ``delete_event`` send it as ``If-Match`` for optimistic concurrency.
    - Sync token semantics: the server returns a ``sync-token`` from
      sync-collection. Pass it back on the next call to receive only changes.
      Servers may return ``507 Insufficient Storage`` or invalidate tokens;
      callers must fall back to a full list_events in that case.
"""

import os
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Iterable, Optional
from urllib.parse import quote, unquote, urljoin, urlparse
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape as _xml_escape

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
)

ICLOUD_CALDAV_HOST = "https://caldav.icloud.com"

# XML namespaces used by CalDAV / WebDAV.
NS_DAV = "DAV:"
NS_CALDAV = "urn:ietf:params:xml:ns:caldav"
NS_CS = "http://calendarserver.org/ns/"
NS_ICAL = "http://apple.com/ns/ical/"

ET.register_namespace("", NS_DAV)
ET.register_namespace("c", NS_CALDAV)
ET.register_namespace("cs", NS_CS)

_NS = {"d": NS_DAV, "c": NS_CALDAV, "cs": NS_CS, "ical": NS_ICAL}


class WebDAVClient:
    """Thin wrapper around HTTPClient that speaks WebDAV verbs.

    Shared between the Apple Calendar (CalDAV) and Apple Contacts (CardDAV)
    connectors — same authentication, same discovery shape, same XML parsing.
    """

    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        session=None,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.http = HTTPClient(base_url="", session=session)

    def _auth(self, extra: Optional[dict] = None) -> dict:
        import base64

        token = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        headers = {"Authorization": f"Basic {token}"}
        if extra:
            headers.update(extra)
        return headers

    def _absolute(self, path_or_url: str) -> str:
        _reject_dot_segments(path_or_url)
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            self._check_host(path_or_url)
            return path_or_url
        if path_or_url.startswith("/"):
            return f"{self.base_url}{path_or_url}"
        return f"{self.base_url}/{path_or_url}"

    def _check_host(self, url: str) -> None:
        """Refuse absolute URLs outside the CalDAV service so credentials stay put."""
        base = urlparse(self.base_url)
        target = urlparse(url)
        base_host = (base.hostname or "").lower()
        host = (target.hostname or "").lower()
        same_service = host == base_host or (
            base_host.endswith(".icloud.com") and host.endswith(".icloud.com")
        )
        if not same_service or target.scheme != base.scheme:
            raise ExecutionError(BAD_REQUEST, f"URL is outside the CalDAV host: {url}")

    def propfind(
        self,
        url: str,
        body: str,
        depth: str = "0",
    ):
        headers = self._auth(
            {"Depth": depth, "Content-Type": "application/xml; charset=utf-8"}
        )
        return self.http.request(
            "PROPFIND", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    def report(
        self,
        url: str,
        body: str,
        depth: str = "1",
    ):
        headers = self._auth(
            {"Depth": depth, "Content-Type": "application/xml; charset=utf-8"}
        )
        return self.http.request(
            "REPORT", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    def put_resource(
        self,
        url: str,
        body: str,
        content_type: str,
        if_match: Optional[str] = None,
        if_none_match: Optional[str] = None,
    ):
        extra = {"Content-Type": content_type}
        if if_match:
            extra["If-Match"] = if_match
        if if_none_match:
            extra["If-None-Match"] = if_none_match
        headers = self._auth(extra)
        return self.http.request(
            "PUT",
            self._absolute(url),
            data=body.encode("utf-8") if isinstance(body, str) else body,
            headers=headers,
            extra_ok_statuses=(201, 204),
        )

    def delete(self, url: str, if_match: Optional[str] = None):
        extra = {"If-Match": if_match} if if_match else None
        headers = self._auth(extra)
        return self.http.request(
            "DELETE",
            self._absolute(url),
            headers=headers,
            extra_ok_statuses=(204,),
        )

    def get(self, url: str):
        return self.http.request("GET", self._absolute(url), headers=self._auth())

    def mkcalendar(self, url: str, body: str):
        headers = self._auth({"Content-Type": "application/xml; charset=utf-8"})
        return self.http.request(
            "MKCALENDAR",
            self._absolute(url),
            data=body.encode("utf-8"),
            headers=headers,
            extra_ok_statuses=(201,),
        )

    def proppatch(self, url: str, body: str):
        headers = self._auth({"Content-Type": "application/xml; charset=utf-8"})
        return self.http.request(
            "PROPPATCH", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    def move(self, url: str, destination: str, if_match: Optional[str] = None):
        extra = {"Destination": self._absolute(destination), "Overwrite": "F"}
        if if_match:
            extra["If-Match"] = if_match
        return self.http.request(
            "MOVE",
            self._absolute(url),
            headers=self._auth(extra),
            extra_ok_statuses=(201, 204),
        )

    def post(self, url: str, body: str, content_type: str):
        """POST without retries: iCloud acts on share and scheduling POSTs even
        when it answers 5xx, so a retry could send invitations twice."""
        headers = self._auth({"Content-Type": content_type})
        once = HTTPClient(
            base_url="",
            session=self.http.session,
            timeout=self.http.timeout,
            max_retries=0,
        )
        return once.request(
            "POST", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    @staticmethod
    def parse_response(text: str) -> ET.Element:
        """Parse a WebDAV XML response into an ElementTree root."""
        if not text:
            raise ExecutionError(BAD_REQUEST, "empty WebDAV response")
        return ET.fromstring(text)


class AppleCalendarAdapter:
    def __init__(self, session=None):
        self._session = session
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "apple_calendar.get_principal", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "apple_calendar.list_calendars": self._list_calendars,
            "apple_calendar.list_events": self._list_events,
            "apple_calendar.get_event": self._get_event,
            "apple_calendar.create_event": self._create_event,
            "apple_calendar.update_event": self._update_event,
            "apple_calendar.delete_event": self._delete_event,
            "apple_calendar.sync_events": self._sync_events,
            "apple_calendar.multiget_events": self._multiget_events,
            "apple_calendar.freebusy_query": self._freebusy_query,
            "apple_calendar.get_principal": self._get_principal,
            "apple_calendar.get_calendar": self._get_calendar,
            "apple_calendar.create_calendar": self._create_calendar,
            "apple_calendar.update_calendar": self._update_calendar,
            "apple_calendar.delete_calendar": self._delete_calendar,
            "apple_calendar.search_events": self._search_events,
            "apple_calendar.import_event_ics": self._import_event_ics,
            "apple_calendar.move_event": self._move_event,
            "apple_calendar.list_todos": self._list_todos,
            "apple_calendar.create_todo": self._create_todo,
            "apple_calendar.update_todo": self._update_todo,
            "apple_calendar.delete_todo": self._delete_todo,
            "apple_calendar.list_inbox": self._list_inbox,
            "apple_calendar.delete_inbox_item": self._delete_inbox_item,
            "apple_calendar.respond_to_invitation": self._respond_to_invitation,
            "apple_calendar.query_attendee_freebusy": self._query_attendee_freebusy,
            "apple_calendar.list_calendar_shares": self._list_calendar_shares,
            "apple_calendar.share_calendar": self._share_calendar,
            "apple_calendar.unshare_calendar": self._unshare_calendar,
            "apple_calendar.publish_calendar": self._publish_calendar,
            "apple_calendar.unpublish_calendar": self._unpublish_calendar,
            "apple_calendar.list_notifications": self._list_notifications,
            "apple_calendar.reply_share_invite": self._reply_share_invite,
            "apple_calendar.delete_notification": self._delete_notification,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- WebDAV client setup --------------------------------------------------

    def _client(
        self, credentials: dict, base_url: Optional[str] = None
    ) -> WebDAVClient:
        username = credentials.get("username") or credentials.get("apple_id")
        password = credentials.get("password") or credentials.get(
            "app_specific_password"
        )
        if not username or not password:
            raise ExecutionError(
                INVALID_TOKEN,
                "missing credentials: need username + app-specific password",
            )
        host = base_url or os.environ.get("APPLE_CALDAV_HOST") or ICLOUD_CALDAV_HOST
        return WebDAVClient(host, username, password, session=self._session)

    # -- Discovery ------------------------------------------------------------

    def _list_calendars(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        home_set = params.get("calendar_home_set") or _discover_calendar_home_set(
            client
        )
        resp = client.propfind(home_set, _PROPFIND_CALENDARS_BODY, depth="1")
        root = client.parse_response(resp.text)
        calendars = []
        for response in root.findall("d:response", _NS):
            href_el = response.find("d:href", _NS)
            if href_el is None or not href_el.text:
                continue
            href = href_el.text.strip()
            if href.rstrip("/") == home_set.rstrip("/"):
                continue  # the collection itself
            props = _propstat_props(response)
            resourcetype = props.find("d:resourcetype", _NS)
            if resourcetype is None or resourcetype.find("c:calendar", _NS) is None:
                continue
            calendars.append(
                {
                    "url": _absolute_href(client.base_url, href),
                    "display_name": _text(props.find("d:displayname", _NS)),
                    "description": _text(props.find("c:calendar-description", _NS)),
                    "color": _text(
                        props.find("{http://apple.com/ns/ical/}calendar-color")
                    ),
                    "timezone": _text(props.find("c:calendar-timezone", _NS)),
                    "ctag": _text(props.find("cs:getctag", _NS)),
                    "supported_components": _supported_components(props),
                    "sharing": _sharing_role(resourcetype),
                }
            )
        return {"calendars": calendars, "calendar_home_set": home_set}

    def _get_principal(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        return _fetch_principal(client)

    def _get_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        resp = client.propfind(calendar_url, _PROPFIND_CALENDAR_DETAIL_BODY, depth="0")
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        if response is None:
            raise ExecutionError(BAD_REQUEST, "empty PROPFIND response for calendar")
        props = _propstat_props(response)
        privileges = props.find("d:current-user-privilege-set", _NS)
        return {
            "calendar": {
                "url": calendar_url,
                "display_name": _text(props.find("d:displayname", _NS)),
                "description": _text(props.find("c:calendar-description", _NS)),
                "color": _text(props.find("ical:calendar-color", _NS)),
                "order": _int_or_none(_text(props.find("ical:calendar-order", _NS))),
                "timezone": _text(props.find("c:calendar-timezone", _NS)),
                "ctag": _text(props.find("cs:getctag", _NS)),
                "sync_token": _text(props.find("d:sync-token", _NS)),
                "supported_components": _supported_components(props),
                "privileges": [
                    _local_name(child)
                    for priv in (
                        privileges.findall("d:privilege", _NS)
                        if privileges is not None
                        else []
                    )
                    for child in priv
                ],
            }
        }

    def _create_calendar(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        calendar_id = params.get("calendar_id") or str(uuid.uuid4()).upper()
        if not _SLUG_RE.match(calendar_id):
            raise ExecutionError(
                BAD_REQUEST, "calendar_id may only use letters, digits, '.', '_', '-'"
            )
        components = params.get("components") or ["VEVENT"]
        for comp in components:
            if comp not in ("VEVENT", "VTODO"):
                raise ExecutionError(BAD_REQUEST, f"unsupported component: {comp}")
        client = self._client(credentials)
        home_set = params.get("calendar_home_set") or _discover_calendar_home_set(
            client
        )
        url = _child_url(home_set, calendar_id) + "/"
        props = _calendar_prop_xml(params, name=name)
        comp_xml = "".join(f'<c:comp name="{c}"/>' for c in components)
        body = f"""<?xml version="1.0" encoding="utf-8"?>
<c:mkcalendar xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
              xmlns:ical="http://apple.com/ns/ical/">
  <d:set><d:prop>{props}<c:supported-calendar-component-set>{comp_xml}</c:supported-calendar-component-set></d:prop></d:set>
</c:mkcalendar>"""
        client.mkcalendar(url, body)
        return {"url": url, "calendar_id": calendar_id, "components": components}

    def _update_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        props = _calendar_prop_xml(params, name=params.get("name"))
        if not props:
            raise ExecutionError(
                BAD_REQUEST, "provide at least one of name, description, color, order"
            )
        client = self._client(credentials)
        body = f"""<?xml version="1.0" encoding="utf-8"?>
<d:propertyupdate xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
                  xmlns:ical="http://apple.com/ns/ical/">
  <d:set><d:prop>{props}</d:prop></d:set>
</d:propertyupdate>"""
        resp = client.proppatch(calendar_url, body)
        failed = _failed_props(resp.text) if resp.text else []
        if failed:
            raise ExecutionError(
                BAD_REQUEST, f"server rejected properties: {', '.join(failed)}"
            )
        return {"url": calendar_url, "updated": True}

    def _delete_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        client.delete(calendar_url, if_match=params.get("etag"))
        return {"deleted": True, "url": calendar_url}

    # -- Events ---------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        expand = bool(params.get("expand"))
        if expand and not (params.get("time_min") and params.get("time_max")):
            raise ExecutionError(BAD_REQUEST, "expand needs both time_min and time_max")
        body = _build_calendar_query(
            time_min=params.get("time_min"),
            time_max=params.get("time_max"),
            expand=expand,
        )
        resp = client.report(calendar_url, body, depth="1")
        root = client.parse_response(resp.text)
        events = _parse_event_responses(root, client.base_url)
        if expand:
            for event in events:
                event["instances"] = _event_instances(event.get("raw_ics") or "")
        return {"events": events}

    def _search_events(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        query = _required(params, "query")
        field = params.get("field") or "SUMMARY"
        if field not in _SEARCH_FIELDS:
            raise ExecutionError(BAD_REQUEST, f"unsupported search field: {field}")
        client = self._client(credentials)
        body = _build_calendar_query(
            time_min=params.get("time_min"),
            time_max=params.get("time_max"),
            text_match=(field, query),
        )
        resp = client.report(calendar_url, body, depth="1")
        root = client.parse_response(resp.text)
        return {"events": _parse_event_responses(root, client.base_url)}

    def _import_event_ics(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        ics = _required(params, "ics")
        if len(ics) > _MAX_ICS_CHARS:
            raise ExecutionError(BAD_REQUEST, "ics is larger than 256 KiB")
        if not ics.lstrip().upper().startswith("BEGIN:VCALENDAR"):
            raise ExecutionError(BAD_REQUEST, "ics must be a VCALENDAR object")
        events = _ical_components(ics, "VEVENT")
        if not events:
            raise ExecutionError(BAD_REQUEST, "ics has no VEVENT component")
        uid = _ical_prop(events[0], "UID")
        if not uid:
            raise ExecutionError(BAD_REQUEST, "VEVENT has no UID")
        client = self._client(credentials)
        event_url = _child_url(calendar_url, f"{uid}.ics")
        resp = client.put_resource(
            event_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_none_match="*",
        )
        return {"url": event_url, "uid": uid, "etag": resp.headers.get("ETag")}

    def _move_event(self, params: dict, credentials: dict) -> dict:
        event_url = _required(params, "event_url")
        destination_calendar_url = _required(params, "destination_calendar_url")
        resource = urlparse(event_url).path.rstrip("/").rsplit("/", 1)[-1]
        if resource in ("", ".", ".."):
            raise ExecutionError(BAD_REQUEST, "event_url has no resource name")
        _reject_dot_segments(destination_calendar_url)
        base = (
            destination_calendar_url
            if destination_calendar_url.endswith("/")
            else destination_calendar_url + "/"
        )
        destination = urljoin(base, resource)
        client = self._client(credentials)
        resp = client.move(event_url, destination, if_match=params.get("etag"))
        return {
            "url": client._absolute(destination),
            "previous_url": event_url,
            "etag": resp.headers.get("ETag"),
        }

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_url = _required(params, "event_url")
        client = self._client(credentials)
        resp = client.get(event_url)
        return {
            "event": _parse_icalendar_event(resp.text),
            "etag": resp.headers.get("ETag"),
            "url": event_url,
            "raw_ics": resp.text,
        }

    def _create_event(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        uid = params.get("uid") or f"{uuid.uuid4()}@constellation"
        ics = build_vevent(
            uid=uid,
            summary=_required(params, "summary"),
            dtstart=_required(params, "dtstart"),
            dtend=_required(params, "dtend"),
            description=params.get("description"),
            location=params.get("location"),
            attendees=params.get("attendees") or [],
            organizer=params.get("organizer"),
            all_day=bool(params.get("all_day")),
        )
        event_url = _child_url(calendar_url, f"{uid}.ics")
        resp = client.put_resource(
            event_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_none_match="*",  # refuse to overwrite an existing UID
        )
        return {
            "url": event_url,
            "uid": uid,
            "etag": resp.headers.get("ETag"),
        }

    def _update_event(self, params: dict, credentials: dict) -> dict:
        event_url = _required(params, "event_url")
        client = self._client(credentials)
        existing = client.get(event_url)
        existing_etag = params.get("etag") or existing.headers.get("ETag")
        current = _parse_icalendar_event(existing.text)
        merged = {
            "uid": current.get("uid")
            or params.get("uid")
            or f"{uuid.uuid4()}@constellation",
            "summary": params.get("summary", current.get("summary")),
            "dtstart": params.get("dtstart", current.get("dtstart")),
            "dtend": params.get("dtend", current.get("dtend")),
            "description": params.get("description", current.get("description")),
            "location": params.get("location", current.get("location")),
            "attendees": params.get("attendees", current.get("attendees") or []),
            "organizer": params.get("organizer", current.get("organizer")),
            "all_day": bool(params.get("all_day", current.get("all_day"))),
        }
        if not merged["summary"] or not merged["dtstart"] or not merged["dtend"]:
            raise ExecutionError(
                BAD_REQUEST, "update_event needs summary, dtstart, dtend after merge"
            )
        ics = build_vevent(**merged)
        resp = client.put_resource(
            event_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_match=existing_etag,
        )
        return {
            "url": event_url,
            "uid": merged["uid"],
            "etag": resp.headers.get("ETag"),
        }

    def _delete_event(self, params: dict, credentials: dict) -> dict:
        event_url = _required(params, "event_url")
        client = self._client(credentials)
        client.delete(event_url, if_match=params.get("etag"))
        return {"deleted": True, "url": event_url}

    # -- Tasks (VTODO) --------------------------------------------------------

    def _list_todos(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        include_completed = bool(params.get("include_completed"))
        client = self._client(credentials)
        resp = client.report(calendar_url, _CALENDAR_QUERY_TODOS, depth="1")
        root = client.parse_response(resp.text)
        todos = []
        for r in root.findall("d:response", _NS):
            href = _text(r.find("d:href", _NS))
            if not href:
                continue
            props = _propstat_props(r)
            raw = _text(props.find("c:calendar-data", _NS)) or ""
            todo = _todo_from_ics(raw)
            if not todo:
                continue
            if not include_completed and todo.get("status") == "COMPLETED":
                continue
            todo.update(
                {
                    "url": _absolute_href(client.base_url, href),
                    "etag": _text(props.find("d:getetag", _NS)),
                    "raw_ics": raw,
                }
            )
            todos.append(todo)
        return {"todos": todos}

    def _create_todo(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        summary = _required(params, "summary")
        uid = params.get("uid") or f"{uuid.uuid4()}@constellation"
        now = _ical_now()
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Constellation//Apple Calendar Connector//EN",
            "BEGIN:VTODO",
            f"UID:{_ical_escape_text(uid)}",
            f"DTSTAMP:{now}",
            f"CREATED:{now}",
            f"SUMMARY:{_ical_escape_text(summary)}",
            "STATUS:NEEDS-ACTION",
        ]
        fields = {k: v for k, v in params.items() if k != "completed"}
        for name, line in _todo_field_lines(fields).items():
            if line:
                lines.append(line)
        lines += ["END:VTODO", "END:VCALENDAR"]
        ics = "\r\n".join(_fold_line(line) for line in lines) + "\r\n"
        client = self._client(credentials)
        todo_url = _child_url(calendar_url, f"{uid}.ics")
        resp = client.put_resource(
            todo_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_none_match="*",
        )
        return {"url": todo_url, "uid": uid, "etag": resp.headers.get("ETag")}

    def _update_todo(self, params: dict, credentials: dict) -> dict:
        todo_url = _required(params, "todo_url")
        updates = _todo_field_lines(params)
        if "summary" in params:
            updates["SUMMARY"] = (
                f"SUMMARY:{_ical_escape_text(_required(params, 'summary'))}"
            )
        if not updates:
            raise ExecutionError(
                BAD_REQUEST,
                "provide at least one of summary, description, due, priority, completed",
            )
        now = _ical_now()
        updates["DTSTAMP"] = f"DTSTAMP:{now}"
        updates["LAST-MODIFIED"] = f"LAST-MODIFIED:{now}"
        client = self._client(credentials)
        existing = client.get(todo_url)
        etag = params.get("etag") or existing.headers.get("ETag")
        ics = _set_component_props(existing.text, "VTODO", updates)
        resp = client.put_resource(
            todo_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_match=etag,
        )
        return {
            "url": todo_url,
            "todo": _todo_from_ics(ics),
            "etag": resp.headers.get("ETag"),
        }

    def _delete_todo(self, params: dict, credentials: dict) -> dict:
        todo_url = _required(params, "todo_url")
        _require_resource_url(todo_url, "todo_url")
        client = self._client(credentials)
        existing = client.get(todo_url)
        if not _ical_components(existing.text or "", "VTODO"):
            raise ExecutionError(BAD_REQUEST, "todo_url is not a task")
        etag = params.get("etag") or existing.headers.get("ETag")
        client.delete(todo_url, if_match=etag)
        return {"deleted": True, "url": todo_url}

    # -- Scheduling (RFC 6638) ------------------------------------------------

    def _list_inbox(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        inbox_url = params.get("schedule_inbox_url") or _principal_field(
            client, "schedule_inbox_url"
        )
        resp = client.report(inbox_url, _CALENDAR_QUERY_ALL, depth="1")
        root = client.parse_response(resp.text)
        items = []
        for r in root.findall("d:response", _NS):
            href = _text(r.find("d:href", _NS))
            if not href or href.rstrip("/") == urlparse(inbox_url).path.rstrip("/"):
                continue
            props = _propstat_props(r)
            raw = _text(props.find("c:calendar-data", _NS)) or ""
            item = {
                "url": _absolute_href(client.base_url, href),
                "etag": _text(props.find("d:getetag", _NS)),
                "raw_ics": raw,
            }
            item.update(_itip_summary(raw))
            items.append(item)
        return {"items": items, "schedule_inbox_url": inbox_url}

    def _delete_inbox_item(self, params: dict, credentials: dict) -> dict:
        item_url = _required(params, "item_url")
        _require_resource_url(item_url, "item_url")
        client = self._client(credentials)
        client._check_host(client._absolute(item_url))
        _require_child_of(
            item_url, _principal_field(client, "schedule_inbox_url"), "item_url"
        )
        client.delete(item_url)
        return {"deleted": True, "url": item_url}

    def _respond_to_invitation(self, params: dict, credentials: dict) -> dict:
        event_url = _required(params, "event_url")
        response = _required(params, "response")
        if response not in _PARTSTATS:
            raise ExecutionError(BAD_REQUEST, f"unsupported response: {response}")
        client = self._client(credentials)
        own = _fetch_principal(client)["calendar_user_addresses"]
        wanted = {_strip_mailto_lower(a) for a in own if a}
        if params.get("attendee_email"):
            chosen = _strip_mailto_lower(params["attendee_email"])
            if chosen not in wanted:
                raise ExecutionError(
                    BAD_REQUEST, "attendee_email is not one of your addresses"
                )
            wanted = {chosen}
        existing = client.get(event_url)
        etag = params.get("etag") or existing.headers.get("ETag")
        ics, matched = _set_attendee_partstat(existing.text, wanted, response)
        if not matched:
            raise ExecutionError(
                BAD_REQUEST, "none of your addresses is an attendee of this event"
            )
        resp = client.put_resource(
            event_url,
            ics,
            content_type="text/calendar; charset=utf-8",
            if_match=etag,
        )
        return {
            "url": event_url,
            "response": response,
            "attendee": matched,
            "etag": resp.headers.get("ETag"),
        }

    def _query_attendee_freebusy(self, params: dict, credentials: dict) -> dict:
        attendees = params.get("attendees") or []
        if not attendees:
            raise ExecutionError(BAD_REQUEST, "attendees must not be empty")
        time_min = _to_icaltime(_required(params, "time_min"))
        time_max = _to_icaltime(_required(params, "time_max"))
        client = self._client(credentials)
        outbox_url = params.get("schedule_outbox_url")
        organizer = params.get("organizer")
        if not outbox_url or not organizer:
            principal = _fetch_principal(client)
            outbox_url = outbox_url or principal["schedule_outbox_url"]
            organizer = organizer or next(
                (
                    a
                    for a in principal["calendar_user_addresses"]
                    if a.lower().startswith("mailto:")
                ),
                None,
            )
        if not outbox_url or not organizer:
            raise ExecutionError(BAD_REQUEST, "could not discover schedule outbox")
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Constellation//Apple Calendar Connector//EN",
            "METHOD:REQUEST",
            "BEGIN:VFREEBUSY",
            f"UID:{uuid.uuid4()}@constellation",
            f"DTSTAMP:{_ical_now()}",
            f"DTSTART:{time_min}",
            f"DTEND:{time_max}",
            f"ORGANIZER:{_mailto_address(organizer)}",
        ]
        lines += [f"ATTENDEE:{_mailto_address(a)}" for a in attendees]
        lines += ["END:VFREEBUSY", "END:VCALENDAR"]
        body = "\r\n".join(lines) + "\r\n"
        resp = client.post(
            outbox_url,
            body,
            content_type="text/calendar; charset=utf-8; method=REQUEST",
        )
        root = client.parse_response(resp.text)
        results = []
        for r in root.findall("c:response", _NS):
            recipient = _text(r.find("c:recipient/d:href", _NS))
            data = _text(r.find("c:calendar-data", _NS)) or ""
            results.append(
                {
                    "attendee": _strip_mailto_lower(recipient) if recipient else None,
                    "request_status": _text(r.find("c:request-status", _NS)),
                    "busy": _parse_freebusy(data),
                }
            )
        return {"attendees": results}

    # -- Sharing (CalendarServer extensions) ----------------------------------

    def _list_calendar_shares(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        resp = client.propfind(calendar_url, _PROPFIND_SHARING_BODY, depth="0")
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        props = (
            _propstat_props(response)
            if response is not None
            else ET.Element("{DAV:}prop")
        )
        invite = props.find("cs:invite", _NS)
        organizer = invite.find("cs:organizer", _NS) if invite is not None else None
        modes = props.find("cs:allowed-sharing-modes", _NS)
        return {
            "url": calendar_url,
            "organizer": _share_person(organizer) if organizer is not None else None,
            "sharees": [
                _sharee(user)
                for user in (
                    invite.findall("cs:user", _NS) if invite is not None else []
                )
            ],
            "allowed_sharing_modes": [_local_name(m) for m in modes]
            if modes is not None
            else [],
            "publish_url": _text(props.find("cs:publish-url/d:href", _NS)),
        }

    def _share_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        sharees = params.get("sharees") or []
        if not sharees:
            raise ExecutionError(BAD_REQUEST, "sharees must not be empty")
        summary = params.get("summary")
        entries = []
        shared = []
        for sharee in sharees:
            if not isinstance(sharee, dict):
                raise ExecutionError(BAD_REQUEST, "each sharee must be an object")
            address = _mailto_address(_required(sharee, "email"))
            access = sharee.get("access") or "read"
            if access not in _SHARE_ACCESS:
                raise ExecutionError(BAD_REQUEST, f"unsupported access: {access}")
            parts = [f"<d:href>{_xml_escape(address)}</d:href>"]
            if sharee.get("name"):
                parts.append(
                    f"<cs:common-name>{_xml_escape(sharee['name'])}</cs:common-name>"
                )
            if summary:
                parts.append(f"<cs:summary>{_xml_escape(summary)}</cs:summary>")
            parts.append(f"<cs:{access}/>")
            entries.append(f"<cs:set>{''.join(parts)}</cs:set>")
            shared.append({"email": address[len("mailto:") :], "access": access})
        client = self._client(credentials)
        resp = client.post(
            calendar_url, _share_body("".join(entries)), _XML_CONTENT_TYPE
        )
        statuses = _share_statuses(resp)
        failed = [
            {"email": s["email"], "status": statuses[s["email"]]}
            for s in shared
            if not _is_2xx(statuses.get(s["email"], 200))
        ]
        _raise_if_all_failed(failed, len(shared), "share")
        bad = {f["email"] for f in failed}
        return {
            "url": calendar_url,
            "shared": [s for s in shared if s["email"] not in bad],
            "failed": failed,
        }

    def _unshare_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        emails = params.get("emails") or []
        if not emails:
            raise ExecutionError(BAD_REQUEST, "emails must not be empty")
        addresses = [_mailto_address(e) for e in emails]
        entries = "".join(
            f"<cs:remove><d:href>{_xml_escape(a)}</d:href></cs:remove>"
            for a in addresses
        )
        client = self._client(credentials)
        resp = client.post(calendar_url, _share_body(entries), _XML_CONTENT_TYPE)
        statuses = _share_statuses(resp)
        emails = [a[len("mailto:") :] for a in addresses]
        failed = [
            {"email": e, "status": statuses[e]}
            for e in emails
            if not _is_2xx(statuses.get(e, 200))
        ]
        _raise_if_all_failed(failed, len(emails), "unshare")
        bad = {f["email"] for f in failed}
        return {
            "url": calendar_url,
            "removed": [e for e in emails if e not in bad],
            "failed": failed,
        }

    def _publish_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        client.post(calendar_url, _PUBLISH_BODY, _XML_CONTENT_TYPE)
        resp = client.propfind(calendar_url, _PROPFIND_PUBLISH_URL_BODY, depth="0")
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        publish_url = (
            _text(_propstat_props(response).find("cs:publish-url/d:href", _NS))
            if response is not None
            else None
        )
        return {"url": calendar_url, "published": True, "publish_url": publish_url}

    def _unpublish_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        client = self._client(credentials)
        client.post(calendar_url, _UNPUBLISH_BODY, _XML_CONTENT_TYPE)
        return {"url": calendar_url, "published": False}

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        limit = params.get("limit") or 25
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not (1 <= limit <= 100)
        ):
            raise ExecutionError(BAD_REQUEST, "limit must be an integer 1-100")
        client = self._client(credentials)
        collection = params.get("notification_url") or _principal_field(
            client, "notification_url"
        )
        resp = client.propfind(collection, _PROPFIND_NOTIFICATIONS_BODY, depth="1")
        root = client.parse_response(resp.text)
        own_path = urlparse(collection).path.rstrip("/")
        entries = []
        for r in root.findall("d:response", _NS):
            href = _text(r.find("d:href", _NS))
            if not href or urlparse(href).path.rstrip("/") == own_path:
                continue
            props = _propstat_props(r)
            kind = props.find("cs:notificationtype", _NS)
            entries.append(
                {
                    "url": _absolute_href(client._absolute(collection), href),
                    "etag": _text(props.find("d:getetag", _NS)),
                    "type": _local_name(kind[0])
                    if kind is not None and len(kind)
                    else None,
                }
            )
        notifications = entries[:limit]
        for item in notifications:
            item.update(_parse_notification(client.get(item["url"]).text))
        return {
            "notifications": notifications,
            "notification_url": collection,
            "truncated": len(entries) > limit,
        }

    def _reply_share_invite(self, params: dict, credentials: dict) -> dict:
        notification_url = _required(params, "notification_item_url")
        response = _required(params, "response")
        if response not in ("accepted", "declined"):
            raise ExecutionError(BAD_REQUEST, f"unsupported response: {response}")
        client = self._client(credentials)
        invite = _parse_notification(client.get(notification_url).text)
        if invite.get("type") != "invite-notification":
            raise ExecutionError(BAD_REQUEST, "notification is not a share invitation")
        if not invite.get("invite_uid") or not invite.get("host_url"):
            raise ExecutionError(BAD_REQUEST, "share invitation is missing uid or host")
        home_set = params.get("calendar_home_set") or _discover_calendar_home_set(
            client
        )
        sharee = invite.get("recipient") or next(
            (
                a
                for a in _fetch_principal(client)["calendar_user_addresses"]
                if a.lower().startswith("mailto:")
            ),
            None,
        )
        parts = []
        if sharee:
            parts.append(f"<d:href>{_xml_escape(sharee)}</d:href>")
        parts.append(f"<cs:invite-{response}/>")
        parts.append(
            f"<cs:hosturl><d:href>{_xml_escape(invite['host_url'])}</d:href></cs:hosturl>"
        )
        parts.append(
            f"<cs:in-reply-to>{_xml_escape(invite['invite_uid'])}</cs:in-reply-to>"
        )
        summary = params.get("summary") or invite.get("summary")
        if summary:
            parts.append(f"<cs:summary>{_xml_escape(summary)}</cs:summary>")
        body = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<cs:invite-reply xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">'
            f"{''.join(parts)}</cs:invite-reply>"
        )
        resp = client.post(home_set, body, _XML_CONTENT_TYPE)
        shared_as = None
        if resp.text and resp.text.lstrip().startswith("<"):
            shared_as_el = client.parse_response(resp.text).find("d:href", _NS)
            if shared_as_el is not None and shared_as_el.text:
                shared_as = _absolute_href(
                    client._absolute(home_set), shared_as_el.text.strip()
                )
        return {
            "notification_item_url": notification_url,
            "response": response,
            "host_url": invite["host_url"],
            "shared_as_url": shared_as,
        }

    def _delete_notification(self, params: dict, credentials: dict) -> dict:
        item_url = _required(params, "notification_item_url")
        _require_resource_url(item_url, "notification_item_url")
        client = self._client(credentials)
        client._check_host(client._absolute(item_url))
        _require_child_of(
            item_url,
            _principal_field(client, "notification_url"),
            "notification_item_url",
        )
        client.delete(item_url, if_match=params.get("etag"))
        return {"deleted": True, "url": item_url}

    def _sync_events(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        sync_token = params.get("sync_token") or ""
        client = self._client(credentials)
        body = _build_sync_collection(sync_token)
        resp = client.report(calendar_url, body, depth="1")
        root = client.parse_response(resp.text)
        new_token_el = root.find("d:sync-token", _NS)
        return {
            "changes": _parse_event_responses(
                root, client.base_url, include_deleted=True
            ),
            "sync_token": _text(new_token_el),
        }

    def _multiget_events(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        event_urls = params.get("event_urls") or []
        if not event_urls:
            raise ExecutionError(BAD_REQUEST, "event_urls must not be empty")
        client = self._client(credentials)
        body = _build_calendar_multiget(event_urls)
        resp = client.report(calendar_url, body, depth="1")
        root = client.parse_response(resp.text)
        return {"events": _parse_event_responses(root, client.base_url)}

    def _freebusy_query(self, params: dict, credentials: dict) -> dict:
        calendar_url = _required(params, "calendar_url")
        time_min = _required(params, "time_min")
        time_max = _required(params, "time_max")
        client = self._client(credentials)
        body = _build_freebusy_query(time_min, time_max)
        resp = client.report(calendar_url, body, depth="1")
        # Free-busy responses are returned as a VFREEBUSY iCalendar body.
        return {"busy": _parse_freebusy(resp.text)}


# ---- Discovery helpers ------------------------------------------------------

_PROPFIND_CURRENT_USER_PRINCIPAL = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:">
  <d:prop><d:current-user-principal/></d:prop>
</d:propfind>"""

_PROPFIND_CALENDAR_HOME_SET = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><c:calendar-home-set/></d:prop>
</d:propfind>"""

_PROPFIND_CALENDARS_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/"
            xmlns:ical="http://apple.com/ns/ical/">
  <d:prop>
    <d:displayname/>
    <d:resourcetype/>
    <c:calendar-description/>
    <c:supported-calendar-component-set/>
    <c:calendar-timezone/>
    <cs:getctag/>
    <ical:calendar-color/>
  </d:prop>
</d:propfind>"""


_PROPFIND_PRINCIPAL_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:displayname/>
    <c:calendar-home-set/>
    <c:calendar-user-address-set/>
    <c:schedule-inbox-URL/>
    <c:schedule-outbox-URL/>
    <cs:notification-URL/>
  </d:prop>
</d:propfind>"""

_PROPFIND_CALENDAR_DETAIL_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
            xmlns:cs="http://calendarserver.org/ns/"
            xmlns:ical="http://apple.com/ns/ical/">
  <d:prop>
    <d:displayname/>
    <d:resourcetype/>
    <d:sync-token/>
    <d:current-user-privilege-set/>
    <c:calendar-description/>
    <c:supported-calendar-component-set/>
    <c:calendar-timezone/>
    <cs:getctag/>
    <ical:calendar-color/>
    <ical:calendar-order/>
  </d:prop>
</d:propfind>"""


def _discover_principal(client: WebDAVClient) -> str:
    resp = client.propfind(
        "/.well-known/caldav", _PROPFIND_CURRENT_USER_PRINCIPAL, depth="0"
    )
    root = client.parse_response(resp.text)
    for r in root.findall("d:response", _NS):
        props = _propstat_props(r)
        href_el = props.find("d:current-user-principal/d:href", _NS)
        if href_el is not None and href_el.text:
            return href_el.text.strip()
    raise ExecutionError(BAD_REQUEST, "could not discover principal URL")


def _fetch_principal(client: WebDAVClient) -> dict:
    principal_href = _discover_principal(client)
    resp = client.propfind(principal_href, _PROPFIND_PRINCIPAL_BODY, depth="0")
    root = client.parse_response(resp.text)
    response = root.find("d:response", _NS)
    props = (
        _propstat_props(response) if response is not None else ET.Element("{DAV:}prop")
    )

    def _href(path: str) -> Optional[str]:
        el = props.find(path, _NS)
        if el is None or not el.text:
            return None
        return _absolute_href(client.base_url, el.text.strip())

    addresses = [
        el.text.strip()
        for el in props.findall("c:calendar-user-address-set/d:href", _NS)
        if el.text
    ]
    return {
        "principal_url": _absolute_href(client.base_url, principal_href),
        "display_name": _text(props.find("d:displayname", _NS)),
        "calendar_home_set": _href("c:calendar-home-set/d:href"),
        "calendar_user_addresses": addresses,
        "schedule_inbox_url": _href("c:schedule-inbox-URL/d:href"),
        "schedule_outbox_url": _href("c:schedule-outbox-URL/d:href"),
        "notification_url": _href("cs:notification-URL/d:href"),
    }


def _discover_calendar_home_set(client: WebDAVClient) -> str:
    """Walk well-known -> principal -> home set."""
    principal_href = _discover_principal(client)
    resp = client.propfind(principal_href, _PROPFIND_CALENDAR_HOME_SET, depth="0")
    root = client.parse_response(resp.text)
    for r in root.findall("d:response", _NS):
        props = _propstat_props(r)
        href_el = props.find("c:calendar-home-set/d:href", _NS)
        if href_el is not None and href_el.text:
            return _absolute_href(client.base_url, href_el.text.strip())
    raise ExecutionError(BAD_REQUEST, "could not discover calendar-home-set")


# ---- REPORT body builders ---------------------------------------------------


def _build_calendar_query(
    time_min: Optional[str],
    time_max: Optional[str],
    expand: bool = False,
    text_match: Optional[tuple[str, str]] = None,
) -> str:
    filter_block = '<c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
    if time_min and time_max:
        filter_block += (
            f'<c:time-range start="{_to_icaltime(time_min)}" '
            f'end="{_to_icaltime(time_max)}"/>'
        )
    elif time_min:
        filter_block += f'<c:time-range start="{_to_icaltime(time_min)}"/>'
    elif time_max:
        filter_block += f'<c:time-range end="{_to_icaltime(time_max)}"/>'
    if text_match:
        field, query = text_match
        filter_block += (
            f'<c:prop-filter name="{field}">'
            '<c:text-match collation="i;ascii-casemap">'
            f"{_xml_escape(query)}</c:text-match></c:prop-filter>"
        )
    filter_block += "</c:comp-filter></c:comp-filter>"
    calendar_data = "<c:calendar-data/>"
    if expand and time_min and time_max:
        calendar_data = (
            "<c:calendar-data>"
            f'<c:expand start="{_to_icaltime(time_min)}" end="{_to_icaltime(time_max)}"/>'
            "</c:calendar-data>"
        )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop>
    <d:getetag/>
    {calendar_data}
  </d:prop>
  <c:filter>{filter_block}</c:filter>
</c:calendar-query>"""


def _build_calendar_multiget(event_urls: Iterable[str]) -> str:
    hrefs = "\n  ".join(f"<d:href>{u}</d:href>" for u in event_urls)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<c:calendar-multiget xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop>
    <d:getetag/>
    <c:calendar-data/>
  </d:prop>
  {hrefs}
</c:calendar-multiget>"""


def _build_sync_collection(sync_token: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<d:sync-collection xmlns:d="DAV:">
  <d:sync-token>{sync_token}</d:sync-token>
  <d:sync-level>1</d:sync-level>
  <d:prop>
    <d:getetag/>
  </d:prop>
</d:sync-collection>"""


def _build_freebusy_query(time_min: str, time_max: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<c:free-busy-query xmlns:c="urn:ietf:params:xml:ns:caldav">
  <c:time-range start="{_to_icaltime(time_min)}" end="{_to_icaltime(time_max)}"/>
</c:free-busy-query>"""


# ---- Response parsing -------------------------------------------------------


def _parse_event_responses(
    root: ET.Element, base_url: str, include_deleted: bool = False
) -> list[dict]:
    results: list[dict] = []
    for r in root.findall("d:response", _NS):
        href_el = r.find("d:href", _NS)
        href = href_el.text.strip() if href_el is not None and href_el.text else None
        if not href:
            continue
        status_el = r.find("d:status", _NS)
        status = status_el.text if status_el is not None and status_el.text else None
        if status and "404" in status and include_deleted:
            results.append(
                {
                    "url": _absolute_href(base_url, href),
                    "deleted": True,
                }
            )
            continue
        props = _propstat_props(r)
        etag = _text(props.find("d:getetag", _NS))
        ical_el = props.find("c:calendar-data", _NS)
        event: dict = {"url": _absolute_href(base_url, href), "etag": etag}
        if ical_el is not None and ical_el.text:
            event["raw_ics"] = ical_el.text
            event.update(_parse_icalendar_event(ical_el.text))
        results.append(event)
    return results


def _propstat_props(response: ET.Element) -> ET.Element:
    """Return the <prop> element from the first 2xx propstat, or an empty <prop>."""
    for ps in response.findall("d:propstat", _NS):
        status = ps.find("d:status", _NS)
        prop = ps.find("d:prop", _NS)
        if prop is None:
            continue
        if status is None or (status.text and " 2" in status.text):
            return prop
    # Fall back to any prop block.
    any_prop = response.find("d:propstat/d:prop", _NS)
    return any_prop if any_prop is not None else ET.Element("{DAV:}prop")


def _supported_components(props: ET.Element) -> list[str]:
    container = props.find("c:supported-calendar-component-set", _NS)
    if container is None:
        return []
    return [
        c.attrib.get("name")
        for c in container.findall("c:comp", _NS)
        if c.attrib.get("name")
    ]


def _text(el: Optional[ET.Element]) -> Optional[str]:
    return el.text.strip() if el is not None and el.text else None


def _absolute_href(base_url: str, href: str) -> str:
    if href.startswith("http://") or href.startswith("https://"):
        return href
    parsed = urlparse(base_url)
    if href.startswith("/"):
        return f"{parsed.scheme}://{parsed.netloc}{href}"
    return f"{base_url.rstrip('/')}/{href}"


# ---- iCalendar (RFC 5545) ---------------------------------------------------


def build_vevent(
    *,
    uid: str,
    summary: str,
    dtstart: str,
    dtend: str,
    description: Optional[str] = None,
    location: Optional[str] = None,
    attendees: Optional[Iterable] = None,
    organizer: Optional[str] = None,
    all_day: bool = False,
) -> str:
    """Hand-rolled VEVENT serializer.

    ``dtstart``/``dtend`` accept either an ISO 8601 string (RFC 3339) or a
    ``YYYY-MM-DD`` date when ``all_day=True``.
    """
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Constellation//Apple Calendar Connector//EN",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{_escape(uid)}",
        f"DTSTAMP:{now}",
        f"SUMMARY:{_escape(summary)}",
    ]
    if all_day:
        lines.append(f"DTSTART;VALUE=DATE:{_to_icaldate(dtstart)}")
        lines.append(f"DTEND;VALUE=DATE:{_to_icaldate(dtend)}")
    else:
        lines.append(f"DTSTART:{_to_icaltime(dtstart)}")
        lines.append(f"DTEND:{_to_icaltime(dtend)}")
    if description:
        lines.append(f"DESCRIPTION:{_escape(description)}")
    if location:
        lines.append(f"LOCATION:{_escape(location)}")
    if organizer:
        lines.append(f"ORGANIZER:mailto:{organizer}")
    for a in attendees or []:
        email = a if isinstance(a, str) else a.get("email")
        if not email:
            continue
        params = ""
        if isinstance(a, dict):
            if a.get("name"):
                params += f";CN={_escape(a['name'])}"
            if a.get("response_status"):
                params += f";PARTSTAT={a['response_status']}"
        lines.append(f"ATTENDEE{params}:mailto:{email}")
    lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _escape(value: str) -> str:
    """iCalendar text escaping (RFC 5545 §3.3.11)."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def _unescape(value: str) -> str:
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            if nxt in ("n", "N"):
                out.append("\n")
            elif nxt in (";", ",", "\\"):
                out.append(nxt)
            else:
                out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _to_icaltime(value: str) -> str:
    """Convert an ISO 8601 / RFC 3339 string into a CalDAV time-range value."""
    s = value.strip()
    if s.endswith("Z") and "T" in s and "-" not in s.split("T", 1)[1] and ":" not in s:
        return s  # already in basic format
    # Parse ISO-like input and re-emit basic form.
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    except ValueError as e:
        raise ExecutionError(BAD_REQUEST, f"invalid datetime: {value}") from e


def _to_icaldate(value: str) -> str:
    s = value.strip()
    return s.replace("-", "")[:8]


def _parse_icalendar_event(text: str) -> dict:
    """Parse a VEVENT from an ICS body. Tolerant of line folding."""
    if not text:
        return {}
    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    # Unfold continuation lines (RFC 5545 §3.1).
    unfolded: list[str] = []
    for line in raw.split("\n"):
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        else:
            unfolded.append(line)

    in_event = False
    out: dict = {"attendees": []}
    for line in unfolded:
        if line == "BEGIN:VEVENT":
            in_event = True
            continue
        if line == "END:VEVENT":
            break
        if not in_event or ":" not in line:
            continue
        key_part, _, value = line.partition(":")
        name = key_part.split(";", 1)[0].upper()
        if name == "UID":
            out["uid"] = value
        elif name == "SUMMARY":
            out["summary"] = _unescape(value)
        elif name == "DESCRIPTION":
            out["description"] = _unescape(value)
        elif name == "LOCATION":
            out["location"] = _unescape(value)
        elif name == "DTSTART":
            out["dtstart"] = value
            out["all_day"] = "VALUE=DATE" in key_part.upper()
        elif name == "DTEND":
            out["dtend"] = value
        elif name == "ORGANIZER":
            out["organizer"] = value.replace("mailto:", "", 1).replace("MAILTO:", "", 1)
        elif name == "ATTENDEE":
            email = value.replace("mailto:", "", 1).replace("MAILTO:", "", 1)
            entry: dict = {"email": email}
            for part in key_part.split(";")[1:]:
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k.upper() == "CN":
                        entry["name"] = _unescape(v)
                    elif k.upper() == "PARTSTAT":
                        entry["response_status"] = v
            out["attendees"].append(entry)
        elif name == "STATUS":
            out["status"] = value
    return out


def _parse_freebusy(text: str) -> list[dict]:
    """Extract FREEBUSY periods from a VFREEBUSY component."""
    if not text:
        return []
    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    busy: list[dict] = []
    for line in raw.split("\n"):
        if line.upper().startswith("FREEBUSY"):
            _, _, value = line.partition(":")
            for period in value.split(","):
                if "/" in period:
                    start, _, end = period.partition("/")
                    busy.append({"start": start.strip(), "end": end.strip()})
    return busy


# ---- Common helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


_SLUG_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def _reject_dot_segments(url: str) -> None:
    """Refuse . and .. path segments, which urljoin and the server collapse."""
    for segment in urlparse(url).path.split("/"):
        if unquote(segment) in (".", ".."):
            raise ExecutionError(BAD_REQUEST, f"URL has a dot segment: {url}")


def _child_url(parent: str, name: str) -> str:
    if name in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {name!r}")
    _reject_dot_segments(parent)
    base = parent if parent.endswith("/") else parent + "/"
    return urljoin(base, quote(name, safe=""))


def _calendar_prop_xml(params: dict, name: Optional[str]) -> str:
    parts = []
    if name:
        parts.append(f"<d:displayname>{_xml_escape(name)}</d:displayname>")
    if params.get("description") is not None:
        parts.append(
            "<c:calendar-description>"
            f"{_xml_escape(params['description'])}"
            "</c:calendar-description>"
        )
    color = params.get("color")
    if color is not None:
        if not _COLOR_RE.match(color):
            raise ExecutionError(BAD_REQUEST, "color must be #RRGGBB or #RRGGBBAA")
        parts.append(f"<ical:calendar-color>{color}</ical:calendar-color>")
    order = params.get("order")
    if order is not None:
        if not isinstance(order, int) or isinstance(order, bool) or order < 0:
            raise ExecutionError(BAD_REQUEST, "order must be a non-negative integer")
        parts.append(f"<ical:calendar-order>{order}</ical:calendar-order>")
    return "".join(parts)


def _failed_props(text: str) -> list[str]:
    root = ET.fromstring(text)
    failed = []
    for ps in root.findall("d:response/d:propstat", _NS):
        status = _text(ps.find("d:status", _NS)) or ""
        if " 2" in status:
            continue
        prop = ps.find("d:prop", _NS)
        if prop is not None:
            failed.extend(_local_name(child) for child in prop)
    return failed


def _local_name(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _int_or_none(value: Optional[str]) -> Optional[int]:
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


_SEARCH_FIELDS = ("SUMMARY", "DESCRIPTION", "LOCATION")
_MAX_ICS_CHARS = 256 * 1024


# ---- iCalendar content lines ------------------------------------------------


def _unfold_lines(text: str) -> list[str]:
    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    lines: list[str] = []
    for line in raw.split("\n"):
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        elif line:
            lines.append(line)
    return lines


def _fold_line(line: str) -> str:
    encoded = line.encode("utf-8")
    if len(encoded) <= 75:
        return line
    chunks = []
    current = ""
    limit = 75
    for ch in line:
        if len((current + ch).encode("utf-8")) > limit:
            chunks.append(current)
            current = ch
            limit = 74
        else:
            current += ch
    chunks.append(current)
    return "\r\n ".join(chunks)


def _split_content_line(line: str) -> tuple[str, list[str], str]:
    """Split ``NAME;P1=a;P2="b:c":value`` honouring quoted parameter values."""
    parts: list[str] = []
    current = ""
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif not in_quotes and ch in ";:":
            parts.append(current)
            current = ""
            if ch == ":":
                return parts[0].upper(), parts[1:], line[i + 1 :]
            continue
        current += ch
    return (parts[0] if parts else current).upper(), parts[1:], ""


def _ical_components(text: str, comp: str) -> list[list[tuple[str, list[str], str]]]:
    """Return the top-level properties of each ``comp`` block, skipping sub-components."""
    components = []
    current: Optional[list] = None
    nested = 0
    for line in _unfold_lines(text):
        upper = line.upper()
        if current is None:
            if upper == f"BEGIN:{comp}":
                current = []
            continue
        if upper.startswith("BEGIN:"):
            nested += 1
        elif upper.startswith("END:"):
            if nested:
                nested -= 1
            else:
                components.append(current)
                current = None
        elif not nested:
            current.append(_split_content_line(line))
    return components


def _ical_prop(component: list, name: str) -> Optional[str]:
    for prop_name, _, value in component:
        if prop_name == name:
            return value
    return None


def _ical_unescape_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            out.append("\n" if nxt in "nN" else nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _ical_escape_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def _event_instances(text: str) -> list[dict]:
    instances = []
    for comp in _ical_components(text, "VEVENT"):
        instances.append(
            {
                "recurrence_id": _ical_prop(comp, "RECURRENCE-ID"),
                "dtstart": _ical_prop(comp, "DTSTART"),
                "dtend": _ical_prop(comp, "DTEND"),
                "summary": _ical_unescape_text(_ical_prop(comp, "SUMMARY")),
            }
        )
    return instances


_CALENDAR_QUERY_TODOS = """<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop>
    <d:getetag/>
    <c:calendar-data/>
  </d:prop>
  <c:filter>
    <c:comp-filter name="VCALENDAR"><c:comp-filter name="VTODO"/></c:comp-filter>
  </c:filter>
</c:calendar-query>"""


def _ical_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _ical_date_or_time(name: str, value: str) -> str:
    s = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return f"{name};VALUE=DATE:{s.replace('-', '')}"
    return f"{name}:{_to_icaltime(s)}"


def _todo_field_lines(params: dict) -> dict[str, Optional[str]]:
    """Map task params to replacement content lines; ``None`` removes a property."""
    lines: dict[str, Optional[str]] = {}
    if "description" in params:
        text = params.get("description")
        lines["DESCRIPTION"] = (
            f"DESCRIPTION:{_ical_escape_text(text)}" if text else None
        )
    if "due" in params:
        due = params.get("due")
        lines["DUE"] = _ical_date_or_time("DUE", due) if due else None
    if "priority" in params and params["priority"] is not None:
        priority = params["priority"]
        if (
            not isinstance(priority, int)
            or isinstance(priority, bool)
            or not (0 <= priority <= 9)
        ):
            raise ExecutionError(BAD_REQUEST, "priority must be an integer 0-9")
        lines["PRIORITY"] = f"PRIORITY:{priority}"
    if "completed" in params and params["completed"] is not None:
        if params["completed"]:
            lines["STATUS"] = "STATUS:COMPLETED"
            lines["COMPLETED"] = f"COMPLETED:{_ical_now()}"
            lines["PERCENT-COMPLETE"] = "PERCENT-COMPLETE:100"
        else:
            lines["STATUS"] = "STATUS:NEEDS-ACTION"
            lines["COMPLETED"] = None
            lines["PERCENT-COMPLETE"] = None
    return lines


def _todo_from_ics(text: str) -> dict:
    todos = _ical_components(text, "VTODO")
    if not todos:
        return {}
    master = next(
        (t for t in todos if _ical_prop(t, "RECURRENCE-ID") is None), todos[0]
    )
    priority = _ical_prop(master, "PRIORITY")
    percent = _ical_prop(master, "PERCENT-COMPLETE")
    return {
        "uid": _ical_prop(master, "UID"),
        "summary": _ical_unescape_text(_ical_prop(master, "SUMMARY")),
        "description": _ical_unescape_text(_ical_prop(master, "DESCRIPTION")),
        "status": _ical_prop(master, "STATUS"),
        "due": _ical_prop(master, "DUE"),
        "dtstart": _ical_prop(master, "DTSTART"),
        "completed": _ical_prop(master, "COMPLETED"),
        "priority": _int_or_none(priority),
        "percent_complete": _int_or_none(percent),
        "rrule": _ical_prop(master, "RRULE"),
    }


def _set_component_props(ics: str, comp: str, updates: dict[str, Optional[str]]) -> str:
    """Replace or remove properties on the master ``comp`` and leave the rest intact."""
    lines = _unfold_lines(ics)
    begin = f"BEGIN:{comp}"
    start = None
    i = 0
    while i < len(lines):
        if lines[i].upper() != begin:
            i += 1
            continue
        end, top_level = _component_span(lines, i)
        names = {_split_content_line(lines[j])[0] for j in top_level}
        if "RECURRENCE-ID" not in names:
            start = i
            break
        i = end + 1
    if start is None:
        raise ExecutionError(BAD_REQUEST, f"no {comp} found in resource")
    end, top_level = _component_span(lines, start)
    drop = {j for j in top_level if _split_content_line(lines[j])[0] in updates}
    body = [
        line
        for j, line in enumerate(lines[start + 1 : end], start + 1)
        if j not in drop
    ]
    added = [line for line in updates.values() if line]
    rebuilt = lines[: start + 1] + added + body + lines[end:]
    return "\r\n".join(_fold_line(line) for line in rebuilt) + "\r\n"


def _component_span(lines: list[str], start: int) -> tuple[int, list[int]]:
    """Return the END line index and the top-level property indices of a block."""
    depth = 0
    top_level = []
    for j in range(start + 1, len(lines)):
        upper = lines[j].upper()
        if upper.startswith("BEGIN:"):
            depth += 1
        elif upper.startswith("END:"):
            if depth == 0:
                return j, top_level
            depth -= 1
        elif depth == 0:
            top_level.append(j)
    raise ExecutionError(BAD_REQUEST, "unterminated iCalendar component")


_PARTSTATS = ("ACCEPTED", "DECLINED", "TENTATIVE")
_EMAIL_RE = re.compile(r"^[^\s@:;,<>\"]+@[^\s@:;,<>\"]+$")

_CALENDAR_QUERY_ALL = """<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop>
    <d:getetag/>
    <c:calendar-data/>
  </d:prop>
  <c:filter><c:comp-filter name="VCALENDAR"/></c:filter>
</c:calendar-query>"""


def _principal_field(client: WebDAVClient, field: str) -> str:
    value = _fetch_principal(client).get(field)
    if not value:
        raise ExecutionError(BAD_REQUEST, f"principal has no {field}")
    return value


def _strip_mailto_lower(value: str) -> str:
    v = value.strip()
    if v.lower().startswith("mailto:"):
        v = v[len("mailto:") :]
    return v.lower()


def _mailto_address(value: str) -> str:
    email = _strip_mailto_lower(value)
    if not _EMAIL_RE.match(email):
        raise ExecutionError(BAD_REQUEST, f"invalid email address: {value}")
    return f"mailto:{email}"


def _itip_summary(text: str) -> dict:
    method = None
    for line in _unfold_lines(text):
        upper = line.upper()
        if upper.startswith("BEGIN:") and upper != "BEGIN:VCALENDAR":
            break
        if upper.startswith("METHOD:"):
            method = line.split(":", 1)[1].strip()
    for comp_type in ("VEVENT", "VTODO", "VFREEBUSY"):
        comps = _ical_components(text, comp_type)
        if comps:
            comp = comps[0]
            organizer = _ical_prop(comp, "ORGANIZER")
            return {
                "method": method,
                "component": comp_type,
                "uid": _ical_prop(comp, "UID"),
                "summary": _ical_unescape_text(_ical_prop(comp, "SUMMARY")),
                "dtstart": _ical_prop(comp, "DTSTART"),
                "dtend": _ical_prop(comp, "DTEND"),
                "organizer": _strip_mailto_lower(organizer) if organizer else None,
            }
    return {"method": method, "component": None}


def _set_attendee_partstat(
    ics: str, addresses: set[str], partstat: str
) -> tuple[str, Optional[str]]:
    """Set PARTSTAT on the user's ATTENDEE lines in every VEVENT, dropping RSVP."""
    matched = None
    out = []
    stack: list[str] = []
    for line in _unfold_lines(ics):
        upper = line.upper()
        if upper.startswith("BEGIN:"):
            stack.append(upper[6:])
        elif upper.startswith("END:") and stack:
            stack.pop()
        name, params, value = _split_content_line(line)
        in_event = bool(stack) and stack[-1] == "VEVENT"
        if in_event and name == "ATTENDEE" and _strip_mailto_lower(value) in addresses:
            kept = [
                p
                for p in params
                if p.split("=", 1)[0].upper() not in ("PARTSTAT", "RSVP")
            ]
            line = ";".join(["ATTENDEE", *kept, f"PARTSTAT={partstat}"]) + f":{value}"
            matched = _strip_mailto_lower(value)
        out.append(line)
    return "\r\n".join(_fold_line(line) for line in out) + "\r\n", matched


_XML_CONTENT_TYPE = "application/xml; charset=utf-8"
_SHARE_ACCESS = ("read", "read-write")
_INVITE_STATUSES = {
    "invite-accepted": "accepted",
    "invite-declined": "declined",
    "invite-noresponse": "no_response",
    "invite-invalid": "invalid",
    "invite-deleted": "deleted",
}

_PROPFIND_SHARING_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <cs:invite/>
    <cs:allowed-sharing-modes/>
    <cs:publish-url/>
  </d:prop>
</d:propfind>"""

_PROPFIND_PUBLISH_URL_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <d:prop><cs:publish-url/></d:prop>
</d:propfind>"""

_PROPFIND_NOTIFICATIONS_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:getetag/>
    <cs:notificationtype/>
  </d:prop>
</d:propfind>"""

_PUBLISH_BODY = """<?xml version="1.0" encoding="utf-8"?>
<cs:publish-calendar xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/"/>"""

_UNPUBLISH_BODY = """<?xml version="1.0" encoding="utf-8"?>
<cs:unpublish-calendar xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/"/>"""


def _share_body(entries: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<cs:share xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">'
        f"{entries}</cs:share>"
    )


def _sharing_role(resourcetype: ET.Element) -> Optional[str]:
    if resourcetype.find("cs:shared-owner", _NS) is not None:
        return "owner"
    if resourcetype.find("cs:shared", _NS) is not None:
        return "sharee"
    return None


def _share_person(el: ET.Element) -> dict:
    href = _text(el.find("d:href", _NS))
    return {
        "href": href,
        "email": _strip_mailto_lower(href)
        if href and href.lower().startswith("mailto:")
        else None,
        "name": _text(el.find("cs:common-name", _NS)),
    }


def _share_access(el: Optional[ET.Element]) -> Optional[str]:
    if el is None:
        return None
    if el.find("cs:read-write", _NS) is not None:
        return "read-write"
    if el.find("cs:read", _NS) is not None:
        return "read"
    return None


def _share_status(el: ET.Element) -> Optional[str]:
    for child in el:
        status = _INVITE_STATUSES.get(_local_name(child))
        if status:
            return status
    return None


def _sharee(user: ET.Element) -> dict:
    person = _share_person(user)
    person.update(
        {
            "status": _share_status(user),
            "access": _share_access(user.find("cs:access", _NS)),
            "summary": _text(user.find("cs:summary", _NS)),
        }
    )
    return person


def _parse_notification(text: str) -> dict:
    """Read a CalendarServer notification resource (share invite or reply)."""
    if not text or not text.lstrip().startswith("<"):
        return {"type": None}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return {"type": None}
    body = next((c for c in root if _local_name(c) != "dtstamp"), None)
    out: dict = {
        "type": _local_name(body) if body is not None else None,
        "dtstamp": _text(root.find("cs:dtstamp", _NS)),
    }
    if body is None:
        return out
    organizer = body.find("cs:organizer", _NS)
    out.update(
        {
            "invite_uid": _text(body.find("cs:uid", _NS))
            or _text(body.find("cs:in-reply-to", _NS)),
            "recipient": _text(body.find("d:href", _NS)),
            "status": _share_status(body),
            "access": _share_access(body.find("cs:access", _NS)),
            "host_url": _text(body.find("cs:hosturl/d:href", _NS)),
            "summary": _text(body.find("cs:summary", _NS)),
            "organizer": _share_person(organizer) if organizer is not None else None,
            "shared_type": body.attrib.get("shared-type"),
        }
    )
    return out


def _require_resource_url(url: str, name: str) -> None:
    path = urlparse(url).path
    if not path or path.endswith("/"):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an item, not a collection")


def _require_child_of(url: str, collection: str, name: str) -> None:
    parent = urlparse(collection).path.rstrip("/") + "/"
    path = urlparse(url).path
    if not path.startswith(parent) or "/" in path[len(parent) :]:
        raise ExecutionError(BAD_REQUEST, f"{name} is not inside {collection}")


def _status_code(status_line: Optional[str]) -> Optional[int]:
    parts = (status_line or "").split()
    return int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None


def _is_2xx(code: Optional[int]) -> bool:
    return code is not None and 200 <= code < 300


def _share_statuses(resp) -> dict[str, Optional[int]]:
    """Per-sharee status from a 207 CS:share reply; empty when every sharee succeeded."""
    text = resp.text or ""
    if resp.status_code != 207 or not text.lstrip().startswith("<"):
        return {}
    root = ET.fromstring(text)
    statuses: dict[str, Optional[int]] = {}
    for r in root.findall("d:response", _NS):
        href = _text(r.find("d:href", _NS))
        if href:
            statuses[_strip_mailto_lower(href)] = _status_code(
                _text(r.find("d:status", _NS))
            )
    return statuses


def _raise_if_all_failed(failed: list[dict], total: int, action: str) -> None:
    if failed and len(failed) == total:
        detail = ", ".join(f"{f['email']} ({f['status']})" for f in failed)
        raise ExecutionError(
            BAD_REQUEST, f"{action} refused for every address: {detail}"
        )
