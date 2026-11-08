# Trello Connector Spec

**Provider ID:** `trello`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Trello boards, lists, cards, and members. List boards with filter scopes; list lists/cards/members on a board; get card detail with members and checklists; create/update/archive cards; add comments to cards. Trello has no hard delete — `archive_card` sets `closed=true`.

## Provider config

```go
"trello": {
    ID:          "trello",
    DisplayName: "Trello",
    Description: "Manage Trello boards, lists, cards, and members",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "The API Key is at the top of the page; click 'Token' on the same page to generate the token below.", DocURL: "https://trello.com/app-key"},
        {Name: "token", DocURL: "https://trello.com/app-key"},
    },
},
```

## Auth setup (operator notes)

Trello uses dual-credential API-key auth (not OAuth). The user:

1. Visits <https://trello.com/app-key> (must be a Trello workspace owner to view).
2. Copies the **API Key** from the top of the page.
3. Clicks the "Token" link inline and authorizes — receives a **Token** (long-lived; user-scoped).
4. Pastes both into the Connect modal.

The API Key is the operator's developer key (one per Trello account), and the Token is the per-user grant. Both are sent on every API call as query string params: `?key={api_key}&token={token}`.

Trello OAuth1 also exists but is deprecated for new integrations; PAT-style key+token is current.

## Capabilities

