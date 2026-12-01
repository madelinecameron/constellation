# Google Meet Connector Spec

**Provider ID:** `google_meet`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Create on-demand Meet spaces (Meet REST API v2), schedule Meet-attached calendar events (Google Calendar API v3), and read conference records, participants, recordings, and transcripts from past meetings. Uses the standard Google OAuth client shared with other `FlowGoogleOAuth` providers (gmail, google_calendar, gcp, youtube).

## Provider config

```go
"google_meet": {
    ID:              "google_meet",
    DisplayName:     "Google Meet",
    Description:     "Create Meet spaces and read conference records, recordings, and transcripts",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Reuses the shared Google OAuth client (`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`).
2. In the Google Cloud Console, enable the **Google Meet API** and **Google Calendar API** on the project that owns the OAuth client.
3. Set the OAuth redirect URI to `{host}/v1/integrations/google_meet/connect/callback`.
4. Add the Meet scopes (see Scope options) to the OAuth consent screen's allowed scopes. Both `meetings.space.created` and `meetings.space.readonly` are sensitive scopes — they require Google's verification flow for production use beyond your own workspace.
5. The connector uses raw access tokens (no refresh-token path in-adapter). Refresh is handled by the backend's OAuth token store.

## Capabilities

Meet REST API base: `https://meet.googleapis.com/v2`. Calendar API base: `https://www.googleapis.com/calendar/v3`. Resource names follow Google AIP convention (`spaces/{id}`, `conferenceRecords/{id}`).

### `google_meet.create_space`
- **HTTP:** `POST /spaces` (Meet)
- **Schema:** `{access_type: enum[OPEN, TRUSTED, RESTRICTED]}` plus the optional space config fields listed under `update_space`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes (creates a space).
- Returns `{space_name, meeting_uri, meeting_code}`.

### `google_meet.get_space`
- **HTTP:** `GET /spaces/{name}`
- **Schema:** `{space_name*}`
- **Required scope:** `meetings.space.created`
- Returns `{space_name, meeting_uri, meeting_code, config, active_conference, phone_access, gateway_sip_access}`.

### `google_meet.create_meeting`
- **HTTP:** `POST /calendars/{calendar_id}/events?conferenceDataVersion=1`
- **Schema:** `{summary, start_time* (RFC3339), end_time* (RFC3339), attendees[]: email, calendar_id default 'primary', request_id}`. `request_id` is the conference `createRequest.requestId`; a UUID is generated when omitted.
- **Required scope:** `calendar.events`
- **Destructive:** yes (creates a calendar event and sends invites).
- Creates a Calendar event with `conferenceData.createRequest` → Meet auto-attaches. Returns `{event_id, html_link, meeting_uri, conference_id}`.

### `google_meet.get_conference_record`
- **HTTP:** `GET /conferenceRecords/{name}`
- **Required scope:** `meetings.space.readonly`

### `google_meet.list_conference_records`
- **HTTP:** `GET /conferenceRecords`
- **Schema:** `{page_size (1-100), page_token, filter (e.g. "space.meeting_code=abc-defg-hij")}`
- **Required scope:** `meetings.space.readonly`

### `google_meet.list_participants`
- **HTTP:** `GET /conferenceRecords/{name}/participants`
- **Schema:** `{record_name*, page_size (1-250), page_token, filter}`. Participants split into `signedin_user`, `anonymous_user`, `phone_user`. `filter` accepts `earliest_start_time` / `latest_end_time`, e.g. `latest_end_time IS NULL` for people still in the call.

### `google_meet.list_recordings`
- **HTTP:** `GET /conferenceRecords/{name}/recordings`
- Returns each recording's `drive_destination` (the Drive file IDs of the .mp4).

### `google_meet.list_transcripts`
- **HTTP:** `GET /conferenceRecords/{name}/transcripts`
- Returns each transcript's `docs_destination` (the Google Docs file ID).

### `google_meet.list_participant_sessions`
- **HTTP:** `GET /conferenceRecords/{name}/participants/{participant}/participantSessions`
- **Schema:** `{record_name*, participant_name*, page_size (1-250), page_token, filter}`
- **Required scope:** `meetings.space.readonly`
- Returns per-join-leave sessions (a single participant can have multiple sessions) as Google's raw `ParticipantSession` objects (`name`, `startTime`, `endTime`). `participant_name` may be a leaf id or a full resource name; a full name must belong to `record_name`.

