"""Tests for the Apple Calendar (CalDAV) adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    AppleCalendarAdapter,
    WebDAVClient,
    build_vevent,
    _parse_icalendar_event,
    _parse_freebusy,
    _to_icaltime,
)


def _credentials() -> dict:
    return {"username": "user@example.com", "password": "abcd-efgh-ijkl-mnop"}


def _bind(session) -> AppleCalendarAdapter:
    adapter = AppleCalendarAdapter()

    def _client(credentials, base_url=None):
        username = credentials["username"]
        password = credentials["password"]
        client = WebDAVClient("https://caldav.icloud.com", username, password)
        client.http = HTTPClient(
            base_url="", session=session, backoff_base=0, backoff_max=0
        )
        return client

    adapter._client = _client  # type: ignore[assignment]
    return adapter


HOME_SET = "https://p01-caldav.icloud.com/123456789/calendars/"
CAL_URL = "https://p01-caldav.icloud.com/123456789/calendars/home/"

CALENDAR_PROPFIND_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
             xmlns:cs="http://calendarserver.org/ns/"
             xmlns:ical="http://apple.com/ns/ical/">
  <response>
    <href>{home}</href>
    <propstat>
      <prop>
        <displayname>Calendars</displayname>
        <resourcetype><collection/></resourcetype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{cal}</href>
    <propstat>
      <prop>
        <displayname>Home</displayname>
        <resourcetype><collection/><c:calendar/></resourcetype>
        <c:calendar-description>Personal events</c:calendar-description>
        <c:supported-calendar-component-set>
          <c:comp name="VEVENT"/>
        </c:supported-calendar-component-set>
        <cs:getctag>CTAG-1</cs:getctag>
        <ical:calendar-color>#FF0000</ical:calendar-color>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(home=HOME_SET, cal=CAL_URL)


CALENDAR_QUERY_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <response>
    <href>{cal}evt-1.ics</href>
    <propstat>
      <prop>
        <getetag>"etag-1"</getetag>
        <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:evt-1@constellation
SUMMARY:Standup
DTSTART:20260519T140000Z
DTEND:20260519T143000Z
END:VEVENT
END:VCALENDAR</c:calendar-data>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(cal=CAL_URL)


SYNC_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:">
  <response>
    <href>{cal}evt-1.ics</href>
    <propstat>
      <prop><getetag>"etag-2"</getetag></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{cal}evt-old.ics</href>
    <status>HTTP/1.1 404 Not Found</status>
  </response>
  <sync-token>http://caldav.example.com/sync/42</sync-token>
</multistatus>""".format(cal=CAL_URL)


# ---- list_calendars --------------------------------------------------------


class TestListCalendars:
    def test_returns_calendars_with_supplied_home_set(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_PROPFIND_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_calendars",
            {"calendar_home_set": HOME_SET},
            _credentials(),
        )
        assert len(result["calendars"]) == 1
        cal = result["calendars"][0]
        assert cal["url"] == CAL_URL
        assert cal["display_name"] == "Home"
        assert cal["ctag"] == "CTAG-1"
        assert "VEVENT" in cal["supported_components"]
        assert cal["sharing"] is None
        # Verify Basic auth header was sent.
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"].startswith("Basic ")
        assert headers["Depth"] == "1"

    def test_missing_credentials(self):
        adapter = AppleCalendarAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.list_calendars",
                {"calendar_home_set": HOME_SET},
                {},
            )
        assert exc.value.code == INVALID_TOKEN


# ---- list_events -----------------------------------------------------------


