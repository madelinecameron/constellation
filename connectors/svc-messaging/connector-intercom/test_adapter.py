"""Tests for the Intercom adapter."""

import pytest
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from capabilities import CAPABILITIES
from adapter import (
    DEFAULT_REGION,
    INTERCOM_API_VERSION,
    IntercomAdapter,
    REGION_HOSTS,
)


def _adapter_with(session) -> IntercomAdapter:
    adapter = IntercomAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOKEN", "region": "US"}
    base.update(overrides)
    return base


# ---- auth & region ---------------------------------------------------------


_INTERCOM_DESTRUCTIVE = {
    "intercom.add_contact_subscription",
    "intercom.add_note",
    "intercom.archive_contact",
    "intercom.assign_conversation",
    "intercom.attach_contact_company",
    "intercom.attach_conversation_contact",
    "intercom.block_contact",
    "intercom.cancel_data_export",
    "intercom.close_conversation",
    "intercom.convert_conversation_to_ticket",
    "intercom.convert_visitor",
    "intercom.create_article",
    "intercom.create_collection",
    "intercom.create_contact",
    "intercom.create_contact_note",
    "intercom.create_content_import_source",
    "intercom.create_conversation",
    "intercom.create_data_attribute",
    "intercom.create_data_event_summaries",
    "intercom.create_data_export",
    "intercom.create_external_page",
    "intercom.create_internal_article",
    "intercom.create_news_item",
    "intercom.create_or_update_company",
    "intercom.create_or_update_tag",
    "intercom.create_phone_call_redirect",
    "intercom.create_ticket",
    "intercom.create_ticket_type",
    "intercom.create_ticket_type_attribute",
    "intercom.delete_article",
    "intercom.delete_collection",
    "intercom.delete_company",
    "intercom.delete_contact",
    "intercom.delete_content_import_source",
    "intercom.delete_conversation",
    "intercom.delete_custom_object_instance",
    "intercom.delete_external_page",
    "intercom.delete_internal_article",
    "intercom.delete_news_item",
    "intercom.delete_tag",
    "intercom.delete_ticket",
    "intercom.detach_contact_company",
    "intercom.detach_conversation_contact",
    "intercom.merge_contacts",
    "intercom.redact_conversation_part",
    "intercom.remove_contact_subscription",
    "intercom.reply_conversation",
    "intercom.reply_ticket",
    "intercom.send_outbound_message",
    "intercom.set_admin_away",
    "intercom.submit_data_event",
    "intercom.tag_companies",
    "intercom.tag_contact",
    "intercom.tag_contacts_bulk",
    "intercom.tag_conversation",
    "intercom.tag_ticket",
    "intercom.unarchive_contact",
    "intercom.untag_contact",
    "intercom.untag_ticket",
    "intercom.update_article",
    "intercom.update_collection",
    "intercom.update_company",
    "intercom.update_contact",
    "intercom.update_content_import_source",
    "intercom.update_conversation",
    "intercom.update_data_attribute",
    "intercom.update_external_page",
    "intercom.update_internal_article",
    "intercom.update_news_item",
    "intercom.update_ticket",
    "intercom.update_ticket_type",
    "intercom.update_ticket_type_attribute",
    "intercom.update_visitor",
    "intercom.upsert_custom_object_instance",
}

_ORIGINAL_CAPABILITIES = {
    "intercom.add_note",
    "intercom.assign_conversation",
    "intercom.close_conversation",
    "intercom.create_contact",
    "intercom.create_ticket",
    "intercom.get_article",
    "intercom.get_company",
    "intercom.get_contact",
    "intercom.get_conversation",
    "intercom.get_me",
    "intercom.get_ticket",
    "intercom.list_admins",
    "intercom.list_articles",
    "intercom.list_companies",
    "intercom.list_conversations",
    "intercom.list_segments",
    "intercom.list_tags",
    "intercom.list_teams",
    "intercom.list_ticket_types",
    "intercom.list_tickets",
    "intercom.reply_conversation",
    "intercom.search_articles",
    "intercom.search_contacts",
    "intercom.search_conversations",
    "intercom.send_outbound_message",
    "intercom.tag_conversation",
    "intercom.update_contact",
    "intercom.update_ticket",
}