### `google_meet.list_transcript_entries`
- **HTTP:** `GET /conferenceRecords/{name}/transcripts/{transcript}/entries`
- **Schema:** `{transcript_name*, page_size, page_token}`
- **Required scope:** `meetings.space.readonly`
- Returns the actual spoken-text entries inside a transcript as Google's raw `TranscriptEntry` objects (`name`, `participant`, `text`, `languageCode`, `startTime`, `endTime`).

### `google_meet.end_active_conference`
- **HTTP:** `POST /spaces/{name}:endActiveConference`
- **Schema:** `{space_name*}`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes — boots everyone from the active conference in the space.

### `google_meet.update_space`
- **HTTP:** `PATCH /spaces/{name}` (with `updateMask` query param)
- **Schema:** `{space_name*, update_mask, access_type, entry_point_access, moderation, chat_restriction, present_restriction, reaction_restriction, default_join_as_viewer_type, attendance_report_generation_type, auto_recording, auto_transcription, auto_smart_notes}`
- Field mapping: `moderation` -> `config.moderation`; `*_restriction` and `default_join_as_viewer_type` -> `config.moderationRestrictions.*`; `auto_recording` / `auto_transcription` / `auto_smart_notes` -> `config.artifactConfig.{recording,transcription,smartNotes}Config.auto*Generation`.
- **Required scope:** `meetings.space.created` for spaces this app created; `meetings.space.settings` for any other space the user owns.
- Patches space-level config: who can join, moderation, chat/presentation restrictions. `updateMask` (comma-separated field paths, e.g. `config.accessType`) is recommended; `*` updates every field including unset ones.

### `google_meet.get_participant`
- **HTTP:** `GET /conferenceRecords/{record}/participants/{participant}`
- **Schema:** `{participant_name*}`
- **Required scope:** `meetings.space.readonly`
- Same shape as one `list_participants` item.

### `google_meet.get_participant_session`
- **HTTP:** `GET /conferenceRecords/{record}/participants/{participant}/participantSessions/{session}`
- **Schema:** `{participant_session_name*}`
- **Required scope:** `meetings.space.readonly`
- Same shape as one `list_participant_sessions` item.

### `google_meet.get_recording`
- **HTTP:** `GET /conferenceRecords/{record}/recordings/{recording}`
- **Schema:** `{recording_name*}`
- **Required scope:** `meetings.space.readonly`

### `google_meet.get_transcript`
- **HTTP:** `GET /conferenceRecords/{record}/transcripts/{transcript}`
- **Schema:** `{transcript_name*}`
- **Required scope:** `meetings.space.readonly`

### `google_meet.get_transcript_entry`
- **HTTP:** `GET /conferenceRecords/{record}/transcripts/{transcript}/entries/{entry}`
- **Schema:** `{entry_name*}`
- **Required scope:** `meetings.space.readonly`
- Same shape as one `list_transcript_entries` item.

### `google_meet.list_smart_notes`
- **HTTP:** `GET /conferenceRecords/{record}/smartNotes`
- **Schema:** `{record_name*, page_size, page_token}`
- **Required scope:** `meetings.space.readonly`
- "Take notes with Gemini" output. Each item has `docs_destination` pointing at the Google Doc.

### `google_meet.get_smart_note`
- **HTTP:** `GET /conferenceRecords/{record}/smartNotes/{note}`
- **Schema:** `{smart_note_name*}`
- **Required scope:** `meetings.space.readonly`

### `google_meet.list_space_members`
- **HTTP:** `GET /spaces/{space}/members`
- **Schema:** `{space_name*, page_size (1-500), page_token}`
- **Required scope:** `meetings.space.readonly` (also accepted: `meetings.space.created`)
- Returns `{members: [{name, email, role, user}], next_page_token}`.

### `google_meet.get_space_member`
- **HTTP:** `GET /spaces/{space}/members/{member}`
- **Schema:** `{member_name*}`
- **Required scope:** `meetings.space.readonly` (also accepted: `meetings.space.created`)

### `google_meet.create_space_member`
- **HTTP:** `POST /spaces/{space}/members`
- **Schema:** `{space_name*, email*, role: enum[COHOST, ROLE_UNSPECIFIED]}`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes. Members join without knocking; `COHOST` grants host controls.

### `google_meet.update_space_member`
- **HTTP:** `PATCH /spaces/{space}/members/{member}?updateMask=role`
- **Schema:** `{member_name*, role*}`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes.

### `google_meet.delete_space_member`
- **HTTP:** `DELETE /spaces/{space}/members/{member}`
- **Schema:** `{member_name*}`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes. Returns `{deleted: true, member_name}`.

