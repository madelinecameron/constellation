"""Tests for the Google Calendar adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import API_BASE, GoogleCalendarAdapter


def _adapter_with(session) -> GoogleCalendarAdapter:
    adapter = GoogleCalendarAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK", "expires_in": 3600}


# ---- list_calendars --------------------------------------------------------


class TestListCalendars:
    def test_returns_calendars(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "primary",
                                "summary": "Mads",
                                "timeZone": "Europe/Copenhagen",
                                "primary": True,
                                "accessRole": "owner",
                                "defaultReminders": [
                                    {"method": "popup", "minutes": 10}
                                ],
                            }
                        ],
                        "nextSyncToken": "stoken",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.list_calendars", {}, _credentials())
        assert result["calendars"][0]["primary"] is True
        assert result["next_sync_token"] == "stoken"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"


# ---- list_events -----------------------------------------------------------


class TestListEvents:
    def test_returns_events(self):
        body = load_fixture(__file__, "list_events.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.list_events",
            {"time_min": "2026-04-23T00:00:00Z"},
            _credentials(),
        )
        assert len(result["events"]) == 2
        assert result["events"][0]["summary"] == "Team standup"
        assert result["events"][0]["all_day"] is False
        assert result["events"][1]["all_day"] is True
        params = session.request.call_args.kwargs["params"]
        assert params["singleEvents"] == "true"
        assert params["orderBy"] == "startTime"
        assert params["timeMin"] == "2026-04-23T00:00:00Z"

    def test_default_calendar_primary(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_calendar.list_events", {}, _credentials())
        url = session.request.call_args.args[1]
        assert "/calendars/primary/events" in url

    def test_named_calendar(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_events",
            {"calendar_id": "shared@example.com"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/calendars/shared@example.com/events" in url

    def test_single_events_off_skips_orderby(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_events",
            {"single_events": False},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["singleEvents"] == "false"
        assert "orderBy" not in params


class TestGetEvent:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "evt1",
                        "summary": "Sync",
                        "start": {"dateTime": "2026-04-23T09:00:00Z"},
                        "end": {"dateTime": "2026-04-23T09:15:00Z"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.get_event",
            {"event_id": "evt1"},
            _credentials(),
        )
        assert result["event"]["id"] == "evt1"

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.get_event",
                {"event_id": "x"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- create_event ----------------------------------------------------------


class TestCreateEvent:
    def test_minimal_timed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "newid",
                        "summary": "Sync",
                        "start": {"dateTime": "2026-04-23T15:00:00Z"},
                        "end": {"dateTime": "2026-04-23T16:00:00Z"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Sync",
                "start_datetime": "2026-04-23T15:00:00Z",
                "end_datetime": "2026-04-23T16:00:00Z",
            },
            _credentials(),
        )
        assert result["event"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["summary"] == "Sync"
        assert body["start"] == {"dateTime": "2026-04-23T15:00:00Z"}

    def test_all_day(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "x",
                        "summary": "x",
                        "start": {"date": "2026-04-25"},
                        "end": {"date": "2026-04-26"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Day off",
                "start_date": "2026-04-25",
                "end_date": "2026-04-26",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["start"] == {"date": "2026-04-25"}

    def test_with_meet(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "x", "summary": "x", "start": {}, "end": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Sync",
                "start_datetime": "2026-04-23T15:00:00Z",
                "end_datetime": "2026-04-23T16:00:00Z",
                "create_meet": True,
                "send_updates": "all",
                "conference_data_version": 1,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["conferenceData"]["createRequest"]["conferenceSolutionKey"] == {
            "type": "hangoutsMeet"
        }
        params = session.request.call_args.kwargs["params"]
        assert params["sendUpdates"] == "all"
        assert params["conferenceDataVersion"] == "1"

    def test_attendees_str_and_dict(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "x", "summary": "x", "start": {}, "end": {}}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "x",
                "start_datetime": "2026-04-23T15:00:00Z",
                "end_datetime": "2026-04-23T16:00:00Z",
                "attendees": [
                    "alice@example.com",
                    {"email": "bob@example.com", "optional": True},
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["attendees"][0] == {"email": "alice@example.com"}
        assert body["attendees"][1] == {"email": "bob@example.com", "optional": True}

    def test_missing_summary(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.create_event",
                {
                    "start_datetime": "2026-04-23T15:00:00Z",
                    "end_datetime": "2026-04-23T16:00:00Z",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_times(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.create_event",
                {"summary": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateEvent:
    def test_partial_patch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "evt1", "summary": "renamed"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.update_event",
            {"event_id": "evt1", "summary": "renamed"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"summary": "renamed"}

    def test_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.update_event",
                {"event_id": "evt1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteEvent:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.delete_event",
            {"event_id": "evt1"},
            _credentials(),
        )
        assert result == {"deleted": True, "event_id": "evt1"}


class TestMoveEvent:
    def test_move(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "evt1", "summary": "x", "start": {}, "end": {}},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.move_event",
            {"event_id": "evt1", "destination_calendar_id": "shared@example.com"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/calendars/primary/events/evt1/move" in url
        params = session.request.call_args.kwargs["params"]
        assert params["destination"] == "shared@example.com"


# ---- respond_event ---------------------------------------------------------


class TestRespondEvent:
    def test_updates_self_attendee(self):
        existing = {
            "id": "evt1",
            "summary": "Sync",
            "attendees": [
                {"email": "alice@example.com", "responseStatus": "accepted"},
                {
                    "email": "mads@example.com",
                    "responseStatus": "needsAction",
                    "self": True,
                },
            ],
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=existing),
                FakeResponse(200, json_body={**existing, "summary": "Sync"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.respond_event",
            {"event_id": "evt1", "response": "accepted"},
            _credentials(),
        )
        # Second call carries the patched attendees array.
        patch_body = session.request.call_args_list[1].kwargs["json"]
        assert any(
            a.get("email") == "mads@example.com"
            and a.get("responseStatus") == "accepted"
            for a in patch_body["attendees"]
        )

    def test_explicit_email(self):
        existing = {"id": "evt1", "attendees": []}
        session = fake_session(
            [
                FakeResponse(200, json_body=existing),
                FakeResponse(200, json_body=existing),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.respond_event",
            {
                "event_id": "evt1",
                "response": "tentative",
                "email": "guest@example.com",
                "comment": "Maybe",
            },
            _credentials(),
        )
        patch_body = session.request.call_args_list[1].kwargs["json"]
        assert patch_body["attendees"][0] == {
            "email": "guest@example.com",
            "responseStatus": "tentative",
            "comment": "Maybe",
        }

    def test_bad_response(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.respond_event",
                {"event_id": "evt1", "response": "yes"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_no_self_no_email(self):
        existing = {"id": "evt1", "attendees": []}
        session = fake_session([FakeResponse(200, json_body=existing)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.respond_event",
                {"event_id": "evt1", "response": "accepted"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- free_busy -------------------------------------------------------------


class TestFreeBusy:
    def test_simple(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "calendars": {
                            "primary": {
                                "busy": [
                                    {
                                        "start": "2026-04-23T15:00:00Z",
                                        "end": "2026-04-23T16:00:00Z",
                                    }
                                ]
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.free_busy",
            {
                "time_min": "2026-04-23T00:00:00Z",
                "time_max": "2026-04-24T00:00:00Z",
            },
            _credentials(),
        )
        assert "primary" in result["calendars"]
        assert (
            result["calendars"]["primary"]["busy"][0]["start"] == "2026-04-23T15:00:00Z"
        )
        body = session.request.call_args.kwargs["json"]
        assert body["items"] == [{"id": "primary"}]

    def test_explicit_items(self):
        session = fake_session([FakeResponse(200, json_body={"calendars": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.free_busy",
            {
                "time_min": "2026-04-23T00:00:00Z",
                "time_max": "2026-04-24T00:00:00Z",
                "items": ["alice@example.com", {"id": "shared@example.com"}],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["items"] == [
            {"id": "alice@example.com"},
            {"id": "shared@example.com"},
        ]


# ---- events_delta ----------------------------------------------------------


class TestEventsDelta:
    def test_first_call_with_window(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [],
                        "nextSyncToken": "S1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.events_delta",
            {"time_min": "2026-04-23T00:00:00Z"},
            _credentials(),
        )
        assert result["next_sync_token"] == "S1"
        params = session.request.call_args.kwargs["params"]
        assert params["timeMin"] == "2026-04-23T00:00:00Z"
        assert "syncToken" not in params

    def test_subsequent_uses_sync_token(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [], "nextSyncToken": "S2"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.events_delta",
            {"sync_token": "S1"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["syncToken"] == "S1"
        assert "timeMin" not in params

    def test_first_requires_time_min(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.events_delta",
                {},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- list_instances / quick_add / acl / settings / colors -----------------


class TestListInstances:
    def test_instances(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "evt1_20260423",
                                "summary": "Standup",
                                "start": {"dateTime": "2026-04-23T09:00:00Z"},
                                "end": {"dateTime": "2026-04-23T09:15:00Z"},
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.list_instances",
            {"event_id": "evt1"},
            _credentials(),
        )
        assert result["instances"][0]["id"] == "evt1_20260423"
        url = session.request.call_args.args[1]
        assert "/calendars/primary/events/evt1/instances" in url


class TestQuickAdd:
    def test_quick_add(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "evt2", "summary": "Lunch"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.quick_add_event",
            {"text": "Lunch with Anya 1pm Friday"},
            _credentials(),
        )
        assert result["event"]["id"] == "evt2"
        params = session.request.call_args.kwargs["params"]
        assert params["text"] == "Lunch with Anya 1pm Friday"


class TestListAcl:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "user:alice@example.com",
                                "scope": {"type": "user", "value": "alice@example.com"},
                                "role": "reader",
                            }
                        ],
                        "nextSyncToken": "S1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.list_acl", {}, _credentials())
        assert result["rules"][0]["role"] == "reader"
        assert result["next_sync_token"] == "S1"


class TestListSettings:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {"id": "timezone", "value": "Europe/Copenhagen"},
                            {"id": "weekStart", "value": "1"},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.list_settings", {}, _credentials())
        assert {s["id"] for s in result["settings"]} == {"timezone", "weekStart"}


class TestListColors:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "calendar": {"1": {"background": "#abc", "foreground": "#000"}},
                        "event": {"2": {"background": "#def", "foreground": "#fff"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.list_colors", {}, _credentials())
        assert "1" in result["calendar"]
        assert "2" in result["event"]


# ---- extended params on existing capabilities -----------------------------


class TestExistingExtensions:
    def test_list_events_filters(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_events",
            {
                "event_types": ["focusTime", "outOfOffice"],
                "ical_uid": "uid-1@example.com",
                "private_extended_property": ["k=v"],
                "shared_extended_property": ["team=core"],
                "show_hidden_invitations": True,
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["eventTypes"] == ["focusTime", "outOfOffice"]
        assert params["iCalUID"] == "uid-1@example.com"
        assert params["privateExtendedProperty"] == ["k=v"]
        assert params["sharedExtendedProperty"] == ["team=core"]
        assert params["showHiddenInvitations"] == "true"

    def test_list_calendars_min_access_role(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_calendars",
            {"min_access_role": "writer"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["minAccessRole"] == "writer"
        assert "syncToken" not in params

    def test_list_calendars_sync_token(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [], "nextSyncToken": "S2"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.list_calendars", {"sync_token": "S1"}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert params["syncToken"] == "S1"
        assert "minAccessRole" not in params
        assert result["next_sync_token"] == "S2"

    def test_list_calendars_rejects_role_filter_with_sync_token(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.list_calendars",
                {"min_access_role": "writer", "sync_token": "S1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_event_timezone(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.get_event",
            {"event_id": "evt1", "timezone": "Europe/Copenhagen"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"timeZone": "Europe/Copenhagen"}

    def test_create_event_with_client_id_type_and_attachments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc12345",
                        "eventType": "focusTime",
                        "attachments": [{"fileUrl": "https://drive.google.com/x"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Focus",
                "start_datetime": "2026-04-23T09:00:00Z",
                "end_datetime": "2026-04-23T11:00:00Z",
                "event_id": "abc12345",
                "event_type": "focusTime",
                "focus_time_properties": {"autoDeclineMode": "declineNone"},
                "attachments": [{"fileUrl": "https://drive.google.com/x"}],
                "extended_properties": {"private": {"k": "v"}},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["id"] == "abc12345"
        assert body["eventType"] == "focusTime"
        assert body["focusTimeProperties"] == {"autoDeclineMode": "declineNone"}
        assert body["extendedProperties"] == {"private": {"k": "v"}}
        params = session.request.call_args.kwargs["params"]
        assert params["supportsAttachments"] == "true"
        assert result["event"]["event_type"] == "focusTime"
        assert result["event"]["attachments"][0]["fileUrl"].endswith("/x")

    def test_update_event_with_meet_sets_conference_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.update_event",
            {"event_id": "evt1", "create_meet": True, "conference_request_id": "r1"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"
        body = session.request.call_args.kwargs["json"]
        assert body["conferenceData"]["createRequest"]["requestId"] == "r1"
        params = session.request.call_args.kwargs["params"]
        assert params["conferenceDataVersion"] == "1"

    def test_create_birthday_event(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "bday1",
                        "eventType": "birthday",
                        "birthdayProperties": {"type": "birthday"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Alice's birthday",
                "start_date": "2026-05-01",
                "end_date": "2026-05-02",
                "recurrence": ["RRULE:FREQ=YEARLY"],
                "event_type": "birthday",
                "birthday_properties": {"type": "birthday"},
            },
            _credentials(),
        )
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/calendars/primary/events",
        )
        body = session.request.call_args.kwargs["json"]
        assert body["eventType"] == "birthday"
        assert body["birthdayProperties"] == {"type": "birthday"}
        assert result["event"]["birthday_properties"] == {"type": "birthday"}

    def test_create_event_with_label_sets_label_version(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "evt1", "eventLabelId": "lbl-1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Review",
                "start_datetime": "2026-04-23T09:00:00Z",
                "end_datetime": "2026-04-23T10:00:00Z",
                "event_label_id": "lbl-1",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["eventLabelId"] == "lbl-1"
        assert session.request.call_args.kwargs["params"]["eventLabelVersion"] == "1"
        assert result["event"]["event_label_id"] == "lbl-1"

    def test_update_event_label(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.update_event",
            {"event_id": "evt1", "event_label_id": ""},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"
        assert session.request.call_args.kwargs["json"] == {"eventLabelId": ""}
        assert session.request.call_args.kwargs["params"] == {"eventLabelVersion": "1"}

    def test_create_event_without_label_omits_label_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "evt1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.create_event",
            {
                "summary": "Plain",
                "start_datetime": "2026-04-23T09:00:00Z",
                "end_datetime": "2026-04-23T10:00:00Z",
                "color_id": "5",
            },
            _credentials(),
        )
        assert "eventLabelVersion" not in session.request.call_args.kwargs["params"]

    def test_update_event_rejects_birthday_properties(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.update_event",
                {"event_id": "evt1", "birthday_properties": {"type": "birthday"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_event_rejects_event_type(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.update_event",
                {"event_id": "evt1", "event_type": "focusTime"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_event_schema_omits_event_type(self):
        from capabilities import CAPABILITIES

        schema = next(
            c["parameter_schema"]
            for c in CAPABILITIES
            if c["capability_id"] == "google_calendar.update_event"
        )
        assert "event_type" not in schema["properties"]
        assert "birthday_properties" not in schema["properties"]
        assert "focus_time_properties" in schema["properties"]
        assert "event_label_id" in schema["properties"]

    def test_update_event_meet_without_request_id_is_unique(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "evt1"}),
                FakeResponse(200, json_body={"id": "evt1"}),
            ]
        )
        adapter = _adapter_with(session)
        ids = []
        for _ in range(2):
            adapter.execute(
                "google_calendar.update_event",
                {"event_id": "evt1", "create_meet": True},
                _credentials(),
            )
            body = session.request.call_args.kwargs["json"]
            ids.append(body["conferenceData"]["createRequest"]["requestId"])
        assert ids[0] != ids[1]

    def test_list_instances_original_start(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_instances",
            {"event_id": "evt1", "original_start": "2026-04-23T09:00:00Z"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["originalStart"] == "2026-04-23T09:00:00Z"

    def test_list_acl_and_settings_sync_token(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": []}),
                FakeResponse(200, json_body={"items": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("google_calendar.list_acl", {"sync_token": "A"}, _credentials())
        adapter.execute(
            "google_calendar.list_settings", {"sync_token": "B"}, _credentials()
        )
        calls = session.request.call_args_list
        assert calls[0].kwargs["params"]["syncToken"] == "A"
        assert calls[1].kwargs["params"]["syncToken"] == "B"

    def test_calendar_id_with_hash_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.list_events",
            {"calendar_id": "en.usa#holiday@group.v.calendar.google.com"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == (
            f"{API_BASE}/calendars/en.usa%23holiday@group.v.calendar.google.com/events"
        )

    def test_path_traversal_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.get_event",
                {"event_id": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_slash_in_id_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.get_event",
            {"event_id": "a/../../colors"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/calendars/primary/events/a%2F..%2F..%2Fcolors"


# ---- calendars -------------------------------------------------------------


_CALENDAR = {
    "id": "team@group.calendar.google.com",
    "summary": "Team",
    "description": "Shared",
    "timeZone": "Europe/Copenhagen",
    "dataOwner": "mads@example.com",
    "etag": "e1",
}


class TestCalendars:
    def test_get_calendar_defaults_primary(self):
        session = fake_session([FakeResponse(200, json_body=_CALENDAR)])
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.get_calendar", {}, _credentials())
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/calendars/primary",
        )
        assert result["calendar"]["timezone"] == "Europe/Copenhagen"
        assert result["calendar"]["data_owner"] == "mads@example.com"
        assert "etag" not in result["calendar"]

    def test_create_calendar(self):
        session = fake_session([FakeResponse(200, json_body=_CALENDAR)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_calendar",
            {"summary": "Team", "timezone": "Europe/Copenhagen"},
            _credentials(),
        )
        assert session.request.call_args.args == ("POST", f"{API_BASE}/calendars")
        assert session.request.call_args.kwargs["json"] == {
            "summary": "Team",
            "timeZone": "Europe/Copenhagen",
        }
        assert result["calendar"]["id"] == "team@group.calendar.google.com"

    def test_create_calendar_requires_summary(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_calendar.create_calendar", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_calendar(self):
        session = fake_session([FakeResponse(200, json_body=_CALENDAR)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.update_calendar",
            {"calendar_id": "team@group.calendar.google.com", "description": "New"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert method == "PATCH"
        assert url == f"{API_BASE}/calendars/team@group.calendar.google.com"
        assert session.request.call_args.kwargs["json"] == {"description": "New"}

    def test_update_calendar_labels_and_auto_accept(self):
        labels = {"eventLabels": [{"name": "Deep work", "backgroundColor": "#039be5"}]}
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        **_CALENDAR,
                        "labelProperties": labels,
                        "autoAcceptInvitations": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.update_calendar",
            {
                "calendar_id": "room@resource.calendar.google.com",
                "label_properties": labels,
                "auto_accept_invitations": True,
            },
            _credentials(),
        )
        assert session.request.call_args.args == (
            "PATCH",
            f"{API_BASE}/calendars/room@resource.calendar.google.com",
        )
        assert session.request.call_args.kwargs["json"] == {
            "labelProperties": labels,
            "autoAcceptInvitations": True,
        }
        assert result["calendar"]["label_properties"] == labels
        assert result["calendar"]["auto_accept_invitations"] is True

    def test_update_calendar_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.update_calendar",
                {"calendar_id": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_calendar(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.delete_calendar",
            {"calendar_id": "team@group.calendar.google.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/calendars/team@group.calendar.google.com",
        )
        assert result == {
            "deleted": True,
            "calendar_id": "team@group.calendar.google.com",
        }

    def test_delete_primary_refused(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.delete_calendar",
                {"calendar_id": "primary"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_clear_calendar(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("google_calendar.clear_calendar", {}, _credentials())
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/calendars/primary/clear",
        )
        assert result == {"cleared": True, "calendar_id": "primary"}

    def test_transfer_ownership(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.transfer_calendar_ownership",
            {
                "calendar_id": "c1@group.calendar.google.com",
                "new_data_owner": "b@x.com",
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert method == "POST"
        assert (
            url
            == f"{API_BASE}/calendars/c1@group.calendar.google.com/transferOwnership"
        )
        assert session.request.call_args.kwargs["params"] == {
            "newDataOwner": "b@x.com",
            "useAdminAccess": "true",
        }
        assert result["transferred"] is True

    def test_transfer_ownership_forbidden(self):
        session = fake_session([FakeResponse(403, text="not an admin")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.transfer_calendar_ownership",
                {"calendar_id": "c1", "new_data_owner": "b@x.com"},
                _credentials(),
            )
        assert exc.value.code == "INVALID_TOKEN"


# ---- calendar list ---------------------------------------------------------


class TestCalendarList:
    def test_get_entry(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "team@group.calendar.google.com",
                        "summary": "Team",
                        "summaryOverride": "My team",
                        "accessRole": "writer",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.get_calendar_list_entry",
            {"calendar_id": "team@group.calendar.google.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/users/me/calendarList/team@group.calendar.google.com",
        )
        assert result["calendar"]["summary_override"] == "My team"
        assert result["calendar"]["access_role"] == "writer"

    def test_subscribe(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "alice@example.com", "hidden": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.subscribe_calendar",
            {
                "calendar_id": "alice@example.com",
                "summary_override": "Alice",
                "background_color": "#0088aa",
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/users/me/calendarList")
        assert session.request.call_args.kwargs["json"] == {
            "id": "alice@example.com",
            "summaryOverride": "Alice",
            "backgroundColor": "#0088aa",
        }
        assert session.request.call_args.kwargs["params"] == {"colorRgbFormat": "true"}
        assert result["calendar"]["id"] == "alice@example.com"

    def test_update_entry(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "hidden": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.update_calendar_list_entry",
            {"calendar_id": "c1", "hidden": True, "color_id": "5"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("PATCH", f"{API_BASE}/users/me/calendarList/c1")
        assert session.request.call_args.kwargs["json"] == {
            "hidden": True,
            "colorId": "5",
        }
        assert session.request.call_args.kwargs["params"] == {}
        assert result["calendar"]["hidden"] is True

    def test_update_entry_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.update_calendar_list_entry",
                {"calendar_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_unsubscribe(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.unsubscribe_calendar",
            {"calendar_id": "alice@example.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/users/me/calendarList/alice@example.com",
        )
        assert result == {"removed": True, "calendar_id": "alice@example.com"}


# ---- import / watch events -------------------------------------------------


class TestImportEvent:
    def test_import(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "imp1",
                        "iCalUID": "uid-1@example.com",
                        "summary": "Imported",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.import_event",
            {
                "ical_uid": "uid-1@example.com",
                "summary": "Imported",
                "start_datetime": "2026-04-23T09:00:00Z",
                "end_datetime": "2026-04-23T10:00:00Z",
                "organizer_email": "boss@example.com",
                "attendees": ["mads@example.com"],
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/calendars/primary/events/import")
        body = session.request.call_args.kwargs["json"]
        assert body["iCalUID"] == "uid-1@example.com"
        assert body["organizer"] == {"email": "boss@example.com"}
        assert body["attendees"] == [{"email": "mads@example.com"}]
        assert body["start"] == {"dateTime": "2026-04-23T09:00:00Z"}
        assert result["event"]["ical_uid"] == "uid-1@example.com"

    def test_import_schema_omits_event_type_properties(self):
        from capabilities import CAPABILITIES

        props = next(
            c["parameter_schema"]["properties"]
            for c in CAPABILITIES
            if c["capability_id"] == "google_calendar.import_event"
        )
        for name in (
            "event_type",
            "birthday_properties",
            "focus_time_properties",
            "out_of_office_properties",
            "working_location_properties",
        ):
            assert name not in props
        assert {"extended_properties", "attachments", "source"} <= props.keys()

    def test_import_requires_times(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.import_event",
                {"ical_uid": "u"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_CHANNEL_RESP = {
    "kind": "api#channel",
    "id": "chan-1",
    "resourceId": "res-1",
    "resourceUri": "https://www.googleapis.com/calendar/v3/calendars/primary/events",
    "token": "shh",
    "expiration": "1777000000000",
}


class TestWatch:
    def test_watch_events(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_RESP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.watch_events",
            {
                "channel_id": "chan-1",
                "address": "https://hooks.example.com/gcal",
                "token": "shh",
                "ttl_seconds": 3600,
                "event_types": ["default"],
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/calendars/primary/events/watch")
        assert session.request.call_args.kwargs["json"] == {
            "id": "chan-1",
            "type": "web_hook",
            "address": "https://hooks.example.com/gcal",
            "token": "shh",
            "params": {"ttl": "3600"},
        }
        assert session.request.call_args.kwargs["params"] == {"eventTypes": ["default"]}
        assert result["channel"] == {
            "id": "chan-1",
            "resource_id": "res-1",
            "resource_uri": _CHANNEL_RESP["resourceUri"],
            "expiration": "1777000000000",
        }

    def test_watch_rejects_non_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.watch_events",
                {"channel_id": "c", "address": "http://insecure.example.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_watch_calendar_list(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_RESP)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.watch_calendar_list",
            {
                "channel_id": "chan-1",
                "address": "https://hooks.example.com/gcal",
                "min_access_role": "owner",
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/users/me/calendarList/watch")
        assert session.request.call_args.kwargs["params"] == {"minAccessRole": "owner"}

    def test_watch_acl(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_RESP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.watch_acl",
            {"channel_id": "chan-1", "address": "https://hooks.example.com/gcal"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/calendars/primary/acl/watch")
        assert "token" not in result["channel"]

    def test_watch_settings(self):
        session = fake_session([FakeResponse(200, json_body=_CHANNEL_RESP)])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.watch_settings",
            {"channel_id": "chan-1", "address": "https://hooks.example.com/gcal"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/users/me/settings/watch")
        assert "token" not in session.request.call_args.kwargs["json"]

    def test_stop_channel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.stop_channel",
            {"channel_id": "chan-1", "resource_id": "res-1"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/channels/stop")
        assert session.request.call_args.kwargs["json"] == {
            "id": "chan-1",
            "resourceId": "res-1",
        }
        assert result == {"stopped": True, "channel_id": "chan-1"}


# ---- ACL / settings --------------------------------------------------------


class TestAclRules:
    def test_get_rule(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "user:alice@example.com",
                        "role": "reader",
                        "scope": {"type": "user", "value": "alice@example.com"},
                        "etag": "e",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.get_acl_rule",
            {"rule_id": "user:alice@example.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/calendars/primary/acl/user:alice@example.com",
        )
        assert result["rule"] == {
            "id": "user:alice@example.com",
            "role": "reader",
            "scope": {"type": "user", "value": "alice@example.com"},
        }

    def test_create_user_rule(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "user:bob@example.com", "role": "writer"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.create_acl_rule",
            {
                "role": "writer",
                "scope_type": "user",
                "scope_value": "bob@example.com",
                "send_notifications": False,
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", f"{API_BASE}/calendars/primary/acl")
        assert session.request.call_args.kwargs["json"] == {
            "role": "writer",
            "scope": {"type": "user", "value": "bob@example.com"},
        }
        assert session.request.call_args.kwargs["params"] == {
            "sendNotifications": "false"
        }
        assert result["rule"]["id"] == "user:bob@example.com"

    def test_create_public_rule_has_no_value(self):
        session = fake_session([FakeResponse(200, json_body={"id": "default"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_calendar.create_acl_rule",
            {"role": "freeBusyReader", "scope_type": "default"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "role": "freeBusyReader",
            "scope": {"type": "default"},
        }

    def test_create_user_rule_requires_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_calendar.create_acl_rule",
                {"role": "reader", "scope_type": "user"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_rule(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "user:bob@example.com", "role": "reader"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.update_acl_rule",
            {"rule_id": "user:bob@example.com", "role": "reader"},
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert method == "PATCH"
        assert url == f"{API_BASE}/calendars/primary/acl/user:bob@example.com"
        assert session.request.call_args.kwargs["json"] == {"role": "reader"}
        assert result["rule"]["role"] == "reader"

    def test_delete_rule(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.delete_acl_rule",
            {"calendar_id": "c1", "rule_id": "user:bob@example.com"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/calendars/c1/acl/user:bob@example.com",
        )
        assert result == {"deleted": True, "rule_id": "user:bob@example.com"}


class TestGetSetting:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "kind": "calendar#setting",
                        "id": "timezone",
                        "value": "Europe/Copenhagen",
                        "etag": "e",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_calendar.get_setting", {"setting": "timezone"}, _credentials()
        )
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/users/me/settings/timezone",
        )
        assert result == {"setting": {"id": "timezone", "value": "Europe/Copenhagen"}}


# ---- capability declarations -----------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_is_under_a_scope_option(self):
        from capabilities import _SCOPE_OPTIONS, CAPABILITIES

        in_options = {c for o in _SCOPE_OPTIONS for c in o["capabilities"]}
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared == in_options

    def test_rule_id_picker_follows_calendar_id(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            rule_id = cap["parameter_schema"]["properties"].get("rule_id")
            if rule_id is None:
                continue
            assert rule_id["x-enum-from-args"] == {"calendar_id": "$param:calendar_id"}
            assert rule_id["x-enum-depends-on"] == ["calendar_id"]
            assert rule_id["x-enum-value-path"] == "$.rules[*].id"
            assert "calendar_id" in cap["parameter_schema"]["properties"]

    def test_only_lookups_are_reads(self):
        from capabilities import CAPABILITIES

        reads = {c["capability_id"] for c in CAPABILITIES if c["effect"] == "read"}
        for cid in reads:
            verb = cid.split(".", 1)[1].split("_", 1)[0]
            assert verb in {"list", "get", "free", "events"}, cid


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_calendar.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "google_calendar.list_calendars"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/users/me/calendarList"
        assert call.kwargs["params"]["maxResults"] == "1"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="invalid_token")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "google_calendar.list_calendars"
        )
        assert not cap.get("destructive")
