"""Trello connector capability declarations."""


def _board_id_prop():
    return {
        "type": "string",
        "description": "Trello board ID",
        "x-enum-from": "trello.list_boards",
        "x-enum-value-path": "$.boards[*].id",
        "x-enum-label-path": "$.boards[*].name",
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "Trello list ID (per-board)",
        "x-enum-from": "trello.list_lists",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
        "x-enum-depends-on": ["board_id"],
    }


def _member_id_prop():
    return {
        "type": "string",
        "description": "Trello member ID (per-board)",
        "x-enum-from": "trello.list_members",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.members[*].id",
        "x-enum-label-path": "$.members[*].fullName",
        "x-enum-depends-on": ["board_id"],
    }


def _label_id_prop():
    return {
        "type": "string",
        "description": "Trello board label ID (per-board)",
        "x-enum-from": "trello.list_board_labels",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.labels[*].id",
        "x-enum-label-path": "$.labels[*].name",
        "x-enum-depends-on": ["board_id"],
    }


def _organization_id_prop():
    return {
        "type": "string",
        "description": "Trello organization (workspace) ID",
        "x-enum-from": "trello.list_organizations",
        "x-enum-value-path": "$.organizations[*].id",
        "x-enum-label-path": "$.organizations[*].displayName",
    }


def _reaction_id_prop():
    return {
        "type": "string",
        "description": "Reaction ID from trello.list_action_reactions",
        "x-enum-from": "trello.list_action_reactions",
        "x-enum-from-args": {"action_id": "$param:action_id"},
        "x-enum-value-path": "$.reactions[*].id",
        "x-enum-label-path": "$.reactions[*].emoji.name",
        "x-enum-depends-on": ["action_id"],
    }


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _int(description: str, minimum: int = None, maximum: int = None) -> dict:
    prop = {"type": "integer", "description": description}
    if minimum is not None:
        prop["minimum"] = minimum
    if maximum is not None:
        prop["maximum"] = maximum
    return prop


def _enum(values: list, description: str, default: str = None) -> dict:
    prop = {"type": "string", "enum": values, "description": description}
    if default is not None:
        prop["default"] = default
    return prop


def _str_list(description: str, items: dict = None) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": items or {"type": "string"},
    }


def _board_ref():
    return {**_board_id_prop(), "description": "Board ID from trello.list_boards"}


def _organization_ref():
    return {
        **_organization_id_prop(),
        "description": "Workspace ID from trello.list_organizations",
    }


def _card_ref():
    return _str("Card ID from trello.list_cards or trello.get_card")


def _list_ref():
    return _str("List ID from trello.list_lists")


def _board_member_ref():
    return {**_member_id_prop(), "description": "Member ID from trello.list_members"}


def _member_ref():
    return _str("Member ID or username; defaults to me (the token owner)")


def _action_ref():
    return _str("Action ID from a list_*_actions capability")


def _checklist_ref():
    return _str("Checklist ID from trello.list_card_checklists")


def _pos():
    return _str("Position: top, bottom, or a positive number")


def _fields():
    return _str("Comma-separated field names to return; omit for defaults")


def _action_paging() -> dict:
    return {
        "filter": _str("Comma-separated action types, e.g. commentCard,updateCard"),
        "limit": _int("Max actions to return (1 to 1000)", 1, 1000),
        "before": _str("Only actions before this action ID or ISO 8601 date"),
        "since": _str("Only actions after this action ID or ISO 8601 date"),
        "page": _int("Page number for offset paging, starting at 0", 0),
    }


def _cap(
    name: str,
    description: str,
    properties: dict = None,
    required: list = None,
    scope: str = "read",
    destructive: bool = None,
) -> dict:
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"trello.{name}",
        "provider": "trello",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive if destructive is not None else scope != "read":
        cap["destructive"] = True
    return cap


_LABEL_COLORS = [
    "green",
    "yellow",
    "orange",
    "red",
    "purple",
    "blue",
    "sky",
    "lime",
    "pink",
    "black",
]


def _custom_field_id_prop():
    return {
        "type": "string",
        "description": "Custom field ID from trello.list_board_custom_fields",
        "x-enum-from": "trello.list_board_custom_fields",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.custom_fields[*].id",
        "x-enum-label-path": "$.custom_fields[*].name",
        "x-enum-depends-on": ["board_id"],
    }


def _custom_field_option_id_prop():
    return {
        "type": "string",
        "description": "Option ID from trello.list_custom_field_options",
        "x-enum-from": "trello.list_custom_field_options",
        "x-enum-from-args": {"custom_field_id": "$param:custom_field_id"},
        "x-enum-value-path": "$.options[*].id",
        "x-enum-label-path": "$.options[*].value.text",
        "x-enum-depends-on": ["custom_field_id"],
    }


def _custom_field_value_props() -> dict:
    return {
        "text": _str("Value for a text field"),
        "number": {"type": "number", "description": "Value for a number field"},
        "checked": _bool("Value for a checkbox field"),
        "date": _str("Value for a date field, ISO 8601", format="date-time"),
        "option_id": _str(
            "Choice ID for a list field from trello.list_custom_field_options"
        ),
        "clear": _bool("Remove the value instead of setting one"),
    }


def _card_location_props() -> dict:
    return {
        "address": _str("Street address for the card location"),
        "location_name": _str("Place name for the card location"),
        "coordinates": _str(
            "Latitude,longitude for the card location, e.g. 40.7,-74.0"
        ),
    }


def _sticker_id_prop():
    return {
        "type": "string",
        "description": "Sticker ID from trello.list_card_stickers",
        "x-enum-from": "trello.list_card_stickers",
        "x-enum-from-args": {"card_id": "$param:card_id"},
        "x-enum-value-path": "$.stickers[*].id",
        "x-enum-label-path": "$.stickers[*].image",
        "x-enum-depends-on": ["card_id"],
    }


def _sticker_placement_props() -> dict:
    return {
        "top": {
            "type": "number",
            "description": "Distance from the top edge in percent (-60 to 100)",
        },
        "left": {
            "type": "number",
            "description": "Distance from the left edge in percent (-60 to 100)",
        },
        "z_index": _int("Stacking order; higher sits on top"),
        "rotate": {"type": "number", "description": "Rotation in degrees (0 to 360)"},
    }


_BOARD_MEMBER_TYPES = ["admin", "normal", "observer"]
_SHARING_LEVELS = ["disabled", "members", "observers", "org", "public"]
_BLOCKED_NOTIFICATION_KEYS = [
    "notification_comment_card",
    "notification_added_a_due_date",
    "notification_changed_due_date",
    "notification_card_due_soon",
    "notification_removed_from_card",
    "notification_added_attachment_to_card",
    "notification_created_card",
    "notification_moved_card",
    "notification_archived_card",
    "notification_unarchived_card",
]


def _board_membership_id_prop():
    return {
        "type": "string",
        "description": "Membership ID from trello.list_board_memberships",
        "x-enum-from": "trello.list_board_memberships",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.memberships[*].id",
        "x-enum-label-path": "$.memberships[*].idMember",
        "x-enum-depends-on": ["board_id"],
    }