API base: `https://api.trello.com/1`. Auth via `key` + `token` query params.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `trello.get_me` | Authenticated member (verify probe) | `read` | — | no |
| `trello.list_boards` | List boards (filter: all/closed/members/open/organization/public/starred) | `read` | filter, fields | no |
| `trello.get_board` | Board detail incl. open lists | `read` | board_id*, fields, lists, cards | no |
| `trello.create_board` | Create a board, optionally in a workspace or copied from another board | `write` | name*, desc, id_organization, default_lists, default_labels, id_board_source, keep_from_source, power_ups, permission_level, voting, comments, invitations, self_join, card_covers, background, card_aging | yes |
| `trello.update_board` | Update board fields (rename, close, prefs) | `write` | board_id*, name, desc, closed, id_organization, subscribed, permission_level, voting, comments, invitations, self_join, card_covers, background, card_aging, hide_votes, calendar_feed_enabled | yes |
| `trello.delete_board` | Delete a board (permanent) | `write` | board_id*, confirm | yes |
| `trello.list_lists` | Lists on a board (filter: all/closed/none/open) | `read` | board_id*, filter | no |
| `trello.get_list` | List detail | `read` | list_id* | no |
| `trello.create_list` | Create a list on a board | `write` | board_id*, name*, pos, id_list_source | yes |
| `trello.update_list` | Update list (rename, archive via `closed`, move) | `write` | list_id*, name, closed, pos, id_board, subscribed | yes |
| `trello.archive_all_cards_in_list` | Archive every card in a list | `write` | list_id* | yes |
| `trello.move_all_cards_in_list` | Move all cards in a list to another list/board | `write` | list_id*, id_board*, id_list* | yes |
| `trello.list_cards` | Cards on a board OR in a single list | `read` | board_id or list_id*, filter, fields | no |
| `trello.get_card` | Card detail with members and checklists | `read` | card_id*, fields, members, checklists, attachments | no |
| `trello.list_card_actions` | List actions (comments, moves) on a card | `read` | card_id*, filter, limit, before, since, page | no |
| `trello.list_card_attachments` | List attachments on a card | `read` | card_id* | no |
| `trello.list_members` | Members of a board | `read` | board_id*, filter | no |
| `trello.get_member` | Get a member profile | `read` | member_id_or_username* | no |
| `trello.list_board_labels` | Labels defined on a board | `read` | board_id* | no |
| `trello.create_card` | Create card: name, desc (Markdown), pos, due, id_members, id_labels | `write` | name, idList*, desc, pos, due, id_members, id_labels, urlSource, fileSource, start, due_complete, id_card_source, keep_from_source, address, location_name, coordinates | yes |
| `trello.update_card` | Update card; full-replace member/label sets; supports archive via `closed` | `write` | card_id*, name, desc, closed, idList, idBoard, pos, due, dueComplete, id_members, id_labels, start, subscribed, id_attachment_cover, address, location_name, coordinates | yes |
| `trello.delete_card` | Permanently delete a card | `write` | card_id*, confirm | yes |
| `trello.archive_card` | Archive card (sets `closed=true`) | `write` | card_id* | yes |
| `trello.move_card` | Move card to another list (and optionally board) | `write` | card_id*, idList*, idBoard, pos | yes |
| `trello.add_member_to_card` | Assign a member to a card | `write` | card_id*, member_id* | yes |
| `trello.remove_member_from_card` | Unassign a member from a card | `write` | card_id*, member_id* | yes |
| `trello.add_label_to_card` | Attach a label to a card | `write` | card_id*, label_id* | yes |
| `trello.remove_label_from_card` | Detach a label from a card | `write` | card_id*, label_id* | yes |
| `trello.create_board_label` | Create a label on a board | `write` | board_id*, name*, color | yes |
| `trello.update_board_label` | Rename/recolor a board label | `write` | label_id*, name, color | yes |
| `trello.delete_board_label` | Delete a board label | `write` | label_id* | yes |
| `trello.add_comment` | Add comment (Markdown) | `write` | card_id*, text* | yes |
| `trello.update_comment` | Edit a card comment | `write` | card_id*, action_id*, text* | yes |
| `trello.delete_comment` | Delete a card comment | `write` | card_id*, action_id* | yes |
| `trello.list_card_checklists` | List checklists on a card | `read` | card_id* | no |
| `trello.create_checklist` | Add a checklist to a card | `write` | card_id*, name*, pos, idChecklistSource | yes |
| `trello.delete_checklist` | Delete a checklist | `write` | checklist_id* | yes |
| `trello.create_checklist_item` | Add an item to a checklist | `write` | checklist_id*, name*, pos, checked, due, due_reminder, idMember | yes |
| `trello.update_checklist_item` | Update or check an item (sets `state` to complete/incomplete) | `write` | card_id*, checklist_item_id*, name, state, pos, due, due_reminder, idMember, id_checklist | yes |
| `trello.delete_checklist_item` | Delete a checklist item | `write` | card_id*, checklist_item_id* | yes |
| `trello.create_card_attachment` | Upload or link an attachment on a card | `write` | card_id*, name, url, file, mimeType, setCover | yes |
| `trello.delete_card_attachment` | Delete a card attachment | `write` | card_id*, attachment_id* | yes |
| `trello.list_organizations` | List organizations (workspaces) for the member | `read` | — | no |
| `trello.get_organization` | Workspace detail | `read` | organization_id* | no |
| `trello.list_webhooks` | List webhooks owned by the token | `read` | — | no |
| `trello.create_webhook` | Subscribe a webhook to a model (board/card/list) | `write` | idModel*, callbackURL*, description, active | yes |
| `trello.delete_webhook` | Unsubscribe a webhook | `write` | webhook_id*, confirm | yes |
| `trello.search` | Search cards, boards, members, workspaces and actions | `read` | query*, model_types, id_boards, id_organizations, id_cards, cards_limit, cards_page, boards_limit, members_limit, organizations_limit, partial | no |
| `trello.search_members` | Search Trello members by name, username or email | `read` | query*, limit, board_id, organization_id, only_org_members | no |
| `trello.list_emoji` | List the emoji Trello supports for reactions | `read` | locale, spritesheets | no |
| `trello.get_action` | Get a single action (comment, move, update) by ID | `read` | action_id*, display, entities, fields, member, member_creator | no |
| `trello.list_board_actions` | List the activity feed of a board | `read` | board_id*, filter, limit, before, since, page | no |
| `trello.list_list_actions` | List the activity feed of a list | `read` | board_id, list_id*, filter, limit, before, since, page | no |
| `trello.list_member_actions` | List actions performed by a member | `read` | member_id, filter, limit, before, since, page | no |
| `trello.list_organization_actions` | List the activity feed of a workspace | `read` | organization_id*, filter, limit, before, since, page | no |
| `trello.list_action_reactions` | List emoji reactions on a comment action | `read` | action_id*, member, emoji | no |
| `trello.get_action_reaction` | Get one emoji reaction on a comment action | `read` | action_id*, reaction_id*, member, emoji | no |
| `trello.add_action_reaction` | React to a comment with an emoji | `write` | action_id*, short_name, unified, native, skin_variation | yes |
| `trello.delete_action_reaction` | Remove an emoji reaction from a comment | `write` | action_id*, reaction_id* | yes |
| `trello.get_action_reactions_summary` | Summarize emoji reaction counts on a comment | `read` | action_id* | no |
| `trello.list_board_custom_fields` | List custom field definitions on a board | `read` | board_id* | no |
| `trello.get_custom_field` | Get a custom field definition | `read` | board_id, custom_field_id* | no |
| `trello.create_custom_field` | Create a custom field on a board (needs the Custom Fields Power-Up) | `write` | board_id*, name*, type*, pos, display_card_front, options | yes |
| `trello.update_custom_field` | Rename, reorder or toggle card-front display of a custom field | `write` | board_id, custom_field_id*, name, pos, display_card_front | yes |
| `trello.delete_custom_field` | Delete a custom field and its values on every card | `write` | board_id, custom_field_id* | yes |
| `trello.list_custom_field_options` | List the choices of a dropdown custom field | `read` | board_id, custom_field_id* | no |
| `trello.get_custom_field_option` | Get one choice of a dropdown custom field | `read` | board_id, custom_field_id*, option_id* | no |
| `trello.add_custom_field_option` | Add a choice to a dropdown custom field | `write` | board_id, custom_field_id*, text*, color, pos | yes |
| `trello.delete_custom_field_option` | Remove a choice from a dropdown custom field | `write` | board_id, custom_field_id*, option_id* | yes |
| `trello.list_card_custom_field_items` | List custom field values set on a card | `read` | card_id* | no |
| `trello.set_card_custom_field` | Set or clear one custom field value on a card | `write` | board_id, card_id*, custom_field_id*, text, number, checked, date, option_id, clear | yes |
| `trello.set_card_custom_fields` | Set several custom field values on a card in one call | `write` | card_id*, items* | yes |
| `trello.get_checklist` | Get a checklist with its items | `read` | checklist_id*, check_items, fields | no |
| `trello.update_checklist` | Rename or reorder a checklist | `write` | checklist_id*, name, pos | yes |
| `trello.list_board_checklists` | List every checklist on a board | `read` | board_id* | no |
| `trello.list_checklist_items` | List the items of a checklist | `read` | checklist_id*, filter, fields | no |
| `trello.get_checklist_item` | Get one item of a checklist | `read` | checklist_id*, checklist_item_id*, fields | no |
| `trello.list_card_check_item_states` | List completed checklist items on a card | `read` | card_id* | no |
| `trello.list_card_members` | List members assigned to a card | `read` | card_id*, fields | no |
| `trello.get_card_attachment` | Get one attachment on a card | `read` | card_id*, attachment_id*, fields | no |
| `trello.list_card_stickers` | List stickers placed on a card | `read` | card_id* | no |
| `trello.get_card_sticker` | Get one sticker on a card | `read` | card_id*, sticker_id* | no |
| `trello.add_card_sticker` | Place a sticker on a card | `write` | card_id*, image*, top*, left*, z_index*, rotate | yes |
| `trello.update_card_sticker` | Move, layer or rotate a sticker on a card | `write` | card_id*, sticker_id*, top*, left*, z_index*, rotate | yes |
| `trello.delete_card_sticker` | Remove a sticker from a card | `write` | card_id*, sticker_id* | yes |
| `trello.list_card_votes` | List members who voted on a card | `read` | card_id*, fields | no |
| `trello.vote_on_card` | Vote on a card as a member (needs the Voting Power-Up) | `write` | board_id, card_id*, member_id* | yes |
| `trello.remove_card_vote` | Remove a member's vote from a card | `write` | board_id, card_id*, member_id* | yes |
| `trello.create_card_label` | Create a new board label and add it to a card | `write` | card_id*, color*, name | yes |
| `trello.get_card_plugin_data` | Get Power-Up data stored on a card | `read` | card_id* | no |
| `trello.list_board_memberships` | List board memberships with each member's role | `read` | board_id*, filter, member | no |
| `trello.invite_board_member` | Invite someone to a board by email | `write` | board_id*, email*, type, full_name | yes |
| `trello.add_board_member` | Add an existing Trello member to a board or change their role | `write` | board_id*, member_id*, type*, allow_billable_guest | yes |
| `trello.remove_board_member` | Remove a member from a board | `write` | board_id*, member_id* | yes |
| `trello.update_board_membership` | Change a member's role on a board by membership ID | `write` | board_id*, membership_id*, type* | yes |
| `trello.list_board_stars` | List stars on a board | `read` | board_id*, filter | no |
| `trello.list_board_plugins` | List Power-Ups enabled on or available to a board | `read` | board_id*, filter | no |
| `trello.list_board_power_ups` | List the Power-Up enablements on a board | `read` | board_id* | no |
| `trello.mark_board_viewed` | Mark a board as viewed by the token owner | `write` | board_id* | yes |
| `trello.regenerate_board_calendar_key` | Rotate a board's calendar feed key so the old feed URL stops working | `write` | board_id* | yes |
| `trello.regenerate_board_email_key` | Rotate a board's email-to-board key so the old email address stops working | `write` | board_id* | yes |
| `trello.add_board_to_collection` | Add a board to a workspace collection | `write` | board_id*, tag_id* | yes |
| `trello.update_board_my_prefs` | Update your view preferences on a board, one request per pref (not atomic) | `write` | board_id*, email_position, id_email_list, show_sidebar, show_sidebar_activity, show_sidebar_board_actions, show_sidebar_members | yes |
| `trello.create_board_export` | Start a JSON export of a board | `write` | board_id*, attachments, attachment_age | yes |
| `trello.get_board_export` | Get the status of a board export | `read` | board_id*, export_id* | no |
| `trello.get_latest_board_export` | Get the most recent export of a board | `read` | board_id* | no |
| `trello.delete_board_export` | Delete a finished board export so it can no longer be downloaded | `write` | board_id*, export_id* | yes |
| `trello.update_me` | Update your Trello profile and preferences | `account` | full_name, initials, username, bio, avatar_source, color_blind, locale, minutes_between_summaries | yes |
| `trello.list_member_cards` | List cards a member is assigned to | `read` | member_id, filter | no |
| `trello.list_boards_invited` | List boards you have been invited to | `read` | fields | no |
| `trello.list_organizations_invited` | List workspaces you have been invited to | `read` | fields | no |
| `trello.list_member_tokens` | List apps authorized on your account (no token values) | `read` | webhooks | no |
| `trello.get_token` | Get details and permissions of the connected token | `read` | fields, webhooks | no |
| `trello.list_my_board_stars` | List the boards you have starred | `read` | — | no |
| `trello.get_board_star` | Get one of your board stars | `read` | board_star_id* | no |
| `trello.star_board` | Pin a board to the starred section of your boards list | `account` | board_id*, pos | yes |
| `trello.update_board_star` | Reorder one of your board stars | `account` | board_star_id*, pos* | yes |
| `trello.unstar_board` | Remove a board star | `account` | board_star_id* | yes |
| `trello.list_saved_searches` | List the searches you saved in Trello, with their query text | `read` | — | no |
| `trello.get_saved_search` | Get one saved search | `read` | saved_search_id* | no |
| `trello.create_saved_search` | Save a search query | `account` | name*, query*, pos | yes |
| `trello.update_saved_search` | Rename, edit or reorder a saved search | `account` | saved_search_id*, name, query, pos | yes |
| `trello.delete_saved_search` | Delete a saved search | `account` | saved_search_id* | yes |
| `trello.list_board_backgrounds` | List board backgrounds available to you | `read` | filter | no |
| `trello.get_board_background` | Get one board background | `read` | background_id*, fields | no |
| `trello.update_board_background` | Change brightness or tiling of a board background | `account` | background_id*, brightness, tile | yes |
| `trello.delete_board_background` | Delete one of your board backgrounds | `account` | background_id* | yes |
| `trello.list_custom_board_backgrounds` | List your uploaded board backgrounds | `read` | — | no |
| `trello.get_custom_board_background` | Get one uploaded board background | `read` | background_id* | no |
| `trello.update_custom_board_background` | Change brightness or tiling of an uploaded background | `account` | background_id*, brightness, tile | yes |
| `trello.delete_custom_board_background` | Delete an uploaded board background | `account` | background_id* | yes |
| `trello.list_custom_emoji` | List your custom emoji | `read` | — | no |
| `trello.get_custom_emoji` | Get one custom emoji | `read` | emoji_id*, fields | no |
| `trello.list_custom_stickers` | List your uploaded stickers | `read` | — | no |
| `trello.get_custom_sticker` | Get one uploaded sticker | `read` | sticker_id*, fields | no |
| `trello.delete_custom_sticker` | Delete one of your uploaded stickers | `account` | sticker_id* | yes |
| `trello.get_notification_channel_settings` | Get which notification types are blocked per channel | `read` | — | no |
| `trello.update_notification_channel_settings` | Set which notification types are blocked on a channel | `account` | channel*, blocked_keys* | yes |
| `trello.list_notifications` | List your notifications | `read` | filter, read_filter, limit, page, before, since | no |
| `trello.get_notification` | Get one notification | `read` | notification_id*, board, card, list, member, member_creator | no |
| `trello.update_notification_read_state` | Mark a notification read or unread | `account` | notification_id*, unread* | yes |
| `trello.mark_all_notifications_read` | Mark all or selected notifications read | `account` | read, ids | yes |
| `trello.mark_card_notifications_read` | Mark all notifications about a card read | `account` | card_id* | yes |
| `trello.create_organization` | Create a workspace owned by the connected account | `write` | display_name*, desc, name, website | yes |
| `trello.update_organization` | Update workspace details and settings | `write` | organization_id*, display_name, desc, name, website, permission_level, board_visibility_org, board_visibility_private, board_visibility_public, external_members_disabled, associated_domain, org_invite_restrict, google_apps_version | yes |
| `trello.delete_organization` | Delete a workspace (permanent) | `write` | organization_id* | yes |
| `trello.list_organization_boards` | List boards in a workspace | `read` | organization_id*, filter, fields | no |
| `trello.list_organization_members` | List members of a workspace | `read` | organization_id*, filter, fields | no |
| `trello.invite_organization_member` | Invite someone to a workspace by email | `write` | organization_id*, email*, full_name*, type | yes |
| `trello.update_organization_member` | Add a member to a workspace or change their role | `write` | organization_id*, member_id*, type* | yes |
| `trello.remove_organization_member` | Remove a member from a workspace | `write` | organization_id*, member_id* | yes |
| `trello.remove_organization_member_from_all` | Remove a member from a workspace and all its boards | `write` | organization_id*, member_id* | yes |
| `trello.deactivate_organization_member` | Deactivate or reactivate a workspace member | `write` | organization_id*, member_id*, deactivated* | yes |
| `trello.list_organization_memberships` | List workspace memberships with roles | `read` | organization_id*, filter, member | no |
| `trello.get_organization_membership` | Get one workspace membership | `read` | organization_id*, membership_id*, member | no |
| `trello.list_organization_tags` | List board collections in a workspace | `read` | organization_id* | no |
| `trello.create_organization_tag` | Create a board collection in a workspace | `write` | organization_id*, name* | yes |
| `trello.delete_organization_tag` | Delete a board collection from a workspace | `write` | organization_id*, tag_id* | yes |
| `trello.create_organization_export` | Start a CSV export of a workspace (paid workspaces) | `write` | organization_id*, attachments | yes |
| `trello.list_organization_exports` | List exports of a workspace | `read` | organization_id* | no |
| `trello.get_organization_plugin_data` | Get Power-Up data stored on a workspace | `read` | organization_id* | no |
| `trello.delete_organization_logo` | Remove a workspace logo | `write` | organization_id* | yes |
| `trello.delete_organization_associated_domain` | Unlink the Google Workspace domain from a workspace | `write` | organization_id* | yes |
| `trello.delete_organization_invite_restrict` | Clear the workspace invite restriction so any email domain can be invited | `write` | organization_id* | yes |
| `trello.list_organization_new_billable_guests` | List guests who would become billable if added to a board | `read` | organization_id*, board_id* | no |
| `trello.get_webhook` | Get a webhook's callback URL, watched model and active state | `read` | webhook_id* | no |
| `trello.update_webhook` | Change a webhook's callback, model, description or active state | `write` | webhook_id*, description, callbackURL, idModel, active | yes |
| `trello.get_label` | Get a label's name and color by its ID | `read` | board_id, label_id*, fields | no |
| `trello.dismiss_one_time_message` | Dismiss a one-time Trello tip or banner for your account | `account` | message* | yes |

