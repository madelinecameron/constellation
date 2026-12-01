"""Tests for the Outlook Calendar (Microsoft Graph) adapter."""

import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    OAuth2Client,
    OAuth2Token,
)
from constellation_connector.microsoft_graph import GRAPH_BASE, GraphClient
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import OutlookCalendarAdapter


def _build_graph(session, timezone=None) -> GraphClient:
    token = OAuth2Token(access_token="tkn", expires_at=time.time() + 3600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http, timezone=timezone)


def _adapter_with(session, **kw) -> OutlookCalendarAdapter:
    adapter = OutlookCalendarAdapter(client_id="cid", client_secret="csec", **kw)
    adapter._graph_client_factory = lambda **kw: _build_graph(
        session, timezone=kw.get("timezone")
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "tkn", "token_type": "Bearer", "expires_in": 3600}


# ---- list_calendars ---------------------------------------------------------


class TestListCalendars:
    def test_returns_calendars(self):
        body = load_fixture(__file__, "list_calendars.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_calendar.list_calendars", {}, _credentials())
        assert len(result["calendars"]) == 2
        assert result["calendars"][0]["is_default"] is True
        assert result["calendars"][0]["owner"] == "mads@example.com"


# ---- list_events ------------------------------------------------------------


class TestListEvents:
    def test_returns_stripped_events(self):
        body = load_fixture(__file__, "list_events.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_calendar.list_events", {}, _credentials())
        assert len(result["events"]) == 2
        first = result["events"][0]
        assert first["subject"] == "Team standup"
        assert first["organizer"] == {"name": "Alice", "email": "alice@example.com"}
        assert first["location"] == "Conf Room 4"
        assert first["attendees"][0]["status"] == "accepted"

    def test_default_path_no_calendar_id(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook_calendar.list_events", {}, _credentials())
        url = session.request.call_args.args[1]
        assert url.endswith("/me/events") or "/me/events?" in url

    def test_calendar_id_path(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.list_events",
            {"calendar_id": "cal42"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/calendars/cal42/events" in url

    def test_timezone_added_to_prefer(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.list_events",
            {"timezone": "Europe/Copenhagen"},
            _credentials(),
        )
        prefer = session.request.call_args.kwargs["headers"]["Prefer"]
        assert 'outlook.timezone="Europe/Copenhagen"' in prefer


# ---- calendar_view ----------------------------------------------------------


class TestCalendarView:
    def test_required_window(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook_calendar.calendar_view", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_passes_window_params(self):
        body = load_fixture(__file__, "list_events.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.calendar_view",
            {
                "start_datetime": "2026-04-23T00:00:00",
                "end_datetime": "2026-04-30T00:00:00",
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["startDateTime"] == "2026-04-23T00:00:00"
        assert params["endDateTime"] == "2026-04-30T00:00:00"


# ---- get_event --------------------------------------------------------------


class TestGetEvent:
    def test_full_payload(self):
        ev = {
            "id": "abc",
            "subject": "Lunch",
            "body": {"contentType": "text", "content": "see you there"},
            "start": {"dateTime": "2026-04-23T12:00:00.0000000", "timeZone": "UTC"},
            "end": {"dateTime": "2026-04-23T13:00:00.0000000", "timeZone": "UTC"},
            "attendees": [],
            "recurrence": None,
        }
        session = fake_session([FakeResponse(200, json_body=ev)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.get_event", {"event_id": "abc"}, _credentials()
        )
        assert result["event"]["body"]["content"] == "see you there"
        assert result["event"]["recurrence"] is None

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.get_event", {"event_id": "x"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND


# ---- create_event -----------------------------------------------------------


class TestCreateEvent:
    def test_minimal_create(self):
        created = {
            "id": "newid",
            "subject": "Sync",
            "start": {"dateTime": "2026-04-23T15:00:00.0000000", "timeZone": "UTC"},
            "end": {"dateTime": "2026-04-23T16:00:00.0000000", "timeZone": "UTC"},
            "attendees": [],
        }
        session = fake_session([FakeResponse(201, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.create_event",
            {
                "subject": "Sync",
                "start_datetime": "2026-04-23T15:00:00",
                "end_datetime": "2026-04-23T16:00:00",
                "timezone": "UTC",
            },
            _credentials(),
        )
        assert result["event"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["subject"] == "Sync"
        assert body["start"]["timeZone"] == "UTC"

    def test_attendees_str_and_dict(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "x",
                        "subject": "s",
                        "start": {},
                        "end": {},
                        "attendees": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.create_event",
            {
                "subject": "s",
                "start_datetime": "2026-01-01T00:00:00",
                "end_datetime": "2026-01-01T01:00:00",
                "attendees": [
                    "alice@example.com",
                    {"email": "bob@example.com", "type": "optional"},
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["attendees"][0]["emailAddress"]["address"] == "alice@example.com"
        assert body["attendees"][0]["type"] == "required"
        assert body["attendees"][1]["emailAddress"]["address"] == "bob@example.com"
        assert body["attendees"][1]["type"] == "optional"

    def test_missing_subject(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.create_event",
                {
                    "start_datetime": "2026-01-01T00:00:00",
                    "end_datetime": "2026-01-01T01:00:00",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- update_event -----------------------------------------------------------


class TestUpdateEvent:
    def test_partial_patch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "x",
                        "subject": "renamed",
                        "start": {},
                        "end": {},
                        "attendees": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.update_event",
            {"event_id": "x", "subject": "renamed"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"subject": "renamed"}

    def test_no_fields_supplied(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.update_event",
                {"event_id": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- delete_event -----------------------------------------------------------


class TestDeleteEvent:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.delete_event",
            {"event_id": "abc"},
            _credentials(),
        )
        assert result == {"deleted": True, "event_id": "abc"}


# ---- list_instances / forward / cancel / find_meeting_times ---------------


class TestListInstances:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "i1", "subject": "Standup"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.list_instances",
            {
                "event_id": "evt1",
                "start_datetime": "2026-04-23T00:00:00Z",
                "end_datetime": "2026-04-30T00:00:00Z",
            },
            _credentials(),
        )
        assert result["events"][0]["id"] == "i1"
        url = session.request.call_args.args[1]
        assert "/me/events/evt1/instances" in url


class TestForwardEvent:
    def test_forward(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.forward_event",
            {
                "event_id": "evt1",
                "to_recipients": ["bob@example.com"],
                "comment": "FYI",
            },
            _credentials(),
        )
        assert result == {"forwarded": True, "event_id": "evt1"}
        body = session.request.call_args.kwargs["json"]
        assert body["toRecipients"][0]["emailAddress"]["address"] == "bob@example.com"
        assert body["comment"] == "FYI"

    def test_requires_recipients(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.forward_event",
                {"event_id": "x", "to_recipients": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCancelEvent:
    def test_cancel(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.cancel_event",
            {"event_id": "evt1", "comment": "Sorry"},
            _credentials(),
        )
        assert result == {"cancelled": True, "event_id": "evt1"}
        url = session.request.call_args.args[1]
        assert "/me/events/evt1/cancel" in url


class TestFindMeetingTimes:
    def test_find(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "meetingTimeSuggestions": [
                            {"confidence": 100.0, "meetingTimeSlot": {}}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.find_meeting_times",
            {
                "attendees": ["alice@example.com"],
                "meeting_duration": "PT30M",
                "max_candidates": 5,
            },
            _credentials(),
        )
        assert len(result["meeting_time_suggestions"]) == 1
        body = session.request.call_args.kwargs["json"]
        assert body["attendees"][0]["emailAddress"]["address"] == "alice@example.com"
        assert body["meetingDuration"] == "PT30M"
        assert body["maxCandidates"] == 5

    def test_requires_attendees(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.find_meeting_times",
                {"attendees": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- respond_event ----------------------------------------------------------


class TestRespondEvent:
    @pytest.mark.parametrize(
        "response,action",
        [
            ("accept", "accept"),
            ("tentative", "tentativelyAccept"),
            ("decline", "decline"),
        ],
    )
    def test_response_to_action_mapping(self, response, action):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.respond_event",
            {"event_id": "id1", "response": response},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith(f"/me/events/id1/{action}")

    def test_invalid_response(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.respond_event",
                {"event_id": "id", "response": "maybe"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- get_schedule -----------------------------------------------------------


class TestGetSchedule:
    def test_returns_schedules(self):
        body = load_fixture(__file__, "get_schedule.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.get_schedule",
            {
                "schedules": ["alice@example.com"],
                "start_datetime": "2026-04-23T00:00:00",
                "end_datetime": "2026-04-24T00:00:00",
            },
            _credentials(),
        )
        assert len(result["schedules"]) == 1
        assert result["schedules"][0]["scheduleId"] == "alice@example.com"

    def test_empty_schedules(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.get_schedule",
                {
                    "schedules": [],
                    "start_datetime": "2026-04-23T00:00:00",
                    "end_datetime": "2026-04-24T00:00:00",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- delta_events -----------------------------------------------------------


class TestDeltaEvents:
    def test_first_call_with_window(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/calendarView/delta?$deltatoken=T1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_calendar.delta_events",
            {
                "start_datetime": "2026-04-23T00:00:00",
                "end_datetime": "2026-04-30T00:00:00",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/calendarView/delta" in url
        assert "deltatoken=T1" in result["next_delta_link"]

    def test_subsequent_call_uses_delta_link(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/calendarView/delta?$deltatoken=T2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        delta = "https://graph.microsoft.com/v1.0/me/calendarView/delta?$deltatoken=T1"
        adapter.execute(
            "outlook_calendar.delta_events",
            {"delta_link": delta},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == delta

    def test_first_call_requires_window(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook_calendar.delta_events", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_window_offset_is_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_calendar.delta_events",
            {
                "start_datetime": "2026-05-01T00:00:00+02:00",
                "end_datetime": "2026-05-02T00:00:00Z",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == (
            f"{GRAPH_BASE}/me/calendarView/delta"
            "?startDateTime=2026-05-01T00%3A00%3A00%2B02%3A00"
            "&endDateTime=2026-05-02T00%3A00%3A00Z"
        )

    def test_rejects_query_injection(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_calendar.delta_events",
                {
                    "start_datetime": "2026-05-01&$select=id",
                    "end_datetime": "2026-05-02",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- shared helpers for the extended surface -------------------------------


def _run(responses, capability, params):
    session = fake_session(responses)
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    method, url = session.request.call_args.args[:2]
    return result, method, url, session.request.call_args.kwargs


def _bad_request(capability, params):
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, params, _credentials())
    assert exc.value.code == BAD_REQUEST


G = GRAPH_BASE


# ---- path safety ------------------------------------------------------------


class TestPathSafety:
    def test_event_id_is_escaped(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"id": "x", "attendees": []})],
            "outlook_calendar.get_event",
            {"event_id": "../users/victim"},
        )
        assert url == f"{G}/me/events/..%2Fusers%2Fvictim"

    def test_dot_segment_rejected(self):
        _bad_request("outlook_calendar.get_event", {"event_id": ".."})

    def test_delta_link_off_host_rejected(self):
        _bad_request(
            "outlook_calendar.delta_events",
            {"delta_link": "https://evil.example.com/v1.0/me/calendarView/delta"},
        )

    def test_calendar_delta_link_off_host_rejected(self):
        _bad_request(
            "outlook_calendar.delta_calendars",
            {"delta_link": "https://graph.microsoft.com.evil.io/v1.0/x"},
        )

    @pytest.mark.parametrize(
        "capability,link",
        [
            (
                "outlook_calendar.delta_events",
                f"{G}/users/boss@corp.com/calendarView"
                "?startDateTime=2026-01-01&endDateTime=2027-01-01",
            ),
            ("outlook_calendar.delta_events", f"{G}/users/u1/calendarView/delta"),
            ("outlook_calendar.delta_calendars", f"{G}/groups/g1/events"),
            ("outlook_calendar.delta_calendars", f"{G}/me/calendarView/delta"),
            ("outlook_calendar.delta_shared_events", f"{G}/groups/g1/events"),
            (
                "outlook_calendar.delta_shared_events",
                f"{G}/users/%2E%2E/calendarView/delta",
            ),
            (
                "outlook_calendar.delta_events",
                f"{G}/me/calendarView/delta?$deltatoken=T&$expand=attachments",
            ),
            (
                "outlook_calendar.delta_events",
                "https://user@graph.microsoft.com/v1.0/me/calendarView/delta",
            ),
            (
                "outlook_calendar.delta_events",
                "http://graph.microsoft.com/v1.0/me/calendarView/delta",
            ),
            (
                "outlook_calendar.delta_events",
                "https://graph.microsoft.com/beta/me/calendarView/delta",
            ),
        ],
    )
    def test_on_host_delta_link_to_other_path_rejected(self, capability, link):
        _bad_request(capability, {"delta_link": link})

    def test_delta_link_path_case_insensitive(self):
        link = f"{G}/me/calendarview/delta?$deltatoken=T1&$skiptoken=S"
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": [], "@odata.deltaLink": link})],
            "outlook_calendar.delta_events",
            {"delta_link": link},
        )
        assert url == link


# ---- event extras -----------------------------------------------------------


class TestCreateEventExtras:
    def test_transaction_id_and_extras(self):
        created = {"id": "n", "subject": "s", "attendees": []}
        _, method, url, kw = _run(
            [FakeResponse(201, json_body=created)],
            "outlook_calendar.create_event",
            {
                "subject": "s",
                "start_datetime": "2026-01-01T00:00:00",
                "end_datetime": "2026-01-01T01:00:00",
                "transaction_id": "tx-123",
                "importance": "high",
                "reminder_minutes_before_start": 10,
                "is_reminder_on": True,
                "recurrence": {"pattern": {"type": "daily", "interval": 1}},
                "hide_attendees": True,
            },
        )
        assert method == "POST" and url == f"{G}/me/events"
        body = kw["json"]
        assert body["transactionId"] == "tx-123"
        assert body["importance"] == "high"
        assert body["reminderMinutesBeforeStart"] == 10
        assert body["isReminderOn"] is True
        assert body["recurrence"]["pattern"]["type"] == "daily"
        assert body["hideAttendees"] is True

    def test_update_never_sends_transaction_id(self):
        updated = {"id": "x", "subject": "s", "attendees": []}
        _, method, _, kw = _run(
            [FakeResponse(200, json_body=updated)],
            "outlook_calendar.update_event",
            {"event_id": "x", "importance": "low", "transaction_id": "t"},
        )
        assert method == "PATCH"
        assert kw["json"] == {"importance": "low"}


class TestRespondProposedTime:
    def test_decline_with_proposed_time(self):
        _, method, url, kw = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.respond_event",
            {
                "event_id": "e1",
                "response": "decline",
                "proposed_start_datetime": "2026-05-01T10:00:00",
                "proposed_end_datetime": "2026-05-01T11:00:00",
                "timezone": "UTC",
            },
        )
        assert method == "POST" and url.endswith("/me/events/e1/decline")
        assert kw["json"]["proposedNewTime"] == {
            "start": {"dateTime": "2026-05-01T10:00:00", "timeZone": "UTC"},
            "end": {"dateTime": "2026-05-01T11:00:00", "timeZone": "UTC"},
        }

    def test_accept_cannot_propose(self):
        _bad_request(
            "outlook_calendar.respond_event",
            {
                "event_id": "e1",
                "response": "accept",
                "proposed_start_datetime": "2026-05-01T10:00:00",
                "proposed_end_datetime": "2026-05-01T11:00:00",
            },
        )

    def test_proposal_needs_both_ends(self):
        _bad_request(
            "outlook_calendar.respond_event",
            {
                "event_id": "e1",
                "response": "tentative",
                "proposed_start_datetime": "2026-05-01T10:00:00",
            },
        )


class TestEventLifecycleExtras:
    def test_permanent_delete(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.permanent_delete_event",
            {"event_id": "e1"},
        )
        assert method == "POST" and url == f"{G}/me/events/e1/permanentDelete"
        assert result == {"permanently_deleted": True, "event_id": "e1"}

    def test_dismiss_reminder(self):
        result, method, url, _ = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.dismiss_reminder",
            {"event_id": "e1"},
        )
        assert method == "POST" and url == f"{G}/me/events/e1/dismissReminder"
        assert result["dismissed"] is True

    def test_snooze_reminder(self):
        _, method, url, kw = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.snooze_reminder",
            {
                "event_id": "e1",
                "new_reminder_datetime": "2026-05-01T09:55:00",
                "timezone": "Europe/Copenhagen",
            },
        )
        assert method == "POST" and url == f"{G}/me/events/e1/snoozeReminder"
        assert kw["json"] == {
            "newReminderTime": {
                "dateTime": "2026-05-01T09:55:00",
                "timeZone": "Europe/Copenhagen",
            }
        }

    def test_list_reminders(self):
        body = {
            "value": [
                {
                    "eventId": "e1",
                    "eventSubject": "Picnic",
                    "eventStartTime": {"dateTime": "2026-06-09T18:00:00"},
                    "eventEndTime": {"dateTime": "2026-06-09T19:00:00"},
                    "eventLocation": {"displayName": "Room 3"},
                    "reminderFireTime": {"dateTime": "2026-06-09T17:45:00"},
                }
            ]
        }
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=body)],
            "outlook_calendar.list_reminders",
            {
                "start_datetime": "2026-06-05T10:00:00",
                "end_datetime": "2026-06-11T11:00:00",
            },
        )
        assert method == "GET"
        assert url == (
            f"{G}/me/reminderView(startDateTime='2026-06-05T10:00:00',"
            "endDateTime='2026-06-11T11:00:00')"
        )
        assert result["reminders"][0]["event_id"] == "e1"
        assert result["reminders"][0]["location"] == "Room 3"

    def test_list_reminders_rejects_injection(self):
        _bad_request(
            "outlook_calendar.list_reminders",
            {"start_datetime": "2026-06-05')/x", "end_datetime": "2026-06-11"},
        )


# ---- calendars --------------------------------------------------------------


CAL = {
    "id": "c1",
    "name": "Work",
    "color": "lightBlue",
    "isDefaultCalendar": False,
    "canEdit": True,
    "canShare": True,
    "owner": {"address": "mads@example.com"},
}


class TestCalendarManagement:
    def test_get_default_calendar(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=CAL)], "outlook_calendar.get_calendar", {}
        )
        assert method == "GET" and url == f"{G}/me/calendar"
        assert result["calendar"]["can_share"] is True
        assert result["calendar"]["owner"] == "mads@example.com"

    def test_get_calendar_by_id(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.get_calendar",
            {"calendar_id": "c1"},
        )
        assert url == f"{G}/me/calendars/c1"

    def test_create_calendar(self):
        result, method, url, kw = _run(
            [FakeResponse(201, json_body=CAL)],
            "outlook_calendar.create_calendar",
            {"name": "Work", "color": "lightBlue"},
        )
        assert method == "POST" and url == f"{G}/me/calendars"
        assert kw["json"] == {"name": "Work", "color": "lightBlue"}
        assert result["calendar"]["id"] == "c1"

    def test_create_calendar_in_group(self):
        _, _, url, _ = _run(
            [FakeResponse(201, json_body=CAL)],
            "outlook_calendar.create_calendar",
            {"name": "Work", "calendar_group_id": "g1"},
        )
        assert url == f"{G}/me/calendarGroups/g1/calendars"

    def test_update_calendar(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.update_calendar",
            {"calendar_id": "c1", "name": "Renamed", "is_default": True},
        )
        assert method == "PATCH" and url == f"{G}/me/calendars/c1"
        assert kw["json"] == {"name": "Renamed", "isDefaultCalendar": True}

    def test_update_calendar_requires_fields(self):
        _bad_request("outlook_calendar.update_calendar", {"calendar_id": "c1"})

    def test_delete_calendar(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_calendar",
            {"calendar_id": "c1"},
        )
        assert method == "DELETE" and url == f"{G}/me/calendars/c1"
        assert result == {"deleted": True, "calendar_id": "c1"}

    def test_permanent_delete_calendar(self):
        _, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.permanent_delete_calendar",
            {"calendar_id": "c1"},
        )
        assert method == "POST" and url == f"{G}/me/calendars/c1/permanentDelete"

    def test_delta_calendars(self):
        body = {
            "value": [CAL, {"id": "c2", "@removed": {"reason": "deleted"}}],
            "@odata.deltaLink": f"{G}/me/calendars/delta?$deltatoken=T1",
        }
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=body)], "outlook_calendar.delta_calendars", {}
        )
        assert method == "GET" and url == f"{G}/me/calendars/delta"
        assert result["calendars"][0]["name"] == "Work"
        assert result["calendars"][1] == {"id": "c2", "removed": True}
        assert result["next_delta_link"].endswith("T1")

    def test_delta_calendars_resumes(self):
        link = f"{G}/me/calendars/delta?$deltatoken=T1"
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": [], "@odata.deltaLink": link})],
            "outlook_calendar.delta_calendars",
            {"delta_link": link},
        )
        assert url == link


# ---- calendar groups --------------------------------------------------------


GROUP = {"id": "g1", "name": "Other calendars", "classId": "abc"}


class TestCalendarGroups:
    def test_list(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [GROUP]})],
            "outlook_calendar.list_calendar_groups",
            {"top": 10},
        )
        assert method == "GET" and url == f"{G}/me/calendarGroups"
        assert kw["params"]["$top"] == "10"
        assert result["calendar_groups"][0] == {
            "id": "g1",
            "name": "Other calendars",
            "class_id": "abc",
        }

    def test_get(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=GROUP)],
            "outlook_calendar.get_calendar_group",
            {"calendar_group_id": "g1"},
        )
        assert url == f"{G}/me/calendarGroups/g1"

    def test_create(self):
        _, method, url, kw = _run(
            [FakeResponse(201, json_body=GROUP)],
            "outlook_calendar.create_calendar_group",
            {"name": "Other calendars"},
        )
        assert method == "POST" and url == f"{G}/me/calendarGroups"
        assert kw["json"] == {"name": "Other calendars"}

    def test_update(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=GROUP)],
            "outlook_calendar.update_calendar_group",
            {"calendar_group_id": "g1", "name": "Renamed"},
        )
        assert method == "PATCH" and url == f"{G}/me/calendarGroups/g1"
        assert kw["json"] == {"name": "Renamed"}

    def test_delete(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_calendar_group",
            {"calendar_group_id": "g1"},
        )
        assert method == "DELETE" and url == f"{G}/me/calendarGroups/g1"
        assert result["deleted"] is True

    def test_list_group_calendars(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body={"value": [CAL]})],
            "outlook_calendar.list_calendar_group_calendars",
            {"calendar_group_id": "g1"},
        )
        assert method == "GET" and url == f"{G}/me/calendarGroups/g1/calendars"
        assert result["calendars"][0]["id"] == "c1"


# ---- calendar sharing -------------------------------------------------------


PERM = {
    "id": "RGVmYXVsdA==",
    "role": "read",
    "allowedRoles": ["freeBusyRead", "read", "write"],
    "emailAddress": {"name": "Adele", "address": "adele@example.com"},
    "isInsideOrganization": True,
    "isRemovable": True,
}


class TestCalendarPermissions:
    def test_list_default_calendar(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body={"value": [PERM]})],
            "outlook_calendar.list_calendar_permissions",
            {},
        )
        assert method == "GET" and url == f"{G}/me/calendar/calendarPermissions"
        perm = result["permissions"][0]
        assert perm["email"] == {"name": "Adele", "email": "adele@example.com"}
        assert perm["allowed_roles"] == ["freeBusyRead", "read", "write"]

    def test_get_on_specific_calendar(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=PERM)],
            "outlook_calendar.get_calendar_permission",
            {"calendar_id": "c1", "permission_id": "RGVmYXVsdA=="},
        )
        assert url == f"{G}/me/calendars/c1/calendarPermissions/RGVmYXVsdA=="

    def test_create(self):
        result, method, url, kw = _run(
            [FakeResponse(201, json_body=PERM)],
            "outlook_calendar.create_calendar_permission",
            {
                "email": "adele@example.com",
                "name": "Adele",
                "role": "read",
                "is_inside_organization": True,
            },
        )
        assert method == "POST" and url == f"{G}/me/calendar/calendarPermissions"
        assert kw["json"] == {
            "emailAddress": {"address": "adele@example.com", "name": "Adele"},
            "role": "read",
            "isInsideOrganization": True,
        }
        assert result["permission"]["role"] == "read"

    def test_update_role(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body={**PERM, "role": "write"})],
            "outlook_calendar.update_calendar_permission",
            {"permission_id": "RGVmYXVsdA==", "role": "write"},
        )
        assert method == "PATCH"
        assert url == f"{G}/me/calendar/calendarPermissions/RGVmYXVsdA=="
        assert kw["json"] == {"role": "write"}

    def test_delete(self):
        result, method, _, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_calendar_permission",
            {"permission_id": "p1"},
        )
        assert method == "DELETE"
        assert result == {"deleted": True, "permission_id": "p1"}

    def test_create_requires_role(self):
        _bad_request(
            "outlook_calendar.create_calendar_permission", {"email": "a@example.com"}
        )


