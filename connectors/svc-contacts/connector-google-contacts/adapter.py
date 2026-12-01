"""Google Contacts (People API v1) provider adapter — pure business logic.

Capability map:
    google_contacts.list_contacts     -> GET /v1/people/me/connections
    google_contacts.get_contact       -> GET /v1/{resourceName}
    google_contacts.create_contact    -> POST /v1/people:createContact
    google_contacts.update_contact    -> PATCH /v1/{resourceName}:updateContact
    google_contacts.delete_contact    -> DELETE /v1/{resourceName}:deleteContact
    google_contacts.list_groups       -> GET /v1/contactGroups
    google_contacts.search_contacts   -> GET /v1/people:searchContacts
    google_contacts.get_me            -> GET /v1/people/me
    google_contacts.batch_create_contacts -> POST /v1/people:batchCreateContacts
    google_contacts.batch_update_contacts -> POST /v1/people:batchUpdateContacts
    google_contacts.batch_delete_contacts -> POST /v1/people:batchDeleteContacts
    google_contacts.update_contact_photo  -> PATCH /v1/{resourceName}:updateContactPhoto
    google_contacts.delete_contact_photo  -> DELETE /v1/{resourceName}:deleteContactPhoto
    google_contacts.batch_get_groups      -> GET /v1/contactGroups:batchGet
    google_contacts.search_other_contacts -> GET /v1/otherContacts:search
    google_contacts.copy_other_contact    -> POST /v1/{resourceName}:copyOtherContactToMyContactsGroup
    google_contacts.list_directory_people   -> GET /v1/people:listDirectoryPeople
    google_contacts.search_directory_people -> GET /v1/people:searchDirectoryPeople

Notes:
    - resourceName is `people/c123...` (contacts) or `people/me`. The People
      API returns nested ``names``, ``emailAddresses``, ``phoneNumbers``,
      ``addresses``, etc. Each nested item has metadata identifying its source.
    - Update requires ``etag`` from the latest read AND an ``updatePersonFields``
      query parameter listing which person-fields to overwrite.
"""

import base64
import binascii
import os
import re
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)
from constellation_connector.google import build_oauth_client

PEOPLE_BASE = "https://people.googleapis.com/v1"

DEFAULT_PERSON_FIELDS = (
    "names,nicknames,emailAddresses,phoneNumbers,addresses,organizations,"
    "biographies,birthdays,memberships,photos,metadata"
)

DEFAULT_ME_FIELDS = "names,photos,metadata"

DEFAULT_OTHER_CONTACT_FIELDS = "names,emailAddresses,phoneNumbers,metadata"

DEFAULT_DIRECTORY_FIELDS = (
    "names,emailAddresses,phoneNumbers,organizations,photos,metadata"
)

DEFAULT_DIRECTORY_SOURCES = (
    "DIRECTORY_SOURCE_TYPE_DOMAIN_CONTACT",
    "DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE",
)

_RESOURCE_PATTERNS = {
    "people": re.compile(r"people/[A-Za-z0-9_-]+"),
    "contactGroups": re.compile(r"contactGroups/[A-Za-z0-9_-]+"),
    "otherContacts": re.compile(r"otherContacts/[A-Za-z0-9_-]+"),
}

# When updating, callers pass a subset of these. We auto-derive when omitted.
UPDATABLE_FIELDS = {
    "names",
    "nicknames",
    "emailAddresses",
    "phoneNumbers",
    "addresses",
    "organizations",
    "biographies",
    "birthdays",
    "memberships",
    "userDefined",
}


class GoogleContactsAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("GOOGLE_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=PEOPLE_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "google_contacts.list_contacts", credentials, params={"page_size": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "google_contacts.list_contacts": self._list_contacts,
            "google_contacts.get_contact": self._get_contact,
            "google_contacts.create_contact": self._create_contact,
            "google_contacts.update_contact": self._update_contact,
            "google_contacts.delete_contact": self._delete_contact,
            "google_contacts.list_groups": self._list_groups,
            "google_contacts.search_contacts": self._search_contacts,
            "google_contacts.batch_get_contacts": self._batch_get_contacts,
            "google_contacts.get_group": self._get_group,
            "google_contacts.create_group": self._create_group,
            "google_contacts.update_group": self._update_group,
            "google_contacts.delete_group": self._delete_group,
            "google_contacts.modify_group_members": self._modify_group_members,
            "google_contacts.list_other_contacts": self._list_other_contacts,
            "google_contacts.get_me": self._get_me,
            "google_contacts.batch_create_contacts": self._batch_create_contacts,
            "google_contacts.batch_update_contacts": self._batch_update_contacts,
            "google_contacts.batch_delete_contacts": self._batch_delete_contacts,
            "google_contacts.update_contact_photo": self._update_contact_photo,
            "google_contacts.delete_contact_photo": self._delete_contact_photo,
            "google_contacts.batch_get_groups": self._batch_get_groups,
            "google_contacts.search_other_contacts": self._search_other_contacts,
            "google_contacts.copy_other_contact": self._copy_other_contact,
            "google_contacts.list_directory_people": self._list_directory_people,
            "google_contacts.search_directory_people": self._search_directory_people,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        http = self._http_factory()
        return http, oauth.auth_header()

    # -- Reads ----------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query: dict[str, str] = {
            "personFields": params.get("person_fields", DEFAULT_PERSON_FIELDS),
            "pageSize": str(_clamp(params.get("page_size", 100), 1, 1000)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
            query["requestSyncToken"] = "true"
        elif params.get("request_sync_token", True):
            query["requestSyncToken"] = "true"
        if params.get("sort_order"):
            query["sortOrder"] = params["sort_order"]

        resp = http.get_json("/people/me/connections", params=query, headers=auth)
        return {
            "contacts": [_strip_contact(c) for c in resp.get("connections", [])],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
            "total_people": resp.get("totalPeople"),
        }

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "people")
        http, auth = self._http(credentials)
        query = {"personFields": params.get("person_fields", DEFAULT_PERSON_FIELDS)}
        resp = http.get_json(f"/{resource}", params=query, headers=auth)
        return {"contact": _strip_contact(resp)}

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query = {"pageSize": str(_clamp(params.get("page_size", 100), 1, 1000))}
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
        if params.get("group_fields"):
            query["groupFields"] = params["group_fields"]
        resp = http.get_json("/contactGroups", params=query, headers=auth)
        return {
            "groups": [
                {
                    "resource_name": g.get("resourceName"),
                    "name": g.get("name"),
                    "formatted_name": g.get("formattedName"),
                    "group_type": g.get("groupType"),
                    "member_count": g.get("memberCount"),
                    "etag": g.get("etag"),
                }
                for g in resp.get("contactGroups", [])
            ],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
            "total_items": resp.get("totalItems"),
        }

    def _search_contacts(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        http, auth = self._http(credentials)
        resp = http.get_json(
            "/people:searchContacts",
            params={
                "query": query_str,
                "readMask": params.get("person_fields", DEFAULT_PERSON_FIELDS),
                "pageSize": str(_clamp(params.get("page_size", 30), 1, 30)),
            },
            headers=auth,
        )
        return {
            "results": [
                _strip_contact(r["person"])
                for r in resp.get("results", [])
                if r.get("person")
            ]
        }

    # -- Mutations ------------------------------------------------------------

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        body = _build_person_payload(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "create_contact needs at least name/email/phone"
            )
        http, auth = self._http(credentials)
        resp = http.post(
            "/people:createContact",
            json=body,
            params={"personFields": DEFAULT_PERSON_FIELDS},
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"contact": _strip_contact(resp)}

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "people")
        etag = _required(params, "etag")
        body = _build_person_payload(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        body["etag"] = etag
        update_fields = params.get("update_person_fields") or ",".join(
            sorted(set(body.keys()) & UPDATABLE_FIELDS)
        )
        if not update_fields:
            raise ExecutionError(
                BAD_REQUEST,
                "no updatable fields detected — supply update_person_fields",
            )

        http, auth = self._http(credentials)
        resp = http.patch(
            f"/{resource}:updateContact",
            json=body,
            params={
                "updatePersonFields": update_fields,
                "personFields": DEFAULT_PERSON_FIELDS,
            },
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"contact": _strip_contact(resp)}

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "people")
        http, auth = self._http(credentials)
        http.delete(f"/{resource}:deleteContact", headers=auth)
        return {"deleted": True, "resource_name": resource}

    # -- Batch / group / other contacts --------------------------------------

    def _batch_get_contacts(self, params: dict, credentials: dict) -> dict:
        names = params.get("resource_names") or []
        if not names:
            raise ExecutionError(BAD_REQUEST, "resource_names must not be empty")
        http, auth = self._http(credentials)
        # Graph requires the parameter repeated, but the People API accepts a
        # comma-separated string for resourceNames.
        query: list[tuple[str, str]] = [
            ("personFields", params.get("person_fields", DEFAULT_PERSON_FIELDS)),
        ]
        for n in names:
            query.append(("resourceNames", n))
        resp = http.get_json("/people:batchGet", params=query, headers=auth)
        return {
            "responses": [
                {
                    "requested_resource_name": r.get("requestedResourceName"),
                    "status": r.get("status"),
                    "person": _strip_contact(r["person"]) if r.get("person") else None,
                }
                for r in resp.get("responses") or []
            ]
        }

    def _get_group(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "contactGroups")
        http, auth = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("max_members") is not None:
            query["maxMembers"] = str(int(params["max_members"]))
        if params.get("group_fields"):
            query["groupFields"] = params["group_fields"]
        resp = http.get_json(f"/{resource}", params=query, headers=auth)
        return {"group": _strip_group(resp)}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict = {"contactGroup": {"name": name}}
        if params.get("client_data"):
            body["contactGroup"]["clientData"] = params["client_data"]
        http, auth = self._http(credentials)
        resp = http.post(
            "/contactGroups",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"group": _strip_group(resp)}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "contactGroups")
        name = _required(params, "name")
        body: dict = {
            "contactGroup": {"name": name},
            "updateGroupFields": "name",
        }
        if params.get("client_data"):
            body["contactGroup"]["clientData"] = params["client_data"]
            body["updateGroupFields"] = "name,clientData"
        http, auth = self._http(credentials)
        resp = http.put(
            f"/{resource}",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"group": _strip_group(resp)}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "contactGroups")
        http, auth = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("delete_contacts"):
            query["deleteContacts"] = "true"
        http.delete(f"/{resource}", params=query, headers=auth)
        return {"deleted": True, "resource_name": resource}

    def _modify_group_members(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "contactGroups")
        body: dict = {}
        if params.get("resource_names_to_add"):
            body["resourceNamesToAdd"] = list(params["resource_names_to_add"])
        if params.get("resource_names_to_remove"):
            body["resourceNamesToRemove"] = list(params["resource_names_to_remove"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "supply resource_names_to_add or resource_names_to_remove",
            )
        http, auth = self._http(credentials)
        resp = http.post(
            f"/{resource}/members:modify",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "not_found_resource_names": resp.get("notFoundResourceNames") or [],
            "can_not_remove_last_contact_group_resource_names": resp.get(
                "canNotRemoveLastContactGroupResourceNames"
            )
            or [],
        }

    def _list_other_contacts(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query: dict[str, str] = {
            "readMask": params.get(
                "read_mask", "names,emailAddresses,phoneNumbers,metadata"
            ),
            "pageSize": str(_clamp(params.get("page_size", 100), 1, 1000)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("sync_token"):
            query["syncToken"] = params["sync_token"]
            query["requestSyncToken"] = "true"
        elif params.get("request_sync_token"):
            query["requestSyncToken"] = "true"
        resp = http.get_json("/otherContacts", params=query, headers=auth)
        return {
            "other_contacts": [
                _strip_contact(c) for c in resp.get("otherContacts") or []
            ],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    def _search_other_contacts(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        http, auth = self._http(credentials)
        resp = http.get_json(
            "/otherContacts:search",
            params={
                "query": query_str,
                "readMask": params.get("read_mask") or DEFAULT_OTHER_CONTACT_FIELDS,
                "pageSize": str(_clamp(params.get("page_size", 30), 1, 30)),
            },
            headers=auth,
        )
        return {
            "results": [
                _strip_contact(r["person"])
                for r in resp.get("results") or []
                if r.get("person")
            ]
        }

    def _copy_other_contact(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "otherContacts")
        body: dict = {
            "copyMask": params.get("copy_mask") or "names,emailAddresses,phoneNumbers"
        }
        if params.get("read_mask"):
            body["readMask"] = params["read_mask"]
        http, auth = self._http(credentials)
        resp = http.post(
            f"/{resource}:copyOtherContactToMyContactsGroup",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"contact": _strip_contact(resp)}

    # -- Profile / directory --------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query = {"personFields": params.get("person_fields") or DEFAULT_ME_FIELDS}
        resp = http.get_json("/people/me", params=query, headers=auth)
        return {"profile": _strip_contact(resp)}

    def _list_directory_people(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query = _directory_query(params, max_page=1000)
        if params.get("sync_token"):
            query.append(("syncToken", params["sync_token"]))
            query.append(("requestSyncToken", "true"))
        elif params.get("request_sync_token"):
            query.append(("requestSyncToken", "true"))
        resp = http.get_json("/people:listDirectoryPeople", params=query, headers=auth)
        return {
            "people": [_strip_contact(p) for p in resp.get("people") or []],
            "next_page_token": resp.get("nextPageToken"),
            "next_sync_token": resp.get("nextSyncToken"),
        }

    def _search_directory_people(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        http, auth = self._http(credentials)
        query = [("query", query_str), *_directory_query(params, max_page=500)]
        resp = http.get_json(
            "/people:searchDirectoryPeople", params=query, headers=auth
        )
        return {
            "people": [_strip_contact(p) for p in resp.get("people") or []],
            "next_page_token": resp.get("nextPageToken"),
            "total_size": resp.get("totalSize"),
        }

    # -- Batch contact writes -------------------------------------------------

    def _batch_create_contacts(self, params: dict, credentials: dict) -> dict:
        contacts = params.get("contacts") or []
        if not contacts:
            raise ExecutionError(BAD_REQUEST, "contacts must not be empty")
        if len(contacts) > 200:
            raise ExecutionError(BAD_REQUEST, "at most 200 contacts per call")
        people = []
        for i, c in enumerate(contacts):
            person = _build_person_payload(c)
            if not person:
                raise ExecutionError(
                    BAD_REQUEST, f"contacts[{i}] needs at least name/email/phone"
                )
            people.append({"contactPerson": person})
        http, auth = self._http(credentials)
        resp = http.post(
            "/people:batchCreateContacts",
            json={
                "contacts": people,
                "readMask": params.get("read_mask") or DEFAULT_PERSON_FIELDS,
            },
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "created_people": [
                _strip_person_response(r) for r in resp.get("createdPeople") or []
            ]
        }

    def _batch_update_contacts(self, params: dict, credentials: dict) -> dict:
        contacts = params.get("contacts") or []
        if not contacts:
            raise ExecutionError(BAD_REQUEST, "contacts must not be empty")
        if len(contacts) > 200:
            raise ExecutionError(BAD_REQUEST, "at most 200 contacts per call")
        explicit_mask = params.get("update_person_fields")
        people: dict[str, dict] = {}
        fields: Optional[set[str]] = None
        for i, c in enumerate(contacts):
            resource = _resource_name(c, "resource_name", "people")
            if resource in people:
                raise ExecutionError(
                    BAD_REQUEST, f"contacts[{i}] repeats resource_name {resource}"
                )
            etag = _required(c, "etag")
            person = _build_person_payload(c)
            if not person:
                raise ExecutionError(BAD_REQUEST, f"contacts[{i}] has no fields")
            person_fields = set(person.keys()) & UPDATABLE_FIELDS
            # Google applies one updateMask to every contact and clears masked
            # fields a contact omits, so derived masks must agree.
            if not explicit_mask and fields is not None and person_fields != fields:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"contacts[{i}] sets different fields than contacts[0]; "
                    "supply the same fields for every contact or "
                    "pass update_person_fields",
                )
            fields = person_fields
            people[resource] = {**person, "etag": etag}
        update_mask = explicit_mask or ",".join(sorted(fields or ()))
        http, auth = self._http(credentials)
        resp = http.post(
            "/people:batchUpdateContacts",
            json={
                "contacts": people,
                "updateMask": update_mask,
                "readMask": params.get("read_mask") or DEFAULT_PERSON_FIELDS,
            },
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "update_result": {
                name: _strip_person_response(r)
                for name, r in (resp.get("updateResult") or {}).items()
            }
        }

    def _batch_delete_contacts(self, params: dict, credentials: dict) -> dict:
        names = params.get("resource_names") or []
        if not names:
            raise ExecutionError(BAD_REQUEST, "resource_names must not be empty")
        if len(names) > 500:
            raise ExecutionError(BAD_REQUEST, "at most 500 resource_names per call")
        for n in names:
            _check_resource_name(n, "people", "resource_names")
        http, auth = self._http(credentials)
        http.post(
            "/people:batchDeleteContacts",
            json={"resourceNames": list(names)},
            headers={**auth, "Content-Type": "application/json"},
        )
        return {"deleted": True, "resource_names": list(names)}

    # -- Photos ---------------------------------------------------------------

    def _update_contact_photo(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "people")
        photo = _required(params, "photo_bytes_base64")
        try:
            base64.b64decode(photo, validate=True)
        except (binascii.Error, ValueError) as e:
            raise ExecutionError(
                BAD_REQUEST, "photo_bytes_base64 is not valid base64"
            ) from e
        http, auth = self._http(credentials)
        resp = http.patch(
            f"/{resource}:updateContactPhoto",
            json={
                "photoBytes": photo,
                "personFields": params.get("person_fields") or DEFAULT_PERSON_FIELDS,
            },
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"contact": _strip_contact(resp.get("person") or {})}

    def _delete_contact_photo(self, params: dict, credentials: dict) -> dict:
        resource = _resource_name(params, "resource_name", "people")
        http, auth = self._http(credentials)
        resp = http.delete(
            f"/{resource}:deleteContactPhoto",
            params={
                "personFields": params.get("person_fields") or DEFAULT_PERSON_FIELDS
            },
            headers=auth,
        ).json()
        return {"contact": _strip_contact(resp.get("person") or {})}

    # -- Group batch ----------------------------------------------------------

    def _batch_get_groups(self, params: dict, credentials: dict) -> dict:
        names = params.get("resource_names") or []
        if not names:
            raise ExecutionError(BAD_REQUEST, "resource_names must not be empty")
        if len(names) > 200:
            raise ExecutionError(BAD_REQUEST, "at most 200 resource_names per call")
        query: list[tuple[str, str]] = []
        for n in names:
            _check_resource_name(n, "contactGroups", "resource_names")
            query.append(("resourceNames", n))
        if params.get("max_members") is not None:
            query.append(("maxMembers", str(int(params["max_members"]))))
        if params.get("group_fields"):
            query.append(("groupFields", params["group_fields"]))
        http, auth = self._http(credentials)
        resp = http.get_json("/contactGroups:batchGet", params=query, headers=auth)
        return {
            "responses": [
                {
                    "requested_resource_name": r.get("requestedResourceName"),
                    "status": r.get("status"),
                    "group": (
                        _strip_group(r["contactGroup"])
                        if r.get("contactGroup")
                        else None
                    ),
                }
                for r in resp.get("responses") or []
            ]
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _resource_name(params: dict, name: str, collection: str) -> str:
    value = _required(params, name)
    _check_resource_name(value, collection, name)
    return value


def _check_resource_name(value: Any, collection: str, name: str) -> None:
    if not isinstance(value, str) or not _RESOURCE_PATTERNS[collection].fullmatch(
        value
    ):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must look like {collection}/<id>, got {value!r}"
        )


def _directory_query(params: dict, max_page: int) -> list[tuple[str, str]]:
    query: list[tuple[str, str]] = [
        ("readMask", params.get("read_mask") or DEFAULT_DIRECTORY_FIELDS),
        ("pageSize", str(_clamp(params.get("page_size", 100), 1, max_page))),
    ]
    for src in params.get("sources") or DEFAULT_DIRECTORY_SOURCES:
        query.append(("sources", src))
    if params.get("merge_contacts"):
        query.append(("mergeSources", "DIRECTORY_MERGE_SOURCE_TYPE_CONTACT"))
    if params.get("page_token"):
        query.append(("pageToken", params["page_token"]))
    return query


def _strip_person_response(r: dict) -> dict:
    return {
        "requested_resource_name": r.get("requestedResourceName"),
        "status": r.get("status"),
        "person": _strip_contact(r["person"]) if r.get("person") else None,
    }


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _build_person_payload(params: dict) -> dict:
    body: dict = {}

    if "given_name" in params or "family_name" in params or "display_name" in params:
        name: dict = {}
        if "given_name" in params:
            name["givenName"] = params["given_name"]
        if "family_name" in params:
            name["familyName"] = params["family_name"]
        if "middle_name" in params:
            name["middleName"] = params["middle_name"]
        if "display_name" in params:
            name["displayName"] = params["display_name"]
        body["names"] = [name]

    if "emails" in params:
        body["emailAddresses"] = [
            ({"value": e} if isinstance(e, str) else _email_payload(e))
            for e in params["emails"]
        ]
    if "phones" in params:
        body["phoneNumbers"] = [
            ({"value": p} if isinstance(p, str) else _phone_payload(p))
            for p in params["phones"]
        ]
    if "addresses" in params:
        body["addresses"] = [_address_payload(a) for a in params["addresses"]]
    if "organizations" in params:
        body["organizations"] = [
            (
                {"name": o}
                if isinstance(o, str)
                else {
                    k: v
                    for k, v in {
                        "name": o.get("name"),
                        "title": o.get("title"),
                        "department": o.get("department"),
                    }.items()
                    if v is not None
                }
            )
            for o in params["organizations"]
        ]
    if "biography" in params:
        body["biographies"] = [
            {"value": params["biography"], "contentType": "TEXT_PLAIN"}
        ]
    return body


def _email_payload(e: dict) -> dict:
    return {
        k: v for k, v in {"value": e.get("address"), "type": e.get("type")}.items() if v
    }


def _phone_payload(p: dict) -> dict:
    return {
        k: v for k, v in {"value": p.get("number"), "type": p.get("type")}.items() if v
    }


def _address_payload(a: dict) -> dict:
    return {
        k: v
        for k, v in {
            "type": a.get("type"),
            "streetAddress": a.get("street"),
            "city": a.get("city"),
            "region": a.get("state") or a.get("region"),
            "postalCode": a.get("postal_code") or a.get("postalCode"),
            "country": a.get("country"),
        }.items()
        if v
    }


def _strip_contact(p: dict) -> dict:
    names = p.get("names") or []
    primary_name = names[0] if names else {}
    return {
        "resource_name": p.get("resourceName"),
        "etag": p.get("etag"),
        "display_name": primary_name.get("displayName"),
        "given_name": primary_name.get("givenName"),
        "family_name": primary_name.get("familyName"),
        "middle_name": primary_name.get("middleName"),
        "emails": [
            {
                "address": e.get("value"),
                "type": e.get("type"),
                "primary": _is_primary(e),
            }
            for e in p.get("emailAddresses") or []
        ],
        "phones": [
            {
                "number": ph.get("value"),
                "type": ph.get("type"),
                "primary": _is_primary(ph),
            }
            for ph in p.get("phoneNumbers") or []
        ],
        "addresses": [
            {
                "type": a.get("type"),
                "formatted": a.get("formattedValue"),
                "street": a.get("streetAddress"),
                "city": a.get("city"),
                "region": a.get("region"),
                "postal_code": a.get("postalCode"),
                "country": a.get("country"),
            }
            for a in p.get("addresses") or []
        ],
        "organizations": [
            {
                "name": o.get("name"),
                "title": o.get("title"),
                "department": o.get("department"),
            }
            for o in p.get("organizations") or []
        ],
        "biographies": [
            b.get("value") for b in (p.get("biographies") or []) if b.get("value")
        ],
        "memberships": [
            (m.get("contactGroupMembership") or {}).get("contactGroupResourceName")
            for m in (p.get("memberships") or [])
        ],
        "photo_urls": [
            ph.get("url") for ph in (p.get("photos") or []) if ph.get("url")
        ],
    }


def _strip_group(g: dict) -> dict:
    return {
        "resource_name": g.get("resourceName"),
        "name": g.get("name"),
        "formatted_name": g.get("formattedName"),
        "group_type": g.get("groupType"),
        "member_count": g.get("memberCount"),
        "etag": g.get("etag"),
        "client_data": g.get("clientData"),
    }


def _is_primary(field: dict) -> bool:
    meta = field.get("metadata") or {}
    return bool(meta.get("primary"))
