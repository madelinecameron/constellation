"""Outlook (Microsoft Graph) provider adapter — pure business logic, no gRPC or protobuf.

Capability map:
    outlook.list_messages              -> GET    /me/messages
    outlook.get_message                -> GET    /me/messages/{id}
    outlook.send_message               -> POST   /me/sendMail
    outlook.reply_message              -> POST   /me/messages/{id}/reply
    outlook.forward_message            -> POST   /me/messages/{id}/forward
    outlook.create_draft               -> POST   /me/messages
    outlook.update_message             -> PATCH  /me/messages/{id}
    outlook.send_draft                 -> POST   /me/messages/{id}/send
    outlook.delete_message             -> DELETE /me/messages/{id}  (soft)
    outlook.delete_message_permanent   -> DELETE /me/messages/{id}  (hard; from Deleted Items)
    outlook.move_message               -> POST   /me/messages/{id}/move
    outlook.copy_message               -> POST   /me/messages/{id}/copy
    outlook.list_folders               -> GET    /me/mailFolders
    outlook.create_folder              -> POST   /me/mailFolders[/{parent}/childFolders]
    outlook.delete_folder              -> DELETE /me/mailFolders/{id}
    outlook.list_attachments           -> GET    /me/messages/{id}/attachments
    outlook.get_attachment             -> GET    /me/messages/{id}/attachments/{aid}
    outlook.add_attachment             -> POST   /me/messages/{id}/attachments
    outlook.delta_messages             -> GET    /me/messages/delta (incremental sync)
    outlook.get_me                     -> GET    /me
    outlook.get_message_mime           -> GET    /me/messages/{id}/$value
    outlook.create_reply_draft         -> POST   /me/messages/{id}/createReply[All]
    outlook.create_forward_draft       -> POST   /me/messages/{id}/createForward
    outlook.purge_message              -> POST   /me/messages/{id}/permanentDelete
    outlook.delete_attachment          -> DELETE /me/messages/{id}/attachments/{aid}
    outlook.get_folder                 -> GET    /me/mailFolders/{id}
    outlook.list_child_folders         -> GET    /me/mailFolders/{id}/childFolders
    outlook.update_folder              -> PATCH  /me/mailFolders/{id}
    outlook.move_folder                -> POST   /me/mailFolders/{id}/move
    outlook.copy_folder                -> POST   /me/mailFolders/{id}/copy
    outlook.delta_folders              -> GET    /me/mailFolders/delta
    outlook.create_search_folder       -> POST   /me/mailFolders/{parent}/childFolders (mailSearchFolder)
    outlook.list_rules / create_rule   -> GET/POST /me/mailFolders/inbox/messageRules
    outlook.get/update/delete_rule     -> GET/PATCH/DELETE /me/mailFolders/inbox/messageRules/{id}
    outlook.list_categories / create   -> GET/POST /me/outlook/masterCategories
    outlook.get/update/delete_category -> GET/PATCH/DELETE /me/outlook/masterCategories/{id}
    outlook.*_focused_override(s)      -> /me/inferenceClassification/overrides[/{id}]
    outlook.get_mailbox_settings       -> GET    /me/mailboxSettings
    outlook.update_mailbox_settings    -> PATCH  /me/mailboxSettings
    outlook.list_supported_languages   -> GET    /me/outlook/supportedLanguages
    outlook.list_supported_time_zones  -> GET    /me/outlook/supportedTimeZones
    outlook.get_mail_tips              -> POST   /me/getMailTips
    outlook.send_mime_message          -> POST   /me/sendMail (text/plain, base64 MIME)
    outlook.create_mime_draft          -> POST   /me/messages (text/plain, base64 MIME)
    outlook.add_item_attachment        -> POST   /me/messages/{id}/attachments (itemAttachment)
    outlook.update_search_folder       -> PATCH  /me/mailFolders/{id} (mailSearchFolder)
    outlook.*_message_extension        -> GET/POST/PATCH/DELETE /me/messages/{id}/extensions[/{name}]
    outlook.get_message_extended_properties -> GET /me/messages/{id}?$expand=*ValueExtendedProperties
    outlook.set_message_extended_property   -> PATCH /me/messages/{id}
    outlook.purge_folder               -> POST   /me/mailFolders/{id}/permanentDelete
    outlook.get_folder_extended_properties -> GET /me/mailFolders/{id}?$expand=*ValueExtendedProperties
    outlook.set_folder_extended_property   -> PATCH /me/mailFolders/{id}
    outlook.*_shared_*                 -> same calls under /users/{mailbox} for a mailbox
                                          shared with or delegated to the signed-in user
    outlook.list_notes / create_note   -> GET/POST /me/notes
    outlook.get/update/delete_note     -> GET/PATCH/DELETE /me/notes/{id}
    outlook.delta_notes                -> GET    /me/notes/delta
    outlook.*_note_attachment(s)       -> GET/POST/DELETE /me/notes/{id}/attachments[/{aid}]

Notes:
    - Uses ``GraphClient`` from ``constellation_connector.microsoft_graph`` so the
      ``Prefer: IdType="ImmutableId"`` header is set automatically; otherwise IDs
      rotate on move/copy and break sync state.
    - Token refresh is handled by ``OAuth2Client`` inside GraphClient; expects
      ``MS_CLIENT_ID`` and ``MS_CLIENT_SECRET`` in the environment for refresh.
    - Honors $top/$skip for pagination, $filter for search.
"""

import base64
import binascii
import os
import re
from typing import Any, Optional
from urllib.parse import quote, unquote, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    ExecutionError,
    probe_verify,
)
from constellation_connector.microsoft_graph import (
    GRAPH_BASE,
    TENANT_COMMON,
    graph_client_from_credentials,
)


