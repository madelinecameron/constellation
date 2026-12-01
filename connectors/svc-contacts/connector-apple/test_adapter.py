"""Tests for the Apple Contacts (CardDAV) adapter."""

import base64

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    AppleContactsAdapter,
    WebDAVClient,
    build_vcard,
    _parse_vcard,
)
from capabilities import CAPABILITIES


def _credentials() -> dict:
    return {"username": "user@example.com", "password": "abcd-efgh-ijkl-mnop"}


def _bind(session) -> AppleContactsAdapter:
    adapter = AppleContactsAdapter()

    def _client(credentials, base_url=None):
        client = WebDAVClient(
            "https://contacts.icloud.com",
            credentials["username"],
            credentials["password"],
        )
        client.http = HTTPClient(
            base_url="", session=session, backoff_base=0, backoff_max=0
        )
        return client

    adapter._client = _client  # type: ignore[assignment]
    return adapter


HOME_SET = "https://p01-contacts.icloud.com/123456789/carddavhome/"
BOOK_URL = "https://p01-contacts.icloud.com/123456789/carddavhome/card/"

ADDRESSBOOK_PROPFIND_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"
             xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{home}</href>
    <propstat>
      <prop>
        <displayname>Card</displayname>
        <resourcetype><collection/></resourcetype>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{book}</href>
    <propstat>
      <prop>
        <displayname>Contacts</displayname>
        <resourcetype><collection/><card:addressbook/></resourcetype>
        <card:addressbook-description>Personal address book</card:addressbook-description>
        <cs:getctag>CTAG-7</cs:getctag>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>""".format(home=HOME_SET, book=BOOK_URL)


VCARD_3 = (
    "BEGIN:VCARD\r\n"
    "VERSION:3.0\r\n"
    "UID:c1@constellation\r\n"
    "FN:Alice Roberts\r\n"
    "N:Roberts;Alice;Q;;\r\n"
    "EMAIL;TYPE=HOME:alice@example.com\r\n"
    "TEL;TYPE=CELL:+15550100\r\n"
    "ADR;TYPE=HOME:;;1 Pine St;Portland;OR;97201;USA\r\n"
    "ORG:Acme Co\r\n"
    "TITLE:Engineer\r\n"
    "END:VCARD\r\n"
)


def _addressbook_query_xml(vcard_body: str, href: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">'
        f"<response><href>{href}</href><propstat>"
        '<prop><getetag>"etag-1"</getetag>'
        f"<card:address-data>{vcard_body}</card:address-data></prop>"
        "<status>HTTP/1.1 200 OK</status></propstat></response>"
        "</multistatus>"
    )


SYNC_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:">
  <response>
    <href>{book}c1.vcf</href>
    <propstat>
      <prop><getetag>"E2"</getetag></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{book}old.vcf</href>
    <status>HTTP/1.1 404 Not Found</status>
  </response>
  <sync-token>https://example.com/sync/9</sync-token>
</multistatus>""".format(book=BOOK_URL)


# ---- list_addressbooks ------------------------------------------------------