\* required

Resolver bindings: `board_id` (x-enum-from: list_boards); `list_id`/`idList` (x-enum-from: list_lists, depends-on board_id); `member_id`/`id_members[]` (x-enum-from: list_members, depends-on board_id); `id_labels[]`/`label_id` (x-enum-from: list_board_labels, depends-on board_id); `organization_id`/`id_organization` (x-enum-from: list_organizations). `card_id`, `checklist_id`, `attachment_id`, `action_id`, `checklist_item_id` are runtime inputs.

## Scope options

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `read` | Read boards, lists, cards, members, labels, checklists, attachments, organizations | get_me, list_boards, get_board, list_lists, get_list, list_cards, get_card, list_card_actions, list_card_attachments, list_card_checklists, list_members, get_member, list_board_labels, list_organizations, get_organization, list_webhooks, search, search_members, list_emoji, get_action, list_board_actions, list_list_actions, list_member_actions, list_organization_actions, list_action_reactions, get_action_reaction, get_action_reactions_summary, list_board_custom_fields, get_custom_field, list_custom_field_options, get_custom_field_option, list_card_custom_field_items, get_checklist, list_board_checklists, list_checklist_items, get_checklist_item, list_card_check_item_states, list_card_members, get_card_attachment, list_card_stickers, get_card_sticker, list_card_votes, get_card_plugin_data, list_board_memberships, list_board_stars, list_board_plugins, list_board_power_ups, get_board_export, get_latest_board_export, list_member_cards, list_boards_invited, list_organizations_invited, list_member_tokens, get_token, list_my_board_stars, get_board_star, list_saved_searches, get_saved_search, list_board_backgrounds, get_board_background, list_custom_board_backgrounds, get_custom_board_background, list_custom_emoji, get_custom_emoji, list_custom_stickers, get_custom_sticker, get_notification_channel_settings, list_notifications, get_notification, list_organization_boards, list_organization_members, list_organization_memberships, get_organization_membership, list_organization_tags, list_organization_exports, get_organization_plugin_data, list_organization_new_billable_guests, get_webhook, get_label | on |
| `write` | Create, modify and delete boards, lists, cards, comments, labels, checklists, attachments, webhooks; manage board and workspace members, workspace settings and board key rotation | create_board, update_board, delete_board, create_list, update_list, archive_all_cards_in_list, move_all_cards_in_list, create_card, update_card, delete_card, archive_card, move_card, add_member_to_card, remove_member_from_card, add_label_to_card, remove_label_from_card, create_board_label, update_board_label, delete_board_label, add_comment, update_comment, delete_comment, create_checklist, delete_checklist, create_checklist_item, update_checklist_item, delete_checklist_item, create_card_attachment, delete_card_attachment, create_webhook, delete_webhook, add_action_reaction, delete_action_reaction, create_custom_field, update_custom_field, delete_custom_field, add_custom_field_option, delete_custom_field_option, set_card_custom_field, set_card_custom_fields, update_checklist, add_card_sticker, update_card_sticker, delete_card_sticker, vote_on_card, remove_card_vote, create_card_label, invite_board_member, add_board_member, remove_board_member, update_board_membership, mark_board_viewed, regenerate_board_calendar_key, regenerate_board_email_key, add_board_to_collection, update_board_my_prefs, create_board_export, delete_board_export, create_organization, update_organization, delete_organization, invite_organization_member, update_organization_member, remove_organization_member, remove_organization_member_from_all, deactivate_organization_member, create_organization_tag, delete_organization_tag, create_organization_export, delete_organization_logo, delete_organization_associated_domain, delete_organization_invite_restrict, update_webhook | off |
| `account` | Manage your account: profile, board stars, saved searches, backgrounds, stickers, notifications | update_me, star_board, update_board_star, unstar_board, create_saved_search, update_saved_search, delete_saved_search, update_board_background, delete_board_background, update_custom_board_background, delete_custom_board_background, delete_custom_sticker, update_notification_channel_settings, update_notification_read_state, mark_all_notifications_read, mark_card_notifications_read, dismiss_one_time_message | off |