class TestSpecAudit:
    def test_destructive_flag_matches_spec(self):
        for cap in CAPABILITIES:
            expected = cap["capability_id"] in _INTERCOM_DESTRUCTIVE
            assert bool(cap.get("destructive")) is expected, (
                f"{cap['capability_id']}: destructive mismatch"
            )

    def test_original_capabilities_still_declared(self):
        declared = {cap["capability_id"] for cap in CAPABILITIES}
        assert _ORIGINAL_CAPABILITIES <= declared

    def test_enum_from_references_exist(self):
        known = {cap["capability_id"] for cap in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if isinstance(target, str):
                    assert target in known, f"unknown x-enum-from: {target}"
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        for cap in CAPABILITIES:
            walk(cap.get("parameter_schema", {}))


class TestAuthAndRegion:
    def test_default_region_is_us(self):
        session = fake_session([FakeResponse(200, json_body={"admins": []})])
        adapter = _adapter_with(session)
        adapter.execute("intercom.list_admins", {}, {"access_token": "T"})
        url = session.request.call_args.args[1]
        assert url.startswith(REGION_HOSTS[DEFAULT_REGION])

    def test_eu_region_routing(self):
        session = fake_session([FakeResponse(200, json_body={"admins": []})])
        adapter = _adapter_with(session)
        adapter.execute("intercom.list_admins", {}, _credentials(region="EU"))
        url = session.request.call_args.args[1]
        assert url.startswith(REGION_HOSTS["EU"])

    def test_au_region_routing(self):
        session = fake_session([FakeResponse(200, json_body={"admins": []})])
        adapter = _adapter_with(session)
        adapter.execute("intercom.list_admins", {}, _credentials(region="au"))
        url = session.request.call_args.args[1]
        assert url.startswith(REGION_HOSTS["AU"])

    def test_bearer_header_and_version_pinned(self):
        session = fake_session([FakeResponse(200, json_body={"admins": []})])
        adapter = _adapter_with(session)
        adapter.execute("intercom.list_admins", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOKEN"
        assert headers["Intercom-Version"] == INTERCOM_API_VERSION
        assert headers["Accept"] == "application/json"

    def test_missing_token_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.list_admins", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- resolver feeds --------------------------------------------------------


class TestResolverFeeds:
    def test_list_admins(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "admins": [
                            {
                                "id": "a1",
                                "name": "Riley",
                                "email": "r@x.com",
                                "away_mode_enabled": False,
                                "team_ids": ["t1"],
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("intercom.list_admins", {}, _credentials())
        assert result["admins"][0]["name"] == "Riley"

    def test_list_teams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "teams": [{"id": "t1", "name": "Support", "admin_ids": ["a1"]}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("intercom.list_teams", {}, _credentials())
        assert result["teams"][0]["id"] == "t1"

    def test_list_tags_accepts_data_or_tags_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "tg1", "name": "VIP"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("intercom.list_tags", {}, _credentials())
        assert result["tags"][0]["name"] == "VIP"


# ---- conversations: read ---------------------------------------------------


class TestConversationsRead:
    def test_list_conversations_passes_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "conversations": [
                            {
                                "id": "c1",
                                "state": "open",
                                "open": True,
                                "contacts": {
                                    "contacts": [{"id": "u1", "email": "u@x"}]
                                },
                                "tags": {"tags": []},
                            }
                        ],
                        "total_count": 1,
                        "pages": {"next": {"starting_after": "cursor1"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.list_conversations",
            {
                "state": "open",
                "admin_id": "a1",
                "team_id": "t1",
                "per_page": 75,
                "starting_after": "cursor0",
            },
            _credentials(),
        )
        assert result["conversations"][0]["id"] == "c1"
        params = session.request.call_args.kwargs["params"]
        keys = [k for k, _ in params]
        assert ("state", "open") in params
        assert ("admin_assignee_id", "a1") in params
        assert ("team_assignee_id", "t1") in params
        assert ("starting_after", "cursor0") in params
        assert ("per_page", "75") in params
        assert "per_page" in keys

    def test_per_page_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"conversations": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.list_conversations",
            {"per_page": 10000},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("per_page", "150") in params

    def test_search_conversations_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.search_conversations", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_search_conversations_posts_query_and_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "conversations": [],
                        "total_count": 0,
                        "pages": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.search_conversations",
            {
                "query": {"field": "state", "operator": "=", "value": "open"},
                "per_page": 25,
                "starting_after": "cur",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["query"]["field"] == "state"
        assert body["pagination"] == {"per_page": 25, "starting_after": "cur"}

    def test_get_conversation_strips_parts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "state": "open",
                        "open": True,
                        "contacts": {"contacts": []},
                        "tags": {"tags": []},
                        "conversation_parts": {
                            "conversation_parts": [
                                {
                                    "id": "p1",
                                    "part_type": "comment",
                                    "body": "<p>hi</p>",
                                    "author": {
                                        "type": "admin",
                                        "id": "a1",
                                        "name": "Riley",
                                    },
                                }
                            ]
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.get_conversation",
            {"conversation_id": "c1", "display_as": "plaintext"},
            _credentials(),
        )
        convo = result["conversation"]
        assert convo["id"] == "c1"
        assert convo["conversation_parts"][0]["part_type"] == "comment"
        assert convo["conversation_parts"][0]["author"]["id"] == "a1"


# ---- conversations: writes -------------------------------------------------


class TestConversationsWrite:
    def test_reply_requires_admin_id_when_admin(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.reply_conversation",
                {"conversation_id": "c1", "body": "hi"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_reply_admin(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "state": "open",
                        "contacts": {"contacts": []},
                        "conversation_parts": {"conversation_parts": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.reply_conversation",
            {
                "conversation_id": "c1",
                "admin_id": "a1",
                "body": "<p>hi</p>",
                "attachment_urls": ["https://x/y.png"],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "message_type": "comment",
            "type": "admin",
            "body": "<p>hi</p>",
            "admin_id": "a1",
            "attachment_urls": ["https://x/y.png"],
        }

    def test_add_note(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "state": "open",
                        "contacts": {"contacts": []},
                        "conversation_parts": {"conversation_parts": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.add_note",
            {"conversation_id": "c1", "admin_id": "a1", "body": "internal"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["message_type"] == "note"
        assert body["body"] == "internal"

    def test_assign_conversation(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "state": "open",
                        "contacts": {"contacts": []},
                        "conversation_parts": {"conversation_parts": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.assign_conversation",
            {
                "conversation_id": "c1",
                "admin_id": "a1",
                "assignee_id": "a2",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["message_type"] == "assignment"
        assert body["assignee_id"] == "a2"

    def test_close_with_confirm(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "state": "closed",
                        "contacts": {"contacts": []},
                        "conversation_parts": {"conversation_parts": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.close_conversation",
            {
                "conversation_id": "c1",
                "action": "close",
                "admin_id": "a1",
            },
            _credentials(),
        )
        assert result["conversation"]["state"] == "closed"

    def test_snooze_requires_until(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.close_conversation",
                {
                    "conversation_id": "c1",
                    "action": "snoozed",
                    "admin_id": "a1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_tag_attach(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "tg1", "name": "VIP"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.tag_conversation",
            {"conversation_id": "c1", "tag_id": "tg1", "admin_id": "a1"},
            _credentials(),
        )
        assert result["tag"]["id"] == "tg1"
        body = session.request.call_args.kwargs["json"]
        assert body == {"id": "tg1", "admin_id": "a1"}

    def test_tag_detach(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.tag_conversation",
            {
                "conversation_id": "c1",
                "tag_id": "tg1",
                "admin_id": "a1",
                "detach": True,
            },
            _credentials(),
        )
        assert result == {"detached": True, "tag_id": "tg1"}
        method = session.request.call_args.args[0]
        assert method == "DELETE"


# ---- contacts --------------------------------------------------------------


class TestContacts:
    def test_search_contacts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "u1",
                                "role": "user",
                                "email": "x@y.com",
                                "name": "X",
                                "custom_attributes": {"plan": "pro"},
                            }
                        ],
                        "total_count": 1,
                        "pages": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.search_contacts",
            {"query": {"field": "email", "operator": "=", "value": "x@y.com"}},
            _credentials(),
        )
        assert result["data"][0]["email"] == "x@y.com"
        assert result["data"][0]["custom_attributes"] == {"plan": "pro"}

    def test_get_contact_strips_companies(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "role": "user",
                        "email": "x@y.com",
                        "tags": {"tags": [{"id": "tg1", "name": "VIP"}]},
                        "companies": {"data": [{"id": "co1", "name": "Acme"}]},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.get_contact", {"contact_id": "u1"}, _credentials()
        )
        assert result["contact"]["companies"] == [{"id": "co1", "name": "Acme"}]
        assert result["contact"]["tags"][0]["name"] == "VIP"

    def test_update_contact_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.update_contact",
                {"contact_id": "u1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_contact(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "u1", "role": "user", "email": "z@y.com"}
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.update_contact",
            {
                "contact_id": "u1",
                "email": "z@y.com",
                "custom_attributes": {"plan": "ent"},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"email": "z@y.com", "custom_attributes": {"plan": "ent"}}

    def test_create_contact(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "u2", "role": "lead", "email": "n@y.com"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.create_contact",
            {"role": "lead", "email": "n@y.com", "name": "New"},
            _credentials(),
        )
        assert result["contact"]["id"] == "u2"
        body = session.request.call_args.kwargs["json"]
        assert body == {"role": "lead", "email": "n@y.com", "name": "New"}


# ---- outbound message ------------------------------------------------------


class TestOutboundMessage:
    def test_email_requires_subject(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.send_outbound_message",
                {
                    "body": "hi",
                    "from_admin_id": "a1",
                    "to_contact_id": "u1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_email(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "m1",
                        "conversation_id": "c1",
                        "message_type": "email",
                        "created_at": 1717000000,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.send_outbound_message",
            {
                "body": "hi",
                "subject": "hey",
                "from_admin_id": "a1",
                "to_contact_id": "u1",
            },
            _credentials(),
        )
        assert result["id"] == "m1"
        body = session.request.call_args.kwargs["json"]
        assert body["from"] == {"type": "admin", "id": "a1"}
        assert body["to"] == {"type": "user", "id": "u1"}
        assert body["subject"] == "hey"

    def test_inapp_no_subject_required(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "m1", "conversation_id": "c1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.send_outbound_message",
            {
                "message_type": "inapp",
                "body": "ping",
                "from_admin_id": "a1",
                "to_contact_id": "u1",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["message_type"] == "inapp"


# ---- articles & me ---------------------------------------------------------


class TestArticlesAndMe:
    def test_search_articles(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "articles": [
                                {
                                    "id": "ar1",
                                    "title": "Reset",
                                    "url": "https://x/ar1",
                                    "state": "published",
                                }
                            ]
                        },
                        "total_count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.search_articles",
            {"phrase": "reset", "per_page": 5},
            _credentials(),
        )
        assert result["articles"][0]["id"] == "ar1"
        params = session.request.call_args.kwargs["params"]
        assert ("phrase", "reset") in params
        assert ("per_page", "5") in params

    def test_list_articles(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "ar1",
                                "title": "Welcome",
                                "state": "published",
                                "url": "https://x/ar1",
                            }
                        ],
                        "pages": {"page": 1, "per_page": 50, "total_pages": 1},
                        "total_count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.list_articles", {"page": 1, "per_page": 50}, _credentials()
        )
        assert result["data"][0]["id"] == "ar1"
        assert result["data"][0]["title"] == "Welcome"

    def test_get_article(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "ar9",
                        "title": "Reset",
                        "body": "<p>long</p>",
                        "state": "published",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.get_article", {"article_id": "ar9"}, _credentials()
        )
        assert result["article"]["id"] == "ar9"
        assert result["article"]["body"] == "<p>long</p>"

    def test_get_article_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.get_article", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_me_scrubs_app_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "a1",
                        "name": "Riley",
                        "email": "r@x.com",
                        "app": {
                            "id_code": "app123",
                            "name": "ACME",
                            "region": "US",
                            "timezone": "UTC",
                            "secret": "WORKSPACE_SECRET",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("intercom.get_me", {}, _credentials())
        assert result["id"] == "a1"
        assert result["app"]["id_code"] == "app123"
        # Workspace secret must never round-trip.
        assert "secret" not in result["app"]


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "a1", "app": {"region": "US"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "intercom.get_me"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{REGION_HOSTS['US']}/me"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"type": "error.list", "errors": []})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "intercom.get_me")
        assert not cap.get("destructive")


# ---- tickets ---------------------------------------------------------------


class TestTickets:
    def test_list_tickets_posts_empty_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tickets": [
                            {
                                "id": "tk1",
                                "ticket_id": "1",
                                "ticket_state_external_label": "Open",
                                "open": True,
                                "contacts": {
                                    "contacts": [{"id": "u1", "email": "u@x"}]
                                },
                            }
                        ],
                        "total_count": 1,
                        "pages": {"next": {"starting_after": "cur"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.list_tickets",
            {"per_page": 10, "starting_after": "prev"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["query"] == {}
        assert body["pagination"] == {"per_page": 10, "starting_after": "prev"}
        url = session.request.call_args.args[1]
        assert url.endswith("/tickets/search")
        assert result["tickets"][0]["id"] == "tk1"

    def test_get_ticket(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "tk2",
                        "ticket_type": {"id": "tt1", "category": "Customer"},
                        "ticket_state_external_label": "Open",
                        "open": True,
                        "ticket_attributes": {"_default_title_": "Bug"},
                        "contacts": {"contacts": []},
                        "ticket_parts": {
                            "ticket_parts": [
                                {
                                    "id": "p1",
                                    "part_type": "comment",
                                    "body": "hi",
                                }
                            ]
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.get_ticket", {"ticket_id": "tk2"}, _credentials()
        )
        t = result["ticket"]
        assert t["id"] == "tk2"
        assert t["ticket_type_id"] == "tt1"
        assert t["category"] == "Customer"
        assert t["ticket_parts"][0]["part_type"] == "comment"

    def test_get_ticket_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.get_ticket", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_ticket_types(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "tt1",
                                "name": "Bug Report",
                                "category": "Customer",
                                "ticket_type_attributes": {
                                    "data": [
                                        {
                                            "id": "att1",
                                            "name": "severity",
                                            "data_type": "string",
                                            "required_to_create": True,
                                        }
                                    ]
                                },
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("intercom.list_ticket_types", {}, _credentials())
        assert result["ticket_types"][0]["id"] == "tt1"
        attrs = result["ticket_types"][0]["ticket_type_attributes"]
        assert attrs[0]["name"] == "severity"
        assert attrs[0]["required_to_create"] is True

    def test_create_ticket(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "tk9",
                        "ticket_type": {"id": "tt1"},
                        "ticket_state_external_label": "Open",
                        "open": True,
                        "contacts": {"contacts": [{"id": "u1"}]},
                        "ticket_attributes": {"severity": "high"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.create_ticket",
            {
                "ticket_type_id": "tt1",
                "contacts": [{"id": "u1"}],
                "ticket_attributes": {"severity": "high"},
                "company_id": "co1",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["ticket_type_id"] == "tt1"
        assert body["contacts"] == [{"id": "u1"}]
        assert body["ticket_attributes"] == {"severity": "high"}
        assert body["company_id"] == "co1"
        assert result["ticket"]["id"] == "tk9"

    def test_create_ticket_requires_contact_identifier(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.create_ticket",
                {"ticket_type_id": "tt1", "contacts": [{}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_ticket_requires_non_empty_contacts(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.create_ticket",
                {"ticket_type_id": "tt1", "contacts": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_ticket(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "tk3",
                        "ticket_state_external_label": "Resolved",
                        "open": False,
                        "ticket_attributes": {"severity": "low"},
                        "contacts": {"contacts": []},
                        "admin_assignee_id": "a1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.update_ticket",
            {
                "ticket_id": "tk3",
                "state": "resolved",
                "open": False,
                "admin_assignee_id": "a1",
                "ticket_attributes": {"severity": "low"},
                "snoozed_until": 1700000000,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["state"] == "resolved"
        assert body["open"] is False
        assert body["admin_assignee_id"] == "a1"
        assert body["ticket_attributes"] == {"severity": "low"}
        assert body["snoozed_until"] == 1700000000
        method = session.request.call_args.args[0]
        assert method == "PUT"

    def test_update_ticket_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "intercom.update_ticket",
                {"ticket_id": "tk3"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- companies & segments --------------------------------------------------


class TestCompaniesAndSegments:
    def test_list_companies(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "co1",
                                "company_id": "ext-co",
                                "name": "Acme",
                                "plan": {"name": "pro"},
                                "monthly_spend": 100,
                                "user_count": 5,
                            }
                        ],
                        "pages": {"page": 1},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.list_companies",
            {"page": 1, "per_page": 25, "order": "desc"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == REGION_HOSTS["US"] + "/companies/list"
        params = call.kwargs["params"]
        assert ("page", "1") in params
        assert ("per_page", "25") in params
        assert ("order", "desc") in params
        assert result["companies"][0]["plan"] == "pro"
        assert result["companies"][0]["name"] == "Acme"

    def test_get_company(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "co1",
                        "company_id": "ext-co",
                        "name": "Acme",
                        "tags": {"tags": [{"id": "tg1", "name": "vip"}]},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.get_company", {"company_id": "co1"}, _credentials()
        )
        assert result["company"]["id"] == "co1"
        assert result["company"]["tags"][0]["name"] == "vip"

    def test_get_company_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.get_company", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_segments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "segments": [
                            {
                                "id": "s1",
                                "name": "Active",
                                "person_type": "user",
                                "count": 42,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.list_segments", {"include_count": True}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert ("include_count", "true") in params
        assert result["segments"][0]["name"] == "Active"
        assert result["segments"][0]["count"] == 42


# ---- expanded API coverage -------------------------------------------------

_CO = {"id": "co1", "company_id": "acme", "name": "Acme"}
_CONTACT = {"id": "u1", "role": "user", "email": "u@x.com"}
_DELETED = {"id": "x1", "object": "contact", "deleted": True}

# (capability, params, response body, method, path, json body, query, check)
_COVERAGE_CASES = [
    (
        "intercom.get_admin",
        {"admin_id": "a1"},
        {"id": "a1", "name": "Riley", "job_title": "Lead"},
        "GET",
        "/admins/a1",
        None,
        None,
        lambda r: r["admin"]["job_title"] == "Lead",
    ),
    (
        "intercom.set_admin_away",
        {"admin_id": "a1", "away_mode_enabled": True, "away_mode_reassign": False},
        {"id": "a1", "away_mode_enabled": True},
        "PUT",
        "/admins/a1/away",
        {"away_mode_enabled": True, "away_mode_reassign": False},
        None,
        lambda r: r["admin"]["away_mode_enabled"] is True,
    ),
    (
        "intercom.list_admin_activity_logs",
        {"created_at_after": 100, "created_at_before": 200},
        {"activity_logs": [{"id": "l1"}], "pages": {"next": None}},
        "GET",
        "/admins/activity_logs",
        None,
        [("created_at_after", "100"), ("created_at_before", "200")],
        lambda r: r["activity_logs"][0]["id"] == "l1",
    ),
    (
        "intercom.get_team",
        {"team_id": "t1"},
        {"id": "t1", "name": "Support", "admin_ids": [1]},
        "GET",
        "/teams/t1",
        None,
        None,
        lambda r: r["team"]["admin_ids"] == [1],
    ),
    (
        "intercom.list_contacts",
        {"per_page": 10, "starting_after": "cur"},
        {"data": [_CONTACT], "pages": {"next": {"starting_after": "c2"}}},
        "GET",
        "/contacts",
        None,
        [("per_page", "10"), ("starting_after", "cur")],
        lambda r: r["data"][0]["email"] == "u@x.com" and r["pages"]["next"],
    ),
    (
        "intercom.find_contact_by_external_id",
        {"external_id": "ext/1"},
        _CONTACT,
        "GET",
        "/contacts/find_by_external_id/ext%2F1",
        None,
        None,
        lambda r: r["contact"]["id"] == "u1",
    ),
    (
        "intercom.delete_contact",
        {"contact_id": "u1"},
        {"id": "u1", "object": "contact", "deleted": True},
        "DELETE",
        "/contacts/u1",
        None,
        None,
        lambda r: r == {"id": "u1", "object": "contact", "deleted": True},
    ),
    (
        "intercom.merge_contacts",
        {"from_contact_id": "lead1", "into_contact_id": "u1"},
        _CONTACT,
        "POST",
        "/contacts/merge",
        {"from": "lead1", "into": "u1"},
        None,
        lambda r: r["contact"]["id"] == "u1",
    ),
    (
        "intercom.archive_contact",
        {"contact_id": "u1"},
        {"id": "u1", "external_id": "e1", "archived": True},
        "POST",
        "/contacts/u1/archive",
        None,
        None,
        lambda r: r == {"id": "u1", "external_id": "e1", "archived": True},
    ),
    (
        "intercom.unarchive_contact",
        {"contact_id": "u1"},
        {"id": "u1", "archived": False},
        "POST",
        "/contacts/u1/unarchive",
        None,
        None,
        lambda r: r["archived"] is False,
    ),
    (
        "intercom.block_contact",
        {"contact_id": "u1"},
        {"id": "u1", "blocked": True},
        "POST",
        "/contacts/u1/block",
        None,
        None,
        lambda r: r["blocked"] is True,
    ),
    (
        "intercom.list_contact_companies",
        {"contact_id": "u1"},
        {"type": "list", "data": [_CO], "total_count": 1},
        "GET",
        "/contacts/u1/companies",
        None,
        None,
        lambda r: r["data"][0]["company_id"] == "acme" and r["total_count"] == 1,
    ),
    (
        "intercom.attach_contact_company",
        {"contact_id": "u1", "company_id": "co1"},
        _CO,
        "POST",
        "/contacts/u1/companies",
        {"id": "co1"},
        None,
        lambda r: r["company"]["id"] == "co1",
    ),
    (
        "intercom.detach_contact_company",
        {"contact_id": "u1", "company_id": "co1"},
        _CO,
        "DELETE",
        "/contacts/u1/companies/co1",
        None,
        None,
        lambda r: r["company"]["name"] == "Acme",
    ),
    (
        "intercom.list_contact_notes",
        {"contact_id": "u1"},
        {
            "data": [
                {
                    "id": "n1",
                    "body": "<p>hi</p>",
                    "contact": {"id": "u1"},
                    "author": {"type": "admin", "id": "a1"},
                }
            ]
        },
        "GET",
        "/contacts/u1/notes",
        None,
        None,
        lambda r: (
            r["data"][0]["contact_id"] == "u1" and r["data"][0]["author"]["id"] == "a1"
        ),
    ),
    (
        "intercom.create_contact_note",
        {"contact_id": "u1", "body": "VIP", "admin_id": "a1"},
        {"id": "n1", "body": "VIP"},
        "POST",
        "/contacts/u1/notes",
        {"body": "VIP", "contact_id": "u1", "admin_id": "a1"},
        None,
        lambda r: r["note"]["id"] == "n1",
    ),
    (
        "intercom.get_note",
        {"note_id": "n1"},
        {"id": "n1", "body": "VIP"},
        "GET",
        "/notes/n1",
        None,
        None,
        lambda r: r["note"]["body"] == "VIP",
    ),
    (
        "intercom.list_contact_segments",
        {"contact_id": "u1"},
        {"data": [{"id": "s1", "name": "Active"}]},
        "GET",
        "/contacts/u1/segments",
        None,
        None,
        lambda r: r["data"][0]["name"] == "Active",
    ),
    (
        "intercom.list_contact_tags",
        {"contact_id": "u1"},
        {"data": [{"id": "tg1", "name": "VIP", "type": "tag"}]},
        "GET",
        "/contacts/u1/tags",
        None,
        None,
        lambda r: r["data"][0] == {"id": "tg1", "name": "VIP", "type": "tag"},
    ),
    (
        "intercom.tag_contact",
        {"contact_id": "u1", "tag_id": "tg1"},
        {"id": "tg1", "name": "VIP"},
        "POST",
        "/contacts/u1/tags",
        {"id": "tg1"},
        None,
        lambda r: r["tag"]["id"] == "tg1",
    ),
    (
        "intercom.untag_contact",
        {"contact_id": "u1", "tag_id": "tg1"},
        {"id": "tg1", "name": "VIP"},
        "DELETE",
        "/contacts/u1/tags/tg1",
        None,
        None,
        lambda r: r["tag"]["name"] == "VIP",
    ),
    (
        "intercom.list_subscription_types",
        {},
        {
            "data": [
                {
                    "id": "st1",
                    "state": "live",
                    "consent_type": "opt_out",
                    "default_translation": {"name": "Newsletter"},
                    "content_types": ["email"],
                }
            ]
        },
        "GET",
        "/subscription_types",
        None,
        None,
        lambda r: r["data"][0]["name"] == "Newsletter",
    ),
    (
        "intercom.list_contact_subscriptions",
        {"contact_id": "u1"},
        {"data": [{"id": "st1", "consent_type": "opt_in"}]},
        "GET",
        "/contacts/u1/subscriptions",
        None,
        None,
        lambda r: r["data"][0]["consent_type"] == "opt_in",
    ),
    (
        "intercom.add_contact_subscription",
        {"contact_id": "u1", "subscription_type_id": "st1", "consent_type": "opt_in"},
        {"id": "st1", "consent_type": "opt_in"},
        "POST",
        "/contacts/u1/subscriptions",
        {"id": "st1", "consent_type": "opt_in"},
        None,
        lambda r: r["subscription_type"]["id"] == "st1",
    ),
    (
        "intercom.remove_contact_subscription",
        {"contact_id": "u1", "subscription_type_id": "st1"},
        {"id": "st1"},
        "DELETE",
        "/contacts/u1/subscriptions/st1",
        None,
        None,
        lambda r: r["subscription_type"]["id"] == "st1",
    ),
    (
        "intercom.create_conversation",
        {"contact_id": "u1", "body": "Help!", "created_at": 5},
        {"id": "m1", "conversation_id": "c9", "message_type": "inapp"},
        "POST",
        "/conversations",
        {"from": {"type": "user", "id": "u1"}, "body": "Help!", "created_at": 5},
        None,
        lambda r: r["conversation_id"] == "c9",
    ),
    (
        "intercom.update_conversation",
        {
            "conversation_id": "c1",
            "title": "Refund",
            "read": False,
            "display_as": "html",
        },
        {"id": "c1", "title": "Refund"},
        "PUT",
        "/conversations/c1",
        {"title": "Refund", "read": False},
        [("display_as", "html")],
        lambda r: r["conversation"]["title"] == "Refund",
    ),
    (
        "intercom.delete_conversation",
        {"conversation_id": "c1"},
        {"id": "c1", "object": "conversation", "deleted": True},
        "DELETE",
        "/conversations/c1",
        None,
        None,
        lambda r: r["deleted"] is True and r["object"] == "conversation",
    ),
    (
        "intercom.redact_conversation_part",
        {
            "conversation_id": "c1",
            "type": "conversation_part",
            "conversation_part_id": "p1",
        },
        {"id": "c1"},
        "POST",
        "/conversations/redact",
        {
            "type": "conversation_part",
            "conversation_id": "c1",
            "conversation_part_id": "p1",
        },
        None,
        lambda r: r["conversation"]["id"] == "c1",
    ),
    (
        "intercom.attach_conversation_contact",
        {"conversation_id": "c1", "admin_id": "a1", "contact_id": "u2"},
        {"id": "c1"},
        "POST",
        "/conversations/c1/customers",
        {"admin_id": "a1", "customer": {"intercom_user_id": "u2"}},
        None,
        lambda r: r["conversation"]["id"] == "c1",
    ),
    (
        "intercom.detach_conversation_contact",
        {"conversation_id": "c1", "admin_id": "a1", "contact_id": "u2"},
        {"id": "c1"},
        "DELETE",
        "/conversations/c1/customers/u2",
        {"admin_id": "a1"},
        None,
        lambda r: r["conversation"]["id"] == "c1",
    ),
    (
        "intercom.convert_conversation_to_ticket",
        {"conversation_id": "c1", "ticket_type_id": "tt1", "attributes": {"k": "v"}},
        {"id": "tk1", "ticket_type": {"id": "tt1", "category": "Customer"}},
        "POST",
        "/conversations/c1/convert",
        {"ticket_type_id": "tt1", "attributes": {"k": "v"}},
        None,
        lambda r: r["ticket"]["ticket_type_id"] == "tt1",
    ),
    (
        "intercom.get_tag",
        {"tag_id": "tg1"},
        {"id": "tg1", "name": "VIP", "type": "tag"},
        "GET",
        "/tags/tg1",
        None,
        None,
        lambda r: r["tag"]["name"] == "VIP",
    ),
    (
        "intercom.create_or_update_tag",
        {"name": "Gold", "tag_id": "tg1"},
        {"id": "tg1", "name": "Gold"},
        "POST",
        "/tags",
        {"name": "Gold", "id": "tg1"},
        None,
        lambda r: r["tag"]["name"] == "Gold",
    ),
    (
        "intercom.delete_tag",
        {"tag_id": "tg1"},
        None,
        "DELETE",
        "/tags/tg1",
        None,
        None,
        lambda r: r == {"deleted": True, "tag_id": "tg1"},
    ),
    (
        "intercom.tag_companies",
        {"name": "VIP", "company_ids": ["co1", "co2"], "untag": True},
        {"id": "tg1", "name": "VIP"},
        "POST",
        "/tags",
        {
            "name": "VIP",
            "companies": [{"id": "co1", "untag": True}, {"id": "co2", "untag": True}],
        },
        None,
        lambda r: r["untagged"] is True,
    ),
    (
        "intercom.tag_contacts_bulk",
        {"name": "VIP", "contact_ids": ["u1", "u2"]},
        {"id": "tg1", "name": "VIP"},
        "POST",
        "/tags",
        {"name": "VIP", "users": [{"id": "u1"}, {"id": "u2"}]},
        None,
        lambda r: r["tag"]["id"] == "tg1",
    ),
    (
        "intercom.tag_ticket",
        {"ticket_id": "tk1", "tag_id": "tg1", "admin_id": "a1"},
        {"id": "tg1", "name": "VIP"},
        "POST",
        "/tickets/tk1/tags",
        {"id": "tg1", "admin_id": "a1"},
        None,
        lambda r: r["tag"]["id"] == "tg1",
    ),
    (
        "intercom.untag_ticket",
        {"ticket_id": "tk1", "tag_id": "tg1", "admin_id": "a1"},
        {"id": "tg1", "name": "VIP"},
        "DELETE",
        "/tickets/tk1/tags/tg1",
        {"admin_id": "a1"},
        None,
        lambda r: r["tag"]["id"] == "tg1",
    ),
    (
        "intercom.search_tickets",
        {"query": {"field": "open", "operator": "=", "value": True}, "per_page": 5},
        {"tickets": [{"id": "tk1"}], "total_count": 1},
        "POST",
        "/tickets/search",
        {
            "query": {"field": "open", "operator": "=", "value": True},
            "pagination": {"per_page": 5},
        },
        None,
        lambda r: r["tickets"][0]["id"] == "tk1",
    ),
    (
        "intercom.reply_ticket",
        {"ticket_id": "tk1", "admin_id": "a1", "body": "On it", "message_type": "note"},
        {"id": "pt1", "part_type": "note", "body": "On it"},
        "POST",
        "/tickets/tk1/reply",
        {"message_type": "note", "type": "admin", "admin_id": "a1", "body": "On it"},
        None,
        lambda r: r["ticket_part"]["part_type"] == "note",
    ),
    (
        "intercom.delete_ticket",
        {"ticket_id": "tk1"},
        {"id": "tk1", "object": "ticket", "deleted": True},
        "DELETE",
        "/tickets/tk1",
        None,
        None,
        lambda r: r["id"] == "tk1",
    ),
    (
        "intercom.list_ticket_states",
        {},
        {
            "data": [
                {
                    "id": "ts1",
                    "category": "submitted",
                    "internal_label": "New",
                    "external_label": "Submitted",
                    "ticket_types": {"data": [{"id": "tt1"}]},
                }
            ]
        },
        "GET",
        "/ticket_states",
        None,
        None,
        lambda r: r["ticket_states"][0]["ticket_type_ids"] == ["tt1"],
    ),
    (
        "intercom.get_ticket_type",
        {"ticket_type_id": "tt1"},
        {
            "id": "tt1",
            "name": "Bug",
            "ticket_type_attributes": {"ticket_type_attributes": [{"id": "at1"}]},
        },
        "GET",
        "/ticket_types/tt1",
        None,
        None,
        lambda r: r["ticket_type"]["ticket_type_attributes"][0]["id"] == "at1",
    ),
    (
        "intercom.create_ticket_type",
        {"name": "Bug", "category": "Tracker", "is_internal": False},
        {"id": "tt2", "name": "Bug"},
        "POST",
        "/ticket_types",
        {"name": "Bug", "category": "Tracker", "is_internal": False},
        None,
        lambda r: r["ticket_type"]["id"] == "tt2",
    ),
    (
        "intercom.update_ticket_type",
        {"ticket_type_id": "tt1", "archived": True},
        {"id": "tt1", "archived": True},
        "PUT",
        "/ticket_types/tt1",
        {"archived": True},
        None,
        lambda r: r["ticket_type"]["archived"] is True,
    ),
    (
        "intercom.create_ticket_type_attribute",
        {
            "ticket_type_id": "tt1",
            "name": "Severity",
            "description": "How bad",
            "data_type": "list",
            "list_items": "Low,High",
        },
        {"id": "at1", "name": "Severity", "data_type": "list"},
        "POST",
        "/ticket_types/tt1/attributes",
        {
            "name": "Severity",
            "description": "How bad",
            "data_type": "list",
            "list_items": "Low,High",
        },
        None,
        lambda r: r["attribute"]["data_type"] == "list",
    ),
    (
        "intercom.update_ticket_type_attribute",
        {"ticket_type_id": "tt1", "attribute_id": "at1", "archived": True},
        {"id": "at1", "name": "Severity"},
        "PUT",
        "/ticket_types/tt1/attributes/at1",
        {"archived": True},
        None,
        lambda r: r["attribute"]["id"] == "at1",
    ),
    (
        "intercom.find_company",
        {"company_id": "acme"},
        _CO,
        "GET",
        "/companies",
        None,
        [("company_id", "acme")],
        lambda r: r["data"][0]["id"] == "co1",
    ),
    (
        "intercom.create_or_update_company",
        {"company_id": "acme", "name": "Acme", "size": 10},
        _CO,
        "POST",
        "/companies",
        {"company_id": "acme", "name": "Acme", "size": 10},
        None,
        lambda r: r["company"]["company_id"] == "acme",
    ),
    (
        "intercom.delete_company",
        {"company_id": "co1"},
        {"id": "co1", "object": "company", "deleted": True},
        "DELETE",
        "/companies/co1",
        None,
        None,
        lambda r: r["object"] == "company",
    ),
    (
        "intercom.scroll_companies",
        {"scroll_param": "sp1"},
        {"data": [_CO], "scroll_param": "sp2"},
        "GET",
        "/companies/scroll",
        None,
        [("scroll_param", "sp1")],
        lambda r: r["scroll_param"] == "sp2" and r["data"][0]["id"] == "co1",
    ),
    (
        "intercom.list_company_contacts",
        {"company_id": "co1"},
        {"data": [_CONTACT], "total_count": 1},
        "GET",
        "/companies/co1/contacts",
        None,
        None,
        lambda r: r["data"][0]["id"] == "u1",
    ),
    (
        "intercom.list_company_segments",
        {"company_id": "co1"},
        {"data": [{"id": "s1", "name": "Big", "person_type": "company"}]},
        "GET",
        "/companies/co1/segments",
        None,
        None,
        lambda r: r["data"][0]["person_type"] == "company",
    ),
    (
        "intercom.update_company",
        {"company_id": "co1", "plan": "pro", "size": 40},
        {**_CO, "plan": {"name": "pro"}, "size": 40},
        "PUT",
        "/companies/co1",
        {"plan": "pro", "size": 40},
        None,
        lambda r: r["company"]["plan"] == "pro" and r["company"]["id"] == "co1",
    ),
    (
        "intercom.get_segment",
        {"segment_id": "s1"},
        {"id": "s1", "name": "Active", "count": 3},
        "GET",
        "/segments/s1",
        None,
        None,
        lambda r: r["segment"]["name"] == "Active",
    ),
    (
        "intercom.create_article",
        {"title": "FAQ", "author_id": "991", "state": "draft", "parent_id": "12"},
        {"id": "ar1", "title": "FAQ", "body": "<p/>"},
        "POST",
        "/articles",
        {"title": "FAQ", "author_id": 991, "state": "draft", "parent_id": 12},
        None,
        lambda r: r["article"]["body"] == "<p/>",
    ),
    (
        "intercom.update_article",
        {"article_id": "ar1", "state": "published", "parent_id": 18},
        {"id": "ar1", "state": "published"},
        "PUT",
        "/articles/ar1",
        {"state": "published", "parent_id": "18"},
        None,
        lambda r: r["article"]["state"] == "published",
    ),
    (
        "intercom.delete_article",
        {"article_id": "ar1"},
        {"id": "ar1", "object": "article", "deleted": True},
        "DELETE",
        "/articles/ar1",
        None,
        None,
        lambda r: r["id"] == "ar1",
    ),
    (
        "intercom.list_help_centers",
        {},
        {"data": [{"id": "hc1", "display_name": "Docs", "identifier": "docs"}]},
        "GET",
        "/help_center/help_centers",
        None,
        None,
        lambda r: r["data"][0]["display_name"] == "Docs",
    ),
    (
        "intercom.get_help_center",
        {"help_center_id": "hc1"},
        {"id": "hc1", "display_name": "Docs"},
        "GET",
        "/help_center/help_centers/hc1",
        None,
        None,
        lambda r: r["help_center"]["id"] == "hc1",
    ),
    (
        "intercom.list_collections",
        {},
        {"data": [{"id": "col1", "name": "Billing"}], "total_count": 1},
        "GET",
        "/help_center/collections",
        None,
        None,
        lambda r: r["data"][0]["name"] == "Billing",
    ),
    (
        "intercom.get_collection",
        {"collection_id": "col1"},
        {"id": "col1", "name": "Billing"},
        "GET",
        "/help_center/collections/col1",
        None,
        None,
        lambda r: r["collection"]["id"] == "col1",
    ),
    (
        "intercom.create_collection",
        {"name": "Billing", "help_center_id": "7", "parent_id": 6871118},
        {"id": "col1", "name": "Billing"},
        "POST",
        "/help_center/collections",
        {"name": "Billing", "help_center_id": 7, "parent_id": "6871118"},
        None,
        lambda r: r["collection"]["name"] == "Billing",
    ),
    (
        "intercom.update_collection",
        {"collection_id": "col1", "name": "Payments", "parent_id": "6871118"},
        {"id": "col1", "name": "Payments"},
        "PUT",
        "/help_center/collections/col1",
        {"name": "Payments", "parent_id": "6871118"},
        None,
        lambda r: r["collection"]["name"] == "Payments",
    ),
    (
        "intercom.delete_collection",
        {"collection_id": "col1"},
        {"id": "col1", "object": "collection", "deleted": True},
        "DELETE",
        "/help_center/collections/col1",
        None,
        None,
        lambda r: r["deleted"] is True,
    ),
    (
        "intercom.list_internal_articles",
        {},
        {
            "type": "list",
            "data": [{"id": "39", "title": "Refunds", "owner_id": 7, "author_id": 7}],
            "total_count": 1,
            "pages": {"page": 1},
        },
        "GET",
        "/internal_articles",
        None,
        None,
        lambda r: r["data"][0]["title"] == "Refunds" and r["total_count"] == 1,
    ),
    (
        "intercom.get_internal_article",
        {"internal_article_id": "39"},
        {"id": "39", "title": "Refunds", "body": "<p>30 days</p>", "secret": "x"},
        "GET",
        "/internal_articles/39",
        None,
        None,
        lambda r: (
            r["internal_article"]["body"] == "<p>30 days</p>"
            and "secret" not in r["internal_article"]
        ),
    ),
    (
        "intercom.create_internal_article",
        {"title": "Refunds", "body": "<p>30 days</p>", "author_id": "7", "owner_id": 8},
        {"id": "40", "title": "Refunds", "author_id": 7, "owner_id": 8},
        "POST",
        "/internal_articles",
        {"title": "Refunds", "author_id": 7, "owner_id": 8, "body": "<p>30 days</p>"},
        None,
        lambda r: r["internal_article"]["id"] == "40",
    ),
    (
        "intercom.update_internal_article",
        {"internal_article_id": "40", "title": "Refund policy", "owner_id": "9"},
        {"id": "40", "title": "Refund policy", "owner_id": 9},
        "PUT",
        "/internal_articles/40",
        {"title": "Refund policy", "owner_id": 9},
        None,
        lambda r: r["internal_article"]["owner_id"] == 9,
    ),
    (
        "intercom.delete_internal_article",
        {"internal_article_id": "40"},
        {"id": "40", "object": "internal_article", "deleted": True},
        "DELETE",
        "/internal_articles/40",
        None,
        None,
        lambda r: r["deleted"] is True and r["object"] == "internal_article",
    ),
    (
        "intercom.search_internal_articles",
        {"folder_id": "123"},
        {
            "type": "list",
            "total_count": 1,
            "data": {"internal_articles": [{"id": "55", "body": "Body"}]},
            "pages": {"page": 1},
        },
        "GET",
        "/internal_articles/search",
        None,
        [("folder_id", "123")],
        lambda r: r["data"][0]["id"] == "55" and r["total_count"] == 1,
    ),
    (
        "intercom.list_news_items",
        {},
        {"data": [{"id": "ni1", "title": "Launch", "state": "live"}]},
        "GET",
        "/news/news_items",
        None,
        None,
        lambda r: r["data"][0]["title"] == "Launch",
    ),
    (
        "intercom.get_news_item",
        {"news_item_id": "ni1"},
        {"id": "ni1", "title": "Launch"},
        "GET",
        "/news/news_items/ni1",
        None,
        None,
        lambda r: r["news_item"]["id"] == "ni1",
    ),
    (
        "intercom.create_news_item",
        {
            "title": "Launch",
            "sender_id": "991",
            "state": "live",
            "newsfeed_assignments": [{"newsfeed_id": "53", "published_at": 10}],
        },
        {"id": "ni1", "title": "Launch"},
        "POST",
        "/news/news_items",
        {
            "title": "Launch",
            "sender_id": 991,
            "state": "live",
            "newsfeed_assignments": [{"newsfeed_id": 53, "published_at": 10}],
        },
        None,
        lambda r: r["news_item"]["id"] == "ni1",
    ),
    (
        "intercom.update_news_item",
        {"news_item_id": "ni1", "title": "Launch 2", "sender_id": "991"},
        {"id": "ni1", "title": "Launch 2"},
        "PUT",
        "/news/news_items/ni1",
        {"title": "Launch 2", "sender_id": 991},
        None,
        lambda r: r["news_item"]["title"] == "Launch 2",
    ),
    (
        "intercom.delete_news_item",
        {"news_item_id": "ni1"},
        {"id": "ni1", "object": "news-item", "deleted": True},
        "DELETE",
        "/news/news_items/ni1",
        None,
        None,
        lambda r: r["id"] == "ni1",
    ),
    (
        "intercom.list_newsfeeds",
        {},
        {"data": [{"id": "nf1", "name": "Product"}]},
        "GET",
        "/news/newsfeeds",
        None,
        None,
        lambda r: r["data"][0]["name"] == "Product",
    ),
    (
        "intercom.get_newsfeed",
        {"newsfeed_id": "nf1"},
        {"id": "nf1", "name": "Product"},
        "GET",
        "/news/newsfeeds/nf1",
        None,
        None,
        lambda r: r["newsfeed"]["id"] == "nf1",
    ),
    (
        "intercom.list_newsfeed_items",
        {"newsfeed_id": "nf1"},
        {"data": [{"id": "ni1", "title": "Launch"}]},
        "GET",
        "/news/newsfeeds/nf1/items",
        None,
        None,
        lambda r: r["data"][0]["id"] == "ni1",
    ),
    (
        "intercom.list_data_attributes",
        {"model": "contact", "include_archived": True},
        {"data": [{"id": 1, "name": "plan", "data_type": "string"}]},
        "GET",
        "/data_attributes",
        None,
        [("model", "contact"), ("include_archived", "true")],
        lambda r: r["data"][0]["name"] == "plan",
    ),
    (
        "intercom.create_data_attribute",
        {
            "name": "plan",
            "model": "contact",
            "data_type": "options",
            "options": ["a", "b"],
        },
        {"id": 1, "name": "plan"},
        "POST",
        "/data_attributes",
        {
            "name": "plan",
            "model": "contact",
            "data_type": "options",
            "options": [{"value": "a"}, {"value": "b"}],
        },
        None,
        lambda r: r["data_attribute"]["id"] == 1,
    ),
    (
        "intercom.update_data_attribute",
        {"data_attribute_id": "1", "archived": True},
        {"id": 1, "archived": True},
        "PUT",
        "/data_attributes/1",
        {"archived": True},
        None,
        lambda r: r["data_attribute"]["archived"] is True,
    ),
    (
        "intercom.list_data_events",
        {"external_id": "ext1", "summary": True},
        {"events": [{"event_name": "ordered"}], "user_id": "ext1"},
        "GET",
        "/events",
        None,
        [("type", "user"), ("user_id", "ext1"), ("summary", "true")],
        lambda r: r["events"][0]["event_name"] == "ordered",
    ),
    (
        "intercom.submit_data_event",
        {
            "event_name": "ordered",
            "created_at": 9,
            "contact_id": "u1",
            "metadata": {"n": 1},
        },
        None,
        "POST",
        "/events",
        {"event_name": "ordered", "created_at": 9, "id": "u1", "metadata": {"n": 1}},
        None,
        lambda r: r == {"submitted": True, "event_name": "ordered"},
    ),
    (
        "intercom.create_data_event_summaries",
        {
            "external_id": "ext1",
            "event_summaries": {"event_name": "ordered", "count": 3},
        },
        None,
        "POST",
        "/events/summaries",
        {"user_id": "ext1", "event_summaries": {"event_name": "ordered", "count": 3}},
        None,
        lambda r: r == {"submitted": True},
    ),
    (
        "intercom.upsert_custom_object_instance",
        {
            "custom_object_type": "Order",
            "external_id": "o1",
            "custom_attributes": {"t": 1},
        },
        {"id": "ci1", "external_id": "o1", "type": "Order"},
        "POST",
        "/custom_object_instances/Order",
        {"external_id": "o1", "custom_attributes": {"t": 1}},
        None,
        lambda r: r["instance"]["id"] == "ci1",
    ),
    (
        "intercom.find_custom_object_instance",
        {"custom_object_type": "Order", "external_id": "o1"},
        {"id": "ci1", "external_id": "o1"},
        "GET",
        "/custom_object_instances/Order",
        None,
        [("external_id", "o1")],
        lambda r: r["instance"]["external_id"] == "o1",
    ),
    (
        "intercom.get_custom_object_instance",
        {"custom_object_type": "Order", "instance_id": "ci1"},
        {"id": "ci1"},
        "GET",
        "/custom_object_instances/Order/ci1",
        None,
        None,
        lambda r: r["instance"]["id"] == "ci1",
    ),
    (
        "intercom.delete_custom_object_instance",
        {"custom_object_type": "Order", "instance_id": "ci1"},
        {"id": "ci1", "object": "Order", "deleted": True},
        "DELETE",
        "/custom_object_instances/Order/ci1",
        None,
        None,
        lambda r: r["deleted"] is True,
    ),
    (
        "intercom.create_data_export",
        {"created_at_after": 1, "created_at_before": 2},
        {"job_identifier": "j1", "status": "pending"},
        "POST",
        "/export/content/data",
        {"created_at_after": 1, "created_at_before": 2},
        None,
        lambda r: r["job"]["job_identifier"] == "j1",
    ),
    (
        "intercom.get_data_export",
        {"job_identifier": "j1"},
        {"job_identifier": "j1", "status": "completed", "download_url": "https://x"},
        "GET",
        "/export/content/data/j1",
        None,
        None,
        lambda r: r["job"]["status"] == "completed",
    ),
    (
        "intercom.cancel_data_export",
        {"job_identifier": "j1"},
        {"job_identifier": "j1", "status": "canceled"},
        "POST",
        "/export/cancel/j1",
        None,
        None,
        lambda r: r["job"]["status"] == "canceled",
    ),
    (
        "intercom.get_visitor",
        {"user_id": "v-uuid"},
        {"id": "v1", "user_id": "v-uuid", "tags": {"tags": [{"id": "tg1"}]}},
        "GET",
        "/visitors",
        None,
        [("user_id", "v-uuid")],
        lambda r: r["visitor"]["tags"][0]["id"] == "tg1",
    ),
    (
        "intercom.update_visitor",
        {"user_id": "v-uuid", "name": "Sam"},
        {"id": "v1", "name": "Sam"},
        "PUT",
        "/visitors",
        {"user_id": "v-uuid", "name": "Sam"},
        None,
        lambda r: r["visitor"]["name"] == "Sam",
    ),
    (
        "intercom.convert_visitor",
        {"visitor_user_id": "v-uuid", "external_id": "ext-1", "email": "s@x.com"},
        _CONTACT,
        "POST",
        "/visitors/convert",
        {
            "type": "user",
            "user": {"user_id": "ext-1", "email": "s@x.com"},
            "visitor": {"user_id": "v-uuid"},
        },
        None,
        lambda r: r["contact"]["id"] == "u1",
    ),
    (
        "intercom.create_phone_call_redirect",
        {"phone": "+15551234567"},
        {
            "type": "phone_call_redirect",
            "phone": "+15551234567",
            "url": "https://m.intercom/x",
        },
        "POST",
        "/phone_call_redirects",
        {"phone": "+15551234567"},
        None,
        lambda r: r["phone"] == "+15551234567" and r["url"] == "https://m.intercom/x",
    ),
    (
        "intercom.list_content_import_sources",
        {},
        {"data": [{"id": 5, "url": "https://docs.x", "status": "active"}]},
        "GET",
        "/ai/content_import_sources",
        None,
        None,
        lambda r: r["data"][0]["url"] == "https://docs.x",
    ),
    (
        "intercom.get_content_import_source",
        {"source_id": "5"},
        {"id": 5, "url": "https://docs.x"},
        "GET",
        "/ai/content_import_sources/5",
        None,
        None,
        lambda r: r["source"]["id"] == 5,
    ),
    (
        "intercom.create_content_import_source",
        {"url": "https://docs.x", "status": "active"},
        {"id": 5, "url": "https://docs.x", "sync_behavior": "api"},
        "POST",
        "/ai/content_import_sources",
        {"sync_behavior": "api", "url": "https://docs.x", "status": "active"},
        None,
        lambda r: r["source"]["sync_behavior"] == "api",
    ),
    (
        "intercom.update_content_import_source",
        {"source_id": "5", "url": "https://docs.y"},
        {"id": 5, "url": "https://docs.y"},
        "PUT",
        "/ai/content_import_sources/5",
        {"sync_behavior": "api", "url": "https://docs.y"},
        None,
        lambda r: r["source"]["url"] == "https://docs.y",
    ),
    (
        "intercom.delete_content_import_source",
        {"source_id": "5"},
        None,
        "DELETE",
        "/ai/content_import_sources/5",
        None,
        None,
        lambda r: r == {"deleted": True, "source_id": "5"},
    ),
    (
        "intercom.list_external_pages",
        {},
        {"data": [{"id": "ep1", "title": "Pricing"}]},
        "GET",
        "/ai/external_pages",
        None,
        None,
        lambda r: r["data"][0]["title"] == "Pricing",
    ),
    (
        "intercom.get_external_page",
        {"page_id": "ep1"},
        {"id": "ep1", "title": "Pricing"},
        "GET",
        "/ai/external_pages/ep1",
        None,
        None,
        lambda r: r["page"]["id"] == "ep1",
    ),
    (
        "intercom.create_external_page",
        {
            "source_id": "5",
            "external_id": "p-1",
            "title": "Pricing",
            "html": "<p>$</p>",
            "ai_agent_availability": True,
        },
        {"id": "ep1", "title": "Pricing"},
        "POST",
        "/ai/external_pages",
        {
            "source_id": 5,
            "external_id": "p-1",
            "title": "Pricing",
            "html": "<p>$</p>",
            "locale": "en",
            "ai_agent_availability": True,
        },
        None,
        lambda r: r["page"]["title"] == "Pricing",
    ),
    (
        "intercom.update_external_page",
        {
            "page_id": "ep1",
            "source_id": "5",
            "title": "Pricing",
            "html": "<p>2</p>",
            "url": "https://x.com/p",
        },
        {"id": "ep1", "html": "<p>2</p>"},
        "PUT",
        "/ai/external_pages/ep1",
        {
            "source_id": 5,
            "title": "Pricing",
            "html": "<p>2</p>",
            "url": "https://x.com/p",
            "locale": "en",
        },
        None,
        lambda r: r["page"]["html"] == "<p>2</p>",
    ),
    (
        "intercom.delete_external_page",
        {"page_id": "ep1"},
        {"id": "ep1", "remove_from_ai_agent": True},
        "DELETE",
        "/ai/external_pages/ep1",
        None,
        None,
        lambda r: r["deleted"] is True and r["page"]["remove_from_ai_agent"] is True,
    ),
]


class TestExpandedCoverage:
    def test_every_capability_has_a_case_or_dedicated_test(self):
        covered = {case[0] for case in _COVERAGE_CASES}
        missing = (
            {cap["capability_id"] for cap in CAPABILITIES}
            - covered
            - _ORIGINAL_CAPABILITIES
        )
        assert not missing, f"no request test for: {sorted(missing)}"

    @pytest.mark.parametrize(
        "cap,params,body,method,path,json_body,query,check",
        _COVERAGE_CASES,
        ids=[c[0] for c in _COVERAGE_CASES],
    )
    def test_request_and_shaping(
        self, cap, params, body, method, path, json_body, query, check
    ):
        response = (
            FakeResponse(200, json_body=body)
            if body is not None
            else FakeResponse(202, text="")
        )
        session = fake_session([response])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == REGION_HOSTS["US"] + path
        if json_body is not None:
            assert call.kwargs["json"] == json_body
        if query is not None:
            assert call.kwargs["params"] == query
        assert check(result)


class TestExpandedErrors:
    def _run(self, cap, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_path_traversal_rejected(self):
        self._run("intercom.get_admin", {"admin_id": ".."})

    def test_set_admin_away_requires_both_flags(self):
        self._run(
            "intercom.set_admin_away", {"admin_id": "a1", "away_mode_enabled": True}
        )

    def test_subscription_consent_type_validated(self):
        self._run(
            "intercom.add_contact_subscription",
            {
                "contact_id": "u1",
                "subscription_type_id": "st1",
                "consent_type": "maybe",
            },
        )

    def test_update_conversation_requires_field(self):
        self._run("intercom.update_conversation", {"conversation_id": "c1"})

    def test_redact_source_requires_source_id(self):
        self._run(
            "intercom.redact_conversation_part",
            {"conversation_id": "c1", "type": "source"},
        )

    def test_redact_type_validated(self):
        self._run(
            "intercom.redact_conversation_part",
            {"conversation_id": "c1", "type": "everything"},
        )

    def test_tag_companies_requires_ids(self):
        self._run("intercom.tag_companies", {"name": "VIP", "company_ids": []})

    def test_update_company_requires_field(self):
        self._run("intercom.update_company", {"company_id": "co1"})

    def test_update_internal_article_requires_field(self):
        self._run("intercom.update_internal_article", {"internal_article_id": "40"})

    def test_create_internal_article_rejects_non_numeric_owner(self):
        self._run(
            "intercom.create_internal_article",
            {"title": "x", "author_id": 1, "owner_id": "me"},
        )

    def test_find_company_requires_key(self):
        self._run("intercom.find_company", {})

    def test_data_events_require_user_identifier(self):
        self._run("intercom.list_data_events", {})

    def test_submit_event_requires_user_identifier(self):
        self._run("intercom.submit_data_event", {"event_name": "x", "created_at": 1})

    def test_delete_custom_object_requires_an_id(self):
        self._run(
            "intercom.delete_custom_object_instance", {"custom_object_type": "Order"}
        )

    def test_create_article_rejects_non_numeric_author(self):
        self._run("intercom.create_article", {"title": "x", "author_id": "abc"})

    def test_update_visitor_requires_identifier(self):
        self._run("intercom.update_visitor", {"name": "Sam"})

    def test_delete_custom_object_by_external_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "ci1", "object": "Order", "deleted": True}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.delete_custom_object_instance",
            {"custom_object_type": "Order", "external_id": "o1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/custom_object_instances/Order")
        assert call.kwargs["params"] == [("external_id", "o1")]
        assert result["deleted"] is True

    def test_find_company_handles_list_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"type": "list", "data": [_CO], "total_count": 1}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "intercom.find_company", {"name": "Acme"}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == [("name", "Acme")]
        assert result["data"][0]["name"] == "Acme"

    def test_not_found_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("intercom.get_note", {"note_id": "n9"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_list_attribute_needs_two_options(self):
        self._run(
            "intercom.create_data_attribute",
            {"name": "p", "model": "contact", "data_type": "options", "options": ["a"]},
        )

    def test_options_rejected_for_non_list_attribute(self):
        self._run(
            "intercom.create_data_attribute",
            {
                "name": "p",
                "model": "contact",
                "data_type": "string",
                "options": ["a", "b"],
            },
        )

    def test_update_external_page_requires_url(self):
        self._run(
            "intercom.update_external_page",
            {"page_id": "ep1", "source_id": "5", "title": "T", "html": "<p/>"},
        )

    def test_convert_visitor_requires_contact_identifier(self):
        self._run(
            "intercom.convert_visitor", {"visitor_user_id": "v1", "email": "s@x.com"}
        )

    def test_convert_visitor_by_contact_id(self):
        session = fake_session([FakeResponse(200, json_body=_CONTACT)])
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.convert_visitor",
            {"visitor_user_id": "v1", "contact_id": "u1", "type": "lead"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "type": "lead",
            "user": {"id": "u1"},
            "visitor": {"user_id": "v1"},
        }

    def test_quick_reply_requires_options(self):
        self._run(
            "intercom.reply_ticket",
            {"ticket_id": "tk1", "admin_id": "a1", "message_type": "quick_reply"},
        )

    def test_quick_reply_option_needs_uuid(self):
        self._run(
            "intercom.reply_ticket",
            {
                "ticket_id": "tk1",
                "admin_id": "a1",
                "message_type": "quick_reply",
                "reply_options": [{"text": "Yes"}],
            },
        )

    def test_quick_reply_sends_options(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pt1"})])
        adapter = _adapter_with(session)
        option = {"text": "Yes", "uuid": "0b1c2d3e-0000-4000-8000-000000000001"}
        adapter.execute(
            "intercom.reply_ticket",
            {
                "ticket_id": "tk1",
                "admin_id": "a1",
                "message_type": "quick_reply",
                "reply_options": [option],
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "message_type": "quick_reply",
            "type": "admin",
            "admin_id": "a1",
            "reply_options": [option],
        }

    def test_comment_reply_requires_body(self):
        self._run("intercom.reply_ticket", {"ticket_id": "tk1", "admin_id": "a1"})

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("intercom.list_contact_notes", {"contact_id": "u1", "page": 2}),
            ("intercom.list_contact_companies", {"contact_id": "u1", "page": 2}),
            ("intercom.list_company_contacts", {"company_id": "co1", "per_page": 5}),
            ("intercom.list_collections", {"page": 1}),
            ("intercom.get_segment", {"segment_id": "s1", "include_count": True}),
        ],
    )
    def test_undocumented_query_params_not_sent(self, cap, params):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(cap, params, _credentials())
        assert "params" not in session.request.call_args.kwargs

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("intercom.list_admin_activity_logs", {"created_at_after": "yesterday"}),
            (
                "intercom.list_admin_activity_logs",
                {"created_at_after": 1, "created_at_before": "now"},
            ),
            (
                "intercom.create_data_export",
                {"created_at_after": "a", "created_at_before": 2},
            ),
            ("intercom.submit_data_event", {"event_name": "x", "created_at": "now"}),
            ("intercom.list_articles", {"page": "two"}),
            ("intercom.list_contacts", {"per_page": "many"}),
            (
                "intercom.close_conversation",
                {
                    "conversation_id": "c1",
                    "action": "snoozed",
                    "admin_id": "a1",
                    "snoozed_until": "later",
                },
            ),
        ],
    )
    def test_non_numeric_integers_are_bad_requests(self, cap, params):
        self._run(cap, params)

    def test_set_admin_away_rejects_string_booleans(self):
        self._run(
            "intercom.set_admin_away",
            {
                "admin_id": "a1",
                "away_mode_enabled": "false",
                "away_mode_reassign": "false",
            },
        )

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("intercom.get_contact", {"contact_id": ".."}),
            ("intercom.get_conversation", {"conversation_id": "."}),
            ("intercom.get_ticket", {"ticket_id": ".."}),
            ("intercom.get_company", {"company_id": ".."}),
            ("intercom.get_article", {"article_id": ".."}),
        ],
    )
    def test_original_handlers_reject_dot_segments(self, cap, params):
        self._run(cap, params)

    def test_original_handlers_encode_path_segments(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "intercom.get_contact", {"contact_id": "../admins"}, _credentials()
        )
        assert session.request.call_args.args[1] == (
            REGION_HOSTS["US"] + "/contacts/..%2Fadmins"
        )

    def test_new_destructive_flags(self):
        by_id = {cap["capability_id"]: cap for cap in CAPABILITIES}
        assert by_id["intercom.delete_contact"]["destructive"] is True
        assert not by_id["intercom.list_contacts"].get("destructive")
