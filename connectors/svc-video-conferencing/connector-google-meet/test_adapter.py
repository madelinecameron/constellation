"""Tests for the Google Meet adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import CALENDAR_BASE, MEET_BASE, GoogleMeetAdapter


CREDS = {"access_token": "test-token", "token_type": "Bearer"}


def _adapter_with(session) -> GoogleMeetAdapter:
    adapter = GoogleMeetAdapter()
    adapter._http_factory = lambda base_url: HTTPClient(
        base_url=base_url, session=session, backoff_base=0, backoff_max=0
    )
    return adapter


class TestCreateSpace:
    def test_creates_space(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "spaces/abc123",
                        "meetingUri": "https://meet.google.com/abc-defg-hij",
                        "meetingCode": "abc-defg-hij",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("google_meet.create_space", {}, CREDS)

        assert result["space_name"] == "spaces/abc123"
        assert result["meeting_uri"] == "https://meet.google.com/abc-defg-hij"
        assert result["meeting_code"] == "abc-defg-hij"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer test-token"
        url = session.request.call_args.args[1]
        assert url == f"{MEET_BASE}/spaces"

    def test_creates_space_with_access_type(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "spaces/xyz",
                        "meetingUri": "https://meet.google.com/xyz",
                        "meetingCode": "xyz",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute("google_meet.create_space", {"access_type": "TRUSTED"}, CREDS)

        body = session.request.call_args.kwargs["json"]
        assert body["config"]["accessType"] == "TRUSTED"


class TestGetSpace:
    def test_gets_space(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "spaces/abc123",
                        "meetingUri": "https://meet.google.com/abc-defg-hij",
                        "meetingCode": "abc-defg-hij",
                        "config": {"accessType": "OPEN"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_space",
            {"space_name": "spaces/abc123"},
            CREDS,
        )

        assert result["space_name"] == "spaces/abc123"
        assert result["config"]["accessType"] == "OPEN"


class TestCreateMeeting:
    def test_creates_meeting(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "event123",
                        "htmlLink": "https://calendar.google.com/event?id=event123",
                        "conferenceData": {
                            "conferenceId": "conf123",
                            "entryPoints": [
                                {
                                    "entryPointType": "video",
                                    "uri": "https://meet.google.com/abc-defg-hij",
                                }
                            ],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.create_meeting",
            {
                "summary": "Team standup",
                "start_time": "2026-03-29T10:00:00Z",
                "end_time": "2026-03-29T10:30:00Z",
                "attendees": ["alice@example.com"],
            },
            CREDS,
        )

        assert result["event_id"] == "event123"
        assert result["meeting_uri"] == "https://meet.google.com/abc-defg-hij"
        assert result["conference_id"] == "conf123"

    def test_create_meeting_generates_unique_request_ids(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        params = {
            "start_time": "2026-03-29T10:00:00Z",
            "end_time": "2026-03-29T10:30:00Z",
        }

        adapter.execute("google_meet.create_meeting", params, CREDS)
        adapter.execute("google_meet.create_meeting", params, CREDS)

        request_ids = [
            c.kwargs["json"]["conferenceData"]["createRequest"]["requestId"]
            for c in session.request.call_args_list
        ]
        assert all(request_ids)
        assert request_ids[0] != request_ids[1]
        url = session.request.call_args.args[1]
        assert url == f"{CALENDAR_BASE}/calendars/primary/events"


class TestListConferenceRecords:
    def test_lists_records(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "conferenceRecords": [
                            {
                                "name": "conferenceRecords/rec1",
                                "startTime": "2026-03-29T10:00:00Z",
                                "endTime": "2026-03-29T10:30:00Z",
                                "space": "spaces/abc123",
                            }
                        ],
                        "nextPageToken": "token2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_conference_records", {"page_size": 10}, CREDS
        )

        assert len(result["records"]) == 1
        assert result["records"][0]["name"] == "conferenceRecords/rec1"
        assert result["next_page_token"] == "token2"
        params = session.request.call_args.kwargs["params"]
        assert params["pageSize"] == 10


class TestListParticipants:
    def test_lists_participants(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "participants": [
                            {
                                "name": "conferenceRecords/rec1/participants/p1",
                                "earliestStartTime": "2026-03-29T10:00:00Z",
                                "latestEndTime": "2026-03-29T10:30:00Z",
                                "signedinUser": {"displayName": "Alice"},
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_participants",
            {"record_name": "conferenceRecords/rec1"},
            CREDS,
        )

        assert len(result["participants"]) == 1
        assert result["participants"][0]["signedin_user"]["displayName"] == "Alice"


class TestListRecordings:
    def test_lists_recordings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "recordings": [
                            {
                                "name": "conferenceRecords/rec1/recordings/r1",
                                "state": "FILE_GENERATED",
                                "startTime": "2026-03-29T10:00:00Z",
                                "endTime": "2026-03-29T10:30:00Z",
                                "driveDestination": {
                                    "file": "abc",
                                    "exportUri": "https://drive.google.com/...",
                                },
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_recordings",
            {"record_name": "conferenceRecords/rec1"},
            CREDS,
        )

        assert len(result["recordings"]) == 1
        assert result["recordings"][0]["state"] == "FILE_GENERATED"


class TestListTranscripts:
    def test_lists_transcripts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "transcripts": [
                            {
                                "name": "conferenceRecords/rec1/transcripts/t1",
                                "state": "FILE_GENERATED",
                                "startTime": "2026-03-29T10:00:00Z",
                                "endTime": "2026-03-29T10:30:00Z",
                                "docsDestination": {
                                    "document": "doc123",
                                    "exportUri": "https://docs.google.com/...",
                                },
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_transcripts",
            {"record_name": "conferenceRecords/rec1"},
            CREDS,
        )

        assert len(result["transcripts"]) == 1
        assert result["transcripts"][0]["state"] == "FILE_GENERATED"


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_meet.create_space", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited(self):
        # Provide enough 429s to exhaust retries.
        session = fake_session([FakeResponse(429, json_body={})] * 4)
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_meet.create_space", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_meet.get_space", {"space_name": "spaces/nope"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_unknown_capability_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_meet.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_conference_record(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "conferenceRecords/rec1",
                        "startTime": "2026-03-29T10:00:00Z",
                        "endTime": "2026-03-29T10:30:00Z",
                        "space": "spaces/abc123",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_conference_record",
            {"record_name": "conferenceRecords/rec1"},
            CREDS,
        )
        assert result["name"] == "conferenceRecords/rec1"
        assert result["space"] == "spaces/abc123"


class TestListParticipantSessions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "participantSessions": [{"name": "session-1"}],
                        "nextPageToken": "",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_meet.list_participant_sessions",
            {
                "record_name": "conferenceRecords/rec1",
                "participant_name": "conferenceRecords/rec1/participants/p1",
            },
            CREDS,
        )
        assert result["participant_sessions"][0]["name"] == "session-1"
        url = session.request.call_args.args[1]
        assert "conferenceRecords/rec1/participants/p1/participantSessions" in url


class TestListTranscriptEntries:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "transcriptEntries": [{"text": "Hello"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_meet.list_transcript_entries",
            {"transcript_name": "conferenceRecords/rec1/transcripts/t1"},
            CREDS,
        )
        assert result["transcript_entries"][0]["text"] == "Hello"


class TestEndActiveConference:
    def test_end(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_meet.end_active_conference",
            {"space_name": "spaces/abc"},
            CREDS,
        )
        assert result == {"ended": True, "space_name": "spaces/abc"}
        url = session.request.call_args.args[1]
        assert url.endswith("/spaces/abc:endActiveConference")


class TestUpdateSpace:
    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "spaces/abc",
                        "config": {"accessType": "RESTRICTED"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_meet.update_space",
            {
                "space_name": "spaces/abc",
                "access_type": "RESTRICTED",
                "update_mask": "config.accessType",
            },
            CREDS,
        )
        assert result["space_name"] == "spaces/abc"
        body = session.request.call_args.kwargs["json"]
        assert body["config"]["accessType"] == "RESTRICTED"
        params = session.request.call_args.kwargs["params"]
        assert params["updateMask"] == "config.accessType"

    def test_update_requires_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_meet.update_space",
                {"space_name": "spaces/abc"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_lists_one_conference_record(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "google_meet.list_conference_records"
        assert session.request.call_count == 1
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{MEET_BASE}/conferenceRecords")
        assert kwargs["params"] == {"pageSize": 1}

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "google_meet.list_conference_records"
        )
        assert not cap.get("destructive")


def _call(session):
    method, url = session.request.call_args.args[:2]
    return method, url, session.request.call_args.kwargs


class TestSpaceConfig:
    def test_create_space_with_full_config(self):
        session = fake_session([FakeResponse(200, json_body={"name": "spaces/s1"})])
        adapter = _adapter_with(session)

        adapter.execute(
            "google_meet.create_space",
            {
                "access_type": "RESTRICTED",
                "moderation": "ON",
                "chat_restriction": "HOSTS_ONLY",
                "reaction_restriction": "NO_RESTRICTION",
                "auto_recording": "ON",
                "auto_smart_notes": "OFF",
                "attendance_report_generation_type": "GENERATE_REPORT",
            },
            CREDS,
        )

        config = session.request.call_args.kwargs["json"]["config"]
        assert config == {
            "accessType": "RESTRICTED",
            "moderation": "ON",
            "attendanceReportGenerationType": "GENERATE_REPORT",
            "moderationRestrictions": {
                "chatRestriction": "HOSTS_ONLY",
                "reactionRestriction": "NO_RESTRICTION",
            },
            "artifactConfig": {
                "recordingConfig": {"autoRecordingGeneration": "ON"},
                "smartNotesConfig": {"autoSmartNotesGeneration": "OFF"},
            },
        }

    def test_update_space_moderation_is_top_level(self):
        session = fake_session([FakeResponse(200, json_body={"name": "spaces/s1"})])
        adapter = _adapter_with(session)

        adapter.execute(
            "google_meet.update_space",
            {
                "space_name": "spaces/s1",
                "moderation": "ON",
                "auto_transcription": "ON",
                "update_mask": "config.moderation",
            },
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{MEET_BASE}/spaces/s1"
        assert kwargs["params"] == {"updateMask": "config.moderation"}
        assert kwargs["json"]["config"] == {
            "moderation": "ON",
            "artifactConfig": {
                "transcriptionConfig": {"autoTranscriptionGeneration": "ON"}
            },
        }

    def test_get_space_returns_join_details(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "spaces/s1",
                        "activeConference": {"conferenceRecord": "conferenceRecords/r"},
                        "phoneAccess": [{"phoneNumber": "+15550100", "pin": "1234"}],
                        "gatewaySipAccess": [{"uri": "sip:1@gw"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_space", {"space_name": "spaces/s1"}, CREDS
        )

        assert result["active_conference"]["conferenceRecord"] == "conferenceRecords/r"
        assert result["phone_access"][0]["phoneNumber"] == "+15550100"
        assert result["gateway_sip_access"][0]["uri"] == "sip:1@gw"


class TestResourceNameValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("google_meet.get_space", {"space_name": "spaces/../conferenceRecords"}),
            ("google_meet.get_space", {"space_name": "https://evil.example/x"}),
            ("google_meet.get_space", {"space_name": "spaces/a?b=c"}),
            ("google_meet.get_recording", {"recording_name": "conferenceRecords/r"}),
            (
                "google_meet.get_space_member",
                {"member_name": "spaces/s/participants/p"},
            ),
            ("google_meet.end_active_conference", {"space_name": "spaces/a:b"}),
        ],
    )
    def test_rejects_bad_names(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)

        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestConferenceRecordGets:
    def test_get_participant(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "conferenceRecords/r1/participants/p1",
                        "earliestStartTime": "2026-03-29T10:00:00Z",
                        "phoneUser": {"displayName": "Caller"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_participant",
            {"participant_name": "conferenceRecords/r1/participants/p1"},
            CREDS,
        )

        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{MEET_BASE}/conferenceRecords/r1/participants/p1"
        assert result["phone_user"]["displayName"] == "Caller"
        assert result["earliest_start_time"] == "2026-03-29T10:00:00Z"

    def test_list_participants_filter(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_participants",
            {
                "record_name": "conferenceRecords/r1",
                "filter": "latest_end_time IS NULL",
            },
            CREDS,
        )

        assert session.request.call_args.kwargs["params"] == {
            "filter": "latest_end_time IS NULL"
        }
        assert result == {"participants": [], "next_page_token": ""}

    def test_list_participant_sessions_leaf_id(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute(
            "google_meet.list_participant_sessions",
            {"record_name": "conferenceRecords/r1", "participant_name": "p1"},
            CREDS,
        )

        _, url, _ = _call(session)
        assert url == (
            f"{MEET_BASE}/conferenceRecords/r1/participants/p1/participantSessions"
        )

    def test_list_participant_sessions_rejects_other_record(self):
        session = fake_session([])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_meet.list_participant_sessions",
                {
                    "record_name": "conferenceRecords/A",
                    "participant_name": "conferenceRecords/B/participants/p",
                },
                CREDS,
            )

        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_participant_session(self):
        name = "conferenceRecords/r1/participants/p1/participantSessions/s1"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": name,
                        "startTime": "2026-03-29T10:00:00Z",
                        "endTime": "2026-03-29T10:05:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_participant_session",
            {"participant_session_name": name},
            CREDS,
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/{name}"
        assert result == {
            "name": name,
            "startTime": "2026-03-29T10:00:00Z",
            "endTime": "2026-03-29T10:05:00Z",
        }

    def test_get_recording(self):
        name = "conferenceRecords/r1/recordings/rec1"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": name,
                        "state": "FILE_GENERATED",
                        "driveDestination": {"file": "f1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_recording", {"recording_name": name}, CREDS
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/{name}"
        assert result["state"] == "FILE_GENERATED"
        assert result["drive_destination"] == {"file": "f1"}

    def test_get_transcript(self):
        name = "conferenceRecords/r1/transcripts/t1"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"name": name, "docsDestination": {"document": "d1"}},
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_transcript", {"transcript_name": name}, CREDS
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/{name}"
        assert result["docs_destination"] == {"document": "d1"}

    def test_get_transcript_entry(self):
        name = "conferenceRecords/r1/transcripts/t1/entries/e1"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": name,
                        "participant": "conferenceRecords/r1/participants/p1",
                        "text": "Hello",
                        "languageCode": "en-US",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_transcript_entry", {"entry_name": name}, CREDS
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/{name}"
        assert result["text"] == "Hello"
        assert result["languageCode"] == "en-US"
        assert result["participant"] == "conferenceRecords/r1/participants/p1"


class TestSmartNotes:
    def test_list_smart_notes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "smartNotes": [
                            {
                                "name": "conferenceRecords/r1/smartNotes/n1",
                                "state": "FILE_GENERATED",
                                "docsDestination": {"document": "d1"},
                            }
                        ],
                        "nextPageToken": "next",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_smart_notes",
            {"record_name": "conferenceRecords/r1", "page_size": 5, "page_token": "t"},
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{MEET_BASE}/conferenceRecords/r1/smartNotes"
        assert kwargs["params"] == {"pageSize": 5, "pageToken": "t"}
        assert result["smart_notes"][0]["docs_destination"] == {"document": "d1"}
        assert result["next_page_token"] == "next"

    def test_get_smart_note(self):
        name = "conferenceRecords/r1/smartNotes/n1"
        session = fake_session(
            [FakeResponse(200, json_body={"name": name, "state": "STARTED"})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_smart_note", {"smart_note_name": name}, CREDS
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/{name}"
        assert result["state"] == "STARTED"


class TestSpaceMembers:
    MEMBER = {
        "name": "spaces/s1/members/m1",
        "email": "alice@example.com",
        "role": "COHOST",
        "user": "users/123",
    }

    def test_list_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"members": [self.MEMBER], "nextPageToken": "n"}
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.list_space_members",
            {"space_name": "spaces/s1", "page_size": 200},
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{MEET_BASE}/spaces/s1/members"
        assert kwargs["params"] == {"pageSize": 200}
        assert result["members"] == [
            {
                "name": "spaces/s1/members/m1",
                "email": "alice@example.com",
                "role": "COHOST",
                "user": "users/123",
            }
        ]
        assert result["next_page_token"] == "n"

    def test_get_member(self):
        session = fake_session([FakeResponse(200, json_body=self.MEMBER)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.get_space_member",
            {"member_name": "spaces/s1/members/m1"},
            CREDS,
        )

        _, url, _ = _call(session)
        assert url == f"{MEET_BASE}/spaces/s1/members/m1"
        assert result["email"] == "alice@example.com"

    def test_create_member(self):
        session = fake_session([FakeResponse(200, json_body=self.MEMBER)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.create_space_member",
            {"space_name": "spaces/s1", "email": "alice@example.com", "role": "COHOST"},
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{MEET_BASE}/spaces/s1/members"
        assert kwargs["json"] == {"email": "alice@example.com", "role": "COHOST"}
        assert result["name"] == "spaces/s1/members/m1"

    def test_update_member(self):
        session = fake_session([FakeResponse(200, json_body=self.MEMBER)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.update_space_member",
            {"member_name": "spaces/s1/members/m1", "role": "COHOST"},
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{MEET_BASE}/spaces/s1/members/m1"
        assert kwargs["json"] == {"role": "COHOST"}
        assert kwargs["params"] == {"updateMask": "role"}
        assert result["role"] == "COHOST"

    def test_delete_member(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.delete_space_member",
            {"member_name": "spaces/s1/members/m1"},
            CREDS,
        )

        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{MEET_BASE}/spaces/s1/members/m1"
        assert result == {"deleted": True, "member_name": "spaces/s1/members/m1"}

    def test_batch_update_members(self):
        session = fake_session(
            [FakeResponse(200, json_body={"members": [self.MEMBER]})]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.batch_update_space_members",
            {
                "space_name": "spaces/s1",
                "members": [
                    {"member_name": "spaces/s1/members/m1", "role": "COHOST"},
                    {"member_name": "spaces/s1/members/m2", "role": "ROLE_UNSPECIFIED"},
                ],
            },
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{MEET_BASE}/spaces/s1/members:batchUpdate"
        assert kwargs["json"] == {
            "requests": [
                {"member": {"name": "spaces/s1/members/m1", "role": "COHOST"}},
                {
                    "member": {
                        "name": "spaces/s1/members/m2",
                        "role": "ROLE_UNSPECIFIED",
                    }
                },
            ],
            "updateMask": "role",
        }
        assert result["members"][0]["email"] == "alice@example.com"

    def test_batch_update_rejects_member_of_other_space(self):
        session = fake_session([])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_meet.batch_update_space_members",
                {
                    "space_name": "spaces/s1",
                    "members": [
                        {"member_name": "spaces/s2/members/m1", "role": "COHOST"}
                    ],
                },
                CREDS,
            )

        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_batch_update_rejects_empty(self):
        adapter = _adapter_with(fake_session([]))

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_meet.batch_update_space_members",
                {"space_name": "spaces/s1", "members": []},
                CREDS,
            )

        assert exc.value.code == BAD_REQUEST


class TestAddMeetToEvent:
    def test_patches_event_with_create_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "evt1",
                        "htmlLink": "https://calendar.google.com/event?eid=evt1",
                        "conferenceData": {
                            "conferenceId": "abc-defg-hij",
                            "createRequest": {"status": {"statusCode": "success"}},
                            "entryPoints": [
                                {"entryPointType": "phone", "uri": "tel:+1"},
                                {
                                    "entryPointType": "video",
                                    "uri": "https://meet.google.com/abc-defg-hij",
                                },
                            ],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "google_meet.add_meet_to_event",
            {
                "event_id": "evt1",
                "calendar_id": "team@group.calendar.google.com",
                "request_id": "req-1",
            },
            CREDS,
        )

        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == (
            f"{CALENDAR_BASE}/calendars/team@group.calendar.google.com/events/evt1"
        )
        assert kwargs["params"] == {"conferenceDataVersion": 1}
        assert kwargs["json"] == {
            "conferenceData": {
                "createRequest": {
                    "requestId": "req-1",
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                }
            }
        }
        assert result == {
            "event_id": "evt1",
            "html_link": "https://calendar.google.com/event?eid=evt1",
            "meeting_uri": "https://meet.google.com/abc-defg-hij",
            "conference_id": "abc-defg-hij",
            "conference_status": "success",
        }

    def test_generates_request_id_and_escapes_event_id(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("google_meet.add_meet_to_event", {"event_id": "a/b"}, CREDS)

        _, url, kwargs = _call(session)
        assert url == f"{CALENDAR_BASE}/calendars/primary/events/a%2Fb"
        assert kwargs["json"]["conferenceData"]["createRequest"]["requestId"]

    def test_rejects_dot_segment(self):
        adapter = _adapter_with(fake_session([]))

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_meet.add_meet_to_event", {"event_id": ".."}, CREDS)

        assert exc.value.code == BAD_REQUEST
