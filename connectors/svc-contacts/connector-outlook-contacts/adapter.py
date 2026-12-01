"""Outlook Contacts (Microsoft Graph) provider adapter — pure business logic.

Capability map:
    outlook_contacts.list_contacts    -> GET /me/contacts
    outlook_contacts.get_contact      -> GET /me/contacts/{id}
    outlook_contacts.create_contact   -> POST /me/contactFolders/{folder}/contacts (or /me/contacts)
    outlook_contacts.update_contact   -> PATCH /me/contacts/{id}
    outlook_contacts.delete_contact   -> DELETE /me/contacts/{id}
    outlook_contacts.list_folders     -> GET /me/contactFolders
    outlook_contacts.delta_contacts   -> GET /me/contactFolders/{folder}/contacts/delta (or /me/contacts/delta)
    outlook_contacts.permanent_delete_contact -> POST /me/contacts/{id}/permanentDelete
    outlook_contacts.get_contact_photo_metadata -> GET /me/contacts/{id}/photo
    outlook_contacts.get_folder       -> GET /me/contactFolders/{id}
    outlook_contacts.create_folder    -> POST /me/contactFolders (or {parent}/childFolders)
    outlook_contacts.update_folder    -> PATCH /me/contactFolders/{id}
    outlook_contacts.delete_folder    -> DELETE /me/contactFolders/{id}
    outlook_contacts.permanent_delete_folder -> POST /me/contactFolders/{id}/permanentDelete
    outlook_contacts.list_child_folders -> GET /me/contactFolders/{id}/childFolders
    outlook_contacts.delta_folders    -> GET /me/contactFolders/delta
    outlook_contacts.list_contact_extensions  -> GET /me/contacts/{id}?$expand=extensions
    outlook_contacts.get_contact_extension    -> GET /me/contacts/{id}/extensions/{name}
    outlook_contacts.create_contact_extension -> POST /me/contacts/{id}/extensions
    outlook_contacts.update_contact_extension -> PATCH /me/contacts/{id}/extensions/{name}
    outlook_contacts.delete_contact_extension -> DELETE /me/contacts/{id}/extensions/{name}
    outlook_contacts.get_contact_extended_property -> GET /me/contacts/{id}?$expand=...ExtendedProperties
    outlook_contacts.set_contact_extended_property -> PATCH /me/contacts/{id}
    outlook_contacts.get_folder_extended_property  -> GET /me/contactFolders/{id}?$expand=...
    outlook_contacts.set_folder_extended_property  -> PATCH /me/contactFolders/{id}
    outlook_contacts.list_categories  -> GET /me/outlook/masterCategories
    outlook_contacts.get_category     -> GET /me/outlook/masterCategories/{id}
    outlook_contacts.create_category  -> POST /me/outlook/masterCategories
    outlook_contacts.update_category  -> PATCH /me/outlook/masterCategories/{id}
    outlook_contacts.delete_category  -> DELETE /me/outlook/masterCategories/{id}
    outlook_contacts.get_me           -> GET /me
    outlook_contacts.create_subscription -> POST /subscriptions
    outlook_contacts.list_subscriptions  -> GET /subscriptions
    outlook_contacts.get_subscription    -> GET /subscriptions/{id}
    outlook_contacts.renew_subscription  -> PATCH /subscriptions/{id}
    outlook_contacts.delete_subscription -> DELETE /subscriptions/{id}
    outlook_contacts.reauthorize_subscription -> POST /subscriptions/{id}/reauthorize
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    probe_verify,
)
from constellation_connector.microsoft_graph import (
    GRAPH_BASE,
    TENANT_COMMON,
    graph_client_from_credentials,
)


class OutlookContactsAdapter:
    """Adapter for Microsoft Outlook Contacts via the Graph API."""

    CONTACT_SELECT = (
        "id,displayName,givenName,surname,middleName,nickName,companyName,"
        "jobTitle,emailAddresses,businessPhones,mobilePhone,homePhones,"
        "homeAddress,businessAddress,otherAddress,birthday,personalNotes,"
        "categories,parentFolderId,createdDateTime,lastModifiedDateTime,"
        "title,generation,initials,yomiGivenName,yomiSurname,yomiCompanyName,"
        "department,officeLocation,profession,manager,assistantName,spouseName,"
        "children,imAddresses,businessHomePage,fileAs,changeKey,"
        "primaryEmailAddress,secondaryEmailAddress,tertiaryEmailAddress"
    )

    def __init__(
        self,
        tenant: str = TENANT_COMMON,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.tenant = tenant or os.environ.get("MS_TENANT", TENANT_COMMON)
        self.client_id = client_id or os.environ.get("MS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("MS_CLIENT_SECRET")
        self._graph_client_factory = graph_client_from_credentials

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "outlook_contacts.list_folders", credentials, params={"top": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "outlook_contacts.list_contacts": self._list_contacts,
            "outlook_contacts.get_contact": self._get_contact,
            "outlook_contacts.create_contact": self._create_contact,
            "outlook_contacts.update_contact": self._update_contact,
            "outlook_contacts.delete_contact": self._delete_contact,
            "outlook_contacts.list_folders": self._list_folders,
            "outlook_contacts.delta_contacts": self._delta_contacts,
            "outlook_contacts.get_contact_photo": self._get_contact_photo,
            "outlook_contacts.set_contact_photo": self._set_contact_photo,
            "outlook_contacts.permanent_delete_contact": self._permanent_delete_contact,
            "outlook_contacts.get_contact_photo_metadata": self._get_contact_photo_metadata,
            "outlook_contacts.get_folder": self._get_folder,
            "outlook_contacts.create_folder": self._create_folder,
            "outlook_contacts.update_folder": self._update_folder,
            "outlook_contacts.delete_folder": self._delete_folder,
            "outlook_contacts.permanent_delete_folder": self._permanent_delete_folder,
            "outlook_contacts.list_child_folders": self._list_child_folders,
            "outlook_contacts.delta_folders": self._delta_folders,
            "outlook_contacts.list_contact_extensions": self._list_contact_extensions,
            "outlook_contacts.get_contact_extension": self._get_contact_extension,
            "outlook_contacts.create_contact_extension": self._create_contact_extension,
            "outlook_contacts.update_contact_extension": self._update_contact_extension,
            "outlook_contacts.delete_contact_extension": self._delete_contact_extension,
            "outlook_contacts.get_contact_extended_property": self._get_contact_xprop,
            "outlook_contacts.set_contact_extended_property": self._set_contact_xprop,
            "outlook_contacts.get_folder_extended_property": self._get_folder_xprop,
            "outlook_contacts.set_folder_extended_property": self._set_folder_xprop,
            "outlook_contacts.list_categories": self._list_categories,
            "outlook_contacts.get_category": self._get_category,
            "outlook_contacts.create_category": self._create_category,
            "outlook_contacts.update_category": self._update_category,
            "outlook_contacts.delete_category": self._delete_category,
            "outlook_contacts.get_me": self._get_me,
            "outlook_contacts.create_subscription": self._create_subscription,
            "outlook_contacts.list_subscriptions": self._list_subscriptions,
            "outlook_contacts.get_subscription": self._get_subscription,
            "outlook_contacts.renew_subscription": self._renew_subscription,
            "outlook_contacts.delete_subscription": self._delete_subscription,
            "outlook_contacts.reauthorize_subscription": self._reauthorize_subscription,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _graph(self, credentials: dict):
        return self._graph_client_factory(
            credentials=credentials,
            tenant=self.tenant,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )

    # -- Reads ----------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        if params.get("next_link"):
            page = graph.get(_graph_link(params["next_link"], "next_link"))
            return {
                "contacts": [_strip_contact(c) for c in page.get("value", [])],
                "next_link": page.get("@odata.nextLink"),
            }
        path = "/me/contacts"
        if params.get("folder_id"):
            path = f"/me/contactFolders/{_segment(params['folder_id'], 'folder_id')}/contacts"

        query: dict[str, str] = {
            "$select": params.get("select", self.CONTACT_SELECT),
            "$top": str(_clamp(params.get("top", 50), 1, 200)),
            "$orderby": params.get("orderby", "displayName ASC"),
        }
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("search"):
            query["$search"] = f'"{params["search"]}"'
            query.pop("$orderby", None)  # $search forbids $orderby
        if params.get("skip"):
            query["$skip"] = str(int(params["skip"]))
        if params.get("count"):
            query["$count"] = "true"

        page = graph.get(path, params=query)
        result = {
            "contacts": [_strip_contact(c) for c in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }
        if params.get("count"):
            result["total_count"] = page.get("@odata.count")
        return result

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        graph = self._graph(credentials)
        contact = graph.get(f"/me/contacts/{contact_id}")
        return {"contact": _strip_contact(contact)}

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        return self._folder_page("/me/contactFolders", params, credentials)

    def _list_child_folders(self, params: dict, credentials: dict) -> dict:
        folder_id = _id(params, "folder_id")
        return self._folder_page(
            f"/me/contactFolders/{folder_id}/childFolders", params, credentials
        )

    def _folder_page(self, path: str, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        if params.get("next_link"):
            page = graph.get(_graph_link(params["next_link"], "next_link"))
        else:
            query = {"$top": str(_clamp(params.get("top", 50), 1, 250))}
            if params.get("skip"):
                query["$skip"] = str(int(params["skip"]))
            page = graph.get(path, params=query)
        return {
            "folders": [_strip_folder(f) for f in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _id(params, "folder_id")
        graph = self._graph(credentials)
        return {"folder": _strip_folder(graph.get(f"/me/contactFolders/{folder_id}"))}

    # -- Mutations ------------------------------------------------------------

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        folder = params.get("folder_id")
        path = (
            f"/me/contactFolders/{_segment(folder, 'folder_id')}/contacts"
            if folder
            else "/me/contacts"
        )
        body = _build_contact_payload(params, require_minimal=True)
        created = graph.post(path, json=body)
        return {"contact": _strip_contact(created)}

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        graph = self._graph(credentials)
        body = _build_contact_payload(params, require_minimal=False)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        updated = graph.patch(f"/me/contacts/{contact_id}", json=body)
        return {"contact": _strip_contact(updated)}

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/contacts/{_segment(contact_id, 'contact_id')}")
        return {"deleted": True, "contact_id": contact_id}

    def _permanent_delete_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        graph = self._graph(credentials)
        graph.post(f"/me/contacts/{_segment(contact_id, 'contact_id')}/permanentDelete")
        return {"deleted": True, "permanent": True, "contact_id": contact_id}

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "display_name")
        graph = self._graph(credentials)
        parent = params.get("parent_folder_id")
        path = (
            f"/me/contactFolders/{_segment(parent, 'parent_folder_id')}/childFolders"
            if parent
            else "/me/contactFolders"
        )
        created = graph.post(path, json={"displayName": name})
        return {"folder": _strip_folder(created)}

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _id(params, "folder_id")
        body: dict = {}
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        if params.get("parent_folder_id"):
            body["parentFolderId"] = params["parent_folder_id"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        updated = graph.patch(f"/me/contactFolders/{folder_id}", json=body)
        return {"folder": _strip_folder(updated)}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/contactFolders/{_segment(folder_id, 'folder_id')}")
        return {"deleted": True, "folder_id": folder_id}

    def _permanent_delete_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        graph.post(
            f"/me/contactFolders/{_segment(folder_id, 'folder_id')}/permanentDelete"
        )
        return {"deleted": True, "permanent": True, "folder_id": folder_id}

    # -- Photo ---------------------------------------------------------------

    def _get_contact_photo(self, params: dict, credentials: dict) -> dict:
        import base64

        contact_id = _id(params, "contact_id")
        graph = self._graph(credentials)
        # Photo is binary, not JSON — drop to the underlying HTTPClient and
        # auth header so we don't decode through GraphClient.get().
        resp = graph.http.get(
            f"/me/contacts/{contact_id}/photo/$value",
            headers=graph._headers(),
        )
        content_type = resp.headers.get("Content-Type", "image/jpeg")
        return {
            "photo_bytes_base64": base64.b64encode(resp.content).decode("ascii"),
            "content_type": content_type,
        }

    def _set_contact_photo(self, params: dict, credentials: dict) -> dict:
        import base64

        contact_id = _required(params, "contact_id")
        b64 = _required(params, "photo_bytes_base64")
        content_type = params.get("content_type", "image/jpeg")
        try:
            data = base64.b64decode(b64)
        except Exception as e:
            raise ExecutionError(BAD_REQUEST, f"invalid base64: {e}") from e
        graph = self._graph(credentials)
        graph.http.put(
            f"/me/contacts/{_segment(contact_id, 'contact_id')}/photo/$value",
            data=data,
            headers={**graph._headers(), "Content-Type": content_type},
        )
        return {"updated": True, "contact_id": contact_id}

    def _get_contact_photo_metadata(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        graph = self._graph(credentials)
        photo = graph.get(f"/me/contacts/{contact_id}/photo")
        return {
            "photo": {
                "id": photo.get("id"),
                "height": photo.get("height"),
                "width": photo.get("width"),
                "content_type": photo.get("@odata.mediaContentType"),
            }
        }

    # -- Open extensions ------------------------------------------------------

    def _list_contact_extensions(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        graph = self._graph(credentials)
        contact = graph.get(
            f"/me/contacts/{contact_id}",
            params={"$select": "id", "$expand": "extensions"},
        )
        return {
            "extensions": [_strip_extension(e) for e in contact.get("extensions") or []]
        }

    def _get_contact_extension(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        name = _id(params, "extension_name")
        graph = self._graph(credentials)
        ext = graph.get(f"/me/contacts/{contact_id}/extensions/{name}")
        return {"extension": _strip_extension(ext)}

    def _create_contact_extension(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        name = _required(params, "extension_name")
        body = {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": name,
            **_extension_data(params),
        }
        graph = self._graph(credentials)
        created = graph.post(f"/me/contacts/{contact_id}/extensions", json=body)
        return {"extension": _strip_extension(created)}

    def _update_contact_extension(self, params: dict, credentials: dict) -> dict:
        contact_id = _id(params, "contact_id")
        name = _required(params, "extension_name")
        data = _extension_data(params)
        if not data:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        body = {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": name,
            **data,
        }
        graph = self._graph(credentials)
        updated = graph.patch(
            f"/me/contacts/{contact_id}/extensions/{_segment(name, 'extension_name')}",
            json=body,
        )
        return {"extension": _strip_extension(updated or body)}

    def _delete_contact_extension(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        name = _required(params, "extension_name")
        graph = self._graph(credentials)
        graph.delete(
            f"/me/contacts/{_segment(contact_id, 'contact_id')}"
            f"/extensions/{_segment(name, 'extension_name')}"
        )
        return {"deleted": True, "contact_id": contact_id, "extension_name": name}

    # -- Extended properties --------------------------------------------------

    def _get_contact_xprop(self, params: dict, credentials: dict) -> dict:
        path = f"/me/contacts/{_id(params, 'contact_id')}"
        return self._get_xprop(path, params, credentials)

    def _set_contact_xprop(self, params: dict, credentials: dict) -> dict:
        path = f"/me/contacts/{_id(params, 'contact_id')}"
        return self._set_xprop(path, params, credentials)

    def _get_folder_xprop(self, params: dict, credentials: dict) -> dict:
        path = f"/me/contactFolders/{_id(params, 'folder_id')}"
        return self._get_xprop(path, params, credentials)

    def _set_folder_xprop(self, params: dict, credentials: dict) -> dict:
        path = f"/me/contactFolders/{_id(params, 'folder_id')}"
        return self._set_xprop(path, params, credentials)

    def _get_xprop(self, path: str, params: dict, credentials: dict) -> dict:
        prop_id = _required(params, "property_id")
        multi = bool(params.get("multi_value"))
        nav = _XPROP_NAV[multi]
        literal = str(prop_id).replace("'", "''")
        graph = self._graph(credentials)
        item = graph.get(
            path,
            params={"$select": "id", "$expand": f"{nav}($filter=id eq '{literal}')"},
        )
        matches = item.get(nav) or []
        if not matches:
            return {"property": None}
        key = "values" if multi else "value"
        return {"property": {"id": matches[0].get("id"), key: matches[0].get("value")}}

    def _set_xprop(self, path: str, params: dict, credentials: dict) -> dict:
        prop_id = _required(params, "property_id")
        has_value = params.get("value") is not None
        has_values = params.get("values") is not None
        if has_value == has_values:
            raise ExecutionError(BAD_REQUEST, "supply exactly one of: value, values")
        if has_values:
            prop = {"id": prop_id, "value": [str(v) for v in params["values"]]}
        else:
            prop = {"id": prop_id, "value": str(params["value"])}
        graph = self._graph(credentials)
        graph.patch(path, json={_XPROP_NAV[has_values]: [prop]})
        return {"updated": True, "property_id": prop_id}

    # -- Categories -----------------------------------------------------------

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        items = graph.iter_items("/me/outlook/masterCategories")
        return {"categories": [_strip_category(c) for c in items]}

    def _get_category(self, params: dict, credentials: dict) -> dict:
        category_id = _id(params, "category_id")
        graph = self._graph(credentials)
        category = graph.get(f"/me/outlook/masterCategories/{category_id}")
        return {"category": _strip_category(category)}

    def _create_category(self, params: dict, credentials: dict) -> dict:
        body = {
            "displayName": _required(params, "display_name"),
            "color": _category_color(params.get("color", "none")),
        }
        graph = self._graph(credentials)
        created = graph.post("/me/outlook/masterCategories", json=body)
        return {"category": _strip_category(created)}

    def _update_category(self, params: dict, credentials: dict) -> dict:
        category_id = _id(params, "category_id")
        body = {"color": _category_color(_required(params, "color"))}
        graph = self._graph(credentials)
        updated = graph.patch(f"/me/outlook/masterCategories/{category_id}", json=body)
        return {"category": _strip_category(updated)}

    def _delete_category(self, params: dict, credentials: dict) -> dict:
        category_id = _required(params, "category_id")
        graph = self._graph(credentials)
        graph.delete(
            f"/me/outlook/masterCategories/{_segment(category_id, 'category_id')}"
        )
        return {"deleted": True, "category_id": category_id}

    # -- Profile ---------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        me = graph.get(
            "/me",
            params={
                "$select": "id,displayName,givenName,surname,mail,userPrincipalName,"
                "preferredLanguage"
            },
        )
        return {
            "user": {
                "id": me.get("id"),
                "display_name": me.get("displayName"),
                "given_name": me.get("givenName"),
                "surname": me.get("surname"),
                "mail": me.get("mail"),
                "user_principal_name": me.get("userPrincipalName"),
                "preferred_language": me.get("preferredLanguage"),
            }
        }

    # -- Change notifications -------------------------------------------------

    def _create_subscription(self, params: dict, credentials: dict) -> dict:
        notification_url = _https_url(params, "notification_url")
        folder = params.get("folder_id")
        resource = (
            f"me/contactFolders/{_segment(folder, 'folder_id')}/contacts"
            if folder
            else "me/contacts"
        )
        change_types = params.get("change_types") or ["created", "updated", "deleted"]
        if not set(change_types) <= {"created", "updated", "deleted"}:
            raise ExecutionError(
                BAD_REQUEST, "change_types must be created, updated or deleted"
            )
        body: dict = {
            "changeType": ",".join(change_types),
            "notificationUrl": notification_url,
            "resource": resource,
            "expirationDateTime": _expiry(params),
        }
        if params.get("client_state"):
            body["clientState"] = params["client_state"]
        if params.get("lifecycle_notification_url"):
            body["lifecycleNotificationUrl"] = _https_url(
                params, "lifecycle_notification_url"
            )
        graph = self._graph(credentials)
        created = graph.post("/subscriptions", json=body)
        return {"subscription": _strip_subscription(created)}

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return {
            "subscriptions": [
                _strip_subscription(sub)
                for sub in graph.iter_items("/subscriptions")
                if _is_contacts_resource(sub.get("resource"))
            ]
        }

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        sub = self._owned_subscription(graph, params)
        return {"subscription": _strip_subscription(sub)}

    def _renew_subscription(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        sub = self._owned_subscription(graph, params)
        updated = graph.patch(
            f"/subscriptions/{_segment(sub['id'], 'subscription_id')}",
            json={"expirationDateTime": _expiry(params)},
        )
        return {"subscription": _strip_subscription(updated)}

    def _delete_subscription(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        sub = self._owned_subscription(graph, params)
        graph.delete(f"/subscriptions/{_segment(sub['id'], 'subscription_id')}")
        return {"deleted": True, "subscription_id": sub["id"]}

    def _reauthorize_subscription(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        sub = self._owned_subscription(graph, params)
        graph.post(
            f"/subscriptions/{_segment(sub['id'], 'subscription_id')}/reauthorize"
        )
        return {"reauthorized": True, "subscription_id": sub["id"]}

    def _owned_subscription(self, graph, params: dict) -> dict:
        sub_id = _id(params, "subscription_id")
        sub = graph.get(f"/subscriptions/{sub_id}")
        if not _is_contacts_resource(sub.get("resource")):
            raise ExecutionError(NOT_FOUND, "subscription is not for Outlook contacts")
        return sub

    # -- Delta ----------------------------------------------------------------

    def _delta_contacts(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        if delta_link:
            path = _graph_link(delta_link, "delta_link")
        elif params.get("folder_id"):
            folder = _segment(params["folder_id"], "folder_id")
            path = f"/me/contactFolders/{folder}/contacts/delta"
        else:
            path = "/me/contacts/delta"
        items, next_delta = graph.delta(path)
        return {
            "contacts": [_strip_contact(c) for c in items],
            "next_delta_link": next_delta,
        }

    def _delta_folders(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        path = (
            _graph_link(delta_link, "delta_link")
            if delta_link
            else "/me/contactFolders/delta"
        )
        items, next_delta = graph.delta(path)
        return {
            "folders": [_strip_folder(f) for f in items],
            "next_delta_link": next_delta,
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(value: Any, name: str) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(text, safe="")


def _id(params: dict, name: str) -> str:
    return _segment(_required(params, name), name)


def _graph_link(link: str, name: str) -> str:
    if not str(link).startswith(GRAPH_BASE + "/"):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a {GRAPH_BASE} URL")
    return link


def _clamp(value: int | None, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _build_contact_payload(params: dict, *, require_minimal: bool) -> dict:
    body: dict = {}

    for src, dst in (
        ("display_name", "displayName"),
        ("given_name", "givenName"),
        ("surname", "surname"),
        ("middle_name", "middleName"),
        ("nickname", "nickName"),
        ("company_name", "companyName"),
        ("job_title", "jobTitle"),
        ("mobile_phone", "mobilePhone"),
        ("personal_notes", "personalNotes"),
        ("birthday", "birthday"),
        ("title", "title"),
        ("generation", "generation"),
        ("initials", "initials"),
        ("yomi_given_name", "yomiGivenName"),
        ("yomi_surname", "yomiSurname"),
        ("yomi_company_name", "yomiCompanyName"),
        ("department", "department"),
        ("office_location", "officeLocation"),
        ("profession", "profession"),
        ("manager", "manager"),
        ("assistant_name", "assistantName"),
        ("spouse_name", "spouseName"),
        ("business_home_page", "businessHomePage"),
        ("file_as", "fileAs"),
    ):
        if src in params:
            body[dst] = params[src]

    if "emails" in params:
        body["emailAddresses"] = [_email_payload(e) for e in params["emails"]]
    for src, dst in (
        ("primary_email", "primaryEmailAddress"),
        ("secondary_email", "secondaryEmailAddress"),
        ("tertiary_email", "tertiaryEmailAddress"),
    ):
        if src in params:
            body[dst] = _email_payload(params[src])
    if "business_phones" in params:
        body["businessPhones"] = list(params["business_phones"])
    if "home_phones" in params:
        body["homePhones"] = list(params["home_phones"])
    if "categories" in params:
        body["categories"] = list(params["categories"])
    if "children" in params:
        body["children"] = list(params["children"])
    if "im_addresses" in params:
        body["imAddresses"] = list(params["im_addresses"])

    for src, dst in (
        ("home_address", "homeAddress"),
        ("business_address", "businessAddress"),
        ("other_address", "otherAddress"),
    ):
        if src in params:
            body[dst] = _normalize_address(params[src])

    if require_minimal and not (
        body.get("displayName")
        or body.get("givenName")
        or body.get("surname")
        or body.get("emailAddresses")
        or body.get("primaryEmailAddress")
        or body.get("secondaryEmailAddress")
        or body.get("tertiaryEmailAddress")
    ):
        raise ExecutionError(
            BAD_REQUEST,
            "create_contact requires at least one of: display_name, given_name, "
            "surname, emails, primary_email, secondary_email, tertiary_email",
        )
    return body


def _email_payload(e: Any) -> dict:
    if isinstance(e, str):
        return {"address": e}
    if not isinstance(e, dict) or not e.get("address"):
        raise ExecutionError(BAD_REQUEST, "email must be a string or {address, name}")
    return {"address": e["address"], "name": e.get("name")}


def _email_out(e: Any) -> Optional[dict]:
    if not e:
        return None
    return {"address": e.get("address"), "name": e.get("name")}


def _normalize_address(addr: Any) -> dict:
    if not isinstance(addr, dict):
        raise ExecutionError(BAD_REQUEST, "address must be an object")
    return {
        "street": addr.get("street"),
        "city": addr.get("city"),
        "state": addr.get("state"),
        "postalCode": addr.get("postal_code") or addr.get("postalCode"),
        "countryOrRegion": (addr.get("country") or addr.get("countryOrRegion")),
    }


SUBSCRIPTION_MAX_MINUTES = 10080


def _https_url(params: dict, name: str) -> str:
    url = str(_required(params, name))
    if not url.startswith("https://"):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an https URL")
    return url


def _expiry(params: dict) -> str:
    minutes = _clamp(
        params.get("expiration_minutes", SUBSCRIPTION_MAX_MINUTES),
        1,
        SUBSCRIPTION_MAX_MINUTES,
    )
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return expires.strftime("%Y-%m-%dT%H:%M:%S.0000000Z")


def _is_contacts_resource(resource: Any) -> bool:
    path = str(resource or "").lstrip("/").lower()
    if not path.startswith(("me/", "users/")):
        return False
    return "/contacts" in path or "/contactfolders" in path


def _strip_subscription(sub: dict) -> dict:
    # clientState is the caller's shared webhook secret; report presence only.
    return {
        "id": sub.get("id"),
        "resource": sub.get("resource"),
        "change_types": [c for c in (sub.get("changeType") or "").split(",") if c],
        "notification_url": sub.get("notificationUrl"),
        "lifecycle_notification_url": sub.get("lifecycleNotificationUrl"),
        "expires_at": sub.get("expirationDateTime"),
        "has_client_state": bool(sub.get("clientState")),
    }


CATEGORY_COLORS = ("none",) + tuple(f"preset{i}" for i in range(25))


def _category_color(color: Any) -> str:
    if color not in CATEGORY_COLORS:
        raise ExecutionError(BAD_REQUEST, "color must be none or preset0..preset24")
    return color


def _strip_category(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "display_name": c.get("displayName"),
        "color": c.get("color"),
    }


_XPROP_NAV = {
    False: "singleValueExtendedProperties",
    True: "multiValueExtendedProperties",
}

_EXTENSION_RESERVED = {"id", "extensionName"}


def _extension_data(params: dict) -> dict:
    data = params.get("data") or {}
    if not isinstance(data, dict):
        raise ExecutionError(BAD_REQUEST, "data must be an object")
    for key in data:
        if key in _EXTENSION_RESERVED or "@" in key:
            raise ExecutionError(BAD_REQUEST, f"reserved key in data: {key}")
    return dict(data)


def _strip_extension(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "extension_name": e.get("extensionName"),
        "data": {
            k: v for k, v in e.items() if k not in _EXTENSION_RESERVED and "@" not in k
        },
    }


def _strip_folder(f: dict) -> dict:
    folder = {
        "id": f.get("id"),
        "display_name": f.get("displayName"),
        "parent_folder_id": f.get("parentFolderId"),
    }
    if "@removed" in f:
        folder["removed"] = True
    return folder


def _strip_contact(c: dict) -> dict:
    contact = {
        "id": c.get("id"),
        "display_name": c.get("displayName"),
        "given_name": c.get("givenName"),
        "surname": c.get("surname"),
        "middle_name": c.get("middleName"),
        "nickname": c.get("nickName"),
        "company_name": c.get("companyName"),
        "job_title": c.get("jobTitle"),
        "emails": [
            {"address": e.get("address"), "name": e.get("name")}
            for e in (c.get("emailAddresses") or [])
        ],
        "primary_email": _email_out(c.get("primaryEmailAddress")),
        "secondary_email": _email_out(c.get("secondaryEmailAddress")),
        "tertiary_email": _email_out(c.get("tertiaryEmailAddress")),
        "business_phones": list(c.get("businessPhones") or []),
        "mobile_phone": c.get("mobilePhone"),
        "home_phones": list(c.get("homePhones") or []),
        "home_address": c.get("homeAddress"),
        "business_address": c.get("businessAddress"),
        "other_address": c.get("otherAddress"),
        "birthday": c.get("birthday"),
        "personal_notes": c.get("personalNotes"),
        "categories": c.get("categories", []),
        "parent_folder_id": c.get("parentFolderId"),
        "created_at": c.get("createdDateTime"),
        "modified_at": c.get("lastModifiedDateTime"),
        "title": c.get("title"),
        "generation": c.get("generation"),
        "initials": c.get("initials"),
        "yomi_given_name": c.get("yomiGivenName"),
        "yomi_surname": c.get("yomiSurname"),
        "yomi_company_name": c.get("yomiCompanyName"),
        "department": c.get("department"),
        "office_location": c.get("officeLocation"),
        "profession": c.get("profession"),
        "manager": c.get("manager"),
        "assistant_name": c.get("assistantName"),
        "spouse_name": c.get("spouseName"),
        "children": list(c.get("children") or []),
        "im_addresses": list(c.get("imAddresses") or []),
        "business_home_page": c.get("businessHomePage"),
        "file_as": c.get("fileAs"),
        "change_key": c.get("changeKey"),
    }
    if "@removed" in c:
        contact["removed"] = True
    return contact
