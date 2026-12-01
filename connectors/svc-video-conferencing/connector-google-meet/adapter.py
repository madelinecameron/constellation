"""Google Meet adapter — pure business logic for the Meet REST API and Calendar API."""

import re
import uuid
from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

MEET_BASE = "https://meet.googleapis.com/v2"
CALENDAR_BASE = "https://www.googleapis.com/calendar/v3"


class GoogleMeetAdapter:
    def __init__(self, session: Optional[requests.Session] = None):
        self._http_factory = lambda base_url: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "google_meet.list_conference_records",
            credentials,
            params={"page_size": 1},
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "google_meet.create_space": self._create_space,
            "google_meet.get_space": self._get_space,
            "google_meet.create_meeting": self._create_meeting,
            "google_meet.get_conference_record": self._get_conference_record,
            "google_meet.list_conference_records": self._list_conference_records,
            "google_meet.list_participants": self._list_participants,
            "google_meet.list_recordings": self._list_recordings,
            "google_meet.list_transcripts": self._list_transcripts,
            "google_meet.list_participant_sessions": self._list_participant_sessions,
            "google_meet.list_transcript_entries": self._list_transcript_entries,
            "google_meet.end_active_conference": self._end_active_conference,
            "google_meet.update_space": self._update_space,
            "google_meet.list_space_members": self._list_space_members,
            "google_meet.get_space_member": self._get_space_member,
            "google_meet.create_space_member": self._create_space_member,
            "google_meet.update_space_member": self._update_space_member,
            "google_meet.delete_space_member": self._delete_space_member,
            "google_meet.batch_update_space_members": self._batch_update_space_members,
            "google_meet.get_participant": self._get_participant,
            "google_meet.get_participant_session": self._get_participant_session,
            "google_meet.get_recording": self._get_recording,
            "google_meet.get_transcript": self._get_transcript,
            "google_meet.get_transcript_entry": self._get_transcript_entry,
            "google_meet.list_smart_notes": self._list_smart_notes,
            "google_meet.get_smart_note": self._get_smart_note,
            "google_meet.add_meet_to_event": self._add_meet_to_event,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _meet(self) -> HTTPClient:
        return self._http_factory(MEET_BASE)

    def _calendar(self) -> HTTPClient:
        return self._http_factory(CALENDAR_BASE)

    @staticmethod
    def _auth_headers(credentials: dict) -> dict:
        return {"Authorization": f"Bearer {credentials['access_token']}"}

    # --- Meet REST API (v2) capabilities ---

    def _create_space(self, params: dict, credentials: dict) -> dict:
        """Create a new meeting space."""
        body: dict = {}
        config = _space_config(params)
        if config:
            body["config"] = config
        resp = (
            self._meet().post_json(
                "/spaces", json=body, headers=self._auth_headers(credentials)
            )
            or {}
        )
        return {
            "space_name": resp.get("name", ""),
            "meeting_uri": resp.get("meetingUri", ""),
            "meeting_code": resp.get("meetingCode", ""),
        }

    def _get_space(self, params: dict, credentials: dict) -> dict:
        """Get details of a meeting space."""
        space_name = _resource_name(params, "space_name", "spaces")
        resp = self._meet().get_json(
            f"/{space_name}", headers=self._auth_headers(credentials)
        )
        return {
            "space_name": resp.get("name", ""),
            "meeting_uri": resp.get("meetingUri", ""),
            "meeting_code": resp.get("meetingCode", ""),
            "config": resp.get("config", {}),
            "active_conference": resp.get("activeConference", {}),
            "phone_access": resp.get("phoneAccess", []),
            "gateway_sip_access": resp.get("gatewaySipAccess", []),
        }

    def _get_conference_record(self, params: dict, credentials: dict) -> dict:
        """Get a specific conference record."""
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        resp = self._meet().get_json(
            f"/{record_name}", headers=self._auth_headers(credentials)
        )
        return _record(resp)

    def _list_conference_records(self, params: dict, credentials: dict) -> dict:
        """List conference records."""
        resp = self._meet().get_json(
            "/conferenceRecords",
            params=_page_query(params, with_filter=True),
            headers=self._auth_headers(credentials),
        )
        return {
            "records": [_record(r) for r in resp.get("conferenceRecords", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _list_participants(self, params: dict, credentials: dict) -> dict:
        """List participants of a conference record."""
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        resp = self._meet().get_json(
            f"/{record_name}/participants",
            params=_page_query(params, with_filter=True),
            headers=self._auth_headers(credentials),
        )
        return {
            "participants": [_participant(p) for p in resp.get("participants", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_participant(self, params: dict, credentials: dict) -> dict:
        participant_name = _resource_name(
            params, "participant_name", "conferenceRecords", "participants"
        )
        resp = self._meet().get_json(
            f"/{participant_name}", headers=self._auth_headers(credentials)
        )
        return _participant(resp)

    def _list_recordings(self, params: dict, credentials: dict) -> dict:
        """List recordings of a conference record."""
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        resp = self._meet().get_json(
            f"/{record_name}/recordings",
            params=_page_query(params),
            headers=self._auth_headers(credentials),
        )
        return {
            "recordings": [_recording(r) for r in resp.get("recordings", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_recording(self, params: dict, credentials: dict) -> dict:
        recording_name = _resource_name(
            params, "recording_name", "conferenceRecords", "recordings"
        )
        resp = self._meet().get_json(
            f"/{recording_name}", headers=self._auth_headers(credentials)
        )
        return _recording(resp)

    def _list_transcripts(self, params: dict, credentials: dict) -> dict:
        """List transcripts of a conference record."""
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        resp = self._meet().get_json(
            f"/{record_name}/transcripts",
            params=_page_query(params),
            headers=self._auth_headers(credentials),
        )
        return {
            "transcripts": [_transcript(t) for t in resp.get("transcripts", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_transcript(self, params: dict, credentials: dict) -> dict:
        transcript_name = _resource_name(
            params, "transcript_name", "conferenceRecords", "transcripts"
        )
        resp = self._meet().get_json(
            f"/{transcript_name}", headers=self._auth_headers(credentials)
        )
        return _transcript(resp)

    def _list_smart_notes(self, params: dict, credentials: dict) -> dict:
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        resp = self._meet().get_json(
            f"/{record_name}/smartNotes",
            params=_page_query(params),
            headers=self._auth_headers(credentials),
        )
        return {
            "smart_notes": [_smart_note(n) for n in resp.get("smartNotes", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_smart_note(self, params: dict, credentials: dict) -> dict:
        smart_note_name = _resource_name(
            params, "smart_note_name", "conferenceRecords", "smartNotes"
        )
        resp = self._meet().get_json(
            f"/{smart_note_name}", headers=self._auth_headers(credentials)
        )
        return _smart_note(resp)

    def _list_participant_sessions(self, params: dict, credentials: dict) -> dict:
        record_name = _resource_name(params, "record_name", "conferenceRecords")
        participant_name = params["participant_name"]
        if not participant_name.startswith("conferenceRecords/"):
            participant_name = f"{record_name}/participants/{participant_name}"
        participant_name = _resource_name(
            {"participant_name": participant_name},
            "participant_name",
            "conferenceRecords",
            "participants",
        )
        if not participant_name.startswith(f"{record_name}/"):
            raise ExecutionError(
                BAD_REQUEST,
                f"participant {participant_name!r} is not in {record_name!r}",
            )
        resp = self._meet().get_json(
            f"/{participant_name}/participantSessions",
            params=_page_query(params, with_filter=True),
            headers=self._auth_headers(credentials),
        )
        return {
            "participant_sessions": resp.get("participantSessions", []),
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_participant_session(self, params: dict, credentials: dict) -> dict:
        session_name = _resource_name(
            params,
            "participant_session_name",
            "conferenceRecords",
            "participants",
            "participantSessions",
        )
        return self._meet().get_json(
            f"/{session_name}", headers=self._auth_headers(credentials)
        )

    def _list_transcript_entries(self, params: dict, credentials: dict) -> dict:
        transcript_name = _resource_name(
            params, "transcript_name", "conferenceRecords", "transcripts"
        )
        resp = self._meet().get_json(
            f"/{transcript_name}/entries",
            params=_page_query(params),
            headers=self._auth_headers(credentials),
        )
        return {
            "transcript_entries": resp.get("transcriptEntries", []),
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_transcript_entry(self, params: dict, credentials: dict) -> dict:
        entry_name = _resource_name(
            params,
            "entry_name",
            "conferenceRecords",
            "transcripts",
            "entries",
        )
        return self._meet().get_json(
            f"/{entry_name}", headers=self._auth_headers(credentials)
        )

    def _end_active_conference(self, params: dict, credentials: dict) -> dict:
        space_name = _resource_name(params, "space_name", "spaces")
        self._meet().post_json(
            f"/{space_name}:endActiveConference",
            json={},
            headers=self._auth_headers(credentials),
        )
        return {"ended": True, "space_name": space_name}

    def _update_space(self, params: dict, credentials: dict) -> dict:
        space_name = _resource_name(params, "space_name", "spaces")
        body: dict = {}
        config = _space_config(params)
        if config:
            body["config"] = config
        if not body and not params.get("update_mask"):
            raise ExecutionError(BAD_REQUEST, "no fields supplied for update_space")

        query: dict = {}
        if params.get("update_mask"):
            query["updateMask"] = params["update_mask"]

        http_resp = self._meet().patch(
            f"/{space_name}",
            json=body,
            params=query,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        resp = http_resp.json() if http_resp.content else {}
        return {
            "space_name": resp.get("name", ""),
            "config": resp.get("config", {}),
        }

    # --- Space members ---

    def _list_space_members(self, params: dict, credentials: dict) -> dict:
        space_name = _resource_name(params, "space_name", "spaces")
        resp = self._meet().get_json(
            f"/{space_name}/members",
            params=_page_query(params),
            headers=self._auth_headers(credentials),
        )
        return {
            "members": [_member(m) for m in resp.get("members", [])],
            "next_page_token": resp.get("nextPageToken", ""),
        }

    def _get_space_member(self, params: dict, credentials: dict) -> dict:
        member_name = _resource_name(params, "member_name", "spaces", "members")
        resp = self._meet().get_json(
            f"/{member_name}", headers=self._auth_headers(credentials)
        )
        return _member(resp)

    def _create_space_member(self, params: dict, credentials: dict) -> dict:
        space_name = _resource_name(params, "space_name", "spaces")
        body: dict = {"email": params["email"]}
        if params.get("role"):
            body["role"] = params["role"]
        resp = (
            self._meet().post_json(
                f"/{space_name}/members",
                json=body,
                headers=self._auth_headers(credentials),
            )
            or {}
        )
        return _member(resp)

    def _update_space_member(self, params: dict, credentials: dict) -> dict:
        member_name = _resource_name(params, "member_name", "spaces", "members")
        http_resp = self._meet().patch(
            f"/{member_name}",
            json={"role": params["role"]},
            params={"updateMask": "role"},
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return _member(http_resp.json() if http_resp.content else {})

    def _delete_space_member(self, params: dict, credentials: dict) -> dict:
        member_name = _resource_name(params, "member_name", "spaces", "members")
        self._meet().delete(f"/{member_name}", headers=self._auth_headers(credentials))
        return {"deleted": True, "member_name": member_name}

    def _batch_update_space_members(self, params: dict, credentials: dict) -> dict:
        space_name = _resource_name(params, "space_name", "spaces")
        members = params.get("members") or []
        if not members:
            raise ExecutionError(BAD_REQUEST, "members must not be empty")
        requests_body = []
        for entry in members:
            member_name = _resource_name(entry, "member_name", "spaces", "members")
            if not member_name.startswith(f"{space_name}/"):
                raise ExecutionError(
                    BAD_REQUEST, f"member {member_name!r} is not in {space_name!r}"
                )
            requests_body.append(
                {"member": {"name": member_name, "role": entry["role"]}}
            )
        resp = (
            self._meet().post_json(
                f"/{space_name}/members:batchUpdate",
                json={"requests": requests_body, "updateMask": "role"},
                headers=self._auth_headers(credentials),
            )
            or {}
        )
        return {"members": [_member(m) for m in resp.get("members", [])]}

    # --- Calendar API capability (meeting scheduling) ---

    def _create_meeting(self, params: dict, credentials: dict) -> dict:
        """Create a Google Meet meeting via Calendar API."""
        event_body: dict = {
            "summary": params.get("summary", "Meeting"),
            "conferenceData": {
                "createRequest": {
                    "requestId": params.get("request_id") or str(uuid.uuid4()),
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                },
            },
        }
        if params.get("start_time") and params.get("end_time"):
            event_body["start"] = {"dateTime": params["start_time"]}
            event_body["end"] = {"dateTime": params["end_time"]}
        else:
            event_body["start"] = {"dateTime": params.get("start_time", "")}
            event_body["end"] = {"dateTime": params.get("end_time", "")}

        if params.get("attendees"):
            event_body["attendees"] = [
                {"email": email} for email in params["attendees"]
            ]

        calendar_id = _path_segment(params.get("calendar_id", "primary"))
        resp = (
            self._calendar().post_json(
                f"/calendars/{calendar_id}/events",
                json=event_body,
                params={"conferenceDataVersion": 1},
                headers=self._auth_headers(credentials),
            )
            or {}
        )

        return _calendar_meeting(resp)

    def _add_meet_to_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _path_segment(params.get("calendar_id") or "primary")
        event_id = _path_segment(params["event_id"])
        body = {
            "conferenceData": {
                "createRequest": {
                    "requestId": params.get("request_id") or str(uuid.uuid4()),
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                },
            },
        }
        http_resp = self._calendar().patch(
            f"/calendars/{calendar_id}/events/{event_id}",
            json=body,
            params={"conferenceDataVersion": 1},
            headers=self._auth_headers(credentials),
        )
        resp = http_resp.json() if http_resp.content else {}
        result = _calendar_meeting(resp)
        result["conference_status"] = (
            resp.get("conferenceData", {})
            .get("createRequest", {})
            .get("status", {})
            .get("statusCode", "")
        )
        return result


_SEGMENT_RE = re.compile(r"[A-Za-z0-9_\-.~@]+")


def _resource_name(params: dict, key: str, *collections: str) -> str:
    value = params.get(key)
    parts = value.split("/") if isinstance(value, str) else []
    valid = (
        len(parts) == 2 * len(collections)
        and all(parts[2 * i] == c for i, c in enumerate(collections))
        and all(_SEGMENT_RE.fullmatch(p) and p not in (".", "..") for p in parts[1::2])
    )
    if not valid:
        expected = "/".join(f"{c}/{{id}}" for c in collections)
        raise ExecutionError(
            BAD_REQUEST, f"{key} must look like {expected}, got {value!r}"
        )
    return value


def _path_segment(value) -> str:
    if not isinstance(value, str) or not value or value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {value!r}")
    return quote(value, safe="@")


def _page_query(params: dict, with_filter: bool = False) -> dict:
    query: dict = {}
    if params.get("page_size"):
        query["pageSize"] = params["page_size"]
    if params.get("page_token"):
        query["pageToken"] = params["page_token"]
    if with_filter and params.get("filter"):
        query["filter"] = params["filter"]
    return query


def _space_config(params: dict) -> dict:
    config: dict = {}
    if params.get("access_type"):
        config["accessType"] = params["access_type"]
    if params.get("entry_point_access"):
        config["entryPointAccess"] = params["entry_point_access"]
    if params.get("moderation"):
        config["moderation"] = params["moderation"]
    if params.get("attendance_report_generation_type"):
        config["attendanceReportGenerationType"] = params[
            "attendance_report_generation_type"
        ]

    restrictions: dict = {}
    for param, field in (
        ("chat_restriction", "chatRestriction"),
        ("present_restriction", "presentRestriction"),
        ("reaction_restriction", "reactionRestriction"),
        ("default_join_as_viewer_type", "defaultJoinAsViewerType"),
    ):
        if params.get(param):
            restrictions[field] = params[param]
    if restrictions:
        config["moderationRestrictions"] = restrictions

    artifacts: dict = {}
    for param, section, field in (
        ("auto_recording", "recordingConfig", "autoRecordingGeneration"),
        ("auto_transcription", "transcriptionConfig", "autoTranscriptionGeneration"),
        ("auto_smart_notes", "smartNotesConfig", "autoSmartNotesGeneration"),
    ):
        if params.get(param):
            artifacts[section] = {field: params[param]}
    if artifacts:
        config["artifactConfig"] = artifacts
    return config


def _record(r: dict) -> dict:
    return {
        "name": r.get("name", ""),
        "start_time": r.get("startTime", ""),
        "end_time": r.get("endTime", ""),
        "space": r.get("space", ""),
    }


def _participant(p: dict) -> dict:
    return {
        "name": p.get("name", ""),
        "earliest_start_time": p.get("earliestStartTime", ""),
        "latest_end_time": p.get("latestEndTime", ""),
        "signedin_user": p.get("signedinUser", {}),
        "anonymous_user": p.get("anonymousUser", {}),
        "phone_user": p.get("phoneUser", {}),
    }


def _recording(rec: dict) -> dict:
    return {
        "name": rec.get("name", ""),
        "state": rec.get("state", ""),
        "start_time": rec.get("startTime", ""),
        "end_time": rec.get("endTime", ""),
        "drive_destination": rec.get("driveDestination", {}),
    }


def _transcript(t: dict) -> dict:
    return {
        "name": t.get("name", ""),
        "state": t.get("state", ""),
        "start_time": t.get("startTime", ""),
        "end_time": t.get("endTime", ""),
        "docs_destination": t.get("docsDestination", {}),
    }


def _smart_note(n: dict) -> dict:
    return {
        "name": n.get("name", ""),
        "state": n.get("state", ""),
        "start_time": n.get("startTime", ""),
        "end_time": n.get("endTime", ""),
        "docs_destination": n.get("docsDestination", {}),
    }


def _member(m: dict) -> dict:
    return {
        "name": m.get("name", ""),
        "email": m.get("email", ""),
        "role": m.get("role", ""),
        "user": m.get("user", ""),
    }


def _calendar_meeting(resp: dict) -> dict:
    conference_data = resp.get("conferenceData", {})
    meeting_uri = ""
    for ep in conference_data.get("entryPoints", []):
        if ep.get("entryPointType") == "video":
            meeting_uri = ep.get("uri", "")
            break
    return {
        "event_id": resp.get("id", ""),
        "html_link": resp.get("htmlLink", ""),
        "meeting_uri": meeting_uri,
        "conference_id": conference_data.get("conferenceId", ""),
    }