# ---- attachments ------------------------------------------------------------


ATT = {
    "@odata.type": "#microsoft.graph.fileAttachment",
    "id": "a1",
    "name": "agenda.pdf",
    "contentType": "application/pdf",
    "size": 1234,
    "isInline": False,
    "contentBytes": "SGVsbG8=",
}


class TestEventAttachments:
    def test_list_selects_metadata_only(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [ATT]})],
            "outlook_calendar.list_event_attachments",
            {"event_id": "e1"},
        )
        assert method == "GET" and url == f"{G}/me/events/e1/attachments"
        assert "contentBytes" not in kw["params"]["$select"]
        att = result["attachments"][0]
        assert att["kind"] == "fileAttachment"
        assert "content_base64" not in att

    def test_get_includes_content(self):
        result, _, url, _ = _run(
            [FakeResponse(200, json_body=ATT)],
            "outlook_calendar.get_event_attachment",
            {"event_id": "e1", "attachment_id": "a1"},
        )
        assert url == f"{G}/me/events/e1/attachments/a1"
        assert result["attachment"]["content_base64"] == "SGVsbG8="

    def test_add_file(self):
        _, method, url, kw = _run(
            [FakeResponse(201, json_body=ATT)],
            "outlook_calendar.add_event_attachment",
            {
                "event_id": "e1",
                "name": "agenda.pdf",
                "content_base64": "SGVsbG8=",
                "content_type": "application/pdf",
            },
        )
        assert method == "POST" and url == f"{G}/me/events/e1/attachments"
        assert kw["json"] == {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": "agenda.pdf",
            "contentBytes": "SGVsbG8=",
            "contentType": "application/pdf",
        }

    def test_add_requires_content(self):
        _bad_request(
            "outlook_calendar.add_event_attachment",
            {"event_id": "e1", "name": "Doc"},
        )

    def test_add_file_too_large(self):
        _bad_request(
            "outlook_calendar.add_event_attachment",
            {
                "event_id": "e1",
                "name": "big.bin",
                "content_base64": "A" * (4 * 1024 * 1024 + 8),
            },
        )

    def test_delete(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_event_attachment",
            {"event_id": "e1", "attachment_id": "a1"},
        )
        assert method == "DELETE" and url == f"{G}/me/events/e1/attachments/a1"
        assert result == {"deleted": True, "attachment_id": "a1"}