Note: Trello's auth model doesn't actually transmit scopes — these are connector-internal labels gating capability availability. The user's token has whatever scope they granted when generating it (read-only vs read/write). The `account` label maps to Trello's `account` token scope, which the token must include (`scope=read,write,account`) for profile edits, notification read-state changes, and member-level data (board stars, saved searches, backgrounds, stickers).

## Not covered

These parts of the Trello REST API are left out on purpose:

| Area | Why |
|---|---|
| `/enterprises/*` | Enterprise admin API; needs an enterprise-admin token this connector can't hold. |
| `/plugins/*`, `/applications/{key}/compliance` | Power-Up developer admin and app compliance APIs; need plugin ownership, not user data. |
| `GET /batch` | Generic multi-URL GET passthrough. Every call here is a typed capability instead. |
| `POST/DELETE /boards/{id}/boardPlugins` | Deprecated by Trello. |
| `GET /boards/{id}/exports/{idExport}/download` | Binary archive; the JSON contract can't carry it. |
| Image uploads (`avatar`, `boardBackgrounds`, `customBoardBackgrounds`, `customEmoji`, `customStickers`, `organizations/{id}/logo`) | Multipart binary uploads. |
| `DELETE /tokens/{token}` | Revokes the connector's own credential; disconnecting belongs to the platform. |
| `PUT/DELETE /actions/{id}`, `PUT /cards/{idCard}/checklist/{idChecklist}/checkItem/{idCheckItem}`, `GET /cards/{id}/checkItem/{idCheckItem}` | Covered by `update_comment`/`delete_comment`, `update_checklist_item` (`id_checklist` moves an item) and `get_checklist_item`. |
| `GET/PUT .../{field}` single-field routes, `/actions/{id}/board` style nested getters, `/tokens/{token}/webhooks/*` | Same data as the parent capability (`fields` param or the `/webhooks` routes). |