class TestListEvents:
    def test_parses_event_responses(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_QUERY_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_events",
            {
                "calendar_url": CAL_URL,
                "time_min": "2026-05-19T00:00:00Z",
                "time_max": "2026-05-20T00:00:00Z",
            },
            _credentials(),
        )
        assert len(result["events"]) == 1
        evt = result["events"][0]
        assert evt["summary"] == "Standup"
        assert evt["uid"] == "evt-1@constellation"
        assert evt["etag"] == '"etag-1"'
        assert evt["dtstart"] == "20260519T140000Z"
        # REPORT method was sent with calendar-query XML body.
        call = session.request.call_args
        assert call.args[0] == "REPORT"
        body = call.kwargs["data"].decode("utf-8")
        assert "calendar-query" in body
        assert "20260519T000000Z" in body

    def test_missing_calendar_url(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_calendar.list_events", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- get_event -------------------------------------------------------------


class TestGetEvent:
    def test_get(self):
        ics = (
            "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\n"
            "UID:evt-x@constellation\r\nSUMMARY:Lunch\r\n"
            "DTSTART:20260519T120000Z\r\nDTEND:20260519T130000Z\r\n"
            "END:VEVENT\r\nEND:VCALENDAR\r\n"
        )
        session = fake_session([FakeResponse(200, text=ics, headers={"ETag": '"E1"'})])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.get_event",
            {"event_url": f"{CAL_URL}evt-x.ics"},
            _credentials(),
        )
        assert result["event"]["summary"] == "Lunch"
        assert result["etag"] == '"E1"'
        assert result["raw_ics"] == ics

    def test_404(self):
        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.get_event",
                {"event_url": f"{CAL_URL}missing.ics"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- create_event ----------------------------------------------------------


class TestCreateEvent:
    def test_puts_icalendar_with_if_none_match(self):
        session = fake_session(
            [FakeResponse(201, text="", headers={"ETag": '"new-etag"'})]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.create_event",
            {
                "calendar_url": CAL_URL,
                "uid": "evt-new",
                "summary": "Sprint planning",
                "dtstart": "2026-05-20T15:00:00Z",
                "dtend": "2026-05-20T16:00:00Z",
                "attendees": [
                    "alice@example.com",
                    {"email": "bob@example.com", "name": "Bob"},
                ],
            },
            _credentials(),
        )
        assert result["url"] == f"{CAL_URL}evt-new.ics"
        assert result["etag"] == '"new-etag"'
        call = session.request.call_args
        assert call.args[0] == "PUT"
        headers = call.kwargs["headers"]
        assert headers["If-None-Match"] == "*"
        assert headers["Content-Type"].startswith("text/calendar")
        body = call.kwargs["data"].decode("utf-8")
        assert "SUMMARY:Sprint planning" in body
        assert "UID:evt-new" in body
        assert "ATTENDEE;CN=Bob:mailto:bob@example.com" in body
        assert "ATTENDEE:mailto:alice@example.com" in body

    def test_uid_cannot_leave_calendar(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.create_event",
            {
                "calendar_url": CAL_URL,
                "uid": "../work/evt",
                "summary": "x",
                "dtstart": "2026-05-20T15:00:00Z",
                "dtend": "2026-05-20T16:00:00Z",
            },
            _credentials(),
        )
        assert result["url"] == f"{CAL_URL}..%2Fwork%2Fevt.ics"
        assert session.request.call_args.args == (
            "PUT",
            f"{CAL_URL}..%2Fwork%2Fevt.ics",
        )

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("apple_calendar.get_event", {"event_url": f"{CAL_URL}../work/e.ics"}),
            ("apple_calendar.delete_event", {"event_url": f"{CAL_URL}%2e%2e/w/e.ics"}),
            ("apple_calendar.delete_calendar", {"calendar_url": f"{CAL_URL}./.."}),
            (
                "apple_calendar.create_event",
                {
                    "calendar_url": f"{CAL_URL}../work/",
                    "summary": "x",
                    "dtstart": "2026-05-20T15:00:00Z",
                    "dtend": "2026-05-20T16:00:00Z",
                },
            ),
            (
                "apple_calendar.move_event",
                {
                    "event_url": f"{CAL_URL}e.ics",
                    "destination_calendar_url": f"{CAL_URL}../work/",
                },
            ),
        ],
    )
    def test_url_params_cannot_leave_calendar(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_required(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.create_event",
                {"calendar_url": CAL_URL, "summary": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- update_event ----------------------------------------------------------


class TestUpdateEvent:
    def test_get_then_put_with_if_match(self):
        existing_ics = (
            "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\n"
            "UID:evt-1@constellation\r\nSUMMARY:Old\r\n"
            "DTSTART:20260519T140000Z\r\nDTEND:20260519T143000Z\r\n"
            "END:VEVENT\r\nEND:VCALENDAR\r\n"
        )
        session = fake_session(
            [
                FakeResponse(200, text=existing_ics, headers={"ETag": '"old"'}),
                FakeResponse(204, text="", headers={"ETag": '"new"'}),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.update_event",
            {
                "event_url": f"{CAL_URL}evt-1.ics",
                "summary": "Renamed",
            },
            _credentials(),
        )
        assert result["etag"] == '"new"'
        put_call = session.request.call_args_list[1]
        assert put_call.args[0] == "PUT"
        assert put_call.kwargs["headers"]["If-Match"] == '"old"'
        body = put_call.kwargs["data"].decode("utf-8")
        assert "SUMMARY:Renamed" in body
        # dtstart/dtend preserved from existing event.
        assert "DTSTART:20260519T140000Z" in body


# ---- delete_event ----------------------------------------------------------


class TestDeleteEvent:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.delete_event",
            {"event_url": f"{CAL_URL}evt-1.ics", "etag": '"E"'},
            _credentials(),
        )
        assert result == {"deleted": True, "url": f"{CAL_URL}evt-1.ics"}
        headers = session.request.call_args.kwargs["headers"]
        assert headers["If-Match"] == '"E"'


# ---- multiget_events -------------------------------------------------------


class TestMultigetEvents:
    def test_batch_fetch(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_QUERY_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.multiget_events",
            {
                "calendar_url": CAL_URL,
                "event_urls": [f"{CAL_URL}evt-1.ics"],
            },
            _credentials(),
        )
        assert len(result["events"]) == 1
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "calendar-multiget" in body
        assert f"{CAL_URL}evt-1.ics" in body

    def test_requires_event_urls(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.multiget_events",
                {"calendar_url": CAL_URL, "event_urls": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- sync_events -----------------------------------------------------------


class TestSyncEvents:
    def test_parses_changes_and_token(self):
        session = fake_session([FakeResponse(207, text=SYNC_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.sync_events",
            {"calendar_url": CAL_URL, "sync_token": "old-token"},
            _credentials(),
        )
        assert result["sync_token"] == "http://caldav.example.com/sync/42"
        assert len(result["changes"]) == 2
        # First entry is a regular update; second is a deletion (404 status).
        deletions = [c for c in result["changes"] if c.get("deleted")]
        assert len(deletions) == 1
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "sync-collection" in body
        assert "old-token" in body


# ---- freebusy_query --------------------------------------------------------


class TestFreebusy:
    def test_parses_vfreebusy(self):
        vfb = (
            "BEGIN:VCALENDAR\r\nBEGIN:VFREEBUSY\r\n"
            "FREEBUSY:20260519T140000Z/20260519T143000Z,"
            "20260519T150000Z/20260519T160000Z\r\n"
            "END:VFREEBUSY\r\nEND:VCALENDAR\r\n"
        )
        session = fake_session([FakeResponse(200, text=vfb)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.freebusy_query",
            {
                "calendar_url": CAL_URL,
                "time_min": "2026-05-19T00:00:00Z",
                "time_max": "2026-05-20T00:00:00Z",
            },
            _credentials(),
        )
        assert len(result["busy"]) == 2
        assert result["busy"][0]["start"] == "20260519T140000Z"
        assert result["busy"][1]["end"] == "20260519T160000Z"


# ---- Pure helpers ----------------------------------------------------------


class TestICalendarHelpers:
    def test_build_vevent_round_trips(self):
        ics = build_vevent(
            uid="x",
            summary="Hello, world; with commas",
            dtstart="2026-05-19T14:00:00Z",
            dtend="2026-05-19T15:00:00Z",
            description="line1\nline2",
            location="Room 5",
            attendees=["a@x.com", {"email": "b@x.com", "name": "Bob"}],
            organizer="o@x.com",
        )
        parsed = _parse_icalendar_event(ics)
        assert parsed["summary"] == "Hello, world; with commas"
        assert parsed["description"] == "line1\nline2"
        assert parsed["location"] == "Room 5"
        assert parsed["organizer"] == "o@x.com"
        assert len(parsed["attendees"]) == 2
        assert parsed["attendees"][1]["name"] == "Bob"
        assert parsed["dtstart"] == "20260519T140000Z"

    def test_build_vevent_all_day(self):
        ics = build_vevent(
            uid="x",
            summary="Holiday",
            dtstart="2026-05-19",
            dtend="2026-05-20",
            all_day=True,
        )
        assert "DTSTART;VALUE=DATE:20260519" in ics
        assert "DTEND;VALUE=DATE:20260520" in ics

    def test_parse_freebusy_ignores_non_freebusy_lines(self):
        text = "BEGIN:VFREEBUSY\r\nDTSTART:20260519T000000Z\r\nFREEBUSY:20260519T100000Z/20260519T103000Z\r\nEND:VFREEBUSY\r\n"
        result = _parse_freebusy(text)
        assert result == [{"start": "20260519T100000Z", "end": "20260519T103000Z"}]

    def test_to_icaltime_accepts_offset(self):
        assert _to_icaltime("2026-05-19T14:00:00+02:00") == "20260519T120000Z"


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown_capability(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_calendar.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestHostGuard:
    def test_rejects_foreign_host(self):
        session = fake_session([])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.get_event",
                {"event_url": "https://attacker.example.com/evt.ics"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_scheme_downgrade(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.get_event",
                {"event_url": "http://p01-caldav.icloud.com/1/calendars/home/e.ics"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


PRINCIPAL_URL = "/123456789/principal/"
INBOX_URL = "https://p01-caldav.icloud.com/123456789/calendars/inbox/"
OUTBOX_URL = "https://p01-caldav.icloud.com/123456789/calendars/outbox/"
NOTIFY_URL = "https://p01-caldav.icloud.com/123456789/calendars/notification/"

WELL_KNOWN_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:">
  <response>
    <href>/</href>
    <propstat>
      <prop><current-user-principal><href>{p}</href></current-user-principal></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(p=PRINCIPAL_URL)

PRINCIPAL_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
             xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{p}</href>
    <propstat>
      <prop>
        <displayname>Jane Appleseed</displayname>
        <c:calendar-home-set><href>{home}</href></c:calendar-home-set>
        <c:calendar-user-address-set>
          <href>mailto:user@example.com</href>
          <href>/123456789/principal/</href>
        </c:calendar-user-address-set>
        <c:schedule-inbox-URL><href>{inbox}</href></c:schedule-inbox-URL>
        <c:schedule-outbox-URL><href>{outbox}</href></c:schedule-outbox-URL>
        <cs:notification-URL><href>{notify}</href></cs:notification-URL>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(
    p=PRINCIPAL_URL,
    home=HOME_SET,
    inbox=INBOX_URL,
    outbox=OUTBOX_URL,
    notify=NOTIFY_URL,
)


def _principal_responses() -> list:
    return [
        FakeResponse(207, text=WELL_KNOWN_XML),
        FakeResponse(207, text=PRINCIPAL_XML),
    ]


class TestVerify:
    def test_verify_runs_get_principal_once(self):
        session = fake_session(_principal_responses())
        adapter = _bind(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "apple_calendar.get_principal"
        first, second = session.request.call_args_list
        assert first.args == (
            "PROPFIND",
            "https://caldav.icloud.com/.well-known/caldav",
        )
        assert second.args[1].endswith(PRINCIPAL_URL)

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _bind(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "apple_calendar.get_principal"
        )
        assert not cap.get("destructive", False)


class TestGetPrincipal:
    def test_discovers_principal_properties(self):
        session = fake_session(_principal_responses())
        adapter = _bind(session)
        result = adapter.execute("apple_calendar.get_principal", {}, _credentials())
        assert result["display_name"] == "Jane Appleseed"
        assert result["calendar_home_set"] == HOME_SET
        assert result["schedule_inbox_url"] == INBOX_URL
        assert result["schedule_outbox_url"] == OUTBOX_URL
        assert result["notification_url"] == NOTIFY_URL
        assert "mailto:user@example.com" in result["calendar_user_addresses"]
        assert (
            result["principal_url"] == "https://caldav.icloud.com/123456789/principal/"
        )
        first, second = session.request.call_args_list
        assert first.args == (
            "PROPFIND",
            "https://caldav.icloud.com/.well-known/caldav",
        )
        assert second.args[0] == "PROPFIND"
        assert second.args[1].endswith(PRINCIPAL_URL)
        body = second.kwargs["data"].decode("utf-8")
        assert "schedule-inbox-URL" in body
        assert "<cs:notification-URL/>" in body
        assert second.kwargs["headers"]["Depth"] == "0"


CALENDAR_DETAIL_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
             xmlns:cs="http://calendarserver.org/ns/"
             xmlns:ical="http://apple.com/ns/ical/">
  <response>
    <href>{cal}</href>
    <propstat>
      <prop>
        <displayname>Home</displayname>
        <sync-token>https://caldav.icloud.com/sync/77</sync-token>
        <current-user-privilege-set>
          <privilege><read/></privilege>
          <privilege><write/></privilege>
        </current-user-privilege-set>
        <c:supported-calendar-component-set><c:comp name="VEVENT"/></c:supported-calendar-component-set>
        <cs:getctag>CTAG-9</cs:getctag>
        <ical:calendar-color>#FF2968FF</ical:calendar-color>
        <ical:calendar-order>3</ical:calendar-order>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
    <propstat>
      <prop><c:calendar-description/></prop>
      <status>HTTP/1.1 404 Not Found</status>
    </propstat>
  </response>
</multistatus>""".format(cal=CAL_URL)


class TestGetCalendar:
    def test_returns_collection_properties(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_DETAIL_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.get_calendar", {"calendar_url": CAL_URL}, _credentials()
        )
        cal = result["calendar"]
        assert cal["display_name"] == "Home"
        assert cal["sync_token"] == "https://caldav.icloud.com/sync/77"
        assert cal["order"] == 3
        assert cal["color"] == "#FF2968FF"
        assert cal["privileges"] == ["read", "write"]
        assert cal["supported_components"] == ["VEVENT"]
        call = session.request.call_args
        assert call.args == ("PROPFIND", CAL_URL)
        assert call.kwargs["headers"]["Depth"] == "0"


class TestCreateCalendar:
    def test_mkcalendar_body_and_url(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.create_calendar",
            {
                "calendar_home_set": HOME_SET,
                "calendar_id": "work-tasks",
                "name": "Work & <Tasks>",
                "color": "#00FF00",
                "order": 2,
                "components": ["VTODO"],
            },
            _credentials(),
        )
        assert result["url"] == f"{HOME_SET}work-tasks/"
        call = session.request.call_args
        assert call.args == ("MKCALENDAR", f"{HOME_SET}work-tasks/")
        body = call.kwargs["data"].decode("utf-8")
        assert "<d:displayname>Work &amp; &lt;Tasks&gt;</d:displayname>" in body
        assert "<ical:calendar-color>#00FF00</ical:calendar-color>" in body
        assert "<ical:calendar-order>2</ical:calendar-order>" in body
        assert '<c:comp name="VTODO"/>' in body

    def test_discovers_home_set_and_generates_id(self):
        session = fake_session(_principal_responses() + [FakeResponse(201, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.create_calendar", {"name": "Trips"}, _credentials()
        )
        assert result["url"].startswith(HOME_SET)
        assert result["components"] == ["VEVENT"]
        assert session.request.call_args.args[0] == "MKCALENDAR"

    @pytest.mark.parametrize("calendar_id", ["..", "."])
    def test_rejects_dot_calendar_id(self, calendar_id):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_calendar.create_calendar",
                {
                    "calendar_home_set": HOME_SET,
                    "name": "x",
                    "calendar_id": calendar_id,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_path_in_calendar_id(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.create_calendar",
                {"calendar_home_set": HOME_SET, "name": "x", "calendar_id": "../x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


PROPPATCH_OK = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:ical="http://apple.com/ns/ical/">
  <response>
    <href>{cal}</href>
    <propstat>
      <prop><displayname/><ical:calendar-color/></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(cal=CAL_URL)

PROPPATCH_FAIL = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:ical="http://apple.com/ns/ical/">
  <response>
    <href>{cal}</href>
    <propstat>
      <prop><ical:calendar-order/></prop>
      <status>HTTP/1.1 403 Forbidden</status>
    </propstat>
  </response>
</multistatus>""".format(cal=CAL_URL)


class TestUpdateCalendar:
    def test_proppatch(self):
        session = fake_session([FakeResponse(207, text=PROPPATCH_OK)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.update_calendar",
            {"calendar_url": CAL_URL, "name": "Family", "color": "#123456"},
            _credentials(),
        )
        assert result == {"url": CAL_URL, "updated": True}
        call = session.request.call_args
        assert call.args == ("PROPPATCH", CAL_URL)
        body = call.kwargs["data"].decode("utf-8")
        assert "propertyupdate" in body
        assert "<d:displayname>Family</d:displayname>" in body

    def test_reports_rejected_properties(self):
        session = fake_session([FakeResponse(207, text=PROPPATCH_FAIL)])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.update_calendar",
                {"calendar_url": CAL_URL, "order": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "calendar-order" in str(exc.value)

    def test_requires_a_change(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.update_calendar",
                {"calendar_url": CAL_URL},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bad_color(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "apple_calendar.update_calendar",
                {"calendar_url": CAL_URL, "color": "red"},
                _credentials(),
            )


class TestDeleteCalendar:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.delete_calendar", {"calendar_url": CAL_URL}, _credentials()
        )
        assert result == {"deleted": True, "url": CAL_URL}
        call = session.request.call_args
        assert call.args == ("DELETE", CAL_URL)
        assert "If-Match" not in call.kwargs["headers"]


RECURRING_EXPANDED_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <response>
    <href>{cal}weekly.ics</href>
    <propstat>
      <prop>
        <getetag>"etag-w"</getetag>
        <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:weekly@constellation
RECURRENCE-ID:20260519T140000Z
SUMMARY:Weekly sync
DTSTART:20260519T140000Z
DTEND:20260519T143000Z
BEGIN:VALARM
TRIGGER:-PT10M
ACTION:DISPLAY
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:weekly@constellation
RECURRENCE-ID:20260526T140000Z
SUMMARY:Weekly sync
DTSTART:20260526T140000Z
DTEND:20260526T143000Z
END:VEVENT
END:VCALENDAR</c:calendar-data>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(cal=CAL_URL)


class TestListEventsExpand:
    def test_expand_sends_expand_and_returns_instances(self):
        session = fake_session([FakeResponse(207, text=RECURRING_EXPANDED_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_events",
            {
                "calendar_url": CAL_URL,
                "time_min": "2026-05-18T00:00:00Z",
                "time_max": "2026-06-01T00:00:00Z",
                "expand": True,
            },
            _credentials(),
        )
        instances = result["events"][0]["instances"]
        assert [i["recurrence_id"] for i in instances] == [
            "20260519T140000Z",
            "20260526T140000Z",
        ]
        assert instances[1]["dtstart"] == "20260526T140000Z"
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert '<c:expand start="20260518T000000Z" end="20260601T000000Z"/>' in body

    def test_expand_needs_window(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.list_events",
                {"calendar_url": CAL_URL, "expand": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_without_expand_body_unchanged(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_QUERY_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_events", {"calendar_url": CAL_URL}, _credentials()
        )
        assert "instances" not in result["events"][0]
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "<c:calendar-data/>" in body
        assert "expand" not in body


class TestSearchEvents:
    def test_text_match_filter(self):
        session = fake_session([FakeResponse(207, text=CALENDAR_QUERY_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.search_events",
            {"calendar_url": CAL_URL, "query": "stand<up>", "field": "LOCATION"},
            _credentials(),
        )
        assert result["events"][0]["summary"] == "Standup"
        call = session.request.call_args
        assert call.args == ("REPORT", CAL_URL)
        body = call.kwargs["data"].decode("utf-8")
        assert '<c:prop-filter name="LOCATION">' in body
        assert "stand&lt;up&gt;</c:text-match>" in body
        assert "time-range" not in body

    def test_rejects_unknown_field(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.search_events",
                {"calendar_url": CAL_URL, "query": "x", "field": "UID"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


IMPORT_ICS = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Test//EN\r\nBEGIN:VEVENT\r\n"
    "UID:a/b c@example.com\r\nDTSTART;TZID=Europe/Copenhagen:20260519T140000\r\n"
    "DTEND;TZID=Europe/Copenhagen:20260519T150000\r\nSUMMARY:Yoga\r\n"
    "RRULE:FREQ=WEEKLY;COUNT=4\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
)


class TestImportEventIcs:
    def test_puts_ics_verbatim_under_encoded_uid(self):
        session = fake_session([FakeResponse(201, text="", headers={"ETag": '"i1"'})])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.import_event_ics",
            {"calendar_url": CAL_URL, "ics": IMPORT_ICS},
            _credentials(),
        )
        assert result["uid"] == "a/b c@example.com"
        assert result["url"] == f"{CAL_URL}a%2Fb%20c%40example.com.ics"
        assert result["etag"] == '"i1"'
        call = session.request.call_args
        assert call.args == ("PUT", result["url"])
        assert call.kwargs["headers"]["If-None-Match"] == "*"
        assert call.kwargs["data"].decode("utf-8") == IMPORT_ICS

    def test_rejects_non_calendar(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.import_event_ics",
                {"calendar_url": CAL_URL, "ics": "BEGIN:VCARD\r\nEND:VCARD\r\n"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_uid(self):
        adapter = _bind(fake_session([]))
        ics = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:x\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.import_event_ics",
                {"calendar_url": CAL_URL, "ics": ics},
                _credentials(),
            )
        assert "UID" in str(exc.value)


WORK_URL = "https://p01-caldav.icloud.com/123456789/calendars/work/"


class TestMoveEvent:
    def test_move_sets_destination(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.move_event",
            {
                "event_url": f"{CAL_URL}evt-1.ics",
                "destination_calendar_url": WORK_URL.rstrip("/"),
                "etag": '"E"',
            },
            _credentials(),
        )
        assert result["url"] == f"{WORK_URL}evt-1.ics"
        assert result["previous_url"] == f"{CAL_URL}evt-1.ics"
        call = session.request.call_args
        assert call.args == ("MOVE", f"{CAL_URL}evt-1.ics")
        headers = call.kwargs["headers"]
        assert headers["Destination"] == f"{WORK_URL}evt-1.ics"
        assert headers["Overwrite"] == "F"
        assert headers["If-Match"] == '"E"'

    def test_rejects_dot_event_resource(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_calendar.move_event",
                {"event_url": f"{CAL_URL}..", "destination_calendar_url": WORK_URL},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_foreign_destination(self):
        session = fake_session([])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.move_event",
                {
                    "event_url": f"{CAL_URL}evt-1.ics",
                    "destination_calendar_url": "https://evil.example.com/cal/",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


TASKS_URL = "https://p01-caldav.icloud.com/123456789/calendars/tasks/"

TODOS_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <response>
    <href>/123456789/calendars/tasks/t1.ics</href>
    <propstat>
      <prop>
        <getetag>"t1"</getetag>
        <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VTODO
UID:t1@constellation
SUMMARY:Buy milk\\, eggs
DUE;VALUE=DATE:20260601
PRIORITY:1
STATUS:NEEDS-ACTION
END:VTODO
END:VCALENDAR</c:calendar-data>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>/123456789/calendars/tasks/t2.ics</href>
    <propstat>
      <prop>
        <getetag>"t2"</getetag>
        <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VTODO
UID:t2@constellation
SUMMARY:File taxes
STATUS:COMPLETED
COMPLETED:20260401T100000Z
END:VTODO
END:VCALENDAR</c:calendar-data>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""


class TestListTodos:
    def test_hides_completed_by_default(self):
        session = fake_session([FakeResponse(207, text=TODOS_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_todos", {"calendar_url": TASKS_URL}, _credentials()
        )
        assert len(result["todos"]) == 1
        todo = result["todos"][0]
        assert todo["summary"] == "Buy milk, eggs"
        assert todo["due"] == "20260601"
        assert todo["priority"] == 1
        assert todo["etag"] == '"t1"'
        assert (
            todo["url"] == "https://caldav.icloud.com/123456789/calendars/tasks/t1.ics"
        )
        call = session.request.call_args
        assert call.args == ("REPORT", TASKS_URL)
        assert '<c:comp-filter name="VTODO"/>' in call.kwargs["data"].decode("utf-8")

    def test_include_completed(self):
        session = fake_session([FakeResponse(207, text=TODOS_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_todos",
            {"calendar_url": TASKS_URL, "include_completed": True},
            _credentials(),
        )
        assert [t["status"] for t in result["todos"]] == ["NEEDS-ACTION", "COMPLETED"]


class TestCreateTodo:
    def test_puts_vtodo(self):
        session = fake_session([FakeResponse(201, text="", headers={"ETag": '"n"'})])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.create_todo",
            {
                "calendar_url": TASKS_URL,
                "uid": "task-1",
                "summary": "Call mom; today",
                "due": "2026-06-01T09:00:00+02:00",
                "priority": 5,
            },
            _credentials(),
        )
        assert result == {
            "url": f"{TASKS_URL}task-1.ics",
            "uid": "task-1",
            "etag": '"n"',
        }
        call = session.request.call_args
        assert call.args == ("PUT", f"{TASKS_URL}task-1.ics")
        assert call.kwargs["headers"]["If-None-Match"] == "*"
        body = call.kwargs["data"].decode("utf-8")
        assert "BEGIN:VTODO\r\n" in body
        assert "SUMMARY:Call mom\\; today\r\n" in body
        assert "DUE:20260601T070000Z\r\n" in body
        assert "PRIORITY:5\r\n" in body
        assert "STATUS:NEEDS-ACTION\r\n" in body

    def test_ignores_completed_on_create(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _bind(session)
        adapter.execute(
            "apple_calendar.create_todo",
            {"calendar_url": TASKS_URL, "summary": "x", "completed": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "STATUS:NEEDS-ACTION\r\n" in body
        assert "COMPLETED" not in body
        assert "PERCENT-COMPLETE" not in body

    def test_rejects_bad_priority(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.create_todo",
                {"calendar_url": TASKS_URL, "summary": "x", "priority": 12},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


EXISTING_TODO = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VTODO\r\nUID:t1@constellation\r\n"
    "SUMMARY:Buy milk\r\nX-APPLE-SORT-ORDER:12\r\nDUE;VALUE=DATE:20260601\r\n"
    "STATUS:NEEDS-ACTION\r\nBEGIN:VALARM\r\nTRIGGER:-PT15M\r\nACTION:DISPLAY\r\n"
    "STATUS:IGNORED-BY-TEST\r\nEND:VALARM\r\nEND:VTODO\r\nEND:VCALENDAR\r\n"
)


class TestUpdateTodo:
    def test_complete_keeps_other_properties(self):
        session = fake_session(
            [
                FakeResponse(200, text=EXISTING_TODO, headers={"ETag": '"old"'}),
                FakeResponse(204, text="", headers={"ETag": '"new"'}),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.update_todo",
            {"todo_url": f"{TASKS_URL}t1.ics", "completed": True, "due": ""},
            _credentials(),
        )
        assert result["etag"] == '"new"'
        assert result["todo"]["status"] == "COMPLETED"
        assert result["todo"]["percent_complete"] == 100
        put = session.request.call_args_list[1]
        assert put.args == ("PUT", f"{TASKS_URL}t1.ics")
        assert put.kwargs["headers"]["If-Match"] == '"old"'
        body = put.kwargs["data"].decode("utf-8")
        assert "STATUS:COMPLETED\r\n" in body
        assert "STATUS:NEEDS-ACTION" not in body
        assert "DUE" not in body
        assert "X-APPLE-SORT-ORDER:12\r\n" in body
        assert "TRIGGER:-PT15M\r\n" in body
        assert "STATUS:IGNORED-BY-TEST\r\n" in body
        assert body.index("COMPLETED:") < body.index("BEGIN:VALARM")

    def test_requires_a_change(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.update_todo",
                {"todo_url": f"{TASKS_URL}t1.ics"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteTodo:
    def test_delete(self):
        session = fake_session(
            [
                FakeResponse(200, text=EXISTING_TODO, headers={"ETag": '"t0"'}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.delete_todo",
            {"todo_url": f"{TASKS_URL}t1.ics", "etag": '"t1"'},
            _credentials(),
        )
        assert result == {"deleted": True, "url": f"{TASKS_URL}t1.ics"}
        get, delete = session.request.call_args_list
        assert get.args == ("GET", f"{TASKS_URL}t1.ics")
        assert delete.args == ("DELETE", f"{TASKS_URL}t1.ics")
        assert delete.kwargs["headers"]["If-Match"] == '"t1"'

    def test_uses_fetched_etag(self):
        session = fake_session(
            [
                FakeResponse(200, text=EXISTING_TODO, headers={"ETag": '"t0"'}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _bind(session)
        adapter.execute(
            "apple_calendar.delete_todo",
            {"todo_url": f"{TASKS_URL}t1.ics"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["headers"]["If-Match"] == '"t0"'

    def test_refuses_collection_url(self):
        session = fake_session([])
        adapter = _bind(session)
        for url in (CAL_URL, HOME_SET):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "apple_calendar.delete_todo", {"todo_url": url}, _credentials()
                )
            assert exc.value.code == BAD_REQUEST
        assert session.request.call_args_list == []

    def test_refuses_event(self):
        session = fake_session([FakeResponse(200, text=IMPORT_ICS)])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.delete_todo",
                {"todo_url": f"{CAL_URL}evt-1.ics"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1


class TestFolding:
    def test_long_lines_are_folded_and_unfold_back(self):
        from adapter import _fold_line, _unfold_lines

        line = "SUMMARY:" + "x" * 200
        folded = _fold_line(line)
        assert all(len(part.encode()) <= 75 for part in folded.split("\r\n"))
        assert _unfold_lines(folded) == [line]


INBOX_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <response>
    <href>/123456789/calendars/inbox/</href>
    <propstat><prop><getetag>"inbox"</getetag></prop><status>HTTP/1.1 200 OK</status></propstat>
  </response>
  <response>
    <href>/123456789/calendars/inbox/msg-1.ics</href>
    <propstat>
      <prop>
        <getetag>"m1"</getetag>
        <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
METHOD:REQUEST
BEGIN:VEVENT
UID:party@example.com
SUMMARY:Launch party
DTSTART:20260601T180000Z
DTEND:20260601T210000Z
ORGANIZER;CN=Boss:mailto:Boss@Example.com
ATTENDEE;PARTSTAT=NEEDS-ACTION:mailto:user@example.com
END:VEVENT
END:VCALENDAR</c:calendar-data>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""


class TestListInbox:
    def test_lists_itip_messages(self):
        session = fake_session([FakeResponse(207, text=INBOX_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_inbox",
            {"schedule_inbox_url": INBOX_URL},
            _credentials(),
        )
        assert len(result["items"]) == 1
        item = result["items"][0]
        assert item["method"] == "REQUEST"
        assert item["component"] == "VEVENT"
        assert item["summary"] == "Launch party"
        assert item["organizer"] == "boss@example.com"
        assert (
            item["url"]
            == "https://caldav.icloud.com/123456789/calendars/inbox/msg-1.ics"
        )
        call = session.request.call_args
        assert call.args == ("REPORT", INBOX_URL)
        assert '<c:comp-filter name="VCALENDAR"/>' in call.kwargs["data"].decode(
            "utf-8"
        )

    def test_discovers_inbox(self):
        session = fake_session(
            _principal_responses() + [FakeResponse(207, text=INBOX_XML)]
        )
        adapter = _bind(session)
        result = adapter.execute("apple_calendar.list_inbox", {}, _credentials())
        assert result["schedule_inbox_url"] == INBOX_URL
        assert session.request.call_args.args == ("REPORT", INBOX_URL)


class TestDeleteInboxItem:
    def test_delete(self):
        session = fake_session(_principal_responses() + [FakeResponse(204, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.delete_inbox_item",
            {"item_url": f"{INBOX_URL}msg-1.ics"},
            _credentials(),
        )
        assert result == {"deleted": True, "url": f"{INBOX_URL}msg-1.ics"}
        assert session.request.call_args.args == ("DELETE", f"{INBOX_URL}msg-1.ics")

    def test_refuses_collection_url(self):
        session = fake_session([])
        adapter = _bind(session)
        for url in (HOME_SET, INBOX_URL):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "apple_calendar.delete_inbox_item",
                    {"item_url": url},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST
        assert session.request.call_args_list == []

    def test_refuses_item_outside_inbox(self):
        session = fake_session(_principal_responses())
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.delete_inbox_item",
                {"item_url": f"{CAL_URL}evt-1.ics"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert all(c.args[0] == "PROPFIND" for c in session.request.call_args_list)


INVITE_ICS = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:party@example.com\r\n"
    "DTSTART;TZID=Europe/Copenhagen:20260601T180000\r\nRRULE:FREQ=WEEKLY\r\n"
    "ORGANIZER:mailto:boss@example.com\r\n"
    'ATTENDEE;CN="Doe; Jane";PARTSTAT=NEEDS-ACTION;RSVP=TRUE:mailto:User@Example.com\r\n'
    "ATTENDEE;PARTSTAT=ACCEPTED:mailto:other@example.com\r\n"
    "BEGIN:VALARM\r\nACTION:EMAIL\r\nATTENDEE:mailto:user@example.com\r\nEND:VALARM\r\n"
    "END:VEVENT\r\nEND:VCALENDAR\r\n"
)


class TestRespondToInvitation:
    def test_sets_partstat_with_explicit_address(self):
        session = fake_session(
            _principal_responses()
            + [
                FakeResponse(200, text=INVITE_ICS, headers={"ETag": '"v1"'}),
                FakeResponse(204, text="", headers={"ETag": '"v2"'}),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.respond_to_invitation",
            {
                "event_url": f"{CAL_URL}party.ics",
                "response": "ACCEPTED",
                "attendee_email": "user@example.com",
            },
            _credentials(),
        )
        assert result["attendee"] == "user@example.com"
        assert result["etag"] == '"v2"'
        put = session.request.call_args_list[3]
        assert put.args == ("PUT", f"{CAL_URL}party.ics")
        assert put.kwargs["headers"]["If-Match"] == '"v1"'
        body = put.kwargs["data"].decode("utf-8")
        assert (
            'ATTENDEE;CN="Doe; Jane";PARTSTAT=ACCEPTED:mailto:User@Example.com' in body
        )
        assert "RSVP" not in body
        assert "ATTENDEE;PARTSTAT=ACCEPTED:mailto:other@example.com" in body
        assert "RRULE:FREQ=WEEKLY" in body
        assert "DTSTART;TZID=Europe/Copenhagen:20260601T180000" in body
        assert "ATTENDEE:mailto:user@example.com\r\nEND:VALARM" in body

    def test_uses_principal_addresses(self):
        session = fake_session(
            _principal_responses()
            + [
                FakeResponse(200, text=INVITE_ICS, headers={"ETag": '"v1"'}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.respond_to_invitation",
            {"event_url": f"{CAL_URL}party.ics", "response": "DECLINED"},
            _credentials(),
        )
        assert result["response"] == "DECLINED"
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "PARTSTAT=DECLINED:mailto:User@Example.com" in body

    def test_not_an_attendee(self):
        no_user = INVITE_ICS.replace("mailto:User@Example.com", "mailto:x@example.com")
        session = fake_session(
            _principal_responses() + [FakeResponse(200, text=no_user)]
        )
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.respond_to_invitation",
                {"event_url": f"{CAL_URL}party.ics", "response": "ACCEPTED"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 3

    def test_refuses_someone_elses_address(self):
        session = fake_session(_principal_responses())
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.respond_to_invitation",
                {
                    "event_url": f"{CAL_URL}party.ics",
                    "response": "DECLINED",
                    "attendee_email": "other@example.com",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert all(c.args[0] == "PROPFIND" for c in session.request.call_args_list)


SCHEDULE_RESPONSE_XML = """<?xml version="1.0" encoding="utf-8"?>
<c:schedule-response xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <c:response>
    <c:recipient><d:href>mailto:alice@example.com</d:href></c:recipient>
    <c:request-status>2.0;Success</c:request-status>
    <c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
METHOD:REPLY
BEGIN:VFREEBUSY
FREEBUSY:20260601T090000Z/20260601T100000Z
END:VFREEBUSY
END:VCALENDAR</c:calendar-data>
  </c:response>
  <c:response>
    <c:recipient><d:href>mailto:nobody@example.com</d:href></c:recipient>
    <c:request-status>3.7;Invalid calendar user</c:request-status>
  </c:response>
</c:schedule-response>"""


class TestQueryAttendeeFreebusy:
    def test_posts_vfreebusy_to_outbox(self):
        session = fake_session([FakeResponse(200, text=SCHEDULE_RESPONSE_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.query_attendee_freebusy",
            {
                "attendees": ["alice@example.com", "nobody@example.com"],
                "time_min": "2026-06-01T00:00:00Z",
                "time_max": "2026-06-02T00:00:00Z",
                "organizer": "user@example.com",
                "schedule_outbox_url": OUTBOX_URL,
            },
            _credentials(),
        )
        alice, nobody = result["attendees"]
        assert alice["attendee"] == "alice@example.com"
        assert alice["busy"] == [
            {"start": "20260601T090000Z", "end": "20260601T100000Z"}
        ]
        assert nobody["request_status"].startswith("3.7")
        assert nobody["busy"] == []
        call = session.request.call_args
        assert call.args == ("POST", OUTBOX_URL)
        assert "method=REQUEST" in call.kwargs["headers"]["Content-Type"]
        body = call.kwargs["data"].decode("utf-8")
        assert "METHOD:REQUEST\r\n" in body
        assert "ORGANIZER:mailto:user@example.com\r\n" in body
        assert "ATTENDEE:mailto:alice@example.com\r\n" in body
        assert "DTSTART:20260601T000000Z\r\n" in body

    def test_discovers_outbox_and_organizer(self):
        session = fake_session(
            _principal_responses() + [FakeResponse(200, text=SCHEDULE_RESPONSE_XML)]
        )
        adapter = _bind(session)
        adapter.execute(
            "apple_calendar.query_attendee_freebusy",
            {
                "attendees": ["alice@example.com"],
                "time_min": "2026-06-01T00:00:00Z",
                "time_max": "2026-06-02T00:00:00Z",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", OUTBOX_URL)
        assert "ORGANIZER:mailto:user@example.com" in call.kwargs["data"].decode(
            "utf-8"
        )

    def test_rejects_header_injection_in_address(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.query_attendee_freebusy",
                {
                    "attendees": ["a@example.com\r\nATTENDEE:mailto:b@example.com"],
                    "time_min": "2026-06-01T00:00:00Z",
                    "time_max": "2026-06-02T00:00:00Z",
                    "organizer": "user@example.com",
                    "schedule_outbox_url": OUTBOX_URL,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


SHARED_CAL_URL = "https://p01-caldav.icloud.com/123456789/calendars/work/"

SHARED_LIST_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"
             xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{work}</href>
    <propstat>
      <prop>
        <displayname>Work</displayname>
        <resourcetype><collection/><c:calendar/><cs:shared-owner/></resourcetype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{cal}</href>
    <propstat>
      <prop>
        <displayname>Team</displayname>
        <resourcetype><collection/><c:calendar/><cs:shared/></resourcetype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(work=SHARED_CAL_URL, cal=CAL_URL)

SHARES_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{work}</href>
    <propstat>
      <prop>
        <cs:invite>
          <cs:organizer>
            <href>mailto:User@Example.com</href>
            <cs:common-name>Jane Appleseed</cs:common-name>
          </cs:organizer>
          <cs:user>
            <href>mailto:alice@example.com</href>
            <cs:common-name>Alice</cs:common-name>
            <cs:invite-accepted/>
            <cs:access><cs:read-write/></cs:access>
          </cs:user>
          <cs:user>
            <href>mailto:bob@example.com</href>
            <cs:invite-noresponse/>
            <cs:access><cs:read/></cs:access>
            <cs:summary>Work calendar</cs:summary>
          </cs:user>
        </cs:invite>
        <cs:allowed-sharing-modes><cs:can-be-shared/><cs:can-be-published/></cs:allowed-sharing-modes>
        <cs:publish-url><href>webcal://p01-caldav.icloud.com/published/2/abc</href></cs:publish-url>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(work=SHARED_CAL_URL)


class TestSharingRole:
    def test_list_calendars_reports_sharing_role(self):
        session = fake_session([FakeResponse(207, text=SHARED_LIST_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_calendars",
            {"calendar_home_set": HOME_SET},
            _credentials(),
        )
        roles = {c["display_name"]: c["sharing"] for c in result["calendars"]}
        assert roles == {"Work": "owner", "Team": "sharee"}


class TestListCalendarShares:
    def test_parses_invite_property(self):
        session = fake_session([FakeResponse(207, text=SHARES_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_calendar_shares",
            {"calendar_url": SHARED_CAL_URL},
            _credentials(),
        )
        assert result["organizer"] == {
            "href": "mailto:User@Example.com",
            "email": "user@example.com",
            "name": "Jane Appleseed",
        }
        alice, bob = result["sharees"]
        assert alice["email"] == "alice@example.com"
        assert alice["status"] == "accepted"
        assert alice["access"] == "read-write"
        assert bob["status"] == "no_response"
        assert bob["access"] == "read"
        assert bob["summary"] == "Work calendar"
        assert result["allowed_sharing_modes"] == ["can-be-shared", "can-be-published"]
        assert result["publish_url"].startswith("webcal://")
        call = session.request.call_args
        assert call.args == ("PROPFIND", SHARED_CAL_URL)
        assert call.kwargs["headers"]["Depth"] == "0"
        assert "<cs:invite/>" in call.kwargs["data"].decode("utf-8")

    def test_unshared_calendar(self):
        empty = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:"><response><href>/x/</href>
<propstat><prop/><status>HTTP/1.1 200 OK</status></propstat></response></multistatus>"""
        adapter = _bind(fake_session([FakeResponse(207, text=empty)]))
        result = adapter.execute(
            "apple_calendar.list_calendar_shares",
            {"calendar_url": SHARED_CAL_URL},
            _credentials(),
        )
        assert result["sharees"] == []
        assert result["organizer"] is None
        assert result["publish_url"] is None


SHARE_PARTIAL_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:">
  <response>
    <href>mailto:nobody@x.com</href>
    <status>HTTP/1.1 403 Forbidden</status>
  </response>
  <response>
    <href>mailto:alice@example.com</href>
    <status>HTTP/1.1 200 OK</status>
  </response>
</multistatus>"""


class TestShareCalendar:
    def test_posts_share_set(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.share_calendar",
            {
                "calendar_url": SHARED_CAL_URL,
                "sharees": [
                    {"email": "Alice@Example.com", "access": "read-write"},
                    {"email": "bob@example.com", "name": "Bob <B&B>"},
                ],
                "summary": "Work & play",
            },
            _credentials(),
        )
        assert result["shared"] == [
            {"email": "alice@example.com", "access": "read-write"},
            {"email": "bob@example.com", "access": "read"},
        ]
        call = session.request.call_args
        assert call.args == ("POST", SHARED_CAL_URL)
        assert call.kwargs["headers"]["Content-Type"].startswith("application/xml")
        body = call.kwargs["data"].decode("utf-8")
        assert "<cs:share " in body
        assert (
            "<cs:set><d:href>mailto:alice@example.com</d:href>"
            "<cs:summary>Work &amp; play</cs:summary><cs:read-write/></cs:set>"
        ) in body
        assert "<cs:common-name>Bob &lt;B&amp;B&gt;</cs:common-name>" in body
        assert "<cs:read/></cs:set>" in body

    def test_rejects_bad_access_and_address(self):
        adapter = _bind(fake_session([]))
        for sharee in (
            {"email": "a@example.com", "access": "admin"},
            {"email": "a@example.com</d:href><cs:read-write/>"},
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "apple_calendar.share_calendar",
                    {"calendar_url": SHARED_CAL_URL, "sharees": [sharee]},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST

    def test_partial_failure_reports_refused_sharees(self):
        session = fake_session([FakeResponse(207, text=SHARE_PARTIAL_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.share_calendar",
            {
                "calendar_url": SHARED_CAL_URL,
                "sharees": [{"email": "alice@example.com"}, {"email": "nobody@x.com"}],
            },
            _credentials(),
        )
        assert result["shared"] == [{"email": "alice@example.com", "access": "read"}]
        assert result["failed"] == [{"email": "nobody@x.com", "status": 403}]

    def test_all_refused_raises(self):
        session = fake_session([FakeResponse(207, text=SHARE_PARTIAL_XML)])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.share_calendar",
                {
                    "calendar_url": SHARED_CAL_URL,
                    "sharees": [{"email": "nobody@x.com"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "nobody@x.com (403)" in exc.value.message

    def test_post_is_not_retried(self):
        session = fake_session([FakeResponse(503, text=""), FakeResponse(200, text="")])
        adapter = _bind(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "apple_calendar.share_calendar",
                {"calendar_url": SHARED_CAL_URL, "sharees": [{"email": "a@x.com"}]},
                _credentials(),
            )
        assert len(session.request.call_args_list) == 1

    def test_upstream_forbidden(self):
        adapter = _bind(fake_session([FakeResponse(403, text="")]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.share_calendar",
                {
                    "calendar_url": SHARED_CAL_URL,
                    "sharees": [{"email": "a@example.com"}],
                },
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN


class TestUnshareCalendar:
    def test_posts_share_remove(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.unshare_calendar",
            {"calendar_url": SHARED_CAL_URL, "emails": ["mailto:Bob@example.com"]},
            _credentials(),
        )
        assert result["removed"] == ["bob@example.com"]
        assert result["failed"] == []
        call = session.request.call_args
        assert call.args == ("POST", SHARED_CAL_URL)
        body = call.kwargs["data"].decode("utf-8")
        assert "<cs:remove><d:href>mailto:bob@example.com</d:href></cs:remove>" in body
        assert "<cs:set>" not in body

    def test_partial_failure(self):
        session = fake_session([FakeResponse(207, text=SHARE_PARTIAL_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.unshare_calendar",
            {
                "calendar_url": SHARED_CAL_URL,
                "emails": ["alice@example.com", "nobody@x.com"],
            },
            _credentials(),
        )
        assert result["removed"] == ["alice@example.com"]
        assert result["failed"] == [{"email": "nobody@x.com", "status": 403}]

    def test_empty_list(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.unshare_calendar",
                {"calendar_url": SHARED_CAL_URL, "emails": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


PUBLISH_URL_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{work}</href>
    <propstat>
      <prop><cs:publish-url><href>webcal://p01-caldav.icloud.com/published/2/abc</href></cs:publish-url></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(work=SHARED_CAL_URL)


class TestPublishCalendar:
    def test_publish_then_reads_url(self):
        session = fake_session(
            [FakeResponse(200, text=""), FakeResponse(207, text=PUBLISH_URL_XML)]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.publish_calendar",
            {"calendar_url": SHARED_CAL_URL},
            _credentials(),
        )
        assert result == {
            "url": SHARED_CAL_URL,
            "published": True,
            "publish_url": "webcal://p01-caldav.icloud.com/published/2/abc",
        }
        post, propfind = session.request.call_args_list
        assert post.args == ("POST", SHARED_CAL_URL)
        assert "<cs:publish-calendar " in post.kwargs["data"].decode("utf-8")
        assert propfind.args == ("PROPFIND", SHARED_CAL_URL)
        assert "<cs:publish-url/>" in propfind.kwargs["data"].decode("utf-8")

    def test_unpublish(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.unpublish_calendar",
            {"calendar_url": SHARED_CAL_URL},
            _credentials(),
        )
        assert result == {"url": SHARED_CAL_URL, "published": False}
        call = session.request.call_args
        assert call.args == ("POST", SHARED_CAL_URL)
        assert "<cs:unpublish-calendar " in call.kwargs["data"].decode("utf-8")


NOTIFY_ITEM = f"{NOTIFY_URL}invite-1.xml"
NOTIFY_REPLY_ITEM = f"{NOTIFY_URL}reply-1.xml"

NOTIFICATIONS_PROPFIND_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>/123456789/calendars/notification/</href>
    <propstat><prop><resourcetype><collection/></resourcetype></prop>
    <status>HTTP/1.1 200 OK</status></propstat>
  </response>
  <response>
    <href>/123456789/calendars/notification/invite-1.xml</href>
    <propstat>
      <prop>
        <getetag>"n1"</getetag>
        <cs:notificationtype><cs:invite-notification shared-type="calendar"/></cs:notificationtype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>/123456789/calendars/notification/reply-1.xml</href>
    <propstat>
      <prop>
        <getetag>"n2"</getetag>
        <cs:notificationtype><cs:invite-reply/></cs:notificationtype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""

INVITE_NOTIFICATION_XML = """<?xml version="1.0" encoding="utf-8"?>
<cs:notification xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <cs:dtstamp>20261020T120000Z</cs:dtstamp>
  <cs:invite-notification shared-type="calendar">
    <cs:uid>inv-42</cs:uid>
    <d:href>mailto:user@example.com</d:href>
    <cs:invite-noresponse/>
    <cs:hosturl><d:href>/999/calendars/family/</d:href></cs:hosturl>
    <cs:organizer>
      <d:href>mailto:mom@example.com</d:href>
      <cs:common-name>Mom</cs:common-name>
    </cs:organizer>
    <cs:access><cs:read-write/></cs:access>
    <cs:summary>Family &amp; friends</cs:summary>
  </cs:invite-notification>
</cs:notification>"""

REPLY_NOTIFICATION_XML = """<?xml version="1.0" encoding="utf-8"?>
<cs:notification xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <cs:dtstamp>20261021T080000Z</cs:dtstamp>
  <cs:invite-reply>
    <d:href>mailto:alice@example.com</d:href>
    <cs:invite-accepted/>
    <cs:hosturl><d:href>/123456789/calendars/work/</d:href></cs:hosturl>
    <cs:in-reply-to>inv-7</cs:in-reply-to>
  </cs:invite-reply>
</cs:notification>"""


class TestListNotifications:
    def test_lists_and_fetches_items(self):
        session = fake_session(
            [
                FakeResponse(207, text=NOTIFICATIONS_PROPFIND_XML),
                FakeResponse(200, text=INVITE_NOTIFICATION_XML),
                FakeResponse(200, text=REPLY_NOTIFICATION_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_notifications",
            {"notification_url": NOTIFY_URL},
            _credentials(),
        )
        invite, reply = result["notifications"]
        assert invite["url"] == NOTIFY_ITEM
        assert invite["etag"] == '"n1"'
        assert invite["type"] == "invite-notification"
        assert invite["invite_uid"] == "inv-42"
        assert invite["status"] == "no_response"
        assert invite["access"] == "read-write"
        assert invite["host_url"] == "/999/calendars/family/"
        assert invite["summary"] == "Family & friends"
        assert invite["organizer"]["email"] == "mom@example.com"
        assert invite["shared_type"] == "calendar"
        assert reply["type"] == "invite-reply"
        assert reply["status"] == "accepted"
        assert reply["invite_uid"] == "inv-7"
        assert reply["recipient"] == "mailto:alice@example.com"
        assert result["truncated"] is False
        propfind, get1, get2 = session.request.call_args_list
        assert propfind.args == ("PROPFIND", NOTIFY_URL)
        assert propfind.kwargs["headers"]["Depth"] == "1"
        assert get1.args == ("GET", NOTIFY_ITEM)
        assert get2.args == ("GET", NOTIFY_REPLY_ITEM)

    def test_discovers_collection_and_limits(self):
        session = fake_session(
            _principal_responses()
            + [
                FakeResponse(207, text=NOTIFICATIONS_PROPFIND_XML),
                FakeResponse(200, text=INVITE_NOTIFICATION_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.list_notifications", {"limit": 1}, _credentials()
        )
        assert result["notification_url"] == NOTIFY_URL
        assert len(result["notifications"]) == 1
        assert result["truncated"] is True
        assert len(session.request.call_args_list) == 4

    def test_rejects_bad_limit(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.list_notifications",
                {"notification_url": NOTIFY_URL, "limit": 500},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


SHARED_AS_XML = """<?xml version="1.0" encoding="utf-8"?>
<cs:shared-as xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <d:href>/123456789/calendars/family-shared/</d:href>
</cs:shared-as>"""


class TestReplyShareInvite:
    def test_accepts_invite(self):
        session = fake_session(
            [
                FakeResponse(200, text=INVITE_NOTIFICATION_XML),
                FakeResponse(200, text=SHARED_AS_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.reply_share_invite",
            {
                "notification_item_url": NOTIFY_ITEM,
                "response": "accepted",
                "calendar_home_set": HOME_SET,
            },
            _credentials(),
        )
        assert result["shared_as_url"] == (
            "https://p01-caldav.icloud.com/123456789/calendars/family-shared/"
        )
        assert result["host_url"] == "/999/calendars/family/"
        get, post = session.request.call_args_list
        assert get.args == ("GET", NOTIFY_ITEM)
        assert post.args == ("POST", HOME_SET)
        body = post.kwargs["data"].decode("utf-8")
        assert "<cs:invite-reply " in body
        assert (
            "<cs:invite-reply "
            'xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">'
            "<d:href>mailto:user@example.com</d:href>"
        ) in body
        assert "mom@example.com" not in body
        assert "<cs:invite-accepted/>" in body
        assert (
            "<cs:hosturl><d:href>/999/calendars/family/</d:href></cs:hosturl>" in body
        )
        assert "<cs:in-reply-to>inv-42</cs:in-reply-to>" in body
        assert "<cs:summary>Family &amp; friends</cs:summary>" in body

    def test_declines_with_empty_response(self):
        session = fake_session(
            [
                FakeResponse(200, text=INVITE_NOTIFICATION_XML),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.reply_share_invite",
            {
                "notification_item_url": NOTIFY_ITEM,
                "response": "declined",
                "calendar_home_set": HOME_SET,
                "summary": "Fam",
            },
            _credentials(),
        )
        assert result["shared_as_url"] is None
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "<cs:invite-declined/>" in body
        assert "<cs:summary>Fam</cs:summary>" in body

    def test_refuses_non_invite_notification(self):
        session = fake_session([FakeResponse(200, text=REPLY_NOTIFICATION_XML)])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.reply_share_invite",
                {
                    "notification_item_url": NOTIFY_REPLY_ITEM,
                    "response": "accepted",
                    "calendar_home_set": HOME_SET,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1


class TestDeleteNotification:
    def test_deletes_with_etag(self):
        session = fake_session(_principal_responses() + [FakeResponse(204, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_calendar.delete_notification",
            {"notification_item_url": NOTIFY_ITEM, "etag": '"n1"'},
            _credentials(),
        )
        assert result == {"deleted": True, "url": NOTIFY_ITEM}
        call = session.request.call_args
        assert call.args == ("DELETE", NOTIFY_ITEM)
        assert call.kwargs["headers"]["If-Match"] == '"n1"'

    def test_refuses_collection_and_outside_items(self):
        session = fake_session(_principal_responses())
        adapter = _bind(session)
        for url in (CAL_URL, NOTIFY_URL, f"{CAL_URL}evt-1.ics"):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "apple_calendar.delete_notification",
                    {"notification_item_url": url},
                    _credentials(),
                )
            assert exc.value.code == BAD_REQUEST
        assert all(c.args[0] == "PROPFIND" for c in session.request.call_args_list)

    def test_refuses_foreign_host(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_calendar.delete_notification",
                {"notification_item_url": "https://evil.example.com/n.xml"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        adapter = AppleCalendarAdapter()
        scoped = {c for opt in _SCOPE_OPTIONS for c in opt["capabilities"]}
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in scoped, cid
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cid, {}, {})
            assert "unknown capability" not in str(exc.value), cid

    def test_only_lookups_are_reads(self):
        from capabilities import CAPABILITIES

        read_only = {
            "apple_calendar.list_calendars",
            "apple_calendar.list_events",
            "apple_calendar.get_event",
            "apple_calendar.sync_events",
            "apple_calendar.multiget_events",
            "apple_calendar.freebusy_query",
            "apple_calendar.get_principal",
            "apple_calendar.get_calendar",
            "apple_calendar.search_events",
            "apple_calendar.list_todos",
            "apple_calendar.list_inbox",
            "apple_calendar.query_attendee_freebusy",
            "apple_calendar.list_calendar_shares",
            "apple_calendar.list_notifications",
        }
        for cap in CAPABILITIES:
            expected = cap["capability_id"] not in read_only
            assert (cap["effect"] != "read") is expected, cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, schema in cap["parameter_schema"]["properties"].items():
                desc = schema.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc
