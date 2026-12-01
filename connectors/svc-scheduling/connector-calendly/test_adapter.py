"""Tests for the Calendly adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, CalendlyAdapter, CalendlyHTTPClient
from capabilities import CAPABILITIES


CREDS = {"access_token": "test-token", "token_type": "Bearer"}

USER_URI = "https://api.calendly.com/users/AAAAAAAAAAAAAAAA"
ORG_URI = "https://api.calendly.com/organizations/BBBBBBBBBBBBBBBB"
EVENT_TYPE_URI = "https://api.calendly.com/event_types/CCCCCCCCCCCCCCCC"
SCHEDULED_EVENT_URI = "https://api.calendly.com/scheduled_events/DDDDDDDDDDDDDDDD"


def _adapter_with(session) -> CalendlyAdapter:
    adapter = CalendlyAdapter()
    bound = session
    adapter._http_factory = lambda session=None: CalendlyHTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


class TestHTTPErrors:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        session = fake_session([FakeResponse(403)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_insufficient_scope_raises_invalid_token(self):
        body = {"title": "Insufficient scope", "required_scopes": ["users:read"]}
        session = fake_session([FakeResponse(403, json_body=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_permission_denied_raises_bad_request(self):
        body = {
            "title": "Permission Denied",
            "message": "Please upgrade to a paid Calendly account",
        }
        session = fake_session([FakeResponse(403, json_body=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_meeting_recaps", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "Please upgrade to a paid Calendly account" in exc.value.message

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.get_scheduled_event",
                {"scheduled_event": SCHEDULED_EVENT_URI},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429; provide enough responses to exhaust retries.
        session = fake_session([FakeResponse(429)] * 10)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        session = fake_session([FakeResponse(500)] * 10)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_current_user", {}, {})
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def test_verify_probes_users_me_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resource": {"uri": "u1"}})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "calendly.get_current_user"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/users/me")

    def test_verify_401_no_fallback(self):
        session = fake_session([FakeResponse(401)])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "calendly.get_current_user"
        )
        assert not cap.get("destructive")


class TestGetCurrentUser:
    def test_returns_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resource": {
                            "uri": USER_URI,
                            "name": "Test User",
                            "email": "test@example.com",
                            "current_organization": ORG_URI,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("calendly.get_current_user", {}, CREDS)
        assert result["user"]["uri"] == USER_URI
        assert result["user"]["current_organization"] == ORG_URI
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer test-token"


class TestListEventTypes:
    def test_lists_for_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "collection": [
                            {
                                "uri": EVENT_TYPE_URI,
                                "name": "30 Minute Meeting",
                                "active": True,
                            }
                        ],
                        "pagination": {"next_page_token": "next-cursor"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("calendly.list_event_types", {"user": USER_URI}, CREDS)
        assert len(result["event_types"]) == 1
        assert result["event_types"][0]["name"] == "30 Minute Meeting"
        assert result["next_page_token"] == "next-cursor"

        params = session.request.call_args.kwargs["params"]
        assert params["user"] == USER_URI

    def test_requires_user_or_org(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_event_types", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetEventType:
    def test_extracts_uuid_from_uri(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"resource": {"uri": EVENT_TYPE_URI, "name": "30 min"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.get_event_type", {"event_type": EVENT_TYPE_URI}, CREDS
        )
        assert result["event_type"]["uri"] == EVENT_TYPE_URI

        url = session.request.call_args.args[1]
        assert url.endswith("/event_types/CCCCCCCCCCCCCCCC")

    def test_missing_uri(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_event_type", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListScheduledEvents:
    def test_passes_time_range(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "collection": [
                            {"uri": SCHEDULED_EVENT_URI, "status": "active"}
                        ],
                        "pagination": {"next_page_token": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.list_scheduled_events",
            {
                "user": USER_URI,
                "min_start_time": "2026-05-01T00:00:00Z",
                "max_start_time": "2026-05-31T23:59:59Z",
                "status": "active",
            },
            CREDS,
        )
        assert len(result["scheduled_events"]) == 1

        params = session.request.call_args.kwargs["params"]
        assert params["min_start_time"] == "2026-05-01T00:00:00Z"
        assert params["max_start_time"] == "2026-05-31T23:59:59Z"
        assert params["status"] == "active"


class TestGetScheduledEvent:
    def test_returns_event(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resource": {"uri": SCHEDULED_EVENT_URI, "status": "active"}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.get_scheduled_event",
            {"scheduled_event": SCHEDULED_EVENT_URI},
            CREDS,
        )
        assert result["scheduled_event"]["uri"] == SCHEDULED_EVENT_URI


class TestListEventInvitees:
    def test_returns_invitees(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "collection": [
                            {
                                "uri": "https://api.calendly.com/scheduled_events/D/invitees/E",
                                "email": "guest@example.com",
                                "status": "active",
                            }
                        ],
                        "pagination": {"next_page_token": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.list_event_invitees",
            {"scheduled_event": SCHEDULED_EVENT_URI},
            CREDS,
        )
        assert len(result["invitees"]) == 1
        assert result["invitees"][0]["email"] == "guest@example.com"

    def test_missing_uri(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_event_invitees", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCancelEvent:
    def test_cancels_with_reason(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "resource": {
                            "canceled_by": "Test User",
                            "reason": "Conflict",
                            "canceler_type": "host",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.cancel_event",
            {"scheduled_event": SCHEDULED_EVENT_URI, "reason": "Conflict"},
            CREDS,
        )
        assert result["cancellation"]["reason"] == "Conflict"

        call = session.request.call_args
        method = call.args[0]
        url = call.args[1]
        body = call.kwargs["json"]
        assert method == "POST"
        assert url.endswith("/scheduled_events/DDDDDDDDDDDDDDDD/cancellation")
        assert body == {"reason": "Conflict"}

    def test_missing_uri(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.cancel_event", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListOrganizationMemberships:
    def test_returns_memberships(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "collection": [
                            {
                                "uri": "https://api.calendly.com/organization_memberships/M",
                                "role": "admin",
                                "user": {"uri": USER_URI, "name": "Admin"},
                                "organization": ORG_URI,
                            }
                        ],
                        "pagination": {"next_page_token": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.list_organization_memberships",
            {"organization": ORG_URI},
            CREDS,
        )
        assert len(result["memberships"]) == 1
        assert result["memberships"][0]["user"]["uri"] == USER_URI


class TestCreateSchedulingLink:
    def test_creates_link(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "resource": {
                            "booking_url": "https://calendly.com/d/single-use-xyz",
                            "owner": EVENT_TYPE_URI,
                            "owner_type": "EventType",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.create_single_use_scheduling_link",
            {"owner": EVENT_TYPE_URI},
            CREDS,
        )
        assert result["scheduling_link"]["booking_url"].startswith(
            "https://calendly.com/"
        )

        body = session.request.call_args.kwargs["json"]
        assert body == {
            "max_event_count": 1,
            "owner": EVENT_TYPE_URI,
            "owner_type": "EventType",
        }

    def test_missing_owner(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.create_single_use_scheduling_link", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListWebhookSubscriptions:
    def test_lists_org_subscriptions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "collection": [
                            {
                                "uri": "https://api.calendly.com/webhook_subscriptions/W",
                                "callback_url": "https://example.com/hook",
                                "events": ["invitee.created"],
                            }
                        ],
                        "pagination": {"next_page_token": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.list_webhook_subscriptions",
            {"organization": ORG_URI},
            CREDS,
        )
        assert len(result["webhook_subscriptions"]) == 1

        params = session.request.call_args.kwargs["params"]
        assert params["organization"] == ORG_URI
        assert params["scope"] == "organization"

    def test_missing_org(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_webhook_subscriptions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


WEBHOOK_URI = "https://api.calendly.com/webhook_subscriptions/EEEEEEEEEEEEEEEE"


class TestCreateWebhookSubscription:
    def test_creates_subscription(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "resource": {
                            "uri": WEBHOOK_URI,
                            "callback_url": "https://example.com/hook",
                            "events": ["invitee.created"],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.create_webhook_subscription",
            {
                "url": "https://example.com/hook",
                "events": ["invitee.created"],
                "organization": ORG_URI,
                "signing_key": "shh",
                "confirm": True,
            },
            CREDS,
        )
        assert result["webhook_subscription"]["uri"] == WEBHOOK_URI

        call = session.request.call_args
        assert call.args[0] == "POST"
        body = call.kwargs["json"]
        assert body["url"] == "https://example.com/hook"
        assert body["events"] == ["invitee.created"]
        assert body["organization"] == ORG_URI
        assert body["scope"] == "organization"
        assert body["signing_key"] == "shh"

    def test_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_webhook_subscription",
                {
                    "url": "https://example.com/hook",
                    "events": ["invitee.created"],
                    "organization": ORG_URI,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_url(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_webhook_subscription",
                {
                    "events": ["invitee.created"],
                    "organization": ORG_URI,
                    "confirm": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_events(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_webhook_subscription",
                {
                    "url": "https://example.com/hook",
                    "organization": ORG_URI,
                    "confirm": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteWebhookSubscription:
    def test_deletes(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "calendly.delete_webhook_subscription",
            {"webhook_id": WEBHOOK_URI, "confirm": True},
            CREDS,
        )
        assert result == {"deleted": True, "webhook_id": WEBHOOK_URI}

        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/webhook_subscriptions/EEEEEEEEEEEEEEEE")

    def test_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_webhook_subscription",
                {"webhook_id": WEBHOOK_URI},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_id(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_webhook_subscription",
                {"confirm": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestIdentifierValidation:
    @pytest.mark.parametrize(
        "uri",
        [
            "https://api.calendly.com/scheduled_events/abc?x=1",
            "https://api.calendly.com/scheduled_events/abc%2F..",
            "https://api.calendly.com/scheduled_events/..",
            "abc#frag",
            "abc\n",
        ],
    )
    def test_rejects_unsafe_path_segment(self, uri):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.get_scheduled_event",
                {"scheduled_event": uri},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


def _single(status=200, body=None):
    session = fake_session([FakeResponse(status, json_body=body)])
    return session, _adapter_with(session)


def _sent(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


MEMBERSHIP_URI = "https://api.calendly.com/organization_memberships/MMMMMMMMMMMMMMMM"
TEAM_URI = "https://api.calendly.com/teams/TTTTTTTT"
INVITATION_URI = (
    "https://api.calendly.com/organizations/BBBBBBBBBBBBBBBB/invitations/IIIIIIII"
)


class TestUsersAndOrganizations:
    def test_get_user(self):
        session, adapter = _single(body={"resource": {"uri": USER_URI}})
        result = adapter.execute("calendly.get_user", {"user": USER_URI}, CREDS)
        assert result == {"user": {"uri": USER_URI}}
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/users/AAAAAAAAAAAAAAAA"

    def test_get_user_requires_uri(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_user", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_organization(self):
        session, adapter = _single(body={"resource": {"uri": ORG_URI, "plan": "teams"}})
        result = adapter.execute(
            "calendly.get_organization", {"organization": ORG_URI}, CREDS
        )
        assert result["organization"]["plan"] == "teams"
        assert _sent(session)[1] == f"{API_BASE}/organizations/BBBBBBBBBBBBBBBB"

    def test_list_teams(self):
        team = {"uri": TEAM_URI, "name": "Sales"}
        session, adapter = _single(
            body={"collection": [team], "pagination": {"next_page_token": "t2"}}
        )
        result = adapter.execute(
            "calendly.list_teams", {"user": USER_URI, "count": 10}, CREDS
        )
        assert result == {"teams": [team], "next_page_token": "t2"}
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/teams"
        assert kwargs["params"] == {"count": 10, "user": USER_URI}

    def test_list_teams_without_filter(self):
        session, adapter = _single(body={"collection": [], "pagination": {}})
        adapter.execute("calendly.list_teams", {}, CREDS)
        assert _sent(session)[2]["params"] == {"count": 25}

    def test_get_team(self):
        session, adapter = _single(body={"resource": {"uri": TEAM_URI}})
        result = adapter.execute("calendly.get_team", {"team": TEAM_URI}, CREDS)
        assert result == {"team": {"uri": TEAM_URI}}
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/teams/TTTTTTTT"

    def test_get_team_rejects_unsafe_id(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_team", {"team": "../users/me?x=1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_organization_membership(self):
        session, adapter = _single(
            body={"resource": {"uri": MEMBERSHIP_URI, "role": "admin"}}
        )
        result = adapter.execute(
            "calendly.get_organization_membership",
            {"membership": MEMBERSHIP_URI},
            CREDS,
        )
        assert result["membership"]["role"] == "admin"
        assert _sent(session)[1].endswith("/organization_memberships/MMMMMMMMMMMMMMMM")

    def test_list_memberships_passes_role(self):
        session, adapter = _single(body={"collection": [], "pagination": {}})
        adapter.execute(
            "calendly.list_organization_memberships",
            {"organization": ORG_URI, "role": "admin"},
            CREDS,
        )
        assert _sent(session)[2]["params"]["role"] == "admin"

    def test_remove_membership(self):
        session, adapter = _single(204)
        result = adapter.execute(
            "calendly.remove_organization_membership",
            {"membership": MEMBERSHIP_URI, "confirm": True},
            CREDS,
        )
        assert result == {"removed": True, "membership": MEMBERSHIP_URI}
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/organization_memberships/MMMMMMMMMMMMMMMM")

    def test_remove_membership_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.remove_organization_membership",
                {"membership": MEMBERSHIP_URI},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_invitations(self):
        session, adapter = _single(
            body={
                "collection": [{"uri": INVITATION_URI, "status": "pending"}],
                "pagination": {"next_page_token": "nxt"},
            }
        )
        result = adapter.execute(
            "calendly.list_organization_invitations",
            {"organization": ORG_URI, "status": "pending", "count": 10},
            CREDS,
        )
        assert result["invitations"][0]["uri"] == INVITATION_URI
        assert result["next_page_token"] == "nxt"
        _, url, kwargs = _sent(session)
        assert url.endswith("/organizations/BBBBBBBBBBBBBBBB/invitations")
        assert kwargs["params"] == {"count": 10, "status": "pending"}

    def test_get_invitation_parses_nested_uri(self):
        session, adapter = _single(body={"resource": {"uri": INVITATION_URI}})
        result = adapter.execute(
            "calendly.get_organization_invitation",
            {"invitation": INVITATION_URI},
            CREDS,
        )
        assert result["invitation"]["uri"] == INVITATION_URI
        assert _sent(session)[1] == (
            f"{API_BASE}/organizations/BBBBBBBBBBBBBBBB/invitations/IIIIIIII"
        )

    def test_get_invitation_rejects_malformed_uri(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.get_organization_invitation",
                {"invitation": "https://api.calendly.com/organizations/B"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_invitation(self):
        session, adapter = _single(
            201, {"resource": {"uri": INVITATION_URI, "email": "new@example.com"}}
        )
        result = adapter.execute(
            "calendly.create_organization_invitation",
            {"organization": ORG_URI, "email": "new@example.com"},
            CREDS,
        )
        assert result["invitation"]["email"] == "new@example.com"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/organizations/BBBBBBBBBBBBBBBB/invitations")
        assert kwargs["json"] == {"email": "new@example.com"}

    def test_create_invitation_requires_email(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_organization_invitation",
                {"organization": ORG_URI},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_revoke_invitation(self):
        session, adapter = _single(204)
        result = adapter.execute(
            "calendly.revoke_organization_invitation",
            {"invitation": INVITATION_URI, "confirm": True},
            CREDS,
        )
        assert result == {"revoked": True, "invitation": INVITATION_URI}
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/organizations/BBBBBBBBBBBBBBBB/invitations/IIIIIIII")


SCHEDULE_URI = "https://api.calendly.com/user_availability_schedules/SSSSSSSS"


class TestEventTypesAndAvailability:
    def test_list_event_types_new_filters(self):
        session, adapter = _single(body={"collection": [], "pagination": {}})
        adapter.execute(
            "calendly.list_event_types",
            {
                "user": USER_URI,
                "admin_managed": False,
                "user_availability_schedule": SCHEDULE_URI,
                "sort": "name:asc",
            },
            CREDS,
        )
        params = _sent(session)[2]["params"]
        assert params["admin_managed"] == "false"
        assert params["user_availability_schedule"] == SCHEDULE_URI
        assert params["sort"] == "name:asc"

    def test_create_event_type(self):
        session, adapter = _single(201, {"resource": {"uri": EVENT_TYPE_URI}})
        result = adapter.execute(
            "calendly.create_event_type",
            {
                "owner": USER_URI,
                "name": "Intro",
                "duration": 30,
                "locations": [{"kind": "zoom_conference"}],
                "ignored": "x",
            },
            CREDS,
        )
        assert result == {"event_type": {"uri": EVENT_TYPE_URI}}
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/event_types"
        assert kwargs["json"] == {
            "owner": USER_URI,
            "name": "Intro",
            "duration": 30,
            "locations": [{"kind": "zoom_conference"}],
        }

    def test_create_event_type_requires_name(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.create_event_type", {"owner": USER_URI}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_event_type(self):
        session, adapter = _single(body={"resource": {"active": False}})
        result = adapter.execute(
            "calendly.update_event_type",
            {"event_type": EVENT_TYPE_URI, "user": USER_URI, "active": False},
            CREDS,
        )
        assert result["event_type"]["active"] is False
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/event_types/CCCCCCCCCCCCCCCC")
        assert kwargs["json"] == {"active": False}

    def test_update_event_type_requires_a_field(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.update_event_type", {"event_type": EVENT_TYPE_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_available_times(self):
        session, adapter = _single(
            body={"collection": [{"start_time": "2026-11-02T09:00:00Z"}]}
        )
        result = adapter.execute(
            "calendly.list_event_type_available_times",
            {
                "event_type": EVENT_TYPE_URI,
                "start_time": "2026-11-02T00:00:00Z",
                "end_time": "2026-11-05T00:00:00Z",
            },
            CREDS,
        )
        assert result == {"available_times": [{"start_time": "2026-11-02T09:00:00Z"}]}
        _, url, kwargs = _sent(session)
        assert url.endswith("/event_type_available_times")
        assert kwargs["params"] == {
            "event_type": EVENT_TYPE_URI,
            "start_time": "2026-11-02T00:00:00Z",
            "end_time": "2026-11-05T00:00:00Z",
        }

    def test_available_times_requires_range(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.list_event_type_available_times",
                {"event_type": EVENT_TYPE_URI, "start_time": "2026-11-02T00:00:00Z"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_event_type_hosts(self):
        session, adapter = _single(
            body={
                "collection": [{"member": {"uri": USER_URI}}],
                "pagination": {"next_page_token": None},
            }
        )
        result = adapter.execute(
            "calendly.list_event_type_hosts", {"event_type": EVENT_TYPE_URI}, CREDS
        )
        assert result["hosts"][0]["member"]["uri"] == USER_URI
        _, url, kwargs = _sent(session)
        assert url.endswith("/event_type_memberships")
        assert kwargs["params"] == {"count": 25, "event_type": EVENT_TYPE_URI}

    def test_create_one_off_event_type(self):
        session, adapter = _single(201, {"resource": {"uri": EVENT_TYPE_URI}})
        date_setting = {
            "type": "date_range",
            "start_date": "2026-11-02",
            "end_date": "2026-11-06",
        }
        adapter.execute(
            "calendly.create_one_off_event_type",
            {
                "name": "Board sync",
                "host": USER_URI,
                "duration": 45,
                "date_setting": date_setting,
                "location": {"kind": "google_conference"},
            },
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/one_off_event_types")
        assert kwargs["json"] == {
            "name": "Board sync",
            "host": USER_URI,
            "duration": 45,
            "date_setting": date_setting,
            "location": {"kind": "google_conference"},
        }

    def test_one_off_requires_date_setting(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_one_off_event_type",
                {"name": "x", "host": USER_URI, "duration": 30},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_share(self):
        session, adapter = _single(
            201, {"resource": {"scheduling_url": "https://calendly.com/d/abc"}}
        )
        result = adapter.execute(
            "calendly.create_share",
            {"event_type": EVENT_TYPE_URI, "duration": 15, "hide_location": False},
            CREDS,
        )
        assert result["share"]["scheduling_url"] == "https://calendly.com/d/abc"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/shares")
        assert kwargs["json"] == {
            "event_type": EVENT_TYPE_URI,
            "duration": 15,
            "hide_location": False,
        }

    def test_list_user_availability_schedules(self):
        session, adapter = _single(body={"collection": [{"uri": SCHEDULE_URI}]})
        result = adapter.execute(
            "calendly.list_user_availability_schedules", {"user": USER_URI}, CREDS
        )
        assert result == {"availability_schedules": [{"uri": SCHEDULE_URI}]}
        _, url, kwargs = _sent(session)
        assert url.endswith("/user_availability_schedules")
        assert kwargs["params"] == {"user": USER_URI}

    def test_get_user_availability_schedule(self):
        session, adapter = _single(body={"resource": {"uri": SCHEDULE_URI}})
        result = adapter.execute(
            "calendly.get_user_availability_schedule",
            {"availability_schedule": SCHEDULE_URI},
            CREDS,
        )
        assert result["availability_schedule"]["uri"] == SCHEDULE_URI
        assert _sent(session)[1].endswith("/user_availability_schedules/SSSSSSSS")

    def test_list_user_busy_times(self):
        session, adapter = _single(body={"collection": [{"type": "calendly"}]})
        result = adapter.execute(
            "calendly.list_user_busy_times",
            {
                "user": USER_URI,
                "start_time": "2026-11-02T00:00:00Z",
                "end_time": "2026-11-03T00:00:00Z",
            },
            CREDS,
        )
        assert result == {"busy_times": [{"type": "calendly"}]}
        _, url, kwargs = _sent(session)
        assert url.endswith("/user_busy_times")
        assert kwargs["params"]["user"] == USER_URI

    def test_list_event_type_availability_schedules(self):
        session, adapter = _single(
            body={"collection": [{"timezone": "UTC"}], "pagination": {}}
        )
        result = adapter.execute(
            "calendly.list_event_type_availability_schedules",
            {"event_type": EVENT_TYPE_URI},
            CREDS,
        )
        assert result["availability_schedules"] == [{"timezone": "UTC"}]
        _, url, kwargs = _sent(session)
        assert url.endswith("/event_type_availability_schedules")
        assert kwargs["params"] == {"event_type": EVENT_TYPE_URI}

    def test_update_event_type_availability_schedules(self):
        session, adapter = _single(body={"resource": {"timezone": "UTC"}})
        rule = {
            "timezone": "UTC",
            "rules": [
                {
                    "type": "wday",
                    "wday": "monday",
                    "intervals": [{"from": "09:00", "to": "17:00"}],
                }
            ],
        }
        result = adapter.execute(
            "calendly.update_event_type_availability_schedules",
            {"event_type": EVENT_TYPE_URI, "availability_rule": rule},
            CREDS,
        )
        assert result == {"availability_schedule": {"timezone": "UTC"}}
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/event_type_availability_schedules")
        assert kwargs["params"] == {"event_type": EVENT_TYPE_URI}
        assert kwargs["json"] == {"availability_rule": rule}

    def test_update_event_type_availability_for_another_user(self):
        session, adapter = _single(body={"resource": {}})
        rule = {"timezone": "UTC", "user": USER_URI}
        adapter.execute(
            "calendly.update_event_type_availability_schedules",
            {"event_type": EVENT_TYPE_URI, "availability_rule": rule},
            CREDS,
        )
        assert _sent(session)[2]["json"]["availability_rule"]["user"] == USER_URI


INVITEE_URI = (
    "https://api.calendly.com/scheduled_events/DDDDDDDDDDDDDDDD/invitees/FFFFFFFF"
)
NO_SHOW_URI = "https://api.calendly.com/invitee_no_shows/NNNNNNNN"


class TestInviteesAndNoShows:
    def test_list_scheduled_events_passes_group(self):
        session, adapter = _single(body={"collection": [], "pagination": {}})
        adapter.execute(
            "calendly.list_scheduled_events",
            {"organization": ORG_URI, "group": "https://api.calendly.com/groups/G"},
            CREDS,
        )
        assert (
            _sent(session)[2]["params"]["group"] == "https://api.calendly.com/groups/G"
        )

    def test_get_event_invitee(self):
        session, adapter = _single(body={"resource": {"uri": INVITEE_URI}})
        result = adapter.execute(
            "calendly.get_event_invitee", {"invitee": INVITEE_URI}, CREDS
        )
        assert result == {"invitee": {"uri": INVITEE_URI}}
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/scheduled_events/DDDDDDDDDDDDDDDD/invitees/FFFFFFFF"

    def test_get_event_invitee_rejects_bare_id(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.get_event_invitee", {"invitee": "FFFF"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_event_invitee(self):
        session, adapter = _single(201, {"resource": {"uri": INVITEE_URI}})
        invitee = {
            "name": "Guest",
            "email": "guest@example.com",
            "timezone": "Europe/Copenhagen",
        }
        result = adapter.execute(
            "calendly.create_event_invitee",
            {
                "event_type": EVENT_TYPE_URI,
                "user": USER_URI,
                "start_time": "2026-11-02T09:00:00Z",
                "invitee": invitee,
                "location": {"kind": "zoom_conference"},
                "event_guests": ["other@example.com"],
            },
            CREDS,
        )
        assert result == {"invitee": {"uri": INVITEE_URI}}
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/invitees"
        assert kwargs["json"] == {
            "event_type": EVENT_TYPE_URI,
            "start_time": "2026-11-02T09:00:00Z",
            "invitee": invitee,
            "location": {"kind": "zoom_conference"},
            "event_guests": ["other@example.com"],
        }

    @pytest.mark.parametrize(
        "invitee",
        [{"email": "guest@example.com"}, {"timezone": "UTC"}, "guest@example.com"],
    )
    def test_create_event_invitee_requires_email_and_timezone(self, invitee):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.create_event_invitee",
                {
                    "event_type": EVENT_TYPE_URI,
                    "start_time": "2026-11-02T09:00:00Z",
                    "invitee": invitee,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_invitee_no_show(self):
        session, adapter = _single(201, {"resource": {"uri": NO_SHOW_URI}})
        result = adapter.execute(
            "calendly.create_invitee_no_show", {"invitee": INVITEE_URI}, CREDS
        )
        assert result == {"no_show": {"uri": NO_SHOW_URI}}
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/invitee_no_shows")
        assert kwargs["json"] == {"invitee": INVITEE_URI}

    def test_get_invitee_no_show(self):
        session, adapter = _single(body={"resource": {"uri": NO_SHOW_URI}})
        result = adapter.execute(
            "calendly.get_invitee_no_show", {"no_show": NO_SHOW_URI}, CREDS
        )
        assert result["no_show"]["uri"] == NO_SHOW_URI
        assert _sent(session)[1].endswith("/invitee_no_shows/NNNNNNNN")

    def test_delete_invitee_no_show(self):
        session, adapter = _single(204)
        result = adapter.execute(
            "calendly.delete_invitee_no_show",
            {"no_show": NO_SHOW_URI, "confirm": True},
            CREDS,
        )
        assert result == {"deleted": True, "no_show": NO_SHOW_URI}
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/invitee_no_shows/NNNNNNNN")

    def test_delete_invitee_no_show_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_invitee_no_show", {"no_show": NO_SHOW_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


GROUP_URI = "https://api.calendly.com/groups/GGGGGGGG"
FORM_URI = "https://api.calendly.com/routing_forms/RRRRRRRR"


class TestGroupsRoutingFormsLocations:
    def test_list_groups(self):
        session, adapter = _single(
            body={
                "collection": [{"uri": GROUP_URI, "name": "Sales"}],
                "pagination": {"next_page_token": "n2"},
            }
        )
        result = adapter.execute(
            "calendly.list_groups", {"organization": ORG_URI, "count": 5}, CREDS
        )
        assert result == {
            "groups": [{"uri": GROUP_URI, "name": "Sales"}],
            "next_page_token": "n2",
        }
        _, url, kwargs = _sent(session)
        assert url == f"{API_BASE}/groups"
        assert kwargs["params"] == {"count": 5, "organization": ORG_URI}

    def test_list_groups_requires_org(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_groups", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_group(self):
        session, adapter = _single(body={"resource": {"uri": GROUP_URI}})
        result = adapter.execute("calendly.get_group", {"group": GROUP_URI}, CREDS)
        assert result == {"group": {"uri": GROUP_URI}}
        assert _sent(session)[1].endswith("/groups/GGGGGGGG")

    def test_list_group_relationships(self):
        session, adapter = _single(body={"collection": [{"role": "admin"}]})
        result = adapter.execute(
            "calendly.list_group_relationships", {"group": GROUP_URI}, CREDS
        )
        assert result["group_relationships"] == [{"role": "admin"}]
        _, url, kwargs = _sent(session)
        assert url.endswith("/group_relationships")
        assert kwargs["params"] == {"count": 25, "group": GROUP_URI}

    def test_list_group_relationships_requires_filter(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.list_group_relationships", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_group_relationship(self):
        uri = "https://api.calendly.com/group_relationships/QQQQ"
        session, adapter = _single(body={"resource": {"uri": uri}})
        result = adapter.execute(
            "calendly.get_group_relationship", {"group_relationship": uri}, CREDS
        )
        assert result["group_relationship"]["uri"] == uri
        assert _sent(session)[1].endswith("/group_relationships/QQQQ")

    def test_list_routing_forms(self):
        session, adapter = _single(
            body={"collection": [{"uri": FORM_URI}], "pagination": {}}
        )
        result = adapter.execute(
            "calendly.list_routing_forms", {"organization": ORG_URI}, CREDS
        )
        assert result["routing_forms"] == [{"uri": FORM_URI}]
        _, url, kwargs = _sent(session)
        assert url.endswith("/routing_forms")
        assert kwargs["params"]["organization"] == ORG_URI

    def test_get_routing_form(self):
        session, adapter = _single(body={"resource": {"uri": FORM_URI}})
        result = adapter.execute(
            "calendly.get_routing_form", {"routing_form": FORM_URI}, CREDS
        )
        assert result == {"routing_form": {"uri": FORM_URI}}
        assert _sent(session)[1].endswith("/routing_forms/RRRRRRRR")

    def test_list_routing_form_submissions_maps_form(self):
        session, adapter = _single(
            body={"collection": [{"uri": "s"}], "pagination": {"next_page_token": "p"}}
        )
        result = adapter.execute(
            "calendly.list_routing_form_submissions",
            {"routing_form": FORM_URI, "sort": "created_at:asc"},
            CREDS,
        )
        assert result == {"submissions": [{"uri": "s"}], "next_page_token": "p"}
        _, url, kwargs = _sent(session)
        assert url.endswith("/routing_form_submissions")
        assert kwargs["params"] == {
            "count": 25,
            "sort": "created_at:asc",
            "form": FORM_URI,
        }

    def test_get_routing_form_submission(self):
        uri = "https://api.calendly.com/routing_form_submissions/UUUU"
        session, adapter = _single(body={"resource": {"uri": uri}})
        result = adapter.execute(
            "calendly.get_routing_form_submission", {"submission": uri}, CREDS
        )
        assert result == {"submission": {"uri": uri}}
        assert _sent(session)[1].endswith("/routing_form_submissions/UUUU")

    def test_list_user_meeting_locations(self):
        session, adapter = _single(body={"collection": [{"kind": "zoom_conference"}]})
        result = adapter.execute(
            "calendly.list_user_meeting_locations", {"user": USER_URI}, CREDS
        )
        assert result == {"locations": [{"kind": "zoom_conference"}]}
        _, url, kwargs = _sent(session)
        assert url == f"{API_BASE}/locations"
        assert kwargs["params"] == {"user": USER_URI}


class TestWebhookExtensions:
    def test_get_webhook_subscription_scrubs_signing_key(self):
        session, adapter = _single(
            body={"resource": {"uri": WEBHOOK_URI, "signing_key": "secret"}}
        )
        result = adapter.execute(
            "calendly.get_webhook_subscription", {"webhook_id": WEBHOOK_URI}, CREDS
        )
        assert result == {"webhook_subscription": {"uri": WEBHOOK_URI}}
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/webhook_subscriptions/EEEEEEEEEEEEEEEE")

    def test_list_scrubs_signing_key_and_passes_group(self):
        session, adapter = _single(
            body={
                "collection": [{"uri": WEBHOOK_URI, "signing_key": "secret"}],
                "pagination": {},
            }
        )
        result = adapter.execute(
            "calendly.list_webhook_subscriptions",
            {"organization": ORG_URI, "scope": "group", "group": GROUP_URI},
            CREDS,
        )
        assert result["webhook_subscriptions"] == [{"uri": WEBHOOK_URI}]
        params = _sent(session)[2]["params"]
        assert params["scope"] == "group"
        assert params["group"] == GROUP_URI

    def test_create_group_scope_scrubs_signing_key(self):
        session, adapter = _single(
            201, {"resource": {"uri": WEBHOOK_URI, "signing_key": "shh"}}
        )
        result = adapter.execute(
            "calendly.create_webhook_subscription",
            {
                "url": "https://example.com/hook",
                "events": ["contact.created"],
                "organization": ORG_URI,
                "scope": "group",
                "group": GROUP_URI,
                "confirm": True,
            },
            CREDS,
        )
        assert result == {"webhook_subscription": {"uri": WEBHOOK_URI}}
        body = _sent(session)[2]["json"]
        assert body["scope"] == "group"
        assert body["group"] == GROUP_URI

    def test_get_sample_webhook_data(self):
        sample = {"event": "invitee.created", "payload": {"email": "x@example.com"}}
        session, adapter = _single(body=sample)
        result = adapter.execute(
            "calendly.get_sample_webhook_data",
            {"event": "invitee.created", "organization": ORG_URI},
            CREDS,
        )
        assert result == {"sample": sample}
        _, url, kwargs = _sent(session)
        assert url.endswith("/sample_webhook_data")
        assert kwargs["params"] == {
            "event": "invitee.created",
            "organization": ORG_URI,
            "scope": "organization",
        }

    def test_sample_webhook_data_requires_event(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.get_sample_webhook_data", {"organization": ORG_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAuditAndDataCompliance:
    def test_list_activity_log_joins_arrays(self):
        session, adapter = _single(
            body={
                "collection": [{"action": "Add"}],
                "pagination": {"next_page_token": "p"},
                "total_count": 1,
                "exceeds_max_total_count": False,
                "last_event_time": "2026-10-01T00:00:00Z",
            }
        )
        result = adapter.execute(
            "calendly.list_activity_log_entries",
            {
                "organization": ORG_URI,
                "actor": [USER_URI, "https://api.calendly.com/users/Z"],
                "action": ["Add"],
                "min_occurred_at": "2026-09-01T00:00:00Z",
            },
            CREDS,
        )
        assert result == {
            "entries": [{"action": "Add"}],
            "next_page_token": "p",
            "total_count": 1,
            "exceeds_max_total_count": False,
            "last_event_time": "2026-10-01T00:00:00Z",
        }
        _, url, kwargs = _sent(session)
        assert url.endswith("/activity_log_entries")
        assert kwargs["params"] == {
            "count": 25,
            "organization": ORG_URI,
            "min_occurred_at": "2026-09-01T00:00:00Z",
            "actor": f"{USER_URI},https://api.calendly.com/users/Z",
            "action": "Add",
        }

    def test_list_activity_log_accepts_plain_strings(self):
        session, adapter = _single(body={"collection": [], "pagination": {}})
        adapter.execute(
            "calendly.list_activity_log_entries",
            {"organization": ORG_URI, "actor": USER_URI, "sort": "occurred_at:asc"},
            CREDS,
        )
        params = _sent(session)[2]["params"]
        assert params["actor"] == USER_URI
        assert params["sort"] == "occurred_at:asc"

    def test_activity_log_forbidden_on_non_enterprise(self):
        session, adapter = _single(
            403,
            {
                "title": "Permission Denied",
                "message": "Please upgrade your Calendly account to Enterprise.",
            },
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.list_activity_log_entries", {"organization": ORG_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "Enterprise" in exc.value.message

    def test_list_outgoing_communications(self):
        session, adapter = _single(
            body={"collection": [{"type": "email"}], "pagination": {}, "total_count": 1}
        )
        result = adapter.execute(
            "calendly.list_outgoing_communications", {"organization": ORG_URI}, CREDS
        )
        assert result == {
            "communications": [{"type": "email"}],
            "next_page_token": None,
            "total_count": 1,
        }
        _, url, kwargs = _sent(session)
        assert url.endswith("/outgoing_communications")
        assert kwargs["params"]["organization"] == ORG_URI

    def test_delete_invitee_data(self):
        session, adapter = _single(202)
        result = adapter.execute(
            "calendly.delete_invitee_data",
            {"emails": ["gone@example.com"], "confirm": True},
            CREDS,
        )
        assert result == {"accepted": True, "emails": ["gone@example.com"]}
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/data_compliance/deletion/invitees")
        assert kwargs["json"] == {"emails": ["gone@example.com"]}

    def test_delete_invitee_data_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_invitee_data", {"emails": ["a@example.com"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_scheduled_event_data(self):
        session, adapter = _single(202)
        result = adapter.execute(
            "calendly.delete_scheduled_event_data",
            {
                "start_time": "2025-01-01T00:00:00Z",
                "end_time": "2025-06-01T00:00:00Z",
                "confirm": True,
            },
            CREDS,
        )
        assert result["accepted"] is True
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/data_compliance/deletion/events")
        assert kwargs["json"] == {
            "start_time": "2025-01-01T00:00:00Z",
            "end_time": "2025-06-01T00:00:00Z",
        }

    def test_delete_scheduled_event_data_requires_range(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_scheduled_event_data",
                {"start_time": "2025-01-01T00:00:00Z", "confirm": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


RECAP_URI = "https://api.calendly.com/meeting_recaps/PPPPPPPP"


class TestMeetingRecaps:
    def test_list_recaps(self):
        session, adapter = _single(
            body={"collection": [{"uri": RECAP_URI}], "pagination": {}}
        )
        result = adapter.execute(
            "calendly.list_meeting_recaps",
            {"attendee": "guest@example.com", "status": "available"},
            CREDS,
        )
        assert result == {"recaps": [{"uri": RECAP_URI}], "next_page_token": None}
        _, url, kwargs = _sent(session)
        assert url == f"{API_BASE}/meeting_recaps"
        assert kwargs["params"] == {
            "count": 25,
            "status": "available",
            "attendee": "guest@example.com",
        }

    def test_get_recap(self):
        session, adapter = _single(body={"resource": {"uri": RECAP_URI}})
        result = adapter.execute(
            "calendly.get_meeting_recap", {"recap": RECAP_URI}, CREDS
        )
        assert result == {"recap": {"uri": RECAP_URI}}
        assert _sent(session)[1].endswith("/meeting_recaps/PPPPPPPP")

    def test_get_transcript(self):
        session, adapter = _single(body={"resource": {"text": "Hello"}})
        result = adapter.execute(
            "calendly.get_meeting_recap_transcript", {"recap": RECAP_URI}, CREDS
        )
        assert result == {"transcript": {"text": "Hello"}}
        assert _sent(session)[1].endswith("/meeting_recaps/PPPPPPPP/transcript")

    def test_update_recap(self):
        session, adapter = _single(body={"resource": {"summary_md": "New"}})
        result = adapter.execute(
            "calendly.update_meeting_recap",
            {"recap": RECAP_URI, "summary_md": "New"},
            CREDS,
        )
        assert result == {"recap": {"summary_md": "New"}}
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/meeting_recaps/PPPPPPPP")
        assert kwargs["json"] == {"summary_md": "New"}

    def test_update_recap_clears_section_with_null(self):
        session, adapter = _single(body={"resource": {"action_items_md": None}})
        adapter.execute(
            "calendly.update_meeting_recap",
            {"recap": RECAP_URI, "action_items_md": None},
            CREDS,
        )
        assert _sent(session)[2]["json"] == {"action_items_md": None}

    def test_update_recap_requires_a_field(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.update_meeting_recap", {"recap": RECAP_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_recap(self):
        session, adapter = _single(204)
        result = adapter.execute(
            "calendly.delete_meeting_recap",
            {"recap": RECAP_URI, "confirm": True},
            CREDS,
        )
        assert result == {"deleted": True, "recap": RECAP_URI}
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/meeting_recaps/PPPPPPPP")

    def test_delete_recap_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "calendly.delete_meeting_recap", {"recap": RECAP_URI}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


CONTACT_URI = "https://api.calendly.com/contacts/KKKKKKKK"
FIELD_DEF_URI = "https://api.calendly.com/contacts/custom_field_definitions/JJJJ"


class TestContacts:
    def test_list_contacts(self):
        session, adapter = _single(
            body={
                "collection": [{"uri": CONTACT_URI}],
                "pagination": {"next_page_token": "c2"},
            }
        )
        result = adapter.execute(
            "calendly.list_contacts",
            {"company": "Acme", "exclude": "custom_fields", "count": 50},
            CREDS,
        )
        assert result == {"contacts": [{"uri": CONTACT_URI}], "next_page_token": "c2"}
        _, url, kwargs = _sent(session)
        assert url == f"{API_BASE}/contacts"
        assert kwargs["params"] == {
            "count": 50,
            "company": "Acme",
            "exclude": "custom_fields",
        }

    def test_get_contact(self):
        session, adapter = _single(body={"resource": {"uri": CONTACT_URI}})
        result = adapter.execute(
            "calendly.get_contact", {"contact": CONTACT_URI}, CREDS
        )
        assert result == {"contact": {"uri": CONTACT_URI}}
        _, url, kwargs = _sent(session)
        assert url.endswith("/contacts/KKKKKKKK")
        assert kwargs["params"] == {}

    def test_create_contact(self):
        session, adapter = _single(201, {"resource": {"uri": CONTACT_URI}})
        emails = [{"email": "pat@example.com", "is_primary": True}]
        result = adapter.execute(
            "calendly.create_contact",
            {"name": "Pat", "emails": emails, "company": "Acme"},
            CREDS,
        )
        assert result == {"contact": {"uri": CONTACT_URI}}
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/contacts"
        assert kwargs["json"] == {"name": "Pat", "emails": emails, "company": "Acme"}

    def test_create_contact_requires_emails(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.create_contact", {"name": "Pat"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_contact(self):
        session, adapter = _single(body={"resource": {"job_title": "CTO"}})
        result = adapter.execute(
            "calendly.update_contact",
            {"contact": CONTACT_URI, "job_title": "CTO"},
            CREDS,
        )
        assert result == {"contact": {"job_title": "CTO"}}
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/contacts/KKKKKKKK")
        assert kwargs["json"] == {"job_title": "CTO"}

    def test_update_contact_requires_a_field(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.update_contact", {"contact": CONTACT_URI}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_contact(self):
        session, adapter = _single(204)
        result = adapter.execute(
            "calendly.delete_contact", {"contact": CONTACT_URI, "confirm": True}, CREDS
        )
        assert result == {"deleted": True, "contact": CONTACT_URI}
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/contacts/KKKKKKKK")

    def test_delete_contact_requires_confirm(self):
        adapter = CalendlyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("calendly.delete_contact", {"contact": CONTACT_URI}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_custom_field_definitions(self):
        session, adapter = _single(body={"collection": [{"uri": FIELD_DEF_URI}]})
        result = adapter.execute(
            "calendly.list_contact_custom_field_definitions", {}, CREDS
        )
        assert result == {"custom_field_definitions": [{"uri": FIELD_DEF_URI}]}
        assert _sent(session)[1] == f"{API_BASE}/contacts/custom_field_definitions"

    def test_get_custom_field_definition(self):
        session, adapter = _single(body={"resource": {"uri": FIELD_DEF_URI}})
        result = adapter.execute(
            "calendly.get_contact_custom_field_definition",
            {"custom_field_definition": FIELD_DEF_URI},
            CREDS,
        )
        assert result == {"custom_field_definition": {"uri": FIELD_DEF_URI}}
        assert _sent(session)[1].endswith("/contacts/custom_field_definitions/JJJJ")


def _capability(capability_id):
    return next(c for c in CAPABILITIES if c["capability_id"] == capability_id)


class TestCapabilities:
    def test_every_capability_has_a_handler(self):
        responses = [FakeResponse(200, json_body={}) for _ in CAPABILITIES]
        adapter = _adapter_with(fake_session(responses))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, CREDS)
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    @pytest.mark.parametrize(
        "capability_id",
        ["calendly.get_webhook_subscription", "calendly.delete_webhook_subscription"],
    )
    def test_webhook_picker_passes_organization(self, capability_id):
        props = _capability(capability_id)["parameter_schema"]["properties"]
        assert "organization" in props
        webhook_id = props["webhook_id"]
        assert webhook_id["x-enum-from-args"] == {"organization": "$param:organization"}
        assert webhook_id["x-enum-depends-on"] == ["organization"]