def _board_pref_props() -> dict:
    return {
        "permission_level": _enum(
            ["org", "private", "public"], "Who can see the board"
        ),
        "voting": _enum(_SHARING_LEVELS, "Who can vote on cards"),
        "comments": _enum(_SHARING_LEVELS, "Who can comment on cards"),
        "invitations": _enum(["admins", "members"], "Who can invite people"),
        "self_join": _bool("Let workspace members join the board themselves"),
        "card_covers": _bool("Show card cover images"),
        "background": _str(
            "Color (blue, orange, green, red, purple, pink, lime, sky, grey) or background ID"
        ),
        "card_aging": _enum(["pirate", "regular"], "Card aging style"),
    }


def _from_list(cap: str, key: str, label: str, description: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": f"trello.{cap}",
        "x-enum-value-path": f"$.{key}[*].id",
        "x-enum-label-path": f"$.{key}[*].{label}",
    }


def _board_star_id_prop():
    return _from_list(
        "list_my_board_stars",
        "board_stars",
        "idBoard",
        "Board star ID from trello.list_my_board_stars",
    )


def _saved_search_id_prop():
    return _from_list(
        "list_saved_searches",
        "saved_searches",
        "name",
        "Saved search ID from trello.list_saved_searches",
    )


def _notification_id_prop():
    return _from_list(
        "list_notifications",
        "notifications",
        "type",
        "Notification ID from trello.list_notifications",
    )


def _background_ref():
    return _str("Background ID from trello.list_board_backgrounds")


def _custom_background_ref():
    return _str("Background ID from trello.list_custom_board_backgrounds")


def _custom_sticker_ref():
    return _str("Sticker ID from trello.list_custom_stickers")


def _background_style_props() -> dict:
    return {
        "brightness": _enum(["dark", "light", "unknown"], "Background brightness"),
        "tile": _bool("Tile the background image"),
    }


_BOARD_VISIBILITY_RESTRICT = ["admin", "none", "org"]


def _org_member_id_prop():
    return {
        "type": "string",
        "description": "Member ID from trello.list_organization_members",
        "x-enum-from": "trello.list_organization_members",
        "x-enum-from-args": {"organization_id": "$param:organization_id"},
        "x-enum-value-path": "$.members[*].id",
        "x-enum-label-path": "$.members[*].fullName",
        "x-enum-depends-on": ["organization_id"],
    }


def _org_tag_id_prop():
    return {
        "type": "string",
        "description": "Collection ID from trello.list_organization_tags",
        "x-enum-from": "trello.list_organization_tags",
        "x-enum-from-args": {"organization_id": "$param:organization_id"},
        "x-enum-value-path": "$.tags[*].id",
        "x-enum-label-path": "$.tags[*].name",
        "x-enum-depends-on": ["organization_id"],
    }


def _webhook_id_prop():
    return _from_list(
        "list_webhooks",
        "webhooks",
        "description",
        "Webhook ID from trello.list_webhooks",
    )


_SCOPE_OPTIONS = [
    {
        "scope": "read",
        "label": "Read boards, lists, cards, members, labels, checklists, attachments, organizations",
        "capabilities": [
            "trello.get_me",
            "trello.list_boards",
            "trello.get_board",
            "trello.list_lists",
            "trello.get_list",
            "trello.list_cards",
            "trello.get_card",
            "trello.list_card_actions",
            "trello.list_card_attachments",
            "trello.list_card_checklists",
            "trello.list_members",
            "trello.get_member",
            "trello.list_board_labels",
            "trello.list_organizations",
            "trello.get_organization",
            "trello.list_webhooks",
        ],
        "default": True,
    },
    {
        "scope": "write",
        "label": "Create, modify and delete boards, lists, cards, comments, labels, checklists, attachments, webhooks; manage board and workspace members, workspace settings and board key rotation",
        "capabilities": [
            "trello.create_board",
            "trello.update_board",
            "trello.delete_board",
            "trello.create_list",
            "trello.update_list",
            "trello.archive_all_cards_in_list",
            "trello.move_all_cards_in_list",
            "trello.create_card",
            "trello.update_card",
            "trello.delete_card",
            "trello.archive_card",
            "trello.move_card",
            "trello.add_member_to_card",
            "trello.remove_member_from_card",
            "trello.add_label_to_card",
            "trello.remove_label_from_card",
            "trello.create_board_label",
            "trello.update_board_label",
            "trello.delete_board_label",
            "trello.add_comment",
            "trello.update_comment",
            "trello.delete_comment",
            "trello.create_checklist",
            "trello.delete_checklist",
            "trello.create_checklist_item",
            "trello.update_checklist_item",
            "trello.delete_checklist_item",
            "trello.create_card_attachment",
            "trello.delete_card_attachment",
            "trello.create_webhook",
            "trello.delete_webhook",
        ],
        "default": False,
    },
    {
        "scope": "account",
        "label": "Manage your account: profile, board stars, saved searches, backgrounds, stickers, notifications",
        "capabilities": [],
        "default": False,
    },
]