# ---- open extensions --------------------------------------------------------


EXT = {
    "@odata.context": "ctx",
    "@odata.type": "#microsoft.graph.openTypeExtension",
    "id": "Microsoft.OutlookServices.OpenTypeExtension.com.example.track",
    "extensionName": "com.example.track",
    "ticket": "T-1",
}


class TestEventExtensions:
    def test_create(self):
        result, method, url, kw = _run(
            [FakeResponse(201, json_body=EXT)],
            "outlook_calendar.create_event_extension",
            {
                "event_id": "e1",
                "extension_name": "com.example.track",
                "data": {"ticket": "T-1", "extensionName": "spoofed"},
            },
        )
        assert method == "POST" and url == f"{G}/me/events/e1/extensions"
        assert kw["json"] == {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": "com.example.track",
            "ticket": "T-1",
        }
        assert result["extension"]["data"] == {"ticket": "T-1"}

    def test_get(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=EXT)],
            "outlook_calendar.get_event_extension",
            {"event_id": "e1", "extension_name": "com.example.track"},
        )
        assert method == "GET"
        assert url == f"{G}/me/events/e1/extensions/com.example.track"
        assert result["extension"]["extension_name"] == "com.example.track"

    def test_update(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={**EXT, "ticket": "T-2"})],
            "outlook_calendar.update_event_extension",
            {
                "event_id": "e1",
                "extension_name": "com.example.track",
                "data": {"ticket": "T-2", "extensionName": "spoofed"},
            },
        )
        assert method == "PATCH"
        assert url == f"{G}/me/events/e1/extensions/com.example.track"
        assert kw["json"] == {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": "com.example.track",
            "ticket": "T-2",
        }
        assert result["extension"]["data"] == {"ticket": "T-2"}

    def test_update_requires_data(self):
        _bad_request(
            "outlook_calendar.update_event_extension",
            {"event_id": "e1", "extension_name": "com.example.track", "data": {}},
        )

    def test_delete(self):
        _, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_event_extension",
            {"event_id": "e1", "extension_name": "com.example.track"},
        )
        assert method == "DELETE"
        assert url == f"{G}/me/events/e1/extensions/com.example.track"