class OutlookAdapter:
    """Adapter for Microsoft Outlook mail via the Graph API."""

    # Default fields returned by list operations. Trimmed to keep payloads
    # reasonable; full fields are returned by get_message.
    LIST_SELECT = (
        "id,conversationId,subject,from,toRecipients,ccRecipients,"
        "receivedDateTime,sentDateTime,isRead,hasAttachments,importance,"
        "bodyPreview,parentFolderId,internetMessageId"
    )

    def __init__(
        self,
        tenant: str = TENANT_COMMON,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        # Allow env-based config so the connector works in containers without
        # arguments. Tests can pass values directly.
        self.tenant = tenant or os.environ.get("MS_TENANT", TENANT_COMMON)
        self.client_id = client_id or os.environ.get("MS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("MS_CLIENT_SECRET")
        self._graph_client_factory = graph_client_from_credentials

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "outlook.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "outlook.list_messages": self._list_messages,
            "outlook.get_message": self._get_message,
            "outlook.send_message": self._send_message,
            "outlook.reply_message": self._reply_message,
            "outlook.forward_message": self._forward_message,
            "outlook.create_draft": self._create_draft,
            "outlook.update_message": self._update_message,
            "outlook.send_draft": self._send_draft,
            "outlook.delete_message": self._delete_message,
            "outlook.delete_message_permanent": self._delete_message_permanent,
            "outlook.move_message": self._move_message,
            "outlook.copy_message": self._copy_message,
            "outlook.list_folders": self._list_folders,
            "outlook.create_folder": self._create_folder,
            "outlook.delete_folder": self._delete_folder,
            "outlook.list_attachments": self._list_attachments,
            "outlook.get_attachment": self._get_attachment,
            "outlook.add_attachment": self._add_attachment,
            "outlook.delta_messages": self._delta_messages,
            "outlook.get_me": self._get_me,
            "outlook.get_message_mime": self._get_message_mime,
            "outlook.create_reply_draft": self._create_reply_draft,
            "outlook.create_forward_draft": self._create_forward_draft,
            "outlook.purge_message": self._purge_message,
            "outlook.delete_attachment": self._delete_attachment,
            "outlook.get_folder": self._get_folder,
            "outlook.list_child_folders": self._list_child_folders,
            "outlook.update_folder": self._update_folder,
            "outlook.move_folder": self._move_folder,
            "outlook.copy_folder": self._copy_folder,
            "outlook.delta_folders": self._delta_folders,
            "outlook.create_search_folder": self._create_search_folder,
            "outlook.list_rules": self._list_rules,
            "outlook.get_rule": self._get_rule,
            "outlook.create_rule": self._create_rule,
            "outlook.update_rule": self._update_rule,
            "outlook.delete_rule": self._delete_rule,
            "outlook.list_categories": self._list_categories,
            "outlook.get_category": self._get_category,
            "outlook.create_category": self._create_category,
            "outlook.update_category": self._update_category,
            "outlook.delete_category": self._delete_category,
            "outlook.list_focused_overrides": self._list_focused_overrides,
            "outlook.create_focused_override": self._create_focused_override,
            "outlook.update_focused_override": self._update_focused_override,
            "outlook.delete_focused_override": self._delete_focused_override,
            "outlook.get_mailbox_settings": self._get_mailbox_settings,
            "outlook.update_mailbox_settings": self._update_mailbox_settings,
            "outlook.list_supported_languages": self._list_supported_languages,
            "outlook.list_supported_time_zones": self._list_supported_time_zones,
            "outlook.get_mail_tips": self._get_mail_tips,
            "outlook.send_mime_message": self._send_mime_message,
            "outlook.create_mime_draft": self._create_mime_draft,
            "outlook.add_item_attachment": self._add_item_attachment,
            "outlook.update_search_folder": self._update_search_folder,
            "outlook.get_message_extension": self._get_message_extension,
            "outlook.create_message_extension": self._create_message_extension,
            "outlook.update_message_extension": self._update_message_extension,
            "outlook.delete_message_extension": self._delete_message_extension,
            "outlook.get_message_extended_properties": (
                self._get_message_extended_properties
            ),
            "outlook.set_message_extended_property": (
                self._set_message_extended_property
            ),
            "outlook.purge_folder": self._purge_folder,
            "outlook.get_folder_extended_properties": (
                self._get_folder_extended_properties
            ),
            "outlook.set_folder_extended_property": self._set_folder_extended_property,
            "outlook.list_notes": self._list_notes,
            "outlook.get_note": self._get_note,
            "outlook.create_note": self._create_note,
            "outlook.update_note": self._update_note,
            "outlook.delete_note": self._delete_note,
            "outlook.delta_notes": self._delta_notes,
            "outlook.list_note_attachments": self._list_note_attachments,
            "outlook.add_note_attachment": self._add_note_attachment,
            "outlook.delete_note_attachment": self._delete_note_attachment,
            "outlook.list_shared_messages": self._shared(self._list_messages),
            "outlook.get_shared_message": self._shared(self._get_message),
            "outlook.delta_shared_messages": self._shared(self._delta_messages),
            "outlook.list_shared_folders": self._shared(self._list_folders),
            "outlook.list_shared_child_folders": self._shared(self._list_child_folders),
            "outlook.list_shared_attachments": self._shared(self._list_attachments),
            "outlook.get_shared_attachment": self._shared(self._get_attachment),
            "outlook.create_shared_draft": self._shared(self._create_draft),
            "outlook.update_shared_message": self._shared(self._update_message),
            "outlook.move_shared_message": self._shared(self._move_message),
            "outlook.copy_shared_message": self._shared(self._copy_message),
            "outlook.delete_shared_message": self._shared(self._delete_message),
            "outlook.create_shared_folder": self._shared(self._create_folder),
            "outlook.add_shared_attachment": self._shared(self._add_attachment),
            "outlook.send_shared_message": self._shared(self._send_message),
            "outlook.reply_shared_message": self._shared(self._reply_message),
            "outlook.forward_shared_message": self._shared(self._forward_message),
            "outlook.send_shared_draft": self._shared(self._send_draft),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Helpers --------------------------------------------------------------

    def _graph(self, credentials: dict, timezone: Optional[str] = None):
        return self._graph_client_factory(
            credentials=credentials,
            tenant=self.tenant,
            client_id=self.client_id,
            client_secret=self.client_secret,
            timezone=timezone,
        )

    def _shared(self, handler):
        def run(params: dict, credentials: dict) -> dict:
            root = _mailbox_root(params)
            try:
                return handler(params, credentials, root=root)
            except ExecutionError as e:
                if e.code == INVALID_TOKEN and _ACCESS_DENIED.search(e.message):
                    raise ExecutionError(
                        BAD_REQUEST,
                        f"no access to mailbox {params['mailbox']}: the signed-in "
                        "user needs Exchange permission on it and the matching "
                        "Mail.*.Shared consent",
                    ) from e
                raise

        return run

    # -- Capability handlers --------------------------------------------------

    def _list_messages(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """List messages in a folder (default: Inbox).

        Params:
            folder_id (optional): mail folder ID, or well-known name (Inbox, SentItems, etc.).
                Defaults to Inbox.
            top (int): max messages to return (default 50, cap 200).
            skip (int): pagination offset.
            search (str): $search query (e.g. "from:alice@example.com").
            filter (str): $filter expression.
            select (str): comma-separated $select fields. Defaults to LIST_SELECT.
        """
        graph = self._graph(credentials)
        if params.get("all_folders"):
            path = f"{root}/messages"
        else:
            folder = params.get("folder_id", "inbox")
            path = f"{root}/mailFolders/{_seg(folder)}/messages"

        query: dict[str, str] = {
            "$select": params.get("select", self.LIST_SELECT),
            "$top": str(_clamp(params.get("top", 50), 1, 200)),
        }
        if params.get("skip"):
            query["$skip"] = str(int(params["skip"]))
        if params.get("search"):
            # $search and $filter are mutually exclusive in Graph; prefer $search.
            query["$search"] = f'"{params["search"]}"'
        elif params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("orderby"):
            query["$orderby"] = params["orderby"]
        else:
            query["$orderby"] = "receivedDateTime DESC"

        if params.get("next_link"):
            link = _graph_link(params["next_link"], root, _MESSAGES_LINK)
            page = graph.get(link)
        else:
            page = graph.get(path, params=query)
        return {
            "messages": [_strip_message(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_message(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Fetch a single message with full body."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        path = f"{root}/messages/{_seg(message_id)}"
        select = params.get("select")
        body_format = params.get("body_format", "html")  # "html" or "text"

        query: dict[str, str] = {}
        if select:
            query["$select"] = select

        headers = None
        if body_format in ("text", "html"):
            headers = {"Prefer": f'outlook.body-content-type="{body_format}"'}

        msg = graph.get(path, params=query, headers=headers)
        return {"message": _strip_message(msg, full=True)}

    def _send_message(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Send a new message via /me/sendMail.

        Params:
            to (list[str]): required recipient emails.
            subject (str): required.
            body (str): required.
            body_type (str): "Text" or "HTML" (default "Text").
            cc (list[str], optional)
            bcc (list[str], optional)
            save_to_sent_items (bool): default True.
        """
        to = params.get("to") or []
        if not to:
            raise ExecutionError(BAD_REQUEST, "at least one 'to' recipient required")
        subject = _required(params, "subject")
        body = _required(params, "body")
        body_type = params.get("body_type", "Text")
        if body_type not in ("Text", "HTML"):
            raise ExecutionError(BAD_REQUEST, "body_type must be 'Text' or 'HTML'")

        message = {
            "subject": subject,
            "body": {"contentType": body_type, "content": body},
            "toRecipients": _to_recipients(to),
        }
        if params.get("cc"):
            message["ccRecipients"] = _to_recipients(params["cc"])
        if params.get("bcc"):
            message["bccRecipients"] = _to_recipients(params["bcc"])

        graph = self._graph(credentials)
        graph.post(
            f"{root}/sendMail",
            json={
                "message": message,
                "saveToSentItems": bool(params.get("save_to_sent_items", True)),
            },
        )
        # sendMail returns 202 Accepted with empty body.
        return {"sent": True}

    def _reply_message(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Reply (or reply-all) to a message.

        Params:
            message_id (str): required.
            comment (str): optional reply body to prepend.
            reply_all (bool): default False.
        """
        message_id = _required(params, "message_id")
        action = "replyAll" if params.get("reply_all") else "reply"
        graph = self._graph(credentials)
        body = {}
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph.post(f"{root}/messages/{_seg(message_id)}/{action}", json=body or None)
        return {"replied": True}

    def _delete_message(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Delete (move to Deleted Items) a message."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        graph.delete(f"{root}/messages/{_seg(message_id)}")
        return {"deleted": True, "message_id": message_id}

    def _move_message(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Move a message to a different folder."""
        message_id = _required(params, "message_id")
        destination = _required(params, "destination_folder_id")
        graph = self._graph(credentials)
        moved = graph.post(
            f"{root}/messages/{_seg(message_id)}/move",
            json={"destinationId": destination},
        )
        return {"message": _strip_message(moved)}

    def _copy_message(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Copy a message to a different folder."""
        message_id = _required(params, "message_id")
        destination = _required(params, "destination_folder_id")
        graph = self._graph(credentials)
        copied = graph.post(
            f"{root}/messages/{_seg(message_id)}/copy",
            json={"destinationId": destination},
        )
        return {"message": _strip_message(copied)}

    def _forward_message(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Forward a message to one or more recipients."""
        message_id = _required(params, "message_id")
        to = params.get("to") or []
        if not to:
            raise ExecutionError(BAD_REQUEST, "at least one 'to' recipient required")
        body: dict = {"toRecipients": _to_recipients(to)}
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph = self._graph(credentials)
        graph.post(f"{root}/messages/{_seg(message_id)}/forward", json=body)
        return {"forwarded": True, "message_id": message_id}

    def _create_draft(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Create a draft message via POST /me/messages."""
        body_type = params.get("body_type", "Text")
        if body_type not in ("Text", "HTML"):
            raise ExecutionError(BAD_REQUEST, "body_type must be 'Text' or 'HTML'")

        message: dict = {}
        if params.get("subject") is not None:
            message["subject"] = params["subject"]
        if params.get("body") is not None:
            message["body"] = {"contentType": body_type, "content": params["body"]}
        if params.get("to"):
            message["toRecipients"] = _to_recipients(params["to"])
        if params.get("cc"):
            message["ccRecipients"] = _to_recipients(params["cc"])
        if params.get("bcc"):
            message["bccRecipients"] = _to_recipients(params["bcc"])

        folder = params.get("folder_id")
        path = (
            f"{root}/mailFolders/{_seg(folder)}/messages"
            if folder
            else f"{root}/messages"
        )
        graph = self._graph(credentials)
        created = graph.post(path, json=message)
        return {"message": _strip_message(created, full=True)}

    def _update_message(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Patch mutable properties on an existing message."""
        message_id = _required(params, "message_id")
        body_type = params.get("body_type", "Text")
        if body_type not in ("Text", "HTML"):
            raise ExecutionError(BAD_REQUEST, "body_type must be 'Text' or 'HTML'")

        patch: dict = {}
        if "is_read" in params and params["is_read"] is not None:
            patch["isRead"] = bool(params["is_read"])
        if "categories" in params and params["categories"] is not None:
            patch["categories"] = list(params["categories"])
        if params.get("importance"):
            patch["importance"] = params["importance"]
        if params.get("flag"):
            patch["flag"] = {"flagStatus": params["flag"]}
        if params.get("body") is not None:
            patch["body"] = {"contentType": body_type, "content": params["body"]}

        if not patch:
            raise ExecutionError(
                BAD_REQUEST,
                "at least one updatable field required (is_read, categories, importance, flag, body)",
            )

        graph = self._graph(credentials)
        updated = graph.patch(f"{root}/messages/{_seg(message_id)}", json=patch)
        return {"message": _strip_message(updated, full=True)}

    def _send_draft(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """Send an existing draft via POST /me/messages/{id}/send."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        graph.post(f"{root}/messages/{_seg(message_id)}/send", json=None)
        return {"sent": True, "message_id": message_id}

    def _delete_message_permanent(self, params: dict, credentials: dict) -> dict:
        """Hard-delete a message — must already be in Deleted Items."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/messages/{_seg(message_id)}")
        return {"deleted": True, "permanent": True, "message_id": message_id}

    def _list_folders(self, params: dict, credentials: dict, root: str = "/me") -> dict:
        """List mail folders (top-level by default)."""
        graph = self._graph(credentials)
        query = {"$top": str(_clamp(params.get("top", 50), 1, 250))}
        if params.get("include_hidden"):
            query["includeHiddenFolders"] = "true"
        if params.get("next_link"):
            page = graph.get(_graph_link(params["next_link"], root, "/mailfolders"))
        else:
            page = graph.get(f"{root}/mailFolders", params=query)
        return {
            "folders": [
                {
                    "id": f.get("id"),
                    "display_name": f.get("displayName"),
                    "parent_folder_id": f.get("parentFolderId"),
                    "child_folder_count": f.get("childFolderCount"),
                    "unread_item_count": f.get("unreadItemCount"),
                    "total_item_count": f.get("totalItemCount"),
                    "is_hidden": f.get("isHidden", False),
                }
                for f in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _create_folder(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Create a mail folder, optionally as a child of another folder."""
        display_name = _required(params, "display_name")
        parent = params.get("parent_folder_id")
        path = (
            f"{root}/mailFolders/{_seg(parent)}/childFolders"
            if parent
            else f"{root}/mailFolders"
        )
        graph = self._graph(credentials)
        folder = graph.post(path, json={"displayName": display_name})
        return {"folder": _strip_folder(folder)}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        """Delete a mail folder."""
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/mailFolders/{_seg(folder_id)}")
        return {"deleted": True, "folder_id": folder_id}

    def _purge_folder(self, params: dict, credentials: dict) -> dict:
        """Permanently delete a mail folder and everything in it."""
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        graph.post(f"/me/mailFolders/{_seg(folder_id)}/permanentDelete", json=None)
        return {"deleted": True, "permanent": True, "folder_id": folder_id}

    def _list_attachments(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """List attachments on a message."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        if params.get("next_link"):
            link = _graph_link(params["next_link"], root, _ATTACHMENTS_LINK)
            page = graph.get(link)
        else:
            page = graph.get(f"{root}/messages/{_seg(message_id)}/attachments")
        return {
            "attachments": [_strip_attachment(a) for a in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_attachment(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Get a single attachment (including content)."""
        message_id = _required(params, "message_id")
        attachment_id = _required(params, "attachment_id")
        graph = self._graph(credentials)
        att = graph.get(
            f"{root}/messages/{_seg(message_id)}/attachments/{_seg(attachment_id)}"
        )
        return {"attachment": _strip_attachment(att, full=True)}

    def _add_attachment(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Add a file attachment to a draft message."""
        message_id = _required(params, "message_id")
        name = _required(params, "name")
        content_bytes = _required(params, "content_bytes")
        body = {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": name,
            "contentBytes": content_bytes,
        }
        if params.get("content_type"):
            body["contentType"] = params["content_type"]
        graph = self._graph(credentials)
        created = graph.post(
            f"{root}/messages/{_seg(message_id)}/attachments", json=body
        )
        return {"attachment": _strip_attachment(created)}

    def _delta_messages(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """Incremental sync of messages in a folder.

        Pass ``delta_link`` from the previous sync to resume; omit on first call.
        Returns the next ``delta_link`` to persist for the following sync.
        """
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        if delta_link:
            path = _graph_link(delta_link, root, _MESSAGES_DELTA_LINK)
        else:
            folder = params.get("folder_id", "inbox")
            path = f"{root}/mailFolders/{_seg(folder)}/messages/delta"

        items, next_delta = graph.delta(path)
        return {
            "messages": [_delta_item(_strip_message(m), m) for m in items],
            "next_delta_link": next_delta,
        }

    # -- User -----------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        """Return the signed-in user's profile."""
        graph = self._graph(credentials)
        return {"user": _strip_user(graph.get("/me"))}

    # -- Message actions ------------------------------------------------------

    def _get_message_mime(self, params: dict, credentials: dict) -> dict:
        """Fetch the raw MIME (RFC 822) content of a message."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        resp = graph.http.get(
            f"/me/messages/{_seg(message_id)}/$value", headers=graph._headers()
        )
        return {"message_id": message_id, "mime": resp.text}

    def _create_reply_draft(self, params: dict, credentials: dict) -> dict:
        """Create a reply (or reply-all) draft without sending it."""
        message_id = _required(params, "message_id")
        action = "createReplyAll" if params.get("reply_all") else "createReply"
        body = {}
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph = self._graph(credentials)
        draft = graph.post(
            f"/me/messages/{_seg(message_id)}/{action}", json=body or None
        )
        return {"message": _strip_message(draft, full=True)}

    def _create_forward_draft(self, params: dict, credentials: dict) -> dict:
        """Create a forward draft without sending it."""
        message_id = _required(params, "message_id")
        body: dict = {}
        if params.get("to"):
            body["toRecipients"] = _to_recipients(params["to"])
        if params.get("comment"):
            body["comment"] = params["comment"]
        graph = self._graph(credentials)
        draft = graph.post(
            f"/me/messages/{_seg(message_id)}/createForward", json=body or None
        )
        return {"message": _strip_message(draft, full=True)}

    def _purge_message(self, params: dict, credentials: dict) -> dict:
        """Permanently delete a message from any folder via permanentDelete."""
        message_id = _required(params, "message_id")
        graph = self._graph(credentials)
        graph.post(f"/me/messages/{_seg(message_id)}/permanentDelete", json=None)
        return {"deleted": True, "permanent": True, "message_id": message_id}

    def _delete_attachment(self, params: dict, credentials: dict) -> dict:
        """Remove an attachment from a message."""
        message_id = _required(params, "message_id")
        attachment_id = _required(params, "attachment_id")
        graph = self._graph(credentials)
        graph.delete(
            f"/me/messages/{_seg(message_id)}/attachments/{_seg(attachment_id)}"
        )
        return {"deleted": True, "attachment_id": attachment_id}

    # -- Folders --------------------------------------------------------------

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        """Get one mail folder by ID or well-known name."""
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        folder = graph.get(f"/me/mailFolders/{_seg(folder_id)}")
        return {"folder": _strip_folder(folder)}

    def _list_child_folders(
        self, params: dict, credentials: dict, root: str = "/me"
    ) -> dict:
        """List the direct child folders of a mail folder."""
        folder_id = _required(params, "folder_id")
        graph = self._graph(credentials)
        if params.get("next_link"):
            link = _graph_link(params["next_link"], root, _CHILD_FOLDERS_LINK)
            page = graph.get(link)
        else:
            query = {"$top": str(_clamp(params.get("top", 50), 1, 250))}
            if params.get("include_hidden"):
                query["includeHiddenFolders"] = "true"
            page = graph.get(
                f"{root}/mailFolders/{_seg(folder_id)}/childFolders", params=query
            )
        return {
            "folders": [_strip_folder(f) for f in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        """Rename a mail folder."""
        folder_id = _required(params, "folder_id")
        display_name = _required(params, "display_name")
        graph = self._graph(credentials)
        folder = graph.patch(
            f"/me/mailFolders/{_seg(folder_id)}", json={"displayName": display_name}
        )
        return {"folder": _strip_folder(folder)}

    def _move_folder(self, params: dict, credentials: dict) -> dict:
        """Move a mail folder under another folder."""
        return self._folder_transfer("move", params, credentials)

    def _copy_folder(self, params: dict, credentials: dict) -> dict:
        """Copy a mail folder and its contents under another folder."""
        return self._folder_transfer("copy", params, credentials)

    def _folder_transfer(self, action: str, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        destination = _required(params, "destination_folder_id")
        graph = self._graph(credentials)
        folder = graph.post(
            f"/me/mailFolders/{_seg(folder_id)}/{action}",
            json={"destinationId": destination},
        )
        return {"folder": _strip_folder(folder)}

    def _delta_folders(self, params: dict, credentials: dict) -> dict:
        """Incremental sync of the top-level mail folder hierarchy."""
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        path = (
            _graph_link(delta_link, "/me", "/mailfolders/delta")
            if delta_link
            else "/me/mailFolders/delta"
        )
        items, next_delta = graph.delta(path)
        return {
            "folders": [_delta_item(_strip_folder(f), f) for f in items],
            "next_delta_link": next_delta,
        }

    def _create_search_folder(self, params: dict, credentials: dict) -> dict:
        """Create a search folder that collects messages matching a filter."""
        parent = params.get("parent_folder_id") or "searchfolders"
        display_name = _required(params, "display_name")
        source_ids = params.get("source_folder_ids") or []
        if not source_ids:
            raise ExecutionError(
                BAD_REQUEST, "at least one source_folder_ids entry required"
            )
        filter_query = _required(params, "filter_query")
        body = {
            "@odata.type": "microsoft.graph.mailSearchFolder",
            "displayName": display_name,
            "includeNestedFolders": bool(params.get("include_nested_folders", True)),
            "sourceFolderIds": list(source_ids),
            "filterQuery": filter_query,
        }
        graph = self._graph(credentials)
        folder = graph.post(f"/me/mailFolders/{_seg(parent)}/childFolders", json=body)
        return {"folder": _strip_search_folder(folder)}

    def _update_search_folder(self, params: dict, credentials: dict) -> dict:
        """Patch a search folder's name, filter, sources, or depth."""
        folder_id = _required(params, "folder_id")
        body: dict = {"@odata.type": "microsoft.graph.mailSearchFolder"}
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        if params.get("filter_query"):
            body["filterQuery"] = params["filter_query"]
        if params.get("source_folder_ids"):
            body["sourceFolderIds"] = list(params["source_folder_ids"])
        if params.get("include_nested_folders") is not None:
            body["includeNestedFolders"] = bool(params["include_nested_folders"])
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one search folder field required"
            )
        graph = self._graph(credentials)
        folder = graph.patch(f"/me/mailFolders/{_seg(folder_id)}", json=body)
        return {"folder": _strip_search_folder(folder)}

    # -- Inbox rules ----------------------------------------------------------

    _RULES_PATH = "/me/mailFolders/inbox/messageRules"

    def _list_rules(self, params: dict, credentials: dict) -> dict:
        """Inbox rules with their conditions, actions, and run order."""
        graph = self._graph(credentials)
        page = graph.get(self._RULES_PATH)
        return {
            "rules": [_strip_rule(r) for r in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_rule(self, params: dict, credentials: dict) -> dict:
        """Get one Inbox rule."""
        rule_id = _required(params, "rule_id")
        graph = self._graph(credentials)
        return {"rule": _strip_rule(graph.get(f"{self._RULES_PATH}/{_seg(rule_id)}"))}

    def _create_rule(self, params: dict, credentials: dict) -> dict:
        """Create an Inbox rule."""
        _required(params, "display_name")
        if not params.get("actions"):
            raise ExecutionError(BAD_REQUEST, "missing required parameter: actions")
        body = _rule_body(params)
        body.setdefault("isEnabled", True)
        body.setdefault("sequence", 1)
        graph = self._graph(credentials)
        return {"rule": _strip_rule(graph.post(self._RULES_PATH, json=body))}

    def _update_rule(self, params: dict, credentials: dict) -> dict:
        """Patch an Inbox rule."""
        rule_id = _required(params, "rule_id")
        body = _rule_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one rule field required")
        graph = self._graph(credentials)
        rule = graph.patch(f"{self._RULES_PATH}/{_seg(rule_id)}", json=body)
        return {"rule": _strip_rule(rule)}

    def _delete_rule(self, params: dict, credentials: dict) -> dict:
        """Delete an Inbox rule."""
        rule_id = _required(params, "rule_id")
        graph = self._graph(credentials)
        graph.delete(f"{self._RULES_PATH}/{_seg(rule_id)}")
        return {"deleted": True, "rule_id": rule_id}

    # -- Categories -----------------------------------------------------------

    _CATEGORIES_PATH = "/me/outlook/masterCategories"

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        """List the user's master category list."""
        graph = self._graph(credentials)
        page = graph.get(self._CATEGORIES_PATH)
        return {"categories": [_strip_category(c) for c in page.get("value", [])]}

    def _get_category(self, params: dict, credentials: dict) -> dict:
        """Get one category."""
        category_id = _required(params, "category_id")
        graph = self._graph(credentials)
        cat = graph.get(f"{self._CATEGORIES_PATH}/{_seg(category_id)}")
        return {"category": _strip_category(cat)}

    def _create_category(self, params: dict, credentials: dict) -> dict:
        """Add a category to the master list."""
        display_name = _required(params, "display_name")
        body = {"displayName": display_name, "color": params.get("color") or "none"}
        graph = self._graph(credentials)
        return {
            "category": _strip_category(graph.post(self._CATEGORIES_PATH, json=body))
        }

    def _update_category(self, params: dict, credentials: dict) -> dict:
        """Change a category's color. Graph does not allow renaming."""
        category_id = _required(params, "category_id")
        color = _required(params, "color")
        graph = self._graph(credentials)
        cat = graph.patch(
            f"{self._CATEGORIES_PATH}/{_seg(category_id)}", json={"color": color}
        )
        return {"category": _strip_category(cat)}

    def _delete_category(self, params: dict, credentials: dict) -> dict:
        """Remove a category from the master list."""
        category_id = _required(params, "category_id")
        graph = self._graph(credentials)
        graph.delete(f"{self._CATEGORIES_PATH}/{_seg(category_id)}")
        return {"deleted": True, "category_id": category_id}

    # -- Focused Inbox overrides ---------------------------------------------

    _OVERRIDES_PATH = "/me/inferenceClassification/overrides"

    def _list_focused_overrides(self, params: dict, credentials: dict) -> dict:
        """List senders that always go to Focused or Other."""
        graph = self._graph(credentials)
        page = graph.get(self._OVERRIDES_PATH)
        return {"overrides": [_strip_override(o) for o in page.get("value", [])]}

    def _create_focused_override(self, params: dict, credentials: dict) -> dict:
        """Always classify a sender's mail as Focused or Other."""
        address = _required(params, "sender_email")
        classify_as = _classify_as(params)
        sender = {"address": address}
        if params.get("sender_name"):
            sender["name"] = params["sender_name"]
        graph = self._graph(credentials)
        created = graph.post(
            self._OVERRIDES_PATH,
            json={"classifyAs": classify_as, "senderEmailAddress": sender},
        )
        return {"override": _strip_override(created)}

    def _update_focused_override(self, params: dict, credentials: dict) -> dict:
        """Change where an existing override sends a sender's mail."""
        override_id = _required(params, "override_id")
        classify_as = _classify_as(params)
        graph = self._graph(credentials)
        updated = graph.patch(
            f"{self._OVERRIDES_PATH}/{_seg(override_id)}",
            json={"classifyAs": classify_as},
        )
        return {"override": _strip_override(updated)}

    def _delete_focused_override(self, params: dict, credentials: dict) -> dict:
        """Remove a Focused Inbox override."""
        override_id = _required(params, "override_id")
        graph = self._graph(credentials)
        graph.delete(f"{self._OVERRIDES_PATH}/{_seg(override_id)}")
        return {"deleted": True, "override_id": override_id}

    # -- Mailbox settings -----------------------------------------------------

    def _get_mailbox_settings(self, params: dict, credentials: dict) -> dict:
        """Get automatic replies, locale, time zone and working hours."""
        graph = self._graph(credentials)
        return {"settings": _strip_mailbox_settings(graph.get("/me/mailboxSettings"))}

    def _update_mailbox_settings(self, params: dict, credentials: dict) -> dict:
        """Patch mailbox settings such as automatic replies or time zone."""
        patch: dict = {}

        auto: dict = {}
        if params.get("automatic_replies_status"):
            auto["status"] = params["automatic_replies_status"]
        if params.get("automatic_replies_external_audience"):
            auto["externalAudience"] = params["automatic_replies_external_audience"]
        if params.get("automatic_replies_internal_message") is not None:
            auto["internalReplyMessage"] = params["automatic_replies_internal_message"]
        if params.get("automatic_replies_external_message") is not None:
            auto["externalReplyMessage"] = params["automatic_replies_external_message"]
        tz = params.get("automatic_replies_time_zone") or "UTC"
        if params.get("automatic_replies_start"):
            auto["scheduledStartDateTime"] = {
                "dateTime": params["automatic_replies_start"],
                "timeZone": tz,
            }
        if params.get("automatic_replies_end"):
            auto["scheduledEndDateTime"] = {
                "dateTime": params["automatic_replies_end"],
                "timeZone": tz,
            }
        if auto:
            patch["automaticRepliesSetting"] = auto

        if params.get("time_zone"):
            patch["timeZone"] = params["time_zone"]
        if params.get("language_locale"):
            patch["language"] = {"locale": params["language_locale"]}
        if params.get("date_format"):
            patch["dateFormat"] = params["date_format"]
        if params.get("time_format"):
            patch["timeFormat"] = params["time_format"]
        if params.get("delegate_meeting_message_delivery_options"):
            patch["delegateMeetingMessageDeliveryOptions"] = params[
                "delegate_meeting_message_delivery_options"
            ]

        hours: dict = {}
        if params.get("working_days"):
            hours["daysOfWeek"] = list(params["working_days"])
        if params.get("working_hours_start"):
            hours["startTime"] = params["working_hours_start"]
        if params.get("working_hours_end"):
            hours["endTime"] = params["working_hours_end"]
        if params.get("working_hours_time_zone"):
            hours["timeZone"] = {"name": params["working_hours_time_zone"]}
        if hours:
            patch["workingHours"] = hours

        if not patch:
            raise ExecutionError(BAD_REQUEST, "at least one setting to update required")
        graph = self._graph(credentials)
        updated = graph.patch("/me/mailboxSettings", json=patch)
        return {"settings": _strip_mailbox_settings(updated)}

    def _list_supported_languages(self, params: dict, credentials: dict) -> dict:
        """List the locales the user's mailbox supports."""
        graph = self._graph(credentials)
        page = graph.get("/me/outlook/supportedLanguages")
        return {
            "languages": [
                {"locale": lang.get("locale"), "display_name": lang.get("displayName")}
                for lang in page.get("value", [])
            ]
        }

    def _list_supported_time_zones(self, params: dict, credentials: dict) -> dict:
        """List the time zones the user's mailbox supports."""
        standard = params.get("time_zone_standard")
        path = "/me/outlook/supportedTimeZones"
        if standard:
            if standard not in ("Windows", "Iana"):
                raise ExecutionError(
                    BAD_REQUEST, "time_zone_standard must be 'Windows' or 'Iana'"
                )
            path = (
                f"{path}(TimeZoneStandard=microsoft.graph.timeZoneStandard'{standard}')"
            )
        graph = self._graph(credentials)
        page = graph.get(path)
        return {
            "time_zones": [
                {"alias": tz.get("alias"), "display_name": tz.get("displayName")}
                for tz in page.get("value", [])
            ]
        }

    # -- MailTips -------------------------------------------------------------

    def _get_mail_tips(self, params: dict, credentials: dict) -> dict:
        """Get MailTips (out of office, mailbox full, etc.) for recipients."""
        emails = params.get("email_addresses") or []
        if not emails:
            raise ExecutionError(
                BAD_REQUEST, "at least one email_addresses entry required"
            )
        options = params.get("options") or ["automaticReplies", "mailboxFullStatus"]
        graph = self._graph(credentials)
        page = graph.post(
            "/me/getMailTips",
            json={"EmailAddresses": list(emails), "MailTipsOptions": ",".join(options)},
        )
        return {"mail_tips": [_strip_mail_tip(t) for t in page.get("value", [])]}

    # -- MIME -----------------------------------------------------------------

    def _send_mime_message(self, params: dict, credentials: dict) -> dict:
        """Send a message supplied as MIME via /me/sendMail."""
        payload = _mime_payload(params)
        graph = self._graph(credentials)
        headers = graph._headers(_MIME_CONTENT_TYPE)
        graph.http.post("/me/sendMail", data=payload, headers=headers)
        return {"sent": True}

    def _create_mime_draft(self, params: dict, credentials: dict) -> dict:
        """Create a draft from MIME content via POST /me/messages."""
        payload = _mime_payload(params)
        graph = self._graph(credentials)
        headers = graph._headers(_MIME_CONTENT_TYPE)
        resp = graph.http.post("/me/messages", data=payload, headers=headers)
        created = resp.json() if resp.content else {}
        return {"message": _strip_message(created, full=True)}

    # -- Item attachments -----------------------------------------------------

    def _add_item_attachment(self, params: dict, credentials: dict) -> dict:
        """Embed a message, event, or contact in a draft as an itemAttachment."""
        message_id = _required(params, "message_id")
        name = _required(params, "name")
        body = {
            "@odata.type": "#microsoft.graph.itemAttachment",
            "name": name,
            "item": _attachment_item(params),
        }
        graph = self._graph(credentials)
        created = graph.post(f"/me/messages/{_seg(message_id)}/attachments", json=body)
        return {"attachment": _strip_attachment(created)}

    # -- Open extensions ------------------------------------------------------

    def _get_message_extension(self, params: dict, credentials: dict) -> dict:
        """Get one open extension on a message by its name."""
        message_id = _required(params, "message_id")
        name = _required(params, "extension_name")
        graph = self._graph(credentials)
        ext = graph.get(f"/me/messages/{_seg(message_id)}/extensions/{_seg(name)}")
        return {"extension": _strip_extension(ext)}

    def _create_message_extension(self, params: dict, credentials: dict) -> dict:
        """Add an open extension with custom data to a message."""
        message_id = _required(params, "message_id")
        name = _required(params, "extension_name")
        body = {
            "@odata.type": "microsoft.graph.openTypeExtension",
            "extensionName": name,
            **_extension_data(params),
        }
        graph = self._graph(credentials)
        created = graph.post(f"/me/messages/{_seg(message_id)}/extensions", json=body)
        return {"extension": _strip_extension(created)}

    def _update_message_extension(self, params: dict, credentials: dict) -> dict:
        """Add or change fields of an open extension; omitted fields are kept."""
        message_id = _required(params, "message_id")
        name = _required(params, "extension_name")
        data = _extension_data(params)
        body = {"@odata.type": "microsoft.graph.openTypeExtension", **data}
        graph = self._graph(credentials)
        updated = graph.patch(
            f"/me/messages/{_seg(message_id)}/extensions/{_seg(name)}", json=body
        )
        if not updated:
            return {"extension": {"id": None, "extension_name": name, "data": data}}
        return {"extension": _strip_extension(updated)}

    def _delete_message_extension(self, params: dict, credentials: dict) -> dict:
        """Remove an open extension from a message."""
        message_id = _required(params, "message_id")
        name = _required(params, "extension_name")
        graph = self._graph(credentials)
        graph.delete(f"/me/messages/{_seg(message_id)}/extensions/{_seg(name)}")
        return {"deleted": True, "extension_name": name}

    # -- Extended properties --------------------------------------------------

    def _get_message_extended_properties(self, params: dict, credentials: dict) -> dict:
        """Read single- or multi-value MAPI extended properties on a message."""
        message_id = _required(params, "message_id")
        path = f"/me/messages/{_seg(message_id)}"
        props = self._read_extended_properties(path, params, credentials)
        return {"message_id": message_id, "properties": props}

    def _set_message_extended_property(self, params: dict, credentials: dict) -> dict:
        """Create or update one MAPI extended property on a message."""
        message_id = _required(params, "message_id")
        path = f"/me/messages/{_seg(message_id)}"
        prop = self._write_extended_property(path, params, credentials)
        return {"message_id": message_id, "property": prop}

    def _get_folder_extended_properties(self, params: dict, credentials: dict) -> dict:
        """Read single- or multi-value MAPI extended properties on a mail folder."""
        folder_id = _required(params, "folder_id")
        path = f"/me/mailFolders/{_seg(folder_id)}"
        props = self._read_extended_properties(path, params, credentials)
        return {"folder_id": folder_id, "properties": props}

    def _set_folder_extended_property(self, params: dict, credentials: dict) -> dict:
        """Create or update one MAPI extended property on a mail folder."""
        folder_id = _required(params, "folder_id")
        path = f"/me/mailFolders/{_seg(folder_id)}"
        prop = self._write_extended_property(path, params, credentials)
        return {"folder_id": folder_id, "property": prop}

    def _read_extended_properties(
        self, path: str, params: dict, credentials: dict
    ) -> list:
        ids = params.get("property_ids") or []
        if not ids:
            raise ExecutionError(
                BAD_REQUEST, "at least one property_ids entry required"
            )
        relation = _extended_relation(bool(params.get("multi_value")))
        id_filter = " or ".join(f"id eq '{_odata_str(i)}'" for i in ids)
        graph = self._graph(credentials)
        item = graph.get(
            path,
            params={"$select": "id", "$expand": f"{relation}($filter={id_filter})"},
        )
        return [
            {"id": p.get("id"), "value": p.get("value")}
            for p in item.get(relation) or []
        ]

    def _write_extended_property(
        self, path: str, params: dict, credentials: dict
    ) -> dict:
        property_id = _required(params, "property_id")
        has_value = params.get("value") is not None
        has_values = params.get("values") is not None
        if has_value == has_values:
            raise ExecutionError(BAD_REQUEST, "provide exactly one of value or values")
        if has_values:
            relation = _extended_relation(True)
            value: Any = [str(v) for v in params["values"]]
        else:
            relation = _extended_relation(False)
            value = str(params["value"])
        graph = self._graph(credentials)
        graph.patch(path, json={relation: [{"id": property_id, "value": value}]})
        return {"id": property_id, "value": value}

    # -- Notes ----------------------------------------------------------------

    _NOTES_PATH = "/me/notes"

    def _list_notes(self, params: dict, credentials: dict) -> dict:
        """List notes in the user's Notes folder."""
        graph = self._graph(credentials)
        if params.get("next_link"):
            page = graph.get(_graph_link(params["next_link"], "/me", "/notes"))
        else:
            query = {
                "$top": str(_clamp(params.get("top", 50), 1, 200)),
                "$orderby": params.get("orderby") or "lastModifiedDateTime desc",
            }
            if params.get("filter"):
                query["$filter"] = params["filter"]
            page = graph.get(self._NOTES_PATH, params=query)
        return {
            "notes": [_strip_note(n) for n in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_note(self, params: dict, credentials: dict) -> dict:
        """Get one note including its body."""
        note_id = _required(params, "note_id")
        graph = self._graph(credentials)
        note = graph.get(f"{self._NOTES_PATH}/{_seg(note_id)}")
        return {"note": _strip_note(note, full=True)}

    def _create_note(self, params: dict, credentials: dict) -> dict:
        """Create a note."""
        content = _required(params, "body")
        body: dict = {
            "body": {"contentType": _note_body_type(params), "content": content}
        }
        if params.get("subject") is not None:
            body["subject"] = params["subject"]
        if params.get("categories") is not None:
            body["categories"] = list(params["categories"])
        graph = self._graph(credentials)
        note = graph.post(self._NOTES_PATH, json=body)
        return {"note": _strip_note(note, full=True)}

    def _update_note(self, params: dict, credentials: dict) -> dict:
        """Patch a note, optionally guarded by its changeKey."""
        note_id = _required(params, "note_id")
        body: dict = {}
        if params.get("subject") is not None:
            body["subject"] = params["subject"]
        if params.get("body") is not None:
            body["body"] = {
                "contentType": _note_body_type(params),
                "content": params["body"],
            }
        if params.get("categories") is not None:
            body["categories"] = list(params["categories"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one of subject, body, or categories required"
            )
        headers = None
        if params.get("change_key"):
            headers = {"If-Match": f'"{params["change_key"]}"'}
        graph = self._graph(credentials)
        note = graph.patch(
            f"{self._NOTES_PATH}/{_seg(note_id)}", json=body, headers=headers
        )
        return {"note": _strip_note(note, full=True)}

    def _delete_note(self, params: dict, credentials: dict) -> dict:
        """Delete a note."""
        note_id = _required(params, "note_id")
        graph = self._graph(credentials)
        graph.delete(f"{self._NOTES_PATH}/{_seg(note_id)}")
        return {"deleted": True, "note_id": note_id}

    def _delta_notes(self, params: dict, credentials: dict) -> dict:
        """Incremental sync of the Notes folder."""
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        path = (
            _graph_link(delta_link, "/me", "/notes/delta")
            if delta_link
            else f"{self._NOTES_PATH}/delta"
        )
        items, next_delta = graph.delta(path)
        notes = [
            _delta_item(_strip_note(item, full="body" in item), item) for item in items
        ]
        return {"notes": notes, "next_delta_link": next_delta}

    def _list_note_attachments(self, params: dict, credentials: dict) -> dict:
        """List inline image attachments on a note."""
        note_id = _required(params, "note_id")
        graph = self._graph(credentials)
        page = graph.get(f"{self._NOTES_PATH}/{_seg(note_id)}/attachments")
        return {
            "attachments": [_strip_note_attachment(a) for a in page.get("value", [])]
        }

    def _add_note_attachment(self, params: dict, credentials: dict) -> dict:
        """Add an inline image attachment to a note."""
        note_id = _required(params, "note_id")
        content_type = _required(params, "content_type")
        if content_type not in _NOTE_IMAGE_TYPES:
            raise ExecutionError(
                BAD_REQUEST, "content_type must be image/png, jpeg, gif, or bmp"
            )
        body = {
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": _required(params, "name"),
            "contentType": content_type,
            "contentBytes": _required(params, "content_bytes"),
            "contentId": _required(params, "content_id"),
            "isInline": True,
        }
        graph = self._graph(credentials)
        created = graph.post(
            f"{self._NOTES_PATH}/{_seg(note_id)}/attachments", json=body
        )
        return {"attachment": _strip_note_attachment(created)}

    def _delete_note_attachment(self, params: dict, credentials: dict) -> dict:
        """Remove an inline image attachment from a note."""
        note_id = _required(params, "note_id")
        attachment_id = _required(params, "attachment_id")
        graph = self._graph(credentials)
        graph.delete(
            f"{self._NOTES_PATH}/{_seg(note_id)}/attachments/{_seg(attachment_id)}"
        )
        return {"deleted": True, "attachment_id": attachment_id}


# ---- Module-level helpers ---------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text}")
    return quote(text, safe="")


_MAILBOX_RE = re.compile(
    r"^(?:[^\s/\\?#@]+@[^\s/\\?#@]+"
    r"|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$"
)


_MIME_CONTENT_TYPE = {"Content-Type": "text/plain"}
_ACCESS_DENIED = re.compile(r"AccessDenied|Access is denied", re.IGNORECASE)


def _mailbox_root(params: dict) -> str:
    mailbox = str(_required(params, "mailbox"))
    if not _MAILBOX_RE.match(mailbox):
        raise ExecutionError(
            BAD_REQUEST, "mailbox must be an email address or a user object ID"
        )
    return f"/users/{quote(mailbox, safe='@')}"


_LINK_ENTITY = r"(?:/[^/()]+|\([^/()]+\))"
_MESSAGES_LINK = rf"(?:/mailfolders{_LINK_ENTITY})?/messages"
_MESSAGES_DELTA_LINK = rf"/mailfolders{_LINK_ENTITY}/messages/delta"
_CHILD_FOLDERS_LINK = rf"/mailfolders{_LINK_ENTITY}/childfolders"
_ATTACHMENTS_LINK = rf"/messages{_LINK_ENTITY}/attachments"
_LINK_UNSAFE = re.compile(r"%2e|%2f|%5c|\\", re.IGNORECASE)
_GRAPH_LINK_BASE = urlsplit(GRAPH_BASE)


def _link_root_pattern(root: str) -> str:
    if root == "/me":
        return "/me"
    mailbox = unquote(root.removeprefix("/users/"))
    forms = {mailbox, quote(mailbox, safe=""), quote(mailbox, safe="@")}
    names = "|".join(re.escape(f) for f in sorted(forms))
    return rf"/users(?:/(?:{names})|\((?:'|%27)(?:{names})(?:'|%27)\))"


def _graph_link(link: str, root: str, resource: str) -> str:
    """Accept a next/delta link only if it points back at the same collection.

    ``resource`` is a case-insensitive pattern for the path after ``root``.
    """
    if not isinstance(link, str):
        raise ExecutionError(BAD_REQUEST, "link must be a string")
    parts = urlsplit(link)
    path = parts.path
    if (
        parts.scheme != _GRAPH_LINK_BASE.scheme
        or parts.netloc != _GRAPH_LINK_BASE.netloc
        or parts.fragment
        or _LINK_UNSAFE.search(path)
        or any(seg in (".", "..") for seg in path.split("/"))
        or not re.fullmatch(
            re.escape(_GRAPH_LINK_BASE.path) + _link_root_pattern(root) + resource,
            path,
            re.IGNORECASE,
        )
    ):
        raise ExecutionError(
            BAD_REQUEST,
            f"link must be a {GRAPH_BASE} link returned by this capability",
        )
    return link


def _clamp(value: int | None, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _to_recipients(emails: list[str]) -> list[dict]:
    return [{"emailAddress": {"address": e}} for e in emails]


def _strip_message(msg: dict, full: bool = False) -> dict:
    """Project a Graph message to a stable adapter shape.

    By default returns metadata only (suitable for list views). With ``full=True``,
    body and full recipient details are included.
    """
    out = {
        "id": msg.get("id"),
        "conversation_id": msg.get("conversationId"),
        "internet_message_id": msg.get("internetMessageId"),
        "subject": msg.get("subject"),
        "from": _email(msg.get("from")),
        "to": [_email(r) for r in msg.get("toRecipients", [])],
        "cc": [_email(r) for r in msg.get("ccRecipients", [])],
        "received_at": msg.get("receivedDateTime"),
        "sent_at": msg.get("sentDateTime"),
        "is_read": msg.get("isRead"),
        "has_attachments": msg.get("hasAttachments"),
        "importance": msg.get("importance"),
        "preview": msg.get("bodyPreview"),
        "parent_folder_id": msg.get("parentFolderId"),
    }
    if full:
        body = msg.get("body") or {}
        out["body"] = {
            "content_type": body.get("contentType"),
            "content": body.get("content"),
        }
        out["bcc"] = [_email(r) for r in msg.get("bccRecipients", [])]
    return out


def _delta_item(out: dict, item: dict) -> dict:
    removed = item.get("@removed")
    if removed is not None:
        out["removed"] = True
        if isinstance(removed, dict) and removed.get("reason"):
            out["removed_reason"] = removed["reason"]
    return out


def _strip_folder(folder: dict) -> dict:
    return {
        "id": folder.get("id"),
        "display_name": folder.get("displayName"),
        "parent_folder_id": folder.get("parentFolderId"),
        "child_folder_count": folder.get("childFolderCount"),
        "unread_item_count": folder.get("unreadItemCount"),
        "total_item_count": folder.get("totalItemCount"),
        "is_hidden": folder.get("isHidden", False),
    }


def _strip_attachment(att: dict, full: bool = False) -> dict:
    out = {
        "id": att.get("id"),
        "name": att.get("name"),
        "content_type": att.get("contentType"),
        "size": att.get("size"),
        "is_inline": att.get("isInline"),
        "last_modified_at": att.get("lastModifiedDateTime"),
        "odata_type": att.get("@odata.type"),
    }
    if full:
        # File attachments expose `contentBytes`; item/reference variants differ.
        if "contentBytes" in att:
            out["content_bytes"] = att.get("contentBytes")
        if "contentLocation" in att:
            out["content_location"] = att.get("contentLocation")
        if "item" in att:
            out["item"] = att.get("item")
    return out


def _email(recipient: Optional[dict]) -> Optional[dict]:
    if not recipient:
        return None
    addr = recipient.get("emailAddress") or {}
    return {"name": addr.get("name"), "email": addr.get("address")}


def _strip_user(user: dict) -> dict:
    return {
        "id": user.get("id"),
        "display_name": user.get("displayName"),
        "email": user.get("mail"),
        "user_principal_name": user.get("userPrincipalName"),
        "given_name": user.get("givenName"),
        "surname": user.get("surname"),
        "job_title": user.get("jobTitle"),
        "office_location": user.get("officeLocation"),
        "preferred_language": user.get("preferredLanguage"),
    }


# snake_case param name -> Graph messageRulePredicates property.
RULE_PREDICATE_FIELDS = {
    "body_contains": "bodyContains",
    "body_or_subject_contains": "bodyOrSubjectContains",
    "categories": "categories",
    "from_addresses": "fromAddresses",
    "has_attachments": "hasAttachments",
    "header_contains": "headerContains",
    "importance": "importance",
    "is_automatic_forward": "isAutomaticForward",
    "is_automatic_reply": "isAutomaticReply",
    "is_encrypted": "isEncrypted",
    "is_meeting_request": "isMeetingRequest",
    "is_meeting_response": "isMeetingResponse",
    "is_non_delivery_report": "isNonDeliveryReport",
    "is_read_receipt": "isReadReceipt",
    "is_signed": "isSigned",
    "is_voicemail": "isVoicemail",
    "message_action_flag": "messageActionFlag",
    "not_sent_to_me": "notSentToMe",
    "recipient_contains": "recipientContains",
    "sender_contains": "senderContains",
    "sensitivity": "sensitivity",
    "sent_cc_me": "sentCcMe",
    "sent_only_to_me": "sentOnlyToMe",
    "sent_to_addresses": "sentToAddresses",
    "sent_to_me": "sentToMe",
    "sent_to_or_cc_me": "sentToOrCcMe",
    "subject_contains": "subjectContains",
}

# snake_case param name -> Graph messageRuleActions property.
RULE_ACTION_FIELDS = {
    "assign_categories": "assignCategories",
    "copy_to_folder_id": "copyToFolder",
    "delete": "delete",
    "forward_as_attachment_to": "forwardAsAttachmentTo",
    "forward_to": "forwardTo",
    "mark_as_read": "markAsRead",
    "mark_importance": "markImportance",
    "move_to_folder_id": "moveToFolder",
    "permanent_delete": "permanentDelete",
    "redirect_to": "redirectTo",
    "stop_processing_rules": "stopProcessingRules",
}

_RULE_RECIPIENT_FIELDS = {
    "fromAddresses",
    "sentToAddresses",
    "forwardAsAttachmentTo",
    "forwardTo",
    "redirectTo",
}


_RULE_SIZE_KEYS = ("min_size_kb", "max_size_kb")


def _rule_section_to_graph(section: dict, fields: dict) -> dict:
    sized = fields is RULE_PREDICATE_FIELDS
    out: dict = {}
    for name, value in (section or {}).items():
        if sized and name in _RULE_SIZE_KEYS:
            continue
        graph_name = fields.get(name)
        if graph_name is None:
            raise ExecutionError(BAD_REQUEST, f"unknown rule field: {name}")
        if value is None:
            continue
        out[graph_name] = (
            _to_recipients(value) if graph_name in _RULE_RECIPIENT_FIELDS else value
        )
    if sized and section:
        size: dict = {}
        if section.get("min_size_kb") is not None:
            size["minimumSize"] = int(section["min_size_kb"])
        if section.get("max_size_kb") is not None:
            size["maximumSize"] = int(section["max_size_kb"])
        if size:
            out["withinSizeRange"] = size
    return out


def _rule_section_from_graph(section: Optional[dict], fields: dict) -> dict:
    reverse = {v: k for k, v in fields.items()}
    out: dict = {}
    for graph_name, value in (section or {}).items():
        if graph_name == "withinSizeRange" and value:
            out["min_size_kb"] = value.get("minimumSize")
            out["max_size_kb"] = value.get("maximumSize")
            continue
        name = reverse.get(graph_name)
        if name is None or value is None:
            continue
        if graph_name in _RULE_RECIPIENT_FIELDS:
            value = [_email(r) for r in value]
        out[name] = value
    return out


def _rule_body(params: dict) -> dict:
    body: dict = {}
    if params.get("display_name"):
        body["displayName"] = params["display_name"]
    if params.get("sequence") is not None:
        body["sequence"] = int(params["sequence"])
    if params.get("is_enabled") is not None:
        body["isEnabled"] = bool(params["is_enabled"])
    if params.get("conditions"):
        body["conditions"] = _rule_section_to_graph(
            params["conditions"], RULE_PREDICATE_FIELDS
        )
    if params.get("exceptions"):
        body["exceptions"] = _rule_section_to_graph(
            params["exceptions"], RULE_PREDICATE_FIELDS
        )
    if params.get("actions"):
        body["actions"] = _rule_section_to_graph(params["actions"], RULE_ACTION_FIELDS)
    return body


def _strip_rule(rule: dict) -> dict:
    return {
        "id": rule.get("id"),
        "display_name": rule.get("displayName"),
        "sequence": rule.get("sequence"),
        "is_enabled": rule.get("isEnabled"),
        "has_error": rule.get("hasError"),
        "is_read_only": rule.get("isReadOnly"),
        "conditions": _rule_section_from_graph(
            rule.get("conditions"), RULE_PREDICATE_FIELDS
        ),
        "exceptions": _rule_section_from_graph(
            rule.get("exceptions"), RULE_PREDICATE_FIELDS
        ),
        "actions": _rule_section_from_graph(rule.get("actions"), RULE_ACTION_FIELDS),
    }


def _strip_category(cat: dict) -> dict:
    return {
        "id": cat.get("id"),
        "display_name": cat.get("displayName"),
        "color": cat.get("color"),
    }


def _classify_as(params: dict) -> str:
    value = _required(params, "classify_as")
    if value not in ("focused", "other"):
        raise ExecutionError(BAD_REQUEST, "classify_as must be 'focused' or 'other'")
    return value


def _strip_override(override: dict) -> dict:
    sender = override.get("senderEmailAddress") or {}
    return {
        "id": override.get("id"),
        "classify_as": override.get("classifyAs"),
        "sender": {"name": sender.get("name"), "email": sender.get("address")},
    }


def _date_time_tz(value: Optional[dict]) -> Optional[dict]:
    if not value:
        return None
    return {"date_time": value.get("dateTime"), "time_zone": value.get("timeZone")}


def _strip_mailbox_settings(settings: dict) -> dict:
    auto = settings.get("automaticRepliesSetting") or {}
    hours = settings.get("workingHours") or {}
    language = settings.get("language") or {}
    return {
        "time_zone": settings.get("timeZone"),
        "date_format": settings.get("dateFormat"),
        "time_format": settings.get("timeFormat"),
        "language": {
            "locale": language.get("locale"),
            "display_name": language.get("displayName"),
        },
        "user_purpose": settings.get("userPurpose"),
        "delegate_meeting_message_delivery_options": settings.get(
            "delegateMeetingMessageDeliveryOptions"
        ),
        "automatic_replies": {
            "status": auto.get("status"),
            "external_audience": auto.get("externalAudience"),
            "internal_message": auto.get("internalReplyMessage"),
            "external_message": auto.get("externalReplyMessage"),
            "scheduled_start": _date_time_tz(auto.get("scheduledStartDateTime")),
            "scheduled_end": _date_time_tz(auto.get("scheduledEndDateTime")),
        },
        "working_hours": {
            "days_of_week": hours.get("daysOfWeek"),
            "start_time": hours.get("startTime"),
            "end_time": hours.get("endTime"),
            "time_zone": (hours.get("timeZone") or {}).get("name"),
        },
    }


def _strip_mail_tip(tip: dict) -> dict:
    auto = tip.get("automaticReplies") or {}
    return {
        "email": (tip.get("emailAddress") or {}).get("address"),
        "automatic_replies_message": auto.get("message"),
        "mailbox_full": tip.get("mailboxFull"),
        "delivery_restricted": tip.get("deliveryRestricted"),
        "external_member_count": tip.get("externalMemberCount"),
        "total_member_count": tip.get("totalMemberCount"),
        "is_moderated": tip.get("isModerated"),
        "max_message_size": tip.get("maxMessageSize"),
        "custom_mail_tip": tip.get("customMailTip"),
        "recipient_scope": tip.get("recipientScope"),
        "error": (tip.get("error") or {}).get("message"),
    }


def _strip_search_folder(folder: dict) -> dict:
    out = _strip_folder(folder)
    out["filter_query"] = folder.get("filterQuery")
    out["source_folder_ids"] = folder.get("sourceFolderIds")
    out["include_nested_folders"] = folder.get("includeNestedFolders")
    return out


def _mime_payload(params: dict) -> str:
    raw = params.get("mime")
    encoded = params.get("mime_base64")
    if bool(raw) == bool(encoded):
        raise ExecutionError(BAD_REQUEST, "provide exactly one of mime or mime_base64")
    if raw:
        return base64.b64encode(raw.encode("utf-8")).decode("ascii")
    try:
        base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, "mime_base64 is not valid base64") from e
    return encoded


def _attachment_item(params: dict) -> dict:
    item_type = _required(params, "item_type")
    body_type = params.get("body_type", "Text")
    if body_type not in ("Text", "HTML"):
        raise ExecutionError(BAD_REQUEST, "body_type must be 'Text' or 'HTML'")

    if item_type == "contact":
        item: dict = {"@odata.type": "microsoft.graph.contact"}
        if params.get("given_name"):
            item["givenName"] = params["given_name"]
        if params.get("surname"):
            item["surname"] = params["surname"]
        if params.get("email_addresses"):
            item["emailAddresses"] = [{"address": e} for e in params["email_addresses"]]
        return item

    if item_type == "message":
        item = {"@odata.type": "microsoft.graph.message"}
        if params.get("to"):
            item["toRecipients"] = _to_recipients(params["to"])
    elif item_type == "event":
        tz = params.get("time_zone") or "UTC"
        item = {
            "@odata.type": "microsoft.graph.event",
            "start": {"dateTime": _required(params, "start"), "timeZone": tz},
            "end": {"dateTime": _required(params, "end"), "timeZone": tz},
        }
    else:
        raise ExecutionError(
            BAD_REQUEST, "item_type must be 'message', 'event', or 'contact'"
        )
    if params.get("subject") is not None:
        item["subject"] = params["subject"]
    if params.get("body") is not None:
        item["body"] = {"contentType": body_type, "content": params["body"]}
    return item


_EXTENSION_RESERVED = {"id", "extensionName"}


def _extension_data(params: dict) -> dict:
    data = params.get("data")
    if not isinstance(data, dict) or not data:
        raise ExecutionError(BAD_REQUEST, "data must be a non-empty object")
    for key in data:
        if key in _EXTENSION_RESERVED or key.startswith("@"):
            raise ExecutionError(BAD_REQUEST, f"reserved extension field: {key}")
        value = data[key]
        items = value if isinstance(value, list) else [value]
        if not all(isinstance(v, (str, int, float, bool)) for v in items):
            raise ExecutionError(
                BAD_REQUEST,
                f"extension field {key} must be text, a number, true/false, "
                "or a list of those",
            )
    return dict(data)


def _strip_extension(ext: dict) -> dict:
    return {
        "id": ext.get("id"),
        "extension_name": ext.get("extensionName"),
        "data": {
            k: v
            for k, v in ext.items()
            if k not in _EXTENSION_RESERVED and not k.startswith("@")
        },
    }


def _extended_relation(multi_value: bool) -> str:
    return (
        "multiValueExtendedProperties"
        if multi_value
        else "singleValueExtendedProperties"
    )


def _odata_str(value: Any) -> str:
    return str(value).replace("'", "''")


_NOTE_IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif", "image/bmp")


def _note_body_type(params: dict) -> str:
    body_type = params.get("body_type") or "text"
    if body_type not in ("text", "html"):
        raise ExecutionError(BAD_REQUEST, "body_type must be 'text' or 'html'")
    return body_type


def _strip_note(note: dict, full: bool = False) -> dict:
    out = {
        "id": note.get("id"),
        "subject": note.get("subject"),
        "preview": note.get("bodyPreview"),
        "categories": note.get("categories"),
        "has_attachments": note.get("hasAttachments"),
        "is_deleted": note.get("isDeleted"),
        "created_at": note.get("createdDateTime"),
        "last_modified_at": note.get("lastModifiedDateTime"),
        "change_key": note.get("changeKey"),
    }
    if full:
        body = note.get("body") or {}
        out["body"] = {
            "content_type": body.get("contentType"),
            "content": body.get("content"),
        }
    return out


def _strip_note_attachment(att: dict) -> dict:
    out = _strip_attachment(att)
    out["content_id"] = att.get("contentId")
    return out
