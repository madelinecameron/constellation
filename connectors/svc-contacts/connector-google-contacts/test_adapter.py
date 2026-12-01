"""Tests for the Google Contacts (People API) adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import (
    DEFAULT_PERSON_FIELDS,
    PEOPLE_BASE,
    GoogleContactsAdapter,
)
from capabilities import CAPABILITIES


def _adapter_with(session) -> GoogleContactsAdapter:
    adapter = GoogleContactsAdapter(client_id="cid", client_secret="csec")
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=PEOPLE_BASE,
        session=session if session else _bind,
        backoff_base=0,
        backoff_max=0,
    )
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=PEOPLE_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


_bind = None  # placeholder so type checker is happy; reassigned via closure above


def _credentials() -> dict:
    return {"access_token": "tkn", "expires_in": 3600}


# ---- list_contacts ----------------------------------------------------------


class TestListContacts:
    def test_returns_stripped_contacts(self):
        body = load_fixture(__file__, "list_contacts.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("google_contacts.list_contacts", {}, _credentials())
        assert len(result["contacts"]) == 2
        first = result["contacts"][0]
        assert first["display_name"] == "Alice Roberts"
        assert first["emails"][0] == {
            "address": "alice@example.com",
            "type": "home",
            "primary": True,
        }
        assert first["phones"][0]["number"] == "+1-555-0100"
        assert first["organizations"][0]["title"] == "Engineer"
        assert "contactGroups/myContacts" in first["memberships"]
        assert result["next_sync_token"] == "ENCODED_SYNC_TOKEN"

    def test_request_sync_token_default(self):
        session = fake_session([FakeResponse(200, json_body={"connections": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_contacts.list_contacts", {}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params["requestSyncToken"] == "true"

    def test_resume_with_sync_token(self):
        session = fake_session([FakeResponse(200, json_body={"connections": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.list_contacts",
            {"sync_token": "TOKEN"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["syncToken"] == "TOKEN"

    def test_bearer_auth(self):
        session = fake_session([FakeResponse(200, json_body={"connections": []})])
        adapter = _adapter_with(session)
        adapter.execute("google_contacts.list_contacts", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer tkn"


# ---- get_contact ------------------------------------------------------------


class TestGetContact:
    def test_returns_stripped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "people/c1",
                        "etag": "ETAG",
                        "names": [{"givenName": "Alice"}],
                        "emailAddresses": [{"value": "a@x.com"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.get_contact",
            {"resource_name": "people/c1"},
            _credentials(),
        )
        assert result["contact"]["resource_name"] == "people/c1"
        assert result["contact"]["etag"] == "ETAG"

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.get_contact",
                {"resource_name": "people/none"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- list_groups / search ---------------------------------------------------


class TestListGroups:
    def test_returns_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "contactGroups": [
                            {
                                "resourceName": "contactGroups/myContacts",
                                "name": "myContacts",
                                "formattedName": "My Contacts",
                                "groupType": "SYSTEM_CONTACT_GROUP",
                                "memberCount": 42,
                                "etag": "E",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("google_contacts.list_groups", {}, _credentials())
        assert result["groups"][0]["formatted_name"] == "My Contacts"


class TestSearch:
    def test_returns_results(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "person": {
                                    "resourceName": "people/c1",
                                    "etag": "E",
                                    "names": [{"displayName": "Alice"}],
                                }
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.search_contacts",
            {"query": "alice"},
            _credentials(),
        )
        assert result["results"][0]["display_name"] == "Alice"

    def test_missing_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_contacts.search_contacts", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- create_contact ---------------------------------------------------------


class TestCreate:
    def test_minimal_with_email(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "people/cnew",
                        "etag": "E",
                        "names": [{"givenName": "Alice"}],
                        "emailAddresses": [{"value": "a@x.com"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.create_contact",
            {"given_name": "Alice", "emails": ["a@x.com"]},
            _credentials(),
        )
        assert result["contact"]["resource_name"] == "people/cnew"
        body = session.request.call_args.kwargs["json"]
        assert body["names"] == [{"givenName": "Alice"}]
        assert body["emailAddresses"] == [{"value": "a@x.com"}]

    def test_full_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resourceName": "people/x"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.create_contact",
            {
                "given_name": "Bob",
                "family_name": "Smith",
                "emails": [{"address": "b@x.com", "type": "work"}],
                "phones": [{"number": "+1-555-0123", "type": "mobile"}],
                "addresses": [
                    {
                        "type": "home",
                        "street": "1 Pine",
                        "city": "Portland",
                        "state": "OR",
                        "postal_code": "97201",
                        "country": "USA",
                    }
                ],
                "organizations": [{"name": "Acme", "title": "PM"}],
                "biography": "loves pixar movies",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["emailAddresses"] == [{"value": "b@x.com", "type": "work"}]
        assert body["phoneNumbers"] == [{"value": "+1-555-0123", "type": "mobile"}]
        assert body["addresses"][0]["postalCode"] == "97201"
        assert body["organizations"][0]["title"] == "PM"
        assert body["biographies"][0]["value"] == "loves pixar movies"

    def test_empty_payload(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("google_contacts.create_contact", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- update_contact ---------------------------------------------------------


class TestUpdate:
    def test_partial_with_etag(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "people/c1",
                        "etag": "NEWETAG",
                        "names": [{"givenName": "Alice", "familyName": "Smith"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.update_contact",
            {
                "resource_name": "people/c1",
                "etag": "OLD",
                "family_name": "Smith",
                "given_name": "Alice",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["etag"] == "OLD"
        params = session.request.call_args.kwargs["params"]
        assert params["updatePersonFields"] == "names"

    def test_explicit_update_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resourceName": "x", "etag": "y"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.update_contact",
            {
                "resource_name": "people/c1",
                "etag": "OLD",
                "emails": ["a@x.com"],
                "update_person_fields": "emailAddresses",
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["updatePersonFields"] == "emailAddresses"

    def test_no_changes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.update_contact",
                {"resource_name": "people/c1", "etag": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- delete_contact ---------------------------------------------------------


class TestDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.delete_contact",
            {"resource_name": "people/c1"},
            _credentials(),
        )
        assert result == {"deleted": True, "resource_name": "people/c1"}


# ---- batch / groups / other ------------------------------------------------


class TestBatchGet:
    def test_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "responses": [
                            {
                                "requestedResourceName": "people/c1",
                                "status": {"code": 0},
                                "person": {"resourceName": "people/c1"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.batch_get_contacts",
            {"resource_names": ["people/c1", "people/c2"]},
            _credentials(),
        )
        assert result["responses"][0]["requested_resource_name"] == "people/c1"


class TestGetGroup:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "contactGroups/abc",
                        "name": "Friends",
                        "groupType": "USER_CONTACT_GROUP",
                        "memberCount": 3,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.get_group",
            {"resource_name": "contactGroups/abc"},
            _credentials(),
        )
        assert result["group"]["name"] == "Friends"


class TestCreateGroup:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "contactGroups/abc",
                        "name": "VIPs",
                        "groupType": "USER_CONTACT_GROUP",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.create_group",
            {"name": "VIPs"},
            _credentials(),
        )
        assert result["group"]["resource_name"] == "contactGroups/abc"
        body = session.request.call_args.kwargs["json"]
        assert body == {"contactGroup": {"name": "VIPs"}}


class TestUpdateGroup:
    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "contactGroups/abc",
                        "name": "VIPs Renamed",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.update_group",
            {"resource_name": "contactGroups/abc", "name": "VIPs Renamed"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["contactGroup"]["name"] == "VIPs Renamed"
        assert body["updateGroupFields"] == "name"


class TestDeleteGroup:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.delete_group",
            {
                "resource_name": "contactGroups/abc",
                "delete_contacts": True,
            },
            _credentials(),
        )
        assert result == {"deleted": True, "resource_name": "contactGroups/abc"}
        params = session.request.call_args.kwargs["params"]
        assert params["deleteContacts"] == "true"


class TestModifyGroupMembers:
    def test_modify(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "notFoundResourceNames": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.modify_group_members",
            {
                "resource_name": "contactGroups/abc",
                "resource_names_to_add": ["people/c1"],
            },
            _credentials(),
        )
        assert result["not_found_resource_names"] == []
        body = session.request.call_args.kwargs["json"]
        assert body == {"resourceNamesToAdd": ["people/c1"]}

    def test_requires_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.modify_group_members",
                {"resource_name": "contactGroups/abc"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestListOtherContacts:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "otherContacts": [{"resourceName": "otherContacts/x"}],
                        "nextSyncToken": "S1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.list_other_contacts",
            {"request_sync_token": True},
            _credentials(),
        )
        assert result["other_contacts"][0]["resource_name"] == "otherContacts/x"
        assert result["next_sync_token"] == "S1"


# ---- path validation --------------------------------------------------------


class TestResourceNameValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("google_contacts.get_contact", {"resource_name": "people/../x"}),
            ("google_contacts.get_contact", {"resource_name": "people/c1\n"}),
            ("google_contacts.delete_contact", {"resource_name": "contactGroups/a"}),
            ("google_contacts.get_group", {"resource_name": "people/c1"}),
            ("google_contacts.copy_other_contact", {"resource_name": "people/c1"}),
            (
                "google_contacts.batch_delete_contacts",
                {"resource_names": ["people/c1", "people/c2?x=1"]},
            ),
        ],
    )
    def test_rejects_bad_resource_name(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- list_groups sync -------------------------------------------------------


class TestListGroupsSync:
    def test_sync_token_and_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "contactGroups": [],
                        "nextSyncToken": "GS",
                        "totalItems": 4,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.list_groups",
            {"sync_token": "OLD", "group_fields": "name,memberCount"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["syncToken"] == "OLD"
        assert params["groupFields"] == "name,memberCount"
        assert result["next_sync_token"] == "GS"
        assert result["total_items"] == 4


# ---- profile / directory ----------------------------------------------------


class TestGetMe:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "people/1234",
                        "names": [{"displayName": "Me Myself"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.get_me", {"person_fields": "names"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{PEOPLE_BASE}/people/me"
        assert call.kwargs["params"] == {"personFields": "names"}
        assert result["profile"]["display_name"] == "Me Myself"

    def test_get_me_defaults_to_profile_scope_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resourceName": "people/1234"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("google_contacts.get_me", {}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params == {"personFields": "names,photos,metadata"}


class TestDirectory:
    def test_list_directory_people(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "people": [{"resourceName": "people/d1"}],
                        "nextPageToken": "P2",
                        "nextSyncToken": "DS",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.list_directory_people",
            {"page_size": 5000, "merge_contacts": True, "request_sync_token": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{PEOPLE_BASE}/people:listDirectoryPeople"
        params = call.kwargs["params"]
        assert ("pageSize", "1000") in params
        assert ("sources", "DIRECTORY_SOURCE_TYPE_DOMAIN_CONTACT") in params
        assert ("sources", "DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE") in params
        assert ("mergeSources", "DIRECTORY_MERGE_SOURCE_TYPE_CONTACT") in params
        assert ("requestSyncToken", "true") in params
        assert result["people"][0]["resource_name"] == "people/d1"
        assert result["next_page_token"] == "P2"
        assert result["next_sync_token"] == "DS"

    def test_search_directory_people(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "people": [{"resourceName": "people/d2"}],
                        "totalSize": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.search_directory_people",
            {
                "query": "ali",
                "sources": ["DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE"],
                "page_size": 900,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{PEOPLE_BASE}/people:searchDirectoryPeople"
        params = call.kwargs["params"]
        assert ("query", "ali") in params
        assert ("pageSize", "500") in params
        assert [v for k, v in params if k == "sources"] == [
            "DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE"
        ]
        assert result["total_size"] == 1

    def test_search_directory_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.search_directory_people", {}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---- other contacts ---------------------------------------------------------


class TestOtherContactsSearchAndCopy:
    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"person": {"resourceName": "otherContacts/o1"}}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.search_other_contacts",
            {"query": "bob", "page_size": 100},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{PEOPLE_BASE}/otherContacts:search"
        assert call.kwargs["params"] == {
            "query": "bob",
            "readMask": "names,emailAddresses,phoneNumbers,metadata",
            "pageSize": "30",
        }
        assert result["results"][0]["resource_name"] == "otherContacts/o1"

    def test_copy(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "resourceName": "people/cnew",
                        "emailAddresses": [{"value": "bob@x.com"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.copy_other_contact",
            {"resource_name": "otherContacts/o1", "copy_mask": "emailAddresses"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == (
            f"{PEOPLE_BASE}/otherContacts/o1:copyOtherContactToMyContactsGroup"
        )
        assert call.kwargs["json"] == {"copyMask": "emailAddresses"}
        assert result["contact"]["resource_name"] == "people/cnew"


# ---- batch contact writes ---------------------------------------------------


class TestBatchCreate:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "createdPeople": [
                            {
                                "status": {"code": 0},
                                "person": {"resourceName": "people/c9"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.batch_create_contacts",
            {"contacts": [{"given_name": "Ann", "emails": ["ann@x.com"]}]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{PEOPLE_BASE}/people:batchCreateContacts"
        body = call.kwargs["json"]
        assert body["contacts"] == [
            {
                "contactPerson": {
                    "names": [{"givenName": "Ann"}],
                    "emailAddresses": [{"value": "ann@x.com"}],
                }
            }
        ]
        assert body["readMask"]
        assert result["created_people"][0]["person"]["resource_name"] == "people/c9"

    def test_empty_entry_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.batch_create_contacts",
                {"contacts": [{}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBatchUpdate:
    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "updateResult": {
                            "people/c1": {
                                "person": {"resourceName": "people/c1", "etag": "E2"}
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.batch_update_contacts",
            {
                "contacts": [
                    {"resource_name": "people/c1", "etag": "E1", "family_name": "Ng"},
                    {"resource_name": "people/c2", "etag": "E3", "given_name": "Al"},
                ]
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{PEOPLE_BASE}/people:batchUpdateContacts"
        body = call.kwargs["json"]
        assert body["updateMask"] == "names"
        assert body["contacts"] == {
            "people/c1": {"names": [{"familyName": "Ng"}], "etag": "E1"},
            "people/c2": {"names": [{"givenName": "Al"}], "etag": "E3"},
        }
        assert result["update_result"]["people/c1"]["person"]["etag"] == "E2"

    def test_mixed_fields_rejected_without_explicit_mask(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.batch_update_contacts",
                {
                    "contacts": [
                        {
                            "resource_name": "people/c1",
                            "etag": "E1",
                            "family_name": "N",
                        },
                        {"resource_name": "people/c2", "etag": "E2", "phones": ["+1"]},
                    ]
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "update_person_fields" in exc.value.message
        session.request.assert_not_called()

    def test_explicit_mask_passthrough(self):
        session = fake_session([FakeResponse(200, json_body={"updateResult": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "google_contacts.batch_update_contacts",
            {
                "contacts": [
                    {"resource_name": "people/c1", "etag": "E1", "family_name": "N"},
                    {"resource_name": "people/c2", "etag": "E2", "phones": ["+1"]},
                ],
                "update_person_fields": "names,phoneNumbers",
                "read_mask": "names",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["updateMask"] == "names,phoneNumbers"
        assert body["readMask"] == "names"
        assert body["contacts"]["people/c2"] == {
            "phoneNumbers": [{"value": "+1"}],
            "etag": "E2",
        }

    def test_duplicate_resource_name_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.batch_update_contacts",
                {
                    "contacts": [
                        {"resource_name": "people/c1", "etag": "E1", "given_name": "A"},
                        {"resource_name": "people/c1", "etag": "E1", "given_name": "B"},
                    ]
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_over_200_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        contacts = [
            {"resource_name": f"people/c{i}", "etag": "E", "given_name": "A"}
            for i in range(201)
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.batch_update_contacts",
                {"contacts": contacts},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_etag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.batch_update_contacts",
                {"contacts": [{"resource_name": "people/c1", "given_name": "A"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBatchDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.batch_delete_contacts",
            {"resource_names": ["people/c1", "people/c2"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{PEOPLE_BASE}/people:batchDeleteContacts"
        assert call.kwargs["json"] == {"resourceNames": ["people/c1", "people/c2"]}
        assert result == {
            "deleted": True,
            "resource_names": ["people/c1", "people/c2"],
        }


# ---- photos -----------------------------------------------------------------


class TestContactPhoto:
    def test_update_photo(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "person": {
                            "resourceName": "people/c1",
                            "photos": [{"url": "https://lh3/x"}],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.update_contact_photo",
            {"resource_name": "people/c1", "photo_bytes_base64": "aGVsbG8="},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{PEOPLE_BASE}/people/c1:updateContactPhoto"
        assert call.kwargs["json"] == {
            "photoBytes": "aGVsbG8=",
            "personFields": DEFAULT_PERSON_FIELDS,
        }
        assert result["contact"]["photo_urls"] == ["https://lh3/x"]

    def test_update_photo_rejects_bad_base64(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "google_contacts.update_contact_photo",
                {"resource_name": "people/c1", "photo_bytes_base64": "not base64!"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_delete_photo(self):
        session = fake_session(
            [FakeResponse(200, json_body={"person": {"resourceName": "people/c1"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.delete_contact_photo",
            {"resource_name": "people/c1", "person_fields": "photos"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{PEOPLE_BASE}/people/c1:deleteContactPhoto"
        assert call.kwargs["params"] == {"personFields": "photos"}
        assert result["contact"]["resource_name"] == "people/c1"


# ---- batch get groups -------------------------------------------------------


class TestBatchGetGroups:
    def test_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "responses": [
                            {
                                "requestedResourceName": "contactGroups/a",
                                "status": {"code": 0},
                                "contactGroup": {
                                    "resourceName": "contactGroups/a",
                                    "name": "Family",
                                },
                            },
                            {
                                "requestedResourceName": "contactGroups/b",
                                "status": {"code": 5},
                            },
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "google_contacts.batch_get_groups",
            {
                "resource_names": ["contactGroups/a", "contactGroups/b"],
                "max_members": 10,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{PEOPLE_BASE}/contactGroups:batchGet"
        assert call.kwargs["params"] == [
            ("resourceNames", "contactGroups/a"),
            ("resourceNames", "contactGroups/b"),
            ("maxMembers", "10"),
        ]
        assert result["responses"][0]["group"]["name"] == "Family"
        assert result["responses"][1]["group"] is None


# ---- capability declarations ------------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_has_handler_and_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        listed = {c for o in _SCOPE_OPTIONS for c in o["capabilities"]}
        adapter = GoogleContactsAdapter(client_id="cid", client_secret="csec")
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {"resource_name": 1}, {})
            assert "unknown capability" not in exc.value.message


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verify_lists_one_contact(self):
        session = fake_session([FakeResponse(200, json_body={"connections": []})])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "google_contacts.list_contacts"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{PEOPLE_BASE}/people/me/connections")
        assert call.kwargs["params"]["pageSize"] == "1"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_refresh_failure_is_invalid_token_without_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)

        result = adapter.verify({"access_token": "old", "expires_at": 0})

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 0

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "google_contacts.list_contacts"
        )
        assert not cap.get("destructive", False)
