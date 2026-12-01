"""Tests for the HubSpot adapter."""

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

from adapter import API_BASE, MERGE_OBJECT_TYPES, HubspotAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> HubspotAdapter:
    adapter = HubspotAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_contacts", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_private_app_token_accepted(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [], "paging": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute("hubspot.list_contacts", {}, {"private_app_token": "PAT"})
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer PAT"

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad token"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_contacts", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.get_contact", {"contact_id": "999"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # Four 429s: initial + 3 retries
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_contacts", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestContacts:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "c1", "properties": {"email": "a@x"}}],
                        "paging": {"next": {"after": "cursor1"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_contacts",
            {"limit": 25, "properties": ["email", "firstname"]},
            _credentials(),
        )
        assert result["contacts"][0]["id"] == "c1"
        assert result["next_after"] == "cursor1"
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == "25"
        assert params["properties"] == "email,firstname"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "properties": {"email": "a@x"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.get_contact",
            {"contact_id": "c1", "properties": ["email"]},
            _credentials(),
        )
        assert result["contact"]["id"] == "c1"
        params = session.request.call_args.kwargs["params"]
        assert params["properties"] == "email"

    def test_create_requires_properties(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.create_contact", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"id": "new1", "properties": {"email": "n@x"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.create_contact",
            {"properties": {"email": "n@x", "firstname": "Nora"}},
            _credentials(),
        )
        assert result["contact"]["id"] == "new1"
        body = session.request.call_args.kwargs["json"]
        assert body["properties"]["email"] == "n@x"

    def test_update_requires_properties(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.update_contact", {"contact_id": "c1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "properties": {"lastname": "Z"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.update_contact",
            {"contact_id": "c1", "properties": {"lastname": "Z"}},
            _credentials(),
        )
        assert result["contact"]["id"] == "c1"
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        body = call.kwargs["json"]
        assert body == {"properties": {"lastname": "Z"}}

    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total": 1,
                        "results": [{"id": "c1"}],
                        "paging": {"next": {"after": "next1"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.search_contacts",
            {
                "query": "acme",
                "filterGroups": [
                    {
                        "filters": [
                            {
                                "propertyName": "email",
                                "operator": "CONTAINS_TOKEN",
                                "value": "acme.com",
                            }
                        ]
                    }
                ],
                "sorts": [{"propertyName": "createdate", "direction": "DESCENDING"}],
                "properties": ["email"],
                "limit": 10,
            },
            _credentials(),
        )
        assert result["contacts"][0]["id"] == "c1"
        assert result["total"] == 1
        assert result["next_after"] == "next1"
        body = session.request.call_args.kwargs["json"]
        assert body["query"] == "acme"
        assert body["filterGroups"][0]["filters"][0]["propertyName"] == "email"
        assert body["sorts"][0]["direction"] == "DESCENDING"
        assert body["properties"] == ["email"]
        assert body["limit"] == 10

    def test_delete_ok(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.delete_contact",
            {"contact_id": "c1"},
            _credentials(),
        )
        assert result == {"deleted": True, "contact_id": "c1"}
        assert session.request.call_args.args[0] == "DELETE"


class TestCompanies:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"results": [{"id": "co1"}], "paging": None},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_companies", {"archived": False}, _credentials()
        )
        assert result["companies"][0]["id"] == "co1"
        assert result["next_after"] is None
        params = session.request.call_args.kwargs["params"]
        assert params["archived"] == "false"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "co1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.get_company", {"company_id": "co1"}, _credentials()
        )
        assert result["company"]["id"] == "co1"

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body={"id": "co1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.create_company",
            {"properties": {"name": "Acme"}},
            _credentials(),
        )
        assert result["company"]["id"] == "co1"

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "co1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.update_company",
            {"company_id": "co1", "properties": {"name": "Acme 2"}},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"

    def test_delete_ok(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.delete_company",
            {"company_id": "co1"},
            _credentials(),
        )
        assert result["deleted"] is True

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"total": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.search_companies", {"query": "acme"}, _credentials()
        )
        assert result["companies"] == []