class TestListAddressbooks:
    def test_with_supplied_home_set(self):
        session = fake_session([FakeResponse(207, text=ADDRESSBOOK_PROPFIND_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.list_addressbooks",
            {"addressbook_home_set": HOME_SET},
            _credentials(),
        )
        assert len(result["addressbooks"]) == 1
        book = result["addressbooks"][0]
        assert book["url"] == BOOK_URL
        assert book["display_name"] == "Contacts"
        assert book["ctag"] == "CTAG-7"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"].startswith("Basic ")

    def test_missing_credentials(self):
        adapter = AppleContactsAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.list_addressbooks",
                {"addressbook_home_set": HOME_SET},
                {},
            )
        assert exc.value.code == INVALID_TOKEN


# ---- list_contacts ----------------------------------------------------------


class TestListContacts:
    def test_parses_vcards(self):
        session = fake_session(
            [
                FakeResponse(
                    207, text=_addressbook_query_xml(VCARD_3, f"{BOOK_URL}c1.vcf")
                )
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.list_contacts",
            {"addressbook_url": BOOK_URL},
            _credentials(),
        )
        assert len(result["contacts"]) == 1
        c = result["contacts"][0]
        assert c["full_name"] == "Alice Roberts"
        assert c["given_name"] == "Alice"
        assert c["family_name"] == "Roberts"
        assert c["emails"][0]["address"] == "alice@example.com"
        assert c["emails"][0]["type"] == "home"
        assert c["phones"][0]["number"] == "+15550100"
        assert c["addresses"][0]["postal_code"] == "97201"
        assert c["organization"] == "Acme Co"
        assert c["etag"] == '"etag-1"'
        # REPORT method
        call = session.request.call_args
        assert call.args[0] == "REPORT"
        body = call.kwargs["data"].decode("utf-8")
        assert "addressbook-query" in body

    def test_requires_addressbook_url(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_contacts.list_contacts", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- get_contact ------------------------------------------------------------


class TestGetContact:
    def test_get(self):
        session = fake_session(
            [FakeResponse(200, text=VCARD_3, headers={"ETag": '"E1"'})]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.get_contact",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["contact"]["full_name"] == "Alice Roberts"
        assert result["etag"] == '"E1"'
        assert result["raw_vcard"] == VCARD_3

    def test_404(self):
        session = fake_session([FakeResponse(404, text="missing")])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.get_contact",
                {"contact_url": f"{BOOK_URL}none.vcf"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- create_contact ---------------------------------------------------------


class TestCreate:
    def test_minimal(self):
        session = fake_session([FakeResponse(201, text="", headers={"ETag": '"new"'})])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.create_contact",
            {
                "addressbook_url": BOOK_URL,
                "uid": "bob",
                "given_name": "Bob",
                "family_name": "Smith",
                "emails": [{"address": "bob@example.com", "type": "work"}],
                "phones": ["+1-555-0123"],
            },
            _credentials(),
        )
        assert result["url"] == f"{BOOK_URL}bob.vcf"
        assert result["etag"] == '"new"'
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["headers"]["If-None-Match"] == "*"
        body = call.kwargs["data"].decode("utf-8")
        assert "BEGIN:VCARD" in body
        assert "FN:Bob Smith" in body
        assert "EMAIL;TYPE=WORK:bob@example.com" in body
        assert "TEL:+1-555-0123" in body

    def test_missing_addressbook_url(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_contacts.create_contact", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_no_name(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.create_contact",
                {"addressbook_url": BOOK_URL},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- update_contact ---------------------------------------------------------


class TestUpdate:
    def test_get_then_put_with_if_match(self):
        session = fake_session(
            [
                FakeResponse(200, text=VCARD_3, headers={"ETag": '"old"'}),
                FakeResponse(204, text="", headers={"ETag": '"new"'}),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.update_contact",
            {
                "contact_url": f"{BOOK_URL}c1.vcf",
                "title": "Senior Engineer",
            },
            _credentials(),
        )
        assert result["etag"] == '"new"'
        put_call = session.request.call_args_list[1]
        assert put_call.args[0] == "PUT"
        assert put_call.kwargs["headers"]["If-Match"] == '"old"'
        body = put_call.kwargs["data"].decode("utf-8")
        assert "TITLE:Senior Engineer" in body
        # Existing FN preserved.
        assert "FN:Alice Roberts" in body


# ---- delete_contact ---------------------------------------------------------


class TestDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.delete_contact",
            {"contact_url": f"{BOOK_URL}c1.vcf", "etag": '"E"'},
            _credentials(),
        )
        assert result == {"deleted": True, "url": f"{BOOK_URL}c1.vcf"}
        assert session.request.call_args.kwargs["headers"]["If-Match"] == '"E"'


# ---- search_contacts --------------------------------------------------------


class TestSearch:
    def test_sends_prop_filter(self):
        session = fake_session(
            [
                FakeResponse(
                    207, text=_addressbook_query_xml(VCARD_3, f"{BOOK_URL}c1.vcf")
                )
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.search_contacts",
            {
                "addressbook_url": BOOK_URL,
                "query": "alice",
                "prop": "EMAIL",
            },
            _credentials(),
        )
        assert len(result["contacts"]) == 1
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "prop-filter" in body
        assert 'name="EMAIL"' in body
        assert "alice" in body

    def test_multiple_filters_allof_with_limit(self):
        truncated_xml = _addressbook_query_xml(VCARD_3, f"{BOOK_URL}c1.vcf").replace(
            "</multistatus>",
            f"<response><href>{BOOK_URL}</href>"
            "<status>HTTP/1.1 507 Insufficient Storage</status></response>"
            "</multistatus>",
        )
        session = fake_session([FakeResponse(207, text=truncated_xml)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.search_contacts",
            {
                "addressbook_url": BOOK_URL,
                "filters": [
                    {"prop": "ORG", "query": "Acme & Co"},
                    {
                        "prop": "email",
                        "query": "@example.com",
                        "match_type": "ends-with",
                        "negate": True,
                    },
                ],
                "test": "allof",
                "limit": 25,
            },
            _credentials(),
        )
        assert result["truncated"] is True
        assert [c["url"] for c in result["contacts"]] == [f"{BOOK_URL}c1.vcf"]
        call = session.request.call_args
        assert call.args[:2] == ("REPORT", BOOK_URL)
        assert call.kwargs["headers"]["Depth"] == "1"
        body = call.kwargs["data"].decode("utf-8")
        assert '<card:filter test="allof">' in body
        assert 'name="ORG"' in body
        assert "Acme &amp; Co" in body
        assert 'name="EMAIL"' in body
        assert 'match-type="ends-with" negate-condition="yes"' in body
        assert "<card:limit><card:nresults>25</card:nresults></card:limit>" in body

    def test_query_combines_with_filters_anyof(self):
        session = fake_session(
            [
                FakeResponse(
                    207, text=_addressbook_query_xml(VCARD_3, f"{BOOK_URL}c1.vcf")
                )
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.search_contacts",
            {
                "addressbook_url": BOOK_URL,
                "query": "alice",
                "filters": [{"prop": "NICKNAME", "query": "ali"}],
            },
            _credentials(),
        )
        assert result["truncated"] is False
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "<card:filter>" in body
        assert body.index('name="FN"') < body.index('name="NICKNAME"')
        assert "card:limit" not in body

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"filters": []},
            {"filters": [{"prop": 'X-EVIL" name="', "query": "a"}]},
            {"filters": [{"prop": "FN", "query": ""}]},
            {"filters": [{"query": "a", "match_type": "regex"}]},
            {"query": "a", "test": "noneof"},
            {"query": "a", "limit": 0},
            {"query": "a", "limit": "10"},
        ],
    )
    def test_rejects_bad_params(self, params):
        session = fake_session([])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.search_contacts",
                {"addressbook_url": BOOK_URL, **params},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- multiget_contacts -----------------------------------------------------


class TestMultiget:
    def test_batch_fetch(self):
        session = fake_session(
            [
                FakeResponse(
                    207, text=_addressbook_query_xml(VCARD_3, f"{BOOK_URL}c1.vcf")
                )
            ]
        )
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.multiget_contacts",
            {
                "addressbook_url": BOOK_URL,
                "contact_urls": [f"{BOOK_URL}c1.vcf"],
            },
            _credentials(),
        )
        assert len(result["contacts"]) == 1
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "addressbook-multiget" in body
        assert f"{BOOK_URL}c1.vcf" in body

    def test_requires_urls(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.multiget_contacts",
                {"addressbook_url": BOOK_URL, "contact_urls": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- sync_contacts ----------------------------------------------------------


class TestSync:
    def test_parses_changes_and_token(self):
        session = fake_session([FakeResponse(207, text=SYNC_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.sync_contacts",
            {"addressbook_url": BOOK_URL, "sync_token": "prev-token"},
            _credentials(),
        )
        assert result["sync_token"] == "https://example.com/sync/9"
        assert len(result["changes"]) == 2
        deletions = [c for c in result["changes"] if c.get("deleted")]
        assert len(deletions) == 1
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "sync-collection" in body
        assert "prev-token" in body

        assert result["truncated"] is False

    def test_limit_vcards_and_truncation(self):
        truncated_sync = f"""<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <response>
    <href>{BOOK_URL}c1.vcf</href>
    <propstat>
      <prop><getetag>"E3"</getetag><card:address-data>{VCARD_3}</card:address-data></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
  <response>
    <href>{BOOK_URL}</href>
    <status>HTTP/1.1 507 Insufficient Storage</status>
  </response>
  <sync-token>https://example.com/sync/10</sync-token>
</multistatus>"""
        session = fake_session([FakeResponse(207, text=truncated_sync)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.sync_contacts",
            {
                "addressbook_url": BOOK_URL,
                "sync_token": "https://example.com/sync/9?a=1&b=2",
                "limit": 1,
                "include_vcards": True,
            },
            _credentials(),
        )
        assert result["truncated"] is True
        assert result["sync_token"] == "https://example.com/sync/10"
        assert len(result["changes"]) == 1
        change = result["changes"][0]
        assert change["etag"] == '"E3"'
        assert change["full_name"] == "Alice Roberts"
        call = session.request.call_args
        assert call.args[:2] == ("REPORT", BOOK_URL)
        body = call.kwargs["data"].decode("utf-8")
        assert "<d:limit><d:nresults>1</d:nresults></d:limit>" in body
        assert "<card:address-data/>" in body
        assert "sync/9?a=1&amp;b=2" in body

    def test_rejects_out_of_range_limit(self):
        session = fake_session([])
        adapter = _bind(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "apple_contacts.sync_contacts",
                {"addressbook_url": BOOK_URL, "limit": 5000},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- Pure helpers ----------------------------------------------------------


class TestVCardHelpers:
    def test_build_round_trips(self):
        v = build_vcard(
            uid="x",
            given_name="Alice",
            family_name="Roberts",
            emails=["alice@example.com", {"address": "a2@x.com", "type": "work"}],
            phones=[{"number": "+1-555-0100", "type": "cell"}],
            addresses=[
                {
                    "type": "home",
                    "street": "1 Pine; St",
                    "city": "Portland",
                    "region": "OR",
                    "postal_code": "97201",
                    "country": "USA",
                }
            ],
            organization="Acme",
            title="Engineer",
            note="hi\nworld",
        )
        parsed = _parse_vcard(v)
        assert parsed["given_name"] == "Alice"
        assert parsed["family_name"] == "Roberts"
        assert parsed["full_name"] == "Alice Roberts"
        assert parsed["emails"][1]["type"] == "work"
        assert parsed["phones"][0]["number"] == "+1-555-0100"
        assert parsed["addresses"][0]["street"] == "1 Pine; St"
        assert parsed["addresses"][0]["postal_code"] == "97201"
        assert parsed["organization"] == "Acme"
        assert parsed["note"] == "hi\nworld"

    def test_build_requires_a_name(self):
        with pytest.raises(ExecutionError) as exc:
            build_vcard(uid="x")
        assert exc.value.code == BAD_REQUEST


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown_capability(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_contacts.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- get_principal ----------------------------------------------------------

PRINCIPAL_HREF = "/123456789/principal/"

WELL_KNOWN_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:">
  <response>
    <href>/</href>
    <propstat>
      <prop><current-user-principal><href>{PRINCIPAL_HREF}</href></current-user-principal></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""

PRINCIPAL_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <response>
    <href>{PRINCIPAL_HREF}</href>
    <propstat>
      <prop>
        <displayname>Alice Roberts</displayname>
        <card:addressbook-home-set><href>{HOME_SET}</href></card:addressbook-home-set>
        <card:principal-address><href>{BOOK_URL}me.vcf</href></card:principal-address>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""


class TestGetPrincipal:
    def test_discovers_principal_and_reads_props(self):
        session = fake_session(
            [
                FakeResponse(207, text=WELL_KNOWN_XML),
                FakeResponse(207, text=PRINCIPAL_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute("apple_contacts.get_principal", {}, _credentials())
        assert result == {
            "principal_url": f"https://contacts.icloud.com{PRINCIPAL_HREF}",
            "display_name": "Alice Roberts",
            "addressbook_home_set": HOME_SET,
            "principal_address_url": f"{BOOK_URL}me.vcf",
        }
        well_known, principal = session.request.call_args_list
        assert well_known.args[:2] == (
            "PROPFIND",
            "https://contacts.icloud.com/.well-known/carddav",
        )
        assert principal.args[:2] == (
            "PROPFIND",
            f"https://contacts.icloud.com{PRINCIPAL_HREF}",
        )
        assert principal.kwargs["headers"]["Depth"] == "0"
        body = principal.kwargs["data"].decode("utf-8")
        assert "addressbook-home-set" in body
        assert "principal-address" in body


class TestVerify:
    def test_success_runs_get_principal_only(self):
        session = fake_session(
            [
                FakeResponse(207, text=WELL_KNOWN_XML),
                FakeResponse(207, text=PRINCIPAL_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "apple_contacts.get_principal"
        well_known, principal = session.request.call_args_list
        assert well_known.args[:2] == (
            "PROPFIND",
            "https://contacts.icloud.com/.well-known/carddav",
        )
        assert principal.args[:2] == (
            "PROPFIND",
            f"https://contacts.icloud.com{PRINCIPAL_HREF}",
        )

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _bind(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "apple_contacts.get_principal"
        )
        assert not cap.get("destructive")


# ---- get_me_card ------------------------------------------------------------

HOME_SET_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <response>
    <href>{PRINCIPAL_HREF}</href>
    <propstat>
      <prop><card:addressbook-home-set><href>{HOME_SET}</href></card:addressbook-home-set></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""

ME_CARD_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>/123456789/carddavhome/</href>
    <propstat>
      <prop><cs:me-card><href>/123456789/carddavhome/card/me.vcf</href></cs:me-card></prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
  </response>
</multistatus>"""

ME_CARD_MISSING_XML = """<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>/123456789/carddavhome/</href>
    <propstat>
      <prop><cs:me-card/></prop>
      <status>HTTP/1.1 404 Not Found</status>
    </propstat>
  </response>
</multistatus>"""


class TestGetMeCard:
    def test_with_supplied_home_set(self):
        session = fake_session([FakeResponse(207, text=ME_CARD_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.get_me_card",
            {"addressbook_home_set": HOME_SET},
            _credentials(),
        )
        assert result == {
            "addressbook_home_set": HOME_SET,
            "me_card_url": "https://contacts.icloud.com/123456789/carddavhome/card/me.vcf",
        }
        call = session.request.call_args
        assert call.args[:2] == ("PROPFIND", HOME_SET)
        assert call.kwargs["headers"]["Depth"] == "0"
        assert "me-card" in call.kwargs["data"].decode("utf-8")

    def test_discovers_home_set_and_handles_missing_property(self):
        session = fake_session(
            [
                FakeResponse(207, text=WELL_KNOWN_XML),
                FakeResponse(207, text=HOME_SET_XML),
                FakeResponse(207, text=ME_CARD_MISSING_XML),
            ]
        )
        adapter = _bind(session)
        result = adapter.execute("apple_contacts.get_me_card", {}, _credentials())
        assert result == {"addressbook_home_set": HOME_SET, "me_card_url": None}
        assert [c.args[0] for c in session.request.call_args_list] == ["PROPFIND"] * 3
        assert session.request.call_args_list[2].args[1] == HOME_SET


# ---- get_addressbook --------------------------------------------------------

ADDRESSBOOK_DETAILS_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"
             xmlns:cs="http://calendarserver.org/ns/">
  <response>
    <href>{BOOK_URL}</href>
    <propstat>
      <prop>
        <displayname>Contacts</displayname>
        <resourcetype><collection/><card:addressbook/></resourcetype>
        <cs:getctag>CTAG-9</cs:getctag>
        <sync-token>https://example.com/sync/42</sync-token>
        <card:max-resource-size>262144</card:max-resource-size>
        <card:supported-address-data>
          <card:address-data-type content-type="text/vcard" version="3.0"/>
        </card:supported-address-data>
        <current-user-privilege-set>
          <privilege><read/></privilege>
          <privilege><write/></privilege>
        </current-user-privilege-set>
      </prop>
      <status>HTTP/1.1 200 OK</status>
    </propstat>
    <propstat>
      <prop><quota-used-bytes/><card:addressbook-description/></prop>
      <status>HTTP/1.1 404 Not Found</status>
    </propstat>
  </response>
</multistatus>"""


class TestGetAddressbook:
    def test_reads_collection_props(self):
        session = fake_session([FakeResponse(207, text=ADDRESSBOOK_DETAILS_XML)])
        adapter = _bind(session)
        result = adapter.execute(
            "apple_contacts.get_addressbook",
            {"addressbook_url": BOOK_URL},
            _credentials(),
        )
        assert result["url"] == BOOK_URL
        assert result["is_addressbook"] is True
        assert result["display_name"] == "Contacts"
        assert result["ctag"] == "CTAG-9"
        assert result["sync_token"] == "https://example.com/sync/42"
        assert result["max_resource_size"] == 262144
        assert result["quota_used_bytes"] is None
        assert result["description"] is None
        assert result["supported_address_data"] == [
            {"content_type": "text/vcard", "version": "3.0"}
        ]
        assert result["privileges"] == ["read", "write"]
        call = session.request.call_args
        assert call.args[:2] == ("PROPFIND", BOOK_URL)
        assert call.kwargs["headers"]["Depth"] == "0"
        assert "max-resource-size" in call.kwargs["data"].decode("utf-8")

    def test_requires_addressbook_url(self):
        adapter = _bind(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("apple_contacts.get_addressbook", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- contact photos ---------------------------------------------------------

PHOTO_B64 = base64.b64encode(b"\xff\xd8\xff\xe0fakejpeg" * 10).decode()

VCARD_WITH_PHOTO = (
    "BEGIN:VCARD\r\n"
    "VERSION:3.0\r\n"
    "UID:c1@constellation\r\n"
    "FN:Alice Roberts\r\n"
    "N:Roberts;Alice;;;\r\n"
    f"PHOTO;ENCODING=b;TYPE=JPEG:{PHOTO_B64[:40]}\r\n"
    f" {PHOTO_B64[40:]}\r\n"
    "END:VCARD\r\n"
)


class TestContactPhoto:
    def test_get_photo_unfolds_base64(self):
        session = fake_session(
            [FakeResponse(200, text=VCARD_WITH_PHOTO, headers={"ETag": '"E1"'})]
        )
        result = _bind(session).execute(
            "apple_contacts.get_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["has_photo"] is True
        assert result["photo_bytes_base64"] == PHOTO_B64
        assert result["content_type"] == "image/jpeg"
        assert result["etag"] == '"E1"'
        assert session.request.call_args.args[:2] == ("GET", f"{BOOK_URL}c1.vcf")

    def test_get_photo_when_absent(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        result = _bind(session).execute(
            "apple_contacts.get_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["has_photo"] is False
        assert result["photo_bytes_base64"] is None

    def test_get_photo_uri(self):
        card = VCARD_3.replace(
            "END:VCARD", "PHOTO;VALUE=uri:https://example.com/a.jpg\r\nEND:VCARD"
        )
        session = fake_session([FakeResponse(200, text=card)])
        result = _bind(session).execute(
            "apple_contacts.get_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["photo_url"] == "https://example.com/a.jpg"
        assert result["photo_bytes_base64"] is None
        assert session.request.call_count == 1

    def test_get_photo_fetches_icloud_uri(self):
        photo_url = "https://p41-contacts.icloud.com:443/1234567/wbs/abc123"
        card = VCARD_3.replace(
            "END:VCARD",
            "PHOTO;VALUE=uri;X-ABCROP-RECTANGLE=ABClipRect_1&0&205&1115&1115:"
            f"{photo_url}\r\nEND:VCARD",
        )
        image = b"\xff\xd8\xff\xe0" + b"j" * 64
        session = fake_session(
            [
                FakeResponse(200, text=card, headers={"ETag": '"E1"'}),
                FakeResponse(
                    200, content=image, headers={"Content-Type": "image/jpeg"}
                ),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.get_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["has_photo"] is True
        assert result["photo_url"] == photo_url
        assert base64.b64decode(result["photo_bytes_base64"]) == image
        assert result["content_type"] == "image/jpeg"
        assert result["etag"] == '"E1"'
        fetch = session.request.call_args_list[1]
        assert fetch.args[:2] == ("GET", photo_url)
        assert fetch.kwargs["headers"]["Authorization"].startswith("Basic ")

    def test_set_photo_replaces_and_keeps_other_props(self):
        session = fake_session(
            [
                FakeResponse(200, text=VCARD_WITH_PHOTO, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        new_b64 = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 200).decode()
        result = _bind(session).execute(
            "apple_contacts.set_contact_photo",
            {
                "contact_url": f"{BOOK_URL}c1.vcf",
                "photo_bytes_base64": new_b64,
                "content_type": "image/png",
            },
            _credentials(),
        )
        assert result == {
            "url": f"{BOOK_URL}c1.vcf",
            "uid": "c1@constellation",
            "etag": '"new"',
        }
        put = session.request.call_args_list[1]
        assert put.args[:2] == ("PUT", f"{BOOK_URL}c1.vcf")
        assert put.kwargs["headers"]["If-Match"] == '"old"'
        body = put.kwargs["data"].decode("utf-8")
        assert all(len(line.encode()) <= 75 for line in body.split("\r\n"))
        assert body.count("PHOTO") == 1
        assert "FN:Alice Roberts" in body
        parsed = _parse_vcard(body)
        assert parsed["has_photo"] is True
        assert "PHOTO;ENCODING=b;TYPE=PNG:" in body.replace("\r\n ", "")
        assert new_b64 in body.replace("\r\n ", "")

    def test_set_photo_rejects_bad_base64(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.set_contact_photo",
                {"contact_url": f"{BOOK_URL}c1.vcf", "photo_bytes_base64": "%%%"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_set_photo_rejects_oversize(self):
        big = base64.b64encode(b"x" * (1024 * 1024 + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            _bind(fake_session([])).execute(
                "apple_contacts.set_contact_photo",
                {"contact_url": f"{BOOK_URL}c1.vcf", "photo_bytes_base64": big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_photo_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            _bind(fake_session([])).execute(
                "apple_contacts.set_contact_photo",
                {
                    "contact_url": f"{BOOK_URL}c1.vcf",
                    "photo_bytes_base64": PHOTO_B64,
                    "content_type": "image/tiff",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_photo(self):
        session = fake_session(
            [
                FakeResponse(200, text=VCARD_WITH_PHOTO, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.remove_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["removed"] is True
        assert result["etag"] == '"new"'
        put = session.request.call_args_list[1]
        assert put.args[0] == "PUT"
        assert put.kwargs["headers"]["If-Match"] == '"old"'
        body = put.kwargs["data"].decode("utf-8")
        assert "PHOTO" not in body
        assert "FN:Alice Roberts" in body

    def test_remove_photo_noop_without_photo(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        result = _bind(session).execute(
            "apple_contacts.remove_contact_photo",
            {"contact_url": f"{BOOK_URL}c1.vcf"},
            _credentials(),
        )
        assert result["removed"] is False
        assert session.request.call_count == 1


# ---- groups -----------------------------------------------------------------

GROUP_VCARD = (
    "BEGIN:VCARD\r\n"
    "VERSION:3.0\r\n"
    "UID:g1\r\n"
    "FN:Family\r\n"
    "N:Family;;;;\r\n"
    "X-ADDRESSBOOKSERVER-KIND:group\r\n"
    "X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:c1@constellation\r\n"
    "X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:c2\r\n"
    "END:VCARD\r\n"
)
GROUP_URL = f"{BOOK_URL}g1.vcf"


def _multi_card_xml(cards: list[tuple[str, str]]) -> str:
    responses = "".join(
        f"<response><href>{href}</href><propstat>"
        f'<prop><getetag>"etag-{i}"</getetag>'
        f"<card:address-data>{body}</card:address-data></prop>"
        "<status>HTTP/1.1 200 OK</status></propstat></response>"
        for i, (href, body) in enumerate(cards)
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<multistatus xmlns="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">'
        f"{responses}</multistatus>"
    )


class TestGroups:
    def test_list_groups_filters_group_cards(self):
        session = fake_session(
            [
                FakeResponse(
                    207,
                    text=_multi_card_xml(
                        [(f"{BOOK_URL}c1.vcf", VCARD_3), (GROUP_URL, GROUP_VCARD)]
                    ),
                )
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.list_groups",
            {"addressbook_url": BOOK_URL},
            _credentials(),
        )
        assert result == {
            "groups": [
                {
                    "url": GROUP_URL,
                    "etag": '"etag-1"',
                    "uid": "g1",
                    "name": "Family",
                    "member_uids": ["c1@constellation", "c2"],
                }
            ]
        }
        call = session.request.call_args
        assert call.args[:2] == ("REPORT", BOOK_URL)
        body = call.kwargs["data"].decode("utf-8")
        assert "addressbook-query" in body
        assert "<card:filter/>" in body
        for name in (
            "UID",
            "FN",
            "X-ADDRESSBOOKSERVER-KIND",
            "X-ADDRESSBOOKSERVER-MEMBER",
        ):
            assert f'<card:prop name="{name}"/>' in body
        assert '<card:prop name="PHOTO"/>' not in body

    def test_list_contacts_requests_full_address_data(self):
        session = fake_session([FakeResponse(207, text=_multi_card_xml([]))])
        _bind(session).execute(
            "apple_contacts.list_contacts",
            {"addressbook_url": BOOK_URL},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "<card:address-data/>" in body
        assert "<card:prop " not in body

    def test_list_contacts_marks_group_kind(self):
        session = fake_session(
            [FakeResponse(207, text=_multi_card_xml([(GROUP_URL, GROUP_VCARD)]))]
        )
        result = _bind(session).execute(
            "apple_contacts.list_contacts",
            {"addressbook_url": BOOK_URL},
            _credentials(),
        )
        assert result["contacts"][0]["kind"] == "group"

    def test_get_group(self):
        session = fake_session(
            [FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"G"'})]
        )
        result = _bind(session).execute(
            "apple_contacts.get_group", {"group_url": GROUP_URL}, _credentials()
        )
        assert result["etag"] == '"G"'
        assert result["group"]["name"] == "Family"
        assert result["group"]["member_uids"] == ["c1@constellation", "c2"]
        assert session.request.call_args.args[:2] == ("GET", GROUP_URL)

    def test_get_group_rejects_plain_contact(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.get_group",
                {"group_url": f"{BOOK_URL}c1.vcf"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_group(self):
        session = fake_session([FakeResponse(201, headers={"ETag": '"new"'})])
        result = _bind(session).execute(
            "apple_contacts.create_group",
            {
                "addressbook_url": BOOK_URL,
                "name": "Book Club",
                "member_uids": ["c1@constellation", "c1@constellation", "c2"],
            },
            _credentials(),
        )
        assert result["url"] == f"{BOOK_URL}{result['uid']}.vcf"
        assert result["member_uids"] == ["c1@constellation", "c2"]
        assert result["etag"] == '"new"'
        assert result["created"] is True
        call = session.request.call_args
        assert call.args[:2] == ("PUT", result["url"])
        assert call.kwargs["headers"]["If-None-Match"] == "*"
        body = call.kwargs["data"].decode("utf-8")
        assert "FN:Book Club" in body
        assert "X-ADDRESSBOOKSERVER-KIND:group" in body
        assert "X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:c1@constellation" in body
        assert body.count("X-ADDRESSBOOKSERVER-MEMBER") == 2

    def test_create_group_uid_is_stable_for_retries(self):
        def create():
            return _bind(fake_session([FakeResponse(201)])).execute(
                "apple_contacts.create_group",
                {"addressbook_url": BOOK_URL, "name": "Book Club"},
                _credentials(),
            )

        assert create()["uid"] == create()["uid"]

    def test_create_group_escapes_uid_path_segment(self):
        session = fake_session([FakeResponse(201)])
        result = _bind(session).execute(
            "apple_contacts.create_group",
            {"addressbook_url": BOOK_URL, "name": "X", "uid": "../../evil/x"},
            _credentials(),
        )
        assert result["url"] == f"{BOOK_URL}..%2F..%2Fevil%2Fx.vcf"
        assert session.request.call_args.args[1].startswith(BOOK_URL)

    def test_update_group_renames(self):
        session = fake_session(
            [
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.update_group",
            {"group_url": GROUP_URL, "name": "Kin; close"},
            _credentials(),
        )
        assert result["name"] == "Kin; close"
        assert result["etag"] == '"new"'
        assert result["member_uids"] == ["c1@constellation", "c2"]
        put = session.request.call_args_list[1]
        assert put.kwargs["headers"]["If-Match"] == '"old"'
        body = put.kwargs["data"].decode("utf-8")
        assert r"FN:Kin\; close" in body
        assert "FN:Family" not in body
        assert "X-ADDRESSBOOKSERVER-KIND:group" in body

    def test_modify_group_members(self):
        session = fake_session(
            [
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.modify_group_members",
            {
                "group_url": GROUP_URL,
                "add_member_uids": ["c3", "c1@constellation"],
                "remove_member_uids": ["c2"],
                "etag": '"pinned"',
            },
            _credentials(),
        )
        assert result["member_uids"] == ["c1@constellation", "c3"]
        put = session.request.call_args_list[1]
        assert put.args[:2] == ("PUT", GROUP_URL)
        assert put.kwargs["headers"]["If-Match"] == '"pinned"'
        body = put.kwargs["data"].decode("utf-8")
        assert "urn:uuid:c2" not in body
        assert body.count("X-ADDRESSBOOKSERVER-MEMBER") == 2

    def test_modify_group_members_requires_a_change(self):
        with pytest.raises(ExecutionError) as exc:
            _bind(fake_session([])).execute(
                "apple_contacts.modify_group_members",
                {"group_url": GROUP_URL},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_modify_rejects_non_group(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.modify_group_members",
                {"group_url": f"{BOOK_URL}c1.vcf", "add_member_uids": ["c3"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1

    def test_delete_group(self):
        session = fake_session(
            [
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"cur"'}),
                FakeResponse(204),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.delete_group",
            {"group_url": GROUP_URL, "etag": '"G"'},
            _credentials(),
        )
        assert result == {"deleted": True, "url": GROUP_URL}
        get, delete = session.request.call_args_list
        assert get.args[:2] == ("GET", GROUP_URL)
        assert delete.args[:2] == ("DELETE", GROUP_URL)
        assert delete.kwargs["headers"]["If-Match"] == '"G"'

    def test_delete_group_uses_fetched_etag(self):
        session = fake_session(
            [
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"cur"'}),
                FakeResponse(204),
            ]
        )
        _bind(session).execute(
            "apple_contacts.delete_group", {"group_url": GROUP_URL}, _credentials()
        )
        assert session.request.call_args.kwargs["headers"]["If-Match"] == '"cur"'

    def test_delete_group_rejects_plain_contact(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.delete_group",
                {"group_url": f"{BOOK_URL}c1.vcf"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1
        assert session.request.call_args.args[0] == "GET"

    def test_create_group_retry_returns_existing(self):
        session = fake_session(
            [
                FakeResponse(412),
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"G"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.create_group",
            {"addressbook_url": BOOK_URL, "name": "family "},
            _credentials(),
        )
        assert result["created"] is False
        assert result["etag"] == '"G"'
        assert result["member_uids"] == ["c1@constellation", "c2"]
        put, get = session.request.call_args_list
        assert put.args[0] == "PUT"
        assert get.args[:2] == ("GET", put.args[1])

    def test_create_group_after_rename_uses_fresh_uid(self):
        renamed = GROUP_VCARD.replace("Family", "Relatives")
        session = fake_session(
            [
                FakeResponse(412),
                FakeResponse(200, text=renamed, headers={"ETag": '"G"'}),
                FakeResponse(201, headers={"ETag": '"new"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.create_group",
            {"addressbook_url": BOOK_URL, "name": "Family"},
            _credentials(),
        )
        first_put, _, second_put = session.request.call_args_list
        assert result["created"] is True
        assert result["etag"] == '"new"'
        assert second_put.args[:2] == ("PUT", result["url"])
        assert result["url"] != first_put.args[1]
        assert second_put.kwargs["headers"]["If-None-Match"] == "*"
        assert "FN:Family" in second_put.kwargs["data"].decode("utf-8")

    def test_create_group_explicit_uid_conflict(self):
        session = fake_session([FakeResponse(412), FakeResponse(200, text=VCARD_3)])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.create_group",
                {"addressbook_url": BOOK_URL, "name": "Family", "uid": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 2

    def test_modify_group_members_accepts_urn_prefix(self):
        session = fake_session(
            [
                FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        result = _bind(session).execute(
            "apple_contacts.modify_group_members",
            {
                "group_url": GROUP_URL,
                "add_member_uids": ["URN:UUID:c3", "c3"],
                "remove_member_uids": ["urn:uuid:c2"],
            },
            _credentials(),
        )
        assert result["member_uids"] == ["c1@constellation", "c3"]
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "urn:uuid:c2" not in body
        assert body.count("X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:c3") == 1

    def test_modify_group_members_skips_write_without_change(self):
        session = fake_session(
            [FakeResponse(200, text=GROUP_VCARD, headers={"ETag": '"old"'})]
        )
        result = _bind(session).execute(
            "apple_contacts.modify_group_members",
            {
                "group_url": GROUP_URL,
                "add_member_uids": ["c2"],
                "remove_member_uids": ["missing"],
            },
            _credentials(),
        )
        assert result["member_uids"] == ["c1@constellation", "c2"]
        assert result["etag"] == '"old"'
        assert session.request.call_count == 1


# ---- extended vCard fields --------------------------------------------------


class TestExtendedFields:
    def test_create_writes_new_fields(self):
        session = fake_session([FakeResponse(201)])
        _bind(session).execute(
            "apple_contacts.create_contact",
            {
                "addressbook_url": BOOK_URL,
                "uid": "dee",
                "full_name": "Dee Lee",
                "organization": "Acme",
                "department": "R&D",
                "nickname": "D",
                "birthday": "1990-04-01",
                "urls": [
                    "https://dee.example",
                    {"url": "https://acme.co", "type": "work"},
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert "ORG:Acme;R&D" in body
        assert "NICKNAME:D" in body
        assert "BDAY:1990-04-01" in body
        assert "URL:https://dee.example" in body
        assert "URL;TYPE=WORK:https://acme.co" in body
        parsed = _parse_vcard(body)
        assert parsed["department"] == "R&D"
        assert parsed["nickname"] == "D"
        assert parsed["birthday"] == "1990-04-01"
        assert parsed["urls"][1] == {"url": "https://acme.co", "type": "work"}

    def test_parser_strips_property_groups(self):
        card = VCARD_3.replace(
            "END:VCARD",
            "item1.EMAIL;TYPE=INTERNET:alt@example.com\r\n"
            "item1.X-ABLabel:Alt\r\nEND:VCARD",
        )
        parsed = _parse_vcard(card)
        assert parsed["emails"][-1]["address"] == "alt@example.com"

    def test_update_preserves_unmanaged_properties(self):
        card = VCARD_WITH_PHOTO.replace(
            "END:VCARD",
            "X-SOCIALPROFILE;TYPE=twitter:https://x.com/alice\r\n"
            "item1.EMAIL;TYPE=INTERNET:alt@example.com\r\n"
            "item1.X-ABLabel:Alt\r\nEND:VCARD",
        )
        session = fake_session(
            [
                FakeResponse(200, text=card, headers={"ETag": '"old"'}),
                FakeResponse(204, headers={"ETag": '"new"'}),
            ]
        )
        _bind(session).execute(
            "apple_contacts.update_contact",
            {"contact_url": f"{BOOK_URL}c1.vcf", "nickname": "Al"},
            _credentials(),
        )
        body = session.request.call_args_list[1].kwargs["data"].decode("utf-8")
        flat = body.replace("\r\n ", "")
        assert "NICKNAME:Al" in body
        assert PHOTO_B64 in flat
        assert "X-SOCIALPROFILE;TYPE=twitter:https://x.com/alice" in flat
        assert "X-ABLabel" not in body
        assert ":alt@example.com" in body
        assert body.count("END:VCARD") == 1


# ---- credential host check --------------------------------------------------


class TestCredentialHost:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("apple_contacts.get_group", {"group_url": "https://evil.example/x.vcf"}),
            (
                "apple_contacts.get_contact_photo",
                {"contact_url": "https://evil.example/c1.vcf"},
            ),
            (
                "apple_contacts.get_me_card",
                {"addressbook_home_set": "https://evil.example/home/"},
            ),
            (
                "apple_contacts.get_contact",
                {"contact_url": "http://p01-contacts.icloud.com/c1.vcf"},
            ),
            (
                "apple_contacts.get_contact",
                {"contact_url": "https://user:pw@p01-contacts.icloud.com/c1.vcf"},
            ),
        ],
    )
    def test_foreign_url_rejected_before_any_request(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_icloud_shard_and_configured_host_accepted(self):
        client = WebDAVClient("https://carddav.example.org", "u", "p")
        assert client.is_trusted("https://p52-contacts.icloud.com/1/card/")
        assert client.is_trusted("https://carddav.example.org/dav/")
        assert not client.is_trusted("https://carddav.example.org.evil/dav/")
        assert not client.is_trusted("https://evilicloud.com/x")


class TestVCardInjection:
    @pytest.mark.parametrize(
        "fields",
        [
            {"birthday": "1990-01-01\r\nX-ADDRESSBOOKSERVER-KIND:group"},
            {"urls": ["https://a.example\nX-ADDRESSBOOKSERVER-KIND:group"]},
            {"urls": [{"url": "https://a.example", "type": "work:x\r\nKIND:group"}]},
            {"emails": [{"address": "a@example.com\r\nNOTE:x"}]},
            {"phones": [{"number": "+1", "type": "cell;X=1"}]},
        ],
    )
    def test_line_breaks_and_param_breakouts_rejected(self, fields):
        with pytest.raises(ExecutionError) as exc:
            build_vcard(uid="u", full_name="A", **fields)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("birthday", ["not a date", "1990-1-1", "01/02/1990"])
    def test_create_rejects_bad_birthday(self, birthday):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.create_contact",
                {"addressbook_url": BOOK_URL, "full_name": "A", "birthday": birthday},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize("birthday", ["1990-01-31", "19900131", "--01-31"])
    def test_create_accepts_birthday_forms(self, birthday):
        session = fake_session([FakeResponse(201)])
        _bind(session).execute(
            "apple_contacts.create_contact",
            {"addressbook_url": BOOK_URL, "full_name": "A", "birthday": birthday},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"].decode("utf-8")
        assert f"BDAY:{birthday}\r\n" in body

    def test_update_rejects_bad_birthday_before_write(self):
        session = fake_session([FakeResponse(200, text=VCARD_3)])
        with pytest.raises(ExecutionError) as exc:
            _bind(session).execute(
                "apple_contacts.update_contact",
                {"contact_url": f"{BOOK_URL}c1.vcf", "birthday": "soon"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1