# ---- categories -------------------------------------------------------------


CATEGORY = {"id": "k1", "displayName": "Customer", "color": "preset2"}


class TestCategories:
    def test_list(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body={"value": [CATEGORY]})],
            "outlook_calendar.list_categories",
            {},
        )
        assert method == "GET" and url == f"{G}/me/outlook/masterCategories"
        assert result["categories"][0] == {
            "id": "k1",
            "display_name": "Customer",
            "color": "preset2",
        }

    def test_get(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=CATEGORY)],
            "outlook_calendar.get_category",
            {"category_id": "k1"},
        )
        assert url == f"{G}/me/outlook/masterCategories/k1"

    def test_create(self):
        _, method, _, kw = _run(
            [FakeResponse(201, json_body=CATEGORY)],
            "outlook_calendar.create_category",
            {"display_name": "Customer", "color": "preset2"},
        )
        assert method == "POST"
        assert kw["json"] == {"displayName": "Customer", "color": "preset2"}

    def test_update(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=CATEGORY)],
            "outlook_calendar.update_category",
            {"category_id": "k1", "color": "preset5"},
        )
        assert method == "PATCH" and url == f"{G}/me/outlook/masterCategories/k1"
        assert kw["json"] == {"color": "preset5"}

    def test_delete(self):
        result, method, _, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_category",
            {"category_id": "k1"},
        )
        assert method == "DELETE"
        assert result == {"deleted": True, "category_id": "k1"}


