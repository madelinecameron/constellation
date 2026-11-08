"""Tests for the Zendesk adapter."""

import pytest
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import ZendeskAdapter
from capabilities import CAPABILITIES


_ZENDESK_DESTRUCTIVE = {
    "zendesk.add_ticket_tags",
    "zendesk.remove_ticket_tags",
    "zendesk.apply_macro",
    "zendesk.delete_ticket",
    "zendesk.delete_many_tickets",
    "zendesk.update_many_tickets",
    "zendesk.merge_tickets",
    "zendesk.mark_ticket_spam",
    "zendesk.redact_comment_string",
    "zendesk.make_comment_private",
    "zendesk.restore_deleted_ticket",
    "zendesk.permanently_delete_ticket",
    "zendesk.recover_suspended_ticket",
    "zendesk.delete_suspended_ticket",
    "zendesk.create_ticket_field",
    "zendesk.update_ticket_field",
    "zendesk.delete_ticket_field",
    "zendesk.create_ticket_form",
    "zendesk.update_ticket_form",
    "zendesk.delete_ticket_form",
    "zendesk.create_custom_status",
    "zendesk.update_custom_status",
    "zendesk.merge_users",
    "zendesk.delete_user",
    "zendesk.permanently_delete_user",
    "zendesk.create_user_identity",
    "zendesk.update_user_identity",
    "zendesk.make_user_identity_primary",
    "zendesk.verify_user_identity",
    "zendesk.request_user_verification",
    "zendesk.delete_user_identity",
    "zendesk.create_user_field",
    "zendesk.update_user_field",
    "zendesk.delete_user_field",
    "zendesk.create_organization",
    "zendesk.update_organization",
    "zendesk.delete_organization",
    "zendesk.create_organization_membership",
    "zendesk.delete_organization_membership",
    "zendesk.set_default_organization",
    "zendesk.create_organization_field",
    "zendesk.update_organization_field",
    "zendesk.delete_organization_field",
    "zendesk.create_group",
    "zendesk.update_group",
    "zendesk.delete_group",
    "zendesk.create_group_membership",
    "zendesk.delete_group_membership",
    "zendesk.set_default_group",
    "zendesk.create_trigger",
    "zendesk.update_trigger",
    "zendesk.delete_trigger",
    "zendesk.create_trigger_category",
    "zendesk.update_trigger_category",
    "zendesk.delete_trigger_category",
    "zendesk.create_automation",
    "zendesk.update_automation",
    "zendesk.delete_automation",
    "zendesk.create_macro",
    "zendesk.update_macro",
    "zendesk.delete_macro",
    "zendesk.create_view",
    "zendesk.update_view",
    "zendesk.delete_view",
    "zendesk.create_sla_policy",
    "zendesk.update_sla_policy",
    "zendesk.delete_sla_policy",
    "zendesk.set_ticket_tags",
    "zendesk.create_article",
    "zendesk.update_article",
    "zendesk.update_article_translation",
    "zendesk.archive_article",
    "zendesk.create_section",
    "zendesk.update_section",
    "zendesk.delete_section",
    "zendesk.create_category",
    "zendesk.update_category",
    "zendesk.delete_category",
    "zendesk.create_many_tickets",
    "zendesk.mark_many_tickets_spam",
    "zendesk.import_ticket",
    "zendesk.import_many_tickets",
    "zendesk.restore_many_deleted_tickets",
    "zendesk.permanently_delete_many_tickets",
    "zendesk.redact_comment_content",
    "zendesk.make_ticket_audit_private",
    "zendesk.create_ticket_skip",
    "zendesk.recover_many_suspended_tickets",
    "zendesk.delete_many_suspended_tickets",
    "zendesk.update_attachment_malware_override",
    "zendesk.redact_attachment",
    "zendesk.upsert_ticket_field_option",
    "zendesk.delete_ticket_field_option",
    "zendesk.upsert_user_field_option",
    "zendesk.delete_user_field_option",
    "zendesk.clone_ticket_form",
    "zendesk.reorder_ticket_forms",
    "zendesk.create_sharing_agreement",
    "zendesk.update_sharing_agreement",
    "zendesk.delete_sharing_agreement",
    "zendesk.create_brand",
    "zendesk.update_brand",
    "zendesk.delete_brand",
    "zendesk.create_brand_agent",
    "zendesk.delete_brand_agent",
    "zendesk.update_account_settings",
    "zendesk.create_support_address",
    "zendesk.update_support_address",
    "zendesk.delete_support_address",
    "zendesk.verify_support_address_forwarding",
    "zendesk.create_custom_role",
    "zendesk.update_custom_role",
    "zendesk.delete_custom_role",
    "zendesk.create_schedule",
    "zendesk.update_schedule",
    "zendesk.delete_schedule",
    "zendesk.update_schedule_intervals",
    "zendesk.create_schedule_holiday",
    "zendesk.update_schedule_holiday",
    "zendesk.delete_schedule_holiday",
    "zendesk.create_webhook",
    "zendesk.update_webhook",
    "zendesk.delete_webhook",
    "zendesk.test_webhook",
    "zendesk.upload_attachment",
    "zendesk.delete_upload",
    "zendesk.merge_organization",
    "zendesk.reorder_ticket_fields",
    "zendesk.reorder_user_fields",
    "zendesk.reorder_organization_fields",
    "zendesk.create_side_conversation",
    "zendesk.update_side_conversation",
    "zendesk.reply_side_conversation",
    "zendesk.create_dynamic_content_item",
    "zendesk.update_dynamic_content_item",
    "zendesk.delete_dynamic_content_item",
    "zendesk.create_dynamic_content_variant",
    "zendesk.update_dynamic_content_variant",
    "zendesk.delete_dynamic_content_variant",
    "zendesk.create_many_users",
    "zendesk.create_or_update_user",
    "zendesk.create_or_update_many_users",
    "zendesk.update_many_users",
    "zendesk.delete_many_users",
    "zendesk.create_many_organizations",
    "zendesk.create_or_update_organization",
    "zendesk.update_many_organizations",
    "zendesk.delete_many_organizations",
    "zendesk.create_organization_subscription",
    "zendesk.delete_organization_subscription",
    "zendesk.reorder_triggers",
    "zendesk.create_group_sla_policy",
    "zendesk.update_group_sla_policy",
    "zendesk.delete_group_sla_policy",
    "zendesk.create_deletion_schedule",
    "zendesk.update_deletion_schedule",
    "zendesk.delete_deletion_schedule",
    "zendesk.create_routing_attribute",
    "zendesk.update_routing_attribute",
    "zendesk.delete_routing_attribute",
    "zendesk.create_routing_attribute_value",
    "zendesk.update_routing_attribute_value",
    "zendesk.delete_routing_attribute_value",
    "zendesk.set_routing_instance_values",
    "zendesk.create_workspace",
    "zendesk.update_workspace",
    "zendesk.delete_workspace",
    "zendesk.delete_many_workspaces",
    "zendesk.reorder_workspaces",
    "zendesk.create_bookmark",
    "zendesk.delete_bookmark",
}


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestSpecAudit:
    """Spec-audit: Zendesk marks tag deltas and macro apply as destructive."""

    def test_destructive_flag_matches_spec(self):
        for cap in CAPABILITIES:
            expected = cap["capability_id"] in _ZENDESK_DESTRUCTIVE
            assert bool(cap.get("destructive")) is expected, (
                f"{cap['capability_id']}: destructive mismatch"
            )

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

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap["capability_id"]

    def test_capability_ids_unique(self):
        ids = [cap["capability_id"] for cap in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_confirm_required_on_confirm_capabilities(self):
        for cap in CAPABILITIES:
            schema = cap["parameter_schema"]
            if "confirm" in schema.get("properties", {}):
                assert "confirm" in schema.get("required", []), cap["capability_id"]
                assert cap.get("destructive") is True, cap["capability_id"]


def _adapter_with(session) -> ZendeskAdapter:
    adapter = ZendeskAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {
        "subdomain": "acme",
        "email": "agent@acme.com",
        "api_token": "TOKEN123",
    }
    base.update(overrides)
    return base


# ---- auth & subdomain ------------------------------------------------------


class TestAuthAndSubdomain:
    def test_base_url_uses_subdomain(self):
        session = fake_session([FakeResponse(200, json_body={"groups": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_groups", {}, _credentials(subdomain="acme"))
        url = session.request.call_args.args[1]
        assert url.startswith("https://acme.zendesk.com/api/v2/groups.json")

    def test_basic_auth_uses_email_slash_token(self):
        session = fake_session([FakeResponse(200, json_body={"groups": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_groups", {}, _credentials())
        auth = session.request.call_args.kwargs["auth"]
        assert auth == ("agent@acme.com/token", "TOKEN123")

    def test_subdomain_validation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.list_groups",
                {},
                _credentials(subdomain="bad subdomain"),
            )
        assert exc.value.code == BAD_REQUEST

    def test_subdomain_uppercase_normalized(self):
        session = fake_session([FakeResponse(200, json_body={"groups": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_groups", {}, _credentials(subdomain="ACME"))
        url = session.request.call_args.args[1]
        assert url.startswith("https://acme.zendesk.com")

    def test_missing_subdomain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.list_groups",
                {},
                {"email": "x@y", "api_token": "T"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.list_groups",
                {},
                {"subdomain": "acme", "api_token": "T"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.list_groups",
                {},
                {"subdomain": "acme", "email": "x@y"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zendesk.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- resolver feeds --------------------------------------------------------


class TestResolverFeeds:
    def test_list_groups_normalizes_ids_to_strings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "groups": [{"id": 12345, "name": "Tier 1", "default": True}],
                        "meta": {"has_more": False, "after_cursor": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("zendesk.list_groups", {}, _credentials())
        assert result["groups"][0]["id"] == "12345"
        assert result["meta"]["has_more"] is False

    def test_list_views_passes_active_flag(self):
        session = fake_session([FakeResponse(200, json_body={"views": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_views", {"active": False}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert ("active", "false") in params

    def test_list_agents_includes_role_filters(self):
        session = fake_session([FakeResponse(200, json_body={"users": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_agents", {"page[size]": 50}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert ("role[]", "agent") in params
        assert ("role[]", "admin") in params
        assert ("page[size]", "50") in params

    def test_page_size_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"groups": []})])
        adapter = _adapter_with(session)
        adapter.execute("zendesk.list_groups", {"page[size]": 999}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert ("page[size]", "100") in params


# ---- tickets: read ---------------------------------------------------------


class TestTicketsRead:
    def test_list_tickets_default_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tickets": [
                            {
                                "id": 1,
                                "subject": "Reset",
                                "status": "open",
                                "tags": ["billing"],
                            }
                        ],
                        "meta": {"has_more": True, "after_cursor": "cur1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_tickets",
            {"sort_by": "updated_at", "sort_order": "desc"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/api/v2/tickets.json" in url
        params = session.request.call_args.kwargs["params"]
        assert ("sort_by", "updated_at") in params
        assert ("sort_order", "desc") in params
        assert result["tickets"][0]["id"] == "1"
        assert result["meta"] == {"has_more": True, "after_cursor": "cur1"}

    def test_list_tickets_view_scope(self):
        session = fake_session(
            [FakeResponse(200, json_body={"tickets": [], "meta": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.list_tickets",
            {"view_id": "999", "page[after]": "abc"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/api/v2/views/999/tickets.json" in url
        params = session.request.call_args.kwargs["params"]
        assert ("page[after]", "abc") in params

    def test_search_tickets_auto_appends_type(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": 7, "subject": "VIP", "status": "open"}],
                        "count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.search_tickets",
            {"query": "tags:vip status<solved", "per_page": 25},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        qval = dict(params)["query"]
        assert qval.startswith("type:ticket ")
        assert "tags:vip" in qval
        assert ("per_page", "25") in params
        assert result["results"][0]["id"] == "7"

    def test_search_tickets_no_type_re_append_if_present(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [], "count": 0})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.search_tickets",
            {"query": "type:user email:x@y.com"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        qval = dict(params)["query"]
        assert qval == "type:user email:x@y.com"

    def test_search_tickets_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zendesk.search_tickets", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_ticket_includes_sideloads(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket": {
                            "id": 42,
                            "subject": "Hi",
                            "status": "open",
                            "tags": [],
                            "description": "long form",
                            "via": {"channel": "email"},
                        },
                        "users": [
                            {
                                "id": 5,
                                "name": "U",
                                "email": "u@x",
                                "role": "end-user",
                                "active": True,
                            }
                        ],
                        "groups": [{"id": 9, "name": "T1"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.get_ticket", {"ticket_id": "42"}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert ("include", "users,groups") in params
        assert result["ticket"]["id"] == "42"
        assert result["ticket"]["description"] == "long form"
        assert result["users"][0]["id"] == "5"
        assert result["groups"][0]["id"] == "9"

    def test_list_ticket_comments_strips_attachments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "comments": [
                            {
                                "id": 1,
                                "type": "Comment",
                                "body": "hi",
                                "public": True,
                                "author_id": 3,
                                "attachments": [
                                    {
                                        "id": 11,
                                        "file_name": "x.png",
                                        "content_url": "https://...",
                                        "content_type": "image/png",
                                        "size": 100,
                                    }
                                ],
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_ticket_comments",
            {"ticket_id": "42", "include_inline_images": True},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("include_inline_images", "true") in params
        assert result["comments"][0]["attachments"][0]["file_name"] == "x.png"


# ---- tickets: writes -------------------------------------------------------


class TestTicketsWrite:
    def test_reply_requires_body_or_html(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.reply_ticket",
                {"ticket_id": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_reply_public_default(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket": {"id": 1, "subject": "Hi", "status": "open"},
                        "audit": {"events": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.reply_ticket",
            {"ticket_id": "1", "body": "ack", "author_id": "55"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "ticket": {
                "comment": {
                    "public": True,
                    "body": "ack",
                    "author_id": 55,
                }
            }
        }
        method = session.request.call_args.args[0]
        assert method == "PUT"

    def test_reply_internal_note(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket": {"id": 1, "subject": "Hi", "status": "open"},
                        "audit": {"events": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.reply_ticket",
            {
                "ticket_id": "1",
                "html_body": "<b>private</b>",
                "public": False,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        comment = body["ticket"]["comment"]
        assert comment["public"] is False
        assert comment["html_body"] == "<b>private</b>"
        assert "body" not in comment

    def test_update_ticket_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.update_ticket",
                {"ticket_id": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_ticket_status_and_tags(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket": {
                            "id": 1,
                            "subject": "Hi",
                            "status": "solved",
                            "tags": ["foo", "bar"],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.update_ticket",
            {
                "ticket_id": "1",
                "status": "solved",
                "additional_tags": ["foo"],
                "remove_tags": ["baz"],
                "assignee_id": "77",
                "group_id": "12",
                "custom_fields": [{"id": 100, "value": "v"}],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        t = body["ticket"]
        assert t["status"] == "solved"
        assert t["additional_tags"] == ["foo"]
        assert t["remove_tags"] == ["baz"]
        assert t["assignee_id"] == 77
        assert t["group_id"] == 12
        assert t["custom_fields"] == [{"id": 100, "value": "v"}]
        assert result["ticket"]["status"] == "solved"

    def test_update_ticket_replace_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket": {"id": 1, "tags": ["x"]}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.update_ticket",
            {"ticket_id": "1", "tags": ["x"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["ticket"]["tags"] == ["x"]
        assert "additional_tags" not in body["ticket"]

    def test_create_ticket_requires_subject_and_comment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.create_ticket",
                {"subject": "hi"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_ticket_with_requester(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "ticket": {
                            "id": 99,
                            "subject": "New",
                            "status": "open",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.create_ticket",
            {
                "subject": "New",
                "comment": {"body": "first"},
                "requester": {"name": "Test User", "email": "t@x.com"},
                "priority": "high",
                "tags": ["alpha"],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        t = body["ticket"]
        assert t["subject"] == "New"
        assert t["comment"] == {"body": "first", "public": True}
        assert t["requester"] == {"name": "Test User", "email": "t@x.com"}
        assert t["priority"] == "high"
        assert t["tags"] == ["alpha"]
        method = session.request.call_args.args[0]
        assert method == "POST"

    def test_create_ticket_requester_requires_email_and_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.create_ticket",
                {
                    "subject": "X",
                    "comment": {"body": "hi"},
                    "requester": {"name": "Only"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_ticket_with_requester_id(self):
        session = fake_session(
            [FakeResponse(201, json_body={"ticket": {"id": 100, "subject": "Y"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.create_ticket",
            {
                "subject": "Y",
                "comment": {"body": "z"},
                "requester_id": "55",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["ticket"]["requester_id"] == 55


# ---- users -----------------------------------------------------------------


class TestUsers:
    def test_search_users_requires_query_or_external(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zendesk.search_users", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_search_users_by_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "users": [
                            {
                                "id": 1,
                                "name": "Riley",
                                "email": "r@x",
                                "role": "agent",
                                "active": True,
                            }
                        ],
                        "count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.search_users",
            {"query": "email:r@x", "per_page": 10},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("query", "email:r@x") in params
        assert ("per_page", "10") in params
        assert result["users"][0]["id"] == "1"

    def test_search_users_by_external_id(self):
        session = fake_session([FakeResponse(200, json_body={"users": [], "count": 0})])
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.search_users",
            {"external_id": "ext-99"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("external_id", "ext-99") in params

    def test_get_user_full_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {
                            "id": 7,
                            "name": "Riley",
                            "email": "r@x",
                            "role": "agent",
                            "active": True,
                            "external_id": "ext",
                            "tags": ["vip"],
                            "user_fields": {"plan": "pro"},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("zendesk.get_user", {"user_id": "7"}, _credentials())
        u = result["user"]
        assert u["id"] == "7"
        assert u["external_id"] == "ext"
        assert u["user_fields"] == {"plan": "pro"}

    def test_update_user_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zendesk.update_user", {"user_id": "1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {
                            "id": 1,
                            "name": "New",
                            "email": "n@x",
                            "role": "end-user",
                            "active": True,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.update_user",
            {
                "user_id": "1",
                "name": "New",
                "tags": ["vip"],
                "user_fields": {"plan": "ent"},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "user": {
                "name": "New",
                "tags": ["vip"],
                "user_fields": {"plan": "ent"},
            }
        }

    def test_create_user(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "user": {
                            "id": 88,
                            "name": "End",
                            "email": "e@x",
                            "role": "end-user",
                            "active": True,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.create_user",
            {"name": "End", "email": "e@x", "tags": ["new"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["user"]["role"] == "end-user"
        assert body["user"]["verified"] is False
        assert result["user"]["id"] == "88"


# ---- help center & views ---------------------------------------------------


class TestHelpCenterAndViews:
    def test_search_help_center(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "id": 1,
                                "title": "Reset",
                                "html_url": "https://acme.zendesk.com/hc/...",
                                "snippet": "...",
                                "section_id": 9,
                                "locale": "en-us",
                                "label_names": ["howto"],
                            }
                        ],
                        "count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.search_help_center",
            {"query": "reset password", "locale": "en-us", "per_page": 5},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("query", "reset password") in params
        assert ("locale", "en-us") in params
        assert ("per_page", "5") in params
        assert result["results"][0]["id"] == "1"
        assert result["results"][0]["section_id"] == "9"

    def test_list_view_tickets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tickets": [{"id": 1, "subject": "Q", "status": "open"}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.list_view_tickets",
            {"view_id": "777", "page[after]": "cur"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/api/v2/views/777/tickets.json" in url
        params = session.request.call_args.kwargs["params"]
        assert ("page[after]", "cur") in params


# ---- identity --------------------------------------------------------------


class TestGetMe:
    def test_get_me_includes_subdomain_and_strips_extras(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {
                            "id": 1,
                            "name": "Agent",
                            "email": "agent@acme.com",
                            "role": "admin",
                            # Future fields shouldn't round-trip silently;
                            # we keep a documented set.
                            "signature": "best",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("zendesk.get_me", {}, _credentials())
        user = result["user"]
        assert user == {
            "id": "1",
            "name": "Agent",
            "email": "agent@acme.com",
            "role": "admin",
            "subdomain": "acme",
        }
        # Defensive: anything we didn't enumerate is dropped.
        assert "signature" not in user


class TestVerify:
    def test_verify_probes_get_me_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"user": {"id": 1, "role": "agent"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "zendesk.get_me"
        assert session.request.call_count == 1
        method, url = session.request.call_args[0][:2]
        assert method == "GET"
        assert url == "https://acme.zendesk.com/api/v2/users/me.json"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401), FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "zendesk.get_me")
        assert not cap.get("destructive")


# ---- ticket fields ---------------------------------------------------------


class TestTicketFields:
    def test_list_ticket_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_fields": [
                            {
                                "id": 100,
                                "type": "tagger",
                                "title": "Severity",
                                "required": False,
                                "active": True,
                                "custom_field_options": [
                                    {"id": 200, "name": "High", "value": "high"}
                                ],
                            }
                        ],
                        "meta": {"has_more": False, "after_cursor": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_ticket_fields",
            {"locale": "en-us"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("locale", "en-us") in params
        assert result["ticket_fields"][0]["id"] == "100"
        assert result["ticket_fields"][0]["custom_field_options"][0]["value"] == "high"


# ---- organizations ---------------------------------------------------------


class TestOrganizations:
    def test_list_organizations(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "organizations": [
                            {
                                "id": 7,
                                "name": "Acme",
                                "domain_names": ["acme.com"],
                                "tags": ["enterprise"],
                            }
                        ],
                        "meta": {"has_more": True, "after_cursor": "c1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_organizations",
            {"page[size]": 50},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("page[size]", "50") in params
        assert result["organizations"][0]["id"] == "7"
        assert result["meta"]["after_cursor"] == "c1"

    def test_get_organization(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "organization": {
                            "id": 7,
                            "name": "Acme",
                            "domain_names": ["acme.com"],
                            "external_id": "ext",
                            "organization_fields": {"plan": "ent"},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.get_organization",
            {"organization_id": "7"},
            _credentials(),
        )
        assert result["organization"]["id"] == "7"
        assert result["organization"]["external_id"] == "ext"
        assert result["organization"]["organization_fields"] == {"plan": "ent"}

    def test_get_organization_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zendesk.get_organization", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_organization_tickets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tickets": [{"id": 1, "subject": "X", "status": "open"}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.list_organization_tickets",
            {"organization_id": "7", "page[after]": "cur"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/api/v2/organizations/7/tickets.json" in url
        params = session.request.call_args.kwargs["params"]
        assert ("page[after]", "cur") in params


# ---- tag delta -------------------------------------------------------------


class TestTagDelta:
    def test_add_tags_requires_non_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.add_ticket_tags",
                {"ticket_id": "1", "tags": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body={"tags": ["vip", "billing"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.add_ticket_tags",
            {"ticket_id": "1", "tags": ["vip"]},
            _credentials(),
        )
        method = session.request.call_args.args[0]
        url = session.request.call_args.args[1]
        body = session.request.call_args.kwargs["json"]
        assert method == "PUT"
        assert "/api/v2/tickets/1/tags.json" in url
        assert body == {"tags": ["vip"]}
        assert result["tags"] == ["vip", "billing"]

    def test_remove_tags(self):
        session = fake_session([FakeResponse(200, json_body={"tags": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.remove_ticket_tags",
            {"ticket_id": "1", "tags": ["vip"]},
            _credentials(),
        )
        method = session.request.call_args.args[0]
        assert method == "DELETE"
        body = session.request.call_args.kwargs["json"]
        assert body == {"tags": ["vip"]}
        assert result == {"tags": []}


# ---- macros ----------------------------------------------------------------


class TestMacros:
    def test_list_macros_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "macros": [
                            {
                                "id": 42,
                                "title": "Refund",
                                "active": True,
                                "actions": [{"field": "status", "value": "solved"}],
                            }
                        ],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_macros",
            {
                "access": "shared",
                "active": True,
                "category": "Billing",
                "group_id": "9",
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("access", "shared") in params
        assert ("active", "true") in params
        assert ("category", "Billing") in params
        assert ("group_id", "9") in params
        assert result["macros"][0]["id"] == "42"

    def test_apply_macro(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": {
                            "ticket": {
                                "id": 1,
                                "subject": "Refund",
                                "status": "solved",
                                "tags": ["refund"],
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.apply_macro",
            {"ticket_id": "1", "macro_id": "42"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/api/v2/tickets/1/macros/42/apply.json" in url
        assert result["result"]["ticket"]["status"] == "solved"


# ---- satisfaction ratings --------------------------------------------------


class TestSatisfactionRatings:
    def test_list_satisfaction_ratings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "satisfaction_ratings": [
                            {
                                "id": 1,
                                "ticket_id": 99,
                                "score": "good",
                                "comment": "thanks",
                                "requester_id": 5,
                                "assignee_id": 7,
                            }
                        ],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.list_satisfaction_ratings",
            {"score": "good", "start_time": 1700000000, "end_time": 1700100000},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert ("score", "good") in params
        assert ("start_time", "1700000000") in params
        assert ("end_time", "1700100000") in params
        r = result["satisfaction_ratings"][0]
        assert r["ticket_id"] == "99"
        assert r["requester_id"] == "5"
        assert r["score"] == "good"


# ---- tickets: lifecycle, relationships, audits, deleted, suspended ---------

_JOB = {"job_status": {"id": "abc123", "status": "queued", "job_type": "Bulk"}}


class TestTicketLifecycle:
    def test_delete_ticket_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.delete_ticket",
                {"ticket_id": "1", "confirm": False},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_ticket(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.delete_ticket",
            {"ticket_id": "42", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == "https://acme.zendesk.com/api/v2/tickets/42.json"
        assert result == {"deleted": True, "ticket_id": "42"}

    def test_path_id_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zendesk.delete_ticket",
                {"ticket_id": "../users/1", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_many_tickets(self):
        session = fake_session([FakeResponse(200, json_body=_JOB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.delete_many_tickets",
            {"ticket_ids": ["1", 2], "confirm": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/tickets/destroy_many.json")
        assert kw["params"] == [("ids", "1,2")]
        assert result["job_status"]["id"] == "abc123"

    def test_id_list_cap(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.show_many_tickets",
                {"ticket_ids": [str(i) for i in range(101)]},
                _credentials(),
            )

    def test_show_many_tickets(self):
        session = fake_session(
            [FakeResponse(200, json_body={"tickets": [{"id": 1, "subject": "A"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.show_many_tickets", {"ticket_ids": ["1", "3"]}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "GET"
        assert url.endswith("/api/v2/tickets/show_many.json")
        assert kw["params"] == [("ids", "1,3")]
        assert result["tickets"][0]["id"] == "1"

    def test_count_tickets(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": {"value": 12, "refreshed_at": "t"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.count_tickets", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/tickets/count.json")
        assert result == {"count": {"value": 12, "refreshed_at": "t"}}

    def test_update_many_tickets(self):
        session = fake_session([FakeResponse(200, json_body=_JOB)])
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.update_many_tickets",
            {
                "ticket_ids": ["1", "2"],
                "status": "solved",
                "assignee_id": "7",
                "additional_tags": ["bulk"],
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/tickets/update_many.json")
        assert kw["params"] == [("ids", "1,2")]
        assert kw["json"] == {
            "ticket": {
                "status": "solved",
                "additional_tags": ["bulk"],
                "assignee_id": 7,
            }
        }

    def test_update_many_tickets_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.update_many_tickets", {"ticket_ids": ["1"]}, _credentials()
            )

    def test_merge_tickets(self):
        session = fake_session([FakeResponse(200, json_body=_JOB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "zendesk.merge_tickets",
            {
                "target_ticket_id": "10",
                "source_ticket_ids": ["11", "12"],
                "target_comment": "merged",
                "source_comment_is_public": False,
                "confirm": True,
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/tickets/10/merge.json")
        assert kw["json"] == {
            "ids": [11, 12],
            "target_comment": "merged",
            "source_comment_is_public": False,
        }
        assert result["job_status"]["status"] == "queued"

    def test_mark_ticket_spam(self):
        session = fake_session([FakeResponse(200)])
        result = _adapter_with(session).execute(
            "zendesk.mark_ticket_spam", {"ticket_id": "5"}, _credentials()
        )
        method, url, _ = _call(session)
        assert (method, url.split(".com")[1]) == (
            "PUT",
            "/api/v2/tickets/5/mark_as_spam.json",
        )
        assert result["marked_as_spam"] is True


class TestTicketRelationships:
    @pytest.mark.parametrize(
        "capability,relation",
        [
            ("zendesk.list_ticket_collaborators", "collaborators"),
            ("zendesk.list_ticket_followers", "followers"),
            ("zendesk.list_ticket_email_ccs", "email_ccs"),
        ],
    )
    def test_ticket_users(self, capability, relation):
        session = fake_session(
            [FakeResponse(200, json_body={"users": [{"id": 3, "name": "C"}]})]
        )
        result = _adapter_with(session).execute(
            capability, {"ticket_id": "9"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith(f"/api/v2/tickets/9/{relation}.json")
        assert result["users"][0]["id"] == "3"

    def test_list_ticket_incidents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"tickets": [{"id": 4}], "meta": {"has_more": False}},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_ticket_incidents",
            {"ticket_id": "9", "page[after]": "c1"},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/tickets/9/incidents.json")
        assert ("page[after]", "c1") in kw["params"]
        assert result["tickets"][0]["id"] == "4"

    def test_list_problem_tickets(self):
        session = fake_session([FakeResponse(200, json_body={"tickets": []})])
        _adapter_with(session).execute(
            "zendesk.list_problem_tickets", {"page[size]": 10}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/problems.json")
        assert kw["params"] == [("page[size]", "10")]

    def test_get_ticket_related(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_related": {
                            "incidents": 2,
                            "followup_source_ids": [5],
                            "topic_id": None,
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_ticket_related", {"ticket_id": "9"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/tickets/9/related.json")
        assert result["ticket_related"]["incidents"] == 2
        assert result["ticket_related"]["followup_source_ids"] == ["5"]

    def test_list_user_tickets(self):
        session = fake_session([FakeResponse(200, json_body={"tickets": [{"id": 1}]})])
        result = _adapter_with(session).execute(
            "zendesk.list_user_tickets",
            {"user_id": "5", "relation": "assigned"},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/users/5/tickets/assigned.json")
        assert ("page[size]", "50") in kw["params"]
        assert result["tickets"][0]["id"] == "1"

    def test_list_user_tickets_rejects_relation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.list_user_tickets",
                {"user_id": "5", "relation": "../../x"},
                _credentials(),
            )


class TestTicketAuditsMetricsComments:
    def test_list_ticket_audits(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "audits": [
                            {
                                "id": 1,
                                "ticket_id": 9,
                                "author_id": 3,
                                "events": [
                                    {
                                        "id": 2,
                                        "type": "Change",
                                        "field_name": "status",
                                        "value": "solved",
                                        "previous_value": "open",
                                    }
                                ],
                            }
                        ],
                        "meta": {"has_more": True, "after_cursor": "x"},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_ticket_audits", {"ticket_id": "9"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/tickets/9/audits.json")
        event = result["audits"][0]["events"][0]
        assert event["field_name"] == "status"
        assert event["previous_value"] == "open"
        assert result["audits"][0]["author_id"] == "3"
        assert result["meta"]["after_cursor"] == "x"

    def test_get_ticket_audit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"audit": {"id": 7, "events": []}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_ticket_audit",
            {"ticket_id": "9", "audit_id": "7"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/tickets/9/audits/7.json")
        assert result["audit"]["id"] == "7"

    def test_get_ticket_metrics(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_metric": {
                            "id": 1,
                            "ticket_id": 9,
                            "replies": 3,
                            "reply_time_in_minutes": {"business": 5},
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_ticket_metrics", {"ticket_id": "9"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/tickets/9/metrics.json")
        assert result["ticket_metric"]["ticket_id"] == "9"
        assert result["ticket_metric"]["replies"] == 3

    def test_list_ticket_metrics(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket_metrics": [{"id": 1}]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_ticket_metrics", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/ticket_metrics.json")
        assert result["ticket_metrics"][0]["id"] == "1"

    def test_redact_comment_string(self):
        session = fake_session(
            [FakeResponse(200, json_body={"comment": {"id": 2, "body": "card ▇▇▇"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.redact_comment_string",
            {"ticket_id": "9", "comment_id": "2", "text": "4111", "confirm": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/tickets/9/comments/2/redact.json")
        assert kw["json"] == {"text": "4111"}
        assert result["comment"]["id"] == "2"

    def test_redact_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.redact_comment_string",
                {"ticket_id": "9", "comment_id": "2", "text": "x"},
                _credentials(),
            )

    def test_make_comment_private(self):
        session = fake_session([FakeResponse(200)])
        result = _adapter_with(session).execute(
            "zendesk.make_comment_private",
            {"ticket_id": "9", "comment_id": "2"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/tickets/9/comments/2/make_private.json")
        assert result == {"made_private": True, "comment_id": "2"}


class TestDeletedAndSuspendedTickets:
    def test_list_deleted_tickets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "deleted_tickets": [
                            {
                                "id": 5,
                                "subject": "Old",
                                "actor": {"id": 3, "name": "Agent"},
                                "deleted_at": "t",
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_deleted_tickets",
            {"sort_by": "deleted_at", "sort_order": "desc"},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/deleted_tickets.json")
        assert ("sort_by", "deleted_at") in kw["params"]
        assert result["deleted_tickets"][0]["actor"] == {"id": "3", "name": "Agent"}

    def test_restore_deleted_ticket(self):
        session = fake_session([FakeResponse(200)])
        result = _adapter_with(session).execute(
            "zendesk.restore_deleted_ticket", {"ticket_id": "5"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/deleted_tickets/5/restore.json")
        assert result["restored"] is True

    def test_permanently_delete_ticket(self):
        session = fake_session([FakeResponse(200, json_body=_JOB)])
        result = _adapter_with(session).execute(
            "zendesk.permanently_delete_ticket",
            {"ticket_id": "5", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/deleted_tickets/5.json")
        assert result["job_status"]["id"] == "abc123"

    def test_list_suspended_tickets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "suspended_tickets": [
                            {"id": 8, "subject": "Spam?", "cause": "Detected as spam"}
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_suspended_tickets", {"sort_by": "cause"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/suspended_tickets.json")
        assert ("sort_by", "cause") in kw["params"]
        assert result["suspended_tickets"][0]["id"] == "8"

    def test_get_suspended_ticket(self):
        session = fake_session(
            [FakeResponse(200, json_body={"suspended_ticket": {"id": 8}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_suspended_ticket",
            {"suspended_ticket_id": "8"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/suspended_tickets/8.json")
        assert result["suspended_ticket"]["id"] == "8"

    def test_recover_suspended_ticket(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket": {"id": 77, "subject": "Real"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.recover_suspended_ticket",
            {"suspended_ticket_id": "8"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/suspended_tickets/8/recover.json")
        assert result["ticket"]["id"] == "77"

    def test_delete_suspended_ticket(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.delete_suspended_ticket",
            {"suspended_ticket_id": "8", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/suspended_tickets/8.json")
        assert result["deleted"] is True


class TestJobStatuses:
    def test_list_job_statuses(self):
        session = fake_session(
            [FakeResponse(200, json_body={"job_statuses": [_JOB["job_status"]]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_job_statuses", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/job_statuses.json")
        assert result["job_statuses"][0]["id"] == "abc123"

    def test_get_job_status(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "job_status": {
                            "id": "abc123",
                            "status": "completed",
                            "results": [{"id": 1, "success": True}],
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_job_status", {"job_status_id": "abc123"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/job_statuses/abc123.json")
        assert result["job_status"]["results"] == [{"id": 1, "success": True}]

    def test_get_job_status_rejects_bad_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.get_job_status", {"job_status_id": "a/b"}, _credentials()
            )


# ---- ticket fields, forms, custom statuses ---------------------------------


class TestTicketConfiguration:
    def test_get_ticket_field_shapes_options(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_field": {
                            "id": 10,
                            "type": "tagger",
                            "title": "Plan",
                            "custom_field_options": [
                                {"id": 1, "name": "Pro", "value": "pro"}
                            ],
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_ticket_field", {"ticket_field_id": "10"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/ticket_fields/10.json")
        field = result["ticket_field"]
        assert field["id"] == "10"
        assert field["custom_field_options"][0]["id"] == "1"

    def test_create_ticket_field(self):
        session = fake_session(
            [FakeResponse(201, json_body={"ticket_field": {"id": 11, "title": "Plan"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.create_ticket_field",
            {
                "type": "tagger",
                "title": "Plan",
                "required": True,
                "custom_field_options": [{"name": "Pro", "value": "pro"}],
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/ticket_fields.json")
        assert kw["json"] == {
            "ticket_field": {
                "type": "tagger",
                "title": "Plan",
                "required": True,
                "custom_field_options": [{"name": "Pro", "value": "pro"}],
            }
        }
        assert result["ticket_field"]["id"] == "11"

    def test_update_ticket_field_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.update_ticket_field", {"ticket_field_id": "1"}, _credentials()
            )

    def test_update_ticket_field(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket_field": {"id": 11}})]
        )
        _adapter_with(session).execute(
            "zendesk.update_ticket_field",
            {"ticket_field_id": "11", "title": "Tier", "active": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/ticket_fields/11.json")
        assert kw["json"] == {"ticket_field": {"active": False, "title": "Tier"}}

    def test_delete_ticket_field(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.delete_ticket_field",
            {"ticket_field_id": "11", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/ticket_fields/11.json")
        assert result == {"deleted": True, "ticket_field_id": "11"}

    def test_delete_ticket_field_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.delete_ticket_field",
                {"ticket_field_id": "11", "confirm": "yes"},
                _credentials(),
            )

    def test_list_ticket_forms(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_forms": [
                            {"id": 5, "name": "Default", "ticket_field_ids": [1, 2]}
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_ticket_forms", {"active": True}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/ticket_forms.json")
        assert kw["params"] == [("active", "true")]
        assert result["ticket_forms"][0]["ticket_field_ids"] == ["1", "2"]

    def test_get_ticket_form(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket_form": {"id": 5}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_ticket_form", {"ticket_form_id": "5"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/ticket_forms/5.json")
        assert result["ticket_form"]["id"] == "5"

    def test_create_ticket_form(self):
        session = fake_session(
            [FakeResponse(201, json_body={"ticket_form": {"id": 6}})]
        )
        _adapter_with(session).execute(
            "zendesk.create_ticket_form",
            {"name": "Billing", "ticket_field_ids": ["1", "2"], "active": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/ticket_forms.json")
        assert kw["json"] == {
            "ticket_form": {
                "name": "Billing",
                "active": True,
                "ticket_field_ids": [1, 2],
            }
        }

    def test_update_ticket_form(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ticket_form": {"id": 6}})]
        )
        _adapter_with(session).execute(
            "zendesk.update_ticket_form",
            {"ticket_form_id": "6", "end_user_visible": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/ticket_forms/6.json")
        assert kw["json"] == {"ticket_form": {"end_user_visible": False}}

    def test_delete_ticket_form(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_ticket_form",
            {"ticket_form_id": "6", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/ticket_forms/6.json")

    def test_list_custom_statuses(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "custom_statuses": [
                            {
                                "id": 3,
                                "agent_label": "Waiting",
                                "status_category": "hold",
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_custom_statuses",
            {"status_categories": ["hold", "pending"], "active": True},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/custom_statuses.json")
        assert ("status_categories", "hold,pending") in kw["params"]
        assert ("active", "true") in kw["params"]
        assert result["custom_statuses"][0]["id"] == "3"

    def test_get_custom_status(self):
        session = fake_session(
            [FakeResponse(200, json_body={"custom_status": {"id": 3}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_custom_status", {"custom_status_id": "3"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/custom_statuses/3.json")
        assert result["custom_status"]["id"] == "3"

    def test_create_custom_status(self):
        session = fake_session(
            [FakeResponse(201, json_body={"custom_status": {"id": 4}})]
        )
        _adapter_with(session).execute(
            "zendesk.create_custom_status",
            {"status_category": "pending", "agent_label": "Awaiting vendor"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/custom_statuses.json")
        assert kw["json"] == {
            "custom_status": {
                "status_category": "pending",
                "agent_label": "Awaiting vendor",
            }
        }

    def test_update_custom_status(self):
        session = fake_session(
            [FakeResponse(200, json_body={"custom_status": {"id": 4}})]
        )
        _adapter_with(session).execute(
            "zendesk.update_custom_status",
            {"custom_status_id": "4", "active": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/custom_statuses/4.json")
        assert kw["json"] == {"custom_status": {"active": False}}


# ---- users: directory, lifecycle, identities, fields -----------------------


class TestUsersExtended:
    def test_list_users_role_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "users": [{"id": 1, "name": "A", "role": "end-user"}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_users",
            {"roles": ["end-user"], "external_id": "ext-1", "page[size]": 10},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/users.json")
        assert kw["params"] == [
            ("role[]", "end-user"),
            ("external_id", "ext-1"),
            ("page[size]", "10"),
        ]
        assert result["users"][0]["id"] == "1"

    def test_list_users_rejects_unknown_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("zendesk.list_users", {"roles": ["owner"]}, _credentials())

    def test_count_users(self):
        session = fake_session([FakeResponse(200, json_body={"count": {"value": 3}})])
        result = _adapter_with(session).execute(
            "zendesk.count_users", {"roles": ["agent"]}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/users/count.json")
        assert kw["params"] == [("role[]", "agent")]
        assert result["count"]["value"] == 3

    def test_show_many_users(self):
        session = fake_session([FakeResponse(200, json_body={"users": [{"id": 4}]})])
        result = _adapter_with(session).execute(
            "zendesk.show_many_users", {"user_ids": ["4", "5"]}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/users/show_many.json")
        assert kw["params"] == [("ids", "4,5")]
        assert result["users"][0]["id"] == "4"

    def test_autocomplete_users(self):
        session = fake_session([FakeResponse(200, json_body={"users": [{"id": 4}]})])
        _adapter_with(session).execute(
            "zendesk.autocomplete_users", {"name": "jo"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/users/autocomplete.json")
        assert kw["params"] == [("name", "jo")]

    def test_get_user_related(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user_related": {"requested_tickets": 5, "ccd_tickets": 1}
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_user_related", {"user_id": "4"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/users/4/related.json")
        assert result["user_related"]["requested_tickets"] == 5

    def test_merge_users(self):
        session = fake_session(
            [FakeResponse(200, json_body={"user": {"id": 9, "name": "Kept"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.merge_users",
            {"source_user_id": "4", "target_user_id": "9", "confirm": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/users/4/merge.json")
        assert kw["json"] == {"user": {"id": 9}}
        assert result["user"]["id"] == "9"

    def test_merge_users_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.merge_users",
                {"source_user_id": "4", "target_user_id": "9"},
                _credentials(),
            )

    def test_delete_user(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 4}})])
        result = _adapter_with(session).execute(
            "zendesk.delete_user", {"user_id": "4", "confirm": True}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/users/4.json")
        assert result == {"deleted": True, "user_id": "4"}

    def test_list_deleted_users(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"deleted_users": [{"id": 4, "name": "Gone"}]}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_deleted_users", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/deleted_users.json")
        assert result["deleted_users"][0]["name"] == "Gone"

    def test_permanently_delete_user(self):
        session = fake_session([FakeResponse(200, json_body={"deleted_user": {}})])
        _adapter_with(session).execute(
            "zendesk.permanently_delete_user",
            {"user_id": "4", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/deleted_users/4.json")

    def test_update_user_new_fields(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 4}})])
        _adapter_with(session).execute(
            "zendesk.update_user",
            {"user_id": "4", "details": "Oslo", "notes": "VIP"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "user": {"details": "Oslo", "notes": "VIP"}
        }

    def test_update_user_ignores_role_and_suspension(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 4}})])
        _adapter_with(session).execute(
            "zendesk.update_user",
            {"user_id": "4", "name": "A", "role": "admin", "suspended": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"user": {"name": "A"}}

    def test_update_user_schema_keeps_privilege_fields_out(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "zendesk.update_user"
        )
        props = cap["parameter_schema"]["properties"]
        assert "role" not in props and "suspended" not in props


_IDENTITY = {"id": 30, "user_id": 4, "type": "email", "value": "a@x", "primary": True}


class TestUserIdentities:
    def test_list_user_identities(self):
        session = fake_session(
            [FakeResponse(200, json_body={"identities": [_IDENTITY]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_user_identities", {"user_id": "4"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/users/4/identities.json")
        assert result["identities"][0] == {
            "id": "30",
            "user_id": "4",
            "type": "email",
            "value": "a@x",
            "verified": None,
            "primary": True,
            "deliverable_state": None,
            "undeliverable_count": None,
            "created_at": None,
            "updated_at": None,
        }

    def test_get_user_identity(self):
        session = fake_session([FakeResponse(200, json_body={"identity": _IDENTITY})])
        _adapter_with(session).execute(
            "zendesk.get_user_identity",
            {"user_id": "4", "identity_id": "30"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/users/4/identities/30.json")

    def test_create_user_identity(self):
        session = fake_session([FakeResponse(201, json_body={"identity": _IDENTITY})])
        _adapter_with(session).execute(
            "zendesk.create_user_identity",
            {"user_id": "4", "type": "email", "value": "b@x", "verified": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/users/4/identities.json")
        assert kw["json"] == {
            "identity": {"type": "email", "value": "b@x", "verified": True}
        }

    def test_update_user_identity(self):
        session = fake_session([FakeResponse(200, json_body={"identity": _IDENTITY})])
        _adapter_with(session).execute(
            "zendesk.update_user_identity",
            {"user_id": "4", "identity_id": "30", "verified": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/users/4/identities/30.json")
        assert kw["json"] == {"identity": {"verified": True}}

    @pytest.mark.parametrize(
        "capability,suffix",
        [
            ("zendesk.make_user_identity_primary", "make_primary"),
            ("zendesk.verify_user_identity", "verify"),
            ("zendesk.request_user_verification", "request_verification"),
        ],
    )
    def test_identity_actions(self, capability, suffix):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"identities": [_IDENTITY], "identity": _IDENTITY}
                )
            ]
        )
        _adapter_with(session).execute(
            capability, {"user_id": "4", "identity_id": "30"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith(f"/api/v2/users/4/identities/30/{suffix}.json")

    def test_identity_action_requires_identity(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.verify_user_identity", {"user_id": "4"}, _credentials()
            )

    def test_delete_user_identity(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.delete_user_identity",
            {"user_id": "4", "identity_id": "30", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/users/4/identities/30.json")
        assert result == {"deleted": True, "identity_id": "30"}


class TestUserFields:
    def test_list_user_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user_fields": [
                            {
                                "id": 7,
                                "key": "plan",
                                "custom_field_options": [{"id": 1, "name": "A"}],
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_user_fields", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/user_fields.json")
        assert result["user_fields"][0]["key"] == "plan"
        assert result["user_fields"][0]["custom_field_options"][0]["id"] == "1"

    def test_get_user_field(self):
        session = fake_session([FakeResponse(200, json_body={"user_field": {"id": 7}})])
        _adapter_with(session).execute(
            "zendesk.get_user_field", {"user_field_id": "7"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/user_fields/7.json")

    def test_create_user_field(self):
        session = fake_session([FakeResponse(201, json_body={"user_field": {"id": 8}})])
        _adapter_with(session).execute(
            "zendesk.create_user_field",
            {"type": "text", "key": "plan", "title": "Plan", "active": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/user_fields.json")
        assert kw["json"] == {
            "user_field": {
                "type": "text",
                "key": "plan",
                "title": "Plan",
                "active": True,
            }
        }

    def test_update_user_field(self):
        session = fake_session([FakeResponse(200, json_body={"user_field": {"id": 8}})])
        _adapter_with(session).execute(
            "zendesk.update_user_field",
            {"user_field_id": "8", "title": "Tier"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/user_fields/8.json")
        assert kw["json"] == {"user_field": {"title": "Tier"}}

    def test_delete_user_field(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_user_field",
            {"user_field_id": "8", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/user_fields/8.json")


# ---- organizations: writes, lookups, memberships, fields -------------------


_MEMBERSHIP = {"id": 50, "user_id": 4, "organization_id": 7, "default": True}


class TestOrganizationsExtended:
    def test_create_organization(self):
        session = fake_session(
            [FakeResponse(201, json_body={"organization": {"id": 7, "name": "Acme"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.create_organization",
            {
                "name": "Acme",
                "domain_names": ["acme.com"],
                "group_id": "9",
                "organization_fields": {"tier": "gold"},
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/organizations.json")
        assert kw["json"] == {
            "organization": {
                "name": "Acme",
                "domain_names": ["acme.com"],
                "group_id": 9,
                "organization_fields": {"tier": "gold"},
            }
        }
        assert result["organization"]["id"] == "7"

    def test_update_organization(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organization": {"id": 7}})]
        )
        _adapter_with(session).execute(
            "zendesk.update_organization",
            {"organization_id": "7", "notes": "renewal Q3"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/organizations/7.json")
        assert kw["json"] == {"organization": {"notes": "renewal Q3"}}

    def test_update_organization_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.update_organization", {"organization_id": "7"}, _credentials()
            )

    def test_delete_organization(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.delete_organization",
            {"organization_id": "7", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/organizations/7.json")
        assert result["deleted"] is True

    def test_search_organizations(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"organizations": [{"id": 7, "name": "Acme"}]}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.search_organizations", {"external_id": "crm-1"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/organizations/search.json")
        assert kw["params"] == [("external_id", "crm-1")]
        assert result["organizations"][0]["name"] == "Acme"

    def test_search_organizations_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("zendesk.search_organizations", {}, _credentials())

    def test_autocomplete_organizations(self):
        session = fake_session([FakeResponse(200, json_body={"organizations": []})])
        _adapter_with(session).execute(
            "zendesk.autocomplete_organizations", {"name": "ac"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/organizations/autocomplete.json")
        assert kw["params"] == [("name", "ac")]

    def test_list_organization_users(self):
        session = fake_session([FakeResponse(200, json_body={"users": [{"id": 4}]})])
        result = _adapter_with(session).execute(
            "zendesk.list_organization_users", {"organization_id": "7"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/organizations/7/users.json")
        assert result["users"][0]["id"] == "4"

    def test_get_organization_related(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "organization_related": {"tickets_count": 3, "users_count": 2}
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_organization_related", {"organization_id": "7"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/organizations/7/related.json")
        assert result["organization_related"] == {"tickets_count": 3, "users_count": 2}


class TestOrganizationMemberships:
    @pytest.mark.parametrize(
        "params,suffix",
        [
            ({}, "/api/v2/organization_memberships.json"),
            ({"user_id": "4"}, "/api/v2/users/4/organization_memberships.json"),
            (
                {"organization_id": "7"},
                "/api/v2/organizations/7/organization_memberships.json",
            ),
        ],
    )
    def test_list_paths(self, params, suffix):
        session = fake_session(
            [FakeResponse(200, json_body={"organization_memberships": [_MEMBERSHIP]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_organization_memberships", params, _credentials()
        )
        assert _call(session)[1].endswith(suffix)
        assert result["organization_memberships"][0]["organization_id"] == "7"

    def test_get_organization_membership(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organization_membership": _MEMBERSHIP})]
        )
        _adapter_with(session).execute(
            "zendesk.get_organization_membership",
            {"organization_membership_id": "50"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/organization_memberships/50.json")

    def test_create_organization_membership(self):
        session = fake_session(
            [FakeResponse(201, json_body={"organization_membership": _MEMBERSHIP})]
        )
        _adapter_with(session).execute(
            "zendesk.create_organization_membership",
            {"user_id": "4", "organization_id": "7", "default": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/organization_memberships.json")
        assert kw["json"] == {
            "organization_membership": {
                "user_id": 4,
                "organization_id": 7,
                "default": True,
            }
        }

    def test_delete_organization_membership(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_organization_membership",
            {"organization_membership_id": "50", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/organization_memberships/50.json")

    def test_set_default_organization(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organization_memberships": [_MEMBERSHIP]})]
        )
        _adapter_with(session).execute(
            "zendesk.set_default_organization",
            {"user_id": "4", "organization_membership_id": "50"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith(
            "/api/v2/users/4/organization_memberships/50/make_default.json"
        )


class TestOrganizationFields:
    def test_list_organization_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"organization_fields": [{"id": 3, "key": "tier"}]}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_organization_fields", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/organization_fields.json")
        assert result["organization_fields"][0]["key"] == "tier"

    def test_get_organization_field(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organization_field": {"id": 3}})]
        )
        _adapter_with(session).execute(
            "zendesk.get_organization_field",
            {"organization_field_id": "3"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/organization_fields/3.json")

    def test_create_organization_field(self):
        session = fake_session(
            [FakeResponse(201, json_body={"organization_field": {"id": 3}})]
        )
        _adapter_with(session).execute(
            "zendesk.create_organization_field",
            {"type": "dropdown", "key": "tier", "title": "Tier"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/organization_fields.json")
        assert kw["json"]["organization_field"]["key"] == "tier"

    def test_update_organization_field(self):
        session = fake_session(
            [FakeResponse(200, json_body={"organization_field": {"id": 3}})]
        )
        _adapter_with(session).execute(
            "zendesk.update_organization_field",
            {"organization_field_id": "3", "active": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/organization_fields/3.json")
        assert kw["json"] == {"organization_field": {"active": False}}

    def test_delete_organization_field(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_organization_field",
            {"organization_field_id": "3", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/organization_fields/3.json")


# ---- groups and group memberships ------------------------------------------


_GROUP_MEMBERSHIP = {"id": 60, "user_id": 3, "group_id": 9, "default": False}


class TestGroupsExtended:
    def test_get_group(self):
        session = fake_session(
            [FakeResponse(200, json_body={"group": {"id": 9, "name": "Tier 2"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_group", {"group_id": "9"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/groups/9.json")
        assert result["group"]["name"] == "Tier 2"

    def test_list_assignable_groups(self):
        session = fake_session([FakeResponse(200, json_body={"groups": [{"id": 9}]})])
        result = _adapter_with(session).execute(
            "zendesk.list_assignable_groups", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/groups/assignable.json")
        assert result["groups"][0]["id"] == "9"

    def test_create_group(self):
        session = fake_session([FakeResponse(201, json_body={"group": {"id": 10}})])
        _adapter_with(session).execute(
            "zendesk.create_group",
            {"name": "VIP", "is_public": False},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/groups.json")
        assert kw["json"] == {"group": {"name": "VIP", "is_public": False}}

    def test_update_group(self):
        session = fake_session([FakeResponse(200, json_body={"group": {"id": 10}})])
        _adapter_with(session).execute(
            "zendesk.update_group", {"group_id": "10", "name": "VIP+"}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/groups/10.json")
        assert kw["json"] == {"group": {"name": "VIP+"}}

    def test_delete_group(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_group", {"group_id": "10", "confirm": True}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/groups/10.json")

    @pytest.mark.parametrize(
        "params,suffix",
        [
            ({}, "/api/v2/group_memberships.json"),
            ({"user_id": "3"}, "/api/v2/users/3/group_memberships.json"),
            ({"group_id": "9"}, "/api/v2/groups/9/memberships.json"),
        ],
    )
    def test_list_group_memberships(self, params, suffix):
        session = fake_session(
            [FakeResponse(200, json_body={"group_memberships": [_GROUP_MEMBERSHIP]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_group_memberships", params, _credentials()
        )
        assert _call(session)[1].endswith(suffix)
        assert result["group_memberships"][0]["group_id"] == "9"

    def test_get_group_membership(self):
        session = fake_session(
            [FakeResponse(200, json_body={"group_membership": _GROUP_MEMBERSHIP})]
        )
        _adapter_with(session).execute(
            "zendesk.get_group_membership",
            {"group_membership_id": "60"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/group_memberships/60.json")

    def test_create_group_membership(self):
        session = fake_session(
            [FakeResponse(201, json_body={"group_membership": _GROUP_MEMBERSHIP})]
        )
        _adapter_with(session).execute(
            "zendesk.create_group_membership",
            {"user_id": "3", "group_id": "9"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/group_memberships.json")
        assert kw["json"] == {"group_membership": {"user_id": 3, "group_id": 9}}

    def test_delete_group_membership(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_group_membership",
            {"group_membership_id": "60", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/group_memberships/60.json")

    def test_set_default_group(self):
        session = fake_session(
            [FakeResponse(200, json_body={"group_memberships": [_GROUP_MEMBERSHIP]})]
        )
        _adapter_with(session).execute(
            "zendesk.set_default_group",
            {"user_id": "3", "group_membership_id": "60"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/users/3/group_memberships/60/make_default.json")


# ---- business rules --------------------------------------------------------


_RULE_CASES = [
    # noun, id param, base path, item key
    ("trigger", "trigger_id", "/api/v2/triggers", "trigger"),
    ("automation", "automation_id", "/api/v2/automations", "automation"),
    ("macro", "macro_id", "/api/v2/macros", "macro"),
    ("view", "view_id", "/api/v2/views", "view"),
    ("sla_policy", "sla_policy_id", "/api/v2/slas/policies", "sla_policy"),
    (
        "trigger_category",
        "trigger_category_id",
        "/api/v2/trigger_categories",
        "trigger_category",
    ),
]


class TestBusinessRules:
    @pytest.mark.parametrize("noun,id_name,path,item", _RULE_CASES)
    def test_get(self, noun, id_name, path, item):
        session = fake_session(
            [FakeResponse(200, json_body={item: {"id": 5, "title": "R", "extra": 1}})]
        )
        result = _adapter_with(session).execute(
            f"zendesk.get_{noun}", {id_name: "5"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith(f"{path}/5.json")
        assert result[item]["id"] == "5"
        assert "extra" not in result[item]

    @pytest.mark.parametrize("noun,id_name,path,item", _RULE_CASES)
    def test_update(self, noun, id_name, path, item):
        session = fake_session([FakeResponse(200, json_body={item: {"id": 5}})])
        change = {"active": False} if noun == "macro" else {"position": 2}
        _adapter_with(session).execute(
            f"zendesk.update_{noun}",
            {id_name: "5", **change},
            _credentials(),
        )
        method, url, kw = _call(session)
        expected = "PATCH" if noun == "trigger_category" else "PUT"
        assert method == expected
        assert url.endswith(f"{path}/5.json")
        assert kw["json"] == {item: change}

    @pytest.mark.parametrize("noun,id_name,path,item", _RULE_CASES)
    def test_update_requires_change(self, noun, id_name, path, item):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(f"zendesk.update_{noun}", {id_name: "5"}, _credentials())

    @pytest.mark.parametrize("noun,id_name,path,item", _RULE_CASES)
    def test_delete(self, noun, id_name, path, item):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            f"zendesk.delete_{noun}", {id_name: "5", "confirm": True}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith(f"{path}/5.json")
        assert result == {"deleted": True, id_name: "5"}

    @pytest.mark.parametrize("noun,id_name,path,item", _RULE_CASES)
    def test_delete_requires_confirm(self, noun, id_name, path, item):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(f"zendesk.delete_{noun}", {id_name: "5"}, _credentials())

    def test_create_trigger(self):
        session = fake_session(
            [FakeResponse(201, json_body={"trigger": {"id": 5, "category_id": "77"}})]
        )
        conditions = {"all": [{"field": "status", "operator": "is", "value": "new"}]}
        actions = [{"field": "group_id", "value": "9"}]
        result = _adapter_with(session).execute(
            "zendesk.create_trigger",
            {
                "title": "Route new",
                "conditions": conditions,
                "actions": actions,
                "category_id": "77",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/triggers.json")
        assert kw["json"] == {
            "trigger": {
                "title": "Route new",
                "category_id": "77",
                "conditions": conditions,
                "actions": actions,
            }
        }
        assert result["trigger"]["category_id"] == "77"

    def test_create_trigger_requires_actions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.create_trigger",
                {"title": "x", "conditions": {"all": []}},
                _credentials(),
            )

    def test_create_view(self):
        session = fake_session([FakeResponse(201, json_body={"view": {"id": 3}})])
        _adapter_with(session).execute(
            "zendesk.create_view",
            {
                "title": "Urgent",
                "all": [{"field": "priority", "operator": "is", "value": "urgent"}],
                "output": {"columns": ["subject"]},
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/views.json")
        assert kw["json"]["view"]["output"] == {"columns": ["subject"]}

    def test_create_macro(self):
        session = fake_session([FakeResponse(201, json_body={"macro": {"id": 3}})])
        _adapter_with(session).execute(
            "zendesk.create_macro",
            {
                "title": "Close",
                "actions": [{"field": "status", "value": "solved"}],
                "restriction": {"type": "Group", "ids": [9]},
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "macro": {
                "title": "Close",
                "restriction": {"type": "Group", "ids": [9]},
                "actions": [{"field": "status", "value": "solved"}],
            }
        }

    def test_create_sla_policy(self):
        session = fake_session([FakeResponse(201, json_body={"sla_policy": {"id": 3}})])
        metrics = [
            {
                "priority": "urgent",
                "metric": "first_reply_time",
                "target": 30,
                "business_hours": False,
            }
        ]
        _adapter_with(session).execute(
            "zendesk.create_sla_policy",
            {"title": "VIP", "filter": {"all": []}, "policy_metrics": metrics},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/slas/policies.json")
        assert kw["json"]["sla_policy"]["policy_metrics"] == metrics

    def test_create_automation_and_category(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"automation": {"id": 1}}),
                FakeResponse(201, json_body={"trigger_category": {"id": 2}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "zendesk.create_automation",
            {"title": "Close stale", "conditions": {"all": []}, "actions": []},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith("/api/v2/automations.json")
        adapter.execute(
            "zendesk.create_trigger_category", {"name": "Routing"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/trigger_categories.json")
        assert kw["json"] == {"trigger_category": {"name": "Routing"}}

    def test_list_triggers_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "triggers": [{"id": 1, "title": "T"}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_triggers",
            {"active": True, "category_id": "77", "sort_by": "position"},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/triggers.json")
        assert kw["params"] == [
            ("active", "true"),
            ("category_id", "77"),
            ("sort_by", "position"),
            ("page[size]", "100"),
        ]
        assert result["triggers"][0]["id"] == "1"
        assert result["meta"]["has_more"] is False

    def test_list_trigger_categories(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"trigger_categories": [{"id": 7, "name": "R"}]}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_trigger_categories", {"sort": "position"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/trigger_categories.json")
        assert ("sort", "position") in kw["params"]
        assert result["trigger_categories"][0]["name"] == "R"

    def test_list_automations(self):
        session = fake_session([FakeResponse(200, json_body={"automations": []})])
        _adapter_with(session).execute(
            "zendesk.list_automations", {"active": False}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/automations.json")
        assert ("active", "false") in kw["params"]

    def test_list_sla_policies_unpaginated(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sla_policies": [{"id": 1, "title": "VIP"}]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_sla_policies", {}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/slas/policies.json")
        assert kw["params"] is None
        assert result == {
            "sla_policies": [
                {
                    "id": "1",
                    "title": "VIP",
                    "description": None,
                    "position": None,
                    "filter": None,
                    "policy_metrics": None,
                    "created_at": None,
                    "updated_at": None,
                }
            ]
        }

    @pytest.mark.parametrize(
        "capability,path,key",
        [
            ("zendesk.search_triggers", "/api/v2/triggers/search.json", "triggers"),
            (
                "zendesk.search_automations",
                "/api/v2/automations/search.json",
                "automations",
            ),
            ("zendesk.search_macros", "/api/v2/macros/search.json", "macros"),
            ("zendesk.search_views", "/api/v2/views/search.json", "views"),
        ],
    )
    def test_search(self, capability, path, key):
        session = fake_session(
            [FakeResponse(200, json_body={key: [{"id": 1}], "count": 1})]
        )
        result = _adapter_with(session).execute(
            capability, {"query": "refund", "active": True}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith(path)
        assert kw["params"] == [("query", "refund"), ("active", "true")]
        assert result[key][0]["id"] == "1"
        assert result["count"] == 1

    def test_count_view_tickets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "view_count": {"view_id": 3, "value": 12, "fresh": True}
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.count_view_tickets", {"view_id": "3"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/views/3/count.json")
        assert result["view_count"]["view_id"] == "3"
        assert result["view_count"]["value"] == 12


# ---- tags, search, satisfaction, incremental exports -----------------------


class TestTagsAndSearch:
    def test_list_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body={"tags": [{"name": "vip", "count": 4}]})]
        )
        result = _adapter_with(session).execute("zendesk.list_tags", {}, _credentials())
        assert _call(session)[1].endswith("/api/v2/tags.json")
        assert result["tags"] == [{"name": "vip", "count": 4}]

    def test_autocomplete_tags(self):
        session = fake_session([FakeResponse(200, json_body={"tags": ["vip", "vipx"]})])
        result = _adapter_with(session).execute(
            "zendesk.autocomplete_tags", {"name": "vi"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/autocomplete/tags.json")
        assert kw["params"] == [("name", "vi")]
        assert result["tags"] == ["vip", "vipx"]

    def test_list_ticket_tags(self):
        session = fake_session([FakeResponse(200, json_body={"tags": ["a"]})])
        result = _adapter_with(session).execute(
            "zendesk.list_ticket_tags", {"ticket_id": "3"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url.endswith("/api/v2/tickets/3/tags.json")
        assert result["tags"] == ["a"]

    def test_set_ticket_tags(self):
        session = fake_session([FakeResponse(200, json_body={"tags": ["b"]})])
        result = _adapter_with(session).execute(
            "zendesk.set_ticket_tags", {"ticket_id": "3", "tags": ["b"]}, _credentials()
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/tickets/3/tags.json")
        assert kw["json"] == {"tags": ["b"]}
        assert result["tags"] == ["b"]

    def test_search_all(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "result_type": "user",
                                "id": 4,
                                "name": "A",
                                "email": "a@x",
                            }
                        ],
                        "count": 1,
                        "next_page": None,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.search_all", {"query": "acme", "page": 2}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/search.json")
        assert kw["params"] == [("query", "acme"), ("per_page", "50"), ("page", "2")]
        assert result["results"][0]["result_type"] == "user"
        assert result["results"][0]["id"] == "4"

    def test_count_search_results(self):
        session = fake_session([FakeResponse(200, json_body={"count": 42})])
        result = _adapter_with(session).execute(
            "zendesk.count_search_results", {"query": "type:ticket"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/search/count.json")
        assert result == {"count": 42}

    def test_export_search_results(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": 1, "result_type": "ticket"}],
                        "meta": {"has_more": True, "after_cursor": "n"},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.export_search_results",
            {"query": "status:open", "type": "ticket", "page[after]": "m"},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/search/export.json")
        assert ("filter[type]", "ticket") in kw["params"]
        assert ("page[after]", "m") in kw["params"]
        assert result["meta"] == {"has_more": True, "after_cursor": "n"}

    def test_export_search_rejects_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.export_search_results",
                {"query": "x", "type": "article"},
                _credentials(),
            )


class TestSatisfactionExtended:
    def test_get_satisfaction_rating(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "satisfaction_rating": {"id": 1, "ticket_id": 9, "score": "bad"}
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_satisfaction_rating",
            {"satisfaction_rating_id": "1"},
            _credentials(),
        )
        assert _call(session)[1].endswith("/api/v2/satisfaction_ratings/1.json")
        assert result["satisfaction_rating"]["ticket_id"] == "9"

    def test_list_satisfaction_reasons(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "reasons": [{"id": 1, "reason_code": 5, "value": "Slow"}]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_satisfaction_reasons", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/satisfaction_reasons.json")
        assert result["reasons"][0]["value"] == "Slow"


class TestIncrementalExports:
    def test_incremental_tickets_start_time(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tickets": [{"id": 1, "subject": "S"}],
                        "after_cursor": "c2",
                        "end_of_stream": False,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.incremental_tickets",
            {"start_time": 1700000000, "per_page": 5000},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/incremental/tickets/cursor.json")
        assert kw["params"] == [("start_time", "1700000000"), ("per_page", "1000")]
        assert result["after_cursor"] == "c2"
        assert result["tickets"][0]["id"] == "1"

    def test_incremental_users_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body={"users": [], "end_of_stream": True})]
        )
        result = _adapter_with(session).execute(
            "zendesk.incremental_users", {"cursor": "abc"}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/incremental/users/cursor.json")
        assert kw["params"] == [("cursor", "abc")]
        assert result["end_of_stream"] is True

    def test_incremental_requires_start(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("zendesk.incremental_tickets", {}, _credentials())

    def test_incremental_organizations(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "organizations": [{"id": 7, "name": "Acme"}],
                        "end_time": 1700000100,
                        "end_of_stream": True,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.incremental_organizations",
            {"start_time": 1700000000},
            _credentials(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/incremental/organizations.json")
        assert kw["params"] == [("start_time", "1700000000")]
        assert result["end_time"] == 1700000100
        assert result["organizations"][0]["id"] == "7"

    def test_incremental_ticket_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_events": [
                            {"id": 1, "ticket_id": 9, "event_type": "Change"}
                        ],
                        "end_time": 5,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.incremental_ticket_events", {"start_time": 1}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/incremental/ticket_events.json")
        assert result["ticket_events"][0]["ticket_id"] == "9"

    def test_incremental_ticket_metric_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ticket_metric_events": [
                            {"id": 1, "ticket_id": 9, "metric": "reply_time"}
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.incremental_ticket_metric_events",
            {"start_time": 1},
            _credentials(),
        )
        assert _call(session)[1].endswith(
            "/api/v2/incremental/ticket_metric_events.json"
        )
        assert result["ticket_metric_events"][0]["metric"] == "reply_time"


# ---- help center -----------------------------------------------------------


class TestHelpCenterArticles:
    @pytest.mark.parametrize(
        "params,suffix",
        [
            ({}, "/api/v2/help_center/articles.json"),
            ({"locale": "en-US"}, "/api/v2/help_center/en-us/articles.json"),
            ({"section_id": "4"}, "/api/v2/help_center/sections/4/articles.json"),
            (
                {"category_id": "2", "locale": "fr"},
                "/api/v2/help_center/fr/categories/2/articles.json",
            ),
            ({"author_id": "3"}, "/api/v2/help_center/users/3/articles.json"),
        ],
    )
    def test_list_articles_paths(self, params, suffix):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "articles": [{"id": 1, "title": "Reset", "section_id": 4}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_articles", params, _credentials()
        )
        assert _call(session)[1].endswith(suffix)
        assert result["articles"][0]["section_id"] == "4"

    def test_list_articles_query(self):
        session = fake_session([FakeResponse(200, json_body={"articles": []})])
        _adapter_with(session).execute(
            "zendesk.list_articles",
            {"label_names": ["a", "b"], "sort_by": "title"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == [
            ("sort_by", "title"),
            ("label_names", "a,b"),
            ("page[size]", "30"),
        ]

    def test_locale_rejects_path_tricks(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.list_articles", {"locale": "../../users"}, _credentials()
            )

    def test_get_article(self):
        session = fake_session(
            [FakeResponse(200, json_body={"article": {"id": 1, "body": "<p>x</p>"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_article", {"article_id": "1"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/help_center/articles/1.json")
        assert result["article"]["body"] == "<p>x</p>"

    def test_create_article(self):
        session = fake_session([FakeResponse(201, json_body={"article": {"id": 9}})])
        result = _adapter_with(session).execute(
            "zendesk.create_article",
            {
                "section_id": "4",
                "title": "How to",
                "body": "<p>Steps</p>",
                "permission_group_id": "12",
                "draft": True,
                "notify_subscribers": False,
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/help_center/sections/4/articles.json")
        assert kw["json"] == {
            "article": {
                "title": "How to",
                "permission_group_id": 12,
                "user_segment_id": None,
                "body": "<p>Steps</p>",
                "draft": True,
            },
            "notify_subscribers": False,
        }
        assert result["article"]["id"] == "9"

    def test_update_article(self):
        session = fake_session([FakeResponse(200, json_body={"article": {"id": 9}})])
        _adapter_with(session).execute(
            "zendesk.update_article",
            {"article_id": "9", "section_id": "5", "promoted": True},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/help_center/articles/9.json")
        assert kw["json"] == {"article": {"promoted": True, "section_id": 5}}

    def test_update_article_translation(self):
        session = fake_session(
            [FakeResponse(200, json_body={"translation": {"id": 1, "locale": "en-us"}})]
        )
        result = _adapter_with(session).execute(
            "zendesk.update_article_translation",
            {"article_id": "9", "locale": "en-us", "title": "New"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/help_center/articles/9/translations/en-us.json")
        assert kw["json"] == {"translation": {"title": "New"}}
        assert result["translation"]["locale"] == "en-us"

    def test_update_article_translation_requires_locale(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "zendesk.update_article_translation",
                {"article_id": "9", "title": "New"},
                _credentials(),
            )

    def test_list_article_translations(self):
        session = fake_session(
            [FakeResponse(200, json_body={"translations": [{"id": 1, "source_id": 9}]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_article_translations", {"article_id": "9"}, _credentials()
        )
        assert _call(session)[1].endswith(
            "/api/v2/help_center/articles/9/translations.json"
        )
        assert result["translations"][0]["source_id"] == "9"

    def test_archive_article(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.archive_article", {"article_id": "9"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/help_center/articles/9.json")
        assert result == {"archived": True, "article_id": "9"}


class TestHelpCenterStructure:
    def test_list_sections_in_category(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sections": [{"id": 4, "category_id": 2}]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_sections", {"category_id": "2"}, _credentials()
        )
        assert _call(session)[1].endswith(
            "/api/v2/help_center/categories/2/sections.json"
        )
        assert result["sections"][0]["category_id"] == "2"

    def test_get_section(self):
        session = fake_session([FakeResponse(200, json_body={"section": {"id": 4}})])
        _adapter_with(session).execute(
            "zendesk.get_section", {"section_id": "4", "locale": "de"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/help_center/de/sections/4.json")

    def test_create_section(self):
        session = fake_session([FakeResponse(201, json_body={"section": {"id": 5}})])
        _adapter_with(session).execute(
            "zendesk.create_section",
            {"category_id": "2", "name": "Billing", "parent_section_id": "4"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/help_center/categories/2/sections.json")
        assert kw["json"] == {"section": {"name": "Billing", "parent_section_id": 4}}

    def test_update_section(self):
        session = fake_session([FakeResponse(200, json_body={"section": {"id": 5}})])
        _adapter_with(session).execute(
            "zendesk.update_section",
            {"section_id": "5", "category_id": "3"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/help_center/sections/5.json")
        assert kw["json"] == {"section": {"category_id": 3}}

    def test_delete_section(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_section",
            {"section_id": "5", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/help_center/sections/5.json")

    def test_list_categories(self):
        session = fake_session(
            [FakeResponse(200, json_body={"categories": [{"id": 2, "name": "FAQ"}]})]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_categories", {"locale": "en-us"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/help_center/en-us/categories.json")
        assert result["categories"][0]["name"] == "FAQ"

    def test_get_category(self):
        session = fake_session([FakeResponse(200, json_body={"category": {"id": 2}})])
        _adapter_with(session).execute(
            "zendesk.get_category", {"category_id": "2"}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/help_center/categories/2.json")

    def test_create_category(self):
        session = fake_session([FakeResponse(201, json_body={"category": {"id": 3}})])
        _adapter_with(session).execute(
            "zendesk.create_category",
            {"name": "Guides", "locale": "en-us"},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/api/v2/help_center/en-us/categories.json")
        assert kw["json"] == {"category": {"name": "Guides", "locale": "en-us"}}

    def test_update_category(self):
        session = fake_session([FakeResponse(200, json_body={"category": {"id": 3}})])
        _adapter_with(session).execute(
            "zendesk.update_category",
            {"category_id": "3", "position": 1},
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/api/v2/help_center/categories/3.json")
        assert kw["json"] == {"category": {"position": 1}}

    def test_delete_category(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "zendesk.delete_category",
            {"category_id": "3", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/api/v2/help_center/categories/3.json")

    def test_list_permission_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"permission_groups": [{"id": 12, "name": "Managers"}]},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_permission_groups", {}, _credentials()
        )
        assert _call(session)[1].endswith("/api/v2/guide/permission_groups.json")
        assert result["permission_groups"][0]["id"] == "12"

    def test_list_user_segments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user_segments": [
                            {"id": 1, "name": "Signed in", "group_ids": [9]}
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_user_segments", {"built_in": True}, _credentials()
        )
        _, url, kw = _call(session)
        assert url.endswith("/api/v2/help_center/user_segments.json")
        assert kw["params"] == [("built_in", "true")]
        assert result["user_segments"][0]["group_ids"] == ["9"]


# ---- pass 2: route table ---------------------------------------------------

_ANY = object()

_JOB_P2 = {"job_status": {"id": "abc", "status": "queued"}}


def _job_p2(r):
    return r["job_status"]["id"] == "abc"


# (capability, params, response json, method, path, json body, query, check)
_ROUTES = [
    # tickets: bulk and housekeeping
    (
        "create_many_tickets",
        {
            "tickets": [
                {"subject": "A", "comment_body": "hi", "requester_id": "5"},
                {"subject": "B", "comment_body": "yo", "public": False},
            ]
        },
        _JOB_P2,
        "POST",
        "/api/v2/tickets/create_many.json",
        {
            "tickets": [
                {
                    "subject": "A",
                    "comment": {"body": "hi", "public": True},
                    "requester_id": 5,
                },
                {"subject": "B", "comment": {"body": "yo", "public": False}},
            ]
        },
        None,
        _job_p2,
    ),
    (
        "mark_many_tickets_spam",
        {"ticket_ids": ["1", "2"]},
        _JOB_P2,
        "PUT",
        "/api/v2/tickets/mark_many_as_spam.json",
        None,
        [("ids", "1,2")],
        _job_p2,
    ),
    (
        "autocomplete_problems",
        {"text": "login"},
        {"tickets": [{"id": 4, "subject": "Login down"}]},
        "POST",
        "/api/v2/problems/autocomplete.json",
        None,
        [("text", "login")],
        lambda r: r["tickets"][0]["id"] == "4",
    ),
    (
        "import_ticket",
        {
            "subject": "Old",
            "requester_id": "7",
            "created_at": "2020-01-01T00:00:00Z",
            "comments": [{"body": "first", "author_id": "7"}],
            "archive_immediately": True,
        },
        {"ticket": {"id": 9}},
        "POST",
        "/api/v2/imports/tickets.json",
        {
            "ticket": {
                "subject": "Old",
                "requester_id": 7,
                "created_at": "2020-01-01T00:00:00Z",
                "comments": [{"body": "first", "author_id": 7}],
            }
        },
        [("archive_immediately", "true")],
        lambda r: r["ticket"]["id"] == "9",
    ),
    (
        "import_many_tickets",
        {"tickets": [{"subject": "Old", "requester_id": "7"}]},
        _JOB_P2,
        "POST",
        "/api/v2/imports/tickets/create_many.json",
        {"tickets": [{"subject": "Old", "requester_id": 7}]},
        None,
        _job_p2,
    ),
    (
        "restore_many_deleted_tickets",
        {"ticket_ids": ["3", "4"]},
        None,
        "PUT",
        "/api/v2/deleted_tickets/restore_many.json",
        None,
        [("ids", "3,4")],
        lambda r: r == {"restored": True, "ticket_ids": ["3", "4"]},
    ),
    (
        "permanently_delete_many_tickets",
        {"ticket_ids": ["3"], "confirm": True},
        _JOB_P2,
        "DELETE",
        "/api/v2/deleted_tickets/destroy_many.json",
        None,
        [("ids", "3")],
        _job_p2,
    ),
    (
        "count_ticket_comments",
        {"ticket_id": "8"},
        {"count": {"value": 3, "refreshed_at": "t"}},
        "GET",
        "/api/v2/tickets/8/comments/count.json",
        None,
        _ANY,
        lambda r: r["count"]["value"] == 3,
    ),
    (
        "redact_comment_content",
        {
            "comment_id": "11",
            "ticket_id": "8",
            "html_body": "<p><redact>4111</redact></p>",
            "confirm": True,
        },
        {"comment": {"id": 11, "body": "x"}},
        "PUT",
        "/api/v2/comment_redactions/11.json",
        {"ticket_id": 8, "html_body": "<p><redact>4111</redact></p>"},
        None,
        lambda r: r["comment"]["id"] == "11",
    ),
    (
        "list_all_ticket_audits",
        {"page[size]": 500, "page[after]": "c1"},
        {
            "audits": [{"id": 1, "ticket_id": 2}],
            "meta": {"has_more": True, "after_cursor": "c2"},
        },
        "GET",
        "/api/v2/ticket_audits.json",
        None,
        [("page[size]", "100"), ("page[after]", "c1")],
        lambda r: (
            r["meta"] == {"has_more": True, "after_cursor": "c2"}
            and r["audits"][0]["id"] == "1"
        ),
    ),
    (
        "make_ticket_audit_private",
        {"ticket_id": "8", "audit_id": "12"},
        None,
        "PUT",
        "/api/v2/tickets/8/audits/12/make_private.json",
        None,
        None,
        lambda r: r == {"made_private": True, "audit_id": "12"},
    ),
    (
        "list_ticket_activities",
        {"since": "2024-01-01T00:00:00Z"},
        {"activities": [{"id": 1, "verb": "tickets.assignment", "actor_id": 3}]},
        "GET",
        "/api/v2/activities.json",
        None,
        [("page[size]", "100"), ("since", "2024-01-01T00:00:00Z")],
        lambda r: r["activities"][0]["actor_id"] == "3",
    ),
    (
        "get_ticket_activity",
        {"activity_id": "1"},
        {"activity": {"id": 1, "title": "Assigned"}},
        "GET",
        "/api/v2/activities/1.json",
        None,
        _ANY,
        lambda r: r["activity"]["title"] == "Assigned",
    ),
    (
        "list_ticket_skips",
        {"ticket_id": "8"},
        {"skips": [{"id": 1, "ticket_id": 8, "reason": "busy"}]},
        "GET",
        "/api/v2/tickets/8/skips.json",
        None,
        _ANY,
        lambda r: r["skips"][0]["ticket_id"] == "8",
    ),
    (
        "create_ticket_skip",
        {"ticket_id": "8", "reason": "busy"},
        {"skip": {"id": 1, "ticket_id": 8}},
        "POST",
        "/api/v2/skips.json",
        {"skip": {"ticket_id": 8, "reason": "busy"}},
        None,
        lambda r: r["skip"]["id"] == "1",
    ),
    (
        "recover_many_suspended_tickets",
        {"suspended_ticket_ids": ["5", "6"]},
        {"tickets": [{"id": 20}]},
        "PUT",
        "/api/v2/suspended_tickets/recover_many.json",
        None,
        [("ids", "5,6")],
        lambda r: r["tickets"][0]["id"] == "20",
    ),
    (
        "delete_many_suspended_tickets",
        {"suspended_ticket_ids": ["5"], "confirm": True},
        None,
        "DELETE",
        "/api/v2/suspended_tickets/destroy_many.json",
        None,
        [("ids", "5")],
        lambda r: r["deleted"] is True,
    ),
    (
        "export_suspended_tickets",
        {},
        {"export": {"status": "enqueued", "view_id": "suspended"}},
        "POST",
        "/api/v2/suspended_tickets/export.json",
        None,
        None,
        lambda r: r["export"]["status"] == "enqueued",
    ),
    (
        "get_attachment",
        {"attachment_id": "33"},
        {"attachment": {"id": 33, "file_name": "a.png", "malware_scan_result": "x"}},
        "GET",
        "/api/v2/attachments/33.json",
        None,
        _ANY,
        lambda r: r["attachment"]["file_name"] == "a.png",
    ),
    (
        "update_attachment_malware_override",
        {"attachment_id": "33", "malware_access_override": True},
        {"attachment": {"id": 33, "malware_access_override": True}},
        "PUT",
        "/api/v2/attachments/33.json",
        {"attachment": {"malware_access_override": True}},
        None,
        lambda r: r["attachment"]["malware_access_override"] is True,
    ),
    (
        "redact_attachment",
        {"ticket_id": "8", "comment_id": "11", "attachment_id": "33", "confirm": True},
        {"attachment": {"id": 33, "file_name": "redacted.txt"}},
        "PUT",
        "/api/v2/tickets/8/comments/11/attachments/33/redact.json",
        None,
        None,
        lambda r: r["attachment"]["file_name"] == "redacted.txt",
    ),
    (
        "list_email_notifications",
        {"ticket_id": "8"},
        {"email_notifications": [{"notification_id": 40, "ticket_id": 8}]},
        "GET",
        "/api/v2/email_notifications.json",
        None,
        [("page[size]", "100"), ("filter[ticket_id]", "8")],
        lambda r: r["email_notifications"][0]["notification_id"] == "40",
    ),
    (
        "get_email_notification",
        {"notification_id": "40"},
        {"email_notification": {"notification_id": 40, "recipients": []}},
        "GET",
        "/api/v2/email_notifications/40.json",
        None,
        _ANY,
        lambda r: r["email_notification"]["recipients"] == [],
    ),
    (
        "get_ticket_conversation_log",
        {"ticket_id": "8"},
        {"events": [{"id": "e1", "type": "Message"}], "meta": {"has_more": False}},
        "GET",
        "/api/v2/tickets/8/conversation_log.json",
        None,
        _ANY,
        lambda r: r["events"][0]["id"] == "e1",
    ),
    (
        "list_ticket_field_options",
        {"ticket_field_id": "2"},
        {"custom_field_options": [{"id": 9, "name": "Red", "value": "red"}]},
        "GET",
        "/api/v2/ticket_fields/2/options.json",
        None,
        _ANY,
        lambda r: r["custom_field_options"][0]["id"] == "9",
    ),
    (
        "get_ticket_field_option",
        {"ticket_field_id": "2", "option_id": "9"},
        {"custom_field_option": {"id": 9, "name": "Red"}},
        "GET",
        "/api/v2/ticket_fields/2/options/9.json",
        None,
        _ANY,
        lambda r: r["custom_field_option"]["name"] == "Red",
    ),
    (
        "upsert_ticket_field_option",
        {"ticket_field_id": "2", "name": "Blue", "value": "blue", "option_id": "9"},
        {"custom_field_option": {"id": 9, "name": "Blue"}},
        "POST",
        "/api/v2/ticket_fields/2/options.json",
        {"custom_field_option": {"name": "Blue", "value": "blue", "id": 9}},
        None,
        lambda r: r["custom_field_option"]["name"] == "Blue",
    ),
    (
        "delete_ticket_field_option",
        {"ticket_field_id": "2", "option_id": "9", "confirm": True},
        None,
        "DELETE",
        "/api/v2/ticket_fields/2/options/9.json",
        None,
        None,
        lambda r: r == {"deleted": True, "option_id": "9"},
    ),
    (
        "list_user_field_options",
        {"user_field_id": "3"},
        {"custom_field_options": []},
        "GET",
        "/api/v2/user_fields/3/options.json",
        None,
        _ANY,
        lambda r: r["custom_field_options"] == [],
    ),
    (
        "get_user_field_option",
        {"user_field_id": "3", "option_id": "4"},
        {"custom_field_option": {"id": 4}},
        "GET",
        "/api/v2/user_fields/3/options/4.json",
        None,
        _ANY,
        lambda r: r["custom_field_option"]["id"] == "4",
    ),
    (
        "upsert_user_field_option",
        {"user_field_id": "3", "name": "Gold", "value": "gold"},
        {"custom_field_option": {"id": 5}},
        "POST",
        "/api/v2/user_fields/3/options.json",
        {"custom_field_option": {"name": "Gold", "value": "gold"}},
        None,
        lambda r: r["custom_field_option"]["id"] == "5",
    ),
    (
        "delete_user_field_option",
        {"user_field_id": "3", "option_id": "4", "confirm": True},
        None,
        "DELETE",
        "/api/v2/user_fields/3/options/4.json",
        None,
        None,
        lambda r: r["deleted"] is True,
    ),
    (
        "clone_ticket_form",
        {"ticket_form_id": "4", "prepend_clone_title": True},
        {"ticket_form": {"id": 5, "name": "Clone of Default"}},
        "POST",
        "/api/v2/ticket_forms/4/clone.json",
        {"prepend_clone_title": True},
        None,
        lambda r: r["ticket_form"]["id"] == "5",
    ),
    (
        "reorder_ticket_forms",
        {"ticket_form_ids": ["5", "4"]},
        {"ticket_forms": [{"id": 5}, {"id": 4}]},
        "PUT",
        "/api/v2/ticket_forms/reorder.json",
        {"ticket_form_ids": [5, 4]},
        None,
        lambda r: [f["id"] for f in r["ticket_forms"]] == ["5", "4"],
    ),
    (
        "show_many_ticket_forms",
        {"ticket_form_ids": ["4", "5"]},
        {"ticket_forms": [{"id": 4}]},
        "GET",
        "/api/v2/ticket_forms/show_many.json",
        None,
        [("ids", "4,5")],
        lambda r: r["ticket_forms"][0]["id"] == "4",
    ),
    (
        "list_sharing_agreements",
        {},
        {"sharing_agreements": [{"id": 1, "remote_subdomain": "partner"}]},
        "GET",
        "/api/v2/sharing_agreements.json",
        None,
        _ANY,
        lambda r: r["sharing_agreements"][0]["remote_subdomain"] == "partner",
    ),
    (
        "get_sharing_agreement",
        {"sharing_agreement_id": "1"},
        {"sharing_agreement": {"id": 1}},
        "GET",
        "/api/v2/sharing_agreements/1.json",
        None,
        _ANY,
        lambda r: r["sharing_agreement"]["id"] == "1",
    ),
    (
        "create_sharing_agreement",
        {"remote_subdomain": "partner"},
        {"sharing_agreement": {"id": 2}},
        "POST",
        "/api/v2/sharing_agreements.json",
        {"sharing_agreement": {"remote_subdomain": "partner"}},
        None,
        lambda r: r["sharing_agreement"]["id"] == "2",
    ),
    (
        "update_sharing_agreement",
        {"sharing_agreement_id": "2", "status": "accepted", "remote_subdomain": "x"},
        {"sharing_agreement": {"id": 2, "status": "accepted"}},
        "PUT",
        "/api/v2/sharing_agreements/2.json",
        {"sharing_agreement": {"status": "accepted"}},
        None,
        lambda r: r["sharing_agreement"]["status"] == "accepted",
    ),
    (
        "delete_sharing_agreement",
        {"sharing_agreement_id": "2", "confirm": True},
        None,
        "DELETE",
        "/api/v2/sharing_agreements/2.json",
        None,
        None,
        lambda r: r == {"deleted": True, "sharing_agreement_id": "2"},
    ),
]
_ROUTES += [
    # account configuration
    (
        "list_brands",
        {},
        {"brands": [{"id": 1, "name": "Acme"}], "meta": {"has_more": False}},
        "GET",
        "/api/v2/brands.json",
        None,
        [("page[size]", "100")],
        lambda r: r["brands"][0]["id"] == "1" and r["meta"]["has_more"] is False,
    ),
    (
        "get_brand",
        {"brand_id": "1"},
        {"brand": {"id": 1, "subdomain": "acme"}},
        "GET",
        "/api/v2/brands/1.json",
        None,
        _ANY,
        lambda r: r["brand"]["subdomain"] == "acme",
    ),
    (
        "create_brand",
        {"name": "Beta", "subdomain": "beta", "host_mapping": "help.beta.com"},
        {"brand": {"id": 2}},
        "POST",
        "/api/v2/brands.json",
        {
            "brand": {
                "name": "Beta",
                "subdomain": "beta",
                "host_mapping": "help.beta.com",
            }
        },
        None,
        lambda r: r["brand"]["id"] == "2",
    ),
    (
        "update_brand",
        {"brand_id": "2", "active": False},
        {"brand": {"id": 2, "active": False}},
        "PUT",
        "/api/v2/brands/2.json",
        {"brand": {"active": False}},
        None,
        lambda r: r["brand"]["active"] is False,
    ),
    (
        "delete_brand",
        {"brand_id": "2", "confirm": True},
        None,
        "DELETE",
        "/api/v2/brands/2.json",
        None,
        None,
        lambda r: r == {"deleted": True, "brand_id": "2"},
    ),
    (
        "check_brand_host_mapping",
        {"host_mapping": "help.beta.com", "subdomain": "beta"},
        {"is_valid": True, "cname": "beta.zendesk.com"},
        "GET",
        "/api/v2/brands/check_host_mapping.json",
        None,
        [("host_mapping", "help.beta.com"), ("subdomain", "beta")],
        lambda r: r["is_valid"] is True,
    ),
    (
        "list_brand_agents",
        {"brand_id": "1"},
        {"brand_agents": [{"id": "ba1", "brand_id": 1, "user_id": 9}]},
        "GET",
        "/api/v2/brands/1/agents.json",
        None,
        _ANY,
        lambda r: r["brand_agents"][0]["user_id"] == "9",
    ),
    (
        "get_brand_agent",
        {"brand_agent_id": "01HABC"},
        {"brand_agent": {"id": "01HABC"}},
        "GET",
        "/api/v2/brand_agents/01HABC.json",
        None,
        _ANY,
        lambda r: r["brand_agent"]["id"] == "01HABC",
    ),
    (
        "create_brand_agent",
        {"user_id": "9", "brand_id": "1"},
        {"brand_agent": {"id": "01HABC"}},
        "POST",
        "/api/v2/brand_agents.json",
        {"brand_agent": {"user_id": 9, "brand_id": 1}},
        None,
        lambda r: r["brand_agent"]["id"] == "01HABC",
    ),
    (
        "delete_brand_agent",
        {"brand_agent_id": "01HABC", "confirm": True},
        None,
        "DELETE",
        "/api/v2/brand_agents/01HABC.json",
        None,
        None,
        lambda r: r["deleted"] is True,
    ),
    (
        "list_locales",
        {"kind": "agent"},
        {"locales": [{"id": 1, "locale": "en-US", "name": "English"}]},
        "GET",
        "/api/v2/locales/agent.json",
        None,
        None,
        lambda r: r["locales"][0]["locale"] == "en-US",
    ),
    (
        "get_locale",
        {"locale": "de"},
        {"locale": {"id": 8, "locale": "de"}},
        "GET",
        "/api/v2/locales/de.json",
        None,
        _ANY,
        lambda r: r["locale"]["id"] == "8",
    ),
    (
        "get_current_locale",
        {},
        {"locale": {"id": 1, "locale": "en-US"}},
        "GET",
        "/api/v2/locales/current.json",
        None,
        _ANY,
        lambda r: r["locale"]["locale"] == "en-US",
    ),
    (
        "get_account_settings",
        {},
        {"settings": {"tickets": {"comments_public_by_default": True}}},
        "GET",
        "/api/v2/account/settings.json",
        None,
        _ANY,
        lambda r: r["settings"]["tickets"]["comments_public_by_default"] is True,
    ),
    (
        "update_account_settings",
        {"settings": {"tickets": {"comments_public_by_default": False}}},
        {"settings": {"tickets": {"comments_public_by_default": False}}},
        "PUT",
        "/api/v2/account/settings.json",
        {"settings": {"tickets": {"comments_public_by_default": False}}},
        None,
        lambda r: r["settings"]["tickets"]["comments_public_by_default"] is False,
    ),
    (
        "list_support_addresses",
        {},
        {"recipient_addresses": [{"id": 3, "email": "help@acme.com", "brand_id": 1}]},
        "GET",
        "/api/v2/recipient_addresses.json",
        None,
        [("page[size]", "100")],
        lambda r: r["recipient_addresses"][0]["brand_id"] == "1",
    ),
    (
        "get_support_address",
        {"support_address_id": "3"},
        {"recipient_address": {"id": 3, "email": "help@acme.com"}},
        "GET",
        "/api/v2/recipient_addresses/3.json",
        None,
        _ANY,
        lambda r: r["recipient_address"]["email"] == "help@acme.com",
    ),
    (
        "create_support_address",
        {"email": "billing@acme.com", "name": "Billing", "brand_id": "1"},
        {"recipient_address": {"id": 4}},
        "POST",
        "/api/v2/recipient_addresses.json",
        {
            "recipient_address": {
                "email": "billing@acme.com",
                "name": "Billing",
                "brand_id": 1,
            }
        },
        None,
        lambda r: r["recipient_address"]["id"] == "4",
    ),
    (
        "update_support_address",
        {"support_address_id": "4", "default": True},
        {"recipient_address": {"id": 4, "default": True}},
        "PUT",
        "/api/v2/recipient_addresses/4.json",
        {"recipient_address": {"default": True}},
        None,
        lambda r: r["recipient_address"]["default"] is True,
    ),
    (
        "delete_support_address",
        {"support_address_id": "4", "confirm": True},
        None,
        "DELETE",
        "/api/v2/recipient_addresses/4.json",
        None,
        None,
        lambda r: r["support_address_id"] == "4",
    ),
    (
        "verify_support_address_forwarding",
        {"support_address_id": "4"},
        None,
        "PUT",
        "/api/v2/recipient_addresses/4/verify.json",
        {"type": "forwarding"},
        None,
        lambda r: r["verification_requested"] is True,
    ),
    (
        "list_custom_roles",
        {},
        {"custom_roles": [{"id": 10, "name": "Lead"}]},
        "GET",
        "/api/v2/custom_roles.json",
        None,
        None,
        lambda r: r["custom_roles"][0]["name"] == "Lead",
    ),
    (
        "get_custom_role",
        {"custom_role_id": "10"},
        {"custom_role": {"id": 10}},
        "GET",
        "/api/v2/custom_roles/10.json",
        None,
        _ANY,
        lambda r: r["custom_role"]["id"] == "10",
    ),
    (
        "create_custom_role",
        {"name": "Lead", "configuration": {"ticket_editing": True}},
        {"custom_role": {"id": 11}},
        "POST",
        "/api/v2/custom_roles.json",
        {"custom_role": {"name": "Lead", "configuration": {"ticket_editing": True}}},
        None,
        lambda r: r["custom_role"]["id"] == "11",
    ),
    (
        "update_custom_role",
        {"custom_role_id": "11", "description": "Team leads"},
        {"custom_role": {"id": 11}},
        "PUT",
        "/api/v2/custom_roles/11.json",
        {"custom_role": {"description": "Team leads"}},
        None,
        lambda r: r["custom_role"]["id"] == "11",
    ),
    (
        "delete_custom_role",
        {"custom_role_id": "11", "confirm": True},
        None,
        "DELETE",
        "/api/v2/custom_roles/11.json",
        None,
        None,
        lambda r: r["custom_role_id"] == "11",
    ),
    (
        "list_schedules",
        {},
        {"schedules": [{"id": 20, "name": "EMEA", "time_zone": "London"}]},
        "GET",
        "/api/v2/business_hours/schedules.json",
        None,
        None,
        lambda r: r["schedules"][0]["time_zone"] == "London",
    ),
    (
        "get_schedule",
        {"schedule_id": "20"},
        {"schedule": {"id": 20, "intervals": [{"start_time": 1980}]}},
        "GET",
        "/api/v2/business_hours/schedules/20.json",
        None,
        _ANY,
        lambda r: r["schedule"]["intervals"][0]["start_time"] == 1980,
    ),
    (
        "create_schedule",
        {"name": "US", "time_zone": "Eastern Time (US & Canada)"},
        {"schedule": {"id": 21}},
        "POST",
        "/api/v2/business_hours/schedules.json",
        {"schedule": {"name": "US", "time_zone": "Eastern Time (US & Canada)"}},
        None,
        lambda r: r["schedule"]["id"] == "21",
    ),
    (
        "update_schedule",
        {"schedule_id": "21", "name": "US East"},
        {"schedule": {"id": 21}},
        "PUT",
        "/api/v2/business_hours/schedules/21.json",
        {"schedule": {"name": "US East"}},
        None,
        lambda r: r["schedule"]["id"] == "21",
    ),
    (
        "delete_schedule",
        {"schedule_id": "21", "confirm": True},
        None,
        "DELETE",
        "/api/v2/business_hours/schedules/21.json",
        None,
        None,
        lambda r: r["schedule_id"] == "21",
    ),
    (
        "update_schedule_intervals",
        {"schedule_id": "21", "intervals": [{"start_time": 1980, "end_time": 2460}]},
        {"workweek": {"intervals": [{"start_time": 1980, "end_time": 2460}]}},
        "PUT",
        "/api/v2/business_hours/schedules/21/workweek.json",
        {"workweek": {"intervals": [{"start_time": 1980, "end_time": 2460}]}},
        None,
        lambda r: r["workweek"]["intervals"][0]["end_time"] == 2460,
    ),
    (
        "list_schedule_holidays",
        {"schedule_id": "21"},
        {"holidays": [{"id": 30, "name": "New Year"}]},
        "GET",
        "/api/v2/business_hours/schedules/21/holidays.json",
        None,
        _ANY,
        lambda r: r["holidays"][0]["id"] == "30",
    ),
    (
        "get_schedule_holiday",
        {"schedule_id": "21", "holiday_id": "30"},
        {"holiday": {"id": 30}},
        "GET",
        "/api/v2/business_hours/schedules/21/holidays/30.json",
        None,
        _ANY,
        lambda r: r["holiday"]["id"] == "30",
    ),
    (
        "create_schedule_holiday",
        {
            "schedule_id": "21",
            "name": "New Year",
            "start_date": "2027-01-01",
            "end_date": "2027-01-01",
        },
        {"holiday": {"id": 31}},
        "POST",
        "/api/v2/business_hours/schedules/21/holidays.json",
        {
            "holiday": {
                "name": "New Year",
                "start_date": "2027-01-01",
                "end_date": "2027-01-01",
            }
        },
        None,
        lambda r: r["holiday"]["id"] == "31",
    ),
    (
        "update_schedule_holiday",
        {"schedule_id": "21", "holiday_id": "31", "end_date": "2027-01-02"},
        {"holiday": {"id": 31}},
        "PUT",
        "/api/v2/business_hours/schedules/21/holidays/31.json",
        {"holiday": {"end_date": "2027-01-02"}},
        None,
        lambda r: r["holiday"]["id"] == "31",
    ),
    (
        "delete_schedule_holiday",
        {"schedule_id": "21", "holiday_id": "31", "confirm": True},
        None,
        "DELETE",
        "/api/v2/business_hours/schedules/21/holidays/31.json",
        None,
        None,
        lambda r: r["holiday_id"] == "31",
    ),
    (
        "list_audit_logs",
        {
            "source_type": "rule",
            "actor_id": "9",
            "created_after": "2026-01-01T00:00:00Z",
            "created_before": "2026-02-01T00:00:00Z",
            "sort": "-created_at",
        },
        {"audit_logs": [{"id": 50, "action": "update", "actor_id": 9}]},
        "GET",
        "/api/v2/audit_logs.json",
        None,
        [
            ("filter[source_type]", "rule"),
            ("filter[actor_id]", "9"),
            ("filter[created_at][]", "2026-01-01T00:00:00Z"),
            ("filter[created_at][]", "2026-02-01T00:00:00Z"),
            ("sort", "-created_at"),
            ("page[size]", "100"),
        ],
        lambda r: r["audit_logs"][0]["actor_id"] == "9",
    ),
    (
        "get_audit_log",
        {"audit_log_id": "50"},
        {"audit_log": {"id": 50, "action_label": "Updated"}},
        "GET",
        "/api/v2/audit_logs/50.json",
        None,
        _ANY,
        lambda r: r["audit_log"]["action_label"] == "Updated",
    ),
    (
        "export_audit_logs",
        {"action": "login"},
        None,
        "POST",
        "/api/v2/audit_logs/export.json",
        None,
        [("filter[action]", "login")],
        lambda r: r == {"export_requested": True},
    ),
    (
        "list_access_logs",
        {"user_id": "9", "start": "2026-01-01T00:00:00Z", "page[size]": 5000},
        {"access_logs": [{"id": "01H", "user_id": 9, "method": "GET"}]},
        "GET",
        "/api/v2/access_logs.json",
        None,
        [
            ("filter[start]", "2026-01-01T00:00:00Z"),
            ("filter[user_id]", "9"),
            ("page[size]", "2500"),
        ],
        lambda r: r["access_logs"][0]["user_id"] == "9",
    ),
]
_SC = "/api/v2/tickets/8/side_conversations"
_DC = "/api/v2/dynamic_content/items"

_ROUTES += [
    # webhooks
    (
        "list_webhooks",
        {"status": "active", "name_contains": "slack"},
        {"webhooks": [{"id": "01W", "name": "Slack"}], "meta": {"has_more": True}},
        "GET",
        "/api/v2/webhooks",
        None,
        [
            ("page[size]", "100"),
            ("filter[name_contains]", "slack"),
            ("filter[status]", "active"),
        ],
        lambda r: r["webhooks"][0]["name"] == "Slack" and r["meta"]["has_more"],
    ),
    (
        "get_webhook",
        {"webhook_id": "01W"},
        {"webhook": {"id": "01W", "status": "active"}},
        "GET",
        "/api/v2/webhooks/01W",
        None,
        _ANY,
        lambda r: r["webhook"]["status"] == "active",
    ),
    (
        "update_webhook",
        {"webhook_id": "01W", "status": "inactive"},
        None,
        "PATCH",
        "/api/v2/webhooks/01W",
        {"webhook": {"status": "inactive"}},
        None,
        lambda r: r == {"updated": True, "webhook_id": "01W"},
    ),
    (
        "delete_webhook",
        {"webhook_id": "01W", "confirm": True},
        None,
        "DELETE",
        "/api/v2/webhooks/01W",
        None,
        None,
        lambda r: r["webhook_id"] == "01W",
    ),
    (
        "test_webhook",
        {"webhook_id": "01W", "payload": "{}"},
        {"response": {"status": 200, "body": "ok"}},
        "POST",
        "/api/v2/webhooks/test",
        {"request": {"payload": "{}"}},
        [("webhook_id", "01W")],
        lambda r: r["response"]["status"] == 200,
    ),
    (
        "list_webhook_invocations",
        {"webhook_id": "01W", "status": "failed"},
        {"invocations": [{"id": "01I", "status": "failed", "status_code": 500}]},
        "GET",
        "/api/v2/webhooks/01W/invocations",
        None,
        [("page[size]", "100"), ("filter[status]", "failed")],
        lambda r: r["invocations"][0]["status_code"] == 500,
    ),
    (
        "list_webhook_invocation_attempts",
        {"webhook_id": "01W", "invocation_id": "01I"},
        {"attempts": [{"id": "01A", "status": "failed"}]},
        "GET",
        "/api/v2/webhooks/01W/invocations/01I/attempts",
        None,
        _ANY,
        lambda r: r["attempts"][0]["id"] == "01A",
    ),
    # side conversations
    (
        "list_side_conversations",
        {"ticket_id": "8"},
        {"side_conversations": [{"id": "sc-1", "ticket_id": 8, "state": "open"}]},
        "GET",
        _SC,
        None,
        _ANY,
        lambda r: r["side_conversations"][0]["ticket_id"] == "8",
    ),
    (
        "get_side_conversation",
        {"ticket_id": "8", "side_conversation_id": "sc-1"},
        {"side_conversation": {"id": "sc-1", "subject": "Vendor"}},
        "GET",
        f"{_SC}/sc-1",
        None,
        _ANY,
        lambda r: r["side_conversation"]["subject"] == "Vendor",
    ),
    (
        "create_side_conversation",
        {
            "ticket_id": "8",
            "subject": "Vendor",
            "body": "Can you check?",
            "to": [{"email": "v@vendor.com", "name": "V", "bogus": 1}],
        },
        {"side_conversation": {"id": "sc-2"}, "event": {"id": "ev-1"}},
        "POST",
        _SC,
        {
            "message": {
                "subject": "Vendor",
                "body": "Can you check?",
                "to": [{"email": "v@vendor.com", "name": "V"}],
            }
        },
        None,
        lambda r: r["side_conversation"]["id"] == "sc-2" and r["event"]["id"] == "ev-1",
    ),
    (
        "update_side_conversation",
        {"ticket_id": "8", "side_conversation_id": "sc-2", "state": "closed"},
        {"side_conversation": {"id": "sc-2", "state": "closed"}},
        "PUT",
        f"{_SC}/sc-2",
        {"side_conversation": {"state": "closed"}},
        None,
        lambda r: r["side_conversation"]["state"] == "closed",
    ),
    (
        "reply_side_conversation",
        {"ticket_id": "8", "side_conversation_id": "sc-2", "body": "Thanks"},
        {"side_conversation": {"id": "sc-2"}, "event": {"id": "ev-2"}},
        "POST",
        f"{_SC}/sc-2/reply",
        {"message": {"body": "Thanks"}},
        None,
        lambda r: r["event"]["id"] == "ev-2",
    ),
    (
        "list_side_conversation_events",
        {"ticket_id": "8", "side_conversation_id": "sc-2"},
        {"events": [{"id": "ev-1", "type": "create"}]},
        "GET",
        f"{_SC}/sc-2/events",
        None,
        _ANY,
        lambda r: r["events"][0]["type"] == "create",
    ),
    # dynamic content
    (
        "list_dynamic_content_items",
        {},
        {"items": [{"id": 60, "name": "Greeting", "placeholder": "{{dc.greeting}}"}]},
        "GET",
        f"{_DC}.json",
        None,
        [("page[size]", "100")],
        lambda r: r["items"][0]["placeholder"] == "{{dc.greeting}}",
    ),
    (
        "get_dynamic_content_item",
        {"item_id": "60"},
        {"item": {"id": 60}},
        "GET",
        f"{_DC}/60.json",
        None,
        _ANY,
        lambda r: r["item"]["id"] == "60",
    ),
    (
        "create_dynamic_content_item",
        {
            "name": "Greeting",
            "default_locale_id": "1",
            "variants": [{"locale_id": 1, "content": "Hi", "default": True}],
        },
        {"item": {"id": 61}},
        "POST",
        f"{_DC}.json",
        {
            "item": {
                "name": "Greeting",
                "variants": [{"locale_id": 1, "content": "Hi", "default": True}],
                "default_locale_id": 1,
            }
        },
        None,
        lambda r: r["item"]["id"] == "61",
    ),
    (
        "update_dynamic_content_item",
        {"item_id": "61", "name": "Hello"},
        {"item": {"id": 61, "name": "Hello"}},
        "PUT",
        f"{_DC}/61.json",
        {"item": {"name": "Hello"}},
        None,
        lambda r: r["item"]["name"] == "Hello",
    ),
    (
        "delete_dynamic_content_item",
        {"item_id": "61", "confirm": True},
        None,
        "DELETE",
        f"{_DC}/61.json",
        None,
        None,
        lambda r: r["item_id"] == "61",
    ),
    (
        "list_dynamic_content_variants",
        {"item_id": "61"},
        {"variants": [{"id": 70, "locale_id": 8, "content": "Hallo"}]},
        "GET",
        f"{_DC}/61/variants.json",
        None,
        _ANY,
        lambda r: r["variants"][0]["locale_id"] == "8",
    ),
    (
        "get_dynamic_content_variant",
        {"item_id": "61", "variant_id": "70"},
        {"variant": {"id": 70}},
        "GET",
        f"{_DC}/61/variants/70.json",
        None,
        _ANY,
        lambda r: r["variant"]["id"] == "70",
    ),
    (
        "create_dynamic_content_variant",
        {"item_id": "61", "locale_id": "8", "content": "Hallo"},
        {"variant": {"id": 71}},
        "POST",
        f"{_DC}/61/variants.json",
        {"variant": {"content": "Hallo", "locale_id": 8}},
        None,
        lambda r: r["variant"]["id"] == "71",
    ),
    (
        "update_dynamic_content_variant",
        {"item_id": "61", "variant_id": "71", "active": False},
        {"variant": {"id": 71, "active": False}},
        "PUT",
        f"{_DC}/61/variants/71.json",
        {"variant": {"active": False}},
        None,
        lambda r: r["variant"]["active"] is False,
    ),
    (
        "delete_dynamic_content_variant",
        {"item_id": "61", "variant_id": "71", "confirm": True},
        None,
        "DELETE",
        f"{_DC}/61/variants/71.json",
        None,
        None,
        lambda r: r["variant_id"] == "71",
    ),
    # users and organizations: bulk
    (
        "create_many_users",
        {"users": [{"name": "A", "email": "a@x.com", "organization_id": "3"}]},
        _JOB_P2,
        "POST",
        "/api/v2/users/create_many.json",
        {"users": [{"name": "A", "email": "a@x.com", "organization_id": 3}]},
        None,
        _job_p2,
    ),
    (
        "create_or_update_user",
        {"name": "A", "email": "a@x.com", "role": "agent"},
        {"user": {"id": 5, "email": "a@x.com"}},
        "POST",
        "/api/v2/users/create_or_update.json",
        {"user": {"name": "A", "email": "a@x.com", "role": "agent"}},
        None,
        lambda r: r["user"]["id"] == "5",
    ),
    (
        "create_or_update_many_users",
        {"users": [{"name": "A", "external_id": "crm-1"}]},
        _JOB_P2,
        "POST",
        "/api/v2/users/create_or_update_many.json",
        {"users": [{"name": "A", "external_id": "crm-1"}]},
        None,
        _job_p2,
    ),
    (
        "update_many_users",
        {"user_ids": ["5", "6"], "organization_id": "3"},
        _JOB_P2,
        "PUT",
        "/api/v2/users/update_many.json",
        {"user": {"organization_id": 3}},
        [("ids", "5,6")],
        _job_p2,
    ),
    (
        "delete_many_users",
        {"user_ids": ["5"], "confirm": True},
        _JOB_P2,
        "DELETE",
        "/api/v2/users/destroy_many.json",
        None,
        [("ids", "5")],
        _job_p2,
    ),
    (
        "show_many_organizations",
        {"organization_ids": ["3", "4"]},
        {"organizations": [{"id": 3, "name": "Acme"}]},
        "GET",
        "/api/v2/organizations/show_many.json",
        None,
        [("ids", "3,4")],
        lambda r: r["organizations"][0]["id"] == "3",
    ),
    (
        "count_organizations",
        {},
        {"count": {"value": 12, "refreshed_at": "t"}},
        "GET",
        "/api/v2/organizations/count.json",
        None,
        _ANY,
        lambda r: r["count"]["value"] == 12,
    ),
    (
        "create_many_organizations",
        {"organizations": [{"name": "Acme", "domain_names": ["acme.com"]}]},
        _JOB_P2,
        "POST",
        "/api/v2/organizations/create_many.json",
        {"organizations": [{"name": "Acme", "domain_names": ["acme.com"]}]},
        None,
        _job_p2,
    ),
    (
        "create_or_update_organization",
        {"external_id": "crm-9", "name": "Acme"},
        {"organization": {"id": 3, "name": "Acme"}},
        "POST",
        "/api/v2/organizations/create_or_update.json",
        {"organization": {"external_id": "crm-9", "name": "Acme"}},
        None,
        lambda r: r["organization"]["id"] == "3",
    ),
    (
        "update_many_organizations",
        {"organization_ids": ["3"], "notes": "VIP"},
        _JOB_P2,
        "PUT",
        "/api/v2/organizations/update_many.json",
        {"organization": {"notes": "VIP"}},
        [("ids", "3")],
        _job_p2,
    ),
    (
        "delete_many_organizations",
        {"organization_ids": ["3"], "confirm": True},
        _JOB_P2,
        "DELETE",
        "/api/v2/organizations/destroy_many.json",
        None,
        [("ids", "3")],
        _job_p2,
    ),
    (
        "list_organization_subscriptions",
        {"organization_id": "3"},
        {
            "organization_subscriptions": [
                {"id": 80, "user_id": 5, "organization_id": 3}
            ]
        },
        "GET",
        "/api/v2/organizations/3/subscriptions.json",
        None,
        _ANY,
        lambda r: r["organization_subscriptions"][0]["user_id"] == "5",
    ),
    (
        "get_organization_subscription",
        {"organization_subscription_id": "80"},
        {"organization_subscription": {"id": 80}},
        "GET",
        "/api/v2/organization_subscriptions/80.json",
        None,
        _ANY,
        lambda r: r["organization_subscription"]["id"] == "80",
    ),
    (
        "create_organization_subscription",
        {"user_id": "5", "organization_id": "3"},
        {"organization_subscription": {"id": 81}},
        "POST",
        "/api/v2/organization_subscriptions.json",
        {"organization_subscription": {"user_id": 5, "organization_id": 3}},
        None,
        lambda r: r["organization_subscription"]["id"] == "81",
    ),
    (
        "delete_organization_subscription",
        {"organization_subscription_id": "81", "confirm": True},
        None,
        "DELETE",
        "/api/v2/organization_subscriptions/81.json",
        None,
        None,
        lambda r: r["organization_subscription_id"] == "81",
    ),
    (
        "count_groups",
        {},
        {"count": {"value": 4, "refreshed_at": "t"}},
        "GET",
        "/api/v2/groups/count.json",
        None,
        _ANY,
        lambda r: r["count"]["value"] == 4,
    ),
    (
        "list_assignable_group_memberships",
        {},
        {"group_memberships": [{"id": 90, "user_id": 5, "group_id": 2}]},
        "GET",
        "/api/v2/group_memberships/assignable.json",
        None,
        [("page[size]", "100")],
        lambda r: r["group_memberships"][0]["group_id"] == "2",
    ),
]
_ROUTES += [
    # business rules extras
    (
        "execute_view",
        {"view_id": "7", "sort_by": "created", "sort_order": "desc"},
        {
            "rows": [{"ticket": {"id": 1}, "subject": "Help"}],
            "columns": [{"id": "subject", "title": "Subject"}],
            "count": 1,
        },
        "GET",
        "/api/v2/views/7/execute.json",
        None,
        [("page[size]", "100"), ("sort_by", "created"), ("sort_order", "desc")],
        lambda r: r["rows"][0]["subject"] == "Help" and r["count"] == 1,
    ),
    (
        "preview_view",
        {"all": [{"field": "status", "operator": "is", "value": "open"}]},
        {"rows": [], "columns": [{"id": "subject"}]},
        "POST",
        "/api/v2/views/preview.json",
        {"view": {"all": [{"field": "status", "operator": "is", "value": "open"}]}},
        None,
        lambda r: r["columns"][0]["id"] == "subject",
    ),
    (
        "show_many_views",
        {"view_ids": ["7", "8"]},
        {"views": [{"id": 7, "title": "Open"}]},
        "GET",
        "/api/v2/views/show_many.json",
        None,
        [("ids", "7,8")],
        lambda r: r["views"][0]["id"] == "7",
    ),
    (
        "count_many_views",
        {"view_ids": ["7"]},
        {"view_counts": [{"view_id": 7, "value": 3, "fresh": True}]},
        "GET",
        "/api/v2/views/count_many.json",
        None,
        [("ids", "7")],
        lambda r: (
            r["view_counts"][0]
            == {
                "view_id": "7",
                "value": 3,
                "pretty": None,
                "fresh": True,
            }
        ),
    ),
    (
        "list_macro_categories",
        {},
        {"categories": ["Billing", "Shipping"]},
        "GET",
        "/api/v2/macros/categories.json",
        None,
        _ANY,
        lambda r: r["categories"] == ["Billing", "Shipping"],
    ),
    (
        "list_macro_actions",
        {},
        {"actions": [{"subject": "status", "title": "Status"}]},
        "GET",
        "/api/v2/macros/actions.json",
        None,
        _ANY,
        lambda r: r["actions"][0]["subject"] == "status",
    ),
    (
        "list_macro_definitions",
        {},
        {"definitions": {"actions": [{"subject": "status"}]}},
        "GET",
        "/api/v2/macros/definitions.json",
        None,
        _ANY,
        lambda r: r["definitions"]["actions"][0]["subject"] == "status",
    ),
    (
        "preview_macro",
        {"macro_id": "3"},
        {"result": {"ticket": {"status": "solved"}, "comment": {"body": "Done"}}},
        "GET",
        "/api/v2/macros/3/apply.json",
        None,
        _ANY,
        lambda r: r["result"]["ticket"]["status"] == "solved",
    ),
    (
        "list_trigger_definitions",
        {},
        {"definitions": {"conditions_all": []}},
        "GET",
        "/api/v2/triggers/definitions.json",
        None,
        _ANY,
        lambda r: r["definitions"] == {"conditions_all": []},
    ),
    (
        "reorder_triggers",
        {"trigger_ids": ["4", "2"]},
        {"triggers": [{"id": 4}, {"id": 2}]},
        "PUT",
        "/api/v2/triggers/reorder.json",
        {"trigger_ids": [4, 2]},
        None,
        lambda r: r["triggers"][1]["id"] == "2",
    ),
    (
        "list_group_sla_policies",
        {},
        {"group_sla_policies": [{"id": 100, "title": "Tier 1"}]},
        "GET",
        "/api/v2/group_slas/policies.json",
        None,
        None,
        lambda r: r["group_sla_policies"][0]["title"] == "Tier 1",
    ),
    (
        "get_group_sla_policy",
        {"group_sla_policy_id": "100"},
        {"group_sla_policy": {"id": 100}},
        "GET",
        "/api/v2/group_slas/policies/100.json",
        None,
        _ANY,
        lambda r: r["group_sla_policy"]["id"] == "100",
    ),
    (
        "create_group_sla_policy",
        {"title": "Tier 1", "policy_metrics": [{"metric": "group_ownership_time"}]},
        {"group_sla_policy": {"id": 101}},
        "POST",
        "/api/v2/group_slas/policies.json",
        {
            "group_sla_policy": {
                "title": "Tier 1",
                "policy_metrics": [{"metric": "group_ownership_time"}],
            }
        },
        None,
        lambda r: r["group_sla_policy"]["id"] == "101",
    ),
    (
        "update_group_sla_policy",
        {"group_sla_policy_id": "101", "position": 2},
        {"group_sla_policy": {"id": 101}},
        "PUT",
        "/api/v2/group_slas/policies/101.json",
        {"group_sla_policy": {"position": 2}},
        None,
        lambda r: r["group_sla_policy"]["id"] == "101",
    ),
    (
        "delete_group_sla_policy",
        {"group_sla_policy_id": "101", "confirm": True},
        None,
        "DELETE",
        "/api/v2/group_slas/policies/101.json",
        None,
        None,
        lambda r: r["group_sla_policy_id"] == "101",
    ),
    (
        "list_deletion_schedules",
        {},
        {"deletion_schedules": [{"id": 110, "object": "zen:ticket"}]},
        "GET",
        "/api/v2/deletion_schedules.json",
        None,
        None,
        lambda r: r["deletion_schedules"][0]["object"] == "zen:ticket",
    ),
    (
        "get_deletion_schedule",
        {"deletion_schedule_id": "110"},
        {"deletion_schedule": {"id": 110}},
        "GET",
        "/api/v2/deletion_schedules/110.json",
        None,
        _ANY,
        lambda r: r["deletion_schedule"]["id"] == "110",
    ),
    (
        "create_deletion_schedule",
        {
            "title": "Old tickets",
            "object": "zen:ticket",
            "conditions": {
                "all": [{"field": "status", "operator": "is", "value": "closed"}]
            },
        },
        {"deletion_schedule": {"id": 111}},
        "POST",
        "/api/v2/deletion_schedules.json",
        {
            "deletion_schedule": {
                "title": "Old tickets",
                "object": "zen:ticket",
                "conditions": {
                    "all": [{"field": "status", "operator": "is", "value": "closed"}]
                },
            }
        },
        None,
        lambda r: r["deletion_schedule"]["id"] == "111",
    ),
    (
        "update_deletion_schedule",
        {"deletion_schedule_id": "111", "active": False},
        {"deletion_schedule": {"id": 111, "active": False}},
        "PUT",
        "/api/v2/deletion_schedules/111.json",
        {"deletion_schedule": {"active": False}},
        None,
        lambda r: r["deletion_schedule"]["active"] is False,
    ),
    (
        "delete_deletion_schedule",
        {"deletion_schedule_id": "111", "confirm": True},
        None,
        "DELETE",
        "/api/v2/deletion_schedules/111.json",
        None,
        None,
        lambda r: r["deletion_schedule_id"] == "111",
    ),
    (
        "list_routing_attributes",
        {},
        {"attributes": [{"id": 120, "name": "Language"}]},
        "GET",
        "/api/v2/routing/attributes.json",
        None,
        None,
        lambda r: r["attributes"][0]["name"] == "Language",
    ),
    (
        "get_routing_attribute",
        {"attribute_id": "120"},
        {"attribute": {"id": 120}},
        "GET",
        "/api/v2/routing/attributes/120.json",
        None,
        _ANY,
        lambda r: r["attribute"]["id"] == "120",
    ),
    (
        "create_routing_attribute",
        {"name": "Language"},
        {"attribute": {"id": 121}},
        "POST",
        "/api/v2/routing/attributes.json",
        {"attribute": {"name": "Language"}},
        None,
        lambda r: r["attribute"]["id"] == "121",
    ),
    (
        "update_routing_attribute",
        {"attribute_id": "121", "name": "Languages"},
        {"attribute": {"id": 121, "name": "Languages"}},
        "PUT",
        "/api/v2/routing/attributes/121.json",
        {"attribute": {"name": "Languages"}},
        None,
        lambda r: r["attribute"]["name"] == "Languages",
    ),
    (
        "delete_routing_attribute",
        {"attribute_id": "121", "confirm": True},
        None,
        "DELETE",
        "/api/v2/routing/attributes/121.json",
        None,
        None,
        lambda r: r["attribute_id"] == "121",
    ),
    (
        "list_routing_attribute_definitions",
        {},
        {"definitions": {"conditions_all": [{"subject": "group"}]}},
        "GET",
        "/api/v2/routing/attributes/definitions.json",
        None,
        _ANY,
        lambda r: r["definitions"]["conditions_all"][0]["subject"] == "group",
    ),
    (
        "list_routing_attribute_values",
        {"attribute_id": "120"},
        {"attribute_values": [{"id": 130, "name": "German", "attribute_id": 120}]},
        "GET",
        "/api/v2/routing/attributes/120/values.json",
        None,
        _ANY,
        lambda r: r["attribute_values"][0]["attribute_id"] == "120",
    ),
    (
        "get_routing_attribute_value",
        {"attribute_id": "120", "attribute_value_id": "130"},
        {"attribute_value": {"id": 130}},
        "GET",
        "/api/v2/routing/attributes/120/values/130.json",
        None,
        _ANY,
        lambda r: r["attribute_value"]["id"] == "130",
    ),
    (
        "create_routing_attribute_value",
        {"attribute_id": "120", "name": "French"},
        {"attribute_value": {"id": 131}},
        "POST",
        "/api/v2/routing/attributes/120/values.json",
        {"attribute_value": {"name": "French"}},
        None,
        lambda r: r["attribute_value"]["id"] == "131",
    ),
    (
        "update_routing_attribute_value",
        {"attribute_id": "120", "attribute_value_id": "131", "name": "Français"},
        {"attribute_value": {"id": 131}},
        "PATCH",
        "/api/v2/routing/attributes/120/values/131.json",
        {"attribute_value": {"name": "Français"}},
        None,
        lambda r: r["attribute_value"]["id"] == "131",
    ),
    (
        "delete_routing_attribute_value",
        {"attribute_id": "120", "attribute_value_id": "131", "confirm": True},
        None,
        "DELETE",
        "/api/v2/routing/attributes/120/values/131.json",
        None,
        None,
        lambda r: r["attribute_value_id"] == "131",
    ),
    (
        "list_routing_instance_values",
        {"user_id": "9"},
        {"attribute_values": [{"id": 130}]},
        "GET",
        "/api/v2/routing/agents/9/instance_values.json",
        None,
        _ANY,
        lambda r: r["attribute_values"][0]["id"] == "130",
    ),
    (
        "set_routing_instance_values",
        {"ticket_id": "8", "attribute_value_ids": ["130", "131"]},
        {"attribute_values": [{"id": 130}, {"id": 131}]},
        "POST",
        "/api/v2/routing/tickets/8/instance_values.json",
        {"attribute_value_ids": ["130", "131"]},
        None,
        lambda r: len(r["attribute_values"]) == 2,
    ),
    (
        "list_workspaces",
        {},
        {"workspaces": [{"id": 140, "title": "VIP", "ticket_form_id": 4}]},
        "GET",
        "/api/v2/workspaces.json",
        None,
        None,
        lambda r: r["workspaces"][0]["ticket_form_id"] == "4",
    ),
    (
        "get_workspace",
        {"workspace_id": "140"},
        {"workspace": {"id": 140}},
        "GET",
        "/api/v2/workspaces/140.json",
        None,
        _ANY,
        lambda r: r["workspace"]["id"] == "140",
    ),
    (
        "create_workspace",
        {
            "title": "VIP",
            "conditions": {
                "all": [{"field": "tags", "operator": "includes", "value": "vip"}]
            },
            "ticket_form_id": "4",
            "macros": [3],
        },
        {"workspace": {"id": 141}},
        "POST",
        "/api/v2/workspaces.json",
        {
            "workspace": {
                "title": "VIP",
                "conditions": {
                    "all": [{"field": "tags", "operator": "includes", "value": "vip"}]
                },
                "macros": [3],
                "ticket_form_id": 4,
            }
        },
        None,
        lambda r: r["workspace"]["id"] == "141",
    ),
    (
        "update_workspace",
        {"workspace_id": "141", "activated": False},
        {"workspace": {"id": 141}},
        "PUT",
        "/api/v2/workspaces/141.json",
        {"workspace": {"activated": False}},
        None,
        lambda r: r["workspace"]["id"] == "141",
    ),
    (
        "delete_workspace",
        {"workspace_id": "141", "confirm": True},
        None,
        "DELETE",
        "/api/v2/workspaces/141.json",
        None,
        None,
        lambda r: r["workspace_id"] == "141",
    ),
    (
        "delete_many_workspaces",
        {"workspace_ids": ["140", "141"], "confirm": True},
        None,
        "DELETE",
        "/api/v2/workspaces/destroy_many.json",
        None,
        [("ids", "140,141")],
        lambda r: r["workspace_ids"] == ["140", "141"],
    ),
    (
        "reorder_workspaces",
        {"workspace_ids": ["141", "140"]},
        None,
        "PUT",
        "/api/v2/workspaces/reorder.json",
        {"ids": [141, 140]},
        None,
        lambda r: r["reordered"] is True,
    ),
    (
        "list_bookmarks",
        {},
        {"bookmarks": [{"id": 150, "ticket": {"id": 8, "subject": "Help"}}]},
        "GET",
        "/api/v2/bookmarks.json",
        None,
        [("page[size]", "100")],
        lambda r: r["bookmarks"][0]["ticket"]["id"] == "8",
    ),
    (
        "create_bookmark",
        {"ticket_id": "8"},
        {"bookmark": {"id": 151, "ticket": {"id": 8}}},
        "POST",
        "/api/v2/bookmarks.json",
        {"bookmark": {"ticket_id": 8}},
        None,
        lambda r: r["bookmark"]["id"] == "151",
    ),
    (
        "delete_bookmark",
        {"bookmark_id": "151", "confirm": True},
        None,
        "DELETE",
        "/api/v2/bookmarks/151.json",
        None,
        None,
        lambda r: r["bookmark_id"] == "151",
    ),
]


_ORG_MERGE = {
    "id": "01HPZM6206BF4G63783E5349AD",
    "loser_id": 123,
    "winner_id": 456,
    "status": "new",
    "url": "https://acme.zendesk.com/api/v2/organization_merges/01HPZM6206BF4G63783E5349AD.json",
}

_ROUTES += [
    (
        "merge_organization",
        {"organization_id": "123", "winner_id": "456", "confirm": True},
        {"organization_merge": _ORG_MERGE},
        "POST",
        "/api/v2/organizations/123/merge.json",
        {"organization_merge": {"winner_id": 456}},
        None,
        lambda r: (
            r["organization_merge"]["loser_id"] == "123"
            and r["organization_merge"]["status"] == "new"
        ),
    ),
    (
        "list_organization_merges",
        {"organization_id": "123", "page[after]": "c1"},
        {
            "organization_merges": [_ORG_MERGE],
            "meta": {"has_more": False, "after_cursor": None},
        },
        "GET",
        "/api/v2/organizations/123/merges.json",
        None,
        [("page[size]", "100"), ("page[after]", "c1")],
        lambda r: (
            r["organization_merges"][0]["winner_id"] == "456"
            and r["meta"]["has_more"] is False
        ),
    ),
    (
        "get_organization_merge",
        {"organization_merge_id": "01HPZM6206BF4G63783E5349AD"},
        {"organization_merge": {**_ORG_MERGE, "status": "complete"}},
        "GET",
        "/api/v2/organization_merges/01HPZM6206BF4G63783E5349AD.json",
        None,
        None,
        lambda r: r["organization_merge"]["status"] == "complete",
    ),
    (
        "reorder_ticket_fields",
        {"ticket_field_ids": ["50", "2"]},
        None,
        "PUT",
        "/api/v2/ticket_fields/reorder.json",
        {"ticket_field_ids": [50, 2]},
        None,
        lambda r: r == {"reordered": True, "ticket_field_ids": ["50", "2"]},
    ),
    (
        "reorder_user_fields",
        {"user_field_ids": ["7", "3"]},
        None,
        "PUT",
        "/api/v2/user_fields/reorder.json",
        {"user_field_ids": [7, 3]},
        None,
        lambda r: r["user_field_ids"] == ["7", "3"],
    ),
    (
        "reorder_organization_fields",
        {"organization_field_ids": ["9"]},
        None,
        "PUT",
        "/api/v2/organization_fields/reorder.json",
        {"organization_field_ids": [9]},
        None,
        lambda r: r["organization_field_ids"] == ["9"],
    ),
]


class TestPass2Routes:
    @pytest.mark.parametrize(
        "cap,params,body,method,path,json_body,query,check",
        _ROUTES,
        ids=[r[0] for r in _ROUTES],
    )
    def test_route(self, cap, params, body, method, path, json_body, query, check):
        resp = FakeResponse(204) if body is None else FakeResponse(200, json_body=body)
        session = fake_session([resp])
        result = _adapter_with(session).execute(
            f"zendesk.{cap}", params, _credentials()
        )
        got_method, url, kw = _call(session)
        assert got_method == method
        assert url == f"https://acme.zendesk.com{path}"
        if json_body is not None:
            assert kw["json"] == json_body
        if query is not _ANY:
            assert kw["params"] == query
        assert check(result)

    def test_routes_target_declared_capabilities(self):
        declared = {c["capability_id"].split(".", 1)[1] for c in CAPABILITIES}
        assert {r[0] for r in _ROUTES} <= declared


class TestPass2Behaviour:
    def test_webhook_reads_drop_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "webhook": {
                            "id": "01W",
                            "authentication": {
                                "type": "bearer_token",
                                "add_position": "header",
                                "data": {"token": "s3cret"},
                            },
                            "custom_headers": {"X-Api-Key": "k3y"},
                            "signing_secret": {"secret": "sig"},
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.get_webhook", {"webhook_id": "01W"}, _credentials()
        )
        flat = repr(result)
        assert "s3cret" not in flat and "k3y" not in flat and "sig" not in flat
        assert result["webhook"]["authentication"] == {
            "type": "bearer_token",
            "add_position": "header",
        }
        assert result["webhook"]["custom_header_names"] == ["X-Api-Key"]

    @pytest.mark.parametrize(
        "endpoint,masked",
        [
            (
                "https://hooks.slack.com/services/T0/B0/XyZsecret",
                "https://hooks.slack.com/***",
            ),
            (
                "https://user:pw@example.com:8443/h?api_key=k",
                "https://example.com:8443/***",
            ),
            ("https://example.com", "https://example.com"),
            ("not a url", "***"),
        ],
    )
    def test_webhook_endpoint_masked(self, endpoint, masked):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "webhooks": [{"id": "01W", "endpoint": endpoint}],
                        "meta": {"has_more": False},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.list_webhooks", {}, _credentials()
        )
        assert result["webhooks"][0]["endpoint"] == masked

    def test_create_webhook_sends_auth_and_defaults_active(self):
        session = fake_session(
            [FakeResponse(201, json_body={"webhook": {"id": "01W", "name": "Hook"}})]
        )
        _adapter_with(session).execute(
            "zendesk.create_webhook",
            {
                "name": "Hook",
                "endpoint": "https://example.com/hook",
                "http_method": "POST",
                "request_format": "json",
                "subscriptions": ["conditional_ticket_events"],
                "authentication": {"type": "bearer_token", "data": {"token": "t"}},
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == "https://acme.zendesk.com/api/v2/webhooks"
        assert kw["json"] == {
            "webhook": {
                "name": "Hook",
                "endpoint": "https://example.com/hook",
                "http_method": "POST",
                "request_format": "json",
                "subscriptions": ["conditional_ticket_events"],
                "authentication": {
                    "type": "bearer_token",
                    "add_position": "header",
                    "data": {"token": "t"},
                },
                "status": "active",
            }
        }

    def test_test_webhook_without_id_needs_endpoint(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.test_webhook", {"http_method": "POST"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "webhook_id" in exc.value.message and "endpoint" in exc.value.message

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("get_webhook", {"webhook_id": "../tickets"}),
            (
                "get_side_conversation",
                {"ticket_id": "8", "side_conversation_id": "a/b"},
            ),
            ("get_brand_agent", {"brand_agent_id": "x?y=1"}),
            ("get_locale", {"locale": "../../users"}),
            ("get_brand", {"brand_id": "1/../2"}),
        ],
    )
    def test_path_segments_validated(self, cap, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                f"zendesk.{cap}", params, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("permanently_delete_many_tickets", {"ticket_ids": ["1"]}),
            ("delete_many_users", {"user_ids": ["1"]}),
            ("delete_webhook", {"webhook_id": "01W"}),
            (
                "merge_tickets",
                {
                    "target_ticket_id": "10",
                    "source_ticket_ids": ["11"],
                    "confirm": False,
                },
            ),
            (
                "redact_attachment",
                {"ticket_id": "1", "comment_id": "2", "attachment_id": "3"},
            ),
        ],
    )
    def test_confirm_required(self, cap, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                f"zendesk.{cap}", params, _credentials()
            )
        assert "confirm" in exc.value.message

    def test_update_sharing_agreement_needs_status(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.update_sharing_agreement",
                {"sharing_agreement_id": "2", "remote_subdomain": "x"},
                _credentials(),
            )
        assert "status" in exc.value.message

    def test_create_many_tickets_validates_items(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.create_many_tickets",
                {"tickets": [{"subject": "no body"}]},
                _credentials(),
            )
        assert "comment_body" in exc.value.message

    def test_create_or_update_user_needs_match_key(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "zendesk.create_or_update_user", {"name": "A"}, _credentials()
            )

    def test_audit_log_date_range_needs_both_ends(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "zendesk.list_audit_logs",
                {"created_after": "2026-01-01T00:00:00Z"},
                _credentials(),
            )

    def test_routing_instance_values_needs_target(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "zendesk.list_routing_instance_values", {}, _credentials()
            )

    def test_side_conversation_recipients_required(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "zendesk.create_side_conversation",
                {"ticket_id": "8", "subject": "s", "body": "b", "to": [{"bogus": 1}]},
                _credentials(),
            )

    def test_redact_comment_content_needs_something_to_redact(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "zendesk.redact_comment_content",
                {"comment_id": "1", "ticket_id": "2", "confirm": True},
                _credentials(),
            )


class TestV1PathSafety:
    @pytest.mark.parametrize(
        "cap,params",
        [
            ("get_ticket", {"ticket_id": "1/../2"}),
            ("list_ticket_comments", {"ticket_id": "1?x=1"}),
            ("reply_ticket", {"ticket_id": "1/../2", "body": "hi"}),
            ("update_ticket", {"ticket_id": "../users/2", "status": "open"}),
            ("get_user", {"user_id": "1/../../groups/5"}),
            ("update_user", {"user_id": "1/../2", "name": "A"}),
            ("list_view_tickets", {"view_id": "1/../2"}),
            ("list_tickets", {"view_id": "1/../2"}),
            ("get_organization", {"organization_id": "1/../2"}),
            ("list_organization_tickets", {"organization_id": "1#x"}),
            ("add_ticket_tags", {"ticket_id": "1/../2", "tags": ["a"]}),
            (
                "remove_ticket_tags",
                {"ticket_id": "1/../../groups/5.json?x=", "tags": ["a"]},
            ),
            ("apply_macro", {"ticket_id": "1", "macro_id": "2/../../3"}),
            ("apply_macro", {"ticket_id": "1/../4", "macro_id": "2"}),
        ],
    )
    def test_traversal_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(f"zendesk.{cap}", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert not session.request.called


class TestNumericParams:
    @pytest.mark.parametrize(
        "cap,params",
        [
            ("incremental_tickets", {"start_time": "yesterday"}),
            ("incremental_organizations", {"start_time": "x"}),
            ("incremental_users", {"start_time": 1, "per_page": "x"}),
            ("search_tickets", {"query": "a", "per_page": "many"}),
            ("list_satisfaction_ratings", {"end_time": "soon"}),
            ("list_groups", {"page[size]": "big"}),
        ],
    )
    def test_bad_integers_are_bad_request(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(f"zendesk.{cap}", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "must be an integer" in exc.value.message
        assert not session.request.called


class TestUploads:
    def test_upload_attachment_posts_raw_bytes(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "upload": {
                            "token": "6bk3gql82em5nmf",
                            "expires_at": "2026-10-29T10:00:00Z",
                            "attachment": {"id": 9, "file_name": "a.txt", "size": 5},
                            "attachments": [{"id": 9, "file_name": "a.txt"}],
                        }
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "zendesk.upload_attachment",
            {
                "filename": "a.txt",
                "content_base64": "aGVsbG8=",
                "content_type": "text/plain",
                "token": "prev01",
            },
            _credentials(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url == "https://acme.zendesk.com/api/v2/uploads.json"
        assert kw["data"] == b"hello"
        assert kw["params"] == [("filename", "a.txt"), ("token", "prev01")]
        assert kw["headers"]["Content-Type"] == "text/plain"
        assert "json" not in kw
        assert result["upload"]["token"] == "6bk3gql82em5nmf"
        assert result["upload"]["attachment"]["id"] == "9"
        assert result["upload"]["attachments"][0]["file_name"] == "a.txt"

    def test_upload_defaults_content_type(self):
        session = fake_session(
            [FakeResponse(201, json_body={"upload": {"token": "t"}})]
        )
        _adapter_with(session).execute(
            "zendesk.upload_attachment",
            {"filename": "a.bin", "content_base64": "AAE="},
            _credentials(),
        )
        _, _, kw = _call(session)
        assert kw["headers"]["Content-Type"] == "application/binary"
        assert kw["params"] == [("filename", "a.bin")]

    @pytest.mark.parametrize(
        "params,needle",
        [
            ({"filename": "a", "content_base64": "not base64!"}, "base64"),
            ({"filename": "a", "content_base64": ""}, "content_base64"),
            (
                {"filename": "a", "content_base64": "AAE=", "content_type": "x\ny"},
                "content_type",
            ),
            (
                {"filename": "a", "content_base64": "AAE=", "token": "../x"},
                "token",
            ),
        ],
    )
    def test_upload_rejects_bad_input(self, params, needle):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "zendesk.upload_attachment", params, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert needle in exc.value.message
        assert not session.request.called

    def test_upload_rejects_large_files(self, monkeypatch):
        import adapter as adapter_module

        monkeypatch.setattr(adapter_module, "MAX_UPLOAD_BYTES", 3)
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.upload_attachment",
                {"filename": "a", "content_base64": "aGVsbG8="},
                _credentials(),
            )
        assert "larger" in exc.value.message

    def test_delete_upload(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "zendesk.delete_upload",
            {"token": "6bk3gql82em5nmf", "confirm": True},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == "https://acme.zendesk.com/api/v2/uploads/6bk3gql82em5nmf.json"
        assert result == {"deleted": True, "token": "6bk3gql82em5nmf"}

    def test_delete_upload_needs_confirm(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.delete_upload", {"token": "abc"}, _credentials()
            )
        assert "confirm" in exc.value.message

    def test_reply_ticket_attaches_uploads(self):
        session = fake_session([FakeResponse(200, json_body={"ticket": {"id": 5}})])
        _adapter_with(session).execute(
            "zendesk.reply_ticket",
            {"ticket_id": "5", "body": "see file", "uploads": ["tok1", "tok2"]},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "ticket": {
                "comment": {
                    "public": True,
                    "body": "see file",
                    "uploads": ["tok1", "tok2"],
                }
            }
        }

    def test_create_ticket_attaches_uploads(self):
        session = fake_session([FakeResponse(201, json_body={"ticket": {"id": 6}})])
        _adapter_with(session).execute(
            "zendesk.create_ticket",
            {"subject": "S", "comment": {"body": "b", "uploads": ["tok1"]}},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["ticket"]["comment"] == {
            "body": "b",
            "public": True,
            "uploads": ["tok1"],
        }

    def test_reply_ticket_rejects_bad_upload_token(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.reply_ticket",
                {"ticket_id": "5", "body": "x", "uploads": ["a b"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestOrganizationMerge:
    def test_merge_needs_confirm(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.merge_organization",
                {"organization_id": "1", "winner_id": "2", "confirm": False},
                _credentials(),
            )
        assert "confirm" in exc.value.message

    def test_merge_into_itself_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.merge_organization",
                {"organization_id": "1", "winner_id": "1", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_merge_id_path_validated(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "zendesk.get_organization_merge",
                {"organization_merge_id": "../organizations/1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
