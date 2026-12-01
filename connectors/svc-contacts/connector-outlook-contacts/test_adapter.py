"""Tests for the Outlook Contacts (Microsoft Graph) adapter."""

import time
from datetime import datetime, timedelta, timezone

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

from adapter import OutlookContactsAdapter


def _build_graph(session) -> GraphClient:
    token = OAuth2Token(access_token="tkn", expires_at=time.time() + 3600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http)


def _adapter_with(session) -> OutlookContactsAdapter:
    adapter = OutlookContactsAdapter(client_id="cid", client_secret="csec")
    adapter._graph_client_factory = lambda **_kw: _build_graph(session)
    return adapter


def _credentials() -> dict:
    return {"access_token": "tkn", "token_type": "Bearer", "expires_in": 3600}


# ---- list_contacts ----------------------------------------------------------


class TestListContacts:
    def test_returns_stripped_contacts(self):
        body = load_fixture(__file__, "list_contacts.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.list_contacts", {}, _credentials())

        assert len(result["contacts"]) == 2
        first = result["contacts"][0]
        assert first["display_name"] == "Alice Roberts"
        assert first["emails"] == [{"address": "alice@example.com", "name": "Alice"}]
        assert first["mobile_phone"] == "+1-555-0101"

    def test_default_path(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook_contacts.list_contacts", {}, _credentials())
        url = session.request.call_args.args[1]
        assert "/me/contacts" in url
        assert "/me/contactFolders" not in url

    def test_folder_path(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.list_contacts",
            {"folder_id": "f1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/contactFolders/f1/contacts" in url

    def test_search_strips_orderby(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.list_contacts",
            {"search": "alice"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["$search"] == '"alice"'
        assert "$orderby" not in params


# ---- get_contact ------------------------------------------------------------


class TestGetContact:
    def test_returns_contact(self):
        c = {
            "id": "c1",
            "displayName": "Alice",
            "emailAddresses": [{"address": "a@x.com"}],
        }
        session = fake_session([FakeResponse(200, json_body=c)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_contact",
            {"contact_id": "c1"},
            _credentials(),
        )
        assert result["contact"]["id"] == "c1"
        assert result["contact"]["display_name"] == "Alice"

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.get_contact",
                {"contact_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- list_folders -----------------------------------------------------------


class TestListFolders:
    def test_returns_folders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "f1",
                                "displayName": "Friends",
                                "parentFolderId": "p1",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.list_folders", {}, _credentials())
        assert result["folders"][0]["display_name"] == "Friends"


# ---- create_contact ---------------------------------------------------------


class TestCreateContact:
    def test_minimal_with_emails(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "newid",
                        "displayName": "Alice",
                        "emailAddresses": [{"address": "a@x.com"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_contact",
            {"display_name": "Alice", "emails": ["a@x.com"]},
            _credentials(),
        )
        assert result["contact"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["displayName"] == "Alice"
        assert body["emailAddresses"] == [{"address": "a@x.com"}]

    def test_email_object_form(self):
        session = fake_session([FakeResponse(201, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_contact",
            {
                "given_name": "A",
                "emails": [{"address": "a@x.com", "name": "Ace"}],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["emailAddresses"] == [{"address": "a@x.com", "name": "Ace"}]

    def test_no_minimal_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.create_contact",
                {"company_name": "Acme"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_email_slot_alone_is_enough(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "x",
                        "primaryEmailAddress": {"address": "p@x.com"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_contact",
            {"primary_email": "p@x.com"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/me/contacts")
        assert call.kwargs["json"] == {"primaryEmailAddress": {"address": "p@x.com"}}
        assert result["contact"]["primary_email"] == {
            "address": "p@x.com",
            "name": None,
        }

    def test_address_normalized(self):
        session = fake_session([FakeResponse(201, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_contact",
            {
                "display_name": "X",
                "home_address": {
                    "street": "1 Main",
                    "city": "Springfield",
                    "postal_code": "00000",
                    "country": "US",
                },
            },
            _credentials(),
        )
        addr = session.request.call_args.kwargs["json"]["homeAddress"]
        assert addr["postalCode"] == "00000"
        assert addr["countryOrRegion"] == "US"

    def test_folder_path(self):
        session = fake_session([FakeResponse(201, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_contact",
            {"display_name": "X", "folder_id": "f1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/me/contactFolders/f1/contacts" in url


# ---- update_contact ---------------------------------------------------------


class TestUpdateContact:
    def test_partial_patch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "c1", "displayName": "Alice", "jobTitle": "CEO"},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.update_contact",
            {"contact_id": "c1", "job_title": "CEO"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"jobTitle": "CEO"}

    def test_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.update_contact",
                {"contact_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- delete_contact ---------------------------------------------------------


class TestDeleteContact:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delete_contact",
            {"contact_id": "c1"},
            _credentials(),
        )
        assert result == {"deleted": True, "contact_id": "c1"}


# ---- photo ----------------------------------------------------------------


class TestContactPhoto:
    def test_get_photo(self):
        import base64

        body = b"\x89PNG\r\n"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="",
                    headers={"Content-Type": "image/png"},
                    content=body,
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_contact_photo",
            {"contact_id": "c1"},
            _credentials(),
        )
        assert result["content_type"] == "image/png"
        assert base64.b64decode(result["photo_bytes_base64"]) == body

    def test_set_photo(self):
        import base64

        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.set_contact_photo",
            {
                "contact_id": "c1",
                "photo_bytes_base64": base64.b64encode(b"jpeg-bytes").decode(),
                "content_type": "image/jpeg",
            },
            _credentials(),
        )
        assert result == {"updated": True, "contact_id": "c1"}
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Content-Type"] == "image/jpeg"
        assert kwargs["data"] == b"jpeg-bytes"


# ---- delta_contacts ---------------------------------------------------------


class TestDeltaContacts:
    def test_first_call(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "c1", "displayName": "X"}],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/contacts/delta?token=T",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.delta_contacts", {}, _credentials())
        assert len(result["contacts"]) == 1
        assert "token=T" in result["next_delta_link"]

    def test_subsequent(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": "https://graph.microsoft.com/v1.0/me/contacts/delta?token=T2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        prev = "https://graph.microsoft.com/v1.0/me/contacts/delta?token=T1"
        adapter.execute(
            "outlook_contacts.delta_contacts",
            {"delta_link": prev},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == prev


# ---- path and link hardening ------------------------------------------------


class TestPathHardening:
    def test_contact_id_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "a/b"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.get_contact",
            {"contact_id": "a/b?x=1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{GRAPH_BASE}/me/contacts/a%2Fb%3Fx%3D1"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.delete_contact",
                {"contact_id": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delta_link_must_be_graph(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.delta_contacts",
                {"delta_link": "https://evil.example.com/v1.0/me/contacts/delta"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_next_link_must_be_graph(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.list_contacts",
                {"next_link": "https://graph.microsoft.com.evil.com/x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- contacts: extra fields, paging, purge, photo metadata -----------------


class TestContactExtras:
    def test_extra_fields_round_trip(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "c9",
                        "department": "R&D",
                        "imAddresses": ["sip:a@x.com"],
                        "children": ["Kim"],
                        "fileAs": "Roberts, Alice",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_contact",
            {
                "display_name": "Alice",
                "department": "R&D",
                "office_location": "B1",
                "im_addresses": ["sip:a@x.com"],
                "children": ["Kim"],
                "file_as": "Roberts, Alice",
                "yomi_surname": "ロバーツ",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["department"] == "R&D"
        assert body["officeLocation"] == "B1"
        assert body["imAddresses"] == ["sip:a@x.com"]
        assert body["children"] == ["Kim"]
        assert body["fileAs"] == "Roberts, Alice"
        assert body["yomiSurname"] == "ロバーツ"
        contact = result["contact"]
        assert contact["department"] == "R&D"
        assert contact["im_addresses"] == ["sip:a@x.com"]
        assert contact["file_as"] == "Roberts, Alice"

    def test_email_slots_and_change_key(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "changeKey": "EQAAABYAAAA",
                        "primaryEmailAddress": {"address": "a@x.com", "name": "A"},
                        "secondaryEmailAddress": {"address": "b@x.com"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.update_contact",
            {
                "contact_id": "c1",
                "primary_email": {"address": "a@x.com", "name": "A"},
                "secondary_email": "b@x.com",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{GRAPH_BASE}/me/contacts/c1"
        assert call.kwargs["json"] == {
            "primaryEmailAddress": {"address": "a@x.com", "name": "A"},
            "secondaryEmailAddress": {"address": "b@x.com"},
        }
        contact = result["contact"]
        assert contact["change_key"] == "EQAAABYAAAA"
        assert contact["primary_email"] == {"address": "a@x.com", "name": "A"}
        assert contact["secondary_email"] == {"address": "b@x.com", "name": None}
        assert contact["tertiary_email"] is None

    def test_email_slot_requires_address(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.update_contact",
                {"contact_id": "c1", "tertiary_email": {"name": "No address"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_with_count(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [], "@odata.count": 42})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_contacts", {"count": True}, _credentials()
        )
        assert session.request.call_args.kwargs["params"]["$count"] == "true"
        assert result["total_count"] == 42

    def test_list_without_count_omits_total(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.list_contacts", {}, _credentials())
        assert "$count" not in session.request.call_args.kwargs["params"]
        assert "total_count" not in result

    def test_default_select_includes_extra_fields(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("outlook_contacts.list_contacts", {}, _credentials())
        select = session.request.call_args.kwargs["params"]["$select"]
        assert "imAddresses" in select
        assert "department" in select
        assert "changeKey" in select
        for slot in (
            "primaryEmailAddress",
            "secondaryEmailAddress",
            "tertiaryEmailAddress",
        ):
            assert slot in select

    def test_list_follows_next_link(self):
        link = f"{GRAPH_BASE}/me/contacts?$skiptoken=abc"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"value": [{"id": "c3"}], "@odata.nextLink": None},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_contacts", {"next_link": link}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == link
        assert result["contacts"][0]["id"] == "c3"

    def test_permanent_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.permanent_delete_contact",
            {"contact_id": "c1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GRAPH_BASE}/me/contacts/c1/permanentDelete"
        assert result == {"deleted": True, "permanent": True, "contact_id": "c1"}

    def test_photo_metadata(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "240X240",
                        "height": 240,
                        "width": 240,
                        "@odata.mediaContentType": "image/jpeg",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_contact_photo_metadata",
            {"contact_id": "c1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{GRAPH_BASE}/me/contacts/c1/photo"
        assert result == {
            "photo": {
                "id": "240X240",
                "height": 240,
                "width": 240,
                "content_type": "image/jpeg",
            }
        }

    def test_delta_for_folder(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"value": [], "@odata.deltaLink": f"{GRAPH_BASE}/d"},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.delta_contacts", {"folder_id": "f1"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{GRAPH_BASE}/me/contactFolders/f1/contacts/delta"

    def test_delta_marks_removed_contacts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {"id": "c1", "displayName": "Kept"},
                            {"id": "c2", "@removed": {"reason": "deleted"}},
                        ],
                        "@odata.deltaLink": f"{GRAPH_BASE}/d",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delta_contacts", {"folder_id": "f1"}, _credentials()
        )
        kept, removed = result["contacts"]
        assert "removed" not in kept
        assert kept["display_name"] == "Kept"
        assert removed["id"] == "c2"
        assert removed["removed"] is True


# ---- capability catalog ----------------------------------------------------


class TestCapabilityCatalog:
    def test_every_capability_is_handled(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            with pytest.raises(Exception) as exc:
                adapter.execute(cap["capability_id"], {}, _credentials())
            assert "unknown capability" not in str(exc.value)

    def test_every_capability_has_a_scope_option(self):
        from capabilities import CAPABILITIES

        listed = {
            cid
            for cap in CAPABILITIES
            for opt in cap["scope_options"]
            for cid in opt["capabilities"]
        }
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed, cap["capability_id"]

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_every_param_has_a_description(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                assert prop.get("description"), f"{cap['capability_id']}.{name}"

    def test_reads_have_the_read_effect_and_writes_do_not(self):
        from capabilities import CAPABILITIES

        reads = ("list_", "get_", "delta_")
        for cap in CAPABILITIES:
            action = cap["capability_id"].split(".", 1)[1]
            is_read = action.startswith(reads)
            assert (cap["effect"] == "read") is is_read, cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        def walk(node):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    yield desc
                for v in node.values():
                    yield from walk(v)
            elif isinstance(node, list):
                for v in node:
                    yield from walk(v)

        for cap in CAPABILITIES:
            for desc in walk(cap["parameter_schema"]):
                assert len(desc) <= 100, desc
                assert "—" not in desc and "–" not in desc, desc


# ---- contact folders -------------------------------------------------------

_FOLDER = {"id": "f1", "displayName": "Friends", "parentFolderId": "root"}


class TestFolders:
    def test_list_folders_paging(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [_FOLDER],
                        "@odata.nextLink": f"{GRAPH_BASE}/me/contactFolders?$skip=10",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_folders", {"top": 10, "skip": 5}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"$top": "10", "$skip": "5"}
        assert result["next_link"].endswith("$skip=10")

    def test_get_folder(self):
        session = fake_session([FakeResponse(200, json_body=_FOLDER)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_folder", {"folder_id": "f1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me/contactFolders/f1")
        assert result == {
            "folder": {
                "id": "f1",
                "display_name": "Friends",
                "parent_folder_id": "root",
            }
        }

    def test_list_child_folders(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_FOLDER]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_child_folders", {"folder_id": "p1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me/contactFolders/p1/childFolders")
        assert call.kwargs["params"]["$top"] == "50"
        assert result["folders"][0]["id"] == "f1"
        assert result["next_link"] is None

    def test_create_top_level_folder(self):
        session = fake_session([FakeResponse(201, json_body=_FOLDER)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_folder",
            {"display_name": "Friends"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/me/contactFolders")
        assert call.kwargs["json"] == {"displayName": "Friends"}
        assert result["folder"]["display_name"] == "Friends"

    def test_create_child_folder(self):
        session = fake_session([FakeResponse(201, json_body=_FOLDER)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_folder",
            {"display_name": "Friends", "parent_folder_id": "p1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{GRAPH_BASE}/me/contactFolders/p1/childFolders"

    def test_create_folder_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("outlook_contacts.create_folder", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_folder(self):
        session = fake_session([FakeResponse(200, json_body=_FOLDER)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.update_folder",
            {"folder_id": "f1", "display_name": "Pals", "parent_folder_id": "p2"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/me/contactFolders/f1")
        assert call.kwargs["json"] == {"displayName": "Pals", "parentFolderId": "p2"}

    def test_update_folder_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.update_folder", {"folder_id": "f1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_folder(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delete_folder", {"folder_id": "f1"}, _credentials()
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/me/contactFolders/f1",
        )
        assert result == {"deleted": True, "folder_id": "f1"}

    def test_permanent_delete_folder(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.permanent_delete_folder",
            {"folder_id": "f1"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "POST",
            f"{GRAPH_BASE}/me/contactFolders/f1/permanentDelete",
        )
        assert result == {"deleted": True, "permanent": True, "folder_id": "f1"}

    def test_delta_folders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            _FOLDER,
                            {"id": "f2", "@removed": {"reason": "deleted"}},
                        ],
                        "@odata.deltaLink": f"{GRAPH_BASE}/me/contactFolders/delta?t=1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.delta_folders", {}, _credentials())
        assert (
            session.request.call_args.args[1] == f"{GRAPH_BASE}/me/contactFolders/delta"
        )
        assert result["folders"][1] == {
            "id": "f2",
            "display_name": None,
            "parent_folder_id": None,
            "removed": True,
        }
        assert result["next_delta_link"].endswith("t=1")


# ---- open extensions -------------------------------------------------------

_EXT = {
    "@odata.type": "#microsoft.graph.openTypeExtension",
    "id": "Microsoft.OutlookServices.OpenTypeExtension.Com.Contoso.Referral",
    "extensionName": "Com.Contoso.Referral",
    "companyName": "Wingtip Toys",
    "dealValue": 500050,
}

_EXT_STRIPPED = {
    "id": "Microsoft.OutlookServices.OpenTypeExtension.Com.Contoso.Referral",
    "extension_name": "Com.Contoso.Referral",
    "data": {"companyName": "Wingtip Toys", "dealValue": 500050},
}


class TestContactExtensions:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "extensions": [_EXT]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_contact_extensions",
            {"contact_id": "c1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me/contacts/c1")
        assert call.kwargs["params"] == {"$select": "id", "$expand": "extensions"}
        assert result == {"extensions": [_EXT_STRIPPED]}

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_EXT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_contact_extension",
            {"contact_id": "c1", "extension_name": "Com.Contoso.Referral"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{GRAPH_BASE}/me/contacts/c1/extensions/Com.Contoso.Referral"
        assert result == {"extension": _EXT_STRIPPED}

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=_EXT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_contact_extension",
            {
                "contact_id": "c1",
                "extension_name": "Com.Contoso.Referral",
                "data": {"companyName": "Wingtip Toys", "dealValue": 500050},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/me/contacts/c1/extensions")
        assert call.kwargs["json"] == {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": "Com.Contoso.Referral",
            "companyName": "Wingtip Toys",
            "dealValue": 500050,
        }
        assert result == {"extension": _EXT_STRIPPED}

    def test_create_rejects_reserved_keys(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.create_contact_extension",
                {
                    "contact_id": "c1",
                    "extension_name": "Com.X",
                    "data": {"@odata.type": "#microsoft.graph.user"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body=_EXT)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.update_contact_extension",
            {
                "contact_id": "c1",
                "extension_name": "Com.Contoso.Referral",
                "data": {"dealValue": 1},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == (
            "PATCH",
            f"{GRAPH_BASE}/me/contacts/c1/extensions/Com.Contoso.Referral",
        )
        assert call.kwargs["json"]["dealValue"] == 1
        assert call.kwargs["json"]["extensionName"] == "Com.Contoso.Referral"

    def test_update_needs_data(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.update_contact_extension",
                {"contact_id": "c1", "extension_name": "Com.X", "data": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delete_contact_extension",
            {"contact_id": "c1", "extension_name": "Com.X"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/me/contacts/c1/extensions/Com.X",
        )
        assert result == {
            "deleted": True,
            "contact_id": "c1",
            "extension_name": "Com.X",
        }


# ---- extended properties ---------------------------------------------------

_PROP = "String {66f5a359-4659-4830-9070-00047ec6ac6e} Name Color"


class TestExtendedProperties:
    def test_get_single_value(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "singleValueExtendedProperties": [
                            {"id": _PROP, "value": "Green"}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_contact_extended_property",
            {"contact_id": "c1", "property_id": _PROP},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me/contacts/c1")
        assert call.kwargs["params"]["$expand"] == (
            f"singleValueExtendedProperties($filter=id eq '{_PROP}')"
        )
        assert result == {"property": {"id": _PROP, "value": "Green"}}

    def test_get_escapes_quotes_and_handles_missing(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_folder_extended_property",
            {
                "folder_id": "f1",
                "property_id": "String 0x1 Name it's",
                "multi_value": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{GRAPH_BASE}/me/contactFolders/f1"
        assert call.kwargs["params"]["$expand"] == (
            "multiValueExtendedProperties($filter=id eq 'String 0x1 Name it''s')"
        )
        assert result == {"property": None}

    def test_set_single_value(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.set_contact_extended_property",
            {"contact_id": "c1", "property_id": _PROP, "value": "Green"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/me/contacts/c1")
        assert call.kwargs["json"] == {
            "singleValueExtendedProperties": [{"id": _PROP, "value": "Green"}]
        }
        assert result == {"updated": True, "property_id": _PROP}

    def test_set_multi_value_on_folder(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.set_folder_extended_property",
            {"folder_id": "f1", "property_id": _PROP, "values": ["a", "b"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/me/contactFolders/f1")
        assert call.kwargs["json"] == {
            "multiValueExtendedProperties": [{"id": _PROP, "value": ["a", "b"]}]
        }

    def test_set_requires_exactly_one_value_form(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.set_contact_extended_property",
                {
                    "contact_id": "c1",
                    "property_id": _PROP,
                    "value": "x",
                    "values": ["y"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- master categories -----------------------------------------------------

_CATEGORY = {"id": "cat1", "displayName": "Clients", "color": "preset2"}


class TestCategories:
    def test_list_follows_pages(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [_CATEGORY],
                        "@odata.nextLink": f"{GRAPH_BASE}/me/outlook/masterCategories?p=2",
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "cat2", "displayName": "VIP", "color": "none"}]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.list_categories", {}, _credentials())
        first = session.request.call_args_list[0]
        assert first.args == ("GET", f"{GRAPH_BASE}/me/outlook/masterCategories")
        assert result == {
            "categories": [
                {"id": "cat1", "display_name": "Clients", "color": "preset2"},
                {"id": "cat2", "display_name": "VIP", "color": "none"},
            ]
        }

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_CATEGORY)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_category", {"category_id": "cat1"}, _credentials()
        )
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/me/outlook/masterCategories/cat1",
        )
        assert result["category"]["display_name"] == "Clients"

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=_CATEGORY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_category",
            {"display_name": "Clients", "color": "preset2"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/me/outlook/masterCategories")
        assert call.kwargs["json"] == {"displayName": "Clients", "color": "preset2"}

    def test_create_rejects_bad_color(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.create_category",
                {"display_name": "X", "color": "red"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_color(self):
        session = fake_session([FakeResponse(200, json_body=_CATEGORY)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.update_category",
            {"category_id": "cat1", "color": "preset9"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/me/outlook/masterCategories/cat1")
        assert call.kwargs["json"] == {"color": "preset9"}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delete_category", {"category_id": "cat1"}, _credentials()
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result == {"deleted": True, "category_id": "cat1"}


# ---- profile ---------------------------------------------------------------


class TestGetMe:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "displayName": "Alice Roberts",
                        "mail": "alice@example.com",
                        "userPrincipalName": "alice@example.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("outlook_contacts.get_me", {}, _credentials())
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me")
        assert "userPrincipalName" in call.kwargs["params"]["$select"]
        assert result["user"]["id"] == "u1"
        assert result["user"]["display_name"] == "Alice Roberts"
        assert result["user"]["mail"] == "alice@example.com"


# ---- change notifications --------------------------------------------------

_SUB = {
    "id": "s1",
    "resource": "me/contacts",
    "changeType": "created,updated",
    "notificationUrl": "https://hooks.example.com/graph",
    "expirationDateTime": "2026-11-01T00:00:00Z",
    "clientState": "s3cret-state",
}


def _assert_expires_in(stamp: str, minutes: int) -> None:
    expires = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.0000000Z").replace(
        tzinfo=timezone.utc
    )
    expected = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    assert abs((expires - expected).total_seconds()) < 60


class TestSubscriptions:
    def test_create_default_folder(self):
        session = fake_session([FakeResponse(201, json_body=_SUB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.create_subscription",
            {
                "notification_url": "https://hooks.example.com/graph",
                "change_types": ["created", "updated"],
                "expiration_minutes": 60,
                "client_state": "s3cret-state",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/subscriptions")
        body = call.kwargs["json"]
        assert body["resource"] == "me/contacts"
        assert body["changeType"] == "created,updated"
        assert body["notificationUrl"] == "https://hooks.example.com/graph"
        assert body["clientState"] == "s3cret-state"
        _assert_expires_in(body["expirationDateTime"], 60)
        sub = result["subscription"]
        assert sub["id"] == "s1"
        assert sub["change_types"] == ["created", "updated"]
        assert sub["has_client_state"] is True
        assert "s3cret-state" not in str(result)

    def test_create_folder_resource(self):
        session = fake_session([FakeResponse(201, json_body=_SUB)])
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.create_subscription",
            {"notification_url": "https://h.example.com", "folder_id": "f1"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["resource"] == "me/contactFolders/f1/contacts"
        assert body["changeType"] == "created,updated,deleted"

    def test_create_requires_https(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.create_subscription",
                {"notification_url": "http://h.example.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_unknown_change_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.create_subscription",
                {
                    "notification_url": "https://h.example.com",
                    "change_types": ["moved"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_filters_to_contact_resources(self):
        mail_sub = {**_SUB, "id": "s2", "resource": "me/mailFolders('inbox')/messages"}
        session = fake_session(
            [FakeResponse(200, json_body={"value": [_SUB, mail_sub]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.list_subscriptions", {}, _credentials()
        )
        assert session.request.call_args.args == ("GET", f"{GRAPH_BASE}/subscriptions")
        assert [s["id"] for s in result["subscriptions"]] == ["s1"]
        assert "s3cret-state" not in str(result)

    def test_renew(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_SUB),
                FakeResponse(200, json_body=_SUB),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "outlook_contacts.renew_subscription",
            {"subscription_id": "s1", "expiration_minutes": 120},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/subscriptions/s1")
        assert set(call.kwargs["json"]) == {"expirationDateTime"}
        _assert_expires_in(call.kwargs["json"]["expirationDateTime"], 120)

    def test_expiration_defaults_to_and_clamps_at_max(self):
        session = fake_session(
            [
                FakeResponse(201, json_body=_SUB),
                FakeResponse(201, json_body=_SUB),
            ]
        )
        adapter = _adapter_with(session)
        url = "https://hooks.example.com/graph"
        adapter.execute(
            "outlook_contacts.create_subscription",
            {"notification_url": url},
            _credentials(),
        )
        default = session.request.call_args.kwargs["json"]["expirationDateTime"]
        adapter.execute(
            "outlook_contacts.create_subscription",
            {"notification_url": url, "expiration_minutes": 50000},
            _credentials(),
        )
        clamped = session.request.call_args.kwargs["json"]["expirationDateTime"]
        _assert_expires_in(default, 10080)
        _assert_expires_in(clamped, 10080)

    def test_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body=_SUB), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.delete_subscription",
            {"subscription_id": "s1"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/subscriptions/s1",
        )
        assert result == {"deleted": True, "subscription_id": "s1"}

    def test_delete_refuses_non_contact_subscription(self):
        mail_sub = {**_SUB, "resource": "me/messages"}
        session = fake_session([FakeResponse(200, json_body=mail_sub)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "outlook_contacts.delete_subscription",
                {"subscription_id": "s1"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_reauthorize(self):
        session = fake_session(
            [FakeResponse(200, json_body=_SUB), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.reauthorize_subscription",
            {"subscription_id": "s1"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "POST",
            f"{GRAPH_BASE}/subscriptions/s1/reauthorize",
        )
        assert result == {"reauthorized": True, "subscription_id": "s1"}

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_SUB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "outlook_contacts.get_subscription",
            {"subscription_id": "s1"},
            _credentials(),
        )
        assert result["subscription"]["resource"] == "me/contacts"
        assert "s3cret-state" not in str(result)


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "outlook_contacts.list_folders"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/me/contactFolders")
        assert call.kwargs["params"]["$top"] == "1"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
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
            if c["capability_id"] == "outlook_contacts.list_folders"
        )
        assert not cap.get("destructive")
