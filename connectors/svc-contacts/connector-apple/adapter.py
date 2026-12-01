"""Apple Contacts (iCloud CardDAV) provider adapter — pure business logic.

Capability map:
    apple_contacts.list_addressbooks  -> PROPFIND on addressbook-home-set
    apple_contacts.list_contacts      -> REPORT addressbook-query
    apple_contacts.get_contact        -> GET on vCard URL
    apple_contacts.create_contact     -> PUT vCard 3.0
    apple_contacts.update_contact     -> GET -> mutate -> PUT (If-Match)
    apple_contacts.delete_contact     -> DELETE (optional If-Match)
    apple_contacts.search_contacts    -> REPORT addressbook-query with prop-filter
    apple_contacts.sync_contacts      -> REPORT sync-collection (sync-token delta)
    apple_contacts.multiget_contacts  -> REPORT addressbook-multiget
    apple_contacts.get_principal      -> PROPFIND current-user-principal
    apple_contacts.get_addressbook    -> PROPFIND Depth 0 on an address book
    apple_contacts.get_me_card        -> PROPFIND cs:me-card on addressbook-home-set
    apple_contacts.*_contact_photo    -> GET -> patch PHOTO -> PUT (If-Match)
    apple_contacts.*_group(s)         -> group vCards (X-ADDRESSBOOKSERVER-KIND)

Notes:
    - Transport: HTTP/1.1 + WebDAV extension verbs. Bodies are XML; resource
      bodies are vCard (RFC 6350 — version 3.0 for maximum iCloud compatibility).
    - Auth: HTTP Basic with Apple ID + app-specific password. iCloud accounts
      with two-factor auth require an app-specific password generated at
      https://account.apple.com/. Regular Apple ID passwords are rejected.
    - Discovery: PROPFIND /.well-known/carddav -> current-user-principal ->
      addressbook-home-set -> PROPFIND on home-set lists the address books.
      The adapter accepts either a pre-resolved ``addressbook_url`` (preferred
      for permissioning) or runs discovery on demand.
    - ETags: every REPORT/GET response carries a ``getetag``. ``update_contact``
      and ``delete_contact`` send it as ``If-Match`` for optimistic concurrency.
    - Sync token semantics: identical to CalDAV's sync-collection — opaque
      cursor returned by the server. Callers must fall back to
      ``list_contacts`` if the server invalidates the token.
"""

import base64
import binascii
import hashlib
import os
import re
import uuid
from typing import Any, Iterable, Optional
from urllib.parse import quote, urljoin, urlparse
from xml.etree import ElementTree as ET

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
)

ICLOUD_CARDDAV_HOST = "https://contacts.icloud.com"

NS_DAV = "DAV:"
NS_CARDDAV = "urn:ietf:params:xml:ns:carddav"
NS_CS = "http://calendarserver.org/ns/"

ET.register_namespace("", NS_DAV)
ET.register_namespace("card", NS_CARDDAV)
ET.register_namespace("cs", NS_CS)

_NS = {"d": NS_DAV, "card": NS_CARDDAV, "cs": NS_CS}