CAPABILITIES = [
    # ---- Self / Boards -----------------------------------------------------
    {
        "capability_id": "trello.get_me",
        "provider": "trello",
        "description": "Return the authenticated member (verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "trello.list_boards",
        "provider": "trello",
        "description": "List boards (filter: all/closed/members/open/organization/public/starred)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": [
                        "all",
                        "closed",
                        "members",
                        "open",
                        "organization",
                        "public",
                        "starred",
                    ],
                    "default": "open",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.get_board",
        "provider": "trello",
        "description": "Get board detail incl. open lists",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_board",
        "provider": "trello",
        "description": "Create a board, optionally in a workspace or copied from another board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "desc": {"type": "string"},
                "id_organization": _organization_id_prop(),
                "default_lists": {"type": "boolean"},
                "default_labels": {"type": "boolean"},
                "id_board_source": _str("Board ID to copy from trello.list_boards"),
                "keep_from_source": _enum(
                    ["cards", "none"], "Keep cards when copying a source board"
                ),
                "power_ups": _enum(
                    ["all", "calendar", "cardAging", "recap", "voting"],
                    "Built-in Power-Up to enable",
                ),
                **_board_pref_props(),
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_board",
        "provider": "trello",
        "description": "Update board fields (rename, close, prefs)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "name": {"type": "string"},
                "desc": {"type": "string"},
                "closed": {"type": "boolean"},
                "id_organization": _organization_id_prop(),
                "subscribed": _bool("Subscribe the token owner to board notifications"),
                **_board_pref_props(),
                "hide_votes": _bool("Hide who voted until you vote"),
                "calendar_feed_enabled": _bool("Enable the board calendar feed"),
            },
            "required": ["board_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_board",
        "provider": "trello",
        "description": "Delete a board (permanent)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
            },
            "required": ["board_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Lists -------------------------------------------------------------
    {
        "capability_id": "trello.list_lists",
        "provider": "trello",
        "description": "List lists (columns) on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "filter": {
                    "type": "string",
                    "enum": ["all", "closed", "none", "open"],
                    "default": "open",
                },
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.get_list",
        "provider": "trello",
        "description": "List detail",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": {"type": "string"}},
            "required": ["list_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_list",
        "provider": "trello",
        "description": "Create a list on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "name": {"type": "string"},
                "pos": {"type": "string"},
                "id_list_source": _str(
                    "List ID to copy cards from, via trello.list_lists"
                ),
            },
            "required": ["board_id", "name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_list",
        "provider": "trello",
        "description": "Update list (rename, archive via closed, move)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {"type": "string"},
                "name": {"type": "string"},
                "closed": {"type": "boolean"},
                "pos": {"type": "string"},
                "id_board": _board_id_prop(),
                "subscribed": _bool("Subscribe the token owner to list notifications"),
            },
            "required": ["list_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.archive_all_cards_in_list",
        "provider": "trello",
        "description": "Archive every card in a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {"type": "string"},
            },
            "required": ["list_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.move_all_cards_in_list",
        "provider": "trello",
        "description": "Move all cards in a list to another list/board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {"type": "string"},
                "id_board": _board_id_prop(),
                "id_list": {"type": "string"},
            },
            "required": ["list_id", "id_board", "id_list"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Cards -------------------------------------------------------------
    {
        "capability_id": "trello.list_cards",
        "provider": "trello",
        "description": (
            "List cards on a board OR in a single list. Provide either "
            "board_id (returns all cards on the board) or list_id (returns "
            "cards in that list)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "list_id": _list_id_prop(),
                "filter": {
                    "type": "string",
                    "enum": ["all", "closed", "none", "open", "visible"],
                    "default": "open",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.get_card",
        "provider": "trello",
        "description": "Get detailed information about a card including members and checklists",
        "parameter_schema": {
            "type": "object",
            "properties": {"card_id": {"type": "string"}},
            "required": ["card_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.list_card_actions",
        "provider": "trello",
        "description": "List actions (comments, moves) on a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "filter": {"type": "string"},
                "limit": _int("Max actions to return (1 to 1000)", 1, 1000),
                "before": _str("Only actions before this action ID or ISO 8601 date"),
                "since": _str("Only actions after this action ID or ISO 8601 date"),
                "page": _int("Page number for offset paging, starting at 0", 0),
            },
            "required": ["card_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.list_card_attachments",
        "provider": "trello",
        "description": "List attachments on a card",
        "parameter_schema": {
            "type": "object",
            "properties": {"card_id": {"type": "string"}},
            "required": ["card_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_card",
        "provider": "trello",
        "description": "Create a new card in a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "list_id": _list_id_prop(),
                "name": {"type": "string"},
                "desc": {"type": "string"},
                "pos": {"type": "string"},
                "due": {"type": "string", "format": "date-time"},
                "id_members": {"type": "array", "items": _member_id_prop()},
                "id_labels": {"type": "array", "items": _label_id_prop()},
                "urlSource": {"type": "string"},
                "fileSource": {"type": "string"},
                "start": _str("Start date, ISO 8601", format="date-time"),
                "due_complete": _bool("Mark the due date complete"),
                "id_card_source": _str("Card ID to copy from trello.list_cards"),
                "keep_from_source": _str(
                    "What to copy from the source card: all, or a list like checklists,labels"
                ),
                **_card_location_props(),
            },
            "required": ["list_id", "name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_card",
        "provider": "trello",
        "description": "Update fields on an existing card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "card_id": {"type": "string"},
                "name": {"type": "string"},
                "desc": {"type": "string"},
                "closed": {"type": "boolean"},
                "list_id": _list_id_prop(),
                "idBoard": _board_id_prop(),
                "due": {"type": "string", "format": "date-time"},
                "due_complete": {"type": "boolean"},
                "pos": {"type": "string"},
                "id_members": {"type": "array", "items": _member_id_prop()},
                "id_labels": {"type": "array", "items": _label_id_prop()},
                "start": _str("Start date, ISO 8601", format="date-time"),
                "subscribed": _bool("Subscribe the token owner to card notifications"),
                "id_attachment_cover": _str(
                    "Image attachment ID from trello.list_card_attachments to use as cover"
                ),
                **_card_location_props(),
            },
            "required": ["card_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_card",
        "provider": "trello",
        "description": "Permanently delete a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
            },
            "required": ["card_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.archive_card",
        "provider": "trello",
        "description": "Archive a card (sets closed=true)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
            },
            "required": ["card_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.move_card",
        "provider": "trello",
        "description": "Move card to another list (and optionally board)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "list_id": _list_id_prop(),
                "id_board": _board_id_prop(),
                "pos": {"type": "string"},
            },
            "required": ["card_id", "list_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.add_member_to_card",
        "provider": "trello",
        "description": "Assign a member to a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "member_id": {"type": "string"},
            },
            "required": ["card_id", "member_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.remove_member_from_card",
        "provider": "trello",
        "description": "Unassign a member from a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "member_id": {"type": "string"},
            },
            "required": ["card_id", "member_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.add_label_to_card",
        "provider": "trello",
        "description": "Attach a label to a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "label_id": {"type": "string"},
            },
            "required": ["card_id", "label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.remove_label_from_card",
        "provider": "trello",
        "description": "Detach a label from a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "label_id": {"type": "string"},
            },
            "required": ["card_id", "label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Members / Labels --------------------------------------------------
    {
        "capability_id": "trello.list_members",
        "provider": "trello",
        "description": "List members of a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "filter": {"type": "string"},
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.get_member",
        "provider": "trello",
        "description": "Get a member profile",
        "parameter_schema": {
            "type": "object",
            "properties": {"member_id_or_username": {"type": "string"}},
            "required": ["member_id_or_username"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.list_board_labels",
        "provider": "trello",
        "description": "Labels defined on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_board_label",
        "provider": "trello",
        "description": "Create a label on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "name": {"type": "string"},
                "color": {"type": "string"},
            },
            "required": ["board_id", "name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_board_label",
        "provider": "trello",
        "description": "Rename/recolor a board label",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label_id": {"type": "string"},
                "name": {"type": "string"},
                "color": {"type": "string"},
            },
            "required": ["label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_board_label",
        "provider": "trello",
        "description": "Delete a board label",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label_id": {"type": "string"},
            },
            "required": ["label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Comments ----------------------------------------------------------
    {
        "capability_id": "trello.add_comment",
        "provider": "trello",
        "description": "Add comment (Markdown)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": ["card_id", "text"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_comment",
        "provider": "trello",
        "description": "Edit a card comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "action_id": {"type": "string"},
                "text": {"type": "string"},
            },
            "required": ["card_id", "action_id", "text"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_comment",
        "provider": "trello",
        "description": "Delete a card comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "action_id": {"type": "string"},
            },
            "required": ["card_id", "action_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Checklists --------------------------------------------------------
    {
        "capability_id": "trello.list_card_checklists",
        "provider": "trello",
        "description": "List checklists on a card",
        "parameter_schema": {
            "type": "object",
            "properties": {"card_id": {"type": "string"}},
            "required": ["card_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_checklist",
        "provider": "trello",
        "description": "Add a checklist to a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "name": {"type": "string"},
                "pos": {"type": "string"},
                "idChecklistSource": {"type": "string"},
            },
            "required": ["card_id", "name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_checklist",
        "provider": "trello",
        "description": "Delete a checklist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
            },
            "required": ["checklist_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.create_checklist_item",
        "provider": "trello",
        "description": "Add an item to a checklist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
                "name": {"type": "string"},
                "pos": {"type": "string"},
                "checked": {"type": "boolean"},
                "due": {"type": "string"},
                "due_reminder": _int("Minutes before due to send a reminder", -1),
                "idMember": {"type": "string"},
            },
            "required": ["checklist_id", "name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.update_checklist_item",
        "provider": "trello",
        "description": "Update or check an item (sets state to complete/incomplete)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "checklist_item_id": {"type": "string"},
                "name": {"type": "string"},
                "state": {"type": "string", "enum": ["complete", "incomplete"]},
                "pos": {"type": "string"},
                "due": {"type": "string"},
                "due_reminder": _int("Minutes before due to send a reminder", -1),
                "idMember": {"type": "string"},
                "id_checklist": _str(
                    "Move the item to this checklist ID on the same card"
                ),
            },
            "required": ["card_id", "checklist_item_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_checklist_item",
        "provider": "trello",
        "description": "Delete a checklist item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "checklist_item_id": {"type": "string"},
            },
            "required": ["card_id", "checklist_item_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Attachments -------------------------------------------------------
    {
        "capability_id": "trello.create_card_attachment",
        "provider": "trello",
        "description": "Upload or link an attachment on a card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "name": {"type": "string"},
                "url": {"type": "string"},
                "file": {"type": "string"},
                "mimeType": {"type": "string"},
                "setCover": {"type": "boolean"},
            },
            "required": ["card_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_card_attachment",
        "provider": "trello",
        "description": "Delete a card attachment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "string"},
                "attachment_id": {"type": "string"},
            },
            "required": ["card_id", "attachment_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Organizations -----------------------------------------------------
    {
        "capability_id": "trello.list_organizations",
        "provider": "trello",
        "description": "List organizations (workspaces) for the member",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.get_organization",
        "provider": "trello",
        "description": "Workspace detail",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_id": _organization_id_prop()},
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    # ---- Webhooks ----------------------------------------------------------
    {
        "capability_id": "trello.list_webhooks",
        "provider": "trello",
        "description": "List webhooks owned by the token",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "trello.create_webhook",
        "provider": "trello",
        "description": "Subscribe a webhook to a model (board/card/list)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idModel": {"type": "string"},
                "callbackURL": {"type": "string"},
                "description": {"type": "string"},
                "active": {"type": "boolean"},
            },
            "required": ["idModel", "callbackURL"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "trello.delete_webhook",
        "provider": "trello",
        "description": "Unsubscribe a webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": {"type": "string"},
            },
            "required": ["webhook_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # ---- Search ------------------------------------------------------------
    _cap(
        "search",
        "Search cards, boards, members, workspaces and actions",
        {
            "query": _str(
                "Search text; supports Trello operators like @me or due:week"
            ),
            "model_types": _str_list(
                "Object types to search; omit for all",
                {
                    "type": "string",
                    "enum": ["actions", "boards", "cards", "members", "organizations"],
                },
            ),
            "id_boards": _str_list("Limit to these board IDs", _board_ref()),
            "id_organizations": _str_list(
                "Limit to these workspace IDs", _organization_ref()
            ),
            "id_cards": _str_list("Limit to these card IDs"),
            "cards_limit": _int("Max cards to return (1 to 1000)", 1, 1000),
            "cards_page": _int("Card results page, starting at 0", 0, 100),
            "boards_limit": _int("Max boards to return (1 to 1000)", 1, 1000),
            "members_limit": _int("Max members to return (1 to 1000)", 1, 1000),
            "organizations_limit": _int(
                "Max workspaces to return (1 to 1000)", 1, 1000
            ),
            "partial": _bool("Match words by prefix as you type"),
        },
        ["query"],
    ),
    _cap(
        "search_members",
        "Search Trello members by name, username or email",
        {
            "query": _str("Search text matched against name, username and email"),
            "limit": _int("Max members to return (1 to 20)", 1, 20),
            "board_id": _board_ref(),
            "organization_id": _organization_ref(),
            "only_org_members": _bool("Only return members of the given workspace"),
        },
        ["query"],
    ),
    # ---- Emoji -------------------------------------------------------------
    _cap(
        "list_emoji",
        "List the emoji Trello supports for reactions",
        {
            "locale": _str(
                "Locale for emoji names, e.g. en or fr; defaults to the member locale"
            ),
            "spritesheets": _bool("Include spritesheet URLs in the response"),
        },
    ),
    # ---- Actions -----------------------------------------------------------
    _cap(
        "get_action",
        "Get a single action (comment, move, update) by ID",
        {
            "action_id": _action_ref(),
            "display": _bool("Include the display rendering of the action"),
            "entities": _bool("Include the entities referenced by the action"),
            "fields": _fields(),
            "member": _bool("Include the member the action targets"),
            "member_creator": _bool("Include the member who performed the action"),
        },
        ["action_id"],
    ),
    _cap(
        "list_board_actions",
        "List the activity feed of a board",
        {"board_id": _board_ref(), **_action_paging()},
        ["board_id"],
    ),
    _cap(
        "list_list_actions",
        "List the activity feed of a list",
        {"board_id": _board_ref(), "list_id": _list_id_prop(), **_action_paging()},
        ["list_id"],
    ),
    _cap(
        "list_member_actions",
        "List actions performed by a member",
        {"member_id": _member_ref(), **_action_paging()},
    ),
    _cap(
        "list_organization_actions",
        "List the activity feed of a workspace",
        {"organization_id": _organization_ref(), **_action_paging()},
        ["organization_id"],
    ),
    # ---- Reactions ---------------------------------------------------------
    _cap(
        "list_action_reactions",
        "List emoji reactions on a comment action",
        {
            "action_id": _action_ref(),
            "member": _bool("Include the member who reacted"),
            "emoji": _bool("Include emoji details"),
        },
        ["action_id"],
    ),
    _cap(
        "get_action_reaction",
        "Get one emoji reaction on a comment action",
        {
            "action_id": _action_ref(),
            "reaction_id": _reaction_id_prop(),
            "member": _bool("Include the member who reacted"),
            "emoji": _bool("Include emoji details"),
        },
        ["action_id", "reaction_id"],
    ),
    _cap(
        "add_action_reaction",
        "React to a comment with an emoji",
        {
            "action_id": _action_ref(),
            "short_name": _str(
                "Emoji short name from trello.list_emoji, e.g. thumbsup"
            ),
            "unified": _str(
                "Emoji unified code point from trello.list_emoji, e.g. 1F44D"
            ),
            "native": _str("The emoji character itself"),
            "skin_variation": _str("Skin tone code point from trello.list_emoji"),
        },
        ["action_id"],
        scope="write",
    ),
    _cap(
        "delete_action_reaction",
        "Remove an emoji reaction from a comment",
        {"action_id": _action_ref(), "reaction_id": _reaction_id_prop()},
        ["action_id", "reaction_id"],
        scope="write",
    ),
    _cap(
        "get_action_reactions_summary",
        "Summarize emoji reaction counts on a comment",
        {"action_id": _action_ref()},
        ["action_id"],
    ),
    # ---- Custom Fields -----------------------------------------------------
    _cap(
        "list_board_custom_fields",
        "List custom field definitions on a board",
        {"board_id": _board_ref()},
        ["board_id"],
    ),
    _cap(
        "get_custom_field",
        "Get a custom field definition",
        {"board_id": _board_ref(), "custom_field_id": _custom_field_id_prop()},
        ["custom_field_id"],
    ),
    _cap(
        "create_custom_field",
        "Create a custom field on a board (needs the Custom Fields Power-Up)",
        {
            "board_id": _board_ref(),
            "name": _str("Name shown on cards"),
            "type": _enum(
                ["checkbox", "list", "number", "text", "date"], "Kind of value stored"
            ),
            "pos": _pos(),
            "display_card_front": _bool("Show the value on the front of cards"),
            "options": {
                "type": "array",
                "description": "Dropdown choices; only for the list type",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": _str("Option label"),
                        "color": _enum(_LABEL_COLORS, "Option color"),
                        "pos": _pos(),
                    },
                    "required": ["text"],
                },
            },
        },
        ["board_id", "name", "type"],
        scope="write",
    ),
    _cap(
        "update_custom_field",
        "Rename, reorder or toggle card-front display of a custom field",
        {
            "board_id": _board_ref(),
            "custom_field_id": _custom_field_id_prop(),
            "name": _str("New name"),
            "pos": _pos(),
            "display_card_front": _bool("Show the value on the front of cards"),
        },
        ["custom_field_id"],
        scope="write",
    ),
    _cap(
        "delete_custom_field",
        "Delete a custom field and its values on every card",
        {"board_id": _board_ref(), "custom_field_id": _custom_field_id_prop()},
        ["custom_field_id"],
        scope="write",
    ),
    _cap(
        "list_custom_field_options",
        "List the choices of a dropdown custom field",
        {"board_id": _board_ref(), "custom_field_id": _custom_field_id_prop()},
        ["custom_field_id"],
    ),
    _cap(
        "get_custom_field_option",
        "Get one choice of a dropdown custom field",
        {
            "board_id": _board_ref(),
            "custom_field_id": _custom_field_id_prop(),
            "option_id": _custom_field_option_id_prop(),
        },
        ["custom_field_id", "option_id"],
    ),
    _cap(
        "add_custom_field_option",
        "Add a choice to a dropdown custom field",
        {
            "board_id": _board_ref(),
            "custom_field_id": _custom_field_id_prop(),
            "text": _str("Option label"),
            "color": _enum(_LABEL_COLORS, "Option color"),
            "pos": _pos(),
        },
        ["custom_field_id", "text"],
        scope="write",
    ),
    _cap(
        "delete_custom_field_option",
        "Remove a choice from a dropdown custom field",
        {
            "board_id": _board_ref(),
            "custom_field_id": _custom_field_id_prop(),
            "option_id": _custom_field_option_id_prop(),
        },
        ["custom_field_id", "option_id"],
        scope="write",
    ),
    _cap(
        "list_card_custom_field_items",
        "List custom field values set on a card",
        {"card_id": _card_ref()},
        ["card_id"],
    ),
    _cap(
        "set_card_custom_field",
        "Set or clear one custom field value on a card",
        {
            "board_id": _board_ref(),
            "card_id": _card_ref(),
            "custom_field_id": _custom_field_id_prop(),
            **_custom_field_value_props(),
        },
        ["card_id", "custom_field_id"],
        scope="write",
    ),
    _cap(
        "set_card_custom_fields",
        "Set several custom field values on a card in one call",
        {
            "card_id": _card_ref(),
            "items": {
                "type": "array",
                "description": "One entry per field; each sets one value or clears it",
                "items": {
                    "type": "object",
                    "properties": {
                        "custom_field_id": _str(
                            "Custom field ID from trello.list_board_custom_fields"
                        ),
                        **_custom_field_value_props(),
                    },
                    "required": ["custom_field_id"],
                },
            },
        },
        ["card_id", "items"],
        scope="write",
    ),
    # ---- Checklists (extended) ---------------------------------------------
    _cap(
        "get_checklist",
        "Get a checklist with its items",
        {
            "checklist_id": _checklist_ref(),
            "check_items": _enum(["all", "none"], "Include checklist items", "all"),
            "fields": _fields(),
        },
        ["checklist_id"],
    ),
    _cap(
        "update_checklist",
        "Rename or reorder a checklist",
        {
            "checklist_id": _checklist_ref(),
            "name": _str("New checklist name"),
            "pos": _pos(),
        },
        ["checklist_id"],
        scope="write",
    ),
    _cap(
        "list_board_checklists",
        "List every checklist on a board",
        {"board_id": _board_ref()},
        ["board_id"],
    ),
    _cap(
        "list_checklist_items",
        "List the items of a checklist",
        {
            "checklist_id": _checklist_ref(),
            "filter": _enum(["all", "none"], "Which items to return", "all"),
            "fields": _fields(),
        },
        ["checklist_id"],
    ),
    _cap(
        "get_checklist_item",
        "Get one item of a checklist",
        {
            "checklist_id": _checklist_ref(),
            "checklist_item_id": _str(
                "Checklist item ID from trello.list_checklist_items"
            ),
            "fields": _fields(),
        },
        ["checklist_id", "checklist_item_id"],
    ),
    _cap(
        "list_card_check_item_states",
        "List completed checklist items on a card",
        {"card_id": _card_ref()},
        ["card_id"],
    ),
    # ---- Cards (extended) --------------------------------------------------
    _cap(
        "list_card_members",
        "List members assigned to a card",
        {"card_id": _card_ref(), "fields": _fields()},
        ["card_id"],
    ),
    _cap(
        "get_card_attachment",
        "Get one attachment on a card",
        {
            "card_id": _card_ref(),
            "attachment_id": _str("Attachment ID from trello.list_card_attachments"),
            "fields": _fields(),
        },
        ["card_id", "attachment_id"],
    ),
    _cap(
        "list_card_stickers",
        "List stickers placed on a card",
        {"card_id": _card_ref()},
        ["card_id"],
    ),
    _cap(
        "get_card_sticker",
        "Get one sticker on a card",
        {"card_id": _card_ref(), "sticker_id": _sticker_id_prop()},
        ["card_id", "sticker_id"],
    ),
    _cap(
        "add_card_sticker",
        "Place a sticker on a card",
        {
            "card_id": _card_ref(),
            "image": _str("Sticker name such as taco-cool, or a custom sticker ID"),
            **_sticker_placement_props(),
        },
        ["card_id", "image", "top", "left", "z_index"],
        scope="write",
    ),
    _cap(
        "update_card_sticker",
        "Move, layer or rotate a sticker on a card",
        {
            "card_id": _card_ref(),
            "sticker_id": _sticker_id_prop(),
            **_sticker_placement_props(),
        },
        ["card_id", "sticker_id", "top", "left", "z_index"],
        scope="write",
    ),
    _cap(
        "delete_card_sticker",
        "Remove a sticker from a card",
        {"card_id": _card_ref(), "sticker_id": _sticker_id_prop()},
        ["card_id", "sticker_id"],
        scope="write",
    ),
    _cap(
        "list_card_votes",
        "List members who voted on a card",
        {"card_id": _card_ref(), "fields": _fields()},
        ["card_id"],
    ),
    _cap(
        "vote_on_card",
        "Vote on a card as a member (needs the Voting Power-Up)",
        {
            "board_id": _board_ref(),
            "card_id": _card_ref(),
            "member_id": _board_member_ref(),
        },
        ["card_id", "member_id"],
        scope="write",
    ),
    _cap(
        "remove_card_vote",
        "Remove a member's vote from a card",
        {
            "board_id": _board_ref(),
            "card_id": _card_ref(),
            "member_id": _board_member_ref(),
        },
        ["card_id", "member_id"],
        scope="write",
    ),
    _cap(
        "create_card_label",
        "Create a new board label and add it to a card",
        {
            "card_id": _card_ref(),
            "color": _enum(_LABEL_COLORS, "Label color"),
            "name": _str("Label name; may be empty"),
        },
        ["card_id", "color"],
        scope="write",
    ),
    _cap(
        "get_card_plugin_data",
        "Get Power-Up data stored on a card",
        {"card_id": _card_ref()},
        ["card_id"],
    ),
    # ---- Board membership --------------------------------------------------
    _cap(
        "list_board_memberships",
        "List board memberships with each member's role",
        {
            "board_id": _board_ref(),
            "filter": _enum(
                ["admins", "all", "none", "normal"],
                "Which memberships to return",
                "all",
            ),
            "member": _bool("Include the member object for each membership"),
        },
        ["board_id"],
    ),
    _cap(
        "invite_board_member",
        "Invite someone to a board by email",
        {
            "board_id": _board_ref(),
            "email": _str("Email address to invite"),
            "type": _enum(_BOARD_MEMBER_TYPES, "Role on the board", "normal"),
            "full_name": _str("Display name for a person without a Trello account"),
        },
        ["board_id", "email"],
        scope="write",
    ),
    _cap(
        "add_board_member",
        "Add an existing Trello member to a board or change their role",
        {
            "board_id": _board_ref(),
            "member_id": _str(
                "Member ID from trello.search_members or trello.list_members"
            ),
            "type": _enum(_BOARD_MEMBER_TYPES, "Role on the board"),
            "allow_billable_guest": _bool(
                "Allow adding a guest who is billed to the workspace"
            ),
        },
        ["board_id", "member_id", "type"],
        scope="write",
    ),
    _cap(
        "remove_board_member",
        "Remove a member from a board",
        {"board_id": _board_ref(), "member_id": _board_member_ref()},
        ["board_id", "member_id"],
        scope="write",
    ),
    _cap(
        "update_board_membership",
        "Change a member's role on a board by membership ID",
        {
            "board_id": _board_ref(),
            "membership_id": _board_membership_id_prop(),
            "type": _enum(_BOARD_MEMBER_TYPES, "New role on the board"),
        },
        ["board_id", "membership_id", "type"],
        scope="write",
    ),
    # ---- Board extras ------------------------------------------------------
    _cap(
        "list_board_stars",
        "List stars on a board",
        {
            "board_id": _board_ref(),
            "filter": _enum(["mine", "none"], "Only your own star, or none", "mine"),
        },
        ["board_id"],
    ),
    _cap(
        "list_board_plugins",
        "List Power-Ups enabled on or available to a board",
        {
            "board_id": _board_ref(),
            "filter": _enum(
                ["enabled", "available"], "Which Power-Ups to list", "enabled"
            ),
        },
        ["board_id"],
    ),
    _cap(
        "list_board_power_ups",
        "List the Power-Up enablements on a board",
        {"board_id": _board_ref()},
        ["board_id"],
    ),
    _cap(
        "mark_board_viewed",
        "Mark a board as viewed by the token owner",
        {"board_id": _board_ref()},
        ["board_id"],
        scope="write",
    ),
    _cap(
        "regenerate_board_calendar_key",
        "Rotate a board's calendar feed key so the old feed URL stops working",
        {"board_id": _board_ref()},
        ["board_id"],
        scope="write",
    ),
    _cap(
        "regenerate_board_email_key",
        "Rotate a board's email-to-board key so the old email address stops working",
        {"board_id": _board_ref()},
        ["board_id"],
        scope="write",
    ),
    _cap(
        "add_board_to_collection",
        "Add a board to a workspace collection",
        {
            "board_id": _board_ref(),
            "tag_id": _str("Collection ID from trello.list_organization_tags"),
        },
        ["board_id", "tag_id"],
        scope="write",
    ),
    _cap(
        "update_board_my_prefs",
        "Update your view preferences on a board, one request per pref (not atomic)",
        {
            "board_id": _board_ref(),
            "email_position": _enum(
                ["top", "bottom"], "Where emailed cards land in the list"
            ),
            "id_email_list": _str(
                "List ID from trello.list_lists that receives emailed cards"
            ),
            "show_sidebar": _bool("Show the board sidebar"),
            "show_sidebar_activity": _bool("Show activity in the sidebar"),
            "show_sidebar_board_actions": _bool("Show board actions in the sidebar"),
            "show_sidebar_members": _bool("Show members in the sidebar"),
        },
        ["board_id"],
        scope="write",
    ),
    # ---- Board exports -----------------------------------------------------
    _cap(
        "create_board_export",
        "Start a JSON export of a board",
        {
            "board_id": _board_ref(),
            "attachments": _bool("Include attachments in the export"),
            "attachment_age": _int(
                "Only include attachments newer than this many days", 0
            ),
        },
        ["board_id"],
        scope="write",
    ),
    _cap(
        "get_board_export",
        "Get the status of a board export",
        {
            "board_id": _board_ref(),
            "export_id": _str("Export ID from trello.create_board_export"),
        },
        ["board_id", "export_id"],
    ),
    _cap(
        "get_latest_board_export",
        "Get the most recent export of a board",
        {"board_id": _board_ref()},
        ["board_id"],
    ),
    _cap(
        "delete_board_export",
        "Delete a finished board export so it can no longer be downloaded",
        {
            "board_id": _board_ref(),
            "export_id": _str("Export ID from trello.create_board_export"),
        },
        ["board_id", "export_id"],
        scope="write",
    ),
    # ---- Members (extended) ------------------------------------------------
    _cap(
        "update_me",
        "Update your Trello profile and preferences",
        {
            "full_name": _str("Display name"),
            "initials": _str("Initials shown on your avatar (1 to 4 characters)"),
            "username": _str(
                "New username; lowercase letters, numbers and underscores"
            ),
            "bio": _str("Profile bio"),
            "avatar_source": _enum(["gravatar", "none", "upload"], "Avatar to show"),
            "color_blind": _bool("Turn on color blind friendly mode"),
            "locale": _str("Interface language, e.g. en-US"),
            "minutes_between_summaries": _int(
                "Email summary frequency in minutes: -1 off, 1, or 60", -1, 60
            ),
        },
        scope="account",
    ),
    _cap(
        "list_member_cards",
        "List cards a member is assigned to",
        {
            "member_id": _member_ref(),
            "filter": _enum(
                ["all", "closed", "none", "open", "visible"], "Which cards", "visible"
            ),
        },
    ),
    _cap(
        "list_boards_invited",
        "List boards you have been invited to",
        {"fields": _fields()},
    ),
    _cap(
        "list_organizations_invited",
        "List workspaces you have been invited to",
        {"fields": _fields()},
    ),
    _cap(
        "list_member_tokens",
        "List apps authorized on your account (no token values)",
        {"webhooks": _bool("Include each token's webhooks")},
    ),
    _cap(
        "get_token",
        "Get details and permissions of the connected token",
        {"fields": _fields(), "webhooks": _bool("Include the token's webhooks")},
    ),
    # ---- Board stars -------------------------------------------------------
    _cap("list_my_board_stars", "List the boards you have starred"),
    _cap(
        "get_board_star",
        "Get one of your board stars",
        {"board_star_id": _board_star_id_prop()},
        ["board_star_id"],
    ),
    _cap(
        "star_board",
        "Pin a board to the starred section of your boards list",
        {"board_id": _board_ref(), "pos": _pos()},
        ["board_id"],
        scope="account",
    ),
    _cap(
        "update_board_star",
        "Reorder one of your board stars",
        {"board_star_id": _board_star_id_prop(), "pos": _pos()},
        ["board_star_id", "pos"],
        scope="account",
    ),
    _cap(
        "unstar_board",
        "Remove a board star",
        {"board_star_id": _board_star_id_prop()},
        ["board_star_id"],
        scope="account",
    ),
    # ---- Saved searches ----------------------------------------------------
    _cap(
        "list_saved_searches",
        "List the searches you saved in Trello, with their query text",
    ),
    _cap(
        "get_saved_search",
        "Get one saved search",
        {"saved_search_id": _saved_search_id_prop()},
        ["saved_search_id"],
    ),
    _cap(
        "create_saved_search",
        "Save a search query",
        {
            "name": _str("Name for the saved search"),
            "query": _str("Search text, same syntax as trello.search"),
            "pos": _pos(),
        },
        ["name", "query"],
        scope="account",
    ),
    _cap(
        "update_saved_search",
        "Rename, edit or reorder a saved search",
        {
            "saved_search_id": _saved_search_id_prop(),
            "name": _str("New name"),
            "query": _str("New search text"),
            "pos": _pos(),
        },
        ["saved_search_id"],
        scope="account",
    ),
    _cap(
        "delete_saved_search",
        "Delete a saved search",
        {"saved_search_id": _saved_search_id_prop()},
        ["saved_search_id"],
        scope="account",
    ),
    # ---- Backgrounds, emoji, stickers --------------------------------------
    _cap(
        "list_board_backgrounds",
        "List board backgrounds available to you",
        {
            "filter": _enum(
                ["all", "custom", "default", "none", "premium"],
                "Which backgrounds",
                "all",
            )
        },
    ),
    _cap(
        "get_board_background",
        "Get one board background",
        {"background_id": _background_ref(), "fields": _fields()},
        ["background_id"],
    ),
    _cap(
        "update_board_background",
        "Change brightness or tiling of a board background",
        {"background_id": _background_ref(), **_background_style_props()},
        ["background_id"],
        scope="account",
    ),
    _cap(
        "delete_board_background",
        "Delete one of your board backgrounds",
        {"background_id": _background_ref()},
        ["background_id"],
        scope="account",
    ),
    _cap("list_custom_board_backgrounds", "List your uploaded board backgrounds"),
    _cap(
        "get_custom_board_background",
        "Get one uploaded board background",
        {"background_id": _custom_background_ref()},
        ["background_id"],
    ),
    _cap(
        "update_custom_board_background",
        "Change brightness or tiling of an uploaded background",
        {"background_id": _custom_background_ref(), **_background_style_props()},
        ["background_id"],
        scope="account",
    ),
    _cap(
        "delete_custom_board_background",
        "Delete an uploaded board background",
        {"background_id": _custom_background_ref()},
        ["background_id"],
        scope="account",
    ),
    _cap("list_custom_emoji", "List your custom emoji"),
    _cap(
        "get_custom_emoji",
        "Get one custom emoji",
        {
            "emoji_id": _str("Custom emoji ID from trello.list_custom_emoji"),
            "fields": _fields(),
        },
        ["emoji_id"],
    ),
    _cap("list_custom_stickers", "List your uploaded stickers"),
    _cap(
        "get_custom_sticker",
        "Get one uploaded sticker",
        {"sticker_id": _custom_sticker_ref(), "fields": _fields()},
        ["sticker_id"],
    ),
    _cap(
        "delete_custom_sticker",
        "Delete one of your uploaded stickers",
        {"sticker_id": _custom_sticker_ref()},
        ["sticker_id"],
        scope="account",
    ),
    # ---- Notifications -----------------------------------------------------
    _cap(
        "get_notification_channel_settings",
        "Get which notification types are blocked per channel",
    ),
    _cap(
        "update_notification_channel_settings",
        "Set which notification types are blocked on a channel",
        {
            "channel": _enum(["email"], "Notification channel", "email"),
            "blocked_keys": {
                "type": "array",
                "items": {"type": "string", "enum": _BLOCKED_NOTIFICATION_KEYS},
                "description": "Notification types to block on this channel",
            },
        },
        ["channel", "blocked_keys"],
        scope="account",
    ),
    _cap(
        "list_notifications",
        "List your notifications",
        {
            "filter": _str("Comma-separated notification types, e.g. mentionedOnCard"),
            "read_filter": _enum(["all", "read", "unread"], "Read state", "all"),
            "limit": _int("Max notifications to return (1 to 1000)", 1, 1000),
            "page": _int("Page number, starting at 0", 0, 100),
            "before": _str("Only notifications before this notification ID"),
            "since": _str("Only notifications after this notification ID"),
        },
    ),
    _cap(
        "get_notification",
        "Get one notification",
        {
            "notification_id": _notification_id_prop(),
            "board": _bool("Include the board"),
            "card": _bool("Include the card"),
            "list": _bool("Include the list"),
            "member": _bool("Include the member the notification is about"),
            "member_creator": _bool("Include the member who triggered it"),
        },
        ["notification_id"],
    ),
    _cap(
        "update_notification_read_state",
        "Mark a notification read or unread",
        {
            "notification_id": _notification_id_prop(),
            "unread": _bool("True marks it unread, false marks it read"),
        },
        ["notification_id", "unread"],
        scope="account",
    ),
    _cap(
        "mark_all_notifications_read",
        "Mark all or selected notifications read",
        {
            "read": _bool("True marks read (default), false marks unread"),
            "ids": _str_list(
                "Only these notification IDs from trello.list_notifications"
            ),
        },
        scope="account",
    ),
    _cap(
        "mark_card_notifications_read",
        "Mark all notifications about a card read",
        {"card_id": _card_ref()},
        ["card_id"],
        scope="account",
    ),
    # ---- Organizations (extended) ------------------------------------------
    _cap(
        "create_organization",
        "Create a workspace owned by the connected account",
        {
            "display_name": _str("Workspace name shown in Trello"),
            "desc": _str("Workspace description"),
            "name": _str("Short URL name; lowercase letters, numbers and underscores"),
            "website": _str("Workspace website URL starting with http:// or https://"),
        },
        ["display_name"],
        scope="write",
    ),
    _cap(
        "update_organization",
        "Update workspace details and settings",
        {
            "organization_id": _organization_ref(),
            "display_name": _str("Workspace name shown in Trello"),
            "desc": _str("Workspace description"),
            "name": _str("Short URL name; lowercase letters, numbers and underscores"),
            "website": _str("Workspace website URL starting with http:// or https://"),
            "permission_level": _enum(["private", "public"], "Workspace visibility"),
            "board_visibility_org": _enum(
                _BOARD_VISIBILITY_RESTRICT, "Who can create workspace-visible boards"
            ),
            "board_visibility_private": _enum(
                _BOARD_VISIBILITY_RESTRICT, "Who can create private boards"
            ),
            "board_visibility_public": _enum(
                _BOARD_VISIBILITY_RESTRICT, "Who can create public boards"
            ),
            "external_members_disabled": _bool(
                "Block adding people outside the workspace"
            ),
            "associated_domain": _str("Google Workspace domain to link"),
            "org_invite_restrict": _str("Email domain allowed to be invited"),
            "google_apps_version": _int(
                "Google Workspace integration version: 1 or 2", 1, 2
            ),
        },
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "delete_organization",
        "Delete a workspace (permanent)",
        {"organization_id": _organization_ref()},
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "list_organization_boards",
        "List boards in a workspace",
        {
            "organization_id": _organization_ref(),
            "filter": _enum(
                ["all", "open", "closed", "members", "organization", "public"],
                "Which boards",
                "all",
            ),
            "fields": _fields(),
        },
        ["organization_id"],
    ),
    _cap(
        "list_organization_members",
        "List members of a workspace",
        {
            "organization_id": _organization_ref(),
            "filter": _enum(
                ["all", "normal", "admins", "owners"], "Which members", "all"
            ),
            "fields": _fields(),
        },
        ["organization_id"],
    ),
    _cap(
        "invite_organization_member",
        "Invite someone to a workspace by email",
        {
            "organization_id": _organization_ref(),
            "email": _str("Email address to invite"),
            "full_name": _str("Name of the person being invited"),
            "type": _enum(["admin", "normal"], "Role in the workspace", "normal"),
        },
        ["organization_id", "email", "full_name"],
        scope="write",
    ),
    _cap(
        "update_organization_member",
        "Add a member to a workspace or change their role",
        {
            "organization_id": _organization_ref(),
            "member_id": _org_member_id_prop(),
            "type": _enum(["admin", "normal"], "Role in the workspace"),
        },
        ["organization_id", "member_id", "type"],
        scope="write",
    ),
    _cap(
        "remove_organization_member",
        "Remove a member from a workspace",
        {"organization_id": _organization_ref(), "member_id": _org_member_id_prop()},
        ["organization_id", "member_id"],
        scope="write",
    ),
    _cap(
        "remove_organization_member_from_all",
        "Remove a member from a workspace and all its boards",
        {"organization_id": _organization_ref(), "member_id": _org_member_id_prop()},
        ["organization_id", "member_id"],
        scope="write",
    ),
    _cap(
        "deactivate_organization_member",
        "Deactivate or reactivate a workspace member",
        {
            "organization_id": _organization_ref(),
            "member_id": _org_member_id_prop(),
            "deactivated": _bool("True deactivates, false reactivates"),
        },
        ["organization_id", "member_id", "deactivated"],
        scope="write",
    ),
    _cap(
        "list_organization_memberships",
        "List workspace memberships with roles",
        {
            "organization_id": _organization_ref(),
            "filter": _enum(
                ["all", "active", "admin", "deactivated", "me", "normal"],
                "Which memberships",
                "all",
            ),
            "member": _bool("Include the member object for each membership"),
        },
        ["organization_id"],
    ),
    _cap(
        "get_organization_membership",
        "Get one workspace membership",
        {
            "organization_id": _organization_ref(),
            "membership_id": _str(
                "Membership ID from trello.list_organization_memberships"
            ),
            "member": _bool("Include the member object"),
        },
        ["organization_id", "membership_id"],
    ),
    _cap(
        "list_organization_tags",
        "List board collections in a workspace",
        {"organization_id": _organization_ref()},
        ["organization_id"],
    ),
    _cap(
        "create_organization_tag",
        "Create a board collection in a workspace",
        {"organization_id": _organization_ref(), "name": _str("Collection name")},
        ["organization_id", "name"],
        scope="write",
    ),
    _cap(
        "delete_organization_tag",
        "Delete a board collection from a workspace",
        {"organization_id": _organization_ref(), "tag_id": _org_tag_id_prop()},
        ["organization_id", "tag_id"],
        scope="write",
    ),
    _cap(
        "create_organization_export",
        "Start a CSV export of a workspace (paid workspaces)",
        {
            "organization_id": _organization_ref(),
            "attachments": _bool("Include attachments in the export"),
        },
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "list_organization_exports",
        "List exports of a workspace",
        {"organization_id": _organization_ref()},
        ["organization_id"],
    ),
    _cap(
        "get_organization_plugin_data",
        "Get Power-Up data stored on a workspace",
        {"organization_id": _organization_ref()},
        ["organization_id"],
    ),
    _cap(
        "delete_organization_logo",
        "Remove a workspace logo",
        {"organization_id": _organization_ref()},
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "delete_organization_associated_domain",
        "Unlink the Google Workspace domain from a workspace",
        {"organization_id": _organization_ref()},
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "delete_organization_invite_restrict",
        "Clear the workspace invite restriction so any email domain can be invited",
        {"organization_id": _organization_ref()},
        ["organization_id"],
        scope="write",
    ),
    _cap(
        "list_organization_new_billable_guests",
        "List guests who would become billable if added to a board",
        {"organization_id": _organization_ref(), "board_id": _board_ref()},
        ["organization_id", "board_id"],
    ),
    # ---- Webhooks (extended) -----------------------------------------------
    _cap(
        "get_webhook",
        "Get a webhook's callback URL, watched model and active state",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
    ),
    _cap(
        "update_webhook",
        "Change a webhook's callback, model, description or active state",
        {
            "webhook_id": _webhook_id_prop(),
            "description": _str("Webhook description"),
            "callbackURL": _str("HTTPS URL Trello will POST events to"),
            "idModel": _str("ID of the board, list, card or member to watch"),
            "active": _bool("Whether Trello sends events to the webhook"),
        },
        ["webhook_id"],
        scope="write",
    ),
    # ---- Labels (extended) -------------------------------------------------
    _cap(
        "get_label",
        "Get a label's name and color by its ID",
        {
            "board_id": _board_ref(),
            "label_id": {
                **_label_id_prop(),
                "description": "Label ID from trello.list_board_labels",
            },
            "fields": _fields(),
        },
        ["label_id"],
    ),
    _cap(
        "dismiss_one_time_message",
        "Dismiss a one-time Trello tip or banner for your account",
        {"message": _str("Message key to dismiss, as Trello web client names it")},
        ["message"],
        scope="account",
    ),
]


for _option in _SCOPE_OPTIONS:
    _listed = set(_option["capabilities"])
    _option["capabilities"].extend(
        cap["capability_id"]
        for cap in CAPABILITIES
        if cap["required_scopes"] == [_option["scope"]]
        and cap["capability_id"] not in _listed
    )