class TestDeals:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "d1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hubspot.list_deals", {}, _credentials())
        assert result["deals"][0]["id"] == "d1"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "d1", "properties": {"amount": "100"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hubspot.get_deal", {"deal_id": "d1"}, _credentials())
        assert result["deal"]["id"] == "d1"

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.create_deal",
            {"properties": {"dealname": "Big Deal", "amount": "1000"}},
            _credentials(),
        )
        assert result["deal"]["id"] == "d1"

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.update_deal",
            {"deal_id": "d1", "properties": {"amount": "2000"}},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"

    def test_delete_ok(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.delete_deal",
            {"deal_id": "d1"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "DELETE"

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"total": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hubspot.search_deals", {}, _credentials())
        assert result["deals"] == []


class TestPipelines:
    def test_requires_object_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_pipelines", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_rejects_invalid_object_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.list_pipelines",
                {"objectType": "contacts"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"id": "default", "label": "Sales Pipeline"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_pipelines", {"objectType": "deals"}, _credentials()
        )
        assert result["pipelines"][0]["id"] == "default"
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/pipelines/deals")


class TestTickets:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "t1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hubspot.list_tickets", {}, _credentials())
        assert result["tickets"][0]["id"] == "t1"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "t1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.get_ticket", {"ticket_id": "t1"}, _credentials()
        )
        assert result["ticket"]["id"] == "t1"

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body={"id": "t1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.create_ticket",
            {"properties": {"subject": "Help"}},
            _credentials(),
        )
        assert result["ticket"]["id"] == "t1"

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.update_ticket",
            {"ticket_id": "t1", "properties": {"hs_ticket_priority": "HIGH"}},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "PATCH"

    def test_delete_ok(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.delete_ticket",
            {"ticket_id": "t1"},
            _credentials(),
        )
        assert session.request.call_args.args[0] == "DELETE"

    def test_search(self):
        session = fake_session(
            [FakeResponse(200, json_body={"total": 0, "results": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hubspot.search_tickets", {}, _credentials())
        assert result["tickets"] == []


class TestOwners:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"results": [{"id": "o1", "email": "a@x"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_owners", {"email": "a@x"}, _credentials()
        )
        assert result["owners"][0]["id"] == "o1"
        params = session.request.call_args.kwargs["params"]
        assert params["email"] == "a@x"
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/owners")


class TestObjectProperties:
    def test_requires_object_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_object_properties", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"name": "email", "type": "string"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_object_properties",
            {"object_type": "contacts"},
            _credentials(),
        )
        assert result["object_type"] == "contacts"
        assert result["properties"][0]["name"] == "email"
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/properties/contacts")


class TestEngagements:
    def test_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_engagements", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_rejects_invalid_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.list_engagements",
                {"engagement_type": "voicemails"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_calls(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "call1"}],
                        "paging": {"next": {"after": "c2"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_engagements",
            {"engagement_type": "calls"},
            _credentials(),
        )
        assert result["engagements"][0]["id"] == "call1"
        assert result["engagement_type"] == "calls"
        assert result["next_after"] == "c2"
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/objects/calls")

    def test_list_emails_routes_to_emails(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hubspot.list_engagements",
            {"engagement_type": "emails"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/objects/emails")

    def test_create_requires_properties(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.create_engagement",
                {"engagement_type": "notes"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_invalid_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.create_engagement",
                {"engagement_type": "smoke", "properties": {"hs_note_body": "x"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_note(self):
        session = fake_session([FakeResponse(201, json_body={"id": "n1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.create_engagement",
            {
                "engagement_type": "notes",
                "properties": {"hs_note_body": "Hi"},
            },
            _credentials(),
        )
        assert result["engagement"]["id"] == "n1"
        assert result["engagement_type"] == "notes"
        url = session.request.call_args.args[1]
        assert url.endswith("/crm/v3/objects/notes")


class TestConversations:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "th1", "status": "OPEN"}],
                        "paging": {"next": {"after": "tnext"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_conversations",
            {"status": "OPEN", "limit": 5, "associated_contact_id": "c9"},
            _credentials(),
        )
        assert result["threads"][0]["id"] == "th1"
        assert result["next_after"] == "tnext"
        url = session.request.call_args.args[1]
        assert url.endswith("/conversations/v3/conversations/threads")
        params = session.request.call_args.kwargs["params"]
        assert params["threadStatus"] == "OPEN"
        assert params["associatedContactId"] == "c9"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "th1", "status": "CLOSED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.get_conversation",
            {"thread_id": "th1"},
            _credentials(),
        )
        assert result["thread"]["id"] == "th1"

    def test_list_messages(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "m1", "text": "hi"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "hubspot.list_conversation_messages",
            {"thread_id": "th1"},
            _credentials(),
        )
        assert result["messages"][0]["id"] == "m1"
        url = session.request.call_args.args[1]
        assert url.endswith("/conversations/v3/conversations/threads/th1/messages")


class TestCapabilityDeclarations:
    def test_destructive_caps_declared(self):
        destructive = [c for c in CAPABILITIES if c.get("destructive") is True]
        assert destructive, "expected at least one destructive capability"


class TestVerify:
    def test_missing_token(self):
        result = HubspotAdapter().verify({})
        assert result["verified"] is False
        assert "missing" in result["upstream_error"]

    def test_200_means_verified_with_one_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "portalId": 12345,
                        "accountType": "STANDARD",
                        "timeZone": "US/Eastern",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["error_code"] == ""
        assert result["verified_capability_id"] == "hubspot.get_account_details"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/account-info/v3/details"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_401_means_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "expired token"})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "hubspot.get_account_details"
        )
        assert not cap.get("destructive", False)


def _run(cap, params, body=None, status=200):
    session = fake_session([FakeResponse(status, json_body=body)])
    result = _adapter_with(session).execute(cap, params, _credentials())
    call = session.request.call_args
    return result, call.args[0], call.args[1], call.kwargs


_PAGE = {"results": [{"id": "r1"}], "paging": {"next": {"after": "n1"}}}
_BATCH = {"status": "COMPLETE", "results": [{"id": "r1"}], "errors": []}

# (capability, params, response body, method, path, request json subset,
#  request query subset, result key, expected result value at that key)
ROUTES = [
    # account + owners
    (
        "hubspot.get_account_details",
        {},
        {"portalId": 1},
        "GET",
        "/account-info/v3/details",
        None,
        None,
        "account",
        {"portalId": 1},
    ),
    (
        "hubspot.get_private_app_api_usage",
        {},
        {"results": [{"usageLimit": 1}]},
        "GET",
        "/account-info/v3/api-usage/daily/private-apps",
        None,
        None,
        "usage",
        [{"usageLimit": 1}],
    ),
    (
        "hubspot.get_owner",
        {"owner_id": "o1", "id_property": "userId"},
        {"id": "o1"},
        "GET",
        "/crm/v3/owners/o1",
        None,
        {"idProperty": "userId"},
        "owner",
        {"id": "o1"},
    ),
    # engagements
    (
        "hubspot.get_engagement",
        {"engagement_type": "calls", "engagement_id": "e1"},
        {"id": "e1"},
        "GET",
        "/crm/v3/objects/calls/e1",
        None,
        None,
        "engagement",
        {"id": "e1"},
    ),
    (
        "hubspot.update_engagement",
        {
            "engagement_type": "notes",
            "engagement_id": "e1",
            "properties": {"hs_note_body": "x"},
        },
        {"id": "e1"},
        "PATCH",
        "/crm/v3/objects/notes/e1",
        {"properties": {"hs_note_body": "x"}},
        None,
        "engagement",
        {"id": "e1"},
    ),
    (
        "hubspot.delete_engagement",
        {"engagement_type": "postal_mail", "engagement_id": "e1"},
        None,
        "DELETE",
        "/crm/v3/objects/postal_mail/e1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.search_engagements",
        {"engagement_type": "communications", "query": "hi"},
        {"results": [{"id": "e1"}], "total": 1},
        "POST",
        "/crm/v3/objects/communications/search",
        {"query": "hi"},
        None,
        "engagements",
        [{"id": "e1"}],
    ),
    # merge + gdpr
    (
        "hubspot.merge_contacts",
        {"primary_id": "1", "merge_id": "2"},
        {"id": "1"},
        "POST",
        "/crm/v3/objects/contacts/merge",
        {"primaryObjectId": "1", "objectIdToMerge": "2"},
        None,
        "contact",
        {"id": "1"},
    ),
    (
        "hubspot.merge_tickets",
        {"primary_id": "1", "merge_id": "2"},
        {"id": "1"},
        "POST",
        "/crm/v3/objects/tickets/merge",
        {"primaryObjectId": "1", "objectIdToMerge": "2"},
        None,
        "ticket",
        {"id": "1"},
    ),
    (
        "hubspot.gdpr_delete_contact",
        {"contact_id": "a@x.com", "id_property": "email"},
        None,
        "POST",
        "/crm/v3/objects/contacts/gdpr-delete",
        {"objectId": "a@x.com", "idProperty": "email"},
        None,
        "deleted",
        True,
    ),
    # custom object records
    (
        "hubspot.list_custom_records",
        {"object_type": "2-123", "limit": 10},
        _PAGE,
        "GET",
        "/crm/v3/objects/2-123",
        None,
        {"limit": "10"},
        "records",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_custom_record",
        {"object_type": "2-123", "record_id": "r1"},
        {"id": "r1"},
        "GET",
        "/crm/v3/objects/2-123/r1",
        None,
        None,
        "record",
        {"id": "r1"},
    ),
    (
        "hubspot.create_custom_record",
        {"object_type": "2-123", "properties": {"name": "x"}},
        {"id": "r1"},
        "POST",
        "/crm/v3/objects/2-123",
        {"properties": {"name": "x"}},
        None,
        "record",
        {"id": "r1"},
    ),
    (
        "hubspot.update_custom_record",
        {"object_type": "2-123", "record_id": "r1", "properties": {"name": "y"}},
        {"id": "r1"},
        "PATCH",
        "/crm/v3/objects/2-123/r1",
        {"properties": {"name": "y"}},
        None,
        "record",
        {"id": "r1"},
    ),
    (
        "hubspot.delete_custom_record",
        {"object_type": "2-123", "record_id": "r1"},
        None,
        "DELETE",
        "/crm/v3/objects/2-123/r1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.search_custom_records",
        {"object_type": "2-123", "query": "a"},
        {"results": [], "total": 0},
        "POST",
        "/crm/v3/objects/2-123/search",
        {"query": "a"},
        None,
        "total",
        0,
    ),
    # associations v4
    (
        "hubspot.list_associations",
        {
            "from_object_type": "contacts",
            "from_object_id": "1",
            "to_object_type": "companies",
            "limit": 200,
        },
        _PAGE,
        "GET",
        "/crm/v4/objects/contacts/1/associations/companies",
        None,
        {"limit": "200"},
        "next_after",
        "n1",
    ),
    (
        "hubspot.create_association",
        {
            "from_object_type": "contacts",
            "from_object_id": "1",
            "to_object_type": "companies",
            "to_object_id": "2",
            "types": [
                {"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 1}
            ],
        },
        {"fromObjectId": 1},
        "PUT",
        "/crm/v4/objects/contacts/1/associations/companies/2",
        [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 1}],
        None,
        "association",
        {"fromObjectId": 1},
    ),
    (
        "hubspot.create_default_association",
        {
            "from_object_type": "contacts",
            "from_object_id": "1",
            "to_object_type": "deals",
            "to_object_id": "2",
        },
        {"results": [{"from": {"id": "1"}}]},
        "PUT",
        "/crm/v4/objects/contacts/1/associations/default/deals/2",
        None,
        None,
        "associations",
        [{"from": {"id": "1"}}],
    ),
    (
        "hubspot.delete_association",
        {
            "from_object_type": "contacts",
            "from_object_id": "1",
            "to_object_type": "deals",
            "to_object_id": "2",
        },
        None,
        "DELETE",
        "/crm/v4/objects/contacts/1/associations/deals/2",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.batch_read_associations",
        {"from_object_type": "contacts", "to_object_type": "deals", "ids": ["1"]},
        _BATCH,
        "POST",
        "/crm/v4/associations/contacts/deals/batch/read",
        {"inputs": [{"id": "1"}]},
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.batch_create_associations",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "pairs": [
                {
                    "from_id": "1",
                    "to_id": "2",
                    "types": [
                        {"associationCategory": "USER_DEFINED", "associationTypeId": 9}
                    ],
                }
            ],
        },
        _BATCH,
        "POST",
        "/crm/v4/associations/contacts/deals/batch/create",
        {
            "inputs": [
                {
                    "from": {"id": "1"},
                    "to": {"id": "2"},
                    "types": [
                        {"associationCategory": "USER_DEFINED", "associationTypeId": 9}
                    ],
                }
            ]
        },
        None,
        "associations",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_create_default_associations",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "pairs": [{"from_id": "1", "to_id": "2"}],
        },
        _BATCH,
        "POST",
        "/crm/v4/associations/contacts/deals/batch/associate/default",
        {"inputs": [{"from": {"id": "1"}, "to": {"id": "2"}}]},
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.batch_archive_associations",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "pairs": [{"from_id": "1", "to_id": "2"}],
        },
        None,
        "POST",
        "/crm/v4/associations/contacts/deals/batch/archive",
        {"inputs": [{"from": {"id": "1"}, "to": [{"id": "2"}]}]},
        None,
        "count",
        1,
    ),
    (
        "hubspot.batch_archive_association_labels",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "pairs": [
                {
                    "from_id": "1",
                    "to_id": "2",
                    "types": [
                        {"associationCategory": "USER_DEFINED", "associationTypeId": 9}
                    ],
                }
            ],
        },
        None,
        "POST",
        "/crm/v4/associations/contacts/deals/batch/labels/archive",
        None,
        None,
        "archived",
        True,
    ),
    (
        "hubspot.list_association_labels",
        {"from_object_type": "contacts", "to_object_type": "deals"},
        {"results": [{"typeId": 3, "label": "Buyer"}]},
        "GET",
        "/crm/v4/associations/contacts/deals/labels",
        None,
        None,
        "labels",
        [{"typeId": 3, "label": "Buyer"}],
    ),
    (
        "hubspot.create_association_label",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "label": "Buyer",
            "name": "buyer",
            "inverse_label": "Bought by",
        },
        {"results": [{"typeId": 3}]},
        "POST",
        "/crm/v4/associations/contacts/deals/labels",
        {"label": "Buyer", "name": "buyer", "inverseLabel": "Bought by"},
        None,
        "labels",
        [{"typeId": 3}],
    ),
    (
        "hubspot.update_association_label",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "association_type_id": 3,
            "label": "Owner",
        },
        None,
        "PUT",
        "/crm/v4/associations/contacts/deals/labels",
        {"associationTypeId": 3, "label": "Owner"},
        None,
        "updated",
        True,
    ),
    (
        "hubspot.delete_association_label",
        {
            "from_object_type": "contacts",
            "to_object_type": "deals",
            "association_type_id": 3,
        },
        None,
        "DELETE",
        "/crm/v4/associations/contacts/deals/labels/3",
        None,
        None,
        "deleted",
        True,
    ),
    # properties + groups
    (
        "hubspot.get_property",
        {"object_type": "contacts", "property_name": "email"},
        {"name": "email"},
        "GET",
        "/crm/v3/properties/contacts/email",
        None,
        None,
        "property",
        {"name": "email"},
    ),
    (
        "hubspot.create_property",
        {
            "object_type": "deals",
            "name": "tier",
            "label": "Tier",
            "type": "string",
            "field_type": "text",
            "group_name": "dealinformation",
        },
        {"name": "tier"},
        "POST",
        "/crm/v3/properties/deals",
        {"name": "tier", "fieldType": "text", "groupName": "dealinformation"},
        None,
        "property",
        {"name": "tier"},
    ),
    (
        "hubspot.update_property",
        {"object_type": "deals", "property_name": "tier", "label": "Tier 2"},
        {"name": "tier"},
        "PATCH",
        "/crm/v3/properties/deals/tier",
        {"label": "Tier 2"},
        None,
        "property",
        {"name": "tier"},
    ),
    (
        "hubspot.delete_property",
        {"object_type": "deals", "property_name": "tier"},
        None,
        "DELETE",
        "/crm/v3/properties/deals/tier",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_property_groups",
        {"object_type": "deals"},
        {"results": [{"name": "g"}]},
        "GET",
        "/crm/v3/properties/deals/groups",
        None,
        None,
        "groups",
        [{"name": "g"}],
    ),
    (
        "hubspot.get_property_group",
        {"object_type": "deals", "group_name": "g"},
        {"name": "g"},
        "GET",
        "/crm/v3/properties/deals/groups/g",
        None,
        None,
        "group",
        {"name": "g"},
    ),
    (
        "hubspot.create_property_group",
        {"object_type": "deals", "name": "g", "label": "G", "display_order": 2},
        {"name": "g"},
        "POST",
        "/crm/v3/properties/deals/groups",
        {"name": "g", "label": "G", "displayOrder": 2},
        None,
        "group",
        {"name": "g"},
    ),
    (
        "hubspot.update_property_group",
        {"object_type": "deals", "group_name": "g", "label": "H"},
        {"name": "g"},
        "PATCH",
        "/crm/v3/properties/deals/groups/g",
        {"label": "H"},
        None,
        "group",
        {"name": "g"},
    ),
    (
        "hubspot.delete_property_group",
        {"object_type": "deals", "group_name": "g"},
        None,
        "DELETE",
        "/crm/v3/properties/deals/groups/g",
        None,
        None,
        "deleted",
        True,
    ),
    # pipelines + stages
    (
        "hubspot.get_pipeline",
        {"objectType": "deals", "pipeline_id": "p1"},
        {"id": "p1"},
        "GET",
        "/crm/v3/pipelines/deals/p1",
        None,
        None,
        "pipeline",
        {"id": "p1"},
    ),
    (
        "hubspot.create_pipeline",
        {
            "objectType": "deals",
            "label": "Renewals",
            "stages": [{"label": "New", "metadata": {"probability": "0.1"}}],
        },
        {"id": "p2"},
        "POST",
        "/crm/v3/pipelines/deals",
        {
            "label": "Renewals",
            "displayOrder": 0,
            "stages": [
                {"label": "New", "displayOrder": 0, "metadata": {"probability": "0.1"}}
            ],
        },
        None,
        "pipeline",
        {"id": "p2"},
    ),
    (
        "hubspot.update_pipeline",
        {"objectType": "deals", "pipeline_id": "p1", "label": "Sales"},
        {"id": "p1"},
        "PATCH",
        "/crm/v3/pipelines/deals/p1",
        {"label": "Sales"},
        None,
        "pipeline",
        {"id": "p1"},
    ),
    (
        "hubspot.delete_pipeline",
        {"objectType": "deals", "pipeline_id": "p1"},
        None,
        "DELETE",
        "/crm/v3/pipelines/deals/p1",
        None,
        {"validateReferencesBeforeDelete": "true"},
        "deleted",
        True,
    ),
    (
        "hubspot.get_pipeline_audit",
        {"objectType": "deals", "pipeline_id": "p1"},
        {"results": [{"action": "UPDATE"}]},
        "GET",
        "/crm/v3/pipelines/deals/p1/audit",
        None,
        None,
        "audit",
        [{"action": "UPDATE"}],
    ),
    (
        "hubspot.list_pipeline_stages",
        {"objectType": "deals", "pipeline_id": "p1"},
        {"results": [{"id": "s1"}]},
        "GET",
        "/crm/v3/pipelines/deals/p1/stages",
        None,
        None,
        "stages",
        [{"id": "s1"}],
    ),
    (
        "hubspot.get_pipeline_stage",
        {"objectType": "deals", "pipeline_id": "p1", "stage_id": "s1"},
        {"id": "s1"},
        "GET",
        "/crm/v3/pipelines/deals/p1/stages/s1",
        None,
        None,
        "stage",
        {"id": "s1"},
    ),
    (
        "hubspot.create_pipeline_stage",
        {
            "objectType": "deals",
            "pipeline_id": "p1",
            "label": "Won",
            "metadata": {"probability": "1.0"},
        },
        {"id": "s2"},
        "POST",
        "/crm/v3/pipelines/deals/p1/stages",
        {"label": "Won", "metadata": {"probability": "1.0"}},
        None,
        "stage",
        {"id": "s2"},
    ),
    (
        "hubspot.update_pipeline_stage",
        {
            "objectType": "deals",
            "pipeline_id": "p1",
            "stage_id": "s1",
            "display_order": 3,
        },
        {"id": "s1"},
        "PATCH",
        "/crm/v3/pipelines/deals/p1/stages/s1",
        {"displayOrder": 3},
        None,
        "stage",
        {"id": "s1"},
    ),
    (
        "hubspot.delete_pipeline_stage",
        {"objectType": "deals", "pipeline_id": "p1", "stage_id": "s1"},
        None,
        "DELETE",
        "/crm/v3/pipelines/deals/p1/stages/s1",
        None,
        None,
        "deleted",
        True,
    ),
    # schemas
    (
        "hubspot.list_schemas",
        {},
        {"results": [{"objectTypeId": "2-1"}]},
        "GET",
        "/crm/v3/schemas",
        None,
        None,
        "schemas",
        [{"objectTypeId": "2-1"}],
    ),
    (
        "hubspot.get_schema",
        {"object_type": "2-1"},
        {"name": "pets"},
        "GET",
        "/crm/v3/schemas/2-1",
        None,
        None,
        "schema",
        {"name": "pets"},
    ),
    (
        "hubspot.create_schema",
        {
            "name": "pets",
            "labels": {"singular": "Pet", "plural": "Pets"},
            "properties": [{"name": "pet_name"}],
            "required_properties": ["pet_name"],
            "primary_display_property": "pet_name",
        },
        {"objectTypeId": "2-1"},
        "POST",
        "/crm/v3/schemas",
        {
            "name": "pets",
            "requiredProperties": ["pet_name"],
            "primaryDisplayProperty": "pet_name",
            "associatedObjects": [],
        },
        None,
        "schema",
        {"objectTypeId": "2-1"},
    ),
    (
        "hubspot.update_schema",
        {"object_type": "2-1", "description": "Pets"},
        {"name": "pets"},
        "PATCH",
        "/crm/v3/schemas/2-1",
        {"description": "Pets"},
        None,
        "schema",
        {"name": "pets"},
    ),
    (
        "hubspot.delete_schema",
        {"object_type": "2-1"},
        None,
        "DELETE",
        "/crm/v3/schemas/2-1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.create_schema_association",
        {
            "object_type": "2-1",
            "from_object_type_id": "2-1",
            "to_object_type_id": "0-1",
            "name": "pet_owner",
        },
        {"id": "a1"},
        "POST",
        "/crm/v3/schemas/2-1/associations",
        {"fromObjectTypeId": "2-1", "toObjectTypeId": "0-1", "name": "pet_owner"},
        None,
        "association",
        {"id": "a1"},
    ),
    (
        "hubspot.delete_schema_association",
        {"object_type": "2-1", "association_id": "a1"},
        None,
        "DELETE",
        "/crm/v3/schemas/2-1/associations/a1",
        None,
        None,
        "deleted",
        True,
    ),
    # lists
    (
        "hubspot.search_lists",
        {"query": "vip", "limit": 20, "processing_types": ["MANUAL"]},
        {"lists": [{"listId": "l1"}], "total": 3, "hasMore": True, "offset": 20},
        "POST",
        "/crm/v3/lists/search",
        {"query": "vip", "count": 20, "offset": 0, "processingTypes": ["MANUAL"]},
        None,
        "next_offset",
        20,
    ),
    (
        "hubspot.get_list",
        {"list_id": "l1", "include_filters": True},
        {"list": {"listId": "l1"}},
        "GET",
        "/crm/v3/lists/l1",
        None,
        {"includeFilters": "true"},
        "list",
        {"listId": "l1"},
    ),
    (
        "hubspot.get_list_by_name",
        {"object_type_id": "0-1", "list_name": "VIP"},
        {"list": {"listId": "l1"}},
        "GET",
        "/crm/v3/lists/object-type-id/0-1/name/VIP",
        None,
        None,
        "list",
        {"listId": "l1"},
    ),
    (
        "hubspot.create_list",
        {
            "name": "VIP",
            "object_type_id": "0-1",
            "processing_type": "MANUAL",
            "folder_id": 5,
        },
        {"list": {"listId": "l1"}},
        "POST",
        "/crm/v3/lists",
        {
            "name": "VIP",
            "objectTypeId": "0-1",
            "processingType": "MANUAL",
            "listFolderId": 5,
        },
        None,
        "list",
        {"listId": "l1"},
    ),
    (
        "hubspot.update_list_name",
        {"list_id": "l1", "name": "VIPs"},
        {"updatedList": {"name": "VIPs"}},
        "PUT",
        "/crm/v3/lists/l1/update-list-name",
        None,
        {"listName": "VIPs"},
        "list",
        {"name": "VIPs"},
    ),
    (
        "hubspot.update_list_filters",
        {"list_id": "l1", "filter_branch": {"filterBranchType": "OR"}},
        {"updatedList": {"listId": "l1"}},
        "PUT",
        "/crm/v3/lists/l1/update-list-filters",
        {"filterBranch": {"filterBranchType": "OR"}},
        None,
        "list",
        {"listId": "l1"},
    ),
    (
        "hubspot.delete_list",
        {"list_id": "l1"},
        None,
        "DELETE",
        "/crm/v3/lists/l1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.restore_list",
        {"list_id": "l1"},
        None,
        "PUT",
        "/crm/v3/lists/l1/restore",
        None,
        None,
        "restored",
        True,
    ),
    (
        "hubspot.list_list_memberships",
        {"list_id": "l1", "limit": 250},
        _PAGE,
        "GET",
        "/crm/v3/lists/l1/memberships",
        None,
        {"limit": "250"},
        "memberships",
        [{"id": "r1"}],
    ),
    (
        "hubspot.add_list_members",
        {"list_id": "l1", "record_ids": ["1", "2"]},
        {"recordIdsAdded": ["1", "2"]},
        "PUT",
        "/crm/v3/lists/l1/memberships/add",
        ["1", "2"],
        None,
        "result",
        {"recordIdsAdded": ["1", "2"]},
    ),
    (
        "hubspot.remove_list_members",
        {"list_id": "l1", "record_ids": ["1"]},
        {"recordIdsRemoved": ["1"]},
        "PUT",
        "/crm/v3/lists/l1/memberships/remove",
        ["1"],
        None,
        "result",
        {"recordIdsRemoved": ["1"]},
    ),
    (
        "hubspot.remove_all_list_members",
        {"list_id": "l1"},
        None,
        "DELETE",
        "/crm/v3/lists/l1/memberships",
        None,
        None,
        "cleared",
        True,
    ),
    (
        "hubspot.add_list_members_from_list",
        {"list_id": "l1", "source_list_id": "l2"},
        None,
        "PUT",
        "/crm/v3/lists/l1/memberships/add-from/l2",
        None,
        None,
        "added",
        True,
    ),
    (
        "hubspot.get_record_list_memberships",
        {"object_type_id": "0-1", "record_id": "7"},
        {"results": [{"listId": "l1"}]},
        "GET",
        "/crm/v3/lists/records/0-1/7/memberships",
        None,
        None,
        "memberships",
        [{"listId": "l1"}],
    ),
    (
        "hubspot.list_list_folders",
        {"folder_id": 3},
        {"folder": {"id": "3", "childNodes": []}},
        "GET",
        "/crm/v3/lists/folders",
        None,
        {"folderId": "3"},
        "folder",
        {"id": "3", "childNodes": []},
    ),
    (
        "hubspot.create_list_folder",
        {"name": "Q3", "parent_folder_id": 3},
        {"folder": {"id": "4"}},
        "POST",
        "/crm/v3/lists/folders",
        {"name": "Q3", "parentFolderId": "3"},
        None,
        "folder",
        {"id": "4"},
    ),
    (
        "hubspot.rename_list_folder",
        {"folder_id": 4, "name": "Q4"},
        {"folder": {"id": "4"}},
        "PUT",
        "/crm/v3/lists/folders/4/rename",
        None,
        {"newFolderName": "Q4"},
        "folder",
        {"id": "4"},
    ),
    (
        "hubspot.move_list_folder",
        {"folder_id": 4, "new_parent_folder_id": 0},
        {"folder": {"id": "4"}},
        "PUT",
        "/crm/v3/lists/folders/4/move/0",
        None,
        None,
        "folder",
        {"id": "4"},
    ),
    (
        "hubspot.move_list",
        {"list_id": "l1", "new_folder_id": "4"},
        None,
        "PUT",
        "/crm/v3/lists/folders/move-list",
        {"listId": "l1", "newFolderId": "4"},
        None,
        "moved",
        True,
    ),
    (
        "hubspot.delete_list_folder",
        {"folder_id": "4"},
        None,
        "DELETE",
        "/crm/v3/lists/folders/4",
        None,
        None,
        "deleted",
        True,
    ),
    # imports + exports
    (
        "hubspot.list_imports",
        {"limit": 5},
        _PAGE,
        "GET",
        "/crm/v3/imports",
        None,
        {"limit": "5"},
        "imports",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_import",
        {"import_id": "i1"},
        {"id": "i1", "state": "DONE"},
        "GET",
        "/crm/v3/imports/i1",
        None,
        None,
        "import",
        {"id": "i1", "state": "DONE"},
    ),
    (
        "hubspot.cancel_import",
        {"import_id": "i1"},
        {"status": "COMPLETE"},
        "POST",
        "/crm/v3/imports/i1/cancel",
        None,
        None,
        "result",
        {"status": "COMPLETE"},
    ),
    (
        "hubspot.list_import_errors",
        {"import_id": "i1"},
        _PAGE,
        "GET",
        "/crm/v3/imports/i1/errors",
        None,
        None,
        "errors",
        [{"id": "r1"}],
    ),
    (
        "hubspot.start_export",
        {
            "export_type": "LIST",
            "export_name": "vip",
            "object_type": "CONTACT",
            "object_properties": ["email"],
            "list_id": "l1",
        },
        {"id": "t1"},
        "POST",
        "/crm/v3/exports/export/async",
        {
            "exportType": "LIST",
            "listId": "l1",
            "format": "CSV",
            "objectProperties": ["email"],
        },
        None,
        "export",
        {"id": "t1"},
    ),
    (
        "hubspot.get_export_status",
        {"task_id": "t1"},
        {"status": "COMPLETE", "result": "https://x"},
        "GET",
        "/crm/v3/exports/export/async/tasks/t1/status",
        None,
        None,
        "export",
        {"status": "COMPLETE", "result": "https://x"},
    ),
    # conversations
    (
        "hubspot.update_conversation",
        {"thread_id": "t1", "status": "CLOSED"},
        {"id": "t1"},
        "PATCH",
        "/conversations/v3/conversations/threads/t1",
        {"status": "CLOSED"},
        None,
        "thread",
        {"id": "t1"},
    ),
    (
        "hubspot.archive_conversation",
        {"thread_id": "t1"},
        None,
        "DELETE",
        "/conversations/v3/conversations/threads/t1",
        None,
        None,
        "archived",
        True,
    ),
    (
        "hubspot.send_conversation_message",
        {"thread_id": "t1", "type": "COMMENT", "text": "note"},
        {"id": "m1"},
        "POST",
        "/conversations/v3/conversations/threads/t1/messages",
        {"type": "COMMENT", "text": "note"},
        None,
        "message",
        {"id": "m1"},
    ),
    (
        "hubspot.get_conversation_message",
        {"thread_id": "t1", "message_id": "m1"},
        {"id": "m1"},
        "GET",
        "/conversations/v3/conversations/threads/t1/messages/m1",
        None,
        None,
        "message",
        {"id": "m1"},
    ),
    (
        "hubspot.get_message_original_content",
        {"thread_id": "t1", "message_id": "m1"},
        {"text": "raw"},
        "GET",
        "/conversations/v3/conversations/threads/t1/messages/m1/original-content",
        None,
        None,
        "content",
        {"text": "raw"},
    ),
    (
        "hubspot.list_inboxes",
        {},
        _PAGE,
        "GET",
        "/conversations/v3/conversations/inboxes",
        None,
        {"limit": "50"},
        "inboxes",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_inbox",
        {"inbox_id": "i1"},
        {"id": "i1"},
        "GET",
        "/conversations/v3/conversations/inboxes/i1",
        None,
        None,
        "inbox",
        {"id": "i1"},
    ),
    (
        "hubspot.list_channels",
        {},
        _PAGE,
        "GET",
        "/conversations/v3/conversations/channels",
        None,
        None,
        "channels",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_channel",
        {"channel_id": "c1"},
        {"id": "c1"},
        "GET",
        "/conversations/v3/conversations/channels/c1",
        None,
        None,
        "channel",
        {"id": "c1"},
    ),
    (
        "hubspot.list_channel_accounts",
        {"channel_id": "1000", "inbox_id": "i1"},
        _PAGE,
        "GET",
        "/conversations/v3/conversations/channel-accounts",
        None,
        {"channelId": "1000", "inboxId": "i1"},
        "channel_accounts",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_channel_account",
        {"channel_account_id": "ca1"},
        {"id": "ca1"},
        "GET",
        "/conversations/v3/conversations/channel-accounts/ca1",
        None,
        None,
        "channel_account",
        {"id": "ca1"},
    ),
    (
        "hubspot.get_actor",
        {"actor_id": "A-1"},
        {"id": "A-1"},
        "GET",
        "/conversations/v3/conversations/actors/A-1",
        None,
        None,
        "actor",
        {"id": "A-1"},
    ),
    (
        "hubspot.batch_get_actors",
        {"actor_ids": ["A-1", "V-2"]},
        _BATCH,
        "POST",
        "/conversations/v3/conversations/actors/batch/read",
        {"inputs": ["A-1", "V-2"]},
        None,
        "actors",
        [{"id": "r1"}],
    ),
    # users, roles, teams, business units
    (
        "hubspot.list_users",
        {"limit": 10},
        _PAGE,
        "GET",
        "/settings/v3/users",
        None,
        {"limit": "10"},
        "users",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_user",
        {"user_id": "a@x.com", "id_property": "EMAIL"},
        {"id": "u1"},
        "GET",
        "/settings/v3/users/a%40x.com",
        None,
        {"idProperty": "EMAIL"},
        "user",
        {"id": "u1"},
    ),
    (
        "hubspot.create_user",
        {"email": "a@x.com", "role_id": "r1", "send_welcome_email": True},
        {"id": "u1"},
        "POST",
        "/settings/v3/users",
        {"email": "a@x.com", "roleId": "r1", "sendWelcomeEmail": True},
        None,
        "user",
        {"id": "u1"},
    ),
    (
        "hubspot.update_user",
        {"user_id": "u1", "primary_team_id": "t1"},
        {"id": "u1"},
        "PUT",
        "/settings/v3/users/u1",
        {"primaryTeamId": "t1"},
        None,
        "user",
        {"id": "u1"},
    ),
    (
        "hubspot.delete_user",
        {"user_id": "u1"},
        None,
        "DELETE",
        "/settings/v3/users/u1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_roles",
        {},
        {"results": [{"id": "r1"}]},
        "GET",
        "/settings/v3/users/roles",
        None,
        None,
        "roles",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_teams",
        {},
        {"results": [{"id": "t1"}]},
        "GET",
        "/settings/v3/users/teams",
        None,
        None,
        "teams",
        [{"id": "t1"}],
    ),
    (
        "hubspot.list_business_units",
        {"user_id": "u1", "properties": ["name"]},
        {"results": [{"id": "b1"}]},
        "GET",
        "/business-units/v3/business-units/user/u1",
        None,
        {"properties": "name"},
        "business_units",
        [{"id": "b1"}],
    ),
]

ROUTES += [
    # marketing: forms
    (
        "hubspot.list_forms",
        {"form_types": ["hubspot"], "archived": False},
        _PAGE,
        "GET",
        "/marketing/v3/forms",
        None,
        {"formTypes": "hubspot", "archived": "false", "limit": "50"},
        "forms",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_form",
        {"form_id": "f1"},
        {"id": "f1"},
        "GET",
        "/marketing/v3/forms/f1",
        None,
        None,
        "form",
        {"id": "f1"},
    ),
    (
        "hubspot.create_form",
        {"form": {"name": "Signup", "formType": "hubspot"}},
        {"id": "f1"},
        "POST",
        "/marketing/v3/forms",
        {"name": "Signup", "formType": "hubspot"},
        None,
        "form",
        {"id": "f1"},
    ),
    (
        "hubspot.update_form",
        {"form_id": "f1", "changes": {"name": "New"}},
        {"id": "f1"},
        "PATCH",
        "/marketing/v3/forms/f1",
        {"name": "New"},
        None,
        "form",
        {"id": "f1"},
    ),
    (
        "hubspot.delete_form",
        {"form_id": "f1"},
        None,
        "DELETE",
        "/marketing/v3/forms/f1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_form_submissions",
        {"form_id": "f1", "limit": 80},
        _PAGE,
        "GET",
        "/form-integrations/v1/submissions/forms/f1",
        None,
        {"limit": "50"},
        "submissions",
        [{"id": "r1"}],
    ),
    # marketing: emails
    (
        "hubspot.list_marketing_emails",
        {"include_stats": True, "type": "BATCH_EMAIL"},
        _PAGE,
        "GET",
        "/marketing/v3/emails",
        None,
        {"includeStats": "true", "type": "BATCH_EMAIL"},
        "emails",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_marketing_email",
        {"email_id": "e1", "include_stats": True},
        {"id": "e1"},
        "GET",
        "/marketing/v3/emails/e1",
        None,
        {"includeStats": "true"},
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.create_marketing_email",
        {"email": {"name": "Promo"}},
        {"id": "e1"},
        "POST",
        "/marketing/v3/emails",
        {"name": "Promo"},
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.update_marketing_email",
        {"email_id": "e1", "changes": {"subject": "Hi"}},
        {"id": "e1"},
        "PATCH",
        "/marketing/v3/emails/e1",
        {"subject": "Hi"},
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.clone_marketing_email",
        {"email_id": "e1", "clone_name": "Copy"},
        {"id": "e2"},
        "POST",
        "/marketing/v3/emails/clone",
        {"id": "e1", "cloneName": "Copy"},
        None,
        "email",
        {"id": "e2"},
    ),
    (
        "hubspot.delete_marketing_email",
        {"email_id": "e1"},
        None,
        "DELETE",
        "/marketing/v3/emails/e1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.send_transactional_email",
        {
            "email_id": "42",
            "to": "a@x.com",
            "send_id": "order-9",
            "cc": ["b@x.com"],
            "custom_properties": {"code": "X"},
        },
        {"statusId": "s1", "status": "PENDING"},
        "POST",
        "/marketing/v3/transactional/single-email/send",
        {
            "emailId": 42,
            "message": {"to": "a@x.com", "sendId": "order-9", "cc": ["b@x.com"]},
            "customProperties": {"code": "X"},
        },
        None,
        "send",
        {"statusId": "s1", "status": "PENDING"},
    ),
    # marketing: campaigns
    (
        "hubspot.list_campaigns",
        {"name": "Q3", "properties": ["hs_name"]},
        _PAGE,
        "GET",
        "/marketing/v3/campaigns",
        None,
        {"name": "Q3", "properties": "hs_name"},
        "campaigns",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_campaign",
        {"campaign_id": "c1", "properties": ["hs_name"]},
        {"id": "c1"},
        "GET",
        "/marketing/v3/campaigns/c1",
        None,
        {"properties": "hs_name"},
        "campaign",
        {"id": "c1"},
    ),
    (
        "hubspot.create_campaign",
        {"properties": {"hs_name": "Q3"}},
        {"id": "c1"},
        "POST",
        "/marketing/v3/campaigns",
        {"properties": {"hs_name": "Q3"}},
        None,
        "campaign",
        {"id": "c1"},
    ),
    (
        "hubspot.update_campaign",
        {"campaign_id": "c1", "properties": {"hs_goal": "x"}},
        {"id": "c1"},
        "PATCH",
        "/marketing/v3/campaigns/c1",
        {"properties": {"hs_goal": "x"}},
        None,
        "campaign",
        {"id": "c1"},
    ),
    (
        "hubspot.delete_campaign",
        {"campaign_id": "c1"},
        None,
        "DELETE",
        "/marketing/v3/campaigns/c1",
        None,
        None,
        "deleted",
        True,
    ),
    # communication preferences
    (
        "hubspot.list_subscription_types",
        {},
        {"subscriptionDefinitions": [{"id": "1", "name": "News"}]},
        "GET",
        "/communication-preferences/v3/definitions",
        None,
        None,
        "subscription_types",
        [{"id": "1", "name": "News"}],
    ),
    (
        "hubspot.get_subscription_status",
        {"email": "a@x.com"},
        {"recipient": "a@x.com", "subscriptionStatuses": [{"id": "1"}]},
        "GET",
        "/communication-preferences/v3/status/email/a%40x.com",
        None,
        None,
        "subscriptions",
        [{"id": "1"}],
    ),
    (
        "hubspot.subscribe_contact",
        {
            "email": "a@x.com",
            "subscription_id": "1",
            "legal_basis": "CONSENT_WITH_NOTICE",
        },
        {"status": "SUBSCRIBED"},
        "POST",
        "/communication-preferences/v3/subscribe",
        {
            "emailAddress": "a@x.com",
            "subscriptionId": "1",
            "legalBasis": "CONSENT_WITH_NOTICE",
        },
        None,
        "subscription",
        {"status": "SUBSCRIBED"},
    ),
    (
        "hubspot.unsubscribe_contact",
        {"email": "a@x.com", "subscription_id": "1"},
        {"status": "NOT_SUBSCRIBED"},
        "POST",
        "/communication-preferences/v3/unsubscribe",
        {"emailAddress": "a@x.com", "subscriptionId": "1"},
        None,
        "subscription",
        {"status": "NOT_SUBSCRIBED"},
    ),
    # automation
    (
        "hubspot.list_workflows",
        {"limit": 20},
        _PAGE,
        "GET",
        "/automation/v4/flows",
        None,
        {"limit": "20"},
        "workflows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_workflow",
        {"workflow_id": "w1"},
        {"id": "w1"},
        "GET",
        "/automation/v4/flows/w1",
        None,
        None,
        "workflow",
        {"id": "w1"},
    ),
    (
        "hubspot.delete_workflow",
        {"workflow_id": "w1"},
        None,
        "DELETE",
        "/automation/v4/flows/w1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_sequences",
        {"user_id": "u1", "name": "Intro"},
        _PAGE,
        "GET",
        "/automation/v4/sequences",
        None,
        {"userId": "u1", "name": "Intro"},
        "sequences",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_sequence",
        {"user_id": "u1", "sequence_id": "s1"},
        {"id": "s1"},
        "GET",
        "/automation/v4/sequences/s1",
        None,
        {"userId": "u1"},
        "sequence",
        {"id": "s1"},
    ),
    (
        "hubspot.enroll_in_sequence",
        {
            "user_id": "u1",
            "sequence_id": "s1",
            "contact_id": "c1",
            "sender_email": "rep@x.com",
        },
        {"id": "en1"},
        "POST",
        "/automation/v4/sequences/enrollments",
        {"contactId": "c1", "sequenceId": "s1", "senderEmail": "rep@x.com"},
        {"userId": "u1"},
        "enrollment",
        {"id": "en1"},
    ),
    (
        "hubspot.get_sequence_enrollment",
        {"contact_id": "c1"},
        {"id": "en1"},
        "GET",
        "/automation/v4/sequences/enrollments/contact/c1",
        None,
        None,
        "enrollment",
        {"id": "en1"},
    ),
    # files
    (
        "hubspot.search_files",
        {"extension": "pdf", "parent_folder_ids": ["1", "2"]},
        _PAGE,
        "GET",
        "/files/v3/files/search",
        None,
        {"extension": "pdf", "parentFolderIds": "1,2"},
        "files",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_file",
        {"file_id": "f1"},
        {"id": "f1"},
        "GET",
        "/files/v3/files/f1",
        None,
        None,
        "file",
        {"id": "f1"},
    ),
    (
        "hubspot.get_file_signed_url",
        {"file_id": "f1", "expiration_seconds": 600, "size": "thumb"},
        {"url": "https://cdn/x"},
        "GET",
        "/files/v3/files/f1/signed-url",
        None,
        {"expirationSeconds": "600", "size": "thumb"},
        "signed_url",
        {"url": "https://cdn/x"},
    ),
    (
        "hubspot.import_file_from_url",
        {"url": "https://example.com/a.pdf", "folder_path": "/docs"},
        {"id": "t1"},
        "POST",
        "/files/v3/files/import-from-url/async",
        {
            "url": "https://example.com/a.pdf",
            "access": "PRIVATE",
            "folderPath": "/docs",
        },
        None,
        "task",
        {"id": "t1"},
    ),
    (
        "hubspot.get_file_import_status",
        {"task_id": "t1"},
        {"status": "COMPLETE"},
        "GET",
        "/files/v3/files/import-from-url/async/tasks/t1/status",
        None,
        None,
        "task",
        {"status": "COMPLETE"},
    ),
    (
        "hubspot.delete_file",
        {"file_id": "f1"},
        None,
        "DELETE",
        "/files/v3/files/f1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.search_file_folders",
        {"name": "docs"},
        _PAGE,
        "GET",
        "/files/v3/folders/search",
        None,
        {"name": "docs"},
        "folders",
        [{"id": "r1"}],
    ),
    (
        "hubspot.create_file_folder",
        {"name": "docs", "parent_folder_id": "9"},
        {"id": "d1"},
        "POST",
        "/files/v3/folders",
        {"name": "docs", "parentFolderId": "9"},
        None,
        "folder",
        {"id": "d1"},
    ),
    (
        "hubspot.delete_file_folder",
        {"folder_id": "d1"},
        None,
        "DELETE",
        "/files/v3/folders/d1",
        None,
        None,
        "deleted",
        True,
    ),
    # meetings
    (
        "hubspot.list_meeting_links",
        {"organizer_user_id": "u1"},
        _PAGE,
        "GET",
        "/scheduler/v3/meetings/meeting-links",
        None,
        {"organizerUserId": "u1"},
        "meeting_links",
        [{"id": "r1"}],
    ),
]

_BATCH_CASES = {
    "read": (
        {"ids": ["1", "2"], "properties": ["a"]},
        {"inputs": [{"id": "1"}, {"id": "2"}], "properties": ["a"]},
    ),
    "create": (
        {"inputs": [{"properties": {"a": 1}}]},
        {"inputs": [{"properties": {"a": 1}}]},
    ),
    "update": (
        {"inputs": [{"id": "1", "properties": {"a": 2}}]},
        {"inputs": [{"id": "1", "properties": {"a": 2}}]},
    ),
    "upsert": (
        {"id_property": "email", "inputs": [{"id": "a@x", "properties": {}}]},
        {"inputs": [{"id": "a@x", "properties": {}, "idProperty": "email"}]},
    ),
    "archive": ({"ids": ["1"]}, {"inputs": [{"id": "1"}]}),
}


def _batch_route(cap, extra, base, op, key):
    params, req = _BATCH_CASES[op]
    if op == "archive":
        return (
            cap,
            {**extra, **params},
            None,
            "POST",
            f"{base}/{op}",
            req,
            None,
            "ids",
            ["1"],
        )
    return (
        cap,
        {**extra, **params},
        _BATCH,
        "POST",
        f"{base}/{op}",
        req,
        None,
        key,
        [{"id": "r1"}],
    )


for _etype, _ebase in (("meetings", "/crm/v3/objects/meetings/batch"),):
    ROUTES += [
        _batch_route(
            f"hubspot.batch_{_op}_engagements",
            {"engagement_type": _etype},
            _ebase,
            _op,
            "engagements",
        )
        for _op in _BATCH_CASES
    ]
ROUTES += [
    _batch_route(
        f"hubspot.batch_{_op}_custom_records",
        {"object_type": "2-77"},
        "/crm/v3/objects/2-77/batch",
        _op,
        "records",
    )
    for _op in _BATCH_CASES
]

_FAMILIES = [
    ("products", "product", "products"),
    ("line_items", "line_item", "line_items"),
    ("quotes", "quote", "quotes"),
    ("leads", "lead", "leads"),
    ("invoices", "invoice", "invoices"),
    ("orders", "order", "orders"),
    ("carts", "cart", "carts"),
    ("goals", "goal", "goal_targets"),
    ("feedback_submissions", "feedback_submission", "feedback_submissions"),
    ("payments", "payment", "payments"),
    ("appointments", "appointment", "0-421"),
    ("courses", "course", "0-410"),
    ("listings", "listing", "0-420"),
    ("services", "service", "0-162"),
    ("projects", "project", "0-970"),
    ("discounts", "discount", "discounts"),
    ("fees", "fee", "fees"),
    ("taxes", "tax", "taxes"),
    ("commerce_payments", "commerce_payment", "commerce_payments"),
    ("commerce_subscriptions", "commerce_subscription", "subscriptions"),
    ("crm_users", "crm_user", "users"),
    ("partner_clients", "partner_client", "partner_clients"),
    ("partner_services", "partner_service", "partner_services"),
]
_READ_ONLY_NOUNS = ("goals", "feedback_submissions", "payments")
_PARTNER_NOUNS = ("partner_clients", "partner_services")
for _noun, _one, _otype in _FAMILIES:
    _base = f"/crm/v3/objects/{_otype}"
    _id = {f"{_one}_id": "x1"}
    ROUTES += [
        (
            f"hubspot.list_{_noun}",
            {"limit": 7},
            _PAGE,
            "GET",
            _base,
            None,
            {"limit": "7"},
            _noun,
            [{"id": "r1"}],
        ),
        (
            f"hubspot.get_{_one}",
            _id,
            {"id": "x1"},
            "GET",
            f"{_base}/x1",
            None,
            None,
            _one,
            {"id": "x1"},
        ),
        (
            f"hubspot.search_{_noun}",
            {"query": "q"},
            {"results": [], "total": 0},
            "POST",
            f"{_base}/search",
            {"query": "q"},
            None,
            _noun,
            [],
        ),
    ]
    if _noun in _PARTNER_NOUNS:
        ROUTES.append(
            (
                f"hubspot.update_{_one}",
                {**_id, "properties": {"name": "m"}},
                {"id": "x1"},
                "PATCH",
                f"{_base}/x1",
                {"properties": {"name": "m"}},
                None,
                _one,
                {"id": "x1"},
            )
        )
    _batch_ops = (
        ("read", "update")
        if _noun in _PARTNER_NOUNS
        else ("read",)
        if _noun in _READ_ONLY_NOUNS
        else ("read", "create", "update", "upsert", "archive")
    )
    ROUTES += [
        _batch_route(f"hubspot.batch_{_op}_{_noun}", {}, f"{_base}/batch", _op, _noun)
        for _op in _batch_ops
    ]
    if _noun not in _READ_ONLY_NOUNS + _PARTNER_NOUNS:
        ROUTES += [
            (
                f"hubspot.create_{_one}",
                {"properties": {"name": "n"}},
                {"id": "x1"},
                "POST",
                _base,
                {"properties": {"name": "n"}},
                None,
                _one,
                {"id": "x1"},
            ),
            (
                f"hubspot.update_{_one}",
                {**_id, "properties": {"name": "m"}},
                {"id": "x1"},
                "PATCH",
                f"{_base}/x1",
                {"properties": {"name": "m"}},
                None,
                _one,
                {"id": "x1"},
            ),
            (
                f"hubspot.delete_{_one}",
                _id,
                None,
                "DELETE",
                f"{_base}/x1",
                None,
                None,
                "deleted",
                True,
            ),
        ]

for _otype in ("contacts", "companies", "deals", "tickets"):
    _base = f"/crm/v3/objects/{_otype}/batch"
    ROUTES += [
        (
            f"hubspot.batch_read_{_otype}",
            {"ids": ["1", "2"], "properties": ["a"]},
            _BATCH,
            "POST",
            f"{_base}/read",
            {"inputs": [{"id": "1"}, {"id": "2"}], "properties": ["a"]},
            None,
            _otype,
            [{"id": "r1"}],
        ),
        (
            f"hubspot.batch_create_{_otype}",
            {"inputs": [{"properties": {"a": 1}}]},
            _BATCH,
            "POST",
            f"{_base}/create",
            {"inputs": [{"properties": {"a": 1}}]},
            None,
            "status",
            "COMPLETE",
        ),
        (
            f"hubspot.batch_update_{_otype}",
            {"inputs": [{"id": "1", "properties": {"a": 2}}]},
            _BATCH,
            "POST",
            f"{_base}/update",
            {"inputs": [{"id": "1", "properties": {"a": 2}}]},
            None,
            _otype,
            [{"id": "r1"}],
        ),
        (
            f"hubspot.batch_upsert_{_otype}",
            {"id_property": "email", "inputs": [{"id": "a@x", "properties": {}}]},
            _BATCH,
            "POST",
            f"{_base}/upsert",
            {"inputs": [{"id": "a@x", "properties": {}, "idProperty": "email"}]},
            None,
            "errors",
            [],
        ),
        (
            f"hubspot.batch_archive_{_otype}",
            {"ids": ["1"]},
            None,
            "POST",
            f"{_base}/archive",
            {"inputs": [{"id": "1"}]},
            None,
            "ids",
            ["1"],
        ),
    ]
    if _otype not in ("contacts", "tickets"):
        ROUTES.append(
            (
                f"hubspot.merge_{_otype}",
                {"primary_id": "1", "merge_id": "2"},
                {"id": "1"},
                "POST",
                f"/crm/v3/objects/{_otype}/merge",
                {"primaryObjectId": "1", "objectIdToMerge": "2"},
                None,
                MERGE_OBJECT_TYPES[_otype],
                {"id": "1"},
            )
        )

_RES = {"results": [{"id": "r1"}]}
_CAMP = "/marketing/v3/campaigns/c1"
_MEV = "/marketing/v3/marketing-events"
_PREFS = "/communication-preferences/v4"
_CUR = "/settings/v3/currencies"
_SMTP = "/marketing/v3/transactional/smtp-tokens"

ROUTES += [
    # property batches + validations
    (
        "hubspot.batch_read_properties",
        {"object_type": "contacts", "names": ["email"], "archived": False},
        _BATCH,
        "POST",
        "/crm/v3/properties/contacts/batch/read",
        {"inputs": [{"name": "email"}], "archived": False},
        None,
        "properties",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_create_properties",
        {
            "object_type": "deals",
            "inputs": [
                {
                    "name": "x",
                    "label": "X",
                    "type": "string",
                    "fieldType": "text",
                    "groupName": "dealinformation",
                }
            ],
        },
        _BATCH,
        "POST",
        "/crm/v3/properties/deals/batch/create",
        {
            "inputs": [
                {
                    "name": "x",
                    "label": "X",
                    "type": "string",
                    "fieldType": "text",
                    "groupName": "dealinformation",
                }
            ]
        },
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.batch_archive_properties",
        {"object_type": "contacts", "names": ["a", "b"]},
        None,
        "POST",
        "/crm/v3/properties/contacts/batch/archive",
        {"inputs": [{"name": "a"}, {"name": "b"}]},
        None,
        "names",
        ["a", "b"],
    ),
    (
        "hubspot.list_property_validations",
        {"object_type_id": "0-1"},
        _RES,
        "GET",
        "/crm/v3/property-validations/0-1",
        None,
        None,
        "validations",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_property_validation",
        {"object_type_id": "0-1", "property_name": "phone", "rule_type": "REGEX"},
        {"ruleType": "REGEX"},
        "GET",
        "/crm/v3/property-validations/0-1/phone/rule-type/REGEX",
        None,
        None,
        "validations",
        [{"ruleType": "REGEX"}],
    ),
    (
        "hubspot.update_property_validation",
        {
            "object_type_id": "0-1",
            "property_name": "firstname",
            "rule_type": "MAX_LENGTH",
            "rule_arguments": [50],
        },
        None,
        "PUT",
        "/crm/v3/property-validations/0-1/firstname/rule-type/MAX_LENGTH",
        {"ruleArguments": ["50"]},
        None,
        "rule_type",
        "MAX_LENGTH",
    ),
    # association limits + CRM limits
    (
        "hubspot.list_association_limits",
        {},
        _RES,
        "GET",
        "/crm/v4/associations/definitions/configurations/all",
        None,
        None,
        "limits",
        [{"id": "r1"}],
    ),
    (
        "hubspot.set_association_limits",
        {
            "from_object_type": "contacts",
            "to_object_type": "companies",
            "inputs": [
                {"category": "USER_DEFINED", "type_id": 9, "max_to_object_ids": 2}
            ],
        },
        _BATCH,
        "POST",
        "/crm/v4/associations/definitions/configurations/contacts/companies/batch/create",
        {"inputs": [{"category": "USER_DEFINED", "typeId": 9, "maxToObjectIds": 2}]},
        None,
        "limits",
        [{"id": "r1"}],
    ),
    (
        "hubspot.update_association_limits",
        {
            "from_object_type": "contacts",
            "to_object_type": "companies",
            "inputs": [
                {"category": "USER_DEFINED", "type_id": 9, "max_to_object_ids": 5}
            ],
        },
        _BATCH,
        "POST",
        "/crm/v4/associations/definitions/configurations/contacts/companies/batch/update",
        {"inputs": [{"category": "USER_DEFINED", "typeId": 9, "maxToObjectIds": 5}]},
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.delete_association_limits",
        {
            "from_object_type": "contacts",
            "to_object_type": "companies",
            "inputs": [{"category": "USER_DEFINED", "type_id": 9}],
        },
        None,
        "POST",
        "/crm/v4/associations/definitions/configurations/contacts/companies/batch/purge",
        {"inputs": [{"category": "USER_DEFINED", "typeId": 9}]},
        None,
        "count",
        1,
    ),
    (
        "hubspot.get_crm_limits",
        {"limit_type": "association_records", "from_object_type_id": "0-1"},
        {"results": []},
        "GET",
        "/crm/v3/limits/associations/records/0-1/to",
        None,
        None,
        "limits",
        {"results": []},
    ),
    (
        "hubspot.get_object_library_enablement",
        {"object_type_id": "0-421"},
        {"enablement": True},
        "GET",
        "/crm/v3/object-library/enablement/0-421",
        None,
        None,
        "enablement",
        {"enablement": True},
    ),
    # deal splits, tax rates, subscription lifecycle
    (
        "hubspot.batch_read_deal_splits",
        {"deal_ids": ["d1"]},
        _BATCH,
        "POST",
        "/crm/v3/objects/deals/splits/batch/read",
        {"inputs": [{"id": "d1"}]},
        None,
        "deal_splits",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_upsert_deal_splits",
        {
            "inputs": [
                {
                    "deal_id": "d1",
                    "splits": [
                        {"owner_id": 1, "percentage": 0.6},
                        {"owner_id": 2, "percentage": 0.4},
                    ],
                }
            ]
        },
        _BATCH,
        "POST",
        "/crm/v3/objects/deals/splits/batch/upsert",
        {
            "inputs": [
                {
                    "id": "d1",
                    "splits": [
                        {"ownerId": 1, "percentage": 0.6},
                        {"ownerId": 2, "percentage": 0.4},
                    ],
                }
            ]
        },
        None,
        "deal_splits",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_tax_rates",
        {"active": True},
        _PAGE,
        "GET",
        "/tax-rates/v1/tax-rates",
        None,
        {"active": "true"},
        "tax_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_tax_rate",
        {"tax_rate_id": "t1"},
        {"id": "t1"},
        "GET",
        "/tax-rates/v1/tax-rates/t1",
        None,
        None,
        "tax_rate",
        {"id": "t1"},
    ),
    (
        "hubspot.cancel_commerce_subscription",
        {"commerce_subscription_id": "s1"},
        {"status": "CANCELED"},
        "POST",
        "/payments-subscriptions/v1/subscriptions/crm/s1/cancel",
        None,
        None,
        "result",
        {"status": "CANCELED"},
    ),
    (
        "hubspot.pause_commerce_subscription",
        {"commerce_subscription_id": "s1", "pause_reason": "holiday"},
        {"status": "PAUSED"},
        "POST",
        "/payments-subscriptions/v1/subscriptions/crm/s1/pause",
        {"pauseReason": "holiday"},
        None,
        "result",
        {"status": "PAUSED"},
    ),
    (
        "hubspot.unpause_commerce_subscription",
        {"commerce_subscription_id": "s1", "proposed_next_billing_date": 1700},
        {"status": "ACTIVE"},
        "POST",
        "/payments-subscriptions/v1/subscriptions/crm/s1/unpause",
        {"proposedNextBillingDate": 1700},
        None,
        "result",
        {"status": "ACTIVE"},
    ),
    # workflows
    (
        "hubspot.create_workflow",
        {"workflow": {"type": "CONTACT_FLOW", "name": "W"}},
        {"id": "f1"},
        "POST",
        "/automation/v4/flows",
        {"type": "CONTACT_FLOW", "name": "W"},
        None,
        "workflow",
        {"id": "f1"},
    ),
    (
        "hubspot.update_workflow",
        {"workflow_id": "f1", "workflow": {"revisionId": "3", "name": "W2"}},
        {"id": "f1"},
        "PUT",
        "/automation/v4/flows/f1",
        {"revisionId": "3"},
        None,
        "workflow",
        {"id": "f1"},
    ),
    (
        "hubspot.batch_read_workflows",
        {"workflow_ids": ["f1"]},
        _BATCH,
        "POST",
        "/automation/v4/flows/batch/read",
        {"inputs": [{"flowId": "f1", "type": "FLOW_ID"}]},
        None,
        "workflows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_read_workflow_id_mappings",
        {"legacy_workflow_ids": ["123"]},
        _BATCH,
        "POST",
        "/automation/v4/workflow-id-mappings/batch/read",
        {"inputs": [{"workflowId": "123", "type": "WORKFLOW_ID"}]},
        None,
        "mappings",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_workflow_email_campaigns",
        {"workflow_id": "f1"},
        _PAGE,
        "GET",
        "/automation/v4/flows/email-campaigns",
        None,
        {"flowId": "f1"},
        "email_campaigns",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_workflow_performance",
        {"workflow_id": "f1", "bucket_type": "WEEK", "start": 1, "end": 2},
        _RES,
        "GET",
        "/automation/v4/flows/performance/f1",
        None,
        {"bucketType": "WEEK", "start": "1", "end": "2"},
        "performance",
        [{"id": "r1"}],
    ),
    # marketing email lifecycle
    (
        "hubspot.publish_marketing_email",
        {"email_id": "e1"},
        None,
        "POST",
        "/marketing/v3/emails/e1/publish",
        None,
        None,
        "published",
        True,
    ),
    (
        "hubspot.unpublish_marketing_email",
        {"email_id": "e1"},
        None,
        "POST",
        "/marketing/v3/emails/e1/unpublish",
        None,
        None,
        "unpublished",
        True,
    ),
    (
        "hubspot.get_marketing_email_draft",
        {"email_id": "e1"},
        {"id": "e1"},
        "GET",
        "/marketing/v3/emails/e1/draft",
        None,
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.update_marketing_email_draft",
        {"email_id": "e1", "changes": {"subject": "Hi"}},
        {"id": "e1"},
        "PATCH",
        "/marketing/v3/emails/e1/draft",
        {"subject": "Hi"},
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.reset_marketing_email_draft",
        {"email_id": "e1"},
        {"id": "e1"},
        "POST",
        "/marketing/v3/emails/e1/draft/reset",
        None,
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.list_marketing_email_revisions",
        {"email_id": "e1", "limit": 5},
        _PAGE,
        "GET",
        "/marketing/v3/emails/e1/revisions",
        None,
        {"limit": "5"},
        "revisions",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_marketing_email_revision",
        {"email_id": "e1", "revision_id": "v2"},
        {"id": "v2"},
        "GET",
        "/marketing/v3/emails/e1/revisions/v2",
        None,
        None,
        "revision",
        {"id": "v2"},
    ),
    (
        "hubspot.restore_marketing_email_revision",
        {"email_id": "e1", "revision_id": "v2"},
        {"id": "e1"},
        "POST",
        "/marketing/v3/emails/e1/revisions/v2/restore",
        None,
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.restore_marketing_email_revision_to_draft",
        {"email_id": "e1", "revision_id": "v2"},
        {"id": "e1"},
        "POST",
        "/marketing/v3/emails/e1/revisions/v2/restore-to-draft",
        None,
        None,
        "email",
        {"id": "e1"},
    ),
    (
        "hubspot.create_marketing_email_ab_variation",
        {"email_id": "e1", "variation_name": "B"},
        {"id": "e2"},
        "POST",
        "/marketing/v3/emails/ab-test/create-variation",
        {"contentId": "e1", "variationName": "B"},
        None,
        "email",
        {"id": "e2"},
    ),
    (
        "hubspot.get_marketing_email_ab_variation",
        {"email_id": "e1"},
        {"id": "e2"},
        "GET",
        "/marketing/v3/emails/e1/ab-test/get-variation",
        None,
        None,
        "email",
        {"id": "e2"},
    ),
    (
        "hubspot.get_marketing_email_statistics",
        {
            "start_timestamp": "2026-01-01T00:00:00Z",
            "end_timestamp": "2026-02-01T00:00:00Z",
            "email_ids": [1],
        },
        {"aggregate": {}},
        "GET",
        "/marketing/v3/emails/statistics/list",
        None,
        {"startTimestamp": "2026-01-01T00:00:00Z", "emailIds": ["1"]},
        "statistics",
        {"aggregate": {}},
    ),
    (
        "hubspot.get_marketing_email_histogram",
        {"start_timestamp": "a", "end_timestamp": "b", "interval": "DAY"},
        _RES,
        "GET",
        "/marketing/v3/emails/statistics/histogram",
        None,
        {"interval": "DAY"},
        "histogram",
        [{"id": "r1"}],
    ),
    (
        "hubspot.send_marketing_email",
        {"email_id": 5, "to": "a@x.com", "send_id": "k1"},
        {"status": "PENDING"},
        "POST",
        "/marketing/v4/email/single-send",
        {"emailId": 5, "message": {"to": "a@x.com", "sendId": "k1"}},
        None,
        "send",
        {"status": "PENDING"},
    ),
    # campaigns
    (
        "hubspot.batch_read_campaigns",
        {"campaign_ids": ["c1"], "properties": ["hs_name"]},
        _BATCH,
        "POST",
        "/marketing/v3/campaigns/batch/read",
        {"inputs": [{"id": "c1"}]},
        {"properties": "hs_name"},
        "campaigns",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_create_campaigns",
        {"inputs": [{"properties": {"hs_name": "A"}}]},
        _BATCH,
        "POST",
        "/marketing/v3/campaigns/batch/create",
        {"inputs": [{"properties": {"hs_name": "A"}}]},
        None,
        "campaigns",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_update_campaigns",
        {"inputs": [{"id": "c1", "properties": {"hs_name": "B"}}]},
        _BATCH,
        "POST",
        "/marketing/v3/campaigns/batch/update",
        {"inputs": [{"id": "c1", "properties": {"hs_name": "B"}}]},
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.batch_archive_campaigns",
        {"campaign_ids": ["c1"]},
        None,
        "POST",
        "/marketing/v3/campaigns/batch/archive",
        {"inputs": [{"id": "c1"}]},
        None,
        "ids",
        ["c1"],
    ),
    (
        "hubspot.list_campaign_assets",
        {"campaign_id": "c1", "asset_type": "FORM", "start_date": "2026-01-01"},
        _PAGE,
        "GET",
        f"{_CAMP}/assets/FORM",
        None,
        {"startDate": "2026-01-01"},
        "assets",
        [{"id": "r1"}],
    ),
    (
        "hubspot.add_campaign_asset",
        {"campaign_id": "c1", "asset_type": "FORM", "asset_id": "f9"},
        None,
        "PUT",
        f"{_CAMP}/assets/FORM/f9",
        None,
        None,
        "added",
        True,
    ),
    (
        "hubspot.remove_campaign_asset",
        {"campaign_id": "c1", "asset_type": "FORM", "asset_id": "f9"},
        None,
        "DELETE",
        f"{_CAMP}/assets/FORM/f9",
        None,
        None,
        "removed",
        True,
    ),
    (
        "hubspot.get_campaign_budget",
        {"campaign_id": "c1"},
        {"budgetTotal": 10},
        "GET",
        f"{_CAMP}/budget/totals",
        None,
        None,
        "budget",
        {"budgetTotal": 10},
    ),
    (
        "hubspot.create_campaign_budget_item",
        {"campaign_id": "c1", "name": "Ads", "amount": 100, "order": 1},
        {"id": "b1"},
        "POST",
        f"{_CAMP}/budget",
        {"name": "Ads", "amount": 100.0, "order": 1},
        None,
        "budget_item",
        {"id": "b1"},
    ),
    (
        "hubspot.get_campaign_budget_item",
        {"campaign_id": "c1", "budget_item_id": "b1"},
        {"id": "b1"},
        "GET",
        f"{_CAMP}/budget/b1",
        None,
        None,
        "budget_item",
        {"id": "b1"},
    ),
    (
        "hubspot.update_campaign_budget_item",
        {"campaign_id": "c1", "budget_item_id": "b1", "name": "Ads", "amount": 5},
        {"id": "b1"},
        "PUT",
        f"{_CAMP}/budget/b1",
        {"amount": 5.0, "order": 0},
        None,
        "budget_item",
        {"id": "b1"},
    ),
    (
        "hubspot.delete_campaign_budget_item",
        {"campaign_id": "c1", "budget_item_id": "b1"},
        None,
        "DELETE",
        f"{_CAMP}/budget/b1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.create_campaign_spend_item",
        {"campaign_id": "c1", "name": "Ads", "amount": 7, "description": "Q1"},
        {"id": "s1"},
        "POST",
        f"{_CAMP}/spend",
        {"name": "Ads", "amount": 7.0, "description": "Q1"},
        None,
        "spend_item",
        {"id": "s1"},
    ),
    (
        "hubspot.get_campaign_spend_item",
        {"campaign_id": "c1", "spend_item_id": "s1"},
        {"id": "s1"},
        "GET",
        f"{_CAMP}/spend/s1",
        None,
        None,
        "spend_item",
        {"id": "s1"},
    ),
    (
        "hubspot.update_campaign_spend_item",
        {"campaign_id": "c1", "spend_item_id": "s1", "name": "Ads", "amount": 8},
        {"id": "s1"},
        "PUT",
        f"{_CAMP}/spend/s1",
        {"amount": 8.0},
        None,
        "spend_item",
        {"id": "s1"},
    ),
    (
        "hubspot.delete_campaign_spend_item",
        {"campaign_id": "c1", "spend_item_id": "s1"},
        None,
        "DELETE",
        f"{_CAMP}/spend/s1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.get_campaign_metrics",
        {"campaign_id": "c1", "end_date": "2026-02-01"},
        {"sessions": 3},
        "GET",
        f"{_CAMP}/reports/metrics",
        None,
        {"endDate": "2026-02-01"},
        "metrics",
        {"sessions": 3},
    ),
    (
        "hubspot.get_campaign_revenue",
        {"campaign_id": "c1", "attribution_model": "U_SHAPED"},
        {"revenueAmount": 9},
        "GET",
        f"{_CAMP}/reports/revenue",
        None,
        {"attributionModel": "U_SHAPED"},
        "revenue",
        {"revenueAmount": 9},
    ),
    (
        "hubspot.list_campaign_contacts",
        {"campaign_id": "c1", "contact_type": "influencedContacts"},
        _PAGE,
        "GET",
        f"{_CAMP}/reports/contacts/influencedContacts",
        None,
        None,
        "contacts",
        [{"id": "r1"}],
    ),
    # marketing events
    (
        "hubspot.list_marketing_events",
        {"limit": 3},
        _PAGE,
        "GET",
        _MEV,
        None,
        {"limit": "3"},
        "marketing_events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_marketing_event",
        {"marketing_event_id": "m1"},
        {"objectId": "m1"},
        "GET",
        f"{_MEV}/m1",
        None,
        None,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.create_marketing_event",
        {
            "event_name": "Webinar",
            "event_organizer": "Acme",
            "external_account_id": "a1",
            "external_event_id": "x1",
            "custom_properties": {"room": "1"},
        },
        {"objectId": "m1"},
        "POST",
        f"{_MEV}/events",
        {
            "eventName": "Webinar",
            "externalEventId": "x1",
            "customProperties": [{"name": "room", "value": "1"}],
        },
        None,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.update_marketing_event",
        {"marketing_event_id": "m1", "event_name": "New"},
        {"objectId": "m1"},
        "PATCH",
        f"{_MEV}/m1",
        {"eventName": "New", "customProperties": []},
        None,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.delete_marketing_event",
        {"marketing_event_id": "m1"},
        None,
        "DELETE",
        f"{_MEV}/m1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.search_marketing_events",
        {"query": "x1"},
        _RES,
        "GET",
        f"{_MEV}/events/search",
        None,
        {"q": "x1"},
        "marketing_events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_marketing_events_by_external_id",
        {"external_event_id": "x1"},
        _RES,
        "GET",
        f"{_MEV}/x1/identifiers",
        None,
        None,
        "marketing_events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.cancel_marketing_event",
        {"external_event_id": "x1", "external_account_id": "a1"},
        {"eventCancelled": True},
        "POST",
        f"{_MEV}/events/x1/cancel",
        None,
        {"externalAccountId": "a1"},
        "marketing_event",
        {"eventCancelled": True},
    ),
    (
        "hubspot.complete_marketing_event",
        {
            "external_event_id": "x1",
            "external_account_id": "a1",
            "start_date_time": "s",
            "end_date_time": "e",
        },
        {"eventCompleted": True},
        "POST",
        f"{_MEV}/events/x1/complete",
        {"startDateTime": "s", "endDateTime": "e"},
        {"externalAccountId": "a1"},
        "marketing_event",
        {"eventCompleted": True},
    ),
    (
        "hubspot.record_marketing_event_attendance",
        {"marketing_event_id": "m1", "state": "attend", "contact_ids": ["7"]},
        _BATCH,
        "POST",
        f"{_MEV}/m1/attendance/attend/create",
        {"inputs": [{"vid": 7}]},
        None,
        "attendees",
        [{"id": "r1"}],
    ),
    (
        "hubspot.record_marketing_event_attendance_by_email",
        {
            "marketing_event_id": "m1",
            "state": "register",
            "emails": ["a@x.com"],
            "interaction_date_time": 5,
        },
        _BATCH,
        "POST",
        f"{_MEV}/m1/attendance/register/email-create",
        {"inputs": [{"email": "a@x.com", "interactionDateTime": 5}]},
        None,
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.get_marketing_event_participation",
        {"marketing_event_id": "m1"},
        {"attended": 4},
        "GET",
        f"{_MEV}/participations/m1",
        None,
        None,
        "participation",
        {"attended": 4},
    ),
    (
        "hubspot.list_marketing_event_participations",
        {"marketing_event_id": "m1", "state": "ATTENDED"},
        _PAGE,
        "GET",
        f"{_MEV}/participations/m1/breakdown",
        None,
        {"state": "ATTENDED"},
        "participations",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_contact_event_participations",
        {"contact_identifier": "a@x.com"},
        _PAGE,
        "GET",
        f"{_MEV}/participations/contacts/a%40x.com/breakdown",
        None,
        None,
        "participations",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_marketing_event_lists",
        {"marketing_event_id": "m1"},
        _RES,
        "GET",
        f"{_MEV}/associations/m1/lists",
        None,
        None,
        "lists",
        [{"id": "r1"}],
    ),
    (
        "hubspot.add_marketing_event_list",
        {"marketing_event_id": "m1", "list_id": "l1"},
        None,
        "PUT",
        f"{_MEV}/associations/m1/lists/l1",
        None,
        None,
        "added",
        True,
    ),
    (
        "hubspot.remove_marketing_event_list",
        {"marketing_event_id": "m1", "list_id": "l1"},
        None,
        "DELETE",
        f"{_MEV}/associations/m1/lists/l1",
        None,
        None,
        "removed",
        True,
    ),
    # SMTP tokens
    (
        "hubspot.list_smtp_tokens",
        {"campaign_name": "c"},
        {"results": [{"id": "t1", "password": "p"}]},
        "GET",
        _SMTP,
        None,
        {"campaignName": "c"},
        "tokens",
        [{"id": "t1"}],
    ),
    (
        "hubspot.get_smtp_token",
        {"token_id": "t1"},
        {"id": "t1", "password": "p"},
        "GET",
        f"{_SMTP}/t1",
        None,
        None,
        "token",
        {"id": "t1"},
    ),
    (
        "hubspot.create_smtp_token",
        {"campaign_name": "c", "create_contact": True},
        {"id": "t1", "password": "secret"},
        "POST",
        _SMTP,
        {"campaignName": "c", "createContact": True},
        None,
        "token",
        {"id": "t1"},
    ),
    (
        "hubspot.delete_smtp_token",
        {"token_id": "t1"},
        None,
        "DELETE",
        f"{_SMTP}/t1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.reset_smtp_token_password",
        {"token_id": "t1"},
        {"id": "t1", "password": "new"},
        "POST",
        f"{_SMTP}/t1/password-reset",
        None,
        None,
        "token",
        {"id": "t1"},
    ),
    # communication preferences v4
    (
        "hubspot.list_subscription_definitions",
        {"business_unit_id": 0, "include_translations": True},
        _RES,
        "GET",
        f"{_PREFS}/definitions",
        None,
        {"businessUnitId": "0", "includeTranslations": "true"},
        "definitions",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_subscription_statuses",
        {"subscriber": "a@x.com"},
        _RES,
        "GET",
        f"{_PREFS}/statuses/a%40x.com",
        None,
        {"channel": "EMAIL"},
        "statuses",
        [{"id": "r1"}],
    ),
    (
        "hubspot.set_subscription_status",
        {
            "subscriber": "a@x.com",
            "subscription_id": 9,
            "status_state": "UNSUBSCRIBED",
            "legal_basis": "NON_GDPR",
        },
        {"statusState": "UNSUBSCRIBED"},
        "POST",
        f"{_PREFS}/statuses/a%40x.com",
        {
            "channel": "EMAIL",
            "subscriptionId": 9,
            "statusState": "UNSUBSCRIBED",
            "legalBasis": "NON_GDPR",
        },
        None,
        "status",
        {"statusState": "UNSUBSCRIBED"},
    ),
    (
        "hubspot.batch_get_subscription_statuses",
        {"subscribers": ["a@x.com"]},
        _BATCH,
        "POST",
        f"{_PREFS}/statuses/batch/read",
        {"inputs": ["a@x.com"]},
        {"channel": "EMAIL"},
        "statuses",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_set_subscription_statuses",
        {
            "inputs": [
                {
                    "subscriber": "a@x.com",
                    "subscription_id": 9,
                    "status_state": "SUBSCRIBED",
                }
            ]
        },
        _BATCH,
        "POST",
        f"{_PREFS}/statuses/batch/write",
        {
            "inputs": [
                {
                    "subscriberIdString": "a@x.com",
                    "subscriptionId": 9,
                    "statusState": "SUBSCRIBED",
                    "channel": "EMAIL",
                }
            ]
        },
        None,
        "statuses",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_unsubscribe_all_status",
        {"subscriber": "a@x.com", "verbose": True},
        {"wideStatus": "UNSUBSCRIBED"},
        "GET",
        f"{_PREFS}/statuses/a%40x.com/unsubscribe-all",
        None,
        {"channel": "EMAIL", "verbose": "true"},
        "status",
        {"wideStatus": "UNSUBSCRIBED"},
    ),
    (
        "hubspot.unsubscribe_from_all",
        {"subscriber": "a@x.com"},
        {"results": []},
        "POST",
        f"{_PREFS}/statuses/a%40x.com/unsubscribe-all",
        None,
        {"channel": "EMAIL"},
        "status",
        {"results": []},
    ),
    (
        "hubspot.batch_get_unsubscribe_all_statuses",
        {"subscribers": ["a@x.com"], "business_unit_id": 3},
        _BATCH,
        "POST",
        f"{_PREFS}/statuses/batch/unsubscribe-all/read",
        {"inputs": ["a@x.com"]},
        {"channel": "EMAIL", "businessUnitId": "3"},
        "statuses",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_unsubscribe_from_all",
        {"subscribers": ["a@x.com", "b@x.com"]},
        _BATCH,
        "POST",
        f"{_PREFS}/statuses/batch/unsubscribe-all",
        {"inputs": ["a@x.com", "b@x.com"]},
        {"channel": "EMAIL"},
        "status",
        "COMPLETE",
    ),
    (
        "hubspot.get_subscription_links",
        {"subscriber": "a@x.com", "subscription_id": 9},
        {"preferencesLink": "https://x"},
        "POST",
        f"{_PREFS}/links/generate",
        {"subscriberIdString": "a@x.com", "subscriptionId": 9},
        {"channel": "EMAIL"},
        "links",
        {"preferencesLink": "https://x"},
    ),
    # files
    (
        "hubspot.update_file",
        {"file_id": "f1", "name": "new.pdf", "access": "PRIVATE"},
        {"id": "f1"},
        "PATCH",
        "/files/v3/files/f1",
        {"name": "new.pdf", "access": "PRIVATE"},
        None,
        "file",
        {"id": "f1"},
    ),
    (
        "hubspot.gdpr_delete_file",
        {"file_id": "f1"},
        None,
        "DELETE",
        "/files/v3/files/f1/gdpr-delete",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.get_file_folder",
        {"folder_id": "d1"},
        {"id": "d1"},
        "GET",
        "/files/v3/folders/d1",
        None,
        None,
        "folder",
        {"id": "d1"},
    ),
    (
        "hubspot.update_file_folder",
        {"folder_id": "d1", "parent_folder_id": "4"},
        {"id": "d1"},
        "PATCH",
        "/files/v3/folders/d1",
        {"parentFolderId": 4},
        None,
        "folder",
        {"id": "d1"},
    ),
    # behavioral events
    (
        "hubspot.send_behavioral_event",
        {
            "event_name": "pe1_clicked",
            "email": "a@x.com",
            "properties": {"k": "v"},
            "uuid": "u1",
        },
        None,
        "POST",
        "/events/v3/send",
        {"eventName": "pe1_clicked", "email": "a@x.com", "uuid": "u1"},
        None,
        "sent",
        True,
    ),
    (
        "hubspot.batch_send_behavioral_events",
        {"inputs": [{"event_name": "pe1_x", "object_id": "7"}]},
        None,
        "POST",
        "/events/v3/send/batch",
        {"inputs": [{"eventName": "pe1_x", "objectId": "7", "properties": {}}]},
        None,
        "count",
        1,
    ),
    (
        "hubspot.list_event_occurrences",
        {"object_type": "contact", "object_id": "7", "event_type": "e_visited_page"},
        _PAGE,
        "GET",
        "/events/v3/events",
        None,
        {"objectType": "contact", "objectId": "7", "eventType": "e_visited_page"},
        "events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_event_types",
        {},
        {"eventTypes": ["e_visited_page"]},
        "GET",
        "/events/v3/events/event-types",
        None,
        None,
        "event_types",
        ["e_visited_page"],
    ),
    (
        "hubspot.list_event_definitions",
        {"search": "click", "include_properties": True},
        _PAGE,
        "GET",
        "/events/v3/event-definitions",
        None,
        {"searchString": "click", "includeProperties": "true"},
        "event_definitions",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_event_definition",
        {"event_name": "clicked"},
        {"name": "clicked"},
        "GET",
        "/events/v3/event-definitions/clicked",
        None,
        None,
        "event_definition",
        {"name": "clicked"},
    ),
    (
        "hubspot.create_event_definition",
        {"label": "Clicked", "name": "clicked", "primary_object": "CONTACT"},
        {"name": "clicked"},
        "POST",
        "/events/v3/event-definitions",
        {
            "label": "Clicked",
            "name": "clicked",
            "primaryObject": "CONTACT",
            "includeDefaultProperties": True,
            "propertyDefinitions": [],
        },
        None,
        "event_definition",
        {"name": "clicked"},
    ),
    (
        "hubspot.update_event_definition",
        {"event_name": "clicked", "changes": {"label": "Click"}},
        {"name": "clicked"},
        "PATCH",
        "/events/v3/event-definitions/clicked",
        {"label": "Click"},
        None,
        "event_definition",
        {"name": "clicked"},
    ),
    (
        "hubspot.delete_event_definition",
        {"event_name": "clicked"},
        None,
        "DELETE",
        "/events/v3/event-definitions/clicked",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.create_event_definition_property",
        {"event_name": "clicked", "label": "Button", "type": "string"},
        {"name": "button"},
        "POST",
        "/events/v3/event-definitions/clicked/property",
        {"label": "Button", "type": "string"},
        None,
        "property",
        {"name": "button"},
    ),
    (
        "hubspot.update_event_definition_property",
        {"event_name": "clicked", "property_name": "button", "label": "Btn"},
        {"name": "button"},
        "PATCH",
        "/events/v3/event-definitions/clicked/property/button",
        {"label": "Btn"},
        None,
        "property",
        {"name": "button"},
    ),
    (
        "hubspot.delete_event_definition_property",
        {"event_name": "clicked", "property_name": "button"},
        None,
        "DELETE",
        "/events/v3/event-definitions/clicked/property/button",
        None,
        None,
        "deleted",
        True,
    ),
    # currencies
    (
        "hubspot.get_company_currency",
        {},
        {"currencyCode": "USD"},
        "GET",
        f"{_CUR}/company-currency",
        None,
        None,
        "currency",
        {"currencyCode": "USD"},
    ),
    (
        "hubspot.set_company_currency",
        {"currency_code": "eur"},
        {"currencyCode": "EUR"},
        "PUT",
        f"{_CUR}/company-currency",
        {"currencyCode": "EUR"},
        None,
        "currency",
        {"currencyCode": "EUR"},
    ),
    (
        "hubspot.list_currency_codes",
        {},
        {"results": [{"currencyCode": "USD"}]},
        "GET",
        f"{_CUR}/codes",
        None,
        None,
        "codes",
        [{"currencyCode": "USD"}],
    ),
    (
        "hubspot.list_exchange_rates",
        {"from_currency_code": "EUR"},
        _PAGE,
        "GET",
        f"{_CUR}/exchange-rates",
        None,
        {"fromCurrencyCode": "EUR"},
        "exchange_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_current_exchange_rates",
        {},
        _RES,
        "GET",
        f"{_CUR}/exchange-rates/current",
        None,
        None,
        "exchange_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_exchange_rate",
        {"exchange_rate_id": "x1"},
        {"id": "x1"},
        "GET",
        f"{_CUR}/exchange-rates/x1",
        None,
        None,
        "exchange_rate",
        {"id": "x1"},
    ),
    (
        "hubspot.create_exchange_rate",
        {"from_currency_code": "EUR", "conversion_rate": 1.1},
        {"id": "x1"},
        "POST",
        f"{_CUR}/exchange-rates",
        {"fromCurrencyCode": "EUR", "conversionRate": 1.1},
        None,
        "exchange_rate",
        {"id": "x1"},
    ),
    (
        "hubspot.update_exchange_rate",
        {"exchange_rate_id": "x1", "conversion_rate": 1.2},
        {"id": "x1"},
        "PATCH",
        f"{_CUR}/exchange-rates/x1",
        {"conversionRate": 1.2},
        None,
        "exchange_rate",
        {"id": "x1"},
    ),
    (
        "hubspot.batch_read_exchange_rates",
        {"exchange_rate_ids": ["x1"]},
        _BATCH,
        "POST",
        f"{_CUR}/exchange-rates/batch/read",
        {"inputs": [{"id": "x1"}]},
        None,
        "exchange_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_create_exchange_rates",
        {"inputs": [{"from_currency_code": "GBP", "conversion_rate": 1.3}]},
        _BATCH,
        "POST",
        f"{_CUR}/exchange-rates/batch/create",
        {"inputs": [{"fromCurrencyCode": "GBP", "conversionRate": 1.3}]},
        None,
        "exchange_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_update_exchange_rates",
        {"inputs": [{"exchange_rate_id": "x1", "conversion_rate": 1.4}]},
        _BATCH,
        "POST",
        f"{_CUR}/exchange-rates/batch/update",
        {"inputs": [{"id": "x1", "conversionRate": 1.4}]},
        None,
        "exchange_rates",
        [{"id": "r1"}],
    ),
    (
        "hubspot.set_currency_pair_visibility",
        {"from_currency_code": "EUR", "to_currency_code": "USD", "visible": False},
        None,
        "POST",
        f"{_CUR}/exchange-rates/update-visibility",
        {"fromCurrencyCode": "EUR", "toCurrencyCode": "USD", "visibleInUI": False},
        None,
        "updated",
        True,
    ),
    (
        "hubspot.add_central_fx_currency",
        {"currency_code": "JPY"},
        {"currencyCode": "JPY"},
        "POST",
        f"{_CUR}/central-fx-rates/add-currency",
        {"currencyCode": "JPY"},
        None,
        "currency",
        {"currencyCode": "JPY"},
    ),
    (
        "hubspot.get_central_fx_info",
        {},
        {"enabled": True},
        "GET",
        f"{_CUR}/central-fx-rates/information",
        None,
        None,
        "info",
        {"enabled": True},
    ),
    (
        "hubspot.list_central_fx_unsupported_currencies",
        {},
        {"results": ["XXX"]},
        "GET",
        f"{_CUR}/central-fx-rates/unsupported-currencies",
        None,
        None,
        "codes",
        ["XXX"],
    ),
    # account activity
    (
        "hubspot.list_audit_logs",
        {"acting_user_ids": ["u1", "u2"], "occurred_after": "2026-01-01T00:00:00Z"},
        _PAGE,
        "GET",
        "/account-info/v3/activity/audit-logs",
        None,
        {"actingUserId": "u1,u2", "occurredAfter": "2026-01-01T00:00:00Z"},
        "audit_logs",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_login_activity",
        {"user_id": "u1"},
        _PAGE,
        "GET",
        "/account-info/v3/activity/login",
        None,
        {"userId": "u1"},
        "logins",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_security_activity",
        {"from_timestamp": 1},
        _PAGE,
        "GET",
        "/account-info/v3/activity/security",
        None,
        {"fromTimestamp": "1"},
        "security_events",
        [{"id": "r1"}],
    ),
]

_PAGE_FEATURES = {
    "write",
    "language",
    "draft",
    "revisions",
    "restore",
    "restore_to_draft",
    "clone",
    "schedule",
    "ab_test",
}
_CMS = [
    (
        "blog_posts",
        "blog_post",
        "post",
        "/cms/v3/blogs/posts",
        _PAGE_FEATURES - {"ab_test"},
    ),
    (
        "blog_authors",
        "blog_author",
        "author",
        "/cms/v3/blogs/authors",
        {"write", "language"},
    ),
    ("blog_tags", "blog_tag", "tag", "/cms/v3/blogs/tags", {"write", "language"}),
    ("site_pages", "site_page", "page", "/cms/v3/pages/site-pages", _PAGE_FEATURES),
    (
        "landing_pages",
        "landing_page",
        "page",
        "/cms/v3/pages/landing-pages",
        _PAGE_FEATURES,
    ),
    (
        "landing_page_folders",
        "landing_page_folder",
        "folder",
        "/cms/v3/pages/landing-pages/folders",
        {"write", "revisions", "restore"},
    ),
    ("blogs", "blog", "", "/cms/v3/blog-settings/settings", {"language", "revisions"}),
]
_VARIATION_EXTRA = {
    "blog_author": ({"author": {"fullName": "A"}}, {"blogAuthor": {"fullName": "A"}}),
    "blog_tag": ({"name": "T"}, {"name": "T"}),
    "blog": ({"slug": "fr-blog"}, {"slug": "fr-blog"}),
}
for _noun, _one, _body, _base, _feat in _CMS:
    _idf = f"{_one}_id"
    _id = {_idf: "c1"}
    _obj = f"{_base}/c1"
    _ml = f"{_base}/multi-language"
    ROUTES += [
        (
            f"hubspot.list_{_noun}",
            {
                "limit": 5,
                "sort": "-updatedAt",
                "archived": False,
                "properties": ["name"],
            },
            _PAGE,
            "GET",
            _base,
            None,
            {
                "limit": "5",
                "sort": "-updatedAt",
                "archived": "false",
                "property": "name",
            },
            _noun,
            [{"id": "r1"}],
        ),
        (
            f"hubspot.get_{_one}",
            {**_id, "properties": ["name", "slug"]},
            {"id": "c1"},
            "GET",
            _obj,
            None,
            {"property": "name,slug"},
            _one,
            {"id": "c1"},
        ),
    ]
    if "write" in _feat:
        ROUTES += [
            (
                f"hubspot.create_{_one}",
                {_body: {"name": "N"}},
                {"id": "c1"},
                "POST",
                _base,
                {"name": "N"},
                None,
                _one,
                {"id": "c1"},
            ),
            (
                f"hubspot.update_{_one}",
                {**_id, "changes": {"name": "M"}},
                {"id": "c1"},
                "PATCH",
                _obj,
                {"name": "M"},
                None,
                _one,
                {"id": "c1"},
            ),
            (
                f"hubspot.delete_{_one}",
                _id,
                None,
                "DELETE",
                _obj,
                None,
                None,
                "deleted",
                True,
            ),
            (
                f"hubspot.batch_read_{_noun}",
                {"ids": ["c1", "c2"], "archived": True},
                _BATCH,
                "POST",
                f"{_base}/batch/read",
                {"inputs": ["c1", "c2"]},
                {"archived": "true"},
                _noun,
                [{"id": "r1"}],
            ),
            (
                f"hubspot.batch_create_{_noun}",
                {"inputs": [{"name": "N"}]},
                _BATCH,
                "POST",
                f"{_base}/batch/create",
                {"inputs": [{"name": "N"}]},
                None,
                _noun,
                [{"id": "r1"}],
            ),
            (
                f"hubspot.batch_update_{_noun}",
                {"inputs": [{"id": "c1", "name": "M"}]},
                _BATCH,
                "POST",
                f"{_base}/batch/update",
                {"inputs": [{"id": "c1", "name": "M"}]},
                None,
                _noun,
                [{"id": "r1"}],
            ),
            (
                f"hubspot.batch_archive_{_noun}",
                {"ids": ["c1"]},
                None,
                "POST",
                f"{_base}/batch/archive",
                {"inputs": ["c1"]},
                None,
                "ids",
                ["c1"],
            ),
        ]
    if "language" in _feat:
        _vparams, _vbody = _VARIATION_EXTRA.get(_one, ({}, {}))
        ROUTES += [
            (
                f"hubspot.attach_{_one}_to_language_group",
                {**_id, "primary_id": "p1", "language": "fr", "primary_language": "en"},
                {},
                "POST",
                f"{_ml}/attach-to-lang-group",
                {
                    "id": "c1",
                    "primaryId": "p1",
                    "language": "fr",
                    "primaryLanguage": "en",
                },
                None,
                "result",
                {},
            ),
            (
                f"hubspot.detach_{_one}_from_language_group",
                _id,
                {},
                "POST",
                f"{_ml}/detach-from-lang-group",
                {"id": "c1"},
                None,
                "result",
                {},
            ),
            (
                f"hubspot.set_{_one}_primary_language",
                _id,
                {},
                "PUT",
                f"{_ml}/set-new-lang-primary",
                {"id": "c1"},
                None,
                "result",
                {},
            ),
            (
                f"hubspot.create_{_one}_language_variation",
                {**_id, **_vparams, "language": "de", "use_published": True},
                {"id": "c9"},
                "POST",
                f"{_ml}/create-language-variation",
                {"id": "c1", "language": "de", "usePublished": True, **_vbody},
                None,
                _one,
                {"id": "c9"},
            ),
            (
                f"hubspot.update_{_one}_languages",
                {"primary_id": "p1", "languages": {"c1": "fr", "p1": "en"}},
                {},
                "POST",
                f"{_ml}/update-languages",
                {"primaryId": "p1", "languages": {"c1": "fr", "p1": "en"}},
                None,
                "result",
                {},
            ),
        ]
    if "draft" in _feat:
        ROUTES += [
            (
                f"hubspot.get_{_one}_draft",
                _id,
                {"id": "c1"},
                "GET",
                f"{_obj}/draft",
                None,
                None,
                _one,
                {"id": "c1"},
            ),
            (
                f"hubspot.update_{_one}_draft",
                {**_id, "changes": {"name": "D"}},
                {"id": "c1"},
                "PATCH",
                f"{_obj}/draft",
                {"name": "D"},
                None,
                _one,
                {"id": "c1"},
            ),
            (
                f"hubspot.publish_{_one}_draft",
                _id,
                None,
                "POST",
                f"{_obj}/draft/push-live",
                None,
                None,
                "published",
                True,
            ),
            (
                f"hubspot.reset_{_one}_draft",
                _id,
                None,
                "POST",
                f"{_obj}/draft/reset",
                None,
                None,
                "reset",
                True,
            ),
        ]
    if "revisions" in _feat:
        ROUTES += [
            (
                f"hubspot.list_{_one}_revisions",
                {**_id, "limit": 3, "before": "b1"},
                _PAGE,
                "GET",
                f"{_obj}/revisions",
                None,
                {"limit": "3", "before": "b1"},
                "revisions",
                [{"id": "r1"}],
            ),
            (
                f"hubspot.get_{_one}_revision",
                {**_id, "revision_id": "v2"},
                {"id": "v2"},
                "GET",
                f"{_obj}/revisions/v2",
                None,
                None,
                "revision",
                {"id": "v2"},
            ),
        ]
    if "restore" in _feat:
        ROUTES.append(
            (
                f"hubspot.restore_{_one}_revision",
                {**_id, "revision_id": "v2"},
                {"id": "c1"},
                "POST",
                f"{_obj}/revisions/v2/restore",
                None,
                None,
                _one,
                {"id": "c1"},
            )
        )
    if "restore_to_draft" in _feat:
        ROUTES.append(
            (
                f"hubspot.restore_{_one}_revision_to_draft",
                {**_id, "revision_id": "v2"},
                {"id": "c1"},
                "POST",
                f"{_obj}/revisions/v2/restore-to-draft",
                None,
                None,
                _one,
                {"id": "c1"},
            )
        )
    if "clone" in _feat:
        ROUTES.append(
            (
                f"hubspot.clone_{_one}",
                {**_id, "clone_name": "Copy"},
                {"id": "c2"},
                "POST",
                f"{_base}/clone",
                {"id": "c1", "cloneName": "Copy"},
                None,
                _one,
                {"id": "c2"},
            )
        )
    if "schedule" in _feat:
        ROUTES.append(
            (
                f"hubspot.schedule_{_one}",
                {**_id, "publish_date": "2026-11-01T09:00:00Z"},
                None,
                "POST",
                f"{_base}/schedule",
                {"id": "c1", "publishDate": "2026-11-01T09:00:00Z"},
                None,
                "scheduled",
                True,
            )
        )
    if "ab_test" in _feat:
        ROUTES += [
            (
                f"hubspot.create_{_one}_ab_variation",
                {**_id, "variation_name": "B"},
                {"id": "c3"},
                "POST",
                f"{_base}/ab-test/create-variation",
                {"contentId": "c1", "variationName": "B"},
                None,
                _one,
                {"id": "c3"},
            ),
            (
                f"hubspot.end_{_one}_ab_test",
                {"ab_test_id": "t1", "winner_id": "c3"},
                {},
                "POST",
                f"{_base}/ab-test/end",
                {"abTestId": "t1", "winnerId": "c3"},
                None,
                "result",
                {},
            ),
            (
                f"hubspot.rerun_{_one}_ab_test",
                {"ab_test_id": "t1", "variation_id": "c3"},
                {},
                "POST",
                f"{_base}/ab-test/rerun",
                {"abTestId": "t1", "variationId": "c3"},
                None,
                "result",
                {},
            ),
        ]

_HDB = "/cms/v3/hubdb/tables"
_ROWS = {"results": [{"id": "r1"}], "total": 1, "paging": {"next": {"after": "n2"}}}
ROUTES += [
    (
        "hubspot.list_hubdb_tables",
        {"limit": 10, "content_type": "SITE_PAGE"},
        _PAGE,
        "GET",
        _HDB,
        None,
        {"limit": "10", "contentType": "SITE_PAGE"},
        "tables",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_hubdb_table",
        {"table": "events", "draft": True, "include_foreign_ids": True},
        {"id": "7"},
        "GET",
        f"{_HDB}/events/draft",
        None,
        {"includeForeignIds": "true"},
        "table",
        {"id": "7"},
    ),
    (
        "hubspot.create_hubdb_table",
        {"definition": {"name": "events", "label": "Events", "columns": []}},
        {"id": "7"},
        "POST",
        _HDB,
        {"name": "events", "label": "Events"},
        None,
        "table",
        {"id": "7"},
    ),
    (
        "hubspot.update_hubdb_table",
        {"table": "7", "changes": {"label": "Talks"}},
        {"id": "7"},
        "PATCH",
        f"{_HDB}/7/draft",
        {"label": "Talks"},
        None,
        "table",
        {"id": "7"},
    ),
    (
        "hubspot.delete_hubdb_table",
        {"table": "7"},
        None,
        "DELETE",
        f"{_HDB}/7",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.clone_hubdb_table",
        {"table": "7", "new_name": "events_2", "copy_rows": True},
        {"id": "8"},
        "POST",
        f"{_HDB}/7/draft/clone",
        {"newName": "events_2", "copyRows": True, "isHubspotDefined": False},
        None,
        "table",
        {"id": "8"},
    ),
    (
        "hubspot.publish_hubdb_table",
        {"table": "7"},
        {"id": "7", "published": True},
        "POST",
        f"{_HDB}/7/draft/publish",
        None,
        None,
        "table",
        {"id": "7", "published": True},
    ),
    (
        "hubspot.reset_hubdb_table_draft",
        {"table": "7", "include_foreign_ids": False},
        {"id": "7"},
        "POST",
        f"{_HDB}/7/draft/reset",
        None,
        {"includeForeignIds": "false"},
        "table",
        {"id": "7"},
    ),
    (
        "hubspot.unpublish_hubdb_table",
        {"table": "7"},
        {"id": "7"},
        "POST",
        f"{_HDB}/7/unpublish",
        None,
        None,
        "table",
        {"id": "7"},
    ),
    (
        "hubspot.delete_hubdb_table_version",
        {"table": "7", "version_id": "3"},
        None,
        "DELETE",
        f"{_HDB}/7/versions/3",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_hubdb_rows",
        {
            "table": "7",
            "draft": True,
            "sort": "-price",
            "properties": ["name", "price"],
            "filters": {"price__gt": 10, "city": "Oslo"},
        },
        _ROWS,
        "GET",
        f"{_HDB}/7/rows/draft",
        None,
        {
            "sort": "-price",
            "properties": "name,price",
            "price__gt": "10",
            "city": "Oslo",
        },
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_hubdb_row",
        {"table": "7", "row_id": "r1"},
        {"id": "r1"},
        "GET",
        f"{_HDB}/7/rows/r1",
        None,
        None,
        "row",
        {"id": "r1"},
    ),
    (
        "hubspot.create_hubdb_row",
        {"table": "7", "values": {"city": "Oslo"}, "path": "oslo"},
        {"id": "r2"},
        "POST",
        f"{_HDB}/7/rows",
        {"values": {"city": "Oslo"}, "path": "oslo"},
        None,
        "row",
        {"id": "r2"},
    ),
    (
        "hubspot.update_hubdb_row",
        {"table": "7", "row_id": "r1", "values": {"price": 5}},
        {"id": "r1"},
        "PATCH",
        f"{_HDB}/7/rows/r1/draft",
        {"values": {"price": 5}},
        None,
        "row",
        {"id": "r1"},
    ),
    (
        "hubspot.replace_hubdb_row",
        {"table": "7", "row_id": "r1", "values": {"price": 6}, "display_index": 2},
        {"id": "r1"},
        "PUT",
        f"{_HDB}/7/rows/r1/draft",
        {"values": {"price": 6}, "displayIndex": 2},
        None,
        "row",
        {"id": "r1"},
    ),
    (
        "hubspot.delete_hubdb_row",
        {"table": "7", "row_id": "r1"},
        None,
        "DELETE",
        f"{_HDB}/7/rows/r1/draft",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.clone_hubdb_row",
        {"table": "7", "row_id": "r1", "name": "copy"},
        {"id": "r3"},
        "POST",
        f"{_HDB}/7/rows/r1/draft/clone",
        None,
        {"name": "copy"},
        "row",
        {"id": "r3"},
    ),
    (
        "hubspot.batch_read_hubdb_rows",
        {"table": "7", "ids": ["r1"]},
        _BATCH,
        "POST",
        f"{_HDB}/7/rows/batch/read",
        {"inputs": ["r1"]},
        None,
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_create_hubdb_rows",
        {"table": "7", "inputs": [{"values": {"city": "Bergen"}}]},
        _BATCH,
        "POST",
        f"{_HDB}/7/rows/draft/batch/create",
        {"inputs": [{"values": {"city": "Bergen"}}]},
        None,
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_update_hubdb_rows",
        {"table": "7", "inputs": [{"id": "r1", "values": {"price": 1}}]},
        _BATCH,
        "POST",
        f"{_HDB}/7/rows/draft/batch/update",
        {"inputs": [{"id": "r1", "values": {"price": 1}}]},
        None,
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_replace_hubdb_rows",
        {"table": "7", "inputs": [{"id": "r1", "values": {"price": 2}}]},
        _BATCH,
        "POST",
        f"{_HDB}/7/rows/draft/batch/replace",
        {"inputs": [{"id": "r1", "values": {"price": 2}}]},
        None,
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_clone_hubdb_rows",
        {"table": "7", "inputs": [{"id": "r1", "name": "c"}]},
        _BATCH,
        "POST",
        f"{_HDB}/7/rows/draft/batch/clone",
        {"inputs": [{"id": "r1", "name": "c"}]},
        None,
        "rows",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_purge_hubdb_rows",
        {"table": "7", "ids": ["r1", "r2"]},
        None,
        "POST",
        f"{_HDB}/7/rows/draft/batch/purge",
        {"inputs": ["r1", "r2"]},
        None,
        "ids",
        ["r1", "r2"],
    ),
]

ROUTES += [
    (
        "hubspot.list_url_redirects",
        {"limit": 20, "updated_after": "2026-01-01T00:00:00Z"},
        _PAGE,
        "GET",
        "/cms/url-redirects/v3",
        None,
        {"limit": "20", "updatedAfter": "2026-01-01T00:00:00Z"},
        "url_redirects",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_url_redirect",
        {"url_redirect_id": "u1"},
        {"id": "u1"},
        "GET",
        "/cms/v3/url-redirects/u1",
        None,
        None,
        "url_redirect",
        {"id": "u1"},
    ),
    (
        "hubspot.create_url_redirect",
        {
            "route_prefix": "/old",
            "destination": "/new",
            "redirect_style": 301,
            "is_pattern": False,
        },
        {"id": "u2"},
        "POST",
        "/cms/url-redirects/v3",
        {
            "routePrefix": "/old",
            "destination": "/new",
            "redirectStyle": 301,
            "isPattern": False,
        },
        None,
        "url_redirect",
        {"id": "u2"},
    ),
    (
        "hubspot.update_url_redirect",
        {"url_redirect_id": "u1", "destination": "/newer", "precedence": 2},
        {"id": "u1"},
        "PATCH",
        "/cms/v3/url-redirects/u1",
        {"id": "u1", "destination": "/newer", "precedence": 2},
        None,
        "url_redirect",
        {"id": "u1"},
    ),
    (
        "hubspot.delete_url_redirect",
        {"url_redirect_id": "u1"},
        None,
        "DELETE",
        "/cms/v3/url-redirects/u1",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.list_domains",
        {"limit": 5},
        _PAGE,
        "GET",
        "/cms/v3/domains",
        None,
        {"limit": "5"},
        "domains",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_domain",
        {"domain_id": "d1"},
        {"id": "d1", "domain": "www.x.com"},
        "GET",
        "/cms/v3/domains/d1",
        None,
        None,
        "domain",
        {"id": "d1", "domain": "www.x.com"},
    ),
    (
        "hubspot.list_content_audit_logs",
        {"event_types": ["PUBLISHED", "DELETED"], "user_ids": ["9"], "limit": 3},
        _PAGE,
        "GET",
        "/cms/audit-logs/v3",
        None,
        {"eventType": ["PUBLISHED", "DELETED"], "userId": ["9"], "limit": "3"},
        "audit_logs",
        [{"id": "r1"}],
    ),
    (
        "hubspot.search_site_content",
        {
            "query": "pricing",
            "content_types": ["BLOG_POST", "SITE_PAGE"],
            "blog_ids": [11],
            "match_prefix": True,
        },
        {"results": [{"id": 5}], "total": 1, "offset": 0},
        "GET",
        "/cms/site-search/v3/search",
        None,
        {
            "q": "pricing",
            "type": ["BLOG_POST", "SITE_PAGE"],
            "groupId": ["11"],
            "matchPrefix": "true",
            "limit": "10",
        },
        "results",
        [{"id": 5}],
    ),
    (
        "hubspot.get_indexed_content",
        {"content_id": "55", "content_type": "SITE_PAGE"},
        {"id": "55", "fields": {}},
        "GET",
        "/cms/v3/site-search/indexed-data/55",
        None,
        {"type": "SITE_PAGE"},
        "indexed",
        {"id": "55", "fields": {}},
    ),
]

_EXT = {"external_event_id": "ev1", "external_account_id": "acc1"}
_EXTQ = {"externalAccountId": "acc1"}
ROUTES += [
    (
        "hubspot.get_external_marketing_event",
        _EXT,
        {"objectId": "m1"},
        "GET",
        f"{_MEV}/events/ev1",
        None,
        _EXTQ,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.upsert_external_marketing_event",
        {**_EXT, "event_name": "Webinar", "event_organizer": "Acme"},
        {"objectId": "m1"},
        "PUT",
        f"{_MEV}/events/ev1",
        {
            "eventName": "Webinar",
            "eventOrganizer": "Acme",
            "externalAccountId": "acc1",
            "externalEventId": "ev1",
            "customProperties": [],
        },
        None,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.update_external_marketing_event",
        {**_EXT, "event_url": "https://x.test/e"},
        {"objectId": "m1"},
        "PATCH",
        f"{_MEV}/events/ev1",
        {"eventUrl": "https://x.test/e"},
        _EXTQ,
        "marketing_event",
        {"objectId": "m1"},
    ),
    (
        "hubspot.delete_external_marketing_event",
        _EXT,
        None,
        "DELETE",
        f"{_MEV}/events/ev1",
        None,
        _EXTQ,
        "deleted",
        True,
    ),
    (
        "hubspot.batch_upsert_marketing_events",
        {
            "inputs": [
                {
                    "externalAccountId": "acc1",
                    "externalEventId": "ev1",
                    "eventName": "W",
                    "eventOrganizer": "A",
                }
            ]
        },
        _BATCH,
        "POST",
        f"{_MEV}/events/upsert",
        {
            "inputs": [
                {
                    "externalAccountId": "acc1",
                    "externalEventId": "ev1",
                    "eventName": "W",
                    "eventOrganizer": "A",
                }
            ]
        },
        None,
        "marketing_events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_update_marketing_events",
        {"inputs": [{"objectId": "m1", "eventName": "W2"}]},
        _BATCH,
        "POST",
        f"{_MEV}/batch/update",
        {"inputs": [{"objectId": "m1", "eventName": "W2"}]},
        None,
        "marketing_events",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_archive_marketing_events",
        {"ids": ["m1", "m2"]},
        None,
        "POST",
        f"{_MEV}/batch/archive",
        {"inputs": [{"objectId": "m1"}, {"objectId": "m2"}]},
        None,
        "ids",
        ["m1", "m2"],
    ),
    (
        "hubspot.batch_delete_external_marketing_events",
        {
            "inputs": [
                {"appId": 4, "externalAccountId": "acc1", "externalEventId": "ev1"}
            ]
        },
        None,
        "POST",
        f"{_MEV}/events/delete",
        {
            "inputs": [
                {"appId": 4, "externalAccountId": "acc1", "externalEventId": "ev1"}
            ]
        },
        None,
        "count",
        1,
    ),
    (
        "hubspot.record_external_marketing_event_attendance",
        {**_EXT, "state": "attend", "contact_ids": ["101"]},
        _BATCH,
        "POST",
        f"{_MEV}/attendance/ev1/attend/create",
        {"inputs": [{"vid": 101}]},
        _EXTQ,
        "attendees",
        [{"id": "r1"}],
    ),
    (
        "hubspot.record_external_marketing_event_attendance_by_email",
        {
            **_EXT,
            "state": "register",
            "emails": ["a@x.com"],
            "interaction_date_time": 1700000000000,
        },
        _BATCH,
        "POST",
        f"{_MEV}/attendance/ev1/register/email-create",
        {"inputs": [{"email": "a@x.com", "interactionDateTime": 1700000000000}]},
        _EXTQ,
        "attendees",
        [{"id": "r1"}],
    ),
    (
        "hubspot.list_external_marketing_event_lists",
        _EXT,
        _RES,
        "GET",
        f"{_MEV}/associations/acc1/ev1/lists",
        None,
        None,
        "lists",
        [{"id": "r1"}],
    ),
    (
        "hubspot.add_external_marketing_event_list",
        {**_EXT, "list_id": "12"},
        None,
        "PUT",
        f"{_MEV}/associations/acc1/ev1/lists/12",
        None,
        None,
        "added",
        True,
    ),
    (
        "hubspot.remove_external_marketing_event_list",
        {**_EXT, "list_id": "12"},
        None,
        "DELETE",
        f"{_MEV}/associations/acc1/ev1/lists/12",
        None,
        None,
        "removed",
        True,
    ),
    (
        "hubspot.get_external_marketing_event_participation",
        _EXT,
        {"attended": 3},
        "GET",
        f"{_MEV}/participations/acc1/ev1",
        None,
        None,
        "participation",
        {"attended": 3},
    ),
    (
        "hubspot.list_external_marketing_event_participations",
        {**_EXT, "state": "ATTENDED", "limit": 2},
        _PAGE,
        "GET",
        f"{_MEV}/participations/acc1/ev1/breakdown",
        None,
        {"state": "ATTENDED", "limit": "2"},
        "participations",
        [{"id": "r1"}],
    ),
]

ROUTES += [
    (
        "hubspot.get_file_by_path",
        {"path": "/docs/price list.pdf", "properties": ["url"]},
        {"file": {"id": "f1"}, "folder": None},
        "GET",
        "/files/v3/files/stat/docs/price%20list.pdf",
        None,
        {"properties": ["url"]},
        "file",
        {"id": "f1"},
    ),
    (
        "hubspot.get_file_folder_by_path",
        {"folder_path": "/docs/2026"},
        {"id": "d1"},
        "GET",
        "/files/v3/folders/docs/2026",
        None,
        None,
        "folder",
        {"id": "d1"},
    ),
    (
        "hubspot.delete_file_folder_by_path",
        {"folder_path": "docs/old"},
        None,
        "DELETE",
        "/files/v3/folders/docs/old",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "hubspot.update_file_folder_async",
        {"folder_id": "d1", "name": "Archive", "parent_folder_id": 4},
        {"id": "task1"},
        "POST",
        "/files/v3/folders/update/async",
        {"id": "d1", "name": "Archive", "parentFolderId": 4},
        None,
        "task",
        {"id": "task1"},
    ),
    (
        "hubspot.get_file_folder_update_status",
        {"task_id": "task1"},
        {"status": "COMPLETE"},
        "GET",
        "/files/v3/folders/update/async/tasks/task1/status",
        None,
        None,
        "task",
        {"status": "COMPLETE"},
    ),
]

_PIPE = {"objectType": "deals", "pipeline_id": "p1"}
ROUTES += [
    (
        "hubspot.get_lists_by_ids",
        {"list_ids": ["1", "2"], "include_filters": True},
        {"lists": [{"listId": "1"}]},
        "GET",
        "/crm/v3/lists",
        None,
        {"listIds": ["1", "2"], "includeFilters": "true"},
        "lists",
        [{"listId": "1"}],
    ),
    (
        "hubspot.get_list_id_for_legacy_id",
        {"legacy_list_id": "64"},
        {"legacyListId": "64", "listId": "9"},
        "GET",
        "/crm/v3/lists/idmapping",
        None,
        {"legacyListId": "64"},
        "mapping",
        {"legacyListId": "64", "listId": "9"},
    ),
    (
        "hubspot.batch_get_list_ids_for_legacy_ids",
        {"legacy_list_ids": ["64", "65"]},
        {
            "legacyListIdsToIdsMapping": [{"legacyListId": "64", "listId": "9"}],
            "missingLegacyListIds": ["65"],
        },
        "POST",
        "/crm/v3/lists/idmapping",
        None,
        None,
        "missing",
        ["65"],
    ),
    (
        "hubspot.batch_read_record_list_memberships",
        {"records": [{"objectTypeId": "0-1", "recordId": 101}]},
        _BATCH,
        "POST",
        "/crm/v3/lists/records/memberships/batch/read",
        {"inputs": [{"objectTypeId": "0-1", "recordId": "101"}]},
        None,
        "memberships",
        [{"id": "r1"}],
    ),
    (
        "hubspot.update_list_members",
        {"list_id": "9", "add_record_ids": ["1"], "remove_record_ids": ["2"]},
        {"recordsIdsAdded": ["1"]},
        "PUT",
        "/crm/v3/lists/9/memberships/add-and-remove",
        {"recordIdsToAdd": ["1"], "recordIdsToRemove": ["2"]},
        None,
        "result",
        {"recordsIdsAdded": ["1"]},
    ),
    (
        "hubspot.list_list_memberships_by_join_order",
        {"list_id": "9", "limit": 250, "before": "b0"},
        _PAGE,
        "GET",
        "/crm/v3/lists/9/memberships/join-order",
        None,
        {"limit": "250", "before": "b0"},
        "memberships",
        [{"id": "r1"}],
    ),
    (
        "hubspot.get_list_conversion",
        {"list_id": "9"},
        {"listId": "9"},
        "GET",
        "/crm/v3/lists/9/schedule-conversion",
        None,
        None,
        "conversion",
        {"listId": "9"},
    ),
    (
        "hubspot.schedule_list_conversion",
        {"list_id": "9", "conversion_type": "CONVERSION_DATE", "date": "2026-12-31"},
        {"listId": "9"},
        "PUT",
        "/crm/v3/lists/9/schedule-conversion",
        {"conversionType": "CONVERSION_DATE", "year": 2026, "month": 12, "day": 31},
        None,
        "conversion",
        {"listId": "9"},
    ),
    (
        "hubspot.cancel_list_conversion",
        {"list_id": "9"},
        None,
        "DELETE",
        "/crm/v3/lists/9/schedule-conversion",
        None,
        None,
        "cancelled",
        True,
    ),
    (
        "hubspot.get_list_size_history",
        {"list_id": "9", "start_date": "2026-01-01", "end_date": "2026-02-01"},
        {"sizeHistory": []},
        "GET",
        "/crm/v3/lists/9/size-and-edits-history/between",
        None,
        {"startDate": "2026-01-01", "endDate": "2026-02-01"},
        "history",
        {"sizeHistory": []},
    ),
    (
        "hubspot.assign_conversation",
        {"thread_id": "th1", "actor_id": "A-12"},
        {"id": "th1", "assignedTo": "A-12"},
        "PUT",
        "/conversations/conversations/v3/threads/th1/assignee",
        {"actorId": "A-12"},
        None,
        "thread",
        {"id": "th1", "assignedTo": "A-12"},
    ),
    (
        "hubspot.unassign_conversation",
        {"thread_id": "th1"},
        None,
        "DELETE",
        "/conversations/conversations/v3/threads/th1/assignee",
        None,
        None,
        "unassigned",
        True,
    ),
    (
        "hubspot.get_export",
        {"export_id": "x9"},
        {"id": "x9", "exportState": "DONE"},
        "GET",
        "/crm/v3/exports/export/x9",
        None,
        None,
        "export",
        {"id": "x9", "exportState": "DONE"},
    ),
    (
        "hubspot.replace_form",
        {"form_id": "f1", "form": {"name": "Signup", "fieldGroups": []}},
        {"id": "f1"},
        "PUT",
        "/marketing/v3/forms/f1",
        {"name": "Signup"},
        None,
        "form",
        {"id": "f1"},
    ),
    (
        "hubspot.replace_pipeline",
        {
            **_PIPE,
            "label": "Sales",
            "stages": [{"label": "New", "display_order": 0}],
            "validate_stage_usage": True,
        },
        {"id": "p1"},
        "PUT",
        "/crm/v3/pipelines/deals/p1",
        {
            "label": "Sales",
            "stages": [{"label": "New", "displayOrder": 0, "metadata": {}}],
        },
        {"validateDealStageUsagesBeforeDelete": "true"},
        "pipeline",
        {"id": "p1"},
    ),
    (
        "hubspot.replace_pipeline_stage",
        {**_PIPE, "stage_id": "s1", "label": "Won", "metadata": {"probability": "1.0"}},
        {"id": "s1"},
        "PUT",
        "/crm/v3/pipelines/deals/p1/stages/s1",
        {"label": "Won", "metadata": {"probability": "1.0"}},
        None,
        "stage",
        {"id": "s1"},
    ),
    (
        "hubspot.get_pipeline_stage_audit",
        {**_PIPE, "stage_id": "s1"},
        _RES,
        "GET",
        "/crm/v3/pipelines/deals/p1/stages/s1/audit",
        None,
        None,
        "audit",
        [{"id": "r1"}],
    ),
    (
        "hubspot.batch_read_schemas",
        {"object_types": ["2-1", "2-2"], "include_audit_metadata": True},
        _RES,
        "POST",
        "/crm-object-schemas/v3/schemas/batch/read",
        {
            "inputs": ["2-1", "2-2"],
            "includePropertyDefinitions": True,
            "includeAssociationDefinitions": True,
            "includeAuditMetadata": True,
        },
        None,
        "schemas",
        [{"id": "r1"}],
    ),
]


def _subset(expected, actual):
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            k in actual and _subset(v, actual[k]) for k, v in expected.items()
        )
    return expected == actual


@pytest.mark.parametrize(
    "cap,params,body,method,path,req_json,req_query,key,value",
    ROUTES,
    ids=[r[0] for r in ROUTES],
)
def test_extended_route(
    cap, params, body, method, path, req_json, req_query, key, value
):
    result, sent_method, url, kwargs = _run(cap, params, body)
    assert sent_method == method
    assert url == f"{API_BASE}{path}"
    assert kwargs["headers"]["Authorization"] == "Bearer TOK"
    if req_json is not None:
        assert _subset(req_json, kwargs["json"]), kwargs.get("json")
    if req_query is not None:
        assert _subset(req_query, kwargs["params"]), kwargs.get("params")
    if key is not None:
        assert result[key] == value


def test_route_ids_are_unique():
    seen = [r[0] for r in ROUTES]
    assert len(seen) == len(set(seen))


def test_every_capability_has_a_route_test():
    covered = {r[0] for r in ROUTES} | {
        "hubspot.get_token_info",
    }
    legacy = {
        "hubspot.list_contacts",
        "hubspot.get_contact",
        "hubspot.create_contact",
        "hubspot.update_contact",
        "hubspot.delete_contact",
        "hubspot.search_contacts",
        "hubspot.list_companies",
        "hubspot.get_company",
        "hubspot.create_company",
        "hubspot.update_company",
        "hubspot.delete_company",
        "hubspot.search_companies",
        "hubspot.list_deals",
        "hubspot.get_deal",
        "hubspot.create_deal",
        "hubspot.update_deal",
        "hubspot.delete_deal",
        "hubspot.search_deals",
        "hubspot.list_pipelines",
        "hubspot.list_tickets",
        "hubspot.get_ticket",
        "hubspot.create_ticket",
        "hubspot.update_ticket",
        "hubspot.delete_ticket",
        "hubspot.search_tickets",
        "hubspot.list_owners",
        "hubspot.list_object_properties",
        "hubspot.list_engagements",
        "hubspot.create_engagement",
        "hubspot.list_conversations",
        "hubspot.get_conversation",
        "hubspot.list_conversation_messages",
    }
    declared = {c["capability_id"] for c in CAPABILITIES}
    assert declared - legacy - covered == set()


class TestExtendedBehaviour:
    def test_token_info_scrubs_token(self):
        result, method, url, _ = _run(
            "hubspot.get_token_info",
            {},
            {"token": "TOK", "hub_id": 7, "scopes": ["oauth"]},
        )
        assert method == "GET"
        assert url == f"{API_BASE}/oauth/v1/access-tokens/TOK"
        assert "token" not in result["token_info"]
        assert result["token_info"]["hub_id"] == 7

    def test_token_info_rejects_private_app_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.get_token_info", {}, {"private_app_token": "P"})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("bad", ["../x", "a/b", ".."])
    def test_path_segments_are_validated(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.get_product", {"product_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_merge_rejects_same_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.merge_deals",
                {"primary_id": "1", "merge_id": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch_caps_at_100(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.batch_read_contacts",
                {"ids": [str(i) for i in range(101)]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch_create_requires_properties(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.batch_create_deals", {"inputs": [{}]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_association_types_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.create_association",
                {
                    "from_object_type": "contacts",
                    "from_object_id": "1",
                    "to_object_type": "deals",
                    "to_object_id": "2",
                    "types": [{"associationCategory": "BOGUS", "associationTypeId": 1}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_export_list_requires_list_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.start_export",
                {
                    "export_type": "LIST",
                    "export_name": "x",
                    "object_type": "CONTACT",
                    "object_properties": ["email"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_message_requires_channel_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.send_conversation_message",
                {"thread_id": "t1", "type": "MESSAGE", "text": "hi"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_message_full(self):
        _, _, _, kwargs = _run(
            "hubspot.send_conversation_message",
            {
                "thread_id": "t1",
                "text": "hi",
                "sender_actor_id": "A-1",
                "channel_id": "1000",
                "channel_account_id": "ca1",
                "recipients": [{"actorId": "V-2"}],
            },
            {"id": "m1"},
        )
        assert kwargs["json"] == {
            "type": "MESSAGE",
            "text": "hi",
            "senderActorId": "A-1",
            "channelId": "1000",
            "channelAccountId": "ca1",
            "recipients": [{"actorId": "V-2"}],
        }

    def test_create_list_rejects_bad_processing_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.create_list",
                {"name": "x", "object_type_id": "0-1", "processing_type": "AUTO"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,params",
        [
            (
                "hubspot.create_list",
                {
                    "name": "x",
                    "object_type_id": "0-1",
                    "processing_type": "MANUAL",
                    "folder_id": "abc",
                },
            ),
            (
                "hubspot.record_marketing_event_attendance",
                {"event_id": "e1", "state": "attend", "contact_ids": ["abc"]},
            ),
            ("hubspot.list_owners", {"limit": "many"}),
        ],
    )
    def test_non_numeric_input_is_bad_request(self, cap, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "must be an integer" in str(exc.value)

    @pytest.mark.parametrize("missing", ["bucket_type", "start", "end"])
    def test_workflow_performance_needs_window(self, missing):
        params = {"workflow_id": "f1", "bucket_type": "DAY", "start": 1, "end": 2}
        del params[missing]
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.get_workflow_performance", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_property_needs_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.update_property",
                {"object_type": "deals", "property_name": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap",
        [
            "hubspot.create_pipeline",
            "hubspot.update_pipeline",
            "hubspot.delete_pipeline",
            "hubspot.replace_pipeline",
            "hubspot.create_pipeline_stage",
            "hubspot.update_pipeline_stage",
            "hubspot.delete_pipeline_stage",
            "hubspot.replace_pipeline_stage",
        ],
    )
    def test_pipeline_writes_are_deal_only(self, cap):
        adapter = _adapter_with(fake_session([]))
        params = {
            "objectType": "tickets",
            "pipeline_id": "p1",
            "stage_id": "s1",
            "label": "x",
            "stages": [{"label": "x"}],
        }
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        declared = next(c for c in CAPABILITIES if c["capability_id"] == cap)
        assert declared["required_scopes"] == ["crm.schemas.deals.write"]
        assert declared["parameter_schema"]["properties"]["objectType"]["enum"] == [
            "deals"
        ]

    def test_pipeline_object_type_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.get_pipeline",
                {"objectType": "contacts", "pipeline_id": "p1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_only_reads_have_the_read_effect(self):
        new = CAPABILITIES[32:]
        reads = ("list_", "get_", "search_", "batch_read_", "batch_get_")
        for cap in new:
            name = cap["capability_id"].split(".", 1)[1]
            assert (cap["effect"] == "read") == name.startswith(reads), name


class TestMarketingAndFiles:
    def test_transactional_send_requires_send_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.send_transactional_email",
                {"email_id": 1, "to": "a@x.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "send_id" in exc.value.message

    def test_import_file_requires_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.import_file_from_url",
                {"url": "file:///etc/passwd"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_subscribe_rejects_unknown_legal_basis(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.subscribe_contact",
                {"email": "a@x.com", "subscription_id": "1", "legal_basis": "NOPE"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_sequences_requires_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hubspot.list_sequences", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_campaign_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hubspot.create_campaign",
                {"properties": {"hs_goal": "x"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


def _rejects(cap, params):
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(cap, params, _credentials())
    assert exc.value.code == BAD_REQUEST
    return exc.value.message


class TestCommerceAndPlatform:
    def test_deal_splits_must_sum_to_one(self):
        message = _rejects(
            "hubspot.batch_upsert_deal_splits",
            {
                "inputs": [
                    {"deal_id": "d1", "splits": [{"owner_id": 1, "percentage": 0.5}]}
                ]
            },
        )
        assert "sum to 1.0" in message

    def test_association_limits_need_both_types_or_neither(self):
        _rejects("hubspot.list_association_limits", {"from_object_type": "contacts"})

    def test_association_limit_category_is_validated(self):
        _rejects(
            "hubspot.set_association_limits",
            {
                "from_object_type": "contacts",
                "to_object_type": "companies",
                "inputs": [{"category": "NOPE", "type_id": 1, "max_to_object_ids": 1}],
            },
        )

    def test_crm_limits_to_requires_from(self):
        _rejects(
            "hubspot.get_crm_limits",
            {"limit_type": "association_records", "to_object_type_id": "0-2"},
        )

    def test_crm_limits_rejects_unknown_type(self):
        _rejects("hubspot.get_crm_limits", {"limit_type": "everything"})

    def test_behavioral_event_needs_an_identity(self):
        message = _rejects(
            "hubspot.send_behavioral_event", {"event_name": "pe1_x", "properties": {}}
        )
        assert "email, object_id, or utk" in message

    def test_update_workflow_requires_revision(self):
        _rejects(
            "hubspot.update_workflow",
            {"workflow_id": "f1", "workflow": {"name": "x"}},
        )

    def test_campaign_asset_type_is_validated(self):
        _rejects(
            "hubspot.add_campaign_asset",
            {"campaign_id": "c1", "asset_type": "../x", "asset_id": "a"},
        )

    def test_currency_code_is_validated(self):
        _rejects("hubspot.set_company_currency", {"currency_code": "EURO"})

    def test_exchange_rate_must_be_positive(self):
        _rejects(
            "hubspot.create_exchange_rate",
            {"from_currency_code": "EUR", "conversion_rate": 0},
        )

    def test_update_marketing_event_needs_a_change(self):
        _rejects("hubspot.update_marketing_event", {"marketing_event_id": "m1"})

    def test_attendance_state_is_validated(self):
        _rejects(
            "hubspot.record_marketing_event_attendance",
            {"marketing_event_id": "m1", "state": "maybe", "contact_ids": ["1"]},
        )

    def test_status_state_is_validated(self):
        _rejects(
            "hubspot.set_subscription_status",
            {"subscriber": "a@x.com", "subscription_id": 1, "status_state": "MAYBE"},
        )

    def test_batch_create_properties_requires_fields(self):
        _rejects(
            "hubspot.batch_create_properties",
            {"object_type": "contacts", "inputs": [{"name": "x"}]},
        )

    def test_new_family_path_segments_are_validated(self):
        _rejects("hubspot.get_appointment", {"appointment_id": "../1"})

    def test_smtp_create_drops_password(self):
        result, _, _, _ = _run(
            "hubspot.create_smtp_token",
            {"campaign_name": "c"},
            {"id": "t1", "password": "secret", "campaignName": "c"},
        )
        assert "password" not in result["token"]
        assert result["token"]["campaignName"] == "c"

    def test_subscription_cancel_is_destructive_and_pause_is_write(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert by_id["hubspot.cancel_commerce_subscription"]["effect"] == "destructive"
        for verb in ("pause", "unpause"):
            assert by_id[f"hubspot.{verb}_commerce_subscription"]["effect"] == "write"


class TestCmsContent:
    def test_content_id_path_segment_is_validated(self):
        _rejects("hubspot.get_site_page", {"site_page_id": "../1"})

    def test_batch_update_requires_ids(self):
        message = _rejects(
            "hubspot.batch_update_blog_posts", {"inputs": [{"name": "x"}]}
        )
        assert "'id'" in message

    def test_create_requires_object_body(self):
        _rejects("hubspot.create_landing_page", {"page": "not an object"})

    def test_tag_variation_requires_name(self):
        _rejects("hubspot.create_blog_tag_language_variation", {"blog_tag_id": "t1"})

    def test_author_variation_requires_author(self):
        _rejects(
            "hubspot.create_blog_author_language_variation", {"blog_author_id": "a1"}
        )

    def test_publish_and_ab_test_effects(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap in ("publish_site_page_draft", "schedule_blog_post"):
            assert by_id[f"hubspot.{cap}"]["effect"] == "write"
        for cap in ("end_landing_page_ab_test", "batch_archive_blog_tags"):
            assert by_id[f"hubspot.{cap}"]["effect"] == "destructive"
        assert by_id["hubspot.get_blog_post_draft"]["effect"] == "read"


class TestHubdb:
    def test_row_filter_names_are_validated(self):
        _rejects(
            "hubspot.list_hubdb_rows",
            {"table": "7", "filters": {"a&b=c": "1"}},
        )

    def test_row_filter_cannot_override_paging(self):
        _rejects("hubspot.list_hubdb_rows", {"table": "7", "filters": {"limit": "5"}})

    def test_table_segment_is_validated(self):
        _rejects("hubspot.get_hubdb_table", {"table": "a/b"})

    def test_batch_create_rows_requires_values(self):
        _rejects(
            "hubspot.batch_create_hubdb_rows", {"table": "7", "inputs": [{"name": "x"}]}
        )

    def test_update_row_needs_a_change(self):
        _rejects("hubspot.update_hubdb_row", {"table": "7", "row_id": "r1"})

    def test_rows_listing_returns_total_and_cursor(self):
        result, _, _, _ = _run(
            "hubspot.list_hubdb_rows",
            {"table": "7"},
            {"results": [], "total": 4, "paging": {"next": {"after": "n2"}}},
        )
        assert result == {"rows": [], "total": 4, "next_after": "n2"}


class TestWebsite:
    def test_redirect_style_is_validated(self):
        _rejects(
            "hubspot.create_url_redirect",
            {"route_prefix": "/a", "destination": "/b", "redirect_style": 307},
        )

    def test_update_redirect_needs_a_change(self):
        _rejects("hubspot.update_url_redirect", {"url_redirect_id": "u1"})

    def test_site_search_requires_query(self):
        _rejects("hubspot.search_site_content", {"limit": 5})

    def test_indexed_content_id_is_validated(self):
        _rejects("hubspot.get_indexed_content", {"content_id": "../x"})


class TestExternalMarketingEvents:
    def test_external_ids_are_required(self):
        _rejects("hubspot.get_external_marketing_event", {"external_event_id": "e"})

    def test_external_event_id_is_a_single_segment(self):
        _rejects(
            "hubspot.delete_external_marketing_event",
            {"external_event_id": "a/b", "external_account_id": "c"},
        )

    def test_batch_delete_requires_app_id(self):
        message = _rejects(
            "hubspot.batch_delete_external_marketing_events",
            {"inputs": [{"externalAccountId": "a", "externalEventId": "e"}]},
        )
        assert "appId" in message

    def test_batch_update_requires_object_id(self):
        _rejects(
            "hubspot.batch_update_marketing_events", {"inputs": [{"eventName": "x"}]}
        )

    def test_external_attendance_state_is_validated(self):
        _rejects(
            "hubspot.record_external_marketing_event_attendance",
            {
                "external_event_id": "e",
                "external_account_id": "a",
                "state": "maybe",
                "contact_ids": ["1"],
            },
        )


class TestFilesByPath:
    def test_path_traversal_is_rejected(self):
        _rejects("hubspot.get_file_by_path", {"path": "/docs/../secret"})

    def test_empty_folder_path_is_rejected(self):
        _rejects("hubspot.delete_file_folder_by_path", {"folder_path": "///"})

    def test_async_folder_update_needs_a_change(self):
        _rejects("hubspot.update_file_folder_async", {"folder_id": "d1"})


class TestListsAndPipelinesExtended:
    def test_legacy_ids_are_sent_as_a_bare_array(self):
        _, _, _, kwargs = _run(
            "hubspot.batch_get_list_ids_for_legacy_ids",
            {"legacy_list_ids": ["64"]},
            {"legacyListIdsToIdsMapping": [], "missingLegacyListIds": []},
        )
        assert kwargs["json"] == ["64"]

    def test_update_list_members_needs_ids(self):
        _rejects("hubspot.update_list_members", {"list_id": "9"})

    def test_conversion_date_format_is_validated(self):
        _rejects(
            "hubspot.schedule_list_conversion",
            {
                "list_id": "9",
                "conversion_type": "CONVERSION_DATE",
                "date": "31/12/2026",
            },
        )

    def test_inactivity_conversion_body(self):
        _, _, _, kwargs = _run(
            "hubspot.schedule_list_conversion",
            {
                "list_id": "9",
                "conversion_type": "INACTIVITY",
                "offset": 3,
                "time_unit": "WEEK",
            },
            {"listId": "9"},
        )
        assert kwargs["json"] == {
            "conversionType": "INACTIVITY",
            "offset": 3,
            "timeUnit": "WEEK",
        }

    def test_membership_records_need_both_ids(self):
        _rejects(
            "hubspot.batch_read_record_list_memberships",
            {"records": [{"objectTypeId": "0-1"}]},
        )

    def test_replace_pipeline_requires_stages(self):
        _rejects(
            "hubspot.replace_pipeline",
            {"objectType": "deals", "pipeline_id": "p1", "label": "x"},
        )