# ---- mailbox settings, time zones, profile ----------------------------------


SETTINGS = {
    "timeZone": "Romance Standard Time",
    "dateFormat": "dd-MM-yyyy",
    "timeFormat": "HH:mm",
    "language": {"locale": "da-DK"},
    "workingHours": {
        "daysOfWeek": ["monday", "tuesday"],
        "startTime": "08:00:00.0000000",
        "endTime": "16:00:00.0000000",
        "timeZone": {"name": "Romance Standard Time"},
    },
}


class TestMailboxSettings:
    def test_get(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body=SETTINGS)],
            "outlook_calendar.get_mailbox_settings",
            {},
        )
        assert method == "GET" and url == f"{G}/me/mailboxSettings"
        assert "automaticRepliesSetting" not in kw["params"]["$select"]
        ms = result["mailbox_settings"]
        assert ms["time_zone"] == "Romance Standard Time"
        assert ms["language"] == "da-DK"
        assert ms["working_hours"]["days_of_week"] == ["monday", "tuesday"]

    def test_update_working_hours(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=SETTINGS)],
            "outlook_calendar.update_mailbox_settings",
            {
                "time_zone": "Romance Standard Time",
                "working_hours": {
                    "days_of_week": ["monday"],
                    "start_time": "09:00:00.0000000",
                    "time_zone": "Romance Standard Time",
                },
            },
        )
        assert method == "PATCH" and url == f"{G}/me/mailboxSettings"
        assert kw["json"] == {
            "timeZone": "Romance Standard Time",
            "workingHours": {
                "daysOfWeek": ["monday"],
                "startTime": "09:00:00.0000000",
                "timeZone": {"name": "Romance Standard Time"},
            },
        }

    def test_update_requires_fields(self):
        _bad_request("outlook_calendar.update_mailbox_settings", {})


