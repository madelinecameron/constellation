"""Trello connector adapter — pure business logic, no gRPC/proto."""

from typing import Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
    scrub,
)

API_URL = "https://api.trello.com/1"

_ACTION_PAGING = ("filter", "limit", "before", "since", "page")

_BOARD_MY_PREFS = (
    ("email_position", "emailPosition"),
    ("id_email_list", "idEmailList"),
    ("show_sidebar", "showSidebar"),
    ("show_sidebar_activity", "showSidebarActivity"),
    ("show_sidebar_board_actions", "showSidebarBoardActions"),
    ("show_sidebar_members", "showSidebarMembers"),
)
_BOARD_PREFS = (
    ("permission_level", "permissionLevel"),
    ("voting", "voting"),
    ("comments", "comments"),
    ("invitations", "invitations"),
    ("self_join", "selfJoin"),
    ("card_covers", "cardCovers"),
    ("background", "background"),
    ("card_aging", "cardAging"),
)
_BOARD_CREATE_FIELDS = (
    ("id_board_source", "idBoardSource"),
    ("keep_from_source", "keepFromSource"),
    ("power_ups", "powerUps"),
    *((name, f"prefs_{pref}") for name, pref in _BOARD_PREFS),
)
_BOARD_UPDATE_FIELDS = (
    "subscribed",
    *((name, f"prefs/{pref}") for name, pref in _BOARD_PREFS),
    ("hide_votes", "prefs/hideVotes"),
    ("calendar_feed_enabled", "prefs/calendarFeedEnabled"),
)

_ORGANIZATION_UPDATE_FIELDS = (
    "name",
    ("display_name", "displayName"),
    "desc",
    "website",
    ("permission_level", "prefs/permissionLevel"),
    ("board_visibility_org", "prefs/boardVisibilityRestrict/org"),
    ("board_visibility_private", "prefs/boardVisibilityRestrict/private"),
    ("board_visibility_public", "prefs/boardVisibilityRestrict/public"),
    ("external_members_disabled", "prefs/externalMembersDisabled"),
    ("associated_domain", "prefs/associatedDomain"),
    ("org_invite_restrict", "prefs/orgInviteRestrict"),
    ("google_apps_version", "prefs/googleAppsVersion"),
)

_CARD_LOCATION_FIELDS = (
    "address",
    ("location_name", "locationName"),
    "coordinates",
)
_CARD_EXTRA_CREATE_FIELDS = (
    "start",
    ("due_complete", "dueComplete"),
    ("id_card_source", "idCardSource"),
    ("keep_from_source", "keepFromSource"),
    *_CARD_LOCATION_FIELDS,
)
_CARD_EXTRA_UPDATE_FIELDS = (
    "start",
    "subscribed",
    ("id_attachment_cover", "idAttachmentCover"),
    *_CARD_LOCATION_FIELDS,
)


class TrelloAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_URL, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "trello.get_me": self._get_me,
            "trello.list_boards": self._list_boards,
            "trello.get_board": self._get_board,
            "trello.create_board": self._create_board,
            "trello.update_board": self._update_board,
            "trello.delete_board": self._delete_board,
            "trello.list_lists": self._list_lists,
            "trello.get_list": self._get_list,
            "trello.create_list": self._create_list,
            "trello.update_list": self._update_list,
            "trello.archive_all_cards_in_list": self._archive_all_cards_in_list,
            "trello.move_all_cards_in_list": self._move_all_cards_in_list,
            "trello.list_cards": self._list_cards,
            "trello.get_card": self._get_card,
            "trello.list_card_actions": self._list_card_actions,
            "trello.list_card_attachments": self._list_card_attachments,
            "trello.create_card": self._create_card,
            "trello.update_card": self._update_card,
            "trello.delete_card": self._delete_card,
            "trello.archive_card": self._archive_card,
            "trello.move_card": self._move_card,
            "trello.add_member_to_card": self._add_member_to_card,
            "trello.remove_member_from_card": self._remove_member_from_card,
            "trello.add_label_to_card": self._add_label_to_card,
            "trello.remove_label_from_card": self._remove_label_from_card,
            "trello.list_members": self._list_members,
            "trello.get_member": self._get_member,
            "trello.list_board_labels": self._list_board_labels,
            "trello.create_board_label": self._create_board_label,
            "trello.update_board_label": self._update_board_label,
            "trello.delete_board_label": self._delete_board_label,
            "trello.add_comment": self._add_comment,
            "trello.update_comment": self._update_comment,
            "trello.delete_comment": self._delete_comment,
            "trello.list_card_checklists": self._list_card_checklists,
            "trello.create_checklist": self._create_checklist,
            "trello.delete_checklist": self._delete_checklist,
            "trello.create_checklist_item": self._create_checklist_item,
            "trello.update_checklist_item": self._update_checklist_item,
            "trello.delete_checklist_item": self._delete_checklist_item,
            "trello.create_card_attachment": self._create_card_attachment,
            "trello.delete_card_attachment": self._delete_card_attachment,
            "trello.list_organizations": self._list_organizations,
            "trello.get_organization": self._get_organization,
            "trello.list_webhooks": self._list_webhooks,
            "trello.create_webhook": self._create_webhook,
            "trello.delete_webhook": self._delete_webhook,
            "trello.search": self._search,
            "trello.search_members": self._search_members,
            "trello.list_emoji": self._list_emoji,
            "trello.get_action": self._get_action,
            "trello.list_board_actions": self._list_board_actions,
            "trello.list_list_actions": self._list_list_actions,
            "trello.list_member_actions": self._list_member_actions,
            "trello.list_organization_actions": self._list_organization_actions,
            "trello.list_action_reactions": self._list_action_reactions,
            "trello.get_action_reaction": self._get_action_reaction,
            "trello.add_action_reaction": self._add_action_reaction,
            "trello.delete_action_reaction": self._delete_action_reaction,
            "trello.get_action_reactions_summary": self._get_action_reactions_summary,
            "trello.list_board_custom_fields": self._list_board_custom_fields,
            "trello.get_custom_field": self._get_custom_field,
            "trello.create_custom_field": self._create_custom_field,
            "trello.update_custom_field": self._update_custom_field,
            "trello.delete_custom_field": self._delete_custom_field,
            "trello.list_custom_field_options": self._list_custom_field_options,
            "trello.get_custom_field_option": self._get_custom_field_option,
            "trello.add_custom_field_option": self._add_custom_field_option,
            "trello.delete_custom_field_option": self._delete_custom_field_option,
            "trello.list_card_custom_field_items": self._list_card_custom_field_items,
            "trello.set_card_custom_field": self._set_card_custom_field,
            "trello.set_card_custom_fields": self._set_card_custom_fields,
            "trello.get_checklist": self._get_checklist,
            "trello.update_checklist": self._update_checklist,
            "trello.list_board_checklists": self._list_board_checklists,
            "trello.list_checklist_items": self._list_checklist_items,
            "trello.get_checklist_item": self._get_checklist_item,
            "trello.list_card_check_item_states": self._list_card_check_item_states,
            "trello.list_card_members": self._list_card_members,
            "trello.get_card_attachment": self._get_card_attachment,
            "trello.list_card_stickers": self._list_card_stickers,
            "trello.get_card_sticker": self._get_card_sticker,
            "trello.add_card_sticker": self._add_card_sticker,
            "trello.update_card_sticker": self._update_card_sticker,
            "trello.delete_card_sticker": self._delete_card_sticker,
            "trello.list_card_votes": self._list_card_votes,
            "trello.vote_on_card": self._vote_on_card,
            "trello.remove_card_vote": self._remove_card_vote,
            "trello.create_card_label": self._create_card_label,
            "trello.get_card_plugin_data": self._get_card_plugin_data,
            "trello.list_board_memberships": self._list_board_memberships,
            "trello.invite_board_member": self._invite_board_member,
            "trello.add_board_member": self._add_board_member,
            "trello.remove_board_member": self._remove_board_member,
            "trello.update_board_membership": self._update_board_membership,
            "trello.list_board_stars": self._list_board_stars,
            "trello.list_board_plugins": self._list_board_plugins,
            "trello.list_board_power_ups": self._list_board_power_ups,
            "trello.mark_board_viewed": self._mark_board_viewed,
            "trello.regenerate_board_calendar_key": (
                self._regenerate_board_calendar_key
            ),
            "trello.regenerate_board_email_key": self._regenerate_board_email_key,
            "trello.add_board_to_collection": self._add_board_to_collection,
            "trello.update_board_my_prefs": self._update_board_my_prefs,
            "trello.create_board_export": self._create_board_export,
            "trello.get_board_export": self._get_board_export,
            "trello.get_latest_board_export": self._get_latest_board_export,
            "trello.delete_board_export": self._delete_board_export,
            "trello.update_me": self._update_me,
            "trello.list_member_cards": self._list_member_cards,
            "trello.list_boards_invited": self._list_boards_invited,
            "trello.list_organizations_invited": self._list_organizations_invited,
            "trello.list_member_tokens": self._list_member_tokens,
            "trello.get_token": self._get_token,
            "trello.list_my_board_stars": self._list_my_board_stars,
            "trello.get_board_star": self._get_board_star,
            "trello.star_board": self._star_board,
            "trello.update_board_star": self._update_board_star,
            "trello.unstar_board": self._unstar_board,
            "trello.list_saved_searches": self._list_saved_searches,
            "trello.get_saved_search": self._get_saved_search,
            "trello.create_saved_search": self._create_saved_search,
            "trello.update_saved_search": self._update_saved_search,
            "trello.delete_saved_search": self._delete_saved_search,
            "trello.list_board_backgrounds": self._list_board_backgrounds,
            "trello.get_board_background": self._get_board_background,
            "trello.update_board_background": self._update_board_background,
            "trello.delete_board_background": self._delete_board_background,
            "trello.list_custom_board_backgrounds": self._list_custom_board_backgrounds,
            "trello.get_custom_board_background": self._get_custom_board_background,
            "trello.update_custom_board_background": self._update_custom_board_background,
            "trello.delete_custom_board_background": self._delete_custom_board_background,
            "trello.list_custom_emoji": self._list_custom_emoji,
            "trello.get_custom_emoji": self._get_custom_emoji,
            "trello.list_custom_stickers": self._list_custom_stickers,
            "trello.get_custom_sticker": self._get_custom_sticker,
            "trello.delete_custom_sticker": self._delete_custom_sticker,
            "trello.get_notification_channel_settings": self._get_notification_channel_settings,
            "trello.update_notification_channel_settings": self._update_notification_channel_settings,
            "trello.list_notifications": self._list_notifications,
            "trello.get_notification": self._get_notification,
            "trello.update_notification_read_state": self._update_notification_read_state,
            "trello.mark_all_notifications_read": self._mark_all_notifications_read,
            "trello.mark_card_notifications_read": self._mark_card_notifications_read,
            "trello.create_organization": self._create_organization,
            "trello.update_organization": self._update_organization,
            "trello.delete_organization": self._delete_organization,
            "trello.list_organization_boards": self._list_organization_boards,
            "trello.list_organization_members": self._list_organization_members,
            "trello.invite_organization_member": self._invite_organization_member,
            "trello.update_organization_member": self._update_organization_member,
            "trello.remove_organization_member": self._remove_organization_member,
            "trello.remove_organization_member_from_all": self._remove_organization_member_from_all,
            "trello.deactivate_organization_member": self._deactivate_organization_member,
            "trello.list_organization_memberships": self._list_organization_memberships,
            "trello.get_organization_membership": self._get_organization_membership,
            "trello.list_organization_tags": self._list_organization_tags,
            "trello.create_organization_tag": self._create_organization_tag,
            "trello.delete_organization_tag": self._delete_organization_tag,
            "trello.create_organization_export": self._create_organization_export,
            "trello.list_organization_exports": self._list_organization_exports,
            "trello.get_organization_plugin_data": self._get_organization_plugin_data,
            "trello.delete_organization_logo": self._delete_organization_logo,
            "trello.delete_organization_associated_domain": self._delete_organization_associated_domain,
            "trello.delete_organization_invite_restrict": self._delete_organization_invite_restrict,
            "trello.list_organization_new_billable_guests": self._list_organization_new_billable_guests,
            "trello.get_webhook": self._get_webhook,
            "trello.update_webhook": self._update_webhook,
            "trello.get_label": self._get_label,
            "trello.dismiss_one_time_message": self._dismiss_one_time_message,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "trello.get_me", credentials)

    def _auth_header(self, credentials: dict) -> dict:
        """Build the Trello Authorization header.

        Trello accepts the API key and user token via an Authorization header in
        a flat OAuth-style shape (no signing required). Putting credentials in a
        header instead of the URL query keeps them out of access logs.
        """
        key = credentials.get("api_key")
        token = credentials.get("token")
        if not key or not token:
            raise ExecutionError(
                INVALID_TOKEN, "api_key and token credentials are required"
            )
        return {
            "Authorization": (
                f'OAuth oauth_consumer_key="{key}", oauth_token="{token}"'
            )
        }

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        data: Optional[dict] = None,
        json: Optional[dict] = None,
    ):
        headers = self._auth_header(credentials)
        clean_query = (
            {k: v for k, v in query.items() if v is not None} if query else None
        )

        http = self._http_factory()
        resp = http.request(
            method, path, params=clean_query, data=data, json=json, headers=headers
        )
        if not resp.content:
            return {}
        return resp.json()

    # ── Members / Self ─────────────────────────────────────────────

    def _get_me(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me", credentials)
        return {"member": data}

    # ── Boards ─────────────────────────────────────────────────────

    def _list_boards(self, params: dict, credentials: dict) -> dict:
        query = {
            "filter": params.get("filter", "open"),
            "fields": "name,desc,closed,url,shortUrl,idOrganization,dateLastActivity",
        }
        data = self._request("GET", "/members/me/boards", credentials, query=query)
        return {"boards": _scrub_boards(data)}

    def _get_board(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = {
            "fields": "name,desc,closed,url,shortUrl,idOrganization,dateLastActivity,prefs",
            "lists": "open",
            "list_fields": "name,closed,pos",
        }
        data = self._request("GET", f"/boards/{board_id}", credentials, query=query)
        return {"board": _scrub_board(data)}

    def _create_board(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        query = {
            "name": name,
            "desc": params.get("desc"),
            "idOrganization": params.get("id_organization"),
            "defaultLists": params.get("default_lists"),
            "defaultLabels": params.get("default_labels"),
        }
        query.update(_pick(params, *_BOARD_CREATE_FIELDS))
        data = self._request("POST", "/boards", credentials, query=query)
        return {"board": _scrub_board(data)}

    def _update_board(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = {
            "name": params.get("name"),
            "desc": params.get("desc"),
            "closed": params.get("closed"),
            "idOrganization": params.get("id_organization"),
        }
        query = {k: v for k, v in query.items() if v is not None}
        query.update(_pick(params, *_BOARD_UPDATE_FIELDS))
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_board requires at least one field"
            )
        data = self._request("PUT", f"/boards/{board_id}", credentials, query=query)
        return {"board": _scrub_board(data)}

    def _delete_board(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        self._request("DELETE", f"/boards/{board_id}", credentials)
        return {"deleted_board_id": str(params["board_id"])}

    # ── Lists ──────────────────────────────────────────────────────

    def _list_lists(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = {
            "filter": params.get("filter", "open"),
            "fields": "name,closed,pos,idBoard,subscribed",
        }
        data = self._request(
            "GET", f"/boards/{board_id}/lists", credentials, query=query
        )
        return {"lists": data or []}

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "list_id")
        data = self._request("GET", f"/lists/{list_id}", credentials)
        return {"list": data}

    def _create_list(self, params: dict, credentials: dict) -> dict:
        board_id = _required(params, "board_id")
        name = _required(params, "name")
        query = {
            "name": name,
            "idBoard": str(board_id),
            "pos": params.get("pos"),
            "idListSource": params.get("id_list_source"),
        }
        data = self._request("POST", "/lists", credentials, query=query)
        return {"list": data}

    def _update_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "list_id")
        query = {
            "name": params.get("name"),
            "closed": params.get("closed"),
            "pos": params.get("pos"),
            "idBoard": params.get("id_board"),
        }
        query = {k: v for k, v in query.items() if v is not None}
        query.update(_pick(params, "subscribed"))
        if not query:
            raise ExecutionError(BAD_REQUEST, "update_list requires at least one field")
        data = self._request("PUT", f"/lists/{list_id}", credentials, query=query)
        return {"list": data}

    def _archive_all_cards_in_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "list_id")
        self._request("POST", f"/lists/{list_id}/archiveAllCards", credentials)
        return {"archived_list_id": str(params["list_id"])}

    def _move_all_cards_in_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "list_id")
        id_board = _required(params, "id_board")
        id_list = _required(params, "id_list")
        query = {"idBoard": str(id_board), "idList": str(id_list)}
        data = self._request(
            "POST", f"/lists/{list_id}/moveAllCards", credentials, query=query
        )
        return {"moved_cards": data or []}

    # ── Cards ──────────────────────────────────────────────────────

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        list_id = params.get("list_id")
        if not board_id and not list_id:
            raise ExecutionError(BAD_REQUEST, "board_id or list_id is required")

        query = {
            "fields": (
                "name,desc,closed,due,dueComplete,idBoard,idList,idMembers,"
                "idLabels,labels,url,shortUrl,pos,dateLastActivity"
            ),
        }
        if list_id:
            path = f"/lists/{_seg(params, 'list_id')}/cards"
        else:
            path = f"/boards/{_seg(params, 'board_id')}/cards"
            query["filter"] = params.get("filter", "open")

        data = self._request("GET", path, credentials, query=query)
        return {"cards": data or []}

    def _get_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {
            "fields": (
                "name,desc,closed,due,dueComplete,idBoard,idList,idMembers,"
                "idLabels,labels,url,shortUrl,pos,dateLastActivity"
            ),
            "members": "true",
            "member_fields": "fullName,username,email",
            "checklists": "all",
        }
        data = self._request("GET", f"/cards/{card_id}", credentials, query=query)
        return {"card": data}

    def _list_card_actions(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {"filter": params.get("filter", "commentCard")}
        query.update(_pick(params, "limit", "before", "since", "page"))
        data = self._request(
            "GET", f"/cards/{card_id}/actions", credentials, query=query
        )
        return {"actions": data or []}

    def _list_card_attachments(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/attachments", credentials)
        return {"attachments": data or []}

    def _create_card(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        name = _required(params, "name")
        query = {
            "idList": list_id,
            "name": name,
            "desc": params.get("desc"),
            "pos": params.get("pos"),
            "due": params.get("due"),
            "idMembers": ",".join(params["id_members"])
            if params.get("id_members")
            else None,
            "idLabels": ",".join(params["id_labels"])
            if params.get("id_labels")
            else None,
            "urlSource": params.get("urlSource"),
            "fileSource": params.get("fileSource"),
        }
        query.update(_pick(params, *_CARD_EXTRA_CREATE_FIELDS))
        data = self._request("POST", "/cards", credentials, query=query)
        return {"card": data}

    def _update_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {
            "name": params.get("name"),
            "desc": params.get("desc"),
            "closed": params.get("closed"),
            "idList": params.get("list_id"),
            "idBoard": params.get("idBoard"),
            "due": params.get("due"),
            "dueComplete": params.get("due_complete"),
            "pos": params.get("pos"),
            "idMembers": ",".join(params["id_members"])
            if params.get("id_members") is not None
            else None,
            "idLabels": ",".join(params["id_labels"])
            if params.get("id_labels") is not None
            else None,
        }
        query = {k: v for k, v in query.items() if v is not None}
        query.update(_pick(params, *_CARD_EXTRA_UPDATE_FIELDS))
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field must be provided"
            )

        data = self._request("PUT", f"/cards/{card_id}", credentials, query=query)
        return {"card": data}

    def _delete_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        self._request("DELETE", f"/cards/{card_id}", credentials)
        return {"deleted_card_id": str(params["card_id"])}

    def _archive_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request(
            "PUT", f"/cards/{card_id}", credentials, query={"closed": "true"}
        )
        return {"card": data}

    def _move_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        list_id = _required(params, "list_id")
        query = {
            "idList": str(list_id),
            "idBoard": params.get("id_board"),
            "pos": params.get("pos"),
        }
        query = {k: v for k, v in query.items() if v is not None}
        data = self._request("PUT", f"/cards/{card_id}", credentials, query=query)
        return {"card": data}

    def _add_member_to_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        member_id = _required(params, "member_id")
        data = self._request(
            "POST",
            f"/cards/{card_id}/idMembers",
            credentials,
            query={"value": str(member_id)},
        )
        return {"members": data or []}

    def _remove_member_from_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        member_id = _seg(params, "member_id")
        self._request("DELETE", f"/cards/{card_id}/idMembers/{member_id}", credentials)
        return {"removed_member_id": str(params["member_id"])}

    def _add_label_to_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        label_id = _required(params, "label_id")
        data = self._request(
            "POST",
            f"/cards/{card_id}/idLabels",
            credentials,
            query={"value": str(label_id)},
        )
        return {"labels": data or []}

    def _remove_label_from_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        label_id = _seg(params, "label_id")
        self._request("DELETE", f"/cards/{card_id}/idLabels/{label_id}", credentials)
        return {"removed_label_id": str(params["label_id"])}

    # ── Members ────────────────────────────────────────────────────

    def _list_members(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = {"fields": "fullName,username,email,initials,memberType"}
        if params.get("filter"):
            query["filter"] = params["filter"]
        data = self._request(
            "GET", f"/boards/{board_id}/members", credentials, query=query
        )
        return {"members": data or []}

    def _get_member(self, params: dict, credentials: dict) -> dict:
        ref = _seg(params, "member_id_or_username")
        data = self._request("GET", f"/members/{ref}", credentials)
        return {"member": data}

    # ── Labels ─────────────────────────────────────────────────────

    def _list_board_labels(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request("GET", f"/boards/{board_id}/labels", credentials)
        return {"labels": data or []}

    def _create_board_label(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        name = _required(params, "name")
        query = {"name": name, "color": params.get("color")}
        data = self._request(
            "POST", f"/boards/{board_id}/labels", credentials, query=query
        )
        return {"label": data}

    def _update_board_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        query = {"name": params.get("name"), "color": params.get("color")}
        query = {k: v for k, v in query.items() if v is not None}
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_board_label requires at least one field"
            )
        data = self._request("PUT", f"/labels/{label_id}", credentials, query=query)
        return {"label": data}

    def _delete_board_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        self._request("DELETE", f"/labels/{label_id}", credentials)
        return {"deleted_label_id": str(params["label_id"])}

    # ── Comments ───────────────────────────────────────────────────

    def _add_comment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        text = _required(params, "text")
        data = self._request(
            "POST",
            f"/cards/{card_id}/actions/comments",
            credentials,
            query={"text": text},
        )
        return {"comment": data}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        action_id = _seg(params, "action_id")
        text = _required(params, "text")
        data = self._request(
            "PUT",
            f"/cards/{card_id}/actions/{action_id}/comments",
            credentials,
            query={"text": text},
        )
        return {"comment": data}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        action_id = _seg(params, "action_id")
        self._request(
            "DELETE", f"/cards/{card_id}/actions/{action_id}/comments", credentials
        )
        return {"deleted_action_id": str(params["action_id"])}

    # ── Checklists ─────────────────────────────────────────────────

    def _list_card_checklists(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/checklists", credentials)
        return {"checklists": data or []}

    def _create_checklist(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        name = _required(params, "name")
        query = {
            "name": name,
            "pos": params.get("pos"),
            "idChecklistSource": params.get("idChecklistSource"),
        }
        data = self._request(
            "POST", f"/cards/{card_id}/checklists", credentials, query=query
        )
        return {"checklist": data}

    def _delete_checklist(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        self._request("DELETE", f"/checklists/{checklist_id}", credentials)
        return {"deleted_checklist_id": str(params["checklist_id"])}

    def _create_checklist_item(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        name = _required(params, "name")
        query = {
            "name": name,
            "pos": params.get("pos"),
            "checked": params.get("checked"),
            "due": params.get("due"),
            "dueReminder": params.get("due_reminder"),
            "idMember": params.get("idMember"),
        }
        data = self._request(
            "POST", f"/checklists/{checklist_id}/checkItems", credentials, query=query
        )
        return {"checklist_item": data}

    def _update_checklist_item(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        item_id = _seg(params, "checklist_item_id")
        query = {
            "name": params.get("name"),
            "state": params.get("state"),
            "pos": params.get("pos"),
            "due": params.get("due"),
            "dueReminder": params.get("due_reminder"),
            "idMember": params.get("idMember"),
            "idChecklist": params.get("id_checklist"),
        }
        query = {k: v for k, v in query.items() if v is not None}
        data = self._request(
            "PUT", f"/cards/{card_id}/checkItem/{item_id}", credentials, query=query
        )
        return {"checklist_item": data}

    def _delete_checklist_item(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        item_id = _seg(params, "checklist_item_id")
        self._request("DELETE", f"/cards/{card_id}/checkItem/{item_id}", credentials)
        return {"deleted_checklist_item_id": str(params["checklist_item_id"])}

    # ── Attachments ────────────────────────────────────────────────

    def _create_card_attachment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {
            "name": params.get("name"),
            "url": params.get("url"),
            "file": params.get("file"),
            "mimeType": params.get("mimeType"),
            "setCover": params.get("setCover"),
        }
        data = self._request(
            "POST", f"/cards/{card_id}/attachments", credentials, query=query
        )
        return {"attachment": data}

    def _delete_card_attachment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        attachment_id = _seg(params, "attachment_id")
        self._request(
            "DELETE", f"/cards/{card_id}/attachments/{attachment_id}", credentials
        )
        return {"deleted_attachment_id": str(params["attachment_id"])}

    # ── Organizations ──────────────────────────────────────────────

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/organizations", credentials)
        return {"organizations": data or []}

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request("GET", f"/organizations/{org_id}", credentials)
        return {"organization": data}

    # ── Webhooks ───────────────────────────────────────────────────

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        # Trello's per-token webhook endpoint requires the token in the path.
        token = _token_seg(credentials)
        data = self._request("GET", f"/tokens/{token}/webhooks", credentials)
        return {"webhooks": data or []}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        id_model = _required(params, "idModel")
        callback = _required(params, "callbackURL")
        query = {
            "idModel": str(id_model),
            "callbackURL": str(callback),
            "description": params.get("description"),
            "active": params.get("active"),
        }
        data = self._request("POST", "/webhooks", credentials, query=query)
        return {"webhook": data}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        self._request("DELETE", f"/webhooks/{webhook_id}", credentials)
        return {"deleted_webhook_id": str(params["webhook_id"])}

    # ── Search ─────────────────────────────────────────────────────

    def _search(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        query.update(
            _pick(
                params,
                ("model_types", "modelTypes"),
                ("id_boards", "idBoards"),
                ("id_organizations", "idOrganizations"),
                ("id_cards", "idCards"),
                "cards_limit",
                "cards_page",
                "boards_limit",
                "members_limit",
                "organizations_limit",
                "partial",
            )
        )
        data = self._request("GET", "/search", credentials, query=query) or {}
        return {
            "cards": data.get("cards", []),
            "boards": _scrub_boards(data.get("boards")),
            "members": data.get("members", []),
            "organizations": data.get("organizations", []),
            "actions": data.get("actions", []),
        }

    def _search_members(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        query.update(
            _pick(
                params,
                "limit",
                ("board_id", "idBoard"),
                ("organization_id", "idOrganization"),
                ("only_org_members", "onlyOrgMembers"),
            )
        )
        data = self._request("GET", "/search/members/", credentials, query=query)
        return {"members": data or []}

    # ── Emoji ──────────────────────────────────────────────────────

    def _list_emoji(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "locale", "spritesheets")
        data = self._request("GET", "/emoji", credentials, query=query) or {}
        return {"emoji": data}

    # ── Actions ────────────────────────────────────────────────────

    def _get_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        query = _pick(
            params,
            "display",
            "entities",
            "fields",
            "member",
            ("member_creator", "memberCreator"),
        )
        data = self._request("GET", f"/actions/{action_id}", credentials, query=query)
        return {"action": data}

    def _list_actions(self, path: str, params: dict, credentials: dict) -> dict:
        query = _pick(params, *_ACTION_PAGING)
        data = self._request("GET", path, credentials, query=query)
        return {"actions": data or []}

    def _list_board_actions(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        return self._list_actions(f"/boards/{board_id}/actions", params, credentials)

    def _list_list_actions(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "list_id")
        return self._list_actions(f"/lists/{list_id}/actions", params, credentials)

    def _list_member_actions(self, params: dict, credentials: dict) -> dict:
        member = _member_seg(params)
        return self._list_actions(f"/members/{member}/actions", params, credentials)

    def _list_organization_actions(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        return self._list_actions(
            f"/organizations/{org_id}/actions", params, credentials
        )

    # ── Reactions ──────────────────────────────────────────────────

    def _list_action_reactions(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        query = _pick(params, "member", "emoji")
        data = self._request(
            "GET", f"/actions/{action_id}/reactions", credentials, query=query
        )
        return {"reactions": data or []}

    def _get_action_reaction(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        reaction_id = _seg(params, "reaction_id")
        query = _pick(params, "member", "emoji")
        data = self._request(
            "GET",
            f"/actions/{action_id}/reactions/{reaction_id}",
            credentials,
            query=query,
        )
        return {"reaction": data}

    def _add_action_reaction(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        body = {
            k: v
            for k, v in {
                "shortName": params.get("short_name"),
                "unified": params.get("unified"),
                "native": params.get("native"),
                "skinVariation": params.get("skin_variation"),
            }.items()
            if v is not None
        }
        if not any(k in body for k in ("shortName", "unified", "native")):
            raise ExecutionError(
                BAD_REQUEST, "one of short_name, unified or native is required"
            )
        data = self._request(
            "POST", f"/actions/{action_id}/reactions", credentials, json=body
        )
        return {"reaction": data}

    def _delete_action_reaction(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        reaction_id = _seg(params, "reaction_id")
        self._request(
            "DELETE", f"/actions/{action_id}/reactions/{reaction_id}", credentials
        )
        return {"deleted_reaction_id": str(params["reaction_id"])}

    def _get_action_reactions_summary(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        data = self._request(
            "GET", f"/actions/{action_id}/reactionsSummary", credentials
        )
        return {"reactions_summary": data or []}

    # ── Custom Fields ──────────────────────────────────────────────

    def _list_board_custom_fields(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request("GET", f"/boards/{board_id}/customFields", credentials)
        return {"custom_fields": data or []}

    def _get_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        data = self._request("GET", f"/customFields/{field_id}", credentials)
        return {"custom_field": data}

    def _create_custom_field(self, params: dict, credentials: dict) -> dict:
        body = {
            "idModel": str(_required(params, "board_id")),
            "modelType": "board",
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "pos": params.get("pos") or "bottom",
        }
        if params.get("display_card_front") is not None:
            body["display_cardFront"] = bool(params["display_card_front"])
        if params.get("options"):
            body["options"] = [_custom_field_option(o) for o in params["options"]]
        data = self._request("POST", "/customFields", credentials, json=body)
        return {"custom_field": data}

    def _update_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        body = {
            k: v
            for k, v in {
                "name": params.get("name"),
                "pos": params.get("pos"),
                "display/cardFront": params.get("display_card_front"),
            }.items()
            if v is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_custom_field requires at least one field"
            )
        data = self._request("PUT", f"/customFields/{field_id}", credentials, json=body)
        return {"custom_field": data}

    def _delete_custom_field(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        self._request("DELETE", f"/customFields/{field_id}", credentials)
        return {"deleted_custom_field_id": str(params["custom_field_id"])}

    def _list_custom_field_options(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        data = self._request("GET", f"/customFields/{field_id}/options", credentials)
        return {"options": data or []}

    def _get_custom_field_option(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        option_id = _seg(params, "option_id")
        data = self._request(
            "GET", f"/customFields/{field_id}/options/{option_id}", credentials
        )
        return {"option": data}

    def _add_custom_field_option(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        data = self._request(
            "POST",
            f"/customFields/{field_id}/options",
            credentials,
            json=_custom_field_option(params),
        )
        return {"option": data}

    def _delete_custom_field_option(self, params: dict, credentials: dict) -> dict:
        field_id = _seg(params, "custom_field_id")
        option_id = _seg(params, "option_id")
        self._request(
            "DELETE", f"/customFields/{field_id}/options/{option_id}", credentials
        )
        return {"deleted_option_id": str(params["option_id"])}

    def _list_card_custom_field_items(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/customFieldItems", credentials)
        return {"custom_field_items": data or []}

    def _set_card_custom_field(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        field_id = _seg(params, "custom_field_id")
        data = self._request(
            "PUT",
            f"/cards/{card_id}/customField/{field_id}/item",
            credentials,
            json=_custom_field_value(params),
        )
        return {"custom_field_item": data}

    def _set_card_custom_fields(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        items = _required(params, "items")
        body = {
            "customFieldItems": [
                {
                    "idCustomField": str(_required(item, "custom_field_id")),
                    **_custom_field_value(item),
                }
                for item in items
            ]
        }
        data = self._request(
            "PUT", f"/cards/{card_id}/customFields", credentials, json=body
        )
        return {"result": data}

    # ── Checklists (extended) ──────────────────────────────────────

    def _get_checklist(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        query = _pick(params, ("check_items", "checkItems"), "fields")
        data = self._request(
            "GET", f"/checklists/{checklist_id}", credentials, query=query
        )
        return {"checklist": data}

    def _update_checklist(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        query = _pick(params, "name", "pos")
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_checklist requires at least one field"
            )
        data = self._request(
            "PUT", f"/checklists/{checklist_id}", credentials, query=query
        )
        return {"checklist": data}

    def _list_board_checklists(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request("GET", f"/boards/{board_id}/checklists", credentials)
        return {"checklists": data or []}

    def _list_checklist_items(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        query = _pick(params, "filter", "fields")
        data = self._request(
            "GET", f"/checklists/{checklist_id}/checkItems", credentials, query=query
        )
        return {"checklist_items": data or []}

    def _get_checklist_item(self, params: dict, credentials: dict) -> dict:
        checklist_id = _seg(params, "checklist_id")
        item_id = _seg(params, "checklist_item_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET",
            f"/checklists/{checklist_id}/checkItems/{item_id}",
            credentials,
            query=query,
        )
        return {"checklist_item": data}

    def _list_card_check_item_states(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/checkItemStates", credentials)
        return {"check_item_states": data or []}

    # ── Cards (extended) ───────────────────────────────────────────

    def _list_card_members(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET", f"/cards/{card_id}/members", credentials, query=query
        )
        return {"members": data or []}

    def _get_card_attachment(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        attachment_id = _seg(params, "attachment_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET",
            f"/cards/{card_id}/attachments/{attachment_id}",
            credentials,
            query=query,
        )
        return {"attachment": data}

    def _list_card_stickers(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/stickers", credentials)
        return {"stickers": data or []}

    def _get_card_sticker(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        sticker_id = _seg(params, "sticker_id")
        data = self._request(
            "GET", f"/cards/{card_id}/stickers/{sticker_id}", credentials
        )
        return {"sticker": data}

    def _add_card_sticker(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {"image": _required(params, "image")}
        query.update(_sticker_placement(params))
        data = self._request(
            "POST", f"/cards/{card_id}/stickers", credentials, query=query
        )
        return {"sticker": data}

    def _update_card_sticker(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        sticker_id = _seg(params, "sticker_id")
        data = self._request(
            "PUT",
            f"/cards/{card_id}/stickers/{sticker_id}",
            credentials,
            query=_sticker_placement(params),
        )
        return {"sticker": data}

    def _delete_card_sticker(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        sticker_id = _seg(params, "sticker_id")
        self._request("DELETE", f"/cards/{card_id}/stickers/{sticker_id}", credentials)
        return {"deleted_sticker_id": str(params["sticker_id"])}

    def _list_card_votes(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET", f"/cards/{card_id}/membersVoted", credentials, query=query
        )
        return {"members": data or []}

    def _vote_on_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        member_id = _required(params, "member_id")
        data = self._request(
            "POST",
            f"/cards/{card_id}/membersVoted",
            credentials,
            query={"value": str(member_id)},
        )
        return {"members": data or []}

    def _remove_card_vote(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        member_id = _seg(params, "member_id")
        self._request(
            "DELETE", f"/cards/{card_id}/membersVoted/{member_id}", credentials
        )
        return {"removed_vote_member_id": str(params["member_id"])}

    def _create_card_label(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        query = {"color": _required(params, "color")}
        query.update(_pick(params, "name"))
        data = self._request(
            "POST", f"/cards/{card_id}/labels", credentials, query=query
        )
        return {"labels": data or []}

    def _get_card_plugin_data(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request("GET", f"/cards/{card_id}/pluginData", credentials)
        return {"plugin_data": data or []}

    # ── Board membership ───────────────────────────────────────────

    def _list_board_memberships(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = _pick(params, "filter", "member")
        data = self._request(
            "GET", f"/boards/{board_id}/memberships", credentials, query=query
        )
        return {"memberships": data or []}

    def _invite_board_member(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = {"email": _required(params, "email")}
        query.update(_pick(params, "type"))
        body = _pick(params, ("full_name", "fullName")) or None
        data = self._request(
            "PUT", f"/boards/{board_id}/members", credentials, query=query, json=body
        )
        return {"board": _scrub_board(data)}

    def _add_board_member(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        member_id = _seg(params, "member_id")
        query = {"type": _required(params, "type")}
        query.update(_pick(params, ("allow_billable_guest", "allowBillableGuest")))
        data = self._request(
            "PUT",
            f"/boards/{board_id}/members/{member_id}",
            credentials,
            query=query,
        )
        return {"board": _scrub_board(data)}

    def _remove_board_member(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        member_id = _seg(params, "member_id")
        self._request("DELETE", f"/boards/{board_id}/members/{member_id}", credentials)
        return {"removed_member_id": str(params["member_id"])}

    def _update_board_membership(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        membership_id = _seg(params, "membership_id")
        query = {"type": _required(params, "type")}
        data = self._request(
            "PUT",
            f"/boards/{board_id}/memberships/{membership_id}",
            credentials,
            query=query,
        )
        return {"membership": data}

    # ── Board extras ───────────────────────────────────────────────

    def _list_board_stars(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = _pick(params, "filter")
        data = self._request(
            "GET", f"/boards/{board_id}/boardStars", credentials, query=query
        )
        return {"board_stars": data or []}

    def _list_board_plugins(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = _pick(params, "filter")
        data = self._request(
            "GET", f"/boards/{board_id}/plugins", credentials, query=query
        )
        return {"plugins": data or []}

    def _list_board_power_ups(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request("GET", f"/boards/{board_id}/boardPlugins", credentials)
        return {"power_ups": data or []}

    def _mark_board_viewed(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request("POST", f"/boards/{board_id}/markAsViewed", credentials)
        return {"board": _scrub_board(data)}

    def _regenerate_board_calendar_key(self, params: dict, credentials: dict) -> dict:
        return self._regenerate_board_key(params, credentials, "calendarKey")

    def _regenerate_board_email_key(self, params: dict, credentials: dict) -> dict:
        return self._regenerate_board_key(params, credentials, "emailKey")

    def _regenerate_board_key(
        self, params: dict, credentials: dict, key_name: str
    ) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request(
            "POST", f"/boards/{board_id}/{key_name}/generate", credentials
        )
        return {
            "board_id": str(params["board_id"]),
            "regenerated": True,
            "board": _scrub_board(data),
        }

    def _add_board_to_collection(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        tag_id = _required(params, "tag_id")
        data = self._request(
            "POST",
            f"/boards/{board_id}/idTags",
            credentials,
            query={"value": str(tag_id)},
        )
        return {"tags": data or []}

    def _update_board_my_prefs(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        updates = [
            (pref, params[name])
            for name, pref in _BOARD_MY_PREFS
            if params.get(name) is not None
        ]
        if not updates:
            raise ExecutionError(
                BAD_REQUEST, "update_board_my_prefs requires at least one pref"
            )
        results = {}
        for pref, value in updates:
            data = self._request(
                "PUT",
                f"/boards/{board_id}/myPrefs/{pref}",
                credentials,
                query={"value": _api_value(value)},
            )
            results[pref] = _scrub_board(data)
        return {"my_prefs": results}

    # ── Board exports ──────────────────────────────────────────────

    def _create_board_export(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        query = _pick(params, "attachments", "attachment_age")
        data = self._request(
            "POST", f"/boards/{board_id}/exports", credentials, query=query
        )
        return {"export": data}

    def _get_board_export(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        export_id = _seg(params, "export_id")
        data = self._request(
            "GET", f"/boards/{board_id}/exports/{export_id}", credentials
        )
        return {"export": data}

    def _get_latest_board_export(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        data = self._request(
            "GET", f"/boards/{board_id}/exports/mostRecent", credentials
        )
        return {"export": data}

    def _delete_board_export(self, params: dict, credentials: dict) -> dict:
        board_id = _seg(params, "board_id")
        export_id = _seg(params, "export_id")
        self._request("DELETE", f"/boards/{board_id}/exports/{export_id}", credentials)
        return {"deleted_export_id": str(params["export_id"])}

    # ── Members (extended) ─────────────────────────────────────────

    def _update_me(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            ("full_name", "fullName"),
            "initials",
            "username",
            "bio",
            ("avatar_source", "avatarSource"),
            ("color_blind", "prefs/colorBlind"),
            ("locale", "prefs/locale"),
            ("minutes_between_summaries", "prefs/minutesBetweenSummaries"),
        )
        if not query:
            raise ExecutionError(BAD_REQUEST, "update_me requires at least one field")
        data = self._request("PUT", "/members/me", credentials, query=query)
        return {"member": data}

    def _list_member_cards(self, params: dict, credentials: dict) -> dict:
        member = _member_seg(params)
        query = _pick(params, "filter")
        data = self._request(
            "GET", f"/members/{member}/cards", credentials, query=query
        )
        return {"cards": data or []}

    def _list_boards_invited(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "fields")
        data = self._request(
            "GET", "/members/me/boardsInvited", credentials, query=query
        )
        return {"boards": _scrub_boards(data)}

    def _list_organizations_invited(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "fields")
        data = self._request(
            "GET", "/members/me/organizationsInvited", credentials, query=query
        )
        return {"organizations": data or []}

    def _list_member_tokens(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "webhooks")
        data = self._request("GET", "/members/me/tokens", credentials, query=query)
        return {"tokens": data or []}

    def _get_token(self, params: dict, credentials: dict) -> dict:
        token = _token_seg(credentials)
        query = _pick(params, "fields", "webhooks")
        data = self._request("GET", f"/tokens/{token}", credentials, query=query)
        return {"token": data}

    # ── Board stars ────────────────────────────────────────────────

    def _list_my_board_stars(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/boardStars", credentials)
        return {"board_stars": data or []}

    def _get_board_star(self, params: dict, credentials: dict) -> dict:
        star_id = _seg(params, "board_star_id")
        data = self._request("GET", f"/members/me/boardStars/{star_id}", credentials)
        return {"board_star": data}

    def _star_board(self, params: dict, credentials: dict) -> dict:
        query = {
            "idBoard": str(_required(params, "board_id")),
            "pos": params.get("pos") or "bottom",
        }
        data = self._request("POST", "/members/me/boardStars", credentials, query=query)
        return {"board_star": data}

    def _update_board_star(self, params: dict, credentials: dict) -> dict:
        star_id = _seg(params, "board_star_id")
        query = {"pos": _required(params, "pos")}
        data = self._request(
            "PUT", f"/members/me/boardStars/{star_id}", credentials, query=query
        )
        return {"board_star": data}

    def _unstar_board(self, params: dict, credentials: dict) -> dict:
        star_id = _seg(params, "board_star_id")
        self._request("DELETE", f"/members/me/boardStars/{star_id}", credentials)
        return {"deleted_board_star_id": str(params["board_star_id"])}

    # ── Saved searches ─────────────────────────────────────────────

    def _list_saved_searches(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/savedSearches", credentials)
        return {"saved_searches": data or []}

    def _get_saved_search(self, params: dict, credentials: dict) -> dict:
        search_id = _seg(params, "saved_search_id")
        data = self._request(
            "GET", f"/members/me/savedSearches/{search_id}", credentials
        )
        return {"saved_search": data}

    def _create_saved_search(self, params: dict, credentials: dict) -> dict:
        query = {
            "name": _required(params, "name"),
            "query": _required(params, "query"),
            "pos": params.get("pos") or "bottom",
        }
        data = self._request(
            "POST", "/members/me/savedSearches", credentials, query=query
        )
        return {"saved_search": data}

    def _update_saved_search(self, params: dict, credentials: dict) -> dict:
        search_id = _seg(params, "saved_search_id")
        query = _pick(params, "name", "query", "pos")
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_saved_search requires at least one field"
            )
        data = self._request(
            "PUT", f"/members/me/savedSearches/{search_id}", credentials, query=query
        )
        return {"saved_search": data}

    def _delete_saved_search(self, params: dict, credentials: dict) -> dict:
        search_id = _seg(params, "saved_search_id")
        self._request("DELETE", f"/members/me/savedSearches/{search_id}", credentials)
        return {"deleted_saved_search_id": str(params["saved_search_id"])}

    # ── Backgrounds, emoji, stickers ───────────────────────────────

    def _list_board_backgrounds(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "filter")
        data = self._request(
            "GET", "/members/me/boardBackgrounds", credentials, query=query
        )
        return {"board_backgrounds": data or []}

    def _get_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET", f"/members/me/boardBackgrounds/{bg_id}", credentials, query=query
        )
        return {"board_background": data}

    def _update_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        query = _pick(params, "brightness", "tile")
        data = self._request(
            "PUT", f"/members/me/boardBackgrounds/{bg_id}", credentials, query=query
        )
        return {"board_background": data}

    def _delete_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        self._request("DELETE", f"/members/me/boardBackgrounds/{bg_id}", credentials)
        return {"deleted_background_id": str(params["background_id"])}

    def _list_custom_board_backgrounds(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/customBoardBackgrounds", credentials)
        return {"board_backgrounds": data or []}

    def _get_custom_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        data = self._request(
            "GET", f"/members/me/customBoardBackgrounds/{bg_id}", credentials
        )
        return {"board_background": data}

    def _update_custom_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        query = _pick(params, "brightness", "tile")
        data = self._request(
            "PUT",
            f"/members/me/customBoardBackgrounds/{bg_id}",
            credentials,
            query=query,
        )
        return {"board_background": data}

    def _delete_custom_board_background(self, params: dict, credentials: dict) -> dict:
        bg_id = _seg(params, "background_id")
        self._request(
            "DELETE", f"/members/me/customBoardBackgrounds/{bg_id}", credentials
        )
        return {"deleted_background_id": str(params["background_id"])}

    def _list_custom_emoji(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/customEmoji", credentials)
        return {"custom_emoji": data or []}

    def _get_custom_emoji(self, params: dict, credentials: dict) -> dict:
        emoji_id = _seg(params, "emoji_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET", f"/members/me/customEmoji/{emoji_id}", credentials, query=query
        )
        return {"custom_emoji": data}

    def _list_custom_stickers(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/members/me/customStickers", credentials)
        return {"custom_stickers": data or []}

    def _get_custom_sticker(self, params: dict, credentials: dict) -> dict:
        sticker_id = _seg(params, "sticker_id")
        query = _pick(params, "fields")
        data = self._request(
            "GET", f"/members/me/customStickers/{sticker_id}", credentials, query=query
        )
        return {"custom_sticker": data}

    def _delete_custom_sticker(self, params: dict, credentials: dict) -> dict:
        sticker_id = _seg(params, "sticker_id")
        self._request("DELETE", f"/members/me/customStickers/{sticker_id}", credentials)
        return {"deleted_sticker_id": str(params["sticker_id"])}

    # ── Notifications ──────────────────────────────────────────────

    def _get_notification_channel_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._request(
            "GET", "/members/me/notificationChannelSettings", credentials
        )
        return {"channel_settings": data or []}

    def _update_notification_channel_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        channel = _seg(params, "channel")
        blocked = _required(params, "blocked_keys")
        data = self._request(
            "PUT",
            f"/members/me/notificationChannelSettings/{channel}",
            credentials,
            json={"blockedKeys": list(blocked)},
        )
        return {"channel_settings": data}

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params, "filter", "read_filter", "limit", "page", "before", "since"
        )
        data = self._request(
            "GET", "/members/me/notifications", credentials, query=query
        )
        return {"notifications": data or []}

    def _get_notification(self, params: dict, credentials: dict) -> dict:
        notification_id = _seg(params, "notification_id")
        query = _pick(
            params,
            "board",
            "card",
            "list",
            "member",
            ("member_creator", "memberCreator"),
        )
        data = self._request(
            "GET", f"/notifications/{notification_id}", credentials, query=query
        )
        return {"notification": data}

    def _update_notification_read_state(self, params: dict, credentials: dict) -> dict:
        notification_id = _seg(params, "notification_id")
        unread = _required(params, "unread")
        data = self._request(
            "PUT",
            f"/notifications/{notification_id}",
            credentials,
            query={"unread": _api_value(bool(unread))},
        )
        return {"notification": data}

    def _mark_all_notifications_read(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "read", "ids")
        data = self._request(
            "POST", "/notifications/all/read", credentials, query=query
        )
        return {"result": data}

    def _mark_card_notifications_read(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        data = self._request(
            "POST", f"/cards/{card_id}/markAssociatedNotificationsRead", credentials
        )
        return {"result": data}

    # ── Organizations (extended) ───────────────────────────────────

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        query = {"displayName": _required(params, "display_name")}
        query.update(_pick(params, "desc", "name", "website"))
        data = self._request("POST", "/organizations", credentials, query=query)
        return {"organization": data}

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _pick(params, *_ORGANIZATION_UPDATE_FIELDS)
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_organization requires at least one field"
            )
        data = self._request(
            "PUT", f"/organizations/{org_id}", credentials, query=query
        )
        return {"organization": data}

    def _delete_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        self._request("DELETE", f"/organizations/{org_id}", credentials)
        return {"deleted_organization_id": str(params["organization_id"])}

    def _list_organization_boards(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _pick(params, "filter", "fields")
        data = self._request(
            "GET", f"/organizations/{org_id}/boards", credentials, query=query
        )
        return {"boards": _scrub_boards(data)}

    def _list_organization_members(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _pick(params, "filter", "fields")
        data = self._request(
            "GET", f"/organizations/{org_id}/members", credentials, query=query
        )
        return {"members": data or []}

    def _invite_organization_member(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = {
            "email": _required(params, "email"),
            "fullName": _required(params, "full_name"),
        }
        query.update(_pick(params, "type"))
        data = self._request(
            "PUT", f"/organizations/{org_id}/members", credentials, query=query
        )
        return {"organization": data}

    def _update_organization_member(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        member_id = _seg(params, "member_id")
        query = {"type": _required(params, "type")}
        data = self._request(
            "PUT",
            f"/organizations/{org_id}/members/{member_id}",
            credentials,
            query=query,
        )
        return {"organization": data}

    def _remove_organization_member(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        member_id = _seg(params, "member_id")
        self._request(
            "DELETE", f"/organizations/{org_id}/members/{member_id}", credentials
        )
        return {"removed_member_id": str(params["member_id"])}

    def _remove_organization_member_from_all(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        member_id = _seg(params, "member_id")
        self._request(
            "DELETE", f"/organizations/{org_id}/members/{member_id}/all", credentials
        )
        return {"removed_member_id": str(params["member_id"])}

    def _deactivate_organization_member(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        member_id = _seg(params, "member_id")
        deactivated = _required(params, "deactivated")
        data = self._request(
            "PUT",
            f"/organizations/{org_id}/members/{member_id}/deactivated",
            credentials,
            query={"value": _api_value(bool(deactivated))},
        )
        return {"organization": data}

    def _list_organization_memberships(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _pick(params, "filter", "member")
        data = self._request(
            "GET", f"/organizations/{org_id}/memberships", credentials, query=query
        )
        return {"memberships": data or []}

    def _get_organization_membership(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        membership_id = _seg(params, "membership_id")
        query = _pick(params, "member")
        data = self._request(
            "GET",
            f"/organizations/{org_id}/memberships/{membership_id}",
            credentials,
            query=query,
        )
        return {"membership": data}

    def _list_organization_tags(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request("GET", f"/organizations/{org_id}/tags", credentials)
        return {"tags": data or []}

    def _create_organization_tag(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = {"name": _required(params, "name")}
        data = self._request(
            "POST", f"/organizations/{org_id}/tags", credentials, query=query
        )
        return {"tag": data}

    def _delete_organization_tag(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        tag_id = _seg(params, "tag_id")
        self._request("DELETE", f"/organizations/{org_id}/tags/{tag_id}", credentials)
        return {"deleted_tag_id": str(params["tag_id"])}

    def _create_organization_export(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _pick(params, "attachments")
        data = self._request(
            "POST", f"/organizations/{org_id}/exports", credentials, query=query
        )
        return {"export": data}

    def _list_organization_exports(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request("GET", f"/organizations/{org_id}/exports", credentials)
        return {"exports": data or []}

    def _get_organization_plugin_data(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request("GET", f"/organizations/{org_id}/pluginData", credentials)
        return {"plugin_data": data or []}

    def _delete_organization_logo(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request("DELETE", f"/organizations/{org_id}/logo", credentials)
        return {"organization": data}

    def _delete_organization_associated_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request(
            "DELETE", f"/organizations/{org_id}/prefs/associatedDomain", credentials
        )
        return {"organization": data}

    def _delete_organization_invite_restrict(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        data = self._request(
            "DELETE", f"/organizations/{org_id}/prefs/orgInviteRestrict", credentials
        )
        return {"organization": data}

    def _list_organization_new_billable_guests(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        board_id = _seg(params, "board_id")
        data = self._request(
            "GET",
            f"/organizations/{org_id}/newBillableGuests/{board_id}",
            credentials,
        )
        return {"members": data or []}

    # ── Webhooks (extended) ────────────────────────────────────────

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        data = self._request("GET", f"/webhooks/{webhook_id}", credentials)
        return {"webhook": data}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        query = _pick(
            params,
            "description",
            "callbackURL",
            "idModel",
            "active",
        )
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "update_webhook requires at least one field"
            )
        data = self._request("PUT", f"/webhooks/{webhook_id}", credentials, query=query)
        return {"webhook": data}

    # ── Labels (extended) ──────────────────────────────────────────

    def _get_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        query = _pick(params, "fields")
        data = self._request("GET", f"/labels/{label_id}", credentials, query=query)
        return {"label": data}

    def _dismiss_one_time_message(self, params: dict, credentials: dict) -> dict:
        query = {"value": _required(params, "message")}
        data = self._request(
            "POST", "/members/me/oneTimeMessagesDismissed", credentials, query=query
        )
        return {"one_time_messages_dismissed": data or []}


# ---- Module helpers ---------------------------------------------------------


def _api_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return value


def _pick(params: dict, *fields) -> dict:
    """Copy present params into a query. A field is ``name`` or a
    ``(param_name, api_name)`` pair."""
    out: dict = {}
    for field in fields:
        src, dst = field if isinstance(field, tuple) else (field, field)
        if params.get(src) is not None:
            out[dst] = _api_value(params[src])
    return out


_BOARD_SECRET_KEYS = ("calendarKey", "emailKey", "fullEmail")


def _scrub_board(board):
    # calendarKey, emailKey, fullEmail: bearer secrets for the calendar feed and email-in.
    board = scrub.drop(board, _BOARD_SECRET_KEYS)
    if isinstance(board, dict) and isinstance(board.get("myPrefs"), dict):
        board = {**board, "myPrefs": scrub.drop(board["myPrefs"], _BOARD_SECRET_KEYS)}
    return board


def _scrub_boards(boards):
    return [_scrub_board(b) for b in boards or []]


def _member_seg(params: dict) -> str:
    return _encode_seg(params.get("member_id") or "me", "member_id")


_CUSTOM_FIELD_VALUE_KEYS = ("text", "number", "checked", "date")


def _custom_field_option(option: dict) -> dict:
    body: dict = {"value": {"text": _required(option, "text")}}
    if option.get("color") is not None:
        body["color"] = option["color"]
    if option.get("pos") is not None:
        body["pos"] = option["pos"]
    return body


def _custom_field_value(params: dict) -> dict:
    """Build a card custom field item body: one typed value, a list option,
    or ``clear`` to remove the value."""
    if params.get("clear"):
        return {"value": "", "idValue": ""}
    if params.get("option_id"):
        return {"idValue": str(params["option_id"])}
    present = [k for k in _CUSTOM_FIELD_VALUE_KEYS if params.get(k) is not None]
    if len(present) != 1:
        raise ExecutionError(
            BAD_REQUEST,
            "provide exactly one of text, number, checked, date, option_id or clear",
        )
    key = present[0]
    value = params[key]
    if key == "checked":
        value = "true" if value else "false"
    elif key == "number":
        value = str(value)
    return {"value": {key: value}}


def _sticker_placement(params: dict) -> dict:
    return {
        "top": _required(params, "top"),
        "left": _required(params, "left"),
        "zIndex": _required(params, "z_index"),
        **_pick(params, "rotate"),
    }


def _required(params: dict, name: str):
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    """Required path segment, percent-encoded so it can't escape its slot."""
    return _encode_seg(_required(params, name), name)


def _encode_seg(value, name: str) -> str:
    text = str(value).strip()
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {text!r}")
    return quote(text, safe="")


def _token_seg(credentials: dict) -> str:
    token = credentials.get("token")
    if not token:
        raise ExecutionError(
            INVALID_TOKEN, "api_key and token credentials are required"
        )
    return _encode_seg(token, "token")