class WebDAVClient:
    """Thin wrapper around HTTPClient that speaks WebDAV verbs.

    Shared between the Apple Contacts (CardDAV) and Apple Calendar (CalDAV)
    connectors — same authentication, same discovery shape, same XML parsing.
    """

    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        session=None,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.http = HTTPClient(base_url="", session=session)

    def _auth(self, extra: Optional[dict] = None) -> dict:
        import base64

        token = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        headers = {"Authorization": f"Basic {token}"}
        if extra:
            headers.update(extra)
        return headers

    def is_trusted(self, url: str) -> bool:
        """Whether Basic credentials may go to ``url``: the CardDAV host or iCloud."""
        target = urlparse(url)
        if target.username or target.password:
            return False
        base = urlparse(self.base_url)
        if (target.scheme, target.netloc.lower()) == (base.scheme, base.netloc.lower()):
            return True
        host = (target.hostname or "").lower()
        return target.scheme == "https" and (
            host == "icloud.com" or host.endswith(".icloud.com")
        )

    def _absolute(self, path_or_url: str) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            if not self.is_trusted(path_or_url):
                raise ExecutionError(
                    BAD_REQUEST,
                    f"URL host {urlparse(path_or_url).netloc!r} is not the CardDAV "
                    "host; credentials are only sent to iCloud or APPLE_CARDDAV_HOST",
                )
            return path_or_url
        if path_or_url.startswith("/"):
            return f"{self.base_url}{path_or_url}"
        return f"{self.base_url}/{path_or_url}"

    def propfind(self, url: str, body: str, depth: str = "0"):
        headers = self._auth(
            {"Depth": depth, "Content-Type": "application/xml; charset=utf-8"}
        )
        return self.http.request(
            "PROPFIND", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    def report(self, url: str, body: str, depth: str = "1"):
        headers = self._auth(
            {"Depth": depth, "Content-Type": "application/xml; charset=utf-8"}
        )
        return self.http.request(
            "REPORT", self._absolute(url), data=body.encode("utf-8"), headers=headers
        )

    def put_resource(
        self,
        url: str,
        body: str,
        content_type: str,
        if_match: Optional[str] = None,
        if_none_match: Optional[str] = None,
        extra_ok_statuses: tuple = (),
    ):
        extra = {"Content-Type": content_type}
        if if_match:
            extra["If-Match"] = if_match
        if if_none_match:
            extra["If-None-Match"] = if_none_match
        headers = self._auth(extra)
        return self.http.request(
            "PUT",
            self._absolute(url),
            data=body.encode("utf-8") if isinstance(body, str) else body,
            headers=headers,
            extra_ok_statuses=(201, 204) + tuple(extra_ok_statuses),
        )

    def delete(self, url: str, if_match: Optional[str] = None):
        extra = {"If-Match": if_match} if if_match else None
        headers = self._auth(extra)
        return self.http.request(
            "DELETE",
            self._absolute(url),
            headers=headers,
            extra_ok_statuses=(204,),
        )

    def get(self, url: str):
        return self.http.request("GET", self._absolute(url), headers=self._auth())

    @staticmethod
    def parse_response(text: str) -> ET.Element:
        if not text:
            raise ExecutionError(BAD_REQUEST, "empty WebDAV response")
        return ET.fromstring(text)


class AppleContactsAdapter:
    def __init__(self, session=None):
        self._session = session

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "apple_contacts.list_addressbooks": self._list_addressbooks,
            "apple_contacts.list_contacts": self._list_contacts,
            "apple_contacts.get_contact": self._get_contact,
            "apple_contacts.create_contact": self._create_contact,
            "apple_contacts.update_contact": self._update_contact,
            "apple_contacts.delete_contact": self._delete_contact,
            "apple_contacts.search_contacts": self._search_contacts,
            "apple_contacts.sync_contacts": self._sync_contacts,
            "apple_contacts.multiget_contacts": self._multiget_contacts,
            "apple_contacts.get_principal": self._get_principal,
            "apple_contacts.get_addressbook": self._get_addressbook,
            "apple_contacts.get_me_card": self._get_me_card,
            "apple_contacts.get_contact_photo": self._get_contact_photo,
            "apple_contacts.set_contact_photo": self._set_contact_photo,
            "apple_contacts.remove_contact_photo": self._remove_contact_photo,
            "apple_contacts.list_groups": self._list_groups,
            "apple_contacts.get_group": self._get_group,
            "apple_contacts.create_group": self._create_group,
            "apple_contacts.update_group": self._update_group,
            "apple_contacts.delete_group": self._delete_group,
            "apple_contacts.modify_group_members": self._modify_group_members,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "apple_contacts.get_principal", credentials)

    # -- WebDAV client setup --------------------------------------------------

    def _client(
        self, credentials: dict, base_url: Optional[str] = None
    ) -> WebDAVClient:
        username = credentials.get("username") or credentials.get("apple_id")
        password = credentials.get("password") or credentials.get(
            "app_specific_password"
        )
        if not username or not password:
            raise ExecutionError(
                INVALID_TOKEN,
                "missing credentials: need username + app-specific password",
            )
        host = base_url or os.environ.get("APPLE_CARDDAV_HOST") or ICLOUD_CARDDAV_HOST
        return WebDAVClient(host, username, password, session=self._session)

    # -- Discovery ------------------------------------------------------------

    def _list_addressbooks(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        home_set = params.get("addressbook_home_set") or _discover_addressbook_home_set(
            client
        )
        resp = client.propfind(home_set, _PROPFIND_ADDRESSBOOKS_BODY, depth="1")
        root = client.parse_response(resp.text)
        books = []
        for response in root.findall("d:response", _NS):
            href_el = response.find("d:href", _NS)
            if href_el is None or not href_el.text:
                continue
            href = href_el.text.strip()
            if href.rstrip("/") == home_set.rstrip("/"):
                continue
            props = _propstat_props(response)
            resourcetype = props.find("d:resourcetype", _NS)
            if (
                resourcetype is None
                or resourcetype.find("card:addressbook", _NS) is None
            ):
                continue
            books.append(
                {
                    "url": _absolute_href(client.base_url, href),
                    "display_name": _text(props.find("d:displayname", _NS)),
                    "description": _text(
                        props.find("card:addressbook-description", _NS)
                    ),
                    "ctag": _text(props.find("cs:getctag", _NS)),
                }
            )
        return {"addressbooks": books, "addressbook_home_set": home_set}

    # -- Contacts -------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        client = self._client(credentials)
        body = _build_addressbook_query()
        resp = client.report(addressbook_url, body, depth="1")
        root = client.parse_response(resp.text)
        return {"contacts": _parse_contact_responses(root, client.base_url)}

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        contact_url = _required(params, "contact_url")
        client = self._client(credentials)
        resp = client.get(contact_url)
        return {
            "contact": _parse_vcard(resp.text),
            "etag": resp.headers.get("ETag"),
            "url": contact_url,
            "raw_vcard": resp.text,
        }

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        client = self._client(credentials)
        uid = params.get("uid") or f"{uuid.uuid4()}@constellation"
        vcard = build_vcard(uid=uid, **_payload_from_params(params))
        contact_url = _resource_url(addressbook_url, uid)
        resp = client.put_resource(
            contact_url,
            vcard,
            content_type="text/vcard; charset=utf-8",
            if_none_match="*",
        )
        return {
            "url": contact_url,
            "uid": uid,
            "etag": resp.headers.get("ETag"),
        }

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        contact_url = _required(params, "contact_url")
        client = self._client(credentials)
        existing = client.get(contact_url)
        existing_etag = params.get("etag") or existing.headers.get("ETag")
        current = _parse_vcard(existing.text)
        merged = {
            "uid": current.get("uid")
            or params.get("uid")
            or f"{uuid.uuid4()}@constellation",
            "full_name": params.get("full_name", current.get("full_name")),
            "given_name": params.get("given_name", current.get("given_name")),
            "family_name": params.get("family_name", current.get("family_name")),
            "middle_name": params.get("middle_name", current.get("middle_name")),
            "emails": params.get("emails", current.get("emails") or []),
            "phones": params.get("phones", current.get("phones") or []),
            "addresses": params.get("addresses", current.get("addresses") or []),
            "organization": params.get("organization", current.get("organization")),
            "title": params.get("title", current.get("title")),
            "note": params.get("note", current.get("note")),
            "department": params.get("department", current.get("department")),
            "nickname": params.get("nickname", current.get("nickname")),
            "birthday": _birthday(params)
            if "birthday" in params
            else current.get("birthday"),
            "urls": params.get("urls", current.get("urls") or []),
        }
        vcard = build_vcard(**merged, extra_lines=_unmanaged_lines(existing.text))
        resp = client.put_resource(
            contact_url,
            vcard,
            content_type="text/vcard; charset=utf-8",
            if_match=existing_etag,
        )
        return {
            "url": contact_url,
            "uid": merged["uid"],
            "etag": resp.headers.get("ETag"),
        }

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        contact_url = _required(params, "contact_url")
        client = self._client(credentials)
        client.delete(contact_url, if_match=params.get("etag"))
        return {"deleted": True, "url": contact_url}

    def _search_contacts(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        filters = [_search_filter(f) for f in params.get("filters") or []]
        if params.get("query") not in (None, ""):
            filters.insert(
                0,
                _search_filter(
                    {
                        "prop": params.get("prop") or "FN",
                        "query": params["query"],
                        "match_type": params.get("match_type") or "contains",
                    }
                ),
            )
        if not filters:
            raise ExecutionError(BAD_REQUEST, "query or filters is required")
        test = params.get("test") or "anyof"
        if test not in ("anyof", "allof"):
            raise ExecutionError(BAD_REQUEST, "test must be anyof or allof")
        body = _build_addressbook_query(
            filters=filters,
            test=test,
            limit=_limit(params),
        )
        client = self._client(credentials)
        resp = client.report(addressbook_url, body, depth="1")
        root = client.parse_response(resp.text)
        return {
            "contacts": _parse_contact_responses(root, client.base_url),
            "truncated": _is_truncated(root),
        }

    def _multiget_contacts(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        contact_urls = params.get("contact_urls") or []
        if not contact_urls:
            raise ExecutionError(BAD_REQUEST, "contact_urls must not be empty")
        client = self._client(credentials)
        body = _build_addressbook_multiget(contact_urls)
        resp = client.report(addressbook_url, body, depth="1")
        root = client.parse_response(resp.text)
        return {"contacts": _parse_contact_responses(root, client.base_url)}

    def _sync_contacts(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        sync_token = params.get("sync_token") or ""
        client = self._client(credentials)
        body = _build_sync_collection(
            sync_token,
            limit=_limit(params),
            include_vcards=bool(params.get("include_vcards")),
        )
        resp = client.report(addressbook_url, body, depth="1")
        root = client.parse_response(resp.text)
        new_token_el = root.find("d:sync-token", _NS)
        return {
            "changes": _parse_contact_responses(
                root, client.base_url, include_deleted=True
            ),
            "sync_token": _text(new_token_el),
            "truncated": _is_truncated(root),
        }

    # -- Principal and address book metadata ----------------------------------

    def _get_principal(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        principal_href = _discover_principal(client)
        resp = client.propfind(principal_href, _PROPFIND_PRINCIPAL_BODY, depth="0")
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        props = (
            _propstat_props(response)
            if response is not None
            else ET.Element("{DAV:}prop")
        )
        home_el = props.find("card:addressbook-home-set/d:href", _NS)
        address_el = props.find("card:principal-address/d:href", _NS)
        return {
            "principal_url": _absolute_href(client.base_url, principal_href),
            "display_name": _text(props.find("d:displayname", _NS)),
            "addressbook_home_set": (
                _absolute_href(client.base_url, home_el.text.strip())
                if home_el is not None and home_el.text
                else None
            ),
            "principal_address_url": (
                _absolute_href(client.base_url, address_el.text.strip())
                if address_el is not None and address_el.text
                else None
            ),
        }

    def _get_addressbook(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        client = self._client(credentials)
        resp = client.propfind(
            addressbook_url, _PROPFIND_ADDRESSBOOK_DETAILS_BODY, depth="0"
        )
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        if response is None:
            raise ExecutionError(BAD_REQUEST, "empty PROPFIND multistatus")
        props = _propstat_props(response)
        resourcetype = props.find("d:resourcetype", _NS)
        privileges = props.find("d:current-user-privilege-set", _NS)
        supported = props.find("card:supported-address-data", _NS)
        return {
            "url": addressbook_url,
            "is_addressbook": resourcetype is not None
            and resourcetype.find("card:addressbook", _NS) is not None,
            "display_name": _text(props.find("d:displayname", _NS)),
            "description": _text(props.find("card:addressbook-description", _NS)),
            "ctag": _text(props.find("cs:getctag", _NS)),
            "sync_token": _text(props.find("d:sync-token", _NS)),
            "max_resource_size": _int(props.find("card:max-resource-size", _NS)),
            "quota_available_bytes": _int(props.find("d:quota-available-bytes", _NS)),
            "quota_used_bytes": _int(props.find("d:quota-used-bytes", _NS)),
            "supported_address_data": [
                {
                    "content_type": el.get("content-type"),
                    "version": el.get("version"),
                }
                for el in (
                    supported.findall("card:address-data-type", _NS)
                    if supported is not None
                    else []
                )
            ],
            "privileges": [
                _local_name(child.tag)
                for priv in (
                    privileges.findall("d:privilege", _NS)
                    if privileges is not None
                    else []
                )
                for child in priv
            ],
        }

    def _get_me_card(self, params: dict, credentials: dict) -> dict:
        client = self._client(credentials)
        home_set = params.get("addressbook_home_set") or _discover_addressbook_home_set(
            client
        )
        resp = client.propfind(home_set, _PROPFIND_ME_CARD_BODY, depth="0")
        root = client.parse_response(resp.text)
        response = root.find("d:response", _NS)
        props = (
            _propstat_props(response)
            if response is not None
            else ET.Element("{DAV:}prop")
        )
        href_el = props.find("cs:me-card/d:href", _NS)
        return {
            "addressbook_home_set": home_set,
            "me_card_url": (
                _absolute_href(client.base_url, href_el.text.strip())
                if href_el is not None and href_el.text
                else None
            ),
        }

    # -- Contact photos -------------------------------------------------------

    def _get_contact_photo(self, params: dict, credentials: dict) -> dict:
        contact_url = _required(params, "contact_url")
        client = self._client(credentials)
        resp = client.get(contact_url)
        photo = _extract_photo(resp.text)
        # iCloud moves photos out of the card to a URL that needs the same
        # Basic auth, so the bytes are fetched here when the host is trusted.
        if photo["photo_url"] and client.is_trusted(photo["photo_url"]):
            image = client.get(photo["photo_url"])
            data = image.content or b""
            if 0 < len(data) <= _MAX_PHOTO_DOWNLOAD_BYTES:
                photo["photo_bytes_base64"] = base64.b64encode(data).decode("ascii")
                photo["content_type"] = (image.headers.get("Content-Type") or "").split(
                    ";", 1
                )[0].strip() or photo["content_type"]
        return {"url": contact_url, "etag": resp.headers.get("ETag"), **photo}

    def _set_contact_photo(self, params: dict, credentials: dict) -> dict:
        contact_url = _required(params, "contact_url")
        photo_line = _photo_line(
            _required(params, "photo_bytes_base64"),
            params.get("content_type") or "image/jpeg",
        )
        result, _ = self._patch_vcard(
            credentials,
            contact_url,
            params.get("etag"),
            lambda text: _replace_properties(text, {"PHOTO"}, [photo_line]),
        )
        return result

    def _remove_contact_photo(self, params: dict, credentials: dict) -> dict:
        result, removed = self._patch_vcard(
            credentials,
            _required(params, "contact_url"),
            params.get("etag"),
            lambda text: (
                _replace_properties(text, {"PHOTO"}, [])
                if _extract_photo(text)["has_photo"]
                else None
            ),
        )
        return {**result, "removed": removed}

    def _patch_vcard(self, credentials, url, etag, mutate) -> tuple[dict, bool]:
        """GET, apply ``mutate``, PUT with If-Match. ``mutate`` returns None to skip the write."""
        client = self._client(credentials)
        existing = client.get(url)
        result = {
            "url": url,
            "uid": _parse_vcard(existing.text).get("uid"),
            "etag": existing.headers.get("ETag"),
        }
        updated = mutate(existing.text)
        if updated is None:
            return result, False
        resp = client.put_resource(
            url,
            updated,
            content_type="text/vcard; charset=utf-8",
            if_match=etag or existing.headers.get("ETag"),
        )
        return {**result, "etag": resp.headers.get("ETag")}, True

    # -- Groups (Apple group vCards) ------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        client = self._client(credentials)
        body = _build_addressbook_query(address_props=_GROUP_LIST_PROPS)
        resp = client.report(addressbook_url, body, depth="1")
        root = client.parse_response(resp.text)
        entries = _parse_contact_responses(root, client.base_url)
        return {"groups": [_group_view(e) for e in entries if e.get("kind") == "group"]}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_url = _required(params, "group_url")
        client = self._client(credentials)
        resp = client.get(group_url)
        parsed = _parse_vcard(resp.text)
        if parsed.get("kind") != "group":
            raise ExecutionError(BAD_REQUEST, f"not a contact group: {group_url}")
        return {
            "group": _group_view({**parsed, "url": group_url}),
            "etag": resp.headers.get("ETag"),
            "url": group_url,
        }

    def _create_group(self, params: dict, credentials: dict) -> dict:
        addressbook_url = _required(params, "addressbook_url")
        name = _required(params, "name")
        explicit_uid = params.get("uid")
        # Same name, same UID: a retried create gets a 412 and returns the
        # group it already made instead of a duplicate.
        uid = (
            explicit_uid
            or f"{hashlib.sha256(_group_key(name).encode()).hexdigest()[:32]}@constellation"
        )
        member_uids = _member_uids(params.get("member_uids"))
        client = self._client(credentials)
        group_url = _resource_url(addressbook_url, uid)
        resp = _put_new_group(client, group_url, uid, name, member_uids)
        if resp.status_code == 412:
            existing = client.get(group_url)
            current = _parse_vcard(existing.text)
            if current.get("kind") == "group" and _group_key(
                current.get("full_name") or ""
            ) == _group_key(name):
                return {
                    "url": group_url,
                    "uid": uid,
                    "etag": existing.headers.get("ETag"),
                    "member_uids": current.get("member_uids") or [],
                    "created": False,
                }
            if explicit_uid:
                raise ExecutionError(
                    BAD_REQUEST, f"another card already uses uid {uid!r}"
                )
            uid = f"{uuid.uuid4()}@constellation"
            group_url = _resource_url(addressbook_url, uid)
            resp = _put_new_group(client, group_url, uid, name, member_uids)
            if resp.status_code == 412:
                raise ExecutionError(BAD_REQUEST, f"card already exists: {group_url}")
        return {
            "url": group_url,
            "uid": uid,
            "etag": resp.headers.get("ETag"),
            "member_uids": member_uids,
            "created": True,
        }

    def _update_group(self, params: dict, credentials: dict) -> dict:
        group_url = _required(params, "group_url")
        name = _required(params, "name")
        escaped = _escape(name)
        return self._patch_group(
            credentials,
            group_url,
            params.get("etag"),
            lambda text, _members: _replace_properties(
                text, {"FN", "N"}, [f"FN:{escaped}", f"N:{escaped};;;;"]
            ),
        )

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_url = _required(params, "group_url")
        client = self._client(credentials)
        existing = client.get(group_url)
        if _parse_vcard(existing.text).get("kind") != "group":
            raise ExecutionError(BAD_REQUEST, f"not a contact group: {group_url}")
        client.delete(
            group_url, if_match=params.get("etag") or existing.headers.get("ETag")
        )
        return {"deleted": True, "url": group_url}

    def _modify_group_members(self, params: dict, credentials: dict) -> dict:
        group_url = _required(params, "group_url")
        to_add = _member_uids(params.get("add_member_uids"))
        to_remove = set(_member_uids(params.get("remove_member_uids")))
        if not to_add and not to_remove:
            raise ExecutionError(
                BAD_REQUEST, "add_member_uids or remove_member_uids is required"
            )

        def mutate(text: str, members: list[str]) -> Optional[str]:
            kept = [m for m in members if m not in to_remove]
            final = kept + [m for m in to_add if m not in kept]
            if final == members:
                return None
            return _replace_properties(
                text, _GROUP_MEMBER_PROPS, [_member_line(m) for m in final]
            )

        return self._patch_group(credentials, group_url, params.get("etag"), mutate)

    def _patch_group(self, credentials, group_url, etag, mutate) -> dict:
        client = self._client(credentials)
        existing = client.get(group_url)
        current = _parse_vcard(existing.text)
        if current.get("kind") != "group":
            raise ExecutionError(BAD_REQUEST, f"not a contact group: {group_url}")
        updated = mutate(existing.text, current.get("member_uids") or [])
        if updated is None:
            return {
                **_group_view({**current, "url": group_url}),
                "etag": existing.headers.get("ETag"),
            }
        resp = client.put_resource(
            group_url,
            updated,
            content_type="text/vcard; charset=utf-8",
            if_match=etag or existing.headers.get("ETag"),
        )
        return {
            **_group_view({**_parse_vcard(updated), "url": group_url}),
            "etag": resp.headers.get("ETag"),
        }


# ---- Discovery helpers ------------------------------------------------------

_PROPFIND_CURRENT_USER_PRINCIPAL = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:">
  <d:prop><d:current-user-principal/></d:prop>
</d:propfind>"""

_PROPFIND_ADDRESSBOOK_HOME_SET = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <d:prop><card:addressbook-home-set/></d:prop>
</d:propfind>"""

_PROPFIND_ADDRESSBOOKS_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:displayname/>
    <d:resourcetype/>
    <card:addressbook-description/>
    <cs:getctag/>
  </d:prop>
</d:propfind>"""


_PROPFIND_PRINCIPAL_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <d:prop>
    <d:displayname/>
    <card:addressbook-home-set/>
    <card:principal-address/>
  </d:prop>
</d:propfind>"""

_PROPFIND_ADDRESSBOOK_DETAILS_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav"
            xmlns:cs="http://calendarserver.org/ns/">
  <d:prop>
    <d:displayname/>
    <d:resourcetype/>
    <card:addressbook-description/>
    <cs:getctag/>
    <d:sync-token/>
    <card:max-resource-size/>
    <card:supported-address-data/>
    <d:quota-available-bytes/>
    <d:quota-used-bytes/>
    <d:current-user-privilege-set/>
  </d:prop>
</d:propfind>"""

_PROPFIND_ME_CARD_BODY = """<?xml version="1.0" encoding="utf-8"?>
<d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
  <d:prop><cs:me-card/></d:prop>
</d:propfind>"""


def _discover_principal(client: WebDAVClient) -> str:
    well_known = "/.well-known/carddav"
    resp = client.propfind(well_known, _PROPFIND_CURRENT_USER_PRINCIPAL, depth="0")
    root = client.parse_response(resp.text)
    principal_href = None
    for r in root.findall("d:response", _NS):
        props = _propstat_props(r)
        href_el = props.find("d:current-user-principal/d:href", _NS)
        if href_el is not None and href_el.text:
            principal_href = href_el.text.strip()
            break
    if not principal_href:
        raise ExecutionError(BAD_REQUEST, "could not discover principal URL")
    return principal_href


def _discover_addressbook_home_set(client: WebDAVClient) -> str:
    principal_href = _discover_principal(client)
    resp = client.propfind(principal_href, _PROPFIND_ADDRESSBOOK_HOME_SET, depth="0")
    root = client.parse_response(resp.text)
    for r in root.findall("d:response", _NS):
        props = _propstat_props(r)
        href_el = props.find("card:addressbook-home-set/d:href", _NS)
        if href_el is not None and href_el.text:
            return _absolute_href(client.base_url, href_el.text.strip())
    raise ExecutionError(BAD_REQUEST, "could not discover addressbook-home-set")


# ---- REPORT body builders ---------------------------------------------------


SEARCH_PROPS = (
    "FN",
    "EMAIL",
    "TEL",
    "N",
    "ORG",
    "NICKNAME",
    "TITLE",
    "NOTE",
    "ADR",
    "URL",
    "UID",
)
MATCH_TYPES = ("equals", "contains", "starts-with", "ends-with")
_MAX_LIMIT = 1000


def _search_filter(raw: Any) -> dict:
    if not isinstance(raw, dict):
        raise ExecutionError(BAD_REQUEST, "each filter must be an object")
    prop = str(raw.get("prop") or "FN").upper()
    if prop not in SEARCH_PROPS:
        raise ExecutionError(
            BAD_REQUEST,
            f"unsupported filter prop {prop!r}; use {', '.join(SEARCH_PROPS)}",
        )
    query = raw.get("query")
    if query in (None, ""):
        raise ExecutionError(BAD_REQUEST, "each filter needs a non-empty query")
    match_type = raw.get("match_type") or "contains"
    if match_type not in MATCH_TYPES:
        raise ExecutionError(
            BAD_REQUEST, f"match_type must be one of {', '.join(MATCH_TYPES)}"
        )
    return {
        "prop": prop,
        "match": str(query),
        "match_type": match_type,
        "negate": bool(raw.get("negate")),
    }


def _limit(params: dict) -> Optional[int]:
    limit = params.get("limit")
    if limit is None:
        return None
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ExecutionError(BAD_REQUEST, "limit must be an integer")
    if not 1 <= limit <= _MAX_LIMIT:
        raise ExecutionError(BAD_REQUEST, f"limit must be between 1 and {_MAX_LIMIT}")
    return limit


def _prop_filter_xml(f: dict) -> str:
    negate = ' negate-condition="yes"' if f.get("negate") else ""
    return (
        f'<card:prop-filter name="{f["prop"]}">'
        f'<card:text-match collation="i;unicode-casemap" '
        f'match-type="{f.get("match_type", "contains")}"{negate}>'
        f"{_xml_escape(f['match'])}</card:text-match>"
        f"</card:prop-filter>"
    )


def _build_addressbook_query(
    filters: Optional[list[dict]] = None,
    test: str = "anyof",
    limit: Optional[int] = None,
    address_props: Iterable[str] = (),
) -> str:
    """``address_props`` asks for only those vCard properties (RFC 6352 10.4.2)."""
    if filters:
        test_attr = ' test="allof"' if test == "allof" else ""
        filter_block = (
            f"<card:filter{test_attr}>"
            + "".join(_prop_filter_xml(f) for f in filters)
            + "</card:filter>"
        )
    else:
        filter_block = "<card:filter/>"
    limit_block = (
        f"<card:limit><card:nresults>{limit}</card:nresults></card:limit>"
        if limit
        else ""
    )
    props = "".join(f'<card:prop name="{name}"/>' for name in address_props)
    address_data = (
        f"<card:address-data>{props}</card:address-data>"
        if props
        else "<card:address-data/>"
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<card:addressbook-query xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <d:prop>
    <d:getetag/>
    {address_data}
  </d:prop>
  {filter_block}{limit_block}
</card:addressbook-query>"""


def _build_addressbook_multiget(contact_urls: Iterable[str]) -> str:
    hrefs = "\n  ".join(f"<d:href>{u}</d:href>" for u in contact_urls)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<card:addressbook-multiget xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <d:prop>
    <d:getetag/>
    <card:address-data/>
  </d:prop>
  {hrefs}
</card:addressbook-multiget>"""


def _build_sync_collection(
    sync_token: str, limit: Optional[int] = None, include_vcards: bool = False
) -> str:
    limit_block = (
        f"\n  <d:limit><d:nresults>{limit}</d:nresults></d:limit>" if limit else ""
    )
    data_prop = "\n    <card:address-data/>" if include_vcards else ""
    return f"""<?xml version="1.0" encoding="utf-8"?>
<d:sync-collection xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">
  <d:sync-token>{_xml_escape(sync_token)}</d:sync-token>
  <d:sync-level>1</d:sync-level>{limit_block}
  <d:prop>
    <d:getetag/>{data_prop}
  </d:prop>
</d:sync-collection>"""


# ---- Response parsing -------------------------------------------------------


def _parse_contact_responses(
    root: ET.Element, base_url: str, include_deleted: bool = False
) -> list[dict]:
    results: list[dict] = []
    for r in root.findall("d:response", _NS):
        href_el = r.find("d:href", _NS)
        href = href_el.text.strip() if href_el is not None and href_el.text else None
        if not href:
            continue
        status_el = r.find("d:status", _NS)
        status = status_el.text if status_el is not None and status_el.text else None
        if status and " 507" in status:
            continue
        if status and "404" in status and include_deleted:
            results.append({"url": _absolute_href(base_url, href), "deleted": True})
            continue
        props = _propstat_props(r)
        etag = _text(props.find("d:getetag", _NS))
        vcard_el = props.find("card:address-data", _NS)
        entry: dict = {"url": _absolute_href(base_url, href), "etag": etag}
        if vcard_el is not None and vcard_el.text:
            entry["raw_vcard"] = vcard_el.text
            entry.update(_parse_vcard(vcard_el.text))
        results.append(entry)
    return results


def _is_truncated(root: ET.Element) -> bool:
    """RFC 6352 8.6.2 / RFC 6578 3.6: a 507 on the request-URI marks a cut-off result."""
    return any(
        " 507" in (_text(r.find("d:status", _NS)) or "")
        for r in root.findall("d:response", _NS)
    )


def _propstat_props(response: ET.Element) -> ET.Element:
    for ps in response.findall("d:propstat", _NS):
        status = ps.find("d:status", _NS)
        prop = ps.find("d:prop", _NS)
        if prop is None:
            continue
        if status is None or (status.text and " 2" in status.text):
            return prop
    any_prop = response.find("d:propstat/d:prop", _NS)
    return any_prop if any_prop is not None else ET.Element("{DAV:}prop")


def _text(el: Optional[ET.Element]) -> Optional[str]:
    return el.text.strip() if el is not None and el.text else None


def _int(el: Optional[ET.Element]) -> Optional[int]:
    value = _text(el)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _resource_url(addressbook_url: str, uid: str) -> str:
    base = addressbook_url if addressbook_url.endswith("/") else addressbook_url + "/"
    return urljoin(base, quote(uid, safe="@-_.~") + ".vcf")


def _dedupe(values: Iterable[str]) -> list[str]:
    out: list[str] = []
    for v in values:
        if v and v not in out:
            out.append(v)
    return out


def _absolute_href(base_url: str, href: str) -> str:
    if href.startswith("http://") or href.startswith("https://"):
        return href
    parsed = urlparse(base_url)
    if href.startswith("/"):
        return f"{parsed.scheme}://{parsed.netloc}{href}"
    return f"{base_url.rstrip('/')}/{href}"


def _xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ---- vCard (RFC 6350 / 3.0) -------------------------------------------------


def _payload_from_params(params: dict) -> dict:
    """Map capability params to build_vcard kwargs (excluding ``uid``)."""
    return {
        "full_name": params.get("full_name"),
        "given_name": params.get("given_name"),
        "family_name": params.get("family_name"),
        "middle_name": params.get("middle_name"),
        "emails": params.get("emails") or [],
        "phones": params.get("phones") or [],
        "addresses": params.get("addresses") or [],
        "organization": params.get("organization"),
        "title": params.get("title"),
        "note": params.get("note"),
        "department": params.get("department"),
        "nickname": params.get("nickname"),
        "birthday": _birthday(params),
        "urls": params.get("urls") or [],
    }


_BIRTHDAY_RE = re.compile(r"(\d{4}|-)-\d{2}-\d{2}|(\d{4}|--)\d{4}")


def _birthday(params: dict) -> Optional[str]:
    """Accept YYYY-MM-DD, YYYYMMDD, or a year-less --MM-DD / --MMDD."""
    value = params.get("birthday")
    if value in (None, ""):
        return None
    if not isinstance(value, str) or not _BIRTHDAY_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, "birthday must be YYYY-MM-DD or --MM-DD")
    return value


def _raw(value: Any, field: str) -> str:
    """A value written to a vCard line unescaped; a line break would add properties."""
    text = str(value)
    if "\r" in text or "\n" in text:
        raise ExecutionError(BAD_REQUEST, f"{field} must not contain line breaks")
    return text


def _type_param(value: Optional[str], field: str) -> str:
    if not value:
        return ""
    if any(ch in value for ch in "\r\n:;"):
        raise ExecutionError(BAD_REQUEST, f"{field} type has invalid characters")
    return f";TYPE={value.upper()}"


def build_vcard(
    *,
    uid: str,
    full_name: Optional[str] = None,
    given_name: Optional[str] = None,
    family_name: Optional[str] = None,
    middle_name: Optional[str] = None,
    emails: Optional[Iterable] = None,
    phones: Optional[Iterable] = None,
    addresses: Optional[Iterable] = None,
    organization: Optional[str] = None,
    title: Optional[str] = None,
    note: Optional[str] = None,
    department: Optional[str] = None,
    nickname: Optional[str] = None,
    birthday: Optional[str] = None,
    urls: Optional[Iterable] = None,
    extra_lines: Optional[Iterable[str]] = None,
) -> str:
    """Serialize a vCard 3.0. iCloud accepts 3.0; 4.0 produces less reliable round-trips."""
    if not (full_name or given_name or family_name):
        raise ExecutionError(
            BAD_REQUEST,
            "vCard needs at least full_name or given_name/family_name",
        )
    fn = full_name or " ".join(p for p in [given_name, middle_name, family_name] if p)
    n = ";".join(
        [
            _escape(family_name or ""),
            _escape(given_name or ""),
            _escape(middle_name or ""),
            "",  # honorific prefixes
            "",  # honorific suffixes
        ]
    )
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"UID:{_escape(uid)}",
        f"FN:{_escape(fn)}",
        f"N:{n}",
    ]
    if organization or department:
        org = _escape(organization or "")
        lines.append(f"ORG:{org};{_escape(department)}" if department else f"ORG:{org}")
    if nickname:
        lines.append(f"NICKNAME:{_escape(nickname)}")
    if birthday:
        lines.append(f"BDAY:{_raw(birthday, 'birthday')}")
    if title:
        lines.append(f"TITLE:{_escape(title)}")
    if note:
        lines.append(f"NOTE:{_escape(note)}")
    for e in emails or []:
        if isinstance(e, str):
            lines.append(f"EMAIL:{_raw(e, 'email')}")
        else:
            address = e.get("address") or e.get("value")
            if not address:
                continue
            param = _type_param(e.get("type"), "email")
            lines.append(f"EMAIL{param}:{_raw(address, 'email')}")
    for p in phones or []:
        if isinstance(p, str):
            lines.append(f"TEL:{_raw(p, 'phone')}")
        else:
            number = p.get("number") or p.get("value")
            if not number:
                continue
            param = _type_param(p.get("type"), "phone")
            lines.append(f"TEL{param}:{_raw(number, 'phone')}")
    for a in addresses or []:
        adr = ";".join(
            [
                "",  # po box
                "",  # extended
                _escape(a.get("street") or ""),
                _escape(a.get("city") or ""),
                _escape(a.get("region") or a.get("state") or ""),
                _escape(a.get("postal_code") or ""),
                _escape(a.get("country") or ""),
            ]
        )
        param = _type_param(a.get("type"), "address")
        lines.append(f"ADR{param}:{adr}")
    for u in urls or []:
        if isinstance(u, str):
            lines.append(f"URL:{_raw(u, 'url')}")
        else:
            value = u.get("url") or u.get("value")
            if not value:
                continue
            param = _type_param(u.get("type"), "url")
            lines.append(f"URL{param}:{_raw(value, 'url')}")
    lines.extend(extra_lines or [])
    lines.append("END:VCARD")
    return _serialize_lines(lines)


def build_group_vcard(*, uid: str, name: str, member_uids: Iterable[str]) -> str:
    """Serialize an Apple group card: a vCard 3.0 with X-ADDRESSBOOKSERVER-KIND."""
    escaped = _escape(name)
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"UID:{_escape(uid)}",
        f"FN:{escaped}",
        f"N:{escaped};;;;",
        "X-ADDRESSBOOKSERVER-KIND:group",
        *(_member_line(m) for m in member_uids),
        "END:VCARD",
    ]
    return _serialize_lines(lines)


_GROUP_KIND_PROPS = {"X-ADDRESSBOOKSERVER-KIND", "KIND"}
_GROUP_MEMBER_PROPS = {"X-ADDRESSBOOKSERVER-MEMBER", "MEMBER"}
_GROUP_LIST_PROPS = ("UID", "FN", *sorted(_GROUP_KIND_PROPS | _GROUP_MEMBER_PROPS))

# Properties build_vcard writes itself; update_contact keeps every other line.
_MANAGED_PROPS = {
    "BEGIN",
    "END",
    "VERSION",
    "UID",
    "FN",
    "N",
    "ORG",
    "TITLE",
    "NOTE",
    "EMAIL",
    "TEL",
    "ADR",
    "NICKNAME",
    "BDAY",
    "URL",
}

_PHOTO_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/gif": "GIF"}
_MAX_PHOTO_BYTES = 1024 * 1024
_MAX_PHOTO_DOWNLOAD_BYTES = 5 * 1024 * 1024


def _put_new_group(client, group_url, uid, name, member_uids):
    return client.put_resource(
        group_url,
        build_group_vcard(uid=uid, name=name, member_uids=member_uids),
        content_type="text/vcard; charset=utf-8",
        if_none_match="*",
        extra_ok_statuses=(412,),
    )


def _group_key(name: str) -> str:
    return name.strip().lower()


def _member_uids(values: Optional[Iterable[str]]) -> list[str]:
    """Bare member UIDs, matching what _parse_vcard reports for a group."""
    out = []
    for value in values or []:
        member = str(value).strip()
        if member.lower().startswith("urn:uuid:"):
            member = member[len("urn:uuid:") :]
        out.append(member)
    return _dedupe(out)


def _member_line(member_uid: str) -> str:
    value = member_uid if member_uid.startswith("urn:") else f"urn:uuid:{member_uid}"
    return f"X-ADDRESSBOOKSERVER-MEMBER:{value}"


def _group_view(entry: dict) -> dict:
    return {
        "url": entry.get("url"),
        "etag": entry.get("etag"),
        "uid": entry.get("uid"),
        "name": entry.get("full_name"),
        "member_uids": entry.get("member_uids") or [],
    }


def _serialize_lines(lines: Iterable[str]) -> str:
    return "".join(_fold(line) + "\r\n" for line in lines)


def _fold(line: str, limit: int = 75) -> str:
    """Fold a content line at 75 octets (RFC 6350 section 3.2)."""
    if len(line.encode("utf-8")) <= limit:
        return line
    chunks: list[str] = []
    current = ""
    size = 0
    budget = limit
    for ch in line:
        width = len(ch.encode("utf-8"))
        if size + width > budget:
            chunks.append(current)
            current, size, budget = "", 0, limit - 1
        current += ch
        size += width
    chunks.append(current)
    return "\r\n ".join(chunks)


def _unfold(text: str) -> list[str]:
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    unfolded: list[str] = []
    for line in raw.split("\n"):
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        elif line:
            unfolded.append(line)
    return unfolded


def _prop_name(line: str) -> tuple[Optional[str], str]:
    """Return (group, NAME) for a content line such as ``item1.EMAIL;TYPE=WORK:x``."""
    name = line.partition(":")[0].split(";", 1)[0]
    group, dot, bare = name.rpartition(".")
    return (group.lower() if dot else None), bare.upper()


def _card_lines(text: str) -> list[str]:
    lines = _unfold(text)
    try:
        start = next(i for i, ln in enumerate(lines) if ln.upper() == "BEGIN:VCARD")
        end = next(
            i for i, ln in enumerate(lines) if i > start and ln.upper() == "END:VCARD"
        )
    except StopIteration:
        raise ExecutionError(BAD_REQUEST, "resource is not a vCard")
    return lines[start : end + 1]


def _unmanaged_lines(text: str) -> list[str]:
    """Lines update_contact must carry over: photos, labels, and X- properties.

    A property group (``item1.``) tied to a managed property is dropped whole,
    since the managed value is rewritten without its group label.
    """
    lines = _card_lines(text)
    managed_groups = {
        group
        for group, name in map(_prop_name, lines)
        if group and name in _MANAGED_PROPS
    }
    kept = []
    for line in lines:
        group, name = _prop_name(line)
        if name in _MANAGED_PROPS or (group and group in managed_groups):
            continue
        kept.append(line)
    return kept


def _replace_properties(text: str, names: set, new_lines: Iterable[str]) -> str:
    """Drop every ``names`` property from a vCard and append ``new_lines``."""
    lines = _card_lines(text)
    body = [ln for ln in lines[1:-1] if _prop_name(ln)[1] not in names]
    return _serialize_lines([lines[0], *body, *new_lines, lines[-1]])


def _photo_line(photo_b64: str, content_type: str) -> str:
    vcard_type = _PHOTO_TYPES.get(content_type.lower())
    if not vcard_type:
        raise ExecutionError(
            BAD_REQUEST,
            f"unsupported content_type {content_type!r}; use one of "
            f"{', '.join(sorted(_PHOTO_TYPES))}",
        )
    cleaned = "".join(photo_b64.split())
    try:
        decoded = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError):
        raise ExecutionError(BAD_REQUEST, "photo_bytes_base64 is not valid base64")
    if not decoded:
        raise ExecutionError(BAD_REQUEST, "photo_bytes_base64 is empty")
    if len(decoded) > _MAX_PHOTO_BYTES:
        raise ExecutionError(
            BAD_REQUEST, f"photo exceeds {_MAX_PHOTO_BYTES} bytes ({len(decoded)})"
        )
    return f"PHOTO;ENCODING=b;TYPE={vcard_type}:{cleaned}"


def _extract_photo(text: str) -> dict:
    empty = {
        "has_photo": False,
        "photo_bytes_base64": None,
        "content_type": None,
        "photo_url": None,
    }
    for line in _card_lines(text):
        if _prop_name(line)[1] != "PHOTO":
            continue
        key_part, _, value = line.partition(":")
        params = _parse_params(key_part)
        vtype = (params.get("TYPE") or "").upper()
        content_type = next(
            (ct for ct, t in _PHOTO_TYPES.items() if t == vtype),
            f"image/{vtype.lower()}" if vtype else None,
        )
        if value.startswith("data:"):
            header, _, data = value.partition(",")
            return {
                **empty,
                "has_photo": True,
                "photo_bytes_base64": data,
                "content_type": header[5:].split(";", 1)[0] or content_type,
            }
        if params.get("ENCODING", "").upper() in ("B", "BASE64"):
            return {
                **empty,
                "has_photo": True,
                "photo_bytes_base64": value,
                "content_type": content_type,
            }
        return {**empty, "has_photo": True, "photo_url": value}
    return empty


def _escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def _unescape(value: str) -> str:
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            if nxt in ("n", "N"):
                out.append("\n")
            elif nxt in (";", ",", "\\"):
                out.append(nxt)
            else:
                out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _split_structured(value: str) -> list[str]:
    parts = []
    start = 0
    i = 0
    while i < len(value):
        if value[i] == "\\":
            i += 2
            continue
        if value[i] == ";":
            parts.append(value[start:i])
            start = i + 1
        i += 1
    parts.append(value[start:])
    return parts


def _parse_vcard(text: str) -> dict:
    """Parse a vCard 3.0 body. Tolerant of line folding (RFC 6350 §3.2)."""
    if not text:
        return {}
    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    unfolded: list[str] = []
    for line in raw.split("\n"):
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        else:
            unfolded.append(line)

    out: dict = {
        "emails": [],
        "phones": [],
        "addresses": [],
        "urls": [],
    }
    in_card = False
    for line in unfolded:
        if line.upper() == "BEGIN:VCARD":
            in_card = True
            continue
        if line.upper() == "END:VCARD":
            break
        if not in_card or ":" not in line:
            continue
        key_part, _, value = line.partition(":")
        name = _prop_name(line)[1]
        params = _parse_params(key_part)
        if name == "UID":
            out["uid"] = value
        elif name == "FN":
            out["full_name"] = _unescape(value)
        elif name == "N":
            parts = _split_structured(value)
            while len(parts) < 5:
                parts.append("")
            out["family_name"] = _unescape(parts[0])
            out["given_name"] = _unescape(parts[1])
            out["middle_name"] = _unescape(parts[2])
        elif name == "EMAIL":
            out["emails"].append(
                {"address": value, "type": params.get("TYPE", "").lower() or None}
            )
        elif name == "TEL":
            out["phones"].append(
                {"number": value, "type": params.get("TYPE", "").lower() or None}
            )
        elif name == "ADR":
            parts = _split_structured(value)
            while len(parts) < 7:
                parts.append("")
            out["addresses"].append(
                {
                    "type": params.get("TYPE", "").lower() or None,
                    "street": _unescape(parts[2]),
                    "city": _unescape(parts[3]),
                    "region": _unescape(parts[4]),
                    "postal_code": _unescape(parts[5]),
                    "country": _unescape(parts[6]),
                }
            )
        elif name == "ORG":
            org_parts = _split_structured(value)
            out["organization"] = _unescape(org_parts[0])
            if len(org_parts) > 1 and org_parts[1]:
                out["department"] = _unescape(org_parts[1])
        elif name == "NICKNAME":
            out["nickname"] = _unescape(value)
        elif name == "BDAY":
            out["birthday"] = value
        elif name == "URL":
            out["urls"].append(
                {"url": value, "type": params.get("TYPE", "").lower() or None}
            )
        elif name == "PHOTO":
            out["has_photo"] = True
        elif name in _GROUP_KIND_PROPS:
            out["kind"] = value.strip().lower()
        elif name in _GROUP_MEMBER_PROPS:
            member = value.strip()
            if member.lower().startswith("urn:uuid:"):
                member = member[len("urn:uuid:") :]
            out.setdefault("member_uids", []).append(member)
        elif name == "TITLE":
            out["title"] = _unescape(value)
        elif name == "NOTE":
            out["note"] = _unescape(value)
    return out


def _parse_params(key_part: str) -> dict:
    out: dict = {}
    for chunk in key_part.split(";")[1:]:
        if "=" in chunk:
            k, v = chunk.split("=", 1)
            out[k.upper()] = v
    return out


# ---- Common helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]