class TestTimeZonesAndProfile:
    def test_list_time_zones_default(self):
        body = {"value": [{"alias": "UTC", "displayName": "(UTC) Coordinated"}]}
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=body)], "outlook_calendar.list_time_zones", {}
        )
        assert method == "GET" and url == f"{G}/me/outlook/supportedTimeZones"
        assert result["time_zones"][0]["alias"] == "UTC"

    def test_list_time_zones_iana(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.list_time_zones",
            {"standard": "Iana"},
        )
        assert url == (
            f"{G}/me/outlook/supportedTimeZones("
            "TimeZoneStandard=microsoft.graph.timeZoneStandard'Iana')"
        )

    def test_list_time_zones_rejects_unknown_standard(self):
        _bad_request("outlook_calendar.list_time_zones", {"standard": "x')"})

    def test_get_me(self):
        me = {
            "id": "u1",
            "displayName": "Mads",
            "mail": None,
            "userPrincipalName": "mads@example.com",
        }
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=me)], "outlook_calendar.get_me", {}
        )
        assert method == "GET" and url == f"{G}/me"
        assert result["user"]["email"] == "mads@example.com"
        assert result["user"]["display_name"] == "Mads"

    def test_list_supported_languages(self):
        body = {"value": [{"locale": "da-DK", "displayName": "Danish (Denmark)"}]}
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=body)],
            "outlook_calendar.list_supported_languages",
            {},
        )
        assert method == "GET" and url == f"{G}/me/outlook/supportedLanguages"
        assert result["languages"] == [
            {"locale": "da-DK", "display_name": "Danish (Denmark)"}
        ]

    def test_mailbox_delegate_delivery(self):
        settings = {
            **SETTINGS,
            "delegateMeetingMessageDeliveryOptions": "sendToDelegateOnly",
        }
        result, _, _, kw = _run(
            [FakeResponse(200, json_body=settings)],
            "outlook_calendar.update_mailbox_settings",
            {"delegate_meeting_message_delivery": "sendToDelegateOnly"},
        )
        assert kw["json"] == {
            "delegateMeetingMessageDeliveryOptions": "sendToDelegateOnly"
        }
        ms = result["mailbox_settings"]
        assert ms["delegate_meeting_message_delivery"] == "sendToDelegateOnly"

    def test_mailbox_delegate_delivery_rejects_unknown(self):
        _bad_request(
            "outlook_calendar.update_mailbox_settings",
            {"delegate_meeting_message_delivery": "everyone"},
        )


# ---- shared and delegated calendars -----------------------------------------


EVENT = {
    "id": "e1",
    "subject": "Board",
    "start": {"dateTime": "2026-05-01T10:00:00", "timeZone": "UTC"},
    "end": {"dateTime": "2026-05-01T11:00:00", "timeZone": "UTC"},
    "attendees": [],
}