## Verify method

**Probe:** `trello.get_me` (`GET https://api.trello.com/1/members/me?key={api_key}&token={token}`). `verify()` runs this one capability; no other capability is tried. It returns the authenticated member record.

**Credentials exercised:** the stored `api_key` AND `token` (user OAuth token) as URL query parameters (NOT an HTTP auth header — Trello carries credentials in the query string).

**Status mapping:**
- 200 → `verified=true` (cache `idBoards[]` for diagnostics).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (token revoked by the user from `https://trello.com/u/{user}/account` → "Applications").
- 403 → `INVALID_TOKEN` (`api_key` disabled by Atlassian).
- 429 → `RATE_LIMITED` (transient; Trello enforces 100 req/10s and 300 req/10s per key/token pair).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_me` is parameterless from the agent's perspective (both credentials come from storage) and works as the verify hook directly.

## Provider notes

- **Dual-credential auth.** Both `api_key` (developer key) and `token` (user grant) are required and sent as URL query params on every call. The adapter rejects requests missing either.
- **No bearer-style auth.** Putting `api_key`/`token` in the URL means they appear in access logs by default — operators should be aware.
- **`list_cards` accepts EITHER `board_id` OR `list_id`.** Schema can't express XOR cleanly; adapter routes to `/boards/{id}/cards` vs `/lists/{id}/cards`.
- **`update_card` replaces sets.** `id_members` and `id_labels` are full replacements; to add a member, fetch the current list and append.
- **No hard delete.** `archive_card` is the only "remove" — Trello's DELETE endpoint exists but is not surfaced here. Archived cards are still visible via `closed` filters.
- **Labels are board-scoped.** `id_labels` resolve through `trello.list_board_labels` on the chosen board.
- **Token scope is granted at token-creation.** A read-only token cannot perform writes regardless of the connector's `write` scope label — the platform enforces.
- **Position (`pos`)** accepts `top`, `bottom`, or a numeric value. Trello uses a sparse-float positioning system for ordering.
- **Due dates are ISO 8601.** No `due_complete` shorthand on `create_card`; available on `update_card`.

## Provider notes (additions)

- **`delete_board` / `delete_card` are permanent.** No undo. The platform-default destructive path is `archive_*` (sets `closed=true`); prefer it unless an operator explicitly opts into hard delete.
- **Checklist item completion uses `state`.** PUT `/cards/{id}/checkItem/{idCheckItem}` with `state=complete` (or `incomplete`).
- **Board secrets never reach the agent.** Every capability that returns a board or board prefs (`get_board`, `list_boards`, `search`, `update_board_my_prefs`, `regenerate_board_*_key`, member invites and others) drops `calendarKey`, `emailKey` and `fullEmail`, both at the top level and inside `myPrefs`. Read the feed URL or email-in address in the Trello UI.
- **`update_board_my_prefs` is not atomic.** Trello has one endpoint per pref, so the connector sends one PUT per pref in a fixed order. If a later PUT fails, earlier prefs stay changed. The result is keyed by Trello pref name.
- **Member-level writes need the `account` token scope.** Board stars, saved searches, board backgrounds and custom stickers live under `/members/me` and carry `write:member:trello` in Trello's spec, the same as profile edits. The token must include `account`.
- **`create_board` background.** Trello's spec lists the colors `blue`, `orange`, `green`, `red`, `purple`, `pink`, `lime`, `sky`, `grey` and also says a custom background ID is accepted, so the param stays a free-form string.
- **`move_card` is sugar over `update_card`.** Provided for clarity; same endpoint, narrower params.