### `google_meet.batch_update_space_members`
- **HTTP:** `POST /spaces/{space}/members:batchUpdate` (body `{requests: [{member: {name, role}}], updateMask: "role"}`)
- **Schema:** `{space_name*, members*: [{member_name*, role*}] (1-500)}`
- **Required scope:** `meetings.space.created`
- **Destructive:** yes. Every member must belong to `space_name`; the adapter rejects mismatches before calling Google.

### `google_meet.add_meet_to_event`
- **HTTP:** `PATCH /calendars/{calendar_id}/events/{event_id}?conferenceDataVersion=1` (Calendar)
- **Schema:** `{event_id*, calendar_id (default primary), request_id}`
- **Required scope:** `calendar.events`
- **Destructive:** yes. Adds a Meet link to an existing event via `conferenceData.createRequest`. `request_id` is the idempotency key; a UUID is generated when omitted. Returns `{event_id, html_link, meeting_uri, conference_id, conference_status}`; `conference_status` is `pending` while Google is still provisioning.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://www.googleapis.com/auth/meetings.space.created` | ✓ | `create_space`, `get_space`, `end_active_conference`, `create_space_member`, `update_space_member`, `delete_space_member`, `batch_update_space_members`, `update_space`, `list_space_members`, `get_space_member` |
| `https://www.googleapis.com/auth/calendar.events` | ✓ | `create_meeting`, `add_meet_to_event` |
| `https://www.googleapis.com/auth/meetings.space.readonly` | ✓ | `get_conference_record`, `list_conference_records`, `list_participants`, `get_participant`, `list_participant_sessions`, `get_participant_session`, `list_recordings`, `get_recording`, `list_transcripts`, `get_transcript`, `list_transcript_entries`, `get_transcript_entry`, `list_smart_notes`, `get_smart_note`, `list_space_members`, `get_space_member` |
| `https://www.googleapis.com/auth/meetings.space.settings` | off | `update_space` |

## Verify method

**Probe:** `google_meet.list_conference_records` with `page_size=1` (`GET /v2/conferenceRecords?pageSize=1`), run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the stored Google OAuth access token. The adapter has no refresh path. The call needs `meetings.space.readonly` or `meetings.space.created`, so a credential granted only `calendar.events` fails verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- Anything else → `UPSTREAM_ERROR`.

## Provider notes

- **`meetings.space.created` is sensitive** in Google's OAuth consent terminology. Apps using it for non-Workspace users go through Google's verification flow before production. Internal Workspace apps skip the gauntlet but only see members of the same Workspace.
- **`meetings.space.readonly` reads recordings + transcripts.** Treat this as a "what was said in every meeting" surface; deny by default for non-trusted agents. Recordings/transcripts are only created if the meeting host enabled them; the API surfaces just the metadata + Drive/Docs pointer.
- **Meet doesn't host the recording — Drive does.** `recordings[].drive_destination` is `{file: "drive/files/<id>"}`. Agents wanting the bytes need a separate Drive read scope.
- **`create_meeting` uses Calendar, not Meet.** Meet-native space creation (`create_space`) makes an instant meeting with no calendar entry. For scheduled meetings, the Calendar `conferenceData.createRequest` path is canonical. The `request_id` provides idempotency on the conference-creation side; the adapter defaults to `"constellation-meet"` if not supplied — operators should override for true idempotency.
- **`filter` on `list_conference_records` is Google AIP filter syntax**, not SQL. Documented filters: `space.meeting_code=...`, `space.name=spaces/...`, time ranges via `start_time > "..."`.
- **No refresh in-adapter.** The connector uses raw access tokens passed via `credentials.access_token`. Backend refresh-token logic owns rotation.
- **Recording state machine.** `recordings[].state` is `STARTED` → `ENDED` → `FILE_GENERATED`. Polling required; no webhook.
- **Resource names are validated.** Every `*_name` param must match the Google resource pattern (e.g. `spaces/{id}/members/{id}`); anything else is rejected as `BAD_REQUEST` before a request is sent. Calendar IDs and event IDs are URL-escaped.
- **Not covered:** the Meet Media API (realtime WebRTC streams, Developer Preview), Google Workspace Events subscriptions for Meet (separate API, Pub/Sub delivery), the Meet Add-ons / Embed SDKs (client-side), and downloading recording or transcript content (Drive/Docs scopes). The rest of the Calendar API belongs to the `google_calendar` connector.