class TestSharedCalendars:
    def test_list_shared_calendars(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [CAL]})],
            "outlook_calendar.list_shared_calendars",
            {"user_id": "boss@example.com", "top": 10},
        )
        assert method == "GET" and url == f"{G}/users/boss%40example.com/calendars"
        assert kw["params"]["$top"] == "10"
        assert result["calendars"][0]["id"] == "c1"

    def test_list_shared_calendars_requires_user(self):
        _bad_request("outlook_calendar.list_shared_calendars", {})

    def test_user_id_is_escaped(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.list_shared_calendars",
            {"user_id": "../groups/x"},
        )
        assert url == f"{G}/users/..%2Fgroups%2Fx/calendars"

    def test_get_shared_default_calendar(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.get_shared_calendar",
            {"user_id": "u1"},
        )
        assert method == "GET" and url == f"{G}/users/u1/calendar"
        assert result["calendar"]["can_share"] is True

    def test_get_shared_calendar_by_id(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.get_shared_calendar",
            {"user_id": "u1", "calendar_id": "c9"},
        )
        assert url == f"{G}/users/u1/calendars/c9"

    def test_list_shared_events(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [EVENT], "@odata.nextLink": "n"})],
            "outlook_calendar.list_shared_events",
            {"user_id": "u1", "calendar_id": "c9", "filter": "x", "skip": 5},
        )
        assert method == "GET" and url == f"{G}/users/u1/calendars/c9/events"
        assert kw["params"]["$filter"] == "x"
        assert kw["params"]["$skip"] == "5"
        assert result["events"][0]["subject"] == "Board"
        assert result["next_link"] == "n"

    def test_shared_calendar_view_default_calendar(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [EVENT]})],
            "outlook_calendar.shared_calendar_view",
            {
                "user_id": "u1",
                "start_datetime": "2026-05-01T00:00:00",
                "end_datetime": "2026-05-02T00:00:00",
                "timezone": "Europe/Copenhagen",
            },
        )
        assert method == "GET" and url == f"{G}/users/u1/calendar/calendarView"
        assert kw["params"]["startDateTime"] == "2026-05-01T00:00:00"
        assert 'outlook.timezone="Europe/Copenhagen"' in kw["headers"]["Prefer"]

    def test_get_shared_event(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body={**EVENT, "body": {"content": "hi"}})],
            "outlook_calendar.get_shared_event",
            {"user_id": "u1", "event_id": "e1"},
        )
        assert method == "GET" and url == f"{G}/users/u1/events/e1"
        assert result["event"]["body"]["content"] == "hi"

    def test_delta_shared_events_initial(self):
        body = {"value": [EVENT], "@odata.deltaLink": f"{G}/users/u1/d?t=1"}
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=body)],
            "outlook_calendar.delta_shared_events",
            {
                "user_id": "u1",
                "start_datetime": "2026-05-01T00:00:00",
                "end_datetime": "2026-05-02T00:00:00",
            },
        )
        assert method == "GET"
        assert url == (
            f"{G}/users/u1/calendarView/delta?startDateTime=2026-05-01T00%3A00%3A00"
            "&endDateTime=2026-05-02T00%3A00%3A00"
        )
        assert result["next_delta_link"] == f"{G}/users/u1/d?t=1"

    def test_delta_shared_events_follows_link(self):
        link = f"{G}/users/u1/calendarView/delta?$deltatoken=abc"
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": [], "@odata.deltaLink": link})],
            "outlook_calendar.delta_shared_events",
            {"delta_link": link},
        )
        assert url == link

    def test_delta_shared_events_encodes_offset(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.delta_shared_events",
            {
                "user_id": "u1",
                "start_datetime": "2026-05-01T00:00:00+02:00",
                "end_datetime": "2026-05-02T00:00:00-05:00",
            },
        )
        assert "startDateTime=2026-05-01T00%3A00%3A00%2B02%3A00" in url
        assert "endDateTime=2026-05-02T00%3A00%3A00-05%3A00" in url

    def test_delta_shared_events_rejects_off_host_link(self):
        _bad_request(
            "outlook_calendar.delta_shared_events",
            {"delta_link": "https://evil.example.com/v1.0/x"},
        )

    def test_delta_shared_events_rejects_query_injection(self):
        _bad_request(
            "outlook_calendar.delta_shared_events",
            {
                "user_id": "u1",
                "start_datetime": "2026-05-01&$select=x",
                "end_datetime": "2026-05-02",
            },
        )

    def test_create_shared_event(self):
        result, method, url, kw = _run(
            [FakeResponse(201, json_body=EVENT)],
            "outlook_calendar.create_shared_event",
            {
                "user_id": "u1",
                "calendar_id": "c9",
                "subject": "Board",
                "start_datetime": "2026-05-01T10:00:00",
                "end_datetime": "2026-05-01T11:00:00",
                "transaction_id": "tx-1",
            },
        )
        assert method == "POST" and url == f"{G}/users/u1/calendars/c9/events"
        assert kw["json"]["subject"] == "Board"
        assert kw["json"]["transactionId"] == "tx-1"
        assert result["event"]["id"] == "e1"

    def test_create_shared_event_requires_subject(self):
        _bad_request(
            "outlook_calendar.create_shared_event",
            {
                "user_id": "u1",
                "start_datetime": "2026-05-01T10:00:00",
                "end_datetime": "2026-05-01T11:00:00",
            },
        )

    def test_update_shared_event(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=EVENT)],
            "outlook_calendar.update_shared_event",
            {"user_id": "u1", "event_id": "e1", "location": "Room 2"},
        )
        assert method == "PATCH" and url == f"{G}/users/u1/events/e1"
        assert kw["json"] == {"location": {"displayName": "Room 2"}}

    def test_update_shared_event_requires_fields(self):
        _bad_request(
            "outlook_calendar.update_shared_event", {"user_id": "u1", "event_id": "e1"}
        )

    def test_delete_shared_event(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_shared_event",
            {"user_id": "u1", "event_id": "e1"},
        )
        assert method == "DELETE" and url == f"{G}/users/u1/events/e1"
        assert result == {"deleted": True, "event_id": "e1"}

    def test_respond_shared_event(self):
        result, method, url, kw = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.respond_shared_event",
            {
                "user_id": "boss@example.com",
                "event_id": "e1",
                "response": "tentative",
                "comment": "Checking",
                "proposed_start_datetime": "2026-05-01T10:00:00",
                "proposed_end_datetime": "2026-05-01T11:00:00",
            },
        )
        assert method == "POST"
        assert url == f"{G}/users/boss%40example.com/events/e1/tentativelyAccept"
        assert kw["json"] == {
            "sendResponse": True,
            "comment": "Checking",
            "proposedNewTime": {
                "start": {"dateTime": "2026-05-01T10:00:00", "timeZone": "UTC"},
                "end": {"dateTime": "2026-05-01T11:00:00", "timeZone": "UTC"},
            },
        }
        assert result == {"responded": True, "response": "tentative"}

    def test_respond_shared_event_rejects_unknown_response(self):
        _bad_request(
            "outlook_calendar.respond_shared_event",
            {"user_id": "u1", "event_id": "e1", "response": "maybe"},
        )

    def test_respond_shared_event_requires_user(self):
        _bad_request(
            "outlook_calendar.respond_shared_event",
            {"event_id": "e1", "response": "accept"},
        )

    def test_cancel_shared_event(self):
        result, method, url, kw = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.cancel_shared_event",
            {"user_id": "u1", "event_id": "e1", "comment": "Moved"},
        )
        assert method == "POST" and url == f"{G}/users/u1/events/e1/cancel"
        assert kw["json"] == {"comment": "Moved"}
        assert result == {"cancelled": True, "event_id": "e1"}

    def test_forward_shared_event(self):
        result, method, url, kw = _run(
            [FakeResponse(202, text="")],
            "outlook_calendar.forward_shared_event",
            {"user_id": "u1", "event_id": "e1", "to_recipients": ["x@example.com"]},
        )
        assert method == "POST" and url == f"{G}/users/u1/events/e1/forward"
        assert kw["json"] == {
            "toRecipients": [{"emailAddress": {"address": "x@example.com"}}]
        }
        assert result == {"forwarded": True, "event_id": "e1"}

    def test_forward_shared_event_requires_recipients(self):
        _bad_request(
            "outlook_calendar.forward_shared_event",
            {"user_id": "u1", "event_id": "e1", "to_recipients": []},
        )


# ---- group calendars --------------------------------------------------------


class TestGroupCalendars:
    def test_list_groups_keeps_unified_only(self):
        body = {
            "value": [
                {"id": "g1", "displayName": "Team", "groupTypes": ["Unified"]},
                {"id": "g2", "displayName": "Security", "groupTypes": []},
            ]
        }
        result, method, url, kw = _run(
            [FakeResponse(200, json_body=body)], "outlook_calendar.list_groups", {}
        )
        assert method == "GET"
        assert url == f"{G}/me/memberOf/microsoft.graph.group"
        assert kw["headers"]["ConsistencyLevel"] == "eventual"
        assert kw["params"]["$count"] == "true"
        assert [g["id"] for g in result["groups"]] == ["g1"]

    def test_get_group_calendar(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.get_group_calendar",
            {"group_id": "g1"},
        )
        assert method == "GET" and url == f"{G}/groups/g1/calendar"
        assert result["calendar"]["name"] == "Work"

    def test_group_id_is_escaped(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body=CAL)],
            "outlook_calendar.get_group_calendar",
            {"group_id": "g1/../../me"},
        )
        assert url == f"{G}/groups/g1%2F..%2F..%2Fme/calendar"

    def test_list_group_events(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [EVENT]})],
            "outlook_calendar.list_group_events",
            {"group_id": "g1", "top": 5},
        )
        assert method == "GET" and url == f"{G}/groups/g1/events"
        assert kw["params"]["$top"] == "5"
        assert result["events"][0]["id"] == "e1"

    def test_group_calendar_view(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.group_calendar_view",
            {
                "group_id": "g1",
                "start_datetime": "2026-05-01T00:00:00",
                "end_datetime": "2026-05-08T00:00:00",
            },
        )
        assert method == "GET" and url == f"{G}/groups/g1/calendarView"
        assert kw["params"]["endDateTime"] == "2026-05-08T00:00:00"

    def test_group_calendar_view_requires_window(self):
        _bad_request("outlook_calendar.group_calendar_view", {"group_id": "g1"})

    def test_get_group_event(self):
        _, method, url, _ = _run(
            [FakeResponse(200, json_body=EVENT)],
            "outlook_calendar.get_group_event",
            {"group_id": "g1", "event_id": "e1"},
        )
        assert method == "GET" and url == f"{G}/groups/g1/events/e1"

    def test_create_group_event(self):
        result, method, url, kw = _run(
            [FakeResponse(201, json_body=EVENT)],
            "outlook_calendar.create_group_event",
            {
                "group_id": "g1",
                "subject": "Board",
                "start_datetime": "2026-05-01T10:00:00",
                "end_datetime": "2026-05-01T11:00:00",
                "timezone": "Europe/Copenhagen",
            },
        )
        assert method == "POST" and url == f"{G}/groups/g1/events"
        assert kw["json"]["start"] == {
            "dateTime": "2026-05-01T10:00:00",
            "timeZone": "Europe/Copenhagen",
        }
        assert result["event"]["subject"] == "Board"

    def test_update_group_event(self):
        _, method, url, kw = _run(
            [FakeResponse(200, json_body=EVENT)],
            "outlook_calendar.update_group_event",
            {"group_id": "g1", "event_id": "e1", "subject": "Renamed"},
        )
        assert method == "PATCH" and url == f"{G}/groups/g1/events/e1"
        assert kw["json"] == {"subject": "Renamed"}

    def test_delete_group_event(self):
        result, method, url, _ = _run(
            [FakeResponse(204, text="")],
            "outlook_calendar.delete_group_event",
            {"group_id": "g1", "event_id": "e1"},
        )
        assert method == "DELETE" and url == f"{G}/groups/g1/events/e1"
        assert result["deleted"] is True


# ---- places -----------------------------------------------------------------


ROOM = {
    "@odata.type": "#microsoft.graph.room",
    "id": "r1",
    "displayName": "Conf Room 100",
    "emailAddress": "cf100@example.com",
    "capacity": 50,
    "building": "1",
    "floorNumber": 1,
    "bookingType": "standard",
    "isWheelChairAccessible": False,
    "address": {"city": "Copenhagen", "countryOrRegion": "DK"},
}


class TestPlaces:
    def test_list_rooms_default(self):
        result, method, url, kw = _run(
            [FakeResponse(200, json_body={"value": [ROOM]})],
            "outlook_calendar.list_places",
            {},
        )
        assert method == "GET" and url == f"{G}/places/microsoft.graph.room"
        assert kw["params"]["$top"] == "100"
        room = result["places"][0]
        assert room["kind"] == "room"
        assert room["email"] == "cf100@example.com"
        assert room["capacity"] == 50
        assert room["city"] == "Copenhagen"

    def test_list_room_lists(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.list_places",
            {"place_type": "room_list", "skip": 10},
        )
        assert url == f"{G}/places/microsoft.graph.roomlist"

    def test_list_places_rejects_unknown_type(self):
        _bad_request("outlook_calendar.list_places", {"place_type": "user"})

    def test_list_room_list_rooms(self):
        _, method, url, _ = _run(
            [FakeResponse(200, json_body={"value": [ROOM]})],
            "outlook_calendar.list_room_list_places",
            {"room_list_email": "bldg1@example.com"},
        )
        assert method == "GET"
        assert url == (f"{G}/places/bldg1%40example.com/microsoft.graph.roomlist/rooms")

    def test_list_room_list_workspaces(self):
        _, _, url, _ = _run(
            [FakeResponse(200, json_body={"value": []})],
            "outlook_calendar.list_room_list_places",
            {"room_list_email": "bldg1@example.com", "kind": "workspaces"},
        )
        assert url.endswith("/microsoft.graph.roomlist/workspaces")

    def test_list_room_list_rejects_unknown_kind(self):
        _bad_request(
            "outlook_calendar.list_room_list_places",
            {"room_list_email": "b@example.com", "kind": "desks"},
        )

    def test_get_place(self):
        result, method, url, _ = _run(
            [FakeResponse(200, json_body=ROOM)],
            "outlook_calendar.get_place",
            {"place_id": "cf100@example.com"},
        )
        assert method == "GET" and url == f"{G}/places/cf100%40example.com"
        assert result["place"]["display_name"] == "Conf Room 100"


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "outlook_calendar.list_calendars"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET" and url == f"{GRAPH_BASE}/me/calendars"
        assert session.request.call_args.kwargs["params"] == {"$top": "1"}

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "expired"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "outlook_calendar.list_calendars"
        )
        assert not cap.get("destructive", False)


# ---- capability declarations ------------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope_option(self):
        from capabilities import _SCOPE_OPTIONS, CAPABILITIES

        scoped = {
            cid: so["scope"] for so in _SCOPE_OPTIONS for cid in so["capabilities"]
        }
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in scoped, cid
            assert scoped[cid] in cap["required_scopes"], cid
            try:
                adapter.execute(cid, {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cid
            except AssertionError:
                pass

    @pytest.mark.parametrize(
        "capability,scope",
        [
            ("outlook_calendar.find_meeting_times", "Calendars.Read.Shared"),
            ("outlook_calendar.list_groups", "User.Read"),
            ("outlook_calendar.get_group_calendar", "Group.Read.All"),
        ],
    )
    def test_least_privilege_scope(self, capability, scope):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert f"https://graph.microsoft.com/{scope}" in cap["required_scopes"]
